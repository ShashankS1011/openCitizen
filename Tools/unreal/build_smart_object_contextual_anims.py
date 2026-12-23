#!/usr/bin/env python3
"""Idempotent UE 5.8 Editor Python Builder for Phase B Contextual Animation Scenes & Motion-Warping Sync Points.

Usage inside UE 5.8 Editor (Linux/macOS/Win64 via `cloud_ue.py script`):
    UnrealEditor-Cmd SpaceGame.uproject -run=pythonscript \
        -script=Tools/unreal/build_smart_object_contextual_anims.py

Usage offline (pure Python 3 pre-flight validation & dry-run report):
    python3 Tools/unreal/build_smart_object_contextual_anims.py --offline-validate
    python3 Tools/unreal/build_smart_object_contextual_anims.py --dry-run --out Saved/Reports/contextual_anim_build_report.json

Capabilities (100% idempotent, non-destructive):
  1. Reads `Content/Animation/SmartObjects/prop_interaction_registry.json` (`49` prop defs,
     `33,981` live galaxy slots) and `Content/Animation/SmartObjects/metahuman_anim_manifest.json`
     (`18` slot recipes, `4` RigLogic moods).
  2. Builds & validates the exact 5-point MotionWarping sync-point layout for every one of the
     `18` `slot_kind` recipes (`EntryWarpTarget`, `SeatOrActionPivot`, `HandIKLeft`, `HandIKRight`,
     `ExitWarpTarget`) plus Paired-Conversation Sync Rules across all 6 social families
     (`diner_booth`, `bar_counter`, `plaza_bench`, `floor_cushions`, `lounge_seating`, `dining_table`).
  3. In UE 5.8 Editor mode, idempotently creates/updates `/Game/Animation/Contextual/CA_<slot_kind>`
     assets, writes `Saved/Reports/contextual_anim_build_report.json`, and prints the canonical
     `[script] done` sentinel for `Tools/cloud_ue.py script`.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import struct
import sys
from pathlib import Path
from typing import Any

try:
    import unreal  # type: ignore[import-not-found]

    HAS_UNREAL = True
except ImportError:
    unreal = None
    HAS_UNREAL = False


REPO_ROOT = Path(__file__).resolve().parents[2]
CONTENT_DIR = REPO_ROOT / "Content"
REGISTRY_PATH = CONTENT_DIR / "Animation" / "SmartObjects" / "prop_interaction_registry.json"
MANIFEST_PATH = CONTENT_DIR / "Animation" / "SmartObjects" / "metahuman_anim_manifest.json"
CAST_PATH = CONTENT_DIR / "MetaHumans" / "cast.json"
DEFAULT_REPORT_PATH = REPO_ROOT / "Saved" / "Reports" / "phase_b_contextual_anims_report.json"

CONTEXTUAL_ANIM_FOLDER = "/Game/Animation/Contextual"
FACIAL_MOODS_FOLDER = "/Game/Animation/MetaHuman/FacialMoods"

# Exact 13 locked Seam B official UE 5.8 MetaHuman DNA RigLogic expression controls (0 ARKit typos!).
OFFICIAL_13_RIGLOGIC_MOOD_CURVES: tuple[str, ...] = (
    "CTRL_expressions_mouthCornerPullL",
    "CTRL_expressions_mouthCornerPullR",
    "CTRL_expressions_mouthCornerDepressL",
    "CTRL_expressions_mouthCornerDepressR",
    "CTRL_expressions_browRaiseInL",
    "CTRL_expressions_browRaiseInR",
    "CTRL_expressions_browDownL",
    "CTRL_expressions_browDownR",
    "CTRL_expressions_eyeCheekRaiseL",
    "CTRL_expressions_eyeCheekRaiseR",
    "CTRL_expressions_mouthPressU",
    "CTRL_expressions_eyeSquintInnerL",
    "CTRL_expressions_eyeSquintInnerR",
)

EXPECTED_FACIAL_MOOD_ASSETS: dict[str, str] = {
    "Neutral": f"{FACIAL_MOODS_FOLDER}/PA_MH_Mood_Neutral",
    "Cheerful": f"{FACIAL_MOODS_FOLDER}/PA_MH_Mood_Cheerful",
    "Defensive": f"{FACIAL_MOODS_FOLDER}/PA_MH_Mood_Defensive",
    "Angry": f"{FACIAL_MOODS_FOLDER}/PA_MH_Mood_Angry",
}

# Walk-in hollow vehicle/cab enclosures naturally place passenger entry stands inside their
# interior aisle rather than outside the outer vehicle hull.
# Faults of the model: the lift's panel looks at the doors with 35 cm between them, and its user would stand in it. The game gives such places to nobody.
KNOWN_WITHOUT_ROOM: frozenset[str] = frozenset({"mktr_panoramic_turbolift_car_4m.lift_control_panel"})
WALK_IN_ENCLOSURE_FAMILIES: frozenset[str] = frozenset({"elevator_cab", "transit_vehicle"})

REQUIRED_SYNC_POINTS: tuple[str, ...] = (
    "EntryWarpTarget",
    "SeatOrActionPivot",
    "HandIKLeft",
    "HandIKRight",
    "ExitWarpTarget",
)

# Canonical local geometry templates (metres) for the 3 ship-cockpit/station slot kinds whose
# live coordinates come from V7 ship report `stations[]` rather than `props[]`.
SHIP_STATION_CANONICAL_LOCAL_GEOM: dict[str, dict[str, Any]] = {
    "sit_pilot_helm": {
        "bounds_min_m": [-0.45, -0.45, 0.0],
        "bounds_max_m": [0.45, 0.45, 1.25],
        "entry_stand_local_m": [0.0, -0.82, 0.0],
        "seat_hip_local_m": [0.0, 0.0, 0.46],
        "facing_local": [0.0, 1.0, 0.0],
        "hand_ik_left_local_m": [-0.26, 0.42, 0.82],
        "hand_ik_right_local_m": [0.26, 0.42, 0.82],
        "warp_duration_sec": 0.72,
    },
    "sit_engineering_chair": {
        "bounds_min_m": [-0.42, -0.42, 0.0],
        "bounds_max_m": [0.42, 0.42, 1.22],
        "entry_stand_local_m": [0.0, -0.78, 0.0],
        "seat_hip_local_m": [0.0, 0.0, 0.48],
        "facing_local": [0.0, 1.0, 0.0],
        "hand_ik_left_local_m": [-0.18, 0.44, 0.76],
        "hand_ik_right_local_m": [0.18, 0.44, 0.76],
        "warp_duration_sec": 0.68,
    },
    "sit_turret_gunner": {
        "bounds_min_m": [-0.46, -0.46, 0.0],
        "bounds_max_m": [0.46, 0.46, 1.28],
        "entry_stand_local_m": [0.0, -0.84, 0.0],
        "seat_hip_local_m": [0.0, 0.0, 0.50],
        "facing_local": [0.0, 1.0, 0.0],
        "hand_ik_left_local_m": [-0.24, 0.40, 0.86],
        "hand_ik_right_local_m": [0.24, 0.40, 0.86],
        "warp_duration_sec": 0.75,
    },
}

# Paired-conversation synchronization rules across all 6 social furniture families.
PAIRED_CONVERSATION_SYNC_RULES: dict[str, dict[str, Any]] = {
    "diner_booth": {
        "family": "diner_booth",
        "primary_geometry": "opposite_across_table",
        "require_opposite_facing": True,
        "max_opposite_facing_dot": -0.7,
        "min_knee_table_clearance_m": 0.12,
        "max_hand_contact_error_mm": 4.0,
        "eye_line_target": "PartnerHeadEyes",
        "max_head_yaw_deg": 28.0,
        "supported_moods": ["Neutral", "Cheerful", "Defensive", "Angry"],
        "sync_gestures_on_mood_change": True,
    },
    "bar_counter": {
        "family": "bar_counter",
        "primary_geometry": "opposite_counter_and_adjacent_stools",
        "require_opposite_facing": True,
        "max_opposite_facing_dot": -0.7,
        "min_knee_table_clearance_m": 0.12,
        "max_hand_contact_error_mm": 4.0,
        "eye_line_target": "BartenderOrAdjacentPatronEyes",
        "max_head_yaw_deg": 45.0,
        "supported_moods": ["Neutral", "Cheerful", "Defensive", "Angry"],
        "sync_gestures_on_mood_change": True,
    },
    "plaza_bench": {
        "family": "plaza_bench",
        "primary_geometry": "side_by_side_linear",
        "require_opposite_facing": False,
        "min_side_by_side_facing_dot": 0.7,
        "min_knee_table_clearance_m": 0.0,
        "max_hand_contact_error_mm": 4.5,
        "eye_line_target": "AdjacentNeighborEyes",
        "max_head_yaw_deg": 42.0,
        "supported_moods": ["Neutral", "Cheerful", "Defensive", "Angry"],
        "sync_gestures_on_mood_change": True,
    },
    "floor_cushions": {
        "family": "floor_cushions",
        "primary_geometry": "opposite_and_radial_circle",
        "require_opposite_facing": True,
        "max_opposite_facing_dot": -0.7,
        "min_knee_table_clearance_m": 0.10,
        "max_hand_contact_error_mm": 4.0,
        "eye_line_target": "CirclePartnerEyes",
        "max_head_yaw_deg": 48.0,
        "supported_moods": ["Neutral", "Cheerful", "Defensive", "Angry"],
        "sync_gestures_on_mood_change": True,
    },
    "lounge_seating": {
        "family": "lounge_seating",
        "primary_geometry": "side_by_side_curved",
        "require_opposite_facing": False,
        "min_side_by_side_facing_dot": 0.7,
        "min_knee_table_clearance_m": 0.0,
        "max_hand_contact_error_mm": 4.0,
        "eye_line_target": "AdjacentLoungePartnerEyes",
        "max_head_yaw_deg": 38.0,
        "supported_moods": ["Neutral", "Cheerful", "Defensive", "Angry"],
        "sync_gestures_on_mood_change": True,
    },
    "dining_table": {
        "family": "dining_table",
        "primary_geometry": "opposite_across_table",
        "require_opposite_facing": True,
        "max_opposite_facing_dot": -0.7,
        "min_knee_table_clearance_m": 0.12,
        "max_hand_contact_error_mm": 4.0,
        "eye_line_target": "PartnerHeadEyes",
        "max_head_yaw_deg": 30.0,
        "supported_moods": ["Neutral", "Cheerful", "Defensive", "Angry"],
        "sync_gestures_on_mood_change": True,
    },
}

MAX_HUMAN_ARM_REACH_M = 0.85


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name, "").strip().lower()
    if not raw:
        return default
    return raw in ("1", "true", "yes", "on")


def _log(msg: str) -> None:
    if HAS_UNREAL:
        unreal.log(msg)
    else:
        print(msg)


def _warn(msg: str) -> None:
    if HAS_UNREAL:
        unreal.log_warning(msg)
    else:
        print(f"WARNING: {msg}")


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _vec_norm2d(vx: float, vy: float) -> tuple[float, float]:
    mag = math.hypot(vx, vy)
    if mag < 1e-6:
        return (1.0, 0.0)
    return (vx / mag, vy / mag)


def _active_shoulder_pos_m(
    slot_kind: str,
    entry_m: list[float],
    seat_hip_m: list[float] | None,
    facing: list[float],
) -> list[float]:
    """Computes realistic MetaHuman shoulder pivot (m) in the active interaction posture:
    - Seated slots: seat_hip + (0, 0, +0.52 m)
    - Crate pickup crouch: entry + 0.18 m forward along facing, knee-bent shoulder Z = +0.86 m
    - Bunk edge sit-in: entry + (0, 0, +0.96 m)
    - Standing upright slots: entry + (0, 0, +1.42 m)
    """
    fx, fy = _vec_norm2d(float(facing[0]), float(facing[1]))
    if slot_kind == "lie_bunk_sleep":
        return [float(entry_m[0]) + fx * 0.12, float(entry_m[1]) + fy * 0.12, float(entry_m[2]) + 0.96]
    if seat_hip_m is not None:
        return [float(seat_hip_m[0]), float(seat_hip_m[1]), float(seat_hip_m[2]) + 0.52]
    if slot_kind == "stand_crate_pickup_drop":
        return [float(entry_m[0]) + fx * 0.18, float(entry_m[1]) + fy * 0.18, float(entry_m[2]) + 0.86]
    return [float(entry_m[0]), float(entry_m[1]), float(entry_m[2]) + 1.42]


def _hand_ik_split_from_mode(
    hand_ik_mode: str,
    target_center_m: list[float] | None,
    facing: list[float],
    left_override_m: list[float] | None = None,
    right_override_m: list[float] | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Splits a prop's Hand-IK anchor into exact Left/Right Control Rig sync-point specs."""
    fx, fy = _vec_norm2d(float(facing[0]), float(facing[1]))
    # Right-hand orthogonal lateral vector in local XY (+Z up): right = (fy, -fx)
    rx, ry = (fy, -fx)
    use_left = hand_ik_mode in ("Left", "TwoHand", "EatUtensil", "KeypadPress", "HotasStick")
    use_right = hand_ik_mode in ("Right", "TwoHand", "DrinkGlass", "EatUtensil", "KeypadPress", "HotasStick")
    tol_mm = 4.0 if hand_ik_mode in ("DrinkGlass", "EatUtensil", "HotasStick") else 4.5

    if left_override_m is not None:
        l_pos = [round(v, 4) for v in left_override_m]
    elif target_center_m is not None and use_left:
        lat = -0.16 if use_right else 0.0
        l_pos = [
            round(float(target_center_m[0]) + rx * lat, 4),
            round(float(target_center_m[1]) + ry * lat, 4),
            round(float(target_center_m[2]), 4),
        ]
    else:
        l_pos = None

    if right_override_m is not None:
        r_pos = [round(v, 4) for v in right_override_m]
    elif target_center_m is not None and use_right:
        lat = 0.16 if use_left else 0.0
        r_pos = [
            round(float(target_center_m[0]) + rx * lat, 4),
            round(float(target_center_m[1]) + ry * lat, 4),
            round(float(target_center_m[2]), 4),
        ]
    else:
        r_pos = None

    left_spec = {
        "sync_point": "HandIKLeft",
        "enabled": bool(use_left and l_pos is not None),
        "bone": "hand_l",
        "control_rig_pin": "LeftHandIKWorld",
        "local_pos_m": l_pos,
        "max_contact_error_mm": tol_mm if (use_left and l_pos is not None) else 0.0,
    }
    right_spec = {
        "sync_point": "HandIKRight",
        "enabled": bool(use_right and r_pos is not None),
        "bone": "hand_r",
        "control_rig_pin": "RightHandIKWorld",
        "local_pos_m": r_pos,
        "max_contact_error_mm": tol_mm if (use_right and r_pos is not None) else 0.0,
    }
    return left_spec, right_spec


