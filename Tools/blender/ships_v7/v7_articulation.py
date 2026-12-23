#!/usr/bin/env python3
"""Zero-Triangle-Loss V7 Articulated Sub-Part Partitioning & Schema v2 Contracts.

Implements the Track A1 Blender sub-part partitioning pipeline for V7 hero ships:
  - Runs 100% offline in pure stdlib Python 3 for schema validation, unit testing,
    and `--dry-run` verification (ZERO Blender / AWS dependency).
  - Inside Blender 5.2, `V7PartPartitioner` collects already-isolated kit objects
    (landing gear struts, turrets) and dedicated `ShipKitBuilder` assemblies
    (boarding ramps, gear bay doors, telescopic hydraulic pistons) into named
    part buckets, exports `{out_dir}/parts/{ship_id}_{part_name}.glb` (+ paired
    `{ship_id}_{part_name}_c.glb` walkable collision proxies for ramps/gates),
    and enforces strict Zero-Triangle-Loss Conservation:
        tris(static_hull) + sum(tris(parts)) == tris(all_scene_objects)

Coordinate-frame invariants:
  - Blender mesh vertices use ship space (+X forward, +Y port, +Z up).
  - UE 5.8 Interchange mirrors Y on import: Blender (x, y_bl, z) -> UE (x, -y_bl, z).
  - JSON kinematic coordinates (`pivot`, `axis`, `aim`, `frame`, `mount`) follow
    `SpaceShipSystems.cpp` ship space: (+f forward, +r starboard = -y_bl, +u up).
  - All V7 articulated sub-parts carry `"asset_forward": "+X"` (`bXForwardAsset = true`)
    so `ASpaceShip::PartPoses()` omits legacy V1 `-90 deg` `ModelTurn()`.

Usage (offline dry-run):
    python3 Tools/blender/ships_v7/v7_articulation.py --dry-run
"""

from __future__ import annotations

import argparse
import copy
import json
import math
import os
import sys
from dataclasses import dataclass, field
from typing import Any, Callable

try:
    import bmesh  # type: ignore[import-not-found]
    import bpy  # type: ignore[import-not-found]
    from mathutils import Vector  # type: ignore[import-not-found]

    _HAS_BLENDER = True
except ImportError:
    bmesh = None  # type: ignore[assignment]
    bpy = None  # type: ignore[assignment]
    Vector = None  # type: ignore[assignment]
    _HAS_BLENDER = False

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
_LOC_KIT_DIR = os.path.join(_BLENDER_DIR, "loc_kit")
for _sys_p in (_BLENDER_DIR, _LOC_KIT_DIR):
    if _sys_p not in sys.path:
        sys.path.insert(0, _sys_p)

import tier3_detail_lib as _t3  # noqa: E402
from ships_v7 import v7_turret_splitter as _v7_turrets  # noqa: E402

if _HAS_BLENDER:
    from loc_kit.geom import export_objs_glb  # noqa: E402
    from ship_kits.tessel_yards_kit import inspect_glb_materials  # noqa: E402


ARTICULATION_SCHEMA_VERSION = 2

VALID_DRIVES: frozenset[str] = frozenset({
    "ramp",
    "gear",
    "door",
    "lift",
    "turret",
    "canopy",
    "service",
    "hangar_bow",
    "hangar_stern",
    "hangar_broadside",
    "static",
})
VALID_COLLISION_MODES: frozenset[str] = frozenset({"none", "walkable_complex", "block_simple"})

# Canonical translucent glass material slot tokens (1:1 parity with `import_modular_kits.py`
# `M_SpaceGame_Glass` classification). Splitting ONLY polygons carrying these slots onto a
# lightweight non-Nanite `SM_<ship>_glass` sub-mesh eliminates UE 5.8 `missing usage flag Nanite!`
# fallback degradation on multi-million-triangle opaque V7 hulls and interiors!
TRANSLUCENT_GLASS_TOKENS: tuple[str, ...] = (
    "glass",
    "canopy",
    "viewport",
    "window_clear",
    "glazing_clear",
    "glazing",
    "window_pane",
    "optic_lens",
    "visor",
    "water_basin",
    "water_pool",
)

# Material name substrings that contain a glass/visor/window token ONLY for opaque armor,
# stealth Have-Glass V paint, dark mullions/frames, or backlit emissive strips (NOT translucent).
OPAQUE_OR_EMISSIVE_GLASS_EXCLUSIONS: tuple[str, ...] = (
    "have_glass",
    "haveglass",
    "visor_amber",
    "visor_cyan",
    "visor_glass",
    "vesper_visor",
    "canopy_frame",
    "canopy_trim",
    "canopy_strut",
    "canopy_seal",
    "viewport_frame",
    "window_frame",
    "window_dark",
    "window_amber",
    "window_glow",
    "window_lit",
    "window_warm",
    "emi_",
    "_emi",
    "emissive",
)

STATIC_GLASS_PART_NAME = "glass"
STATIC_GLASS_PART_CATEGORY = "canopy_glass"
STATIC_HULL_GLB_SUFFIX = "_hull_static.glb"


def ship_root_ue_dir(ship_id: str, ue_dir: str | None = None) -> str:
    """Returns canonical `/Game/Art/Ships/V7/<Ship>` root directory (stripping trailing `/Parts`)."""
    if ue_dir is None:
        if ship_id in ALL_V7_ARTICULATION_PLAN_BUILDERS:
            ue_base = str(get_v7_articulation_plan(ship_id)["ue_dir"]).rstrip("/")
        else:
            title = ship_id.replace("_v7", "").capitalize()
            ue_base = f"/Game/Art/Ships/V7/{title}/Parts"
    else:
        ue_base = str(ue_dir).rstrip("/")
    if ue_base.endswith("/Parts"):
        return ue_base[: -len("/Parts")]
    return ue_base


def get_static_hull_ue_mesh(ship_id: str, ue_dir: str | None = None) -> str:
    """Returns canonical UE StaticMesh path `/Game/Art/Ships/V7/<Ship>/SM_<ship>_hull_static`."""
    return f"{ship_root_ue_dir(ship_id, ue_dir)}/SM_{ship_id}_hull_static"


def _build_turret_split_specs_for_ship(ship_id: str) -> list[V7TurretSplitSpec]:
    """Builds canonical Schema v2 `V7TurretSplitSpec` entries directly from `v7_turret_splitter.py`
    so ALL 16 / 16 fleet turrets carry exact non-empty `base_mesh` & `guns_mesh` UE paths."""
    out: list[V7TurretSplitSpec] = []
    for ts in _v7_turrets.get_turret_specs_for_ship(ship_id):
        out.append(
            V7TurretSplitSpec(
                name=ts.name,
                mount=[round(float(v), 4) for v in ts.mount_m],
                up=[round(float(v), 4) for v in ts.up],
                forward=[round(float(v), 4) for v in ts.forward],
                gunner_station=ts.gunner_station,
                base_mesh=ts.base_mesh,
                guns_mesh=ts.guns_mesh,
                base_glb=f"turrets/{ts.base_glb_rel}",
                guns_glb=f"turrets/{ts.guns_glb_rel}",
                pivot_m=[round(float(v), 4) for v in ts.pivot_m],
                muzzles_m=[[round(float(c), 4) for c in m] for m in ts.muzzles_m],
                camera_eye_m=[round(float(v), 4) for v in ts.camera_eye_m],
                yaw_limits_deg=(round(float(ts.yaw_limits_deg[0]), 2), round(float(ts.yaw_limits_deg[1]), 2)),
                pitch_limits_deg=(round(float(ts.pitch_limits_deg[0]), 2), round(float(ts.pitch_limits_deg[1]), 2)),
                slew_deg_per_s=round(float(ts.slew_deg_per_s), 2),
                recoil_m=round(float(ts.recoil_m), 4),
                asset_forward=ts.asset_forward,
            )
        )
    return out


def is_translucent_glass_material(mat_name: str | None) -> bool:
    """Returns True iff `mat_name` maps to a translucent UE5 glass/water slot (incompatible with Nanite)."""
    if not mat_name:
        return False
    low = str(mat_name).strip().lower()
    if not low:
        return False
    if any(ex in low for ex in OPAQUE_OR_EMISSIVE_GLASS_EXCLUSIONS):
        return False
    return any(tok in low for tok in TRANSLUCENT_GLASS_TOKENS)


def find_translucent_material_slots(slot_names: list[str] | tuple[str, ...] | set[str]) -> list[str]:
    """Returns deduplicated sorted list of translucent material slot names from `slot_names`."""
    return sorted({str(s) for s in slot_names if is_translucent_glass_material(str(s))})

SHARED_DOORS_UE_DIR = "/Game/Art/Ships/V7/SharedDoors"

V7_SHIP_SHARED_DOOR_KIT: dict[str, dict[str, str]] = {
    "wyvern_v7": {
        "manufacturer": "Tessel Yards",
        "kit": "tessel",
        "leaf_mesh_l": f"{SHARED_DOORS_UE_DIR}/SM_v7_door_tessel_leaf_l",
        "leaf_mesh_r": f"{SHARED_DOORS_UE_DIR}/SM_v7_door_tessel_leaf_r",
    },
    "halcyon_v7": {
        "manufacturer": "Tessel Yards",
        "kit": "tessel",
        "leaf_mesh_l": f"{SHARED_DOORS_UE_DIR}/SM_v7_door_tessel_leaf_l",
        "leaf_mesh_r": f"{SHARED_DOORS_UE_DIR}/SM_v7_door_tessel_leaf_r",
    },
    "bastion_v7": {
        "manufacturer": "Concord Naval Yards",
        "kit": "tessel",
        "leaf_mesh_l": f"{SHARED_DOORS_UE_DIR}/SM_v7_door_tessel_leaf_l",
        "leaf_mesh_r": f"{SHARED_DOORS_UE_DIR}/SM_v7_door_tessel_leaf_r",
    },
    "kestrel_v7": {
        "manufacturer": "Varda Aerospace",
        "kit": "varda",
        "leaf_mesh_l": f"{SHARED_DOORS_UE_DIR}/SM_v7_door_varda_chevron_l",
        "leaf_mesh_r": f"{SHARED_DOORS_UE_DIR}/SM_v7_door_varda_chevron_r",
    },
    "nightjar_v7": {
        "manufacturer": "Varda Aerospace",
        "kit": "varda",
        "leaf_mesh_l": f"{SHARED_DOORS_UE_DIR}/SM_v7_door_varda_chevron_l",
        "leaf_mesh_r": f"{SHARED_DOORS_UE_DIR}/SM_v7_door_varda_chevron_r",
    },
    "sovereign_v7": {
        "manufacturer": "Aurelian Works",
        "kit": "aurelian",
        "leaf_mesh_l": f"{SHARED_DOORS_UE_DIR}/SM_v7_door_aurelian_blast_l",
        "leaf_mesh_r": f"{SHARED_DOORS_UE_DIR}/SM_v7_door_aurelian_blast_r",
    },
    "foundry_v7": {
        "manufacturer": "Aurelian Works",
        "kit": "aurelian",
        "leaf_mesh_l": f"{SHARED_DOORS_UE_DIR}/SM_v7_door_aurelian_blast_l",
        "leaf_mesh_r": f"{SHARED_DOORS_UE_DIR}/SM_v7_door_aurelian_blast_r",
    },
}


def enrich_ship_doors_with_shared_leaves(
    ship_id: str,
    doors: list[dict[str, Any]],
    *,
    include_leaf_meshes: bool = False,
) -> list[dict[str, Any]]:
    """Returns a copy of `doors`, attaching canonical shared door leaf meshes on interior bulkheads when split."""
    kit = V7_SHIP_SHARED_DOOR_KIT.get(ship_id)
    out: list[dict[str, Any]] = []
    for d in doors:
        entry = copy.deepcopy(d)
        name_l = str(entry.get("name", "")).lower()
        between = [str(b).lower() for b in entry.get("between", [])]
        is_exterior_portal = (
            "outside" in between
            or "ramp" in name_l
            or "hangar_bow" in name_l
            or "hangar_stern" in name_l
            or "broadside" in name_l
        )
        if include_leaf_meshes and kit is not None and not is_exterior_portal:
            entry.setdefault("kind", "bulkhead_split")
            entry.setdefault("width_m", 1.50)
            entry.setdefault("height_m", 2.20)
            entry.setdefault("slide_dist_m", 0.72)
            entry.setdefault("auto_open_m", 2.4)
            entry.setdefault("pressure_sealed", True)
            entry["leaf_mesh_l"] = kit["leaf_mesh_l"]
            entry["leaf_mesh_r"] = kit["leaf_mesh_r"]
        out.append(entry)
    return out


# ---------------------------------------------------------------------------
# Pure-Python Coordinate & Orthonormal Frame Helpers
# ---------------------------------------------------------------------------

def pt_ship(x: float, y_bl: float, z: float) -> list[float]:
    """Converts Blender coords (+X fwd, +Y port, +Z up) -> UE ship space (+f, +r stbd, +u)."""
    return [round(float(x), 4), round(float(-y_bl), 4), round(float(z), 4)]


def _v_sub(a: tuple[float, float, float] | list[float], b: tuple[float, float, float] | list[float]) -> tuple[float, float, float]:
    return (float(a[0]) - float(b[0]), float(a[1]) - float(b[1]), float(a[2]) - float(b[2]))


def _v_len(v: tuple[float, float, float]) -> float:
    return math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])


def _v_norm(v: tuple[float, float, float]) -> tuple[float, float, float]:
    n = _v_len(v)
    if n < 1.0e-9:
        return (1.0, 0.0, 0.0)
    return (v[0] / n, v[1] / n, v[2] / n)