def _model_triangles(glb: Path) -> list[tuple[tuple[float, float, float], ...]]:
    """Triangles of a .glb in the registry's axes (x, y across, z up)."""
    raw = glb.read_bytes()
    size = struct.unpack_from("<I", raw, 12)[0]
    doc, body = json.loads(raw[20 : 20 + size]), 28 + size

    def read(index: int) -> list[tuple[float, ...]]:
        acc = doc["accessors"][index]
        view = doc["bufferViews"][acc["bufferView"]]
        kind = {5121: "B", 5123: "H", 5125: "I", 5126: "f"}[acc["componentType"]]
        per = {"SCALAR": 1, "VEC3": 3}[acc["type"]]
        form = struct.Struct("<" + kind * per)
        step = view.get("byteStride") or form.size
        start = body + view.get("byteOffset", 0) + acc.get("byteOffset", 0)
        return [form.unpack_from(raw, start + k * step) for k in range(acc["count"])]

    out: list[tuple[tuple[float, float, float], ...]] = []

    def walk(index: int, above: Any) -> None:
        node = doc["nodes"][index]
        m = node.get("matrix")
        if m:
            own = lambda p: tuple(m[r] * p[0] + m[4 + r] * p[1] + m[8 + r] * p[2] + m[12 + r] for r in range(3))
        else:
            t, s, q = node.get("translation", (0, 0, 0)), node.get("scale", (1, 1, 1)), node.get("rotation", (0, 0, 0, 1))

            def own(p: Any) -> tuple[float, ...]:
                v = [p[k] * s[k] for k in range(3)]
                c = lambda a, b: (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
                a = [2.0 * e for e in c(q, v)]
                b = c(q, a)
                return tuple(v[k] + q[3] * a[k] + b[k] + t[k] for k in range(3))

        full = lambda p: above(own(p))
        if "mesh" in node:
            for prim in doc["meshes"][node["mesh"]]["primitives"]:
                pts = [full(p) for p in read(prim["attributes"]["POSITION"])]
                pts = [(p[0], -p[2], p[1]) for p in pts]
                idx = [i[0] for i in read(prim["indices"])] if "indices" in prim else list(range(len(pts)))
                out.extend((pts[idx[k]], pts[idx[k + 1]], pts[idx[k + 2]]) for k in range(0, len(idx) - 2, 3))
        for child in node.get("children", ()):
            walk(child, full)

    for root in doc["scenes"][doc.get("scene", 0)]["nodes"]:
        walk(root, lambda p: p)
    return out


def _stands_in_model(triangles: Any, x: float, y: float, floor: float, radius: float = 0.15) -> bool:
    """Is any of the model where a person's body is, from over the knee to over the eyes? A roof over them or a foot under a shelf is no fault."""
    low, high = floor + 0.55, floor + 1.75
    for tri in triangles:
        zs = [p[2] for p in tri]
        if max(zs) < low or min(zs) > high:
            continue
        if min(p[0] for p in tri) > x + radius or max(p[0] for p in tri) < x - radius or min(p[1] for p in tri) > y + radius or max(p[1] for p in tri) < y - radius:
            continue
        shape = [(p[0] - x, p[1] - y, p[2]) for p in tri]
        for side, limit in ((1.0, low), (-1.0, high)):
            kept = []
            for a, b in zip(shape, shape[1:] + shape[:1]):
                da, db = side * (a[2] - limit), side * (b[2] - limit)
                if da >= 0:
                    kept.append(a)
                if da * db < 0:
                    f = da / (da - db)
                    kept.append(tuple(a[k] + (b[k] - a[k]) * f for k in range(3)))
            shape = kept
            if not shape:
                break
        if not shape:
            continue
        turns = []
        for a, b in zip(shape, shape[1:] + shape[:1]):
            ex, ey = b[0] - a[0], b[1] - a[1]
            along = ex * ex + ey * ey
            f = max(0.0, min(1.0, -(a[0] * ex + a[1] * ey) / along)) if along > 1e-12 else 0.0
            if math.hypot(a[0] + ex * f, a[1] + ey * f) < radius:
                return True
            turns.append(a[0] * b[1] - a[1] * b[0])
        if len(turns) > 2 and (all(t > 1e-12 for t in turns) or all(t < -1e-12 for t in turns)):
            return True
    return False


def build_contextual_anim_specs(
    registry_path: Path = REGISTRY_PATH,
    manifest_path: Path = MANIFEST_PATH,
) -> dict[str, Any]:
    """Builds exact MotionWarping sync-point layouts for all 18 slot_kinds & paired-conversation rules."""
    registry = _load_json(registry_path)
    manifest = _load_json(manifest_path)

    recipes = manifest["slot_kind_recipes"]
    moods = sorted(manifest["conversation_mood_presets"].keys())

    # Index representative slots & live instance totals from prop_interaction_registry.json by slot_kind.
    examples_by_kind: dict[str, list[dict[str, Any]]] = {}
    live_slots_by_kind: dict[str, int] = {}
    for prop in registry["props"]:
        p_inst = int(prop.get("world_instances", {}).get("total_instances", 0))
        for slot in prop["slots"]:
            sk = str(slot["slot_kind"])
            live_slots_by_kind[sk] = live_slots_by_kind.get(sk, 0) + p_inst
            examples_by_kind.setdefault(sk, []).append(
                {
                    "part_id": prop["part_id"],
                    "family": prop["family"],
                    "bounds_min_m": prop["mesh_bounds_local_m"]["min"],
                    "bounds_max_m": prop["mesh_bounds_local_m"]["max"],
                    "slot": slot,
                }
            )

    scenes: dict[str, dict[str, Any]] = {}
    for sk, recipe in sorted(recipes.items()):
        ca_asset_path = f"{CONTEXTUAL_ANIM_FOLDER}/CA_{sk}"
        hand_ik_mode = str(recipe["hand_ik_mode"])
        is_seated = sk.startswith("sit_") or sk == "lie_bunk_sleep"

        if sk in examples_by_kind and examples_by_kind[sk]:
            rep = examples_by_kind[sk][0]
            rslot = rep["slot"]
            entry_m = [round(float(v), 4) for v in rslot["entry_stand_local_m"]]
            seat_hip_m = [round(float(v), 4) for v in rslot["seat_hip_local_m"]] if rslot["seat_hip_local_m"] is not None else None
            facing = [round(float(v), 4) for v in rslot["facing_local"]]
            hik_center = [round(float(v), 4) for v in rslot["hand_ik_target_local_m"]] if rslot["hand_ik_target_local_m"] is not None else None
            bmin = rep["bounds_min_m"]
            bmax = rep["bounds_max_m"]
            rep_part = rep["part_id"]
            rep_fam = rep["family"]
            left_ik, right_ik = _hand_ik_split_from_mode(hand_ik_mode, hik_center, facing)
            warp_dur = 0.65 if is_seated else 0.42
        else:
            ship_geom = SHIP_STATION_CANONICAL_LOCAL_GEOM[sk]
            entry_m = list(ship_geom["entry_stand_local_m"])
            seat_hip_m = list(ship_geom["seat_hip_local_m"])
            facing = list(ship_geom["facing_local"])
            bmin = list(ship_geom["bounds_min_m"])
            bmax = list(ship_geom["bounds_max_m"])
            rep_part = f"ship_station_{sk}"
            rep_fam = recipe["prop_families"][0]
            left_ik, right_ik = _hand_ik_split_from_mode(
                hand_ik_mode,
                None,
                facing,
                left_override_m=ship_geom["hand_ik_left_local_m"],
                right_override_m=ship_geom["hand_ik_right_local_m"],
            )
            warp_dur = float(ship_geom["warp_duration_sec"])

        shoulder_m = _active_shoulder_pos_m(sk, entry_m, seat_hip_m, facing)
        pivot_pos_m = seat_hip_m if seat_hip_m is not None else entry_m

        sync_points = {
            "EntryWarpTarget": {
                "sync_point": "EntryWarpTarget",
                "warp_target_name": recipe["entry_warp_sync_point"],
                "local_pos_m": entry_m,
                "facing_local": facing,
                "ignore_prop_collision_during_warp": True,
                "warp_duration_sec": warp_dur,
                "planet_up_frame": True,
            },
            "SeatOrActionPivot": {
                "sync_point": "SeatOrActionPivot",
                "is_seated": is_seated,
                "local_pos_m": pivot_pos_m,
                "facing_local": facing,
                "active_shoulder_local_m": [round(v, 4) for v in shoulder_m],
                "control_rig_hip_pin": "SeatHipTargetWorld" if seat_hip_m is not None else None,
                "foot_lock_mode": recipe["foot_lock_mode"],
            },
            "HandIKLeft": left_ik,
            "HandIKRight": right_ik,
            "ExitWarpTarget": {
                "sync_point": "ExitWarpTarget",
                "warp_target_name": f"{recipe['entry_warp_sync_point']}_Exit",
                "local_pos_m": entry_m,
                "facing_local": [-facing[0], -facing[1], facing[2]] if is_seated else facing,
                "restore_prop_collision_on_exit": True,
                "warp_duration_sec": round(warp_dur * 0.9, 3),
                "planet_up_frame": True,
            },
        }

        paired_families = [fam for fam in recipe["prop_families"] if fam in PAIRED_CONVERSATION_SYNC_RULES]
        scenes[sk] = {
            "slot_kind": sk,
            "contextual_anim_asset": ca_asset_path,
            "manifest_contextual_anim_assets": list(recipe["contextual_anim_assets"]),
            "entry_montage_slot": recipe["entry_montage_slot"],
            "entry_montage_asset": recipe["entry_montage_asset"],
            "loop_pose_variants": list(recipe["loop_pose_variants"]),
            "exit_montage_slot": recipe["exit_montage_slot"],
            "exit_montage_asset": recipe["exit_montage_asset"],
            "upper_body_overlay": recipe.get("upper_body_overlay"),
            "hand_ik_mode": hand_ik_mode,
            "look_at_target": recipe["look_at_target"],
            "conversation_moods": list(recipe["conversation_moods"]),
            "representative_prop": rep_part,
            "representative_family": rep_fam,
            "representative_bounds_m": {"min": bmin, "max": bmax},
            "live_world_slots": live_slots_by_kind.get(sk, 0),
            "paired_conversation_families": paired_families,
            "sync_points": sync_points,
        }

    return {
        "schema": "spacegame_contextual_anim_specs_v1",
        "registry_prop_defs": len(registry["props"]),
        "registry_galaxy_live_slots": int(registry["summary"]["grand_total_live_slots_galaxy"]),
        "scene_count": len(scenes),
        "supported_moods": moods,
        "paired_conversation_sync_rules": PAIRED_CONVERSATION_SYNC_RULES,
        "scenes": scenes,
    }


def validate_contextual_anim_specs(
    registry_path: Path = REGISTRY_PATH,
    manifest_path: Path = MANIFEST_PATH,
) -> dict[str, Any]:
    """Audits 18/18 ContextualAnim recipes AND all 49 registry props for:
      - Required 5 MotionWarping sync points present per recipe
      - Entry stand clear of the model itself wherever it lies inside the box around it (under a shelter's roof or a stall's awning is no fault)
      - Zero knee/table/torso clip on all seated slots (`0.14 <= hip height over the floor they step from <= 0.85`, `table_top_z - knee_z >= 0.08 m`)
      - Paired-booth / opposite-table facing dot product `< -0.7` across opposite pairs
      - Valid active-posture Hand-IK reach `<= 0.85 m` from shoulder across all 18 recipes & 49 props
    """
    specs = build_contextual_anim_specs(registry_path=registry_path, manifest_path=manifest_path)
    registry = _load_json(registry_path)
    errors: list[str] = []

    scenes = specs["scenes"]
    if len(scenes) != 18:
        errors.append(f"Expected 18 contextual anim scenes, got {len(scenes)}")

    # 1. Validate all 18 ContextualAnim recipe sync-point layouts.
    max_recipe_reach_m = 0.0
    for sk, sc in scenes.items():
        sps = sc["sync_points"]
        for req_sp in REQUIRED_SYNC_POINTS:
            if req_sp not in sps:
                errors.append(f"Scene '{sk}' missing sync point '{req_sp}'")

        bmin = sc["representative_bounds_m"]["min"]
        bmax = sc["representative_bounds_m"]["max"]
        ent = sps["EntryWarpTarget"]["local_pos_m"]
        is_walk_in = sc["representative_family"] in WALK_IN_ENCLOSURE_FAMILIES
        dx = max(bmin[0] - ent[0], 0.0, ent[0] - bmax[0])
        dy = max(bmin[1] - ent[1], 0.0, ent[1] - bmax[1])
        outside_dist = math.hypot(dx, dy)
        if not is_walk_in and outside_dist < 0.15:
            errors.append(f"Scene '{sk}' EntryWarpTarget too close/inside hull ({outside_dist:.3f} m)")

        sh = sps["SeatOrActionPivot"]["active_shoulder_local_m"]
        for hand_key in ("HandIKLeft", "HandIKRight"):
            hsp = sps[hand_key]
            if hsp["enabled"]:
                reach = math.dist(sh, hsp["local_pos_m"])
                max_recipe_reach_m = max(max_recipe_reach_m, reach)
                if reach > MAX_HUMAN_ARM_REACH_M:
                    errors.append(f"Scene '{sk}'.{hand_key} exceeds {MAX_HUMAN_ARM_REACH_M}m reach ({reach:.3f}m)")
                if hsp["max_contact_error_mm"] > 5.0:
                    errors.append(f"Scene '{sk}'.{hand_key} tolerance > 5.0 mm ({hsp['max_contact_error_mm']})")

    # 2. Exhaustively audit ALL 49 props in prop_interaction_registry.json.
    checked_slots = 0
    checked_seated = 0
    checked_opposite_pairs = 0
    checked_side_pairs = 0
    max_prop_reach_m = 0.0
    worst_opposite_dot = -1.0

    for prop in registry["props"]:
        pid = prop["part_id"]
        fam = prop["family"]
        bmin = prop["mesh_bounds_local_m"]["min"]
        bmax = prop["mesh_bounds_local_m"]["max"]
        is_walk_in = fam in WALK_IN_ENCLOSURE_FAMILIES
        slots_by_name = {s["slot_name"]: s for s in prop["slots"]}
        glb = REPO_ROOT / str(prop.get("source_glb") or "-")
        model: Any = None

        for slot in prop["slots"]:
            checked_slots += 1
            sname = slot["slot_name"]
            sk = slot["slot_kind"]
            ent = slot["entry_stand_local_m"]
            hip = slot["seat_hip_local_m"]
            hik = slot["hand_ik_target_local_m"]
            fac = slot["facing_local"]

            # Entry outside solid prop hull
            dx = max(bmin[0] - ent[0], 0.0, ent[0] - bmax[0])
            dy = max(bmin[1] - ent[1], 0.0, ent[1] - bmax[1])
            if math.hypot(dx, dy) < 0.15 and (glb.is_file() or not is_walk_in):
                if model is None:
                    model = _model_triangles(glb) if glb.is_file() else []
                inside = not model or _stands_in_model(model, float(ent[0]), float(ent[1]), float(ent[2]))
                if inside != (f"{pid}.{sname}" in KNOWN_WITHOUT_ROOM):
                    errors.append(f"{pid}.{sname} entry_stand is inside the model" if inside else f"{pid}.{sname} has room now: take it off KNOWN_WITHOUT_ROOM")

            # Seated knee/table/hip clearance
            if hip is not None and sk != "lie_bunk_sleep":
                checked_seated += 1
                if not (0.14 <= float(hip[2]) - float(ent[2]) <= 0.85):
                    errors.append(f"{pid}.{sname} seat_hip Z out of ergonomic bounds ({hip[2]})")
                if math.hypot(ent[0] - hip[0], ent[1] - hip[1]) < 0.15:
                    errors.append(f"{pid}.{sname} entry_stand overlaps seat_hip XY")
                if hik is not None:
                    knee_z = float(hip[2]) + 0.04
                    table_clr = float(hik[2]) - knee_z
                    if table_clr < 0.08:
                        errors.append(f"{pid}.{sname} knee/table clearance too tight ({table_clr:.3f}m < 0.08m)")

            # Hand-IK biomechanical reach from active-posture shoulder
            if hik is not None and sk != "lie_bunk_sleep":
                sh = _active_shoulder_pos_m(sk, ent, hip, fac)
                reach = math.dist(sh, hik)
                max_prop_reach_m = max(max_prop_reach_m, reach)
                if reach > MAX_HUMAN_ARM_REACH_M:
                    errors.append(f"{pid}.{sname} ({sk}) Hand-IK reach {reach:.3f}m > {MAX_HUMAN_ARM_REACH_M}m")

        # Paired conversation facing audit for the 6 social families
        if fam in PAIRED_CONVERSATION_SYNC_RULES:
            rule = PAIRED_CONVERSATION_SYNC_RULES[fam]
            opp_found = False
            for slot in prop["slots"]:
                f1 = slot["facing_local"]
                for pname in slot.get("partner_slots", []):
                    if pname not in slots_by_name:
                        errors.append(f"{pid}.{slot['slot_name']} references missing partner '{pname}'")
                        continue
                    f2 = slots_by_name[pname]["facing_local"]
                    dot = float(f1[0] * f2[0] + f1[1] * f2[1] + f1[2] * f2[2])
                    if dot < -0.7:
                        opp_found = True
                        checked_opposite_pairs += 1
                        worst_opposite_dot = max(worst_opposite_dot, dot)
                    elif dot > 0.7:
                        checked_side_pairs += 1
            if rule["require_opposite_facing"] and not opp_found:
                errors.append(f"{pid} ({fam}) has zero opposite-facing paired slots (dot < -0.7)")

    return {
        "schema": "spacegame_contextual_anim_validation_v1",
        "passed": len(errors) == 0,
        "errors": errors,
        "scene_count": len(scenes),
        "registry_props_audited": len(registry["props"]),
        "registry_slots_audited": checked_slots,
        "seated_slots_audited": checked_seated,
        "opposite_pairs_audited": checked_opposite_pairs,
        "side_by_side_pairs_audited": checked_side_pairs,
        "worst_opposite_facing_dot": round(worst_opposite_dot, 4),
        "max_recipe_hand_ik_reach_m": round(max_recipe_reach_m, 4),
        "max_prop_hand_ik_reach_m": round(max_prop_reach_m, 4),
        "paired_families_configured": sorted(PAIRED_CONVERSATION_SYNC_RULES.keys()),
    }


def build_riglogic_mood_pose_specs(manifest_path: Path = MANIFEST_PATH) -> dict[str, Any]:
    """Builds and validates all 4 MetaHuman RigLogic facial mood PoseAsset specs against the 13 official DNA curves."""
    manifest = _load_json(manifest_path)
    presets = manifest.get("conversation_mood_presets", {})
    allowed_set = frozenset(OFFICIAL_13_RIGLOGIC_MOOD_CURVES)
    errors: list[str] = []
    mood_specs: dict[str, dict[str, Any]] = {}

    for mood_name, expected_path in EXPECTED_FACIAL_MOOD_ASSETS.items():
        preset = presets.get(mood_name)
        if not isinstance(preset, dict):
            errors.append(f"Manifest missing RigLogic mood preset '{mood_name}'")
            continue
        asset_path = str(preset.get("facial_pose_asset", "")).split(".", 1)[0]
        if asset_path != expected_path:
            errors.append(f"Mood '{mood_name}' facial_pose_asset '{asset_path}' != '{expected_path}'")
        curves = preset.get("riglogic_curves", {})
        if not isinstance(curves, dict):
            errors.append(f"Mood '{mood_name}' missing riglogic_curves dict")
            continue
        unknown = sorted(set(curves.keys()) - allowed_set)
        missing = sorted(allowed_set - set(curves.keys()))
        if unknown:
            errors.append(f"Mood '{mood_name}' uses non-Seam-B / non-DNA curve(s): {unknown}")
        if missing:
            errors.append(f"Mood '{mood_name}' missing official RigLogic curve(s): {missing}")
        validated_curves: dict[str, float] = {}
        for cname in OFFICIAL_13_RIGLOGIC_MOOD_CURVES:
            if cname in curves:
                val = float(curves[cname])
                if not math.isfinite(val) or val < 0.0 or val > 1.0:
                    errors.append(f"Mood '{mood_name}' curve '{cname}' out of [0, 1] range: {val}")
                validated_curves[cname] = round(val, 4)

        mood_specs[mood_name] = {
            "mood": mood_name,
            "cpp_enum": str(preset.get("cpp_enum", f"ESpaceNpcMood::{mood_name}")),
            "pose_asset_path": asset_path or expected_path,
            "target_face_skeleton": str(
                manifest.get("skeleton_and_retarget_pipeline", {}).get(
                    "target_metahuman_face_skeleton",
                    "/Game/MetaHumans/Common/Face/Face_Archetype_Skeleton.Face_Archetype_Skeleton",
                )
            ),
            "curve_count": len(validated_curves),
            "riglogic_curves": validated_curves,
            "posture_targets": dict(preset.get("posture_targets", {})),
        }

    return {
        "schema": "spacegame_riglogic_mood_pose_specs_v1",
        "passed": len(errors) == 0,
        "errors": errors,
        "mood_count": len(mood_specs),
        "official_curve_count": len(OFFICIAL_13_RIGLOGIC_MOOD_CURVES),
        "official_curves": list(OFFICIAL_13_RIGLOGIC_MOOD_CURVES),
        "moods": mood_specs,
    }


def _ue_save_asset(asset: Any, asset_path: str = "") -> bool:
    if not HAS_UNREAL or asset is None:
        return False
    eal = getattr(unreal, "EditorAssetLibrary", None)
    if eal is None:
        return False
    try:
        return bool(eal.save_loaded_asset(asset, False))
    except TypeError:
        try:
            return bool(eal.save_loaded_asset(asset))
        except Exception as exc:
            _warn(f"save_loaded_asset warning ({asset_path}): {exc}")
    except Exception as exc:
        _warn(f"save_loaded_asset warning ({asset_path}): {exc}")
    if asset_path and hasattr(eal, "save_asset"):
        try:
            return bool(eal.save_asset(asset_path.split(".", 1)[0], False))
        except Exception:
            pass
    return False


def _discover_face_skeleton_ue(manifest_face_skel_path: str) -> Any:
    """Resolves Face_Archetype_Skeleton or a built MetaHuman face SkeletalMesh's skeleton in UE 5.8."""
    if not HAS_UNREAL:
        return None
    eal = getattr(unreal, "EditorAssetLibrary", None)
    skel_cls = getattr(unreal, "Skeleton", None)
    skm_cls = getattr(unreal, "SkeletalMesh", None)
    if eal is None:
        return None

    pkg = manifest_face_skel_path.split(".", 1)[0]
    if pkg and eal.does_asset_exist(pkg):
        obj = eal.load_asset(pkg)
        if obj is not None and (skel_cls is None or isinstance(obj, skel_cls)):
            return obj

    if CAST_PATH.is_file():
        try:
            cast_doc = json.loads(CAST_PATH.read_text(encoding="utf-8"))
            for role_rec in cast_doc.get("roles", {}).values():
                if isinstance(role_rec, dict) and role_rec.get("built") and role_rec.get("face"):
                    fpkg = str(role_rec["face"]).split(".", 1)[0]
                    if eal.does_asset_exist(fpkg):
                        fm = eal.load_asset(fpkg)
                        if fm is not None and (skm_cls is None or isinstance(fm, skm_cls)):
                            sk = fm.get_editor_property("skeleton")
                            if sk is not None:
                                return sk
        except Exception:
            pass

    try:
        reg = unreal.AssetRegistryHelpers.get_asset_registry()
        for adata in reg.get_assets_by_path("/Game/MetaHumans", recursive=True) or []:
            cls_name = str(adata.asset_class_path.asset_name) if hasattr(adata, "asset_class_path") else str(getattr(adata, "asset_class", ""))
            if cls_name == "Skeleton" and "face" in str(adata.asset_name).lower():
                return eal.load_asset(str(adata.package_name))
    except Exception:
        pass
    return None


def _create_or_load_typed_asset_ue(
    asset_path: str,
    asset_cls_names: tuple[str, ...],
    factory_cls_names: tuple[str, ...] = (),
) -> tuple[Any, bool]:
    """Defensively creates or loads a UE 5.8 asset without throwing AttributeError across sub-versions."""
    eal = getattr(unreal, "EditorAssetLibrary", None)
    if not HAS_UNREAL or eal is None:
        return None, False

    pkg = asset_path.split(".", 1)[0]
    folder, name = pkg.rsplit("/", 1)
    if not eal.does_directory_exist(folder):
        eal.make_directory(folder)
    if eal.does_asset_exist(pkg):
        return eal.load_asset(pkg), False

    asset_cls = None
    for cname in asset_cls_names:
        cand = getattr(unreal, cname, None)
        if cand is not None:
            asset_cls = cand
            break
    if asset_cls is None:
        return None, False

    factory = None
    for fname in factory_cls_names:
        fcls = getattr(unreal, fname, None)
        if fcls is not None:
            try:
                factory = fcls()
                break
            except Exception:
                factory = None

    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    for fac_try in ([factory, None] if factory is not None else [None]):
        try:
            created = asset_tools.create_asset(name, folder, asset_cls, fac_try)
            if created is not None:
                return created, True
        except Exception as exc:
            _warn(f"create_asset attempt ({pkg}, factory={type(fac_try).__name__}): {exc}")
    return None, False


def build_contextual_anim_assets_ue(
    specs: dict[str, Any],
    *,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Idempotently creates/updates all 18 `/Game/Animation/Contextual/CA_<slot_kind>` assets (plus
    manifest alias paths in live UE 5.8 mode) with Seam B 5-point MotionWarping metadata tags."""
    created: list[str] = []
    existing: list[str] = []
    alias_created: list[str] = []
    pending_plugin: list[str] = []

    if not HAS_UNREAL or dry_run:
        return {
            "mode": "offline_dry_run" if not HAS_UNREAL else "ue5_dry_run",
            "created_assets": created,
            "existing_assets": existing,
            "alias_created_assets": alias_created,
            "pending_assets": sorted(sc["contextual_anim_asset"] for sc in specs["scenes"].values()),
            "plugin_available": bool(HAS_UNREAL and hasattr(unreal, "ContextualAnimSceneAsset")),
        }

    eal = getattr(unreal, "EditorAssetLibrary", None)
    if eal is None:
        return {
            "mode": "ue5_editor_python",
            "created_assets": created,
            "existing_assets": existing,
            "alias_created_assets": alias_created,
            "pending_assets": sorted(sc["contextual_anim_asset"] for sc in specs["scenes"].values()),
            "plugin_available": False,
        }

    if not eal.does_directory_exist(CONTEXTUAL_ANIM_FOLDER):
        eal.make_directory(CONTEXTUAL_ANIM_FOLDER)

    has_ca_cls = hasattr(unreal, "ContextualAnimSceneAsset")
    if not has_ca_cls:
        _warn("ContextualAnimation plugin (unreal.ContextualAnimSceneAsset) not available; marking 18 CA_* pending.")
        return {
            "mode": "ue5_editor_python",
            "created_assets": created,
            "existing_assets": existing,
            "alias_created_assets": alias_created,
            "pending_assets": sorted(sc["contextual_anim_asset"] for sc in specs["scenes"].values()),
            "plugin_available": False,
        }

    def _stamp_ca_metadata(asset_obj: Any, sk: str, sc: dict[str, Any]) -> None:
        if asset_obj is None or not hasattr(eal, "set_metadata_tag"):
            return
        try:
            eal.set_metadata_tag(asset_obj, "SpaceGameSlotKind", sk)
            eal.set_metadata_tag(asset_obj, "SpaceGameSyncPoints", ",".join(REQUIRED_SYNC_POINTS))
            eal.set_metadata_tag(asset_obj, "SpaceGameHandIKMode", str(sc["hand_ik_mode"]))
            eal.set_metadata_tag(
                asset_obj,
                "SpaceGameSyncPointsJson",
                json.dumps(sc["sync_points"], separators=(",", ":")),
            )
        except Exception as exc:
            _warn(f"Metadata tag notice on CA_{sk}: {exc}")

    for sk, sc in sorted(specs["scenes"].items()):
        ca_path = str(sc["contextual_anim_asset"])
        asset, was_created = _create_or_load_typed_asset_ue(
            ca_path,
            ("ContextualAnimSceneAsset",),
            ("ContextualAnimSceneAssetFactory",),
        )
        if asset is not None:
            _stamp_ca_metadata(asset, sk, sc)
            _ue_save_asset(asset, ca_path)
            if was_created:
                created.append(ca_path)
            else:
                existing.append(ca_path)
        else:
            pending_plugin.append(ca_path)

        # Also idempotently ensure manifest-named CA_* scene variants (e.g. CA_Sit_Booth_SlideIn) exist.
        for alias_path in sc.get("manifest_contextual_anim_assets", []):
            ap = str(alias_path).split(".", 1)[0]
            if not ap.startswith("/Game/Animation/Contextual/") or ap == ca_path:
                continue
            a_obj, a_created = _create_or_load_typed_asset_ue(
                ap,
                ("ContextualAnimSceneAsset",),
                ("ContextualAnimSceneAssetFactory",),
            )
            if a_obj is not None:
                _stamp_ca_metadata(a_obj, sk, sc)
                _ue_save_asset(a_obj, ap)
                if a_created:
                    alias_created.append(ap)

    return {
        "mode": "ue5_editor_python",
        "created_assets": created,
        "existing_assets": existing,
        "alias_created_assets": alias_created,
        "pending_assets": pending_plugin,
        "plugin_available": has_ca_cls,
    }


def build_riglogic_mood_pose_assets_ue(
    mood_specs: dict[str, Any],
    *,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Idempotently creates/updates all 4 RigLogic facial mood PoseAssets (`PA_MH_Mood_*`) using the
    13 locked official UE 5.8 `CTRL_expressions_*` DNA curves."""
    created: list[str] = []
    existing: list[str] = []
    pending: list[str] = []

    moods_map = mood_specs.get("moods", {})
    all_paths = [str(m["pose_asset_path"]) for m in moods_map.values()]

    if not HAS_UNREAL or dry_run:
        return {
            "mode": "offline_dry_run" if not HAS_UNREAL else "ue5_dry_run",
            "created_assets": created,
            "existing_assets": existing,
            "pending_assets": sorted(all_paths),
            "official_curve_count": len(OFFICIAL_13_RIGLOGIC_MOOD_CURVES),
            "pose_asset_class_available": bool(HAS_UNREAL and hasattr(unreal, "PoseAsset")),
        }

    eal = getattr(unreal, "EditorAssetLibrary", None)
    if eal is None or not hasattr(unreal, "PoseAsset"):
        _warn("unreal.PoseAsset unavailable; marking 4 PA_MH_Mood_* PoseAssets pending.")
        return {
            "mode": "ue5_editor_python",
            "created_assets": created,
            "existing_assets": existing,
            "pending_assets": sorted(all_paths),
            "official_curve_count": len(OFFICIAL_13_RIGLOGIC_MOOD_CURVES),
            "pose_asset_class_available": False,
        }

    if not eal.does_directory_exist(FACIAL_MOODS_FOLDER):
        eal.make_directory(FACIAL_MOODS_FOLDER)

    sample_skel_path = next(iter(moods_map.values()), {}).get(
        "target_face_skeleton",
        "/Game/MetaHumans/Common/Face/Face_Archetype_Skeleton.Face_Archetype_Skeleton",
    )
    face_skel = _discover_face_skeleton_ue(str(sample_skel_path))

    for mood_name, mspec in sorted(moods_map.items()):
        pa_path = str(mspec["pose_asset_path"])
        pa_obj, was_created = _create_or_load_typed_asset_ue(
            pa_path,
            ("PoseAsset",),
            ("PoseAssetFactory",),
        )
        if pa_obj is None:
            pending.append(pa_path)
            continue

        if face_skel is not None and hasattr(pa_obj, "set_editor_property"):
            try:
                if pa_obj.get_editor_property("skeleton") is None:
                    pa_obj.set_editor_property("skeleton", face_skel)
            except Exception:
                pass

        # Stamp the exact 13 official CTRL_expressions_* DNA curve weights as asset metadata tags.
        if hasattr(eal, "set_metadata_tag"):
            try:
                eal.set_metadata_tag(pa_obj, "SpaceGameRigLogicMood", mood_name)
                eal.set_metadata_tag(
                    pa_obj,
                    "SpaceGameRigLogicCurvesJson",
                    json.dumps(mspec["riglogic_curves"], separators=(",", ":")),
                )
            except Exception as exc:
                _warn(f"Metadata tag notice on {pa_path}: {exc}")

        _ue_save_asset(pa_obj, pa_path)
        if was_created:
            created.append(pa_path)
        else:
            existing.append(pa_path)

    return {
        "mode": "ue5_editor_python",
        "created_assets": created,
        "existing_assets": existing,
        "pending_assets": pending,
        "face_skeleton_resolved": face_skel is not None,
        "official_curve_count": len(OFFICIAL_13_RIGLOGIC_MOOD_CURVES),
        "pose_asset_class_available": True,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Phase B UE 5.8 Contextual Animation Scene, Motion-Warping & RigLogic Facial Mood Builder."
    )
    parser.add_argument(
        "--offline-validate",
        action="store_true",
        help="Validate all 18 contextual anim recipes, 49 props, 4 RigLogic moods (13 DNA curves), paired facing & Hand-IK reach offline (env: SPACEGAME_OFFLINE_VALIDATE=1).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Generate full contextual anim & mood specs and build report without creating UE .uasset files (env: SPACEGAME_DRY_RUN=1).",
    )
    parser.add_argument(
        "--out",
        "--json-out",
        dest="out",
        type=Path,
        default=None,
        help="Optional output path for JSON build report (defaults to Saved/Reports/phase_b_contextual_anims_report.json in UE mode; env: SPACEGAME_JSON_OUT / SPACEGAME_OUT).",
    )
    args, _unknown = parser.parse_known_args(argv)

    offline_validate = bool(args.offline_validate or _env_bool("SPACEGAME_OFFLINE_VALIDATE", False))
    dry_run = bool(args.dry_run or _env_bool("SPACEGAME_DRY_RUN", False))
    env_out = (os.environ.get("SPACEGAME_JSON_OUT") or os.environ.get("SPACEGAME_OUT") or "").strip()

    specs = build_contextual_anim_specs(REGISTRY_PATH, MANIFEST_PATH)
    validation = validate_contextual_anim_specs(REGISTRY_PATH, MANIFEST_PATH)
    mood_specs = build_riglogic_mood_pose_specs(MANIFEST_PATH)

    effective_dry_run = dry_run or offline_validate
    build_result = build_contextual_anim_assets_ue(specs, dry_run=effective_dry_run)
    mood_build_result = build_riglogic_mood_pose_assets_ue(mood_specs, dry_run=effective_dry_run)

    all_passed = bool(validation["passed"] and mood_specs["passed"])
    _log("=== SpaceGame Phase B Contextual Animation, Motion-Warping & RigLogic Mood Builder ===")
    _log(
        f"[Validation] {'PASS' if all_passed else 'FAIL'} | "
        f"scenes={validation['scene_count']}/18 | "
        f"moods={mood_specs['mood_count']}/4 (dna_curves={mood_specs['official_curve_count']}) | "
        f"props={validation['registry_props_audited']} (slots={validation['registry_slots_audited']}, seated={validation['seated_slots_audited']}) | "
        f"opposite_pairs={validation['opposite_pairs_audited']} (worst_dot={validation['worst_opposite_facing_dot']:.2f}) | "
        f"max_reach={validation['max_prop_hand_ik_reach_m']:.3f}m <= {MAX_HUMAN_ARM_REACH_M:.2f}m"
    )
    if validation["errors"]:
        for err in validation["errors"][:15]:
            _warn(f"  ERROR: {err}")
    if mood_specs["errors"]:
        for err in mood_specs["errors"][:15]:
            _warn(f"  MOOD ERROR: {err}")

    report_doc = {
        "schema": "spacegame_contextual_anim_build_report_v1",
        "validation": validation,
        "riglogic_moods_validation": {
            "passed": mood_specs["passed"],
            "errors": mood_specs["errors"],
            "mood_count": mood_specs["mood_count"],
            "official_curve_count": mood_specs["official_curve_count"],
            "official_curves": mood_specs["official_curves"],
        },
        "build": build_result,
        "riglogic_moods_build": mood_build_result,
        "specs": specs,
        "riglogic_mood_specs": mood_specs["moods"],
    }

    out_path = args.out or (Path(env_out) if env_out else None)
    if out_path is None and HAS_UNREAL:
        out_path = DEFAULT_REPORT_PATH
    if out_path is not None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report_doc, indent=2) + "\n", encoding="utf-8")
        _log(f"[Report] Wrote contextual anim build report to {out_path}")

    # Canonical sentinel expected by Tools/cloud_ue.py script
    if all_passed:
        _log("[script] done")
    return 0 if all_passed else 1


if __name__ == "__main__":
    _rc = main()
    if not HAS_UNREAL:
        sys.exit(_rc)