def _v_cross(a: tuple[float, float, float], b: tuple[float, float, float]) -> tuple[float, float, float]:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _v_dot(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def compute_piston_frame(
    from_ship: tuple[float, float, float] | list[float],
    to_ship: tuple[float, float, float] | list[float],
) -> dict[str, list[float]]:
    """Computes a right-handed orthonormal `{x, y, z}` basis in UE ship space for `bAim` pistons.

    `x` points from `from_ship` to `to_ship` so `ASpaceShip::PartPoses()` stretches a `+X`-authored
    piston mesh cleanly along local `+X` with `StretchScale = (Stretch, 1.0, 1.0)`.
    """
    axis_x = _v_norm(_v_sub(to_ship, from_ship))
    ref_up = (0.0, 0.0, 1.0) if abs(axis_x[2]) < 0.92 else (1.0, 0.0, 0.0)
    axis_y = _v_norm(_v_cross(ref_up, axis_x))
    axis_z = _v_norm(_v_cross(axis_x, axis_y))
    return {
        "x": [round(axis_x[0], 6), round(axis_x[1], 6), round(axis_x[2], 6)],
        "y": [round(axis_y[0], 6), round(axis_y[1], 6), round(axis_y[2], 6)],
        "z": [round(axis_z[0], 6), round(axis_z[1], 6), round(axis_z[2], 6)],
    }


def piston_length_m(
    from_pt: tuple[float, float, float] | list[float],
    to_pt: tuple[float, float, float] | list[float],
) -> float:
    """Euclidean length in meters between two piston endpoints."""
    return _v_len(_v_sub(to_pt, from_pt))


# ---------------------------------------------------------------------------
# Declarative Schema v2 Spec Dataclasses
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class V7PartSpec:
    """Canonical Schema v2 metadata for one articulated V7 sub-part."""

    name: str
    category: str
    drive: str
    ue_static_mesh: str
    glb_relpath: str
    collision_mode: str = "none"
    collider_glb: str | None = None
    asset_forward: str = "+X"
    nanite_enabled: bool = True
    window: tuple[float, float] = (0.0, 1.0)
    turns: list[dict[str, Any]] = field(default_factory=list)
    slide: list[float] | None = None
    stow_scale: list[float] | None = None
    level: bool = False
    pivot: list[float] | None = None
    aim: dict[str, list[float]] | None = None
    frame: dict[str, list[float]] | None = None
    parent: str | None = None

    def to_report_dict(self, *, include_ue_mesh: bool = True) -> dict[str, Any]:
        out: dict[str, Any] = {
            "name": self.name,
            "category": self.category,
            "drive": self.drive,
            "asset_forward": self.asset_forward,
            "collision_mode": self.collision_mode,
            "nanite_enabled": bool(self.nanite_enabled),
            "window": [round(float(self.window[0]), 4), round(float(self.window[1]), 4)],
        }
        if include_ue_mesh:
            out["ue_static_mesh"] = self.ue_static_mesh
            out["glb"] = self.glb_relpath
            if self.collider_glb:
                out["collider_glb"] = self.collider_glb
        if self.parent:
            out["parent"] = self.parent
        if self.turns:
            out["turns"] = copy.deepcopy(self.turns)
        if self.slide is not None:
            out["slide"] = [round(float(v), 4) for v in self.slide]
        if self.stow_scale is not None:
            out["stow_scale"] = [round(float(v), 4) for v in self.stow_scale]
        if self.level:
            out["level"] = True
        if self.pivot is not None:
            out["pivot"] = [round(float(v), 4) for v in self.pivot]
        if self.aim is not None:
            out["aim"] = copy.deepcopy(self.aim)
        if self.frame is not None:
            out["frame"] = copy.deepcopy(self.frame)
        return out

    def to_import_entry(self) -> dict[str, Any]:
        entry: dict[str, Any] = {
            "name": self.name,
            "category": self.category,
            "drive": self.drive,
            "glb": self.glb_relpath,
            "ue_static_mesh": self.ue_static_mesh,
            "collision_mode": self.collision_mode,
            "asset_forward": self.asset_forward,
            "nanite_enabled": bool(self.nanite_enabled),
        }
        if self.collider_glb:
            entry["collider_glb"] = self.collider_glb
        return entry


@dataclass(frozen=True)
class V7TurretSplitSpec:
    """Canonical Schema v2 metadata for an active V7 turret mount."""

    name: str
    mount: list[float]
    up: list[float]
    forward: list[float]
    gunner_station: str
    base_mesh: str = ""
    guns_mesh: str = ""
    base_glb: str = ""
    guns_glb: str = ""
    pivot_m: list[float] = field(default_factory=lambda: [0.0, 0.0, 0.35])
    muzzles_m: list[list[float]] = field(default_factory=lambda: [[1.6, -0.22, 0.0], [1.6, 0.22, 0.0]])
    camera_eye_m: list[float] = field(default_factory=lambda: [-0.65, 0.0, 0.65])
    yaw_limits_deg: tuple[float, float] = (-180.0, 180.0)
    pitch_limits_deg: tuple[float, float] = (-6.0, 78.0)
    slew_deg_per_s: float = 95.0
    recoil_m: float = 0.14
    asset_forward: str = "+X"

    def to_report_dict(self, *, include_split_meshes: bool = True) -> dict[str, Any]:
        out: dict[str, Any] = {
            "name": self.name,
            "mount": [round(float(v), 4) for v in self.mount],
            "up": [round(float(v), 4) for v in self.up],
            "forward": [round(float(v), 4) for v in self.forward],
            "gunner_station": self.gunner_station,
            "asset_forward": self.asset_forward,
            "pivot_m": [round(float(v), 4) for v in self.pivot_m],
            "muzzles_m": [[round(float(c), 4) for c in m] for m in self.muzzles_m],
            "camera_eye_m": [round(float(v), 4) for v in self.camera_eye_m],
            "yaw_limits_deg": [round(float(self.yaw_limits_deg[0]), 2), round(float(self.yaw_limits_deg[1]), 2)],
            "pitch_limits_deg": [round(float(self.pitch_limits_deg[0]), 2), round(float(self.pitch_limits_deg[1]), 2)],
            "slew_deg_per_s": round(float(self.slew_deg_per_s), 2),
            "recoil_m": round(float(self.recoil_m), 4),
        }
        if include_split_meshes and self.base_mesh:
            out["base_mesh"] = self.base_mesh
        if include_split_meshes and self.guns_mesh:
            out["guns_mesh"] = self.guns_mesh
        return out


# ---------------------------------------------------------------------------
# Wyvern V7 & Halcyon V7 Prototype Articulation Plans
# ---------------------------------------------------------------------------

def build_wyvern_v7_articulation_plan(
    ue_dir: str = "/Game/Art/Ships/V7/Wyvern/Parts",
) -> dict[str, Any]:
    """Declarative Schema v2 articulation plan for Wyvern V7 (`wyvern_v7`).

    Covers:
      - Rear hydraulic cargo ramp (`ramp_main`) + paired walkable `_c.glb`
      - Twin telescopic hydraulic ramp pistons (`ramp_piston_port`, `ramp_piston_stbd`, `bAim=True`)
      - 3 landing gear struts (`gear_nose`, `gear_port`, `gear_stbd`, `window=[0.25, 1.0]`)
      - 6 hinged landing gear bay doors (`window=[0.0, 0.32]` -> doors open BEFORE struts deploy!)
      - Dorsal remote turret spec (`dorsal_remote`)
    """
    ship_id = "wyvern_v7"
    ue_base = ue_dir.rstrip("/")

    def _mesh(part_name: str) -> str:
        return f"{ue_base}/SM_{ship_id}_{part_name}"

    def _glb(part_name: str) -> str:
        return f"parts/{ship_id}_{part_name}.glb"

    p_port_from = pt_ship(-6.82, +1.24, 1.96)
    p_port_to = pt_ship(-8.55, +1.16, -0.48)
    p_stbd_from = pt_ship(-6.82, -1.24, 1.96)
    p_stbd_to = pt_ship(-8.55, -1.16, -0.48)

    parts: list[V7PartSpec] = [
        V7PartSpec(
            name="ramp_main",
            category="ramp",
            drive="ramp",
            ue_static_mesh=_mesh("ramp_main"),
            glb_relpath=_glb("ramp_main"),
            collider_glb=f"parts/{ship_id}_ramp_main_c.glb",
            collision_mode="walkable_complex",
            window=(0.0, 1.0),
            turns=[{"pivot": [-6.78, 0.0, 0.0], "axis": [0.0, 1.0, 0.0], "deg": 108.0}],
            stow_scale=[0.52, 1.0, 0.52],
        ),
        V7PartSpec(
            name="ramp_piston_port",
            category="ramp_piston",
            drive="ramp",
            parent="ramp_main",
            ue_static_mesh=_mesh("ramp_piston_port"),
            glb_relpath=_glb("ramp_piston_port"),
            collision_mode="none",
            window=(0.0, 1.0),
            aim={"from": p_port_from, "to": p_port_to},
            frame=compute_piston_frame(p_port_from, p_port_to),
        ),
        V7PartSpec(
            name="ramp_piston_stbd",
            category="ramp_piston",
            drive="ramp",
            parent="ramp_main",
            ue_static_mesh=_mesh("ramp_piston_stbd"),
            glb_relpath=_glb("ramp_piston_stbd"),
            collision_mode="none",
            window=(0.0, 1.0),
            aim={"from": p_stbd_from, "to": p_stbd_to},
            frame=compute_piston_frame(p_stbd_from, p_stbd_to),
        ),
        # 6 Staged Landing Gear Bay Doors (window [0.0, 0.32] -> swing open before struts deploy)
        V7PartSpec(
            name="gear_nose_door_port",
            category="gear_door",
            drive="gear",
            ue_static_mesh=_mesh("gear_nose_door_port"),
            glb_relpath=_glb("gear_nose_door_port"),
            collision_mode="none",
            window=(0.0, 0.32),
            turns=[{"pivot": pt_ship(+7.45, +0.54, -0.39), "axis": [1.0, 0.0, 0.0], "deg": +88.0}],
        ),
        V7PartSpec(
            name="gear_nose_door_stbd",
            category="gear_door",
            drive="gear",
            ue_static_mesh=_mesh("gear_nose_door_stbd"),
            glb_relpath=_glb("gear_nose_door_stbd"),
            collision_mode="none",
            window=(0.0, 0.32),
            turns=[{"pivot": pt_ship(+7.45, -0.54, -0.39), "axis": [1.0, 0.0, 0.0], "deg": -88.0}],
        ),
        V7PartSpec(
            name="gear_port_door_in",
            category="gear_door",
            drive="gear",
            ue_static_mesh=_mesh("gear_port_door_in"),
            glb_relpath=_glb("gear_port_door_in"),
            collision_mode="none",
            window=(0.0, 0.32),
            turns=[{"pivot": pt_ship(-2.20, +2.55, -0.35), "axis": [1.0, 0.0, 0.0], "deg": -88.0}],
        ),
        V7PartSpec(
            name="gear_port_door_out",
            category="gear_door",
            drive="gear",
            ue_static_mesh=_mesh("gear_port_door_out"),
            glb_relpath=_glb("gear_port_door_out"),
            collision_mode="none",
            window=(0.0, 0.32),
            turns=[{"pivot": pt_ship(-2.20, +3.75, -0.35), "axis": [1.0, 0.0, 0.0], "deg": +88.0}],
        ),
        V7PartSpec(
            name="gear_stbd_door_in",
            category="gear_door",
            drive="gear",
            ue_static_mesh=_mesh("gear_stbd_door_in"),
            glb_relpath=_glb("gear_stbd_door_in"),
            collision_mode="none",
            window=(0.0, 0.32),
            turns=[{"pivot": pt_ship(-2.20, -2.55, -0.35), "axis": [1.0, 0.0, 0.0], "deg": +88.0}],
        ),
        V7PartSpec(
            name="gear_stbd_door_out",
            category="gear_door",
            drive="gear",
            ue_static_mesh=_mesh("gear_stbd_door_out"),
            glb_relpath=_glb("gear_stbd_door_out"),
            collision_mode="none",
            window=(0.0, 0.32),
            turns=[{"pivot": pt_ship(-2.20, -3.75, -0.35), "axis": [1.0, 0.0, 0.0], "deg": -88.0}],
        ),
        # 3 Landing Gear Struts (window [0.25, 1.0] -> retract cleanly into wells before doors close)
        V7PartSpec(
            name="gear_nose",
            category="gear_strut",
            drive="gear",
            ue_static_mesh=_mesh("gear_nose"),
            glb_relpath=_glb("gear_nose"),
            collision_mode="none",
            window=(0.25, 1.0),
            turns=[{"pivot": pt_ship(+7.45, 0.0, -0.35), "axis": [0.0, 1.0, 0.0], "deg": 78.0}],
            slide=[0.0, 0.0, 0.35],
        ),
        V7PartSpec(
            name="gear_port",
            category="gear_strut",
            drive="gear",
            ue_static_mesh=_mesh("gear_port"),
            glb_relpath=_glb("gear_port"),
            collision_mode="none",
            window=(0.25, 1.0),
            slide=[0.0, 0.0, 1.15],
        ),
        V7PartSpec(
            name="gear_stbd",
            category="gear_strut",
            drive="gear",
            ue_static_mesh=_mesh("gear_stbd"),
            glb_relpath=_glb("gear_stbd"),
            collision_mode="none",
            window=(0.25, 1.0),
            slide=[0.0, 0.0, 1.15],
        ),
    ]

    turrets: list[V7TurretSplitSpec] = _build_turret_split_specs_for_ship(ship_id)

    return {
        "ship_id": ship_id,
        "articulation_schema_version": ARTICULATION_SCHEMA_VERSION,
        "belly_m": 0.54,
        "gear_m": 1.45,
        "ue_dir": ue_base,
        "parts": parts,
        "turrets": turrets,
    }


def build_halcyon_v7_articulation_plan(
    ue_dir: str = "/Game/Art/Ships/V7/Halcyon/Parts",
) -> dict[str, Any]:
    """Declarative Schema v2 articulation plan for Halcyon V7 (`halcyon_v7`).

    Covers:
      - Wide stern rover ramp (`stern_ramp`) + paired walkable `_c.glb`
      - Twin heavy hydraulic ramp pistons (`ramp_piston_port`, `ramp_piston_stbd`, `bAim=True`)
      - 6 heavy corvette landing gear struts (`gear_aft_port_1/2`, `gear_aft_stbd_1/2`, `gear_fwd_port/stbd`)
      - 2 active corvette turret specs (`dorsal_s3_railgun`, `ventral_belly`)
    """
    ship_id = "halcyon_v7"
    ue_base = ue_dir.rstrip("/")

    def _mesh(part_name: str) -> str:
        return f"{ue_base}/SM_{ship_id}_{part_name}"

    def _glb(part_name: str) -> str:
        return f"parts/{ship_id}_{part_name}.glb"

    p_port_from = pt_ship(-16.4, +2.25, 2.35)
    p_port_to = pt_ship(-20.4, +2.15, -1.45)
    p_stbd_from = pt_ship(-16.4, -2.25, 2.35)
    p_stbd_to = pt_ship(-20.4, -2.15, -1.45)

    parts: list[V7PartSpec] = [
        V7PartSpec(
            name="stern_ramp",
            category="ramp",
            drive="ramp",
            ue_static_mesh=_mesh("stern_ramp"),
            glb_relpath=_glb("stern_ramp"),
            collider_glb=f"parts/{ship_id}_stern_ramp_c.glb",
            collision_mode="walkable_complex",
            window=(0.0, 1.0),
            turns=[{"pivot": [-16.5, 0.0, 0.0], "axis": [0.0, 1.0, 0.0], "deg": 116.0}],
            stow_scale=[0.48, 1.0, 0.48],
        ),
        V7PartSpec(
            name="ramp_piston_port",
            category="ramp_piston",
            drive="ramp",
            parent="stern_ramp",
            ue_static_mesh=_mesh("ramp_piston_port"),
            glb_relpath=_glb("ramp_piston_port"),
            collision_mode="none",
            window=(0.0, 1.0),
            aim={"from": p_port_from, "to": p_port_to},
            frame=compute_piston_frame(p_port_from, p_port_to),
        ),
        V7PartSpec(
            name="ramp_piston_stbd",
            category="ramp_piston",
            drive="ramp",
            parent="stern_ramp",
            ue_static_mesh=_mesh("ramp_piston_stbd"),
            glb_relpath=_glb("ramp_piston_stbd"),
            collision_mode="none",
            window=(0.0, 1.0),
            aim={"from": p_stbd_from, "to": p_stbd_to},
            frame=compute_piston_frame(p_stbd_from, p_stbd_to),
        ),
    ]

    for tag in ("aft_port_1", "aft_stbd_1", "aft_port_2", "aft_stbd_2", "fwd_port", "fwd_stbd"):
        part_name = f"gear_{tag}"
        parts.append(
            V7PartSpec(
                name=part_name,
                category="gear_strut",
                drive="gear",
                ue_static_mesh=_mesh(part_name),
                glb_relpath=_glb(part_name),
                collision_mode="none",
                window=(0.20, 1.0),
                slide=[0.0, 0.0, 1.65],
            )
        )

    turrets: list[V7TurretSplitSpec] = _build_turret_split_specs_for_ship(ship_id)

    return {
        "ship_id": ship_id,
        "articulation_schema_version": ARTICULATION_SCHEMA_VERSION,
        "belly_m": 1.15,
        "gear_m": 2.85,
        "ue_dir": ue_base,
        "parts": parts,
        "turrets": turrets,
    }


def build_shrike_v7_articulation_plan(
    ue_dir: str = "/Game/Art/Ships/V7/Shrike/Parts",
) -> dict[str, Any]:
    """Declarative Schema v2 articulation plan for Shrike V7 (`shrike_v7`).

    Covers:
      - 3 folding stealth landing gear struts (`gear_nose`, `gear_port`, `gear_stbd`, `window=[0.25, 1.0]`)
      - 3 serrated stealth landing gear bay doors (`gear_nose_door`, `gear_port_door`, `gear_stbd_door`, `window=[0.0, 0.32]`)
      - Hinged `+48 deg` frameless F-22/Eclipse stealth bubble canopy (`canopy_glass`)
      - Retracting port boarding ladder (`ladder`)
      - Hinged `+52 deg` external S1 service bay hatch (`service_hatch_port`) + 2 telescopic pistons (`bAim`)
    """
    ship_id = "shrike_v7"
    ue_base = ue_dir.rstrip("/")

    def _mesh(part_name: str) -> str:
        return f"{ue_base}/SM_{ship_id}_{part_name}"

    def _glb(part_name: str) -> str:
        return f"parts/{ship_id}_{part_name}.glb"

    sh_aft_from = pt_ship(-4.28, +1.26, 0.44)
    sh_aft_to = pt_ship(-4.28, +0.98, 1.80)
    sh_fwd_from = pt_ship(-1.48, +1.26, 0.44)
    sh_fwd_to = pt_ship(-1.48, +0.98, 1.80)

    parts: list[V7PartSpec] = [
        # 3 Staged Stealth Gear Bay Doors (window [0.0, 0.32] -> open before struts deploy)
        V7PartSpec(
            name="gear_nose_door",
            category="gear_door",
            drive="gear",
            ue_static_mesh=_mesh("gear_nose_door"),
            glb_relpath=_glb("gear_nose_door"),
            collision_mode="none",
            window=(0.0, 0.32),
            slide=[0.0, 0.0, 0.28],
        ),
        V7PartSpec(
            name="gear_port_door",
            category="gear_door",
            drive="gear",
            ue_static_mesh=_mesh("gear_port_door"),
            glb_relpath=_glb("gear_port_door"),
            collision_mode="none",
            window=(0.0, 0.32),
            slide=[0.0, 0.0, 0.28],
        ),
        V7PartSpec(
            name="gear_stbd_door",
            category="gear_door",
            drive="gear",
            ue_static_mesh=_mesh("gear_stbd_door"),
            glb_relpath=_glb("gear_stbd_door"),
            collision_mode="none",
            window=(0.0, 0.32),
            slide=[0.0, 0.0, 0.28],
        ),
        # 3 Stealth Tri-Gear Struts (window [0.25, 1.0])
        V7PartSpec(
            name="gear_nose",
            category="gear_strut",
            drive="gear",
            ue_static_mesh=_mesh("gear_nose"),
            glb_relpath=_glb("gear_nose"),
            collision_mode="none",
            window=(0.25, 1.0),
            turns=[{"pivot": pt_ship(+3.75, 0.0, -0.26), "axis": [0.0, 1.0, 0.0], "deg": 78.0}],
            slide=[0.0, 0.0, 0.32],
        ),
        V7PartSpec(
            name="gear_port",
            category="gear_strut",
            drive="gear",
            ue_static_mesh=_mesh("gear_port"),
            glb_relpath=_glb("gear_port"),
            collision_mode="none",
            window=(0.25, 1.0),
            slide=[0.0, 0.0, 0.88],
        ),
        V7PartSpec(
            name="gear_stbd",
            category="gear_strut",
            drive="gear",
            ue_static_mesh=_mesh("gear_stbd"),
            glb_relpath=_glb("gear_stbd"),
            collision_mode="none",
            window=(0.25, 1.0),
            slide=[0.0, 0.0, 0.88],
        ),
        # Hinged +48 deg Frameless Stealth Bubble Canopy (aft hinge at X=-0.60, Z=+0.80)
        V7PartSpec(
            name="canopy_glass",
            category="canopy",
            drive="canopy",
            ue_static_mesh=_mesh("canopy_glass"),
            glb_relpath=_glb("canopy_glass"),
            collision_mode="none",
            nanite_enabled=False,
            window=(0.0, 1.0),
            turns=[{"pivot": pt_ship(-0.60, 0.0, 0.80), "axis": [0.0, -1.0, 0.0], "deg": 48.0}],
        ),
        # Retracting Port Telescoping Boarding Ladder
        V7PartSpec(
            name="ladder",
            category="ladder",
            drive="ramp",
            ue_static_mesh=_mesh("ladder"),
            glb_relpath=_glb("ladder"),
            collision_mode="none",
            window=(0.0, 1.0),
            # Telescopes up into the hull's side under the sill. (Slid up and inward it stood beside the pilot's head in flight.)
            turns=[{"pivot": [1.78, -0.93, 0.62], "axis": [0.0, 1.0, 0.0], "deg": 0.0}],
            stow_scale=[0.55, 0.1, 0.08],
        ),
        # Hinged +52 deg External S1 Service Hatch + Twin Telescopic Pistons (bAim)
        V7PartSpec(
            name="service_hatch_port",
            category="service_hatch",
            drive="service",
            ue_static_mesh=_mesh("service_hatch_port"),
            glb_relpath=_glb("service_hatch_port"),
            collision_mode="none",
            window=(0.0, 1.0),
            turns=[{"pivot": pt_ship(-2.88, +0.44, 1.12), "axis": [1.0, 0.0, 0.0], "deg": 52.0}],
        ),
        V7PartSpec(
            name="service_hatch_piston_aft",
            category="service_piston",
            drive="service",
            parent="service_hatch_port",
            ue_static_mesh=_mesh("service_hatch_piston_aft"),
            glb_relpath=_glb("service_hatch_piston_aft"),
            collision_mode="none",
            window=(0.0, 1.0),
            aim={"from": sh_aft_from, "to": sh_aft_to},
            frame=compute_piston_frame(sh_aft_from, sh_aft_to),
        ),
        V7PartSpec(
            name="service_hatch_piston_fwd",
            category="service_piston",
            drive="service",
            parent="service_hatch_port",
            ue_static_mesh=_mesh("service_hatch_piston_fwd"),
            glb_relpath=_glb("service_hatch_piston_fwd"),
            collision_mode="none",
            window=(0.0, 1.0),
            aim={"from": sh_fwd_from, "to": sh_fwd_to},
            frame=compute_piston_frame(sh_fwd_from, sh_fwd_to),
        ),
    ]

    return {
        "ship_id": ship_id,
        "articulation_schema_version": ARTICULATION_SCHEMA_VERSION,
        "belly_m": 0.44,
        "gear_m": 1.18,
        "ue_dir": ue_base,
        "parts": parts,
        "turrets": [],
    }


def build_kestrel_v7_articulation_plan(
    ue_dir: str = "/Game/Art/Ships/V7/Kestrel/Parts",
) -> dict[str, Any]:
    """Declarative Schema v2 articulation plan for Kestrel V7 (`kestrel_v7`).

    Covers:
      - 4 asymmetric stealth landing gear struts (`gear_nose_port`, `gear_main_port`, `gear_main_stbd`, `gear_fore_stbd`)
      - Retractable port airlock boarding ladder (`boarding_ladder`)
      - Hinged ventral airlock pressure hatch (`ventral_airlock_hatch`) + paired `_c.glb`
      - Starboard chin rotary autocannon turret spec (`stbd_chin_rotary_pod`)
    """
    ship_id = "kestrel_v7"
    ue_base = ue_dir.rstrip("/")

    def _mesh(part_name: str) -> str:
        return f"{ue_base}/SM_{ship_id}_{part_name}"

    def _glb(part_name: str) -> str:
        return f"parts/{ship_id}_{part_name}.glb"

    parts: list[V7PartSpec] = [
        V7PartSpec(
            name="gear_nose_port",
            category="gear_strut",
            drive="gear",
            ue_static_mesh=_mesh("gear_nose_port"),
            glb_relpath=_glb("gear_nose_port"),
            collision_mode="none",
            window=(0.25, 1.0),
            slide=[0.0, 0.0, 1.25],
        ),
        V7PartSpec(
            name="gear_main_port",
            category="gear_strut",
            drive="gear",
            ue_static_mesh=_mesh("gear_main_port"),
            glb_relpath=_glb("gear_main_port"),
            collision_mode="none",
            window=(0.25, 1.0),
            slide=[0.0, 0.0, 1.25],
        ),
        V7PartSpec(
            name="gear_main_stbd",
            category="gear_strut",
            drive="gear",
            ue_static_mesh=_mesh("gear_main_stbd"),
            glb_relpath=_glb("gear_main_stbd"),
            collision_mode="none",
            window=(0.25, 1.0),
            slide=[0.0, 0.0, 1.25],
        ),
        V7PartSpec(
            name="gear_fore_stbd",
            category="gear_strut",
            drive="gear",
            ue_static_mesh=_mesh("gear_fore_stbd"),
            glb_relpath=_glb("gear_fore_stbd"),
            collision_mode="none",
            window=(0.25, 1.0),
            slide=[0.0, 0.0, 1.25],
        ),
        V7PartSpec(
            name="boarding_ladder",
            category="ladder",
            drive="ramp",
            ue_static_mesh=_mesh("boarding_ladder"),
            glb_relpath=_glb("boarding_ladder"),
            collision_mode="none",
            window=(0.15, 1.0),
            slide=pt_ship(0.0, -0.45, 1.35),
        ),
        V7PartSpec(
            name="ventral_airlock_hatch",
            category="airlock_hatch",
            drive="ramp",
            ue_static_mesh=_mesh("ventral_airlock_hatch"),
            glb_relpath=_glb("ventral_airlock_hatch"),
            collider_glb=f"parts/{ship_id}_ventral_airlock_hatch_c.glb",
            collision_mode="block_simple",
            window=(0.0, 0.65),
            turns=[{"pivot": pt_ship(+3.15, +0.05, -0.58), "axis": [0.0, 1.0, 0.0], "deg": -95.0}],
        ),
    ]

    turrets: list[V7TurretSplitSpec] = _build_turret_split_specs_for_ship(ship_id)

    return {
        "ship_id": ship_id,
        "articulation_schema_version": ARTICULATION_SCHEMA_VERSION,
        "belly_m": 0.56,
        "gear_m": 1.65,
        "ue_dir": ue_base,
        "parts": parts,
        "turrets": turrets,
    }


def build_nightjar_v7_articulation_plan(
    ue_dir: str = "/Game/Art/Ships/V7/Nightjar/Parts",
) -> dict[str, Any]:
    """Declarative Schema v2 articulation plan for Nightjar V7 (`nightjar_v7`).

    Covers:
      - Covert ventral/aft spec-ops drop ramp (`ventral_drop_ramp`) + paired walkable `_c.glb`
      - Twin telescopic hydraulic drop-ramp pistons (`ramp_piston_port`, `ramp_piston_stbd`, `bAim=True`)
      - 5 stealth landing gear struts (`gear_nose_center`, `gear_main_port/stbd`, `gear_aft_port/stbd`)
      - Dorsal stealth turret spec (`dorsal_stealth_turret`)
    """
    ship_id = "nightjar_v7"
    ue_base = ue_dir.rstrip("/")

    def _mesh(part_name: str) -> str:
        return f"{ue_base}/SM_{ship_id}_{part_name}"

    def _glb(part_name: str) -> str:
        return f"parts/{ship_id}_{part_name}.glb"

    p_port_from = pt_ship(-10.35, +1.82, +1.35)
    p_port_to = pt_ship(-13.10, +1.80, -0.78)
    p_stbd_from = pt_ship(-10.35, -1.82, +1.35)
    p_stbd_to = pt_ship(-13.10, -1.80, -0.78)

    parts: list[V7PartSpec] = [
        V7PartSpec(
            name="ventral_drop_ramp",
            category="ramp",
            drive="ramp",
            ue_static_mesh=_mesh("ventral_drop_ramp"),
            glb_relpath=_glb("ventral_drop_ramp"),
            collider_glb=f"parts/{ship_id}_ventral_drop_ramp_c.glb",
            collision_mode="walkable_complex",
            window=(0.0, 1.0),
            turns=[{"pivot": [-10.40, 0.0, 0.0], "axis": [0.0, 1.0, 0.0], "deg": 109.0}],
            stow_scale=[0.46, 1.0, 0.46],
        ),
        V7PartSpec(
            name="ramp_piston_port",
            category="ramp_piston",
            drive="ramp",
            parent="ventral_drop_ramp",
            ue_static_mesh=_mesh("ramp_piston_port"),
            glb_relpath=_glb("ramp_piston_port"),
            collision_mode="none",
            window=(0.0, 1.0),
            aim={"from": p_port_from, "to": p_port_to},
            frame=compute_piston_frame(p_port_from, p_port_to),
        ),
        V7PartSpec(
            name="ramp_piston_stbd",
            category="ramp_piston",
            drive="ramp",
            parent="ventral_drop_ramp",
            ue_static_mesh=_mesh("ramp_piston_stbd"),
            glb_relpath=_glb("ramp_piston_stbd"),
            collision_mode="none",
            window=(0.0, 1.0),
            aim={"from": p_stbd_from, "to": p_stbd_to},
            frame=compute_piston_frame(p_stbd_from, p_stbd_to),
        ),
    ]

    for g_name in ("gear_nose_center", "gear_main_port", "gear_main_stbd", "gear_aft_port", "gear_aft_stbd"):
        parts.append(
            V7PartSpec(
                name=g_name,
                category="gear_strut",
                drive="gear",
                ue_static_mesh=_mesh(g_name),
                glb_relpath=_glb(g_name),
                collision_mode="none",
                window=(0.25, 1.0),
                slide=[0.0, 0.0, 1.35],
            )
        )

    turrets: list[V7TurretSplitSpec] = _build_turret_split_specs_for_ship(ship_id)

    return {
        "ship_id": ship_id,
        "articulation_schema_version": ARTICULATION_SCHEMA_VERSION,
        "belly_m": 0.68,
        "gear_m": 1.75,
        "ue_dir": ue_base,
        "parts": parts,
        "turrets": turrets,
    }


def build_sovereign_v7_articulation_plan(
    ue_dir: str = "/Game/Art/Ships/V7/Sovereign/Parts",
) -> dict[str, Any]:
    """Declarative Schema v2 articulation plan for Sovereign V7 (`sovereign_v7`).

    Covers:
      - Aft heavy salvage loading ramp (`ramp_salvage`) + paired walkable `_c.glb`
      - Twin telescopic hydraulic salvage-ramp pistons (`ramp_piston_port`, `ramp_piston_stbd`, `bAim=True`)
      - 4 hinged capital gear bay doors (`gear_fore_port/stbd_door`, `gear_aft_port/stbd_door`, `window=[0.0, 0.32]`)
      - 4 capital landing gear struts (`gear_fore_port/stbd`, `gear_aft_port/stbd`, `window=[0.25, 1.0]`)
      - 2 defensive turret specs (`dorsal_defensive_turret`, `port_bow_defensive_turret`)
    """
    ship_id = "sovereign_v7"
    ue_base = ue_dir.rstrip("/")

    def _mesh(part_name: str) -> str:
        return f"{ue_base}/SM_{ship_id}_{part_name}"

    def _glb(part_name: str) -> str:
        return f"parts/{ship_id}_{part_name}.glb"

    p_port_from = pt_ship(-15.55, +2.28, +2.35)
    p_port_to = pt_ship(-18.60, +2.28, -1.65)
    p_stbd_from = pt_ship(-15.55, -2.28, +2.35)
    p_stbd_to = pt_ship(-18.60, -2.28, -1.65)

    parts: list[V7PartSpec] = [
        V7PartSpec(
            name="ramp_salvage",
            category="ramp",
            drive="ramp",
            ue_static_mesh=_mesh("ramp_salvage"),
            glb_relpath=_glb("ramp_salvage"),
            collider_glb=f"parts/{ship_id}_ramp_salvage_c.glb",
            collision_mode="walkable_complex",
            window=(0.0, 1.0),
            turns=[{"pivot": [-15.50, 0.0, 0.0], "axis": [0.0, 1.0, 0.0], "deg": 118.0}],
            stow_scale=[0.64, 1.0, 0.64],
        ),
        V7PartSpec(
            name="ramp_piston_port",
            category="ramp_piston",
            drive="ramp",
            parent="ramp_salvage",
            ue_static_mesh=_mesh("ramp_piston_port"),
            glb_relpath=_glb("ramp_piston_port"),
            collision_mode="none",
            window=(0.0, 1.0),
            aim={"from": p_port_from, "to": p_port_to},
            frame=compute_piston_frame(p_port_from, p_port_to),
        ),
        V7PartSpec(
            name="ramp_piston_stbd",
            category="ramp_piston",
            drive="ramp",
            parent="ramp_salvage",
            ue_static_mesh=_mesh("ramp_piston_stbd"),
            glb_relpath=_glb("ramp_piston_stbd"),
            collision_mode="none",
            window=(0.0, 1.0),
            aim={"from": p_stbd_from, "to": p_stbd_to},
            frame=compute_piston_frame(p_stbd_from, p_stbd_to),
        ),
        # 4 Staged Hinged Capital Gear Bay Doors (window [0.0, 0.32])
        V7PartSpec(
            name="gear_fore_port_door",
            category="gear_door",
            drive="gear",
            ue_static_mesh=_mesh("gear_fore_port_door"),
            glb_relpath=_glb("gear_fore_port_door"),
            collision_mode="none",
            window=(0.0, 0.32),
            turns=[{"pivot": pt_ship(+7.80, +6.92, -0.38), "axis": [1.0, 0.0, 0.0], "deg": +88.0}],
        ),
        V7PartSpec(
            name="gear_fore_stbd_door",
            category="gear_door",
            drive="gear",
            ue_static_mesh=_mesh("gear_fore_stbd_door"),
            glb_relpath=_glb("gear_fore_stbd_door"),
            collision_mode="none",
            window=(0.0, 0.32),
            turns=[{"pivot": pt_ship(+7.80, -6.92, -0.38), "axis": [1.0, 0.0, 0.0], "deg": -88.0}],
        ),
        V7PartSpec(
            name="gear_aft_port_door",
            category="gear_door",
            drive="gear",
            ue_static_mesh=_mesh("gear_aft_port_door"),
            glb_relpath=_glb("gear_aft_port_door"),
            collision_mode="none",
            window=(0.0, 0.32),
            turns=[{"pivot": pt_ship(-11.20, +7.42, -0.38), "axis": [1.0, 0.0, 0.0], "deg": +88.0}],
        ),
        V7PartSpec(
            name="gear_aft_stbd_door",
            category="gear_door",
            drive="gear",
            ue_static_mesh=_mesh("gear_aft_stbd_door"),
            glb_relpath=_glb("gear_aft_stbd_door"),
            collision_mode="none",
            window=(0.0, 0.32),
            turns=[{"pivot": pt_ship(-11.20, -7.42, -0.38), "axis": [1.0, 0.0, 0.0], "deg": -88.0}],
        ),
        # 4 Heavy Capital Landing Gear Struts (window [0.25, 1.0])
        V7PartSpec(
            name="gear_fore_port",
            category="gear_strut",
            drive="gear",
            ue_static_mesh=_mesh("gear_fore_port"),
            glb_relpath=_glb("gear_fore_port"),
            collision_mode="none",
            window=(0.25, 1.0),
            slide=[0.0, 0.0, 2.20],
        ),
        V7PartSpec(
            name="gear_fore_stbd",
            category="gear_strut",
            drive="gear",
            ue_static_mesh=_mesh("gear_fore_stbd"),
            glb_relpath=_glb("gear_fore_stbd"),
            collision_mode="none",
            window=(0.25, 1.0),
            slide=[0.0, 0.0, 2.20],
        ),
        V7PartSpec(
            name="gear_aft_port",
            category="gear_strut",
            drive="gear",
            ue_static_mesh=_mesh("gear_aft_port"),
            glb_relpath=_glb("gear_aft_port"),
            collision_mode="none",
            window=(0.25, 1.0),
            slide=[0.0, 0.0, 2.20],
        ),
        V7PartSpec(
            name="gear_aft_stbd",
            category="gear_strut",
            drive="gear",
            ue_static_mesh=_mesh("gear_aft_stbd"),
            glb_relpath=_glb("gear_aft_stbd"),
            collision_mode="none",
            window=(0.25, 1.0),
            slide=[0.0, 0.0, 2.20],
        ),
    ]

    turrets: list[V7TurretSplitSpec] = _build_turret_split_specs_for_ship(ship_id)

    return {
        "ship_id": ship_id,
        "articulation_schema_version": ARTICULATION_SCHEMA_VERSION,
        "belly_m": 1.58,
        "gear_m": 3.40,
        "ue_dir": ue_base,
        "parts": parts,
        "turrets": turrets,
    }


def build_foundry_v7_articulation_plan(
    ue_dir: str = "/Game/Art/Ships/V7/Foundry/Parts",
) -> dict[str, Any]:
    """Declarative Schema v2 articulation plan for Foundry V7 (`foundry_v7`).

    Covers:
      - Heavy industrial aft cargo & ore-hauler ramp (`aft_cargo_ramp`) + paired walkable `_c.glb`
      - Twin heavy hydraulic ramp pistons (`ramp_piston_port`, `ramp_piston_stbd`, `bAim=True`)
      - 4 splayed hydraulic landing legs (`gear_fore_port/stbd`, `gear_aft_port/stbd`)
      - 2 point-defense turret specs (`dorsal_mining_defense_ciws`, `stbd_prow_point_defense`)
    """
    ship_id = "foundry_v7"
    ue_base = ue_dir.rstrip("/")

    def _mesh(part_name: str) -> str:
        return f"{ue_base}/SM_{ship_id}_{part_name}"

    def _glb(part_name: str) -> str:
        return f"parts/{ship_id}_{part_name}.glb"

    p_port_from = pt_ship(-22.40, +2.65, +2.65)
    p_port_to = pt_ship(-26.90, +2.62, -1.75)
    p_stbd_from = pt_ship(-22.40, -2.65, +2.65)
    p_stbd_to = pt_ship(-26.90, -2.62, -1.75)

    parts: list[V7PartSpec] = [
        V7PartSpec(
            name="aft_cargo_ramp",
            category="ramp",
            drive="ramp",
            ue_static_mesh=_mesh("aft_cargo_ramp"),
            glb_relpath=_glb("aft_cargo_ramp"),
            collider_glb=f"parts/{ship_id}_aft_cargo_ramp_c.glb",
            collision_mode="walkable_complex",
            window=(0.0, 1.0),
            turns=[{"pivot": [-22.50, 0.0, 0.0], "axis": [0.0, 1.0, 0.0], "deg": 115.0}],
            stow_scale=[0.44, 1.0, 0.44],
        ),
        V7PartSpec(
            name="ramp_piston_port",
            category="ramp_piston",
            drive="ramp",
            parent="aft_cargo_ramp",
            ue_static_mesh=_mesh("ramp_piston_port"),
            glb_relpath=_glb("ramp_piston_port"),
            collision_mode="none",
            window=(0.0, 1.0),
            aim={"from": p_port_from, "to": p_port_to},
            frame=compute_piston_frame(p_port_from, p_port_to),
        ),
        V7PartSpec(
            name="ramp_piston_stbd",
            category="ramp_piston",
            drive="ramp",
            parent="aft_cargo_ramp",
            ue_static_mesh=_mesh("ramp_piston_stbd"),
            glb_relpath=_glb("ramp_piston_stbd"),
            collision_mode="none",
            window=(0.0, 1.0),
            aim={"from": p_stbd_from, "to": p_stbd_to},
            frame=compute_piston_frame(p_stbd_from, p_stbd_to),
        ),
    ]

    for g_name in ("gear_fore_port", "gear_fore_stbd", "gear_aft_port", "gear_aft_stbd"):
        parts.append(
            V7PartSpec(
                name=g_name,
                category="gear_strut",
                drive="gear",
                ue_static_mesh=_mesh(g_name),
                glb_relpath=_glb(g_name),
                collision_mode="none",
                window=(0.25, 1.0),
                slide=[0.0, 0.0, 2.55],
            )
        )

    turrets: list[V7TurretSplitSpec] = _build_turret_split_specs_for_ship(ship_id)

    return {
        "ship_id": ship_id,
        "articulation_schema_version": ARTICULATION_SCHEMA_VERSION,
        "belly_m": 2.35,
        "gear_m": 3.80,
        "ue_dir": ue_base,
        "parts": parts,
        "turrets": turrets,
    }


def build_bastion_v7_articulation_plan(
    ue_dir: str = "/Game/Art/Ships/V7/Bastion/Parts",
) -> dict[str, Any]:
    """Declarative Schema v2 articulation plan for Bastion V7 (`bastion_v7`).

    Covers:
      - 6 capital landing gear pads (`gear_fwd/mid/aft_port/stbd`, `BELLY_M = 6.40`, `GEAR_M = 13.20`)
      - Bow & stern split-leaf through-deck hangar blast gates (`hangar_bow_door_port/stbd`,
        `hangar_stern_door_port/stbd`) + paired `_c.glb` simple block colliders
      - Broadside vertical-slide hangar blast gates (`broadside_port_door`, `broadside_stbd_door`) + `_c.glb`
      - 7 heavy capital twin-railgun turret specs (`prow/mid/aft_port/stbd` + `stern_spine`)
    """
    ship_id = "bastion_v7"
    ue_base = ue_dir.rstrip("/")

    def _mesh(part_name: str) -> str:
        return f"{ue_base}/SM_{ship_id}_{part_name}"

    def _glb(part_name: str) -> str:
        return f"parts/{ship_id}_{part_name}.glb"

    parts: list[V7PartSpec] = [
        # Bow & Stern Through-Deck Hangar Split Blast Gates (as-built OPEN in flank pockets -> slide inward to seal!)
        V7PartSpec(
            name="hangar_bow_door_port",
            category="hangar_gate",
            drive="hangar_bow",
            ue_static_mesh=_mesh("hangar_bow_door_port"),
            glb_relpath=_glb("hangar_bow_door_port"),
            collider_glb=f"parts/{ship_id}_hangar_bow_door_port_c.glb",
            collision_mode="block_simple",
            window=(0.0, 1.0),
            slide=[0.0, +8.95, 0.0],
        ),
        V7PartSpec(
            name="hangar_bow_door_stbd",
            category="hangar_gate",
            drive="hangar_bow",
            ue_static_mesh=_mesh("hangar_bow_door_stbd"),
            glb_relpath=_glb("hangar_bow_door_stbd"),
            collider_glb=f"parts/{ship_id}_hangar_bow_door_stbd_c.glb",
            collision_mode="block_simple",
            window=(0.0, 1.0),
            slide=[0.0, -8.95, 0.0],
        ),
        V7PartSpec(
            name="hangar_stern_door_port",
            category="hangar_gate",
            drive="hangar_stern",
            ue_static_mesh=_mesh("hangar_stern_door_port"),
            glb_relpath=_glb("hangar_stern_door_port"),
            collider_glb=f"parts/{ship_id}_hangar_stern_door_port_c.glb",
            collision_mode="block_simple",
            window=(0.0, 1.0),
            slide=[0.0, +8.95, 0.0],
        ),
        V7PartSpec(
            name="hangar_stern_door_stbd",
            category="hangar_gate",
            drive="hangar_stern",
            ue_static_mesh=_mesh("hangar_stern_door_stbd"),
            glb_relpath=_glb("hangar_stern_door_stbd"),
            collider_glb=f"parts/{ship_id}_hangar_stern_door_stbd_c.glb",
            collision_mode="block_simple",
            window=(0.0, 1.0),
            slide=[0.0, -8.95, 0.0],
        ),
        # Broadside Hangar Blast Gates (as-built OPEN in upper transom -> slide down to seal!)
        V7PartSpec(
            name="broadside_port_door",
            category="hangar_gate",
            drive="hangar_broadside",
            ue_static_mesh=_mesh("broadside_port_door"),
            glb_relpath=_glb("broadside_port_door"),
            collider_glb=f"parts/{ship_id}_broadside_port_door_c.glb",
            collision_mode="block_simple",
            window=(0.0, 1.0),
            slide=[0.0, 0.0, -3.65],
        ),
        V7PartSpec(
            name="broadside_stbd_door",
            category="hangar_gate",
            drive="hangar_broadside",
            ue_static_mesh=_mesh("broadside_stbd_door"),
            glb_relpath=_glb("broadside_stbd_door"),
            collider_glb=f"parts/{ship_id}_broadside_stbd_door_c.glb",
            collision_mode="block_simple",
            window=(0.0, 1.0),
            slide=[0.0, 0.0, -3.65],
        ),
    ]

    # 6 Capital Ventral Landing Gear Pads
    for ltag in ("fwd", "mid", "aft"):
        for side_tag in ("port", "stbd"):
            g_name = f"gear_{ltag}_{side_tag}"
            parts.append(
                V7PartSpec(
                    name=g_name,
                    category="gear_strut",
                    drive="gear",
                    ue_static_mesh=_mesh(g_name),
                    glb_relpath=_glb(g_name),
                    collision_mode="none",
                    window=(0.20, 1.0),
                    slide=[0.0, 0.0, 2.60],
                )
            )

    turrets: list[V7TurretSplitSpec] = _build_turret_split_specs_for_ship(ship_id)

    return {
        "ship_id": ship_id,
        "articulation_schema_version": ARTICULATION_SCHEMA_VERSION,
        "belly_m": 6.40,
        "gear_m": 13.20,
        "ue_dir": ue_base,
        "parts": parts,
        "turrets": turrets,
    }


ALL_V7_ARTICULATION_PLAN_BUILDERS: dict[str, Callable[[], dict[str, Any]]] = {
    "wyvern_v7": build_wyvern_v7_articulation_plan,
    "shrike_v7": build_shrike_v7_articulation_plan,
    "halcyon_v7": build_halcyon_v7_articulation_plan,
    "bastion_v7": build_bastion_v7_articulation_plan,
    "kestrel_v7": build_kestrel_v7_articulation_plan,
    "sovereign_v7": build_sovereign_v7_articulation_plan,
    "nightjar_v7": build_nightjar_v7_articulation_plan,
    "foundry_v7": build_foundry_v7_articulation_plan,
}


def get_v7_articulation_plan(ship_id: str) -> dict[str, Any]:
    """Returns the canonical Schema v2 articulation plan for any of the 8 V7 hero ships."""
    if ship_id not in ALL_V7_ARTICULATION_PLAN_BUILDERS:
        raise KeyError(f"Unknown V7 ship_id {ship_id!r}; expected one of {sorted(ALL_V7_ARTICULATION_PLAN_BUILDERS)}")
    return ALL_V7_ARTICULATION_PLAN_BUILDERS[ship_id]()


def build_static_glass_part_spec(
    ship_id: str,
    ue_dir: str | None = None,
) -> V7PartSpec:
    """Constructs the canonical lightweight non-Nanite translucent glass overlay spec for a V7 ship.

    All translucent polygons (canopy/bridge/viewport/clear glass + optic lenses) are extracted out
    of the opaque Nanite static hull into `<ship>_glass.glb` -> `/Game/Art/Ships/V7/<Ship>/SM_<ship>_glass`
    (matching `ASpaceShip::HullGlassOverlay`, NOT a duplicate `Parts/SM_<ship>_glass` entry in `report["parts"]`)
    with `"drive": "static"`, `"nanite_enabled": False`, `"collision_mode": "none"`, `"asset_forward": "+X"`.
    """
    ship_ue_dir = ship_root_ue_dir(ship_id, ue_dir)

    return V7PartSpec(
        name=STATIC_GLASS_PART_NAME,
        category=STATIC_GLASS_PART_CATEGORY,
        drive="static",
        ue_static_mesh=f"{ship_ue_dir}/SM_{ship_id}_{STATIC_GLASS_PART_NAME}",
        glb_relpath=f"{ship_id}_{STATIC_GLASS_PART_NAME}.glb",
        collision_mode="none",
        asset_forward="+X",
        nanite_enabled=False,
    )


def validate_articulation_plan(plan: dict[str, Any]) -> dict[str, Any]:
    """Offline validator verifying invariants on any V7 articulation plan."""
    errors: list[str] = []
    parts: list[V7PartSpec] = list(plan.get("parts", []))
    turrets: list[V7TurretSplitSpec] = list(plan.get("turrets", []))

    belly_m = float(plan.get("belly_m", 0.0) or 0.0)
    gear_m = float(plan.get("gear_m", 0.0) or 0.0)
    if belly_m <= 0.0:
        errors.append(f"belly_m must be > 0, got {belly_m}")
    if gear_m <= belly_m:
        errors.append(f"gear_m ({gear_m}) must exceed belly_m ({belly_m})")
    if not parts:
        errors.append("plan must define at least 1 articulated part")

    seen_names: set[str] = set()
    for p in parts:
        if not p.name or p.name in seen_names:
            errors.append(f"duplicate or empty part name: {p.name!r}")
        seen_names.add(p.name)
        if p.drive not in VALID_DRIVES:
            errors.append(f"{p.name}: invalid drive {p.drive!r}")
        if p.collision_mode not in VALID_COLLISION_MODES:
            errors.append(f"{p.name}: invalid collision_mode {p.collision_mode!r}")
        if p.asset_forward != "+X":
            errors.append(f"{p.name}: asset_forward must be '+X', got {p.asset_forward!r}")
        if not p.ue_static_mesh.startswith("/Game/Art/Ships/"):
            errors.append(f"{p.name}: ue_static_mesh must start with /Game/Art/Ships/, got {p.ue_static_mesh!r}")
        if not (0.0 <= p.window[0] < p.window[1] <= 1.0):
            errors.append(f"{p.name}: invalid window {p.window!r}")
        if p.category == "ramp":
            if p.collision_mode != "walkable_complex" or not p.collider_glb:
                errors.append(f"{p.name}: ramp must pair walkable_complex collider_glb")
        if p.category in ("hangar_gate", "airlock_hatch"):
            if p.collision_mode != "block_simple" or not p.collider_glb:
                errors.append(f"{p.name}: {p.category} must pair block_simple collider_glb")
        if p.category == STATIC_GLASS_PART_CATEGORY or p.drive == "static":
            if p.nanite_enabled:
                errors.append(f"{p.name}: translucent static glass sub-mesh must set nanite_enabled=False")
            if p.collision_mode != "none":
                errors.append(f"{p.name}: static glass sub-mesh must set collision_mode='none'")
        if p.aim is not None:
            if p.frame is None:
                errors.append(f"{p.name}: aim part missing orthonormal frame")
            else:
                fx = tuple(p.frame["x"])
                fy = tuple(p.frame["y"])
                fz = tuple(p.frame["z"])
                for ax_name, ax in (("x", fx), ("y", fy), ("z", fz)):
                    if abs(_v_len(ax) - 1.0) > 1.0e-3:
                        errors.append(f"{p.name}: frame.{ax_name} not unit length")
                if abs(_v_dot(fx, fy)) > 1.0e-3 or abs(_v_dot(fx, fz)) > 1.0e-3 or abs(_v_dot(fy, fz)) > 1.0e-3:
                    errors.append(f"{p.name}: frame axes not orthogonal")
                det = _v_dot(fx, _v_cross(fy, fz))
                if abs(det - 1.0) > 1.0e-3:
                    errors.append(f"{p.name}: frame not right-handed (det={det:.4f})")

    for p in parts:
        if p.parent and p.parent not in seen_names:
            errors.append(f"{p.name}: unknown parent {p.parent!r}")

    for t in turrets:
        if t.asset_forward != "+X":
            errors.append(f"turret {t.name}: asset_forward must be '+X'")
        if len(t.muzzles_m) < 1:
            errors.append(f"turret {t.name}: must define at least 1 muzzle")
        if t.slew_deg_per_s <= 0.0:
            errors.append(f"turret {t.name}: slew_deg_per_s must be positive")
        if not t.gunner_station:
            errors.append(f"turret {t.name}: missing gunner_station")
        if not t.base_mesh or not t.base_mesh.startswith("/Game/Art/Ships/V7/") or not t.base_mesh.endswith("_base"):
            errors.append(f"turret {t.name}: invalid or empty base_mesh {t.base_mesh!r}")
        if not t.guns_mesh or not t.guns_mesh.startswith("/Game/Art/Ships/V7/") or not t.guns_mesh.endswith("_guns"):
            errors.append(f"turret {t.name}: invalid or empty guns_mesh {t.guns_mesh!r}")

    return {
        "ship_id": plan.get("ship_id", ""),
        "valid": len(errors) == 0,
        "errors": errors,
        "belly_m": belly_m,
        "gear_m": gear_m,
        "part_count": len(parts),
        "turret_count": len(turrets),
        "collider_count": sum(1 for p in parts if p.collider_glb),
        "walkable_collider_count": sum(1 for p in parts if p.collider_glb and p.collision_mode == "walkable_complex"),
    }


# ---------------------------------------------------------------------------
# Wave 3A Tier-3 AAA Articulated Ship Exterior Geometry Enrichment Engine
# ---------------------------------------------------------------------------
# Upgrades all 40 builder-backed articulated exterior sub-parts across all 8 V7
# hero ships (boarding ramps, landing gear bay doors, hydraulic pistons, hangar
# blast gates, canopy frames, service/airlock hatches & boarding ladders) to
# AAA Star-Citizen Tier-3 Nanite density (`10,000-32,000 tris`) while strictly
# preserving exact hinge pivots, stowed bounding envelopes & zero glass leaks.

_V7_RAMP_GEOM: dict[tuple[str, str], dict[str, Any]] = {
    ("wyvern_v7", "ramp_main"): {
        "center": (-8.95, 0.0, -0.725),
        "rot": (0.0, -math.atan2(1.45, 4.34), 0.0),
        "length": math.hypot(4.34, 1.45),
        "width": 2.38,
        "z_top": 0.00,
        "z_bot": -0.13,
        "curb_y": 1.12,
        "curb_z_top": 0.10,
        "piston_x": 0.46,
    },
    ("halcyon_v7", "stern_ramp"): {
        "center": (-19.525, 0.0, -1.425),
        "rot": (0.0, math.atan2(-2.85, 6.05), 0.0),
        "length": math.hypot(6.05, 2.85),
        "width": 4.40,
        "z_top": 0.00,
        "z_bot": -0.24,
        "curb_y": 2.08,
        "curb_z_top": 0.18,
        "piston_x": -0.78,
    },
    ("nightjar_v7", "ventral_drop_ramp"): {
        "center": (-12.90, 0.0, -0.92),
        "rot": (0.0, -math.atan2(1.75, 5.00), 0.0),
        "length": math.hypot(5.00, 1.75),
        "width": 3.62,
        "z_top": 0.08,
        "z_bot": -0.08,
        "curb_y": 1.72,
        "curb_z_top": 0.19,
        "piston_x": -0.16,
    },
    ("sovereign_v7", "ramp_salvage"): {
        "center": (-18.575, 0.0, -1.69),
        "rot": (0.0, math.atan2(-3.26, 6.15), 0.0),
        "length": math.hypot(6.15, 3.26),
        "width": 4.45,
        "z_top": 0.09,
        "z_bot": -0.09,
        "curb_y": 2.12,
        "curb_z_top": 0.27,
        "piston_x": -0.04,
    },
    ("foundry_v7", "aft_cargo_ramp"): {
        "center": (-26.45, 0.0, -1.96),
        "rot": (0.0, -math.atan2(3.80, 7.90), 0.0),
        "length": math.hypot(7.90, 3.80),
        "width": 5.20,
        "z_top": 0.12,
        "z_bot": -0.12,
        "curb_y": 2.48,
        "curb_z_top": 0.28,
        "piston_x": -0.32,
    },
}

_V7_GEAR_DOOR_GEOM: dict[tuple[str, str], list[dict[str, Any]]] = {
    ("wyvern_v7", "gear_nose_door_port"): [
        {"center": (+7.45, +0.54, -0.56), "rot": (math.radians(+32.0), 0.0, 0.0), "size": (1.18, 0.050, 0.34), "inner_y": -1.0},
    ],
    ("wyvern_v7", "gear_nose_door_stbd"): [
        {"center": (+7.45, -0.54, -0.56), "rot": (math.radians(-32.0), 0.0, 0.0), "size": (1.18, 0.050, 0.34), "inner_y": +1.0},
    ],
    ("wyvern_v7", "gear_port_door_in"): [
        {"center": (-2.20, +2.55, -0.62), "rot": (math.radians(+16.0), 0.0, 0.0), "size": (1.68, 0.065, 0.54), "inner_y": +1.0},
    ],
    ("wyvern_v7", "gear_port_door_out"): [
        {"center": (-2.20, +3.75, -0.62), "rot": (math.radians(-16.0), 0.0, 0.0), "size": (1.68, 0.065, 0.54), "inner_y": -1.0},
    ],
    ("wyvern_v7", "gear_stbd_door_in"): [
        {"center": (-2.20, -2.55, -0.62), "rot": (math.radians(-16.0), 0.0, 0.0), "size": (1.68, 0.065, 0.54), "inner_y": -1.0},
    ],
    ("wyvern_v7", "gear_stbd_door_out"): [
        {"center": (-2.20, -3.75, -0.62), "rot": (math.radians(+16.0), 0.0, 0.0), "size": (1.68, 0.065, 0.54), "inner_y": +1.0},
    ],
    ("shrike_v7", "gear_nose_door"): [
        {"center": (+3.75, +0.44, -0.44), "rot": (math.radians(+34.0), 0.0, 0.0), "size": (1.02, 0.042, 0.28), "inner_y": -1.0},
        {"center": (+3.75, -0.44, -0.44), "rot": (math.radians(-34.0), 0.0, 0.0), "size": (1.02, 0.042, 0.28), "inner_y": +1.0},
    ],
    ("shrike_v7", "gear_port_door"): [
        {"center": (-3.05, +1.30, -0.46), "rot": (math.radians(+28.0), 0.0, 0.0), "size": (1.18, 0.045, 0.34), "inner_y": +1.0},
        {"center": (-3.05, +2.22, -0.46), "rot": (math.radians(-28.0), 0.0, 0.0), "size": (1.18, 0.045, 0.34), "inner_y": -1.0},
    ],
    ("shrike_v7", "gear_stbd_door"): [
        {"center": (-3.05, -2.22, -0.46), "rot": (math.radians(+28.0), 0.0, 0.0), "size": (1.18, 0.045, 0.34), "inner_y": +1.0},
        {"center": (-3.05, -1.30, -0.46), "rot": (math.radians(-28.0), 0.0, 0.0), "size": (1.18, 0.045, 0.34), "inner_y": -1.0},
    ],
    ("sovereign_v7", "gear_fore_port_door"): [
        {"center": (+7.80, +6.92, -1.46), "rot": (0.0, 0.0, 0.0), "size": (2.96, 0.140, 2.16), "inner_y": -1.0},
    ],
    ("sovereign_v7", "gear_fore_stbd_door"): [
        {"center": (+7.80, -6.92, -1.46), "rot": (0.0, 0.0, 0.0), "size": (2.96, 0.140, 2.16), "inner_y": +1.0},
    ],
    ("sovereign_v7", "gear_aft_port_door"): [
        {"center": (-11.20, +7.42, -1.46), "rot": (0.0, 0.0, 0.0), "size": (2.96, 0.140, 2.16), "inner_y": -1.0},
    ],
    ("sovereign_v7", "gear_aft_stbd_door"): [
        {"center": (-11.20, -7.42, -1.46), "rot": (0.0, 0.0, 0.0), "size": (2.96, 0.140, 2.16), "inner_y": +1.0},
    ],
}

_V7_HANGAR_GATE_GEOM: dict[tuple[str, str], dict[str, Any]] = {
    ("bastion_v7", "hangar_bow_door_port"): {
        "center": (+48.0, +13.65, 4.45), "rot": (0.0, 0.0, 0.0), "size": (0.86, 9.40, 8.80),
        "thick_axis": "X", "outer_sign": +1.0, "lead_side": -1.0,
    },
    ("bastion_v7", "hangar_bow_door_stbd"): {
        "center": (+48.0, -13.65, 4.45), "rot": (0.0, 0.0, 0.0), "size": (0.86, 9.40, 8.80),
        "thick_axis": "X", "outer_sign": +1.0, "lead_side": +1.0,
    },
    ("bastion_v7", "hangar_stern_door_port"): {
        "center": (-54.0, +13.65, 4.45), "rot": (0.0, 0.0, 0.0), "size": (0.86, 9.40, 8.80),
        "thick_axis": "X", "outer_sign": -1.0, "lead_side": -1.0,
    },
    ("bastion_v7", "hangar_stern_door_stbd"): {
        "center": (-54.0, -13.65, 4.45), "rot": (0.0, 0.0, 0.0), "size": (0.86, 9.40, 8.80),
        "thick_axis": "X", "outer_sign": -1.0, "lead_side": +1.0,
    },
    ("bastion_v7", "broadside_port_door"): {
        "center": (+14.5, +27.2, +8.80), "rot": (0.0, 0.0, math.radians(-14.0)), "size": (8.80, 0.72, 3.65),
        "thick_axis": "Y", "outer_sign": +1.0, "lead_side": -1.0,
    },
    ("bastion_v7", "broadside_stbd_door"): {
        "center": (+14.5, -27.2, +8.80), "rot": (0.0, 0.0, math.radians(+14.0)), "size": (8.80, 0.72, 3.65),
        "thick_axis": "Y", "outer_sign": -1.0, "lead_side": -1.0,
    },
}

_V7_PISTON_BARREL_R: dict[tuple[str, str], float] = {
    ("wyvern_v7", "ramp_piston_port"): 0.068,
    ("wyvern_v7", "ramp_piston_stbd"): 0.068,
    ("halcyon_v7", "ramp_piston_port"): 0.140,
    ("halcyon_v7", "ramp_piston_stbd"): 0.140,
    ("shrike_v7", "service_hatch_piston_aft"): 0.024,
    ("shrike_v7", "service_hatch_piston_fwd"): 0.024,
    ("nightjar_v7", "ramp_piston_port"): 0.068,
    ("nightjar_v7", "ramp_piston_stbd"): 0.068,
    ("sovereign_v7", "ramp_piston_port"): 0.115,
    ("sovereign_v7", "ramp_piston_stbd"): 0.115,
    ("foundry_v7", "ramp_piston_port"): 0.125,
    ("foundry_v7", "ramp_piston_stbd"): 0.125,
}


def _safe_tier3_adapter(builder: Any) -> _t3.Tier3Adapter:
    """Wraps any V7 ship builder in a slot-validated `Tier3Adapter` (zero translucent glass,
    and remaps `emi_red` -> `aw_emi_crimson` on Aurelian builders so every slot is native)."""
    kind = _t3.detect_builder_kind(builder)
    override: dict[str, str] | None = None
    if kind == "aurelian_ship":
        override = {
            "emi_red": "aw_emi_crimson",
            "emi_amber": "aw_emi_amber_warn",
            "emi_green": "aw_emi_emerald",
        }
    return _t3.Tier3Adapter(builder, palette=override)


def _clear_builder_geometry(builder: Any) -> None:
    """Safely clears existing BMesh geometry on a ShipKitBuilder (e.g. before replacing basic
    smooth piston cylinders with multi-stage Tier-3 hydraulic actuators + braided hoses)."""
    buckets = getattr(builder, "buckets", None)
    if isinstance(buckets, dict):
        for bm in buckets.values():
            free_fn = getattr(bm, "free", None)
            if callable(free_fn):
                free_fn()
        buckets.clear()


def enrich_boarding_ramp(
    builder: Any,
    geom: dict[str, Any],
) -> list[str]:
    """Upgrades a V7 boarding ramp to AAA Star-Citizen Tier-3 quality (`18,000-32,000 tris`)
    strictly inside its existing local ramp envelope (zero stowed roof/belly protrusion)."""
    a = _safe_tier3_adapter(builder)
    L = float(geom["length"])
    W = float(geom["width"])
    z_top = float(geom["z_top"])
    z_bot = float(geom["z_bot"])
    thick = max(0.10, z_top - z_bot)
    curb_y = float(geom["curb_y"])
    curb_z_top = float(geom["curb_z_top"])
    piston_x = float(geom["piston_x"])
    usable_w = max(1.20, curb_y * 2.0 - 0.24)

    a.push_tr(tuple(geom["center"]), tuple(geom["rot"]))

    # 1. Anti-slip diamond / slat deck traction ribs + recessed wear channels (strictly <= z_top + 0.015)
    n_slats = max(8, min(14, int(round(L / 0.52))))
    for si in range(n_slats):
        sx = -L * 0.44 + (L * 0.86) * (si / max(1, n_slats - 1))
        a.chamfer_box(
            (sx, 0.0, z_top + 0.008),
            (0.048, usable_w * 0.94, 0.014),
            cut=0.004,
            mat="gunmetal" if si % 2 == 0 else "frame",
            bucket="fine",
        )
        # Diagonal anti-slip chevron diamond tread bars flanking centerline
        for sy in (-1.0, 1.0):
            a.box(
                (sx, sy * usable_w * 0.26, z_top + 0.012),
                (0.022, usable_w * 0.24, 0.007),
                mat="chrome",
                bucket="raw",
                rot=(0.0, 0.0, sy * math.radians(22.0)),
            )
    # Recessed longitudinal drainage / tire-guide wear grooves
    for sy in (-1.0, 1.0):
        a.box((0.0, sy * (usable_w * 0.44), z_top + 0.003), (L * 0.88, 0.048, 0.006), mat="dark", bucket="fine")

    # 2. Four flush deck tie-down D-ring pockets (`add_tie_down_d_ring_recess`)
    d_size = max(0.18, min(0.28, W * 0.085))
    d_depth = max(0.030, min(0.046, thick * 0.34))
    d_ring_r = d_size * 0.28
    for dx_f in (-0.28, +0.20):
        for sy in (-1.0, 1.0):
            _t3.add_tie_down_d_ring_recess(
                a,
                center=(L * dx_f, sy * (usable_w * 0.34), z_top + 0.006),
                size=d_size,
                depth=d_depth,
                ring_r=d_ring_r,
            )

    # 3. Heavy machined hinge knuckles & through-pins along +X hinge edge (`add_hinge_knuckle_pin`)
    knuckle_r = max(0.024, min(0.042, thick * 0.24))
    hinge_len = max(0.30, min(0.56, W * 0.16))
    hinge_z = z_bot * 0.38 + z_top * 0.62
    for sy in (-1.0, 1.0):
        _t3.add_hinge_knuckle_pin(
            a,
            center=(L * 0.465, sy * (W * 0.30), hinge_z),
            length=hinge_len,
            leaf_w=min(0.11, L * 0.03),
            leaf_t=max(0.014, thick * 0.10),
            knuckle_r=knuckle_r,
            knuckles=3,
            rot=(math.pi * 0.5, 0.0, 0.0),
        )

    # 4. Structural underside box-girder spine + transverse stiffener ribs + gussets (`add_gusset_bracket_rib`)
    girder_h = min(0.032, thick * 0.22)
    z_girder = z_bot - girder_h * 0.45
    for sy in (-1.0, 1.0):
        a.chamfer_box(
            (0.0, sy * (usable_w * 0.32), z_girder),
            (L * 0.86, max(0.09, W * 0.045), girder_h),
            cut=0.008,
            mat="dark",
            bucket="mech",
        )
    for ti in range(5):
        tx = -L * 0.38 + (L * 0.76) * (ti / 4.0)
        a.chamfer_box(
            (tx, 0.0, z_girder),
            (max(0.07, L * 0.018), usable_w * 0.92, girder_h * 0.90),
            cut=0.006,
            mat="frame",
            bucket="mech",
        )
    # Pair of low-profile underside structural gusset brackets (lying flat in XY plane -> zero Z bloat!)
    g_len = max(0.24, min(0.42, W * 0.11))
    for sy in (-1.0, 1.0):
        _t3.add_gusset_bracket_rib(
            a,
            center=(L * 0.22, sy * (usable_w * 0.30), z_bot - 0.008),
            length=g_len,
            height=g_len * 0.78,
            thick=max(0.018, girder_h * 0.72),
            flange_w=max(0.030, girder_h * 1.05),
            lightening_holes=1,
            rot=(sy * math.pi * 0.5, 0.0, math.pi),
        )

    # 5. Side safety bumper curbs with hazard chevron plates & forged hydraulic clevis anchor brackets
    for sy in (-1.0, 1.0):
        # Segmented armored bumper blocks & hazard warning plates along curb flank
        for bi in range(4):
            bx = -L * 0.34 + (L * 0.68) * (bi / 3.0)
            a.chamfer_box(
                (bx, sy * (curb_y + 0.015), curb_z_top * 0.55),
                (L * 0.16, 0.055, max(0.055, curb_z_top * 0.52)),
                cut=0.008,
                mat="frame" if bi % 2 == 0 else "gunmetal",
                bucket="mech",
            )
            a.box(
                (bx, sy * (curb_y - 0.055), curb_z_top * 0.86),
                (L * 0.13, 0.022, 0.016),
                mat="hazard",
                bucket="raw",
            )
        # Forged hydraulic piston clevis yoke & bolted anchor pad at piston attachment station
        c_w = max(0.14, min(0.24, W * 0.06))
        for dx_ear in (-c_w * 0.36, +c_w * 0.36):
            a.chamfer_box(
                (piston_x + dx_ear, sy * (curb_y - 0.02), curb_z_top + 0.018),
                (c_w * 0.24, 0.095, 0.068),
                cut=0.006,
                mat="gunmetal",
                bucket="mech",
            )
        a.cylinder(
            (piston_x, sy * (curb_y - 0.02), curb_z_top + 0.024),
            max(0.018, c_w * 0.13),
            c_w * 1.08,
            mat="chrome",
            segs=16,
            bucket="smooth",
            rot=(0.0, math.pi * 0.5, 0.0),
        )

    # 6. Beveled threshold toe-plate lip with articulated hinge pins at -X ground edge
    lip_x = -L * 0.482
    a.chamfer_box(
        (lip_x, 0.0, z_top - thick * 0.18),
        (max(0.16, min(0.28, L * 0.045)), W * 0.94, max(0.032, thick * 0.28)),
        cut=0.009,
        mat="chrome",
        bucket="mech",
    )
    for ti in range(4):
        ly = -W * 0.36 + (W * 0.72) * (ti / 3.0)
        a.cylinder(
            (lip_x + 0.06, ly, z_top - thick * 0.10),
            max(0.012, thick * 0.10),
            max(0.10, W * 0.05),
            mat="dark",
            segs=14,
            bucket="smooth",
            rot=(math.pi * 0.5, 0.0, 0.0),
        )
        a.box(
            (lip_x - 0.02, ly, z_top - thick * 0.04),
            (max(0.09, L * 0.022), max(0.06, W * 0.03), 0.008),
            mat="hazard",
            bucket="raw",
        )

    a.pop_xform()
    return [
        "anti_slip_deck_slats",
        "add_tie_down_d_ring_recess",
        "add_hinge_knuckle_pin",
        "add_gusset_bracket_rib",
        "clevis_yoke_curbs",
        "beveled_toe_plate",
    ]


def enrich_gear_bay_door(
    builder: Any,
    leaves: list[dict[str, Any]],
) -> list[str]:
    """Upgrades V7 landing gear bay doors to AAA Star-Citizen Tier-3 quality (`12,000-22,000 tris`)
    with inner waffle stiffener frames, rubber pressure seals, hinge knuckles, actuator lugs,
    rivet seam strips & bolted inspection panels."""
    a = _safe_tier3_adapter(builder)
    multi_leaf = len(leaves) > 1
    for leaf in leaves:
        sx, sy, sz = (float(v) for v in leaf["size"])
        inner_y = float(leaf["inner_y"])
        outer_y = -inner_y
        a.push_tr(tuple(leaf["center"]), tuple(leaf["rot"]))

        # 1. Interior structural waffle / ribbed stiffener frame on inner door face
        rib_t = max(0.012, min(0.034, sy * 0.38))
        y_in = inner_y * (sy * 0.50 + rib_t * 0.36)
        frame_w = max(0.024, min(0.09, min(sx, sz) * 0.09))
        # Perimeter inner structural channel frame
        for ez in (-1.0, 1.0):
            a.chamfer_box((0.0, y_in, ez * (sz * 0.44 - frame_w * 0.5)), (sx * 0.90, rib_t, frame_w), cut=0.004, mat="dark", bucket="mech")
        for ex in (-1.0, 1.0):
            a.chamfer_box((ex * (sx * 0.45 - frame_w * 0.5), y_in, 0.0), (frame_w, rib_t, sz * 0.86), cut=0.004, mat="dark", bucket="mech")
        # Transverse & horizontal waffle ribs + circular stamped lightening collars
        n_ribs = 3 if sx < 1.8 else 5
        for ri in range(n_ribs):
            rx = -sx * 0.32 + (sx * 0.64) * (ri / max(1, n_ribs - 1))
            a.chamfer_box((rx, y_in, 0.0), (frame_w * 0.72, rib_t * 0.92, sz * 0.80), cut=0.003, mat="frame", bucket="fine")
        a.chamfer_box((0.0, y_in, 0.0), (sx * 0.84, rib_t * 0.82, frame_w * 0.72), cut=0.003, mat="frame", bucket="fine")
        # Lightening boss rings in waffle bays
        for bx in (-sx * 0.18, +sx * 0.18):
            lr = max(0.025, min(0.095, min(sx, sz) * 0.14))
            a.ring(
                (bx, y_in + inner_y * rib_t * 0.35, -sz * 0.14),
                lr,
                lr * 0.66,
                max(0.008, rib_t * 0.55),
                mat="gunmetal",
                segs=16,
                bucket="fine",
                rot=(math.pi * 0.5, 0.0, 0.0),
            )

        # 2. Perimeter rubber pressure gasket seal around all 4 edges
        seal_t = max(0.010, min(0.026, sy * 0.28))
        for ez in (-1.0, 1.0):
            a.box((0.0, 0.0, ez * (sz * 0.50 + seal_t * 0.30)), (sx * 0.98, sy * 0.84, seal_t), mat="rubber", bucket="smooth")
        for ex in (-1.0, 1.0):
            a.box((ex * (sx * 0.50 + seal_t * 0.30), 0.0, 0.0), (seal_t, sy * 0.84, sz * 0.98), mat="rubber", bucket="smooth")

        # 3. Machined hinge knuckles along top hinge edge (`add_hinge_knuckle_pin`, pin along X)
        hinge_xs = (0.0,) if multi_leaf else (-sx * 0.28, +sx * 0.28)
        for hx in hinge_xs:
            _t3.add_hinge_knuckle_pin(
                a,
                center=(hx, inner_y * sy * 0.28, sz * 0.48),
                length=max(0.16, min(0.36, sx * 0.18)),
                leaf_w=max(0.045, min(0.095, sz * 0.16)),
                leaf_t=max(0.010, sy * 0.22),
                knuckle_r=max(0.014, min(0.032, sy * 0.32)),
                knuckles=3,
                rot=(0.0, math.pi * 0.5, 0.0),
            )

        # 4. Hydraulic actuator lug bracket (`add_gusset_bracket_rib` on inner face)
        if not multi_leaf or leaf is leaves[0]:
            lug_l = max(0.12, min(0.28, sz * 0.24))
            _t3.add_gusset_bracket_rib(
                a,
                center=(0.0, y_in, sz * 0.18),
                length=lug_l,
                height=lug_l * 0.76,
                thick=max(0.014, sy * 0.24),
                flange_w=max(0.038, sy * 0.65),
                lightening_holes=1,
                rot=(0.0, 0.0, math.pi * 0.5 if inner_y > 0 else -math.pi * 0.5),
            )

        # 5. Outer face rivet seam strip (`add_rivet_seam_strip`) & bolted inspection panel (`add_recessed_hex_bolt_plate`)
        y_out = outer_y * (sy * 0.50 + 0.002)
        _t3.add_rivet_seam_strip(
            a,
            p0=(-sx * 0.42, y_out, 0.0),
            p1=(+sx * 0.42, y_out, 0.0),
            width=max(0.034, min(0.062, sz * 0.11)),
            thick=max(0.006, min(0.012, sy * 0.14)),
            pitch=max(0.085, sx / 9.0),
            rivet_r=max(0.004, min(0.008, sy * 0.08)),
            up=(0.0, outer_y, 0.0),
        )
        if not multi_leaf or leaf is leaves[0]:
            pw = max(0.18, min(0.42, sx * 0.24))
            ph = max(0.12, min(0.32, sz * 0.34))
            _t3.add_recessed_hex_bolt_plate(
                a,
                center=(sx * 0.18, y_out, -sz * 0.08),
                width=pw,
                height=ph,
                thick=max(0.008, min(0.018, sy * 0.18)),
                cols=2,
                rows=2,
                bolt_r=max(0.006, min(0.012, pw * 0.035)),
                rot=(-outer_y * math.pi * 0.5, 0.0, 0.0),
            )

        a.pop_xform()
    return [
        "waffle_stiffener_frame",
        "perimeter_rubber_gasket",
        "add_hinge_knuckle_pin",
        "add_gusset_bracket_rib",
        "add_rivet_seam_strip",
        "add_recessed_hex_bolt_plate",
    ]


def enrich_hangar_blast_gate(
    builder: Any,
    geom: dict[str, Any],
) -> list[str]:
    """Upgrades Bastion V7's massive bow/stern & broadside hangar blast gates (`18,000-25,000 tris`)
    with inner structural waffle girders, perimeter pressure gaskets, ERA blast armor tiles,
    bolted inspection panels, hydraulic drive gussets & recessed emergency latches."""
    a = _safe_tier3_adapter(builder)
    sx, sy, sz = (float(v) for v in geom["size"])
    thick_axis = str(geom["thick_axis"])
    outer_sign = float(geom["outer_sign"])
    inner_sign = -outer_sign

    a.push_tr(tuple(geom["center"]), tuple(geom["rot"]))
    # Normalize into a canonical gate frame where local Y is thickness (outer = -Y, inner = +Y),
    # local X is horizontal span `span_w`, and local Z is vertical height `span_h`!
    if thick_axis == "X":
        # Rotate so canonical -Y maps to `outer_sign * +X`:
        # Rz(+90) maps -Y -> +X; Rz(-90) maps -Y -> -X!
        a.push_tr((0.0, 0.0, 0.0), (0.0, 0.0, outer_sign * math.pi * 0.5))
        span_w, gate_t, span_h = sy, sx, sz
    else:
        # Canonical -Y maps to `outer_sign * +Y`: if outer_sign == +1, rotate 180 deg around Z!
        a.push_tr((0.0, 0.0, 0.0), (0.0, 0.0, math.pi if outer_sign > 0 else 0.0))
        span_w, gate_t, span_h = sx, sy, sz

    y_out = -gate_t * 0.50
    y_in = +gate_t * 0.50

    # 1. Inner hangar face heavy structural waffle stiffener grid
    rib_d = min(0.11, gate_t * 0.15)
    for rz_f in (-0.32, 0.0, +0.32):
        a.chamfer_box((0.0, y_in + rib_d * 0.35, span_h * rz_f), (span_w * 0.90, rib_d, max(0.18, span_h * 0.04)), cut=0.025, mat="dark", bucket="mech")
    for rx_f in (-0.34, -0.11, +0.11, +0.34):
        a.chamfer_box((span_w * rx_f, y_in + rib_d * 0.35, 0.0), (max(0.18, span_w * 0.03), rib_d, span_h * 0.88), cut=0.025, mat="frame", bucket="mech")
    # Diagonal X-bracing struts across center structural bays
    for sx_b in (-1.0, 1.0):
        a.beam((sx_b * span_w * 0.34, y_in + rib_d * 0.50, -span_h * 0.30), (sx_b * span_w * 0.11, y_in + rib_d * 0.50, +span_h * 0.30), 0.10, 0.07, mat="gunmetal", bucket="mech")

    # 2. Heavy perimeter airlock rubber pressure gasket seal around all 4 gate edges
    seal_w = 0.09
    for ez in (-1.0, 1.0):
        a.box((0.0, 0.0, ez * (span_h * 0.50 + seal_w * 0.25)), (span_w * 0.99, gate_t * 0.78, seal_w), mat="rubber", bucket="smooth")
    for ex in (-1.0, 1.0):
        a.box((ex * (span_w * 0.50 + seal_w * 0.25), 0.0, 0.0), (seal_w, gate_t * 0.78, span_h * 0.99), mat="rubber", bucket="smooth")

    # 3. Twin sloped ballistic reactive armor blast tiles on exterior (-Y) face
    tile_w = min(2.40, span_w * 0.28)
    tile_h = min(1.85, span_h * 0.32)
    for sx_t in (-0.22, +0.22):
        _t3.add_ballistic_reactive_armor_tile(
            a,
            center=(span_w * sx_t, y_out - 0.04, 0.0),
            width=tile_w,
            height=tile_h,
            thick=0.14,
        )

    # 4. Inner face bolted hydraulic maintenance inspection plate + recessed manual emergency release latch
    _t3.add_recessed_hex_bolt_plate(
        a,
        center=(0.0, y_in + rib_d * 0.55, -span_h * 0.16),
        width=min(1.10, span_w * 0.14),
        height=min(0.85, span_h * 0.18),
        thick=0.045,
        cols=2,
        rows=2,
        bolt_r=0.022,
        rot=(-math.pi * 0.5, 0.0, 0.0),
    )
    _t3.add_compression_latch_handle(
        a,
        center=(span_w * 0.22, y_in + rib_d * 0.52, -span_h * 0.18),
        width=0.34,
        height=0.46,
        depth=0.075,
        rot=(0.0, 0.0, math.pi),
    )

    # 5. Hydraulic slide-drive actuator lug gusset + exterior rivet seam strip
    _t3.add_gusset_bracket_rib(
        a,
        center=(-span_w * 0.34, y_in + rib_d * 0.45, span_h * 0.34),
        length=min(0.68, span_w * 0.09),
        height=min(0.56, span_h * 0.12),
        thick=0.055,
        flange_w=0.14,
        lightening_holes=1,
        rot=(0.0, 0.0, math.pi * 0.5),
    )
    _t3.add_rivet_seam_strip(
        a,
        p0=(-span_w * 0.42, y_out - 0.008, span_h * 0.28),
        p1=(+span_w * 0.42, y_out - 0.008, span_h * 0.28),
        width=0.12,
        thick=0.024,
        pitch=0.58,
        rivet_r=0.014,
        up=(0.0, -1.0, 0.0),
    )

    a.pop_xform()
    a.pop_xform()
    return [
        "waffle_stiffener_grid",
        "perimeter_rubber_gasket",
        "add_ballistic_reactive_armor_tile",
        "add_recessed_hex_bolt_plate",
        "add_compression_latch_handle",
        "add_gusset_bracket_rib",
        "add_rivet_seam_strip",
    ]


def enrich_hydraulic_piston(
    builder: Any,
    plen: float,
    barrel_r: float,
) -> list[str]:
    """Replaces basic smooth piston cylinders with a Tier-3 multi-stage telescoping hydraulic
    actuator (`10,000-16,000 tris`): chrome stages, wiper seals, end clevis knuckles, bleed
    nipples, barrel tie-rod manifold collars & braided hydraulic flex hoses (`+X` canonical)."""
    _clear_builder_geometry(builder)
    a = _safe_tier3_adapter(builder)
    plen = max(0.20, float(plen))
    r = max(0.018, float(barrel_r))

    # 1. Multi-stage telescoping hydraulic piston (`add_telescoping_hydraulic_piston`, +X canonical)
    _t3.add_telescoping_hydraulic_piston(
        a,
        p0=(0.0, 0.0, 0.0),
        p1=(plen, 0.0, 0.0),
        barrel_r=r,
        extend_frac=0.44,
        stages=2,
        barrel_mat="gunmetal",
        collar_mat="accent",
        rod_mat="chrome",
        seal_mat="rubber",
    )

    # 2. Heavy machined barrel tie-rod tension bars & bolted reinforcement clamp collars
    clevis_h = min(plen * 0.14, r * 2.1)
    work_l = max(0.05, plen - 2.0 * clevis_h)
    barrel_l = work_l * 0.56
    x_bar0 = clevis_h * 0.65
    x_bar1 = x_bar0 + barrel_l

    for x_collar in (x_bar0 + barrel_l * 0.28, x_bar0 + barrel_l * 0.72):
        a.ring(
            (x_collar, 0.0, 0.0),
            r_out=r * 1.24,
            r_in=r * 1.00,
            height=max(0.022, r * 0.52),
            mat="frame",
            segs=20,
            bucket="mech",
            rot=(0.0, math.pi * 0.5, 0.0),
        )
        for bi in range(4):
            ba = bi * math.pi * 0.5 + math.pi * 0.25
            a.hex_bolt_raw(
                (x_collar, math.cos(ba) * r * 1.24, math.sin(ba) * r * 1.24),
                rot=(ba - math.pi * 0.5, 0.0, 0.0),
                radius=max(0.004, r * 0.11),
                height=max(0.005, r * 0.12),
                mat="chrome",
                washer_mat="dark",
                washer=False,
            )
    # Twin parallel external stainless tie-rods bracing cylinder bulkhead caps
    for sy in (-1.0, 1.0):
        a.tube(
            (x_bar0, sy * r * 1.14, 0.0),
            (x_bar1, sy * r * 1.14, 0.0),
            radius=max(0.005, r * 0.11),
            mat="chrome",
            segs=10,
            bucket="smooth",
        )

    # 3. Braided hydraulic supply & return flex hose loom sweeping along cylinder flank
    hose_r = max(0.006, min(0.026, r * 0.20))
    hp0 = (x_bar0 + r * 1.15, 0.0, r * 1.25)
    hp1 = (x_bar0 + barrel_l * 0.30, r * 0.55, r * 1.72)
    hp2 = (x_bar0 + barrel_l * 0.70, r * 0.55, r * 1.72)
    hp3 = (x_bar1 - r * 1.20, 0.0, r * 1.25)
    _t3.add_braided_hose_loom(
        a,
        p0=hp0,
        p1=hp1,
        p2=hp2,
        p3=hp3,
        radius=hose_r,
        strands=2,
        segs=18,
        ring_segs=10,
        n_clamps=2,
        hose_mat="rubber",
        braid_mat="gunmetal",
        clamp_mat="chrome",
        accent_mat="brass",
    )
    return [
        "add_telescoping_hydraulic_piston",
        "barrel_tie_rod_collars",
        "add_braided_hose_loom",
    ]


def enrich_canopy_frame(builder: Any) -> list[str]:
    """Upgrades Shrike V7's hinged canopy opaque sill rails & aft hinge frame with machined
    locking lugs, recessed emergency release compression latch, aft hinge knuckles & bolted
    sill rivet seams — preserving translucent `ty_canopy_glass` & 100.0% pilot sightline!"""
    a = _safe_tier3_adapter(builder)
    sill_p = [(4.12, 0.64, 0.56), (3.05, 0.76, 0.66), (1.80, 0.86, 0.74), (0.55, 0.94, 0.79)]
    sill_s = [(x, -y, z) for x, y, z in sill_p]

    # 1. Machined titanium canopy locking hooks/lugs along lower port & starboard sill rails
    for rail, sy in ((sill_p, +1.0), (sill_s, -1.0)):
        for lx, ly, lz in (
            (3.38, sy * 0.73, 0.63),
            (2.25, sy * 0.82, 0.71),
            (1.12, sy * 0.90, 0.76),
        ):
            a.chamfer_box((lx, ly - sy * 0.024, lz - 0.022), (0.11, 0.042, 0.044), cut=0.006, mat="gunmetal", bucket="mech")
            a.cylinder((lx, ly - sy * 0.030, lz - 0.028), 0.011, 0.068, mat="chrome", segs=12, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
        # Continuous perimeter rubber pressure seal bead + aerospace rivet seam strip along sill rail
        a.sweep([_t3.Vector((p[0], p[1] - sy * 0.012, p[2] - 0.036)) for p in rail], radius=0.012, ring_segs=10, mat="rubber", bucket="smooth")
        _t3.add_rivet_seam_strip(
            a,
            p0=(3.65, sy * 0.71, 0.61),
            p1=(0.75, sy * 0.94, 0.78),
            width=0.038,
            thick=0.008,
            pitch=0.34,
            rivet_r=0.005,
            up=(0.0, sy, 0.15),
        )

    # 2. Recessed external canopy rescue/release compression latch on port lower sill cheek
    _t3.add_compression_latch_handle(
        a,
        center=(2.48, +0.84, 0.68),
        width=0.14,
        height=0.12,
        depth=0.032,
        rot=(0.0, 0.0, math.pi),
        paddle_mat="hazard",
    )

    # 3. Twin heavy aft canopy hinge knuckles near rear hoop (`X = 0.55`, below pilot sightline)
    for sy in (-1.0, 1.0):
        _t3.add_hinge_knuckle_pin(
            a,
            center=(0.55, sy * 0.92, 0.79),
            length=0.20,
            leaf_w=0.065,
            leaf_t=0.012,
            knuckle_r=0.018,
            knuckles=3,
            rot=(math.pi * 0.5, 0.0, 0.0),
        )

    # 4. Bolted perimeter pressure-seal flange plate on lower rear canopy hoop collar
    _t3.add_recessed_hex_bolt_plate(
        a,
        center=(0.55, 0.0, 1.44),
        width=0.22,
        height=0.12,
        thick=0.014,
        cols=2,
        rows=2,
        bolt_r=0.008,
    )
    return [
        "canopy_sill_locking_lugs",
        "canopy_rubber_seal",
        "add_rivet_seam_strip",
        "add_compression_latch_handle",
        "add_hinge_knuckle_pin",
        "add_recessed_hex_bolt_plate",
    ]


def enrich_service_hatch(builder: Any) -> list[str]:
    """Upgrades Shrike V7's hinged port S1 service hatch (`15,000-19,000 tris`), strictly staying
    within local `z in [-0.045, +0.105]` so closed flight height stays cleanly in `[0.90, 1.30] m`."""
    a = _safe_tier3_adapter(builder)
    a.push_tr((-2.88, +0.44, 1.12), (math.radians(+52.0), 0.0, 0.0))

    # 1. Inner waffle stiffener ribs + perimeter rubber weather gasket
    for y_bar in (0.14, 0.54, 0.94):
        a.chamfer_box((0.0, y_bar, -0.022), (3.04, 0.042, 0.024), cut=0.004, mat="dark", bucket="mech")
    for x_bar in (-1.48, -0.74, 0.0, +0.74, +1.48):
        a.chamfer_box((x_bar, 0.54, -0.022), (0.042, 0.86, 0.024), cut=0.004, mat="frame", bucket="mech")
    for ey in (0.02, 1.06):
        a.box((0.0, ey, 0.020), (3.26, 0.020, 0.032), mat="rubber", bucket="smooth")
    for ex in (-1.64, +1.64):
        a.box((ex, 0.54, 0.020), (0.020, 1.04, 0.032), mat="rubber", bucket="smooth")

    # 2. Twin heavy hinge knuckles along `y = +0.02` hinge axis (pin along X)
    for hx in (-1.05, +1.05):
        _t3.add_hinge_knuckle_pin(
            a,
            center=(hx, 0.02, 0.032),
            length=0.26,
            leaf_w=0.075,
            leaf_t=0.012,
            knuckle_r=0.018,
            knuckles=3,
            rot=(0.0, math.pi * 0.5, 0.0),
        )

    # 3. Recessed external release compression latch + bolted inspection plate + rivet seam strip
    _t3.add_compression_latch_handle(
        a,
        center=(0.0, 0.96, 0.068),
        width=0.18,
        height=0.14,
        depth=0.034,
        rot=(math.pi * 0.5, 0.0, 0.0),
        paddle_mat="hazard",
    )
    _t3.add_recessed_hex_bolt_plate(
        a,
        center=(-1.05, 0.54, 0.076),
        width=0.38,
        height=0.26,
        thick=0.014,
        cols=2,
        rows=2,
        bolt_r=0.009,
    )
    _t3.add_rivet_seam_strip(
        a,
        p0=(-1.48, 0.54, 0.076),
        p1=(+1.48, 0.54, 0.076),
        width=0.052,
        thick=0.009,
        pitch=0.26,
        rivet_r=0.006,
        up=(0.0, 0.0, 1.0),
    )
    a.pop_xform()
    return [
        "waffle_stiffener_frame",
        "perimeter_rubber_gasket",
        "add_hinge_knuckle_pin",
        "add_compression_latch_handle",
        "add_recessed_hex_bolt_plate",
        "add_rivet_seam_strip",
    ]


def enrich_airlock_hatch(builder: Any) -> list[str]:
    """Upgrades Kestrel V7's hinged ventral airlock pressure hatch (`15,000-19,000 tris`) with
    inner waffle stiffener grid, pressure seal gasket, hinge knuckles, dog compression latch,
    bolted inspection plate & rivet seam strip."""
    a = _safe_tier3_adapter(builder)
    a.push_tr((+3.15, +0.05, -0.58), (0.0, math.radians(-5.0), 0.0))

    # 1. Inner (+X) structural waffle frame + perimeter airlock rubber pressure gasket
    for rz in (-0.16, -0.50, -0.84):
        a.chamfer_box((+0.060, 0.0, rz), (0.022, 1.08, 0.044), cut=0.005, mat="dark", bucket="mech")
    for ry in (-0.44, 0.0, +0.44):
        a.chamfer_box((+0.060, ry, -0.50), (0.022, 0.044, 0.86), cut=0.005, mat="frame", bucket="mech")
    for ey in (-0.61, +0.61):
        a.box((0.0, ey, -0.50), (0.088, 0.022, 0.98), mat="rubber", bucket="smooth")
    for ez in (-0.01, -0.99):
        a.box((0.0, 0.0, ez), (0.088, 1.22, 0.022), mat="rubber", bucket="smooth")

    # 2. Twin heavy hinge knuckles along `z = -0.02` hinge edge (pin along Y)
    for hy in (-0.36, +0.36):
        _t3.add_hinge_knuckle_pin(
            a,
            center=(0.0, hy, -0.02),
            length=0.24,
            leaf_w=0.075,
            leaf_t=0.014,
            knuckle_r=0.020,
            knuckles=3,
            rot=(math.pi * 0.5, 0.0, 0.0),
        )

    # 3. Recessed airlock compression dog latch + exterior bolted hatch inspection plate + rivet seam
    _t3.add_compression_latch_handle(
        a,
        center=(-0.058, 0.0, -0.74),
        width=0.18,
        height=0.22,
        depth=0.036,
        rot=(0.0, 0.0, -math.pi * 0.5),
        paddle_mat="hazard",
    )
    _t3.add_recessed_hex_bolt_plate(
        a,
        center=(-0.056, 0.0, -0.34),
        width=0.38,
        height=0.26,
        thick=0.016,
        cols=2,
        rows=2,
        bolt_r=0.009,
        rot=(0.0, -math.pi * 0.5, 0.0),
    )
    _t3.add_rivet_seam_strip(
        a,
        p0=(-0.058, -0.52, -0.50),
        p1=(-0.058, +0.52, -0.50),
        width=0.048,
        thick=0.009,
        pitch=0.18,
        rivet_r=0.006,
        up=(-1.0, 0.0, 0.0),
    )
    a.pop_xform()
    return [
        "waffle_stiffener_frame",
        "perimeter_rubber_gasket",
        "add_hinge_knuckle_pin",
        "add_compression_latch_handle",
        "add_recessed_hex_bolt_plate",
        "add_rivet_seam_strip",
    ]


def enrich_boarding_ladder(builder: Any) -> list[str]:
    """Upgrades Shrike V7's telescoping boarding ladder (`12,000-15,000 tris`) with machined
    telescoping sleeve collars, bolted anti-slip rung treads, top pivot hinge knuckles & latch."""
    a = _safe_tier3_adapter(builder)
    top_y, bot_y = +0.90, +1.38
    top_z, bot_z = +0.68, -1.18

    # 1. Telescoping machined locking collars + side gussets along both vertical rails
    for ox in (-0.21, +0.21):
        for frac in (0.28, 0.62):
            cy = bot_y + (top_y - bot_y) * frac
            cz = bot_z + (top_z - bot_z) * frac
            a.chamfer_box((+1.78 + ox, cy, cz), (0.054, 0.064, 0.072), cut=0.007, mat="gunmetal", bucket="mech")
            a.hex_bolt_raw((+1.78 + ox + (0.028 if ox > 0 else -0.028), cy, cz), rot=(0.0, math.pi * 0.5 if ox > 0 else -math.pi * 0.5, 0.0), radius=0.007, height=0.006, mat="chrome", washer_mat="dark", washer=False)

    # 2. Anti-slip serrated step tread ribs & corner mounting brackets on all 6 rungs
    for ri in range(6):
        t = (ri + 0.5) / 6.0
        ry = bot_y + (top_y - bot_y) * t
        rz = (bot_z + 0.14) + ((top_z - 0.12) - (bot_z + 0.14)) * t
        for dy_rib in (-0.018, 0.0, +0.018):
            a.box((+1.78, ry + dy_rib, rz + 0.014), (0.36, 0.008, 0.006), mat="chrome", bucket="fine")
        for sx in (-0.19, +0.19):
            a.chamfer_box((+1.78 + sx, ry, rz - 0.014), (0.026, 0.068, 0.026), cut=0.004, mat="frame", bucket="fine")

    # 3. Top cockpit sill pivot hinge knuckle + recessed release compression latch
    _t3.add_hinge_knuckle_pin(
        a,
        center=(+1.78, top_y - 0.04, top_z),
        length=0.44,
        leaf_w=0.065,
        leaf_t=0.012,
        knuckle_r=0.018,
        knuckles=3,
        rot=(0.0, math.pi * 0.5, 0.0),
    )
    _t3.add_compression_latch_handle(
        a,
        center=(+1.78, top_y + 0.04, top_z - 0.16),
        width=0.14,
        height=0.14,
        depth=0.030,
        rot=(0.0, 0.0, math.pi),
        paddle_mat="hazard",
    )
    return [
        "telescoping_rail_collars",
        "anti_slip_rung_treads",
        "add_hinge_knuckle_pin",
        "add_compression_latch_handle",
    ]


def enrich_v7_articulated_part_builder(
    ship_id: str,
    part_name: str,
    spec: V7PartSpec,
    builder: Any,
) -> dict[str, Any]:
    """Dispatches Tier-3 AAA geometry enrichment for any articulated V7 ship exterior sub-part
    strictly before `builder.finish(mats)`. Works cleanly both inside Blender 5.2 and offline."""
    key = (ship_id, part_name)
    cat = spec.category
    assemblies: list[str] = []

    if cat == "ramp" and key in _V7_RAMP_GEOM:
        assemblies = enrich_boarding_ramp(builder, _V7_RAMP_GEOM[key])
    elif cat == "gear_door" and key in _V7_GEAR_DOOR_GEOM:
        assemblies = enrich_gear_bay_door(builder, _V7_GEAR_DOOR_GEOM[key])
    elif cat == "hangar_gate" and key in _V7_HANGAR_GATE_GEOM:
        assemblies = enrich_hangar_blast_gate(builder, _V7_HANGAR_GATE_GEOM[key])
    elif cat in ("ramp_piston", "service_piston") and spec.aim is not None:
        plen = piston_length_m(spec.aim["from"], spec.aim["to"])
        barrel_r = _V7_PISTON_BARREL_R.get(key, 0.085)
        assemblies = enrich_hydraulic_piston(builder, plen=plen, barrel_r=barrel_r)
    elif cat == "canopy" and ship_id == "shrike_v7":
        assemblies = enrich_canopy_frame(builder)
    elif cat == "service_hatch" and ship_id == "shrike_v7":
        assemblies = enrich_service_hatch(builder)
    elif cat == "airlock_hatch" and ship_id == "kestrel_v7":
        assemblies = enrich_airlock_hatch(builder)
    elif cat == "ladder" and ship_id == "shrike_v7":
        assemblies = enrich_boarding_ladder(builder)

    return {
        "ship_id": ship_id,
        "part_name": part_name,
        "category": cat,
        "enriched": len(assemblies) > 0,
        "sub_assemblies": assemblies,
    }


# ---------------------------------------------------------------------------
# Blender 5.2 Zero-Triangle-Loss Sub-Part Partitioner
# ---------------------------------------------------------------------------

class V7PartPartitioner:
    """Collects and exports articulated V7 ship sub-parts with exact triangle conservation."""

    def __init__(
        self,
        ship_id_or_plan: str | dict[str, Any],
        out_dir: str,
        plan: dict[str, Any] | None = None,
    ) -> None:
        if isinstance(ship_id_or_plan, dict):
            resolved_plan = ship_id_or_plan
            resolved_ship_id = str(resolved_plan.get("ship_id", "") or "")
            if not resolved_ship_id:
                raise ValueError("V7PartPartitioner(plan, out_dir): plan dict missing non-empty 'ship_id'")
        else:
            if plan is None:
                raise TypeError("V7PartPartitioner(ship_id, out_dir, plan) requires 'plan' when arg 1 is ship_id")
            resolved_ship_id = str(ship_id_or_plan)
            resolved_plan = plan
        self.ship_id = resolved_ship_id
        self.out_dir = str(out_dir)
        self.plan = resolved_plan
        self.specs: dict[str, V7PartSpec] = {p.name: p for p in resolved_plan.get("parts", [])}
        self._dynamic_specs: list[V7PartSpec] = []
        self.buckets: dict[str, list[Any]] = {}
        self.colliders: dict[str, list[Any]] = {}
        self.glass_objs: list[Any] = []
        self.glass_spec: V7PartSpec | None = None
        self._glass_extracted: bool = False
        self._glass_extraction_summary: dict[str, Any] | None = None

    def add_object(self, part_name: str, obj: Any) -> Any:
        """Assigns an already-isolated Blender object to an articulated part bucket."""
        if part_name not in self.specs:
            raise KeyError(f"V7PartPartitioner[{self.ship_id}]: unknown part bucket '{part_name}'")
        self.buckets.setdefault(part_name, []).append(obj)
        return obj

    def add_builder(
        self,
        part_name: str,
        builder: Any,
        mats: dict[str, Any],
        uv_proj_fn: Callable[[Any], None] | None = None,
    ) -> Any:
        """Enriches a dedicated ShipKitBuilder with Tier-3 AAA detail, finishes it, applies
        optional UV projection, and stores the resulting object in the articulated part bucket."""
        if not _HAS_BLENDER:
            raise RuntimeError("V7PartPartitioner.add_builder requires Blender 5.2 runtime")
        if part_name not in self.specs:
            raise KeyError(f"V7PartPartitioner[{self.ship_id}]: unknown part bucket '{part_name}'")
        enrich_v7_articulated_part_builder(self.ship_id, part_name, self.specs[part_name], builder)
        obj = builder.finish(mats)
        if uv_proj_fn is not None and getattr(obj, "data", None) is not None:
            uv_proj_fn(obj.data)
        return self.add_object(part_name, obj)

    def add_collider_object(self, part_name: str, col_obj: Any) -> Any:
        """Registers a paired moving collision mesh (`_c.glb`) for a ramp or blast gate."""
        if part_name not in self.specs:
            raise KeyError(f"V7PartPartitioner[{self.ship_id}]: unknown collider bucket '{part_name}'")
        self.colliders.setdefault(part_name, []).append(col_obj)
        return col_obj

    def all_part_objects(self) -> list[Any]:
        """Returns every articulated visual mesh object (+ extracted static glass for audits)."""
        flat: list[Any] = []
        for part_objs in self.buckets.values():
            flat.extend(part_objs)
        flat.extend(self.glass_objs)
        return flat

    @staticmethod
    def _mat_name(mat: Any) -> str:
        if mat is None:
            return ""
        if isinstance(mat, str):
            return mat
        return str(getattr(mat, "name", "") or "")

    @classmethod
    def collect_material_slots(cls, obj_list: list[Any]) -> list[str]:
        """Returns sorted unique material slot names across all MESH objects in `obj_list`."""
        names: set[str] = set()
        for ob in obj_list:
            if getattr(ob, "type", None) != "MESH" or getattr(ob, "data", None) is None:
                continue
            for m in getattr(ob.data, "materials", ()) or ():
                mn = cls._mat_name(m)
                if mn:
                    names.add(mn)
        return sorted(names)

    @staticmethod
    def count_tris(obj_list: list[Any]) -> int:
        total = 0
        for ob in obj_list:
            if getattr(ob, "type", None) == "MESH" and getattr(ob, "data", None) is not None:
                data = ob.data
                calc_fn = getattr(data, "calc_loop_triangles", None)
                if callable(calc_fn):
                    calc_fn()
                    total += len(data.loop_triangles)
                elif hasattr(data, "faces"):
                    total += sum(int(f.get("tris", 1)) for f in data.faces)
        return total

    @staticmethod
    def _commit_split_mesh(mesh: Any, bm: Any, slots: list[Any]) -> None:
        """Install slots before copying faces. Blender clears polygon IDs with the slots.

        Calling materials.clear() *after* to_mesh() reduced the whole Wyvern airframe
        to the first (ceramic white) material while leaving its slot list intact.
        Keep the compacted face indices on the independent BMesh until the destination
        slots are complete and check the actual polygons before exporting either half.
        """
        expected = {f.material_index for f in bm.faces}
        try:
            mesh.materials.clear()
            for material in slots:
                mesh.materials.append(material)
            bm.to_mesh(mesh)
        finally:
            bm.free()
        mesh.update()
        if expected != {p.material_index for p in mesh.polygons}:
            raise RuntimeError(f"Glass partition lost face material IDs on {mesh.name}")
        mesh.calc_loop_triangles()

    @classmethod
    def _split_blender_obj_translucent(
        cls,
        ob: Any,
        glass_slot_indices: set[int],
        *,
        glass_obj_name: str,
    ) -> tuple[Any | None, int, int, int]:
        """Separates translucent polygons out of a Blender `bpy.types.Object` via `bmesh`.

        Returns `(glass_obj_or_None, pre_tris, post_opaque_tris, post_glass_tris)` while
        compacting material slots on BOTH meshes so `ob.data.materials` retains strictly
        ZERO translucent material slots and exact zero-triangle-loss is guaranteed.
        """
        # Ensure single-user mesh data before mutating in place so instanced/shared
        # data-blocks (e.g. port/starboard symmetric windows or monitors) each emit
        # their own world-positioned glass copy with exact zero-triangle-loss!
        if getattr(ob.data, "users", 1) > 1:
            ob.data = ob.data.copy()
        me = ob.data
        me.calc_loop_triangles()
        pre_tris = len(me.loop_triangles)
        orig_mats = list(me.materials)

        bm_probe = bmesh.new()
        bm_probe.from_mesh(me)
        bm_probe.faces.ensure_lookup_table()
        glass_face_count = sum(1 for f in bm_probe.faces if f.material_index in glass_slot_indices)
        bm_probe.free()

        glass_ob = None
        post_glass_tris = 0

        if glass_face_count > 0:
            glass_me = me.copy()
            glass_me.name = f"{glass_obj_name}_mesh"
            glass_ob = bpy.data.objects.new(glass_obj_name, glass_me)
            glass_ob.matrix_world = ob.matrix_world.copy()
            bpy.context.scene.collection.objects.link(glass_ob)

            bm_g = bmesh.new()
            bm_g.from_mesh(glass_me)
            bm_g.faces.ensure_lookup_table()
            non_glass_faces = [f for f in bm_g.faces if f.material_index not in glass_slot_indices]
            if non_glass_faces:
                bmesh.ops.delete(bm_g, geom=non_glass_faces, context="FACES")
            bm_g.verts.ensure_lookup_table()
            loose_g = [v for v in bm_g.verts if not v.link_faces]
            if loose_g:
                bmesh.ops.delete(bm_g, geom=loose_g, context="VERTS")
            bm_g.faces.ensure_lookup_table()

            used_g_indices = sorted({f.material_index for f in bm_g.faces if 0 <= f.material_index < len(orig_mats)})
            g_remap = {old_idx: new_idx for new_idx, old_idx in enumerate(used_g_indices)}
            for f in bm_g.faces:
                f.material_index = g_remap.get(f.material_index, 0)
            cls._commit_split_mesh(glass_me, bm_g, [orig_mats[i] for i in used_g_indices])
            post_glass_tris = len(glass_me.loop_triangles)

        # Strip translucent polygons & ALL translucent material slots from the static hull mesh
        bm_o = bmesh.new()
        bm_o.from_mesh(me)
        bm_o.faces.ensure_lookup_table()
        del_glass_faces = [f for f in bm_o.faces if f.material_index in glass_slot_indices]
        if del_glass_faces:
            bmesh.ops.delete(bm_o, geom=del_glass_faces, context="FACES")
        bm_o.verts.ensure_lookup_table()
        loose_o = [v for v in bm_o.verts if not v.link_faces]
        if loose_o:
            bmesh.ops.delete(bm_o, geom=loose_o, context="VERTS")
        bm_o.faces.ensure_lookup_table()

        kept_o_indices = [idx for idx in range(len(orig_mats)) if idx not in glass_slot_indices]
        o_remap = {old_idx: new_idx for new_idx, old_idx in enumerate(kept_o_indices)}
        for f in bm_o.faces:
            f.material_index = o_remap.get(f.material_index, 0)
        cls._commit_split_mesh(me, bm_o, [orig_mats[i] for i in kept_o_indices])
        post_opaque_tris = len(me.loop_triangles)

        return glass_ob, pre_tris, post_opaque_tris, post_glass_tris

    @classmethod
    def _split_duck_obj_translucent(
        cls,
        ob: Any,
        glass_slot_indices: set[int],
        *,
        glass_obj_name: str,
    ) -> tuple[Any | None, int, int, int]:
        """Pure-Python equivalent of `_split_blender_obj_translucent` for offline unit tests."""
        # Ensure single-user mesh data before mutating in place so instanced/shared
        # data-blocks (e.g. port/starboard symmetric windows or monitors) each emit
        # their own world-positioned glass copy with exact zero-triangle-loss!
        if getattr(ob.data, "users", 1) > 1:
            ob.data = ob.data.copy()
        me = ob.data
        orig_mats = list(me.materials)
        orig_faces = list(me.faces)
        pre_tris = sum(int(f.get("tris", 1)) for f in orig_faces)

        glass_faces_raw = [dict(f) for f in orig_faces if int(f.get("material_index", 0)) in glass_slot_indices]
        opaque_faces_raw = [dict(f) for f in orig_faces if int(f.get("material_index", 0)) not in glass_slot_indices]

        glass_ob = None
        post_glass_tris = 0
        if glass_faces_raw:
            used_g_indices = sorted({int(f.get("material_index", 0)) for f in glass_faces_raw})
            g_remap = {old_idx: new_idx for new_idx, old_idx in enumerate(used_g_indices)}
            remapped_g = [
                {**f, "material_index": g_remap[int(f.get("material_index", 0))]}
                for f in glass_faces_raw
            ]
            glass_mats = [orig_mats[idx] for idx in used_g_indices]
            glass_me = type(me)(materials=glass_mats, faces=remapped_g)
            glass_ob = type(ob)(name=glass_obj_name, data=glass_me)
            post_glass_tris = sum(int(f.get("tris", 1)) for f in remapped_g)

        kept_o_indices = [idx for idx in range(len(orig_mats)) if idx not in glass_slot_indices]
        o_remap = {old_idx: new_idx for new_idx, old_idx in enumerate(kept_o_indices)}
        me.faces[:] = [
            {**f, "material_index": o_remap[int(f.get("material_index", 0))]}
            for f in opaque_faces_raw
        ]
        me.materials[:] = [orig_mats[idx] for idx in kept_o_indices]
        post_opaque_tris = sum(int(f.get("tris", 1)) for f in me.faces)
        return glass_ob, pre_tris, post_opaque_tris, post_glass_tris

    def extract_translucent_glass_bucket(
        self,
        static_objs: list[Any],
        ship_id: str | None = None,
    ) -> dict[str, Any]:
        """Scans `static_objs` for translucent glass slots, separates ONLY those polygons into a
        dedicated non-Nanite `canopy_glass` sub-mesh (`parts/<ship>_glass.glb` -> `SM_<ship>_glass`),
        and guarantees `static_objs` retains ZERO translucent material slots with zero triangle loss.
        """
        if self._glass_extracted and self._glass_extraction_summary is not None:
            return dict(self._glass_extraction_summary)

        resolved_ship_id = str(ship_id or self.ship_id)
        glass_spec = build_static_glass_part_spec(resolved_ship_id, ue_dir=self.plan.get("ue_dir"))
        tris_before = self.count_tris(static_objs)

        extracted_objs: list[Any] = []
        extracted_slot_names: set[str] = set()
        extracted_tris_total = 0
        kept_static_objs: list[Any] = []
        objects_modified = 0

        for ob in list(static_objs):
            if getattr(ob, "type", None) != "MESH" or getattr(ob, "data", None) is None:
                kept_static_objs.append(ob)
                continue

            mats = list(getattr(ob.data, "materials", ()) or ())
            glass_slot_indices = {
                idx for idx, m in enumerate(mats) if is_translucent_glass_material(self._mat_name(m))
            }
            if not glass_slot_indices:
                kept_static_objs.append(ob)
                continue

            objects_modified += 1
            for idx in glass_slot_indices:
                mn = self._mat_name(mats[idx])
                if mn:
                    extracted_slot_names.add(mn)

            glass_obj_name = f"{resolved_ship_id}_glass_{len(extracted_objs)}"
            is_real_blender_obj = _HAS_BLENDER and isinstance(ob, bpy.types.Object)
            if is_real_blender_obj:
                glass_ob, pre_t, post_o_t, post_g_t = self._split_blender_obj_translucent(
                    ob, glass_slot_indices, glass_obj_name=glass_obj_name
                )
            else:
                glass_ob, pre_t, post_o_t, post_g_t = self._split_duck_obj_translucent(
                    ob, glass_slot_indices, glass_obj_name=glass_obj_name
                )

            if post_o_t + post_g_t != pre_t:
                raise RuntimeError(
                    f"V7PartPartitioner[{resolved_ship_id}] translucent glass split triangle loss on "
                    f"'{getattr(ob, 'name', '<unnamed>')}': opaque({post_o_t}) + glass({post_g_t}) != before({pre_t})"
                )

            if glass_ob is not None and post_g_t > 0:
                extracted_objs.append(glass_ob)
                extracted_tris_total += post_g_t

            if post_o_t > 0:
                kept_static_objs.append(ob)
            elif is_real_blender_obj:
                # Entire object was translucent glass -> remove emptied shell from static hull scene
                me_empty = ob.data
                bpy.data.objects.remove(ob, do_unlink=True)
                if me_empty is not None and me_empty.users == 0:
                    bpy.data.meshes.remove(me_empty)

        static_objs[:] = kept_static_objs
        tris_after = self.count_tris(static_objs)
        if tris_after + extracted_tris_total != tris_before:
            raise RuntimeError(
                f"V7PartPartitioner[{resolved_ship_id}] glass extraction ZERO-TRIANGLE-LOSS FAILED: "
                f"static_after({tris_after}) + glass({extracted_tris_total}) != static_before({tris_before})"
            )

        remaining_slots = self.collect_material_slots(static_objs)
        remaining_translucent = find_translucent_material_slots(remaining_slots)
        if remaining_translucent:
            raise RuntimeError(
                f"V7PartPartitioner[{resolved_ship_id}] static hull STILL contains translucent material "
                f"slots after glass extraction: {remaining_translucent}"
            )

        if extracted_objs:
            # Keep extracted static hull glass strictly as a dedicated companion HullGlassOverlay
            # (`<ship>_glass.glb` -> `/Game/Art/Ships/V7/<Ship>/SM_<ship>_glass`), NEVER duplicating
            # a `Parts/SM_<ship>_glass` entry into `self.buckets` / `report["parts"]`!
            self.glass_spec = glass_spec
            self.glass_objs.extend(extracted_objs)

        summary: dict[str, Any] = {
            "ship_id": resolved_ship_id,
            "part_name": glass_spec.name if extracted_objs else None,
            "category": glass_spec.category,
            "drive": glass_spec.drive,
            "nanite_enabled": False,
            "collision_mode": glass_spec.collision_mode,
            "asset_forward": glass_spec.asset_forward,
            "ue_static_mesh": glass_spec.ue_static_mesh if extracted_objs else None,
            "glb": glass_spec.glb_relpath if extracted_objs else None,
            "objects_modified": objects_modified,
            "extracted_objects": len(extracted_objs),
            "extracted_triangles": extracted_tris_total,
            "extracted_material_slots": sorted(extracted_slot_names),
            "static_hull_tris_before": tris_before,
            "static_hull_tris_after": tris_after,
            "remaining_translucent_slots": remaining_translucent,
            "zero_translucent_on_static_hull": True,
            "triangle_conservation_pass": True,
        }
        self._glass_extracted = True
        self._glass_extraction_summary = summary
        return dict(summary)

    def _iter_all_specs(self) -> list[V7PartSpec]:
        seen: set[str] = set()
        ordered: list[V7PartSpec] = []
        for spec in list(self.plan.get("parts", [])) + list(self._dynamic_specs):
            if spec.name not in seen:
                seen.add(spec.name)
                ordered.append(spec)
        return ordered

    def export_all(
        self,
        static_objs: list[Any],
        *,
        expected_total_tris: int | None = None,
        extract_glass: bool = True,
    ) -> dict[str, Any]:
        """Exports the non-destructive opaque split static hull (`<ship>_hull_static.glb`), companion
        non-Nanite static glass overlay (`<ship>_glass.glb` -> `/Game/Art/Ships/V7/<Ship>/SM_<ship>_glass`),
        and every articulated sub-part GLB (+ optional `_c.glb`), preserving monolithic `<ship>.glb`
        intact and proving strict zero triangle loss."""
        if not _HAS_BLENDER:
            raise RuntimeError("V7PartPartitioner.export_all requires Blender 5.2 runtime")

        os.makedirs(self.out_dir, exist_ok=True)

        glass_summary: dict[str, Any] | None = None
        if extract_glass:
            glass_summary = self.extract_translucent_glass_bucket(static_objs, self.ship_id)

        # 1. Non-destructively export the 100%-opaque split static hull to `<ship>_hull_static.glb`
        #    (NEVER overwriting monolithic `<ship>.glb` on disk!).
        static_hull_glb_rel = f"{self.ship_id}{STATIC_HULL_GLB_SUFFIX}"
        static_hull_glb_abs = os.path.join(self.out_dir, static_hull_glb_rel)
        export_objs_glb(static_objs, static_hull_glb_abs)
        static_hull_glb_info = inspect_glb_materials(static_hull_glb_abs)
        if isinstance(static_hull_glb_info, dict):
            recheck_mats = [str(m) for m in static_hull_glb_info.get("materials", [])]
            leaked = find_translucent_material_slots(recheck_mats)
            if leaked:
                raise RuntimeError(
                    f"V7PartPartitioner[{self.ship_id}]: split static hull GLB "
                    f"{static_hull_glb_abs} still has translucent slots: {leaked}"
                )

        # 2. Export companion non-Nanite static glass overlay (`<ship>_glass.glb`) when extracted
        #    -> imported to `/Game/Art/Ships/V7/<Ship>/SM_<ship>_glass` (matching SpaceShip::HullGlassOverlay),
        #    NOT duplicated into `report["parts"]`!
        glass_tris = 0
        hull_glass_glb_rel: str | None = None
        hull_glass_ue_mesh: str | None = None
        if self.glass_spec is not None and self.glass_objs:
            glass_tris = self.count_tris(self.glass_objs)
            if glass_tris <= 0:
                raise RuntimeError(f"V7PartPartitioner[{self.ship_id}]: extracted static glass has 0 triangles!")
            hull_glass_glb_rel = self.glass_spec.glb_relpath
            hull_glass_ue_mesh = self.glass_spec.ue_static_mesh
            glass_glb_abs = os.path.join(self.out_dir, hull_glass_glb_rel)
            os.makedirs(os.path.dirname(glass_glb_abs) or self.out_dir, exist_ok=True)
            export_objs_glb(self.glass_objs, glass_glb_abs)

        # 3. Export all real articulated moving sub-part buckets (`parts/<ship>_<part>.glb` + `_c.glb`)
        parts_dir = os.path.join(self.out_dir, "parts")
        os.makedirs(parts_dir, exist_ok=True)

        static_tris = self.count_tris(static_objs)
        parts_tris_total = 0
        part_tris_by_name: dict[str, int] = {}
        articulated_entries: list[dict[str, Any]] = []
        exported_part_specs: list[dict[str, Any]] = []

        for spec in self._iter_all_specs():
            bucket_objs = self.buckets.get(spec.name, [])
            if not bucket_objs:
                continue
            b_tris = self.count_tris(bucket_objs)
            if b_tris <= 0:
                raise RuntimeError(f"V7PartPartitioner[{self.ship_id}]: part '{spec.name}' has 0 triangles!")
            part_tris_by_name[spec.name] = b_tris
            parts_tris_total += b_tris

            glb_abs = os.path.join(self.out_dir, spec.glb_relpath)
            os.makedirs(os.path.dirname(glb_abs), exist_ok=True)
            export_objs_glb(bucket_objs, glb_abs)
            glb_meta = inspect_glb_materials(glb_abs)

            imp_entry = spec.to_import_entry()
            imp_entry["triangles"] = b_tris
            imp_entry["material_count"] = len(glb_meta.get("materials", [])) if isinstance(glb_meta, dict) else 0

            col_objs = self.colliders.get(spec.name, [])
            if spec.collider_glb and col_objs:
                col_abs = os.path.join(self.out_dir, spec.collider_glb)
                os.makedirs(os.path.dirname(col_abs), exist_ok=True)
                export_objs_glb(col_objs, col_abs)
                imp_entry["collider_triangles"] = self.count_tris(col_objs)

            articulated_entries.append(imp_entry)
            exported_part_specs.append(spec.to_report_dict(include_ue_mesh=True))

        combined_tris = static_tris + glass_tris + parts_tris_total
        conservation_ok = (expected_total_tris is None) or (combined_tris == expected_total_tris)
        if not conservation_ok:
            raise RuntimeError(
                f"V7PartPartitioner[{self.ship_id}] ZERO-TRIANGLE-LOSS FAILED: "
                f"static({static_tris}) + glass({glass_tris}) + parts({parts_tris_total}) "
                f"= {combined_tris} != expected({expected_total_tris})"
            )

        remaining_static_translucent = find_translucent_material_slots(self.collect_material_slots(static_objs))
        return {
            "articulation_schema_version": ARTICULATION_SCHEMA_VERSION,
            "split_parts_exported": True,
            "static_hull_glb": static_hull_glb_rel,
            "static_hull_ue_static_mesh": get_static_hull_ue_mesh(self.ship_id, self.plan.get("ue_dir")),
            "static_hull_glb_info": static_hull_glb_info,
            "hull_glass_glb": hull_glass_glb_rel,
            "hull_glass_ue_static_mesh": hull_glass_ue_mesh,
            "hull_glass_triangles": glass_tris,
            "static_hull_triangles": static_tris,
            "articulated_parts_triangles": parts_tris_total,
            "combined_triangles": combined_tris,
            "triangle_conservation_pass": conservation_ok,
            "static_hull_zero_translucent_pass": len(remaining_static_translucent) == 0,
            "static_hull_translucent_slots": remaining_static_translucent,
            "glass_extraction": glass_summary,
            "part_triangles": part_tris_by_name,
            "articulated_parts": articulated_entries,
            "parts_report_entries": exported_part_specs,
        }


# ---------------------------------------------------------------------------
# Offline CLI Dry-Run & Validation Entrypoint
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Validate all 8 V7 ship sub-part articulation plans offline.")
    ap.add_argument("--dry-run", action="store_true", help="Validate all 8 V7 hero ship articulation plans.")
    args = ap.parse_args(argv)

    plans = [builder() for builder in ALL_V7_ARTICULATION_PLAN_BUILDERS.values()]
    results = [validate_articulation_plan(p) for p in plans]
    all_valid = all(r["valid"] for r in results) and len(results) == 8

    summary = {
        "schema_version": ARTICULATION_SCHEMA_VERSION,
        "dry_run": bool(args.dry_run),
        "all_valid": all_valid,
        "valid_ships": sum(1 for r in results if r["valid"]),
        "total_ships": len(results),
        "total_parts": sum(int(r["part_count"]) for r in results),
        "total_turrets": sum(int(r["turret_count"]) for r in results),
        "total_colliders": sum(int(r["collider_count"]) for r in results),
        "ships": results,
    }
    print(json.dumps(summary, indent=2))
    return 0 if all_valid else 1


if __name__ == "__main__":
    raise SystemExit(main())
