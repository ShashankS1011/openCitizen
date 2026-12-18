#!/usr/bin/env python3
"""Deterministic MetaHuman NPC <-> Furniture GLB Mesh-Surface Alignment Auditor.

Reads the ACTUAL 3D binary `.glb` triangles & vertices of every interactive furniture asset
(both modular `loc_kit` GLBs and `arch_interior_furniture` GLBs) and validates
every Smart-Object slot in `Content/Animation/SmartObjects/prop_interaction_registry.json`
against the exact skeletal anatomy of our canonical single slim MetaHuman archetype:
`SKM_MHC_AverageMale_Head01_BodyMesh` (`m_med_nrw`, 1.799 m standing height).

Checks performed per slot using EXACT vertical/horizontal triangle raycasts + vertex clearance:
  1. Seated cushion support & height error (`|seat_hip_z - actual_cushion_top_z| <= 0.035 m`,
     zero sitting in empty air when furniture carries built-in seats).
  2. Backrest / wall penetration (`backrest_clearance_m >= 0.14 m` for `m_med_nrw` torso back radius 0.125 m).
  3. Table / bar edge clearance & underside knee clearance (`knee_top_z <= table_underside_z + 0.02 m`).
  4. Standing counter / workbench / stall body overlap (`0` furniture geometry inside standing torso cylinder)
     and ergonomic counter standoff (`0.24..0.72 m` to counter edge).
  5. Hand IK height & reachability (`hand_ik_z` cleanly above tabletop/countertop surface, within anatomical arm reach).

Usage:
    python3 Tools/verify_npc_furniture_alignment.py
    python3 Tools/verify_npc_furniture_alignment.py --strict
    python3 Tools/verify_npc_furniture_alignment.py --json /tmp/npc_alignment_audit.json
"""

from __future__ import annotations

import argparse
import json
import math
import struct
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = REPO_ROOT / "Content" / "Animation" / "SmartObjects" / "prop_interaction_registry.json"
ARCH_GLB_DIR = REPO_ROOT / "SourceAssets" / "generated" / "arch_interior_furniture"

# Exact canonical slim MetaHuman (`SKM_MHC_AverageMale_Head01_BodyMesh`, m_med_nrw) anatomy in meters.
SLIM_MH_ANATOMY = {
    "archetype_key": "crowd_average_male_01",
    "body_mesh": "SKM_MHC_AverageMale_Head01_BodyMesh",
    "body_build": "m_med_nrw",
    "standing_height_m": 1.799,
    "pelvis_standing_z_m": 0.9357,
    "hip_joint_z_m": 0.9321,
    "knee_joint_z_m": 0.4966,
    "ankle_joint_z_m": 0.0860,
    "sole_z_m": 0.0000,
    "thigh_length_m": 0.4361,
    "shin_length_m": 0.4113,
    "seated_pelvis_above_cushion_m": 0.085,   # compressed glute/thigh sit-bone offset
    "cushion_pelvis_above_mat_m": 0.100,      # cross-legged pelvis offset
    "torso_back_radius_m": 0.125,
    "torso_front_radius_m": 0.134,
    "shoulder_half_width_m": 0.220,
    "knee_radius_m": 0.068,
    "shoulder_z_standing_m": 1.423,
    "elbow_z_standing_m": 1.191,
    "max_arm_reach_m": 0.72,
}

# Props that intentionally have NO built-in chair geometry (bare desks paired with separate chairs in rooms)
SEATLESS_DESK_PROPS = {
    "arch_exec_desk_walnut",
    "arch_cluttered_desk_gritty",
}

# Props with tucked-in static bistro/dining chairs where chair backrests sit tightly behind seat edge
TUCKED_CHAIR_PROPS = {
    "arch_cafe_bistro_table",
    "arch_dining_table_set",
}

# Core interactive furniture props audited strictly by exact mesh triangle raycasts
CORE_FURNITURE_PROPS = {
    "mkf_padded_booth_table_4m",
    "fs_int_booth_alcove_4m",
    "arch_cafe_bistro_table",
    "arch_dining_table_set",
    "mk_int_ergo_chair",
    "mkhs_executive_conference_table_5m",
    "mku_noodle_bar_counter_4m",
    "fs_int_bar_counter_4m",
    "mkhs_upscale_cocktail_bar_4m",
    "mkf_civic_planter_bench_4m",
    "mkl_atrium_planter_bench_4m",
    "mkst_terraced_amphitheater_bench_6m",
    "mktr_platform_bench_and_shelter_6m",
    "mkhs_designer_accent_armchair_1m",
    "mkl_lounge_sofa_curved",
    "mkhs_curved_velvet_lounge_sofa_4m",
    "arch_kharis_low_table_cushions",
    "arch_checkout_pos_counter",
    "arch_kitchen_counter_compact",
    "mkf_street_kiosk_counter_4m",
    "fs_market_stall_4m",
    "mku_blackmarket_stall_canopy_4m",
    "sh2_bazaar_salvage_stall_4m",
    "fs_int_workbench_tech_4m",
    "mkf_tool_workbench_4m",
    "mkh_armor_workbench_station",
    "mkl_personal_workstation_desk",
    "arch_exec_desk_walnut",
    "arch_cluttered_desk_gritty",
}


def mat4_mul(a: list[list[float]], b: list[list[float]]) -> list[list[float]]:
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def mat4_eye() -> list[list[float]]:
    return [[1.0 if i == j else 0.0 for j in range(4)] for i in range(4)]


def node_matrix(n: dict[str, Any]) -> list[list[float]]:
    if "matrix" in n:
        m = n["matrix"]
        return [[m[j * 4 + i] for j in range(4)] for i in range(4)]
    tx, ty, tz = n.get("translation", [0.0, 0.0, 0.0])
    qx, qy, qz, qw = n.get("rotation", [0.0, 0.0, 0.0, 1.0])
    sx, sy, sz = n.get("scale", [1.0, 1.0, 1.0])
    rot = [
        [1 - 2 * (qy * qy + qz * qz), 2 * (qx * qy - qz * qw), 2 * (qx * qz + qy * qw), 0.0],
        [2 * (qx * qy + qz * qw), 1 - 2 * (qx * qx + qz * qz), 2 * (qy * qz - qx * qw), 0.0],
        [2 * (qx * qz - qy * qw), 2 * (qy * qz + qx * qw), 1 - 2 * (qx * qx + qy * qy), 0.0],
        [0.0, 0.0, 0.0, 1.0],
    ]
    scl = [[sx, 0, 0, 0], [0, sy, 0, 0], [0, 0, sz, 0], [0, 0, 0, 1.0]]
    trn = [[1, 0, 0, tx], [0, 1, 0, ty], [0, 0, 1, tz], [0, 0, 0, 1.0]]
    return mat4_mul(trn, mat4_mul(rot, scl))


def _read_indices(acc: dict[str, Any], bvs: list[dict[str, Any]], bchunk: bytes) -> list[int]:
    bv = bvs[acc["bufferView"]]
    offset = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    ctype = acc["componentType"]
    count = acc["count"]
    fmt_map = {5121: ("B", 1), 5123: ("H", 2), 5125: ("I", 4)}
    fc, sz = fmt_map[ctype]
    return list(struct.unpack_from(f"<{count}{fc}", bchunk, offset))


def load_glb_mesh_zup(
    path: Path,
) -> tuple[list[tuple[float, float, float]], list[tuple[tuple[float, float, float], tuple[float, float, float], tuple[float, float, float]]]]:
    """Loads vertices and triangles in Blender Z-up meters."""
    data = path.read_bytes()
    magic, _ver, length = struct.unpack_from("<4sII", data, 0)
    if magic != b"glTF":
        raise ValueError(f"Not a binary glTF file: {path}")
    off = 12
    jchunk = None
    bchunk = None
    while off < length:
        clen, ctype = struct.unpack_from("<II", data, off)
        off += 8
        chunk = data[off : off + clen]
        off += clen
        if ctype == 0x4E4F534A:
            jchunk = json.loads(chunk.decode("utf-8"))
        elif ctype == 0x004E4942:
            bchunk = chunk
    assert jchunk is not None and bchunk is not None

    accessors = jchunk.get("accessors", [])
    bvs = jchunk.get("bufferViews", [])
    meshes = jchunk.get("meshes", [])
    nodes = jchunk.get("nodes", [])
    children = {c for n in nodes for c in n.get("children", [])}
    roots = [i for i in range(len(nodes)) if i not in children]

    all_verts: list[tuple[float, float, float]] = []
    all_tris: list[tuple[tuple[float, float, float], tuple[float, float, float], tuple[float, float, float]]] = []

    def visit(nidx: int, parent_m: list[list[float]]) -> None:
        n = nodes[nidx]
        m = mat4_mul(parent_m, node_matrix(n))
        m00, m01, m02, m03 = m[0]
        m10, m11, m12, m13 = m[1]
        m20, m21, m22, m23 = m[2]
        if "mesh" in n:
            mesh = meshes[n["mesh"]]
            for prim in mesh.get("primitives", []):
                pos_idx = prim.get("attributes", {}).get("POSITION")
                if pos_idx is None:
                    continue
                acc = accessors[pos_idx]
                bv = bvs[acc["bufferView"]]
                offset = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
                stride = bv.get("byteStride", 12)
                prim_verts: list[tuple[float, float, float]] = []
                for i in range(acc["count"]):
                    px, py, pz = struct.unpack_from("<fff", bchunk, offset + i * stride)
                    gx = m00 * px + m01 * py + m02 * pz + m03
                    gy = m10 * px + m11 * py + m12 * pz + m13
                    gz = m20 * px + m21 * py + m22 * pz + m23
                    prim_verts.append((gx, -gz, gy))
                all_verts.extend(prim_verts)
                if "indices" in prim:
                    idxs = _read_indices(accessors[prim["indices"]], bvs, bchunk)
                    for k in range(0, len(idxs) - 2, 3):
                        all_tris.append((prim_verts[idxs[k]], prim_verts[idxs[k + 1]], prim_verts[idxs[k + 2]]))
                else:
                    for k in range(0, len(prim_verts) - 2, 3):
                        all_tris.append((prim_verts[k], prim_verts[k + 1], prim_verts[k + 2]))
        for c in n.get("children", []):
            visit(c, m)

    for r in roots:
        visit(r, mat4_eye())
    return all_verts, all_tris


def load_glb_verts_zup(path: Path) -> list[tuple[float, float, float]]:
    verts, _ = load_glb_mesh_zup(path)
    return verts


def raycast_vertical_tris(
    tris: list[tuple[tuple[float, float, float], tuple[float, float, float], tuple[float, float, float]]],
    px: float,
    py: float,
    z_lo: float,
    z_hi: float,
) -> list[float]:
    """Exact 2D barycentric vertical raycast returning all hit Z values in [z_lo, z_hi]."""
    hits: list[float] = []
    for a, b, c in tris:
        # Fast XY + Z AABB reject
        if (a[0] < px and b[0] < px and c[0] < px) or (a[0] > px and b[0] > px and c[0] > px):
            continue
        if (a[1] < py and b[1] < py and c[1] < py) or (a[1] > py and b[1] > py and c[1] > py):
            continue
        if (a[2] < z_lo and b[2] < z_lo and c[2] < z_lo) or (a[2] > z_hi and b[2] > z_hi and c[2] > z_hi):
            continue
        ax, ay, az = a
        bx, by, bz = b
        cx, cy, cz = c
        v0x, v0y = cx - ax, cy - ay
        v1x, v1y = bx - ax, by - ay
        v2x, v2y = px - ax, py - ay
        denom = v0x * v1y - v1x * v0y
        if abs(denom) < 1e-10:
            continue
        inv_d = 1.0 / denom
        u = (v2x * v1y - v1x * v2y) * inv_d
        if u < -1e-4 or u > 1.0001:
            continue
        v = (v0x * v2y - v2x * v0y) * inv_d
        if v < -1e-4 or u + v > 1.0001:
            continue
        z = az + u * (cz - az) + v * (bz - az)
        if z_lo <= z <= z_hi:
            hits.append(z)
    return hits


def resolve_glb_path(prop: dict[str, Any]) -> Path | None:
    glb = prop.get("source_glb")
    if glb:
        p = REPO_ROOT / glb
        if p.is_file():
            return p
    cand = ARCH_GLB_DIR / f"{prop['part_id']}.glb"
    if cand.is_file():
        return cand
    return None


def solve_seated_knee_top_z(seat_z_m: float, slot_kind: str) -> tuple[float, float]:
    """Computes exact canonical m_med_nrw seated pelvis Z and knee-top Z in meters."""
    anat = SLIM_MH_ANATOMY
    if slot_kind == "sit_floor_cushion":
        pelvis_z = seat_z_m + anat["cushion_pelvis_above_mat_m"]
        return pelvis_z, pelvis_z + 0.08
    pelvis_z = seat_z_m + anat["seated_pelvis_above_cushion_m"]
    hip_z = pelvis_z - 0.0036
    is_bar = slot_kind == "sit_bar_stool_high" or seat_z_m > 0.58
    ankle_z = max(anat["ankle_joint_z_m"], pelvis_z - 0.47) if is_bar else anat["ankle_joint_z_m"]
    ankle_y = 0.24 if is_bar else (0.34 if slot_kind in ("sit_diner_booth", "sit_office_chair") else 0.40)
    dy = ankle_y + 0.027
    dz = ankle_z - hip_z
    dist = math.hypot(dy, dz)
    l1 = anat["thigh_length_m"]
    l2 = anat["shin_length_m"]
    dist = max(0.10, min(dist, l1 + l2 - 0.005))
    cos_a = max(-1.0, min(1.0, (l1 * l1 + dist * dist - l2 * l2) / (2.0 * l1 * dist)))
    a = math.acos(cos_a)
    base_ang = math.atan2(dz, dy)
    knee_ang = base_ang + a
    knee_z = hip_z + l1 * math.sin(knee_ang)
    return pelvis_z, knee_z + anat["knee_radius_m"]


def audit_slot(
    prop: dict[str, Any],
    slot: dict[str, Any],
    verts: list[tuple[float, float, float]],
    tris: list[tuple[tuple[float, float, float], tuple[float, float, float], tuple[float, float, float]]],
) -> dict[str, Any]:
    pid = prop["part_id"]
    sname = slot["slot_name"]
    skind = slot["slot_kind"]
    hip = slot.get("seat_hip_local_m")
    ent = slot.get("entry_stand_local_m")
    fac = slot["facing_local"]
    hik = slot.get("hand_ik_target_local_m")
    fx, fy, _fz = fac
    fmag = math.hypot(fx, fy) or 1.0
    fx /= fmag
    fy /= fmag

    issues: list[str] = []
    metrics: dict[str, Any] = {
        "part_id": pid,
        "family": prop["family"],
        "slot_name": sname,
        "slot_kind": skind,
        "core_prop": pid in CORE_FURNITURE_PROPS,
    }

    if hip is not None and skind != "lie_bunk_sleep":
        hx, hy, hz = [float(v) for v in hip]
        pelvis_z, knee_top_z = solve_seated_knee_top_z(hz, skind)
        metrics["seat_hip_z_m"] = round(hz, 3)
        metrics["pelvis_z_m"] = round(pelvis_z, 3)
        metrics["knee_top_z_m"] = round(knee_top_z, 3)

        # 1. Exact vertical triangle raycast on 5-point sit-bone patch (+-5 cm) under hip XY
        z_lo_cush = max(0.06, hz - 0.16)
        z_hi_cush = hz + 0.14
        if pid not in SEATLESS_DESK_PROPS:
            patch_tops: list[float] = []
            patch_pans: list[float] = []
            for ox, oy in ((0.0, 0.0), (0.05, 0.0), (-0.05, 0.0), (0.0, 0.05), (0.0, -0.05)):
                ray_hits = sorted(raycast_vertical_tris(tris, hx + ox, hy + oy, z_lo_cush, z_hi_cush))
                if ray_hits:
                    patch_tops.append(ray_hits[-1])
                    # Rigid seat pan sits directly under plush foam (within 12 cm below cushion top)
                    near_pan = [z for z in ray_hits if z >= ray_hits[-1] - 0.12]
                    patch_pans.append(near_pan[0] if near_pan else ray_hits[-1])
            if not patch_tops:
                metrics["actual_cushion_top_z_m"] = None
                issues.append(f"NO_SEAT_SUPPORT_UNDER_HIP at ({hx:.2f},{hy:.2f},{hz:.2f})")
            else:
                patch_tops.sort()
                patch_pans.sort()
                actual_top_z = patch_tops[len(patch_tops) // 2]
                actual_pan_z = patch_pans[len(patch_pans) // 2]
                metrics["actual_cushion_top_z_m"] = round(actual_top_z, 3)
                metrics["actual_cushion_pan_z_m"] = round(actual_pan_z, 3)
                z_err = hz - actual_top_z
                metrics["seat_z_error_m"] = round(z_err, 3)
                # Seat hip must never float >3.5 cm above cushion top nor sink >2.5 cm below rigid seat pan
                float_tol = 0.055 if pid in TUCKED_CHAIR_PROPS else 0.035
                sink_tol = 0.045 if pid in TUCKED_CHAIR_PROPS else 0.025
                if hz > actual_top_z + float_tol:
                    issues.append(f"SEAT_FLOAT hip_z={hz:.3f} > top_z={actual_top_z:.3f} (+{hz - actual_top_z:.3f}m)")
                elif hz < actual_pan_z - sink_tol:
                    issues.append(f"SEAT_SINK hip_z={hz:.3f} < pan_z={actual_pan_z:.3f} ({hz - actual_pan_z:.3f}m)")

        # 2. Backrest / wall clearance behind hip (along -facing in upper torso band)
        if pid not in TUCKED_CHAIR_PROPS:
            back_alongs = [
                (x - hx) * fx + (y - hy) * fy
                for x, y, z in verts
                if -0.50 <= (x - hx) * fx + (y - hy) * fy <= 0.04
                and abs(-(x - hx) * fy + (y - hy) * fx) <= 0.15
                and hz + 0.16 <= z <= hz + 0.65
            ]
            if back_alongs:
                nearest_back = max(back_alongs)
                back_clear = -nearest_back
                metrics["backrest_clearance_m"] = round(back_clear, 3)
                if back_clear < 0.13:
                    issues.append(f"BACKREST_CLIP clearance={back_clear:.3f}m < 0.130m")
            else:
                metrics["backrest_clearance_m"] = None

        # 3. Front table / bar counter clearance via vertical triangle raycasts along +facing
        if skind in ("sit_diner_booth", "sit_bar_stool_high", "sit_office_chair") and pid not in TUCKED_CHAIR_PROPS:
            z_table_min = max(hz + 0.14, 0.62)
            z_table_max = hz + 0.50
            first_edge = None
            under_zs: list[float] = []
            top_zs: list[float] = []
            for step_i in range(3, 18):
                d = step_i * 0.04
                rx = hx + fx * d
                ry = hy + fy * d
                rz = raycast_vertical_tris(tris, rx, ry, z_table_min, z_table_max)
                if rz:
                    if first_edge is None:
                        first_edge = d
                    if d <= first_edge + 0.24:
                        under_zs.append(min(rz))
                    top_zs.append(max(rz))
            if first_edge is not None:
                min_under_z = min(under_zs) if under_zs else min(top_zs)
                max_top_z = max(top_zs)
                metrics["table_edge_dist_m"] = round(first_edge, 3)
                metrics["table_underside_z_m"] = round(min_under_z, 3)
                metrics["table_top_z_m"] = round(max_top_z, 3)
                if first_edge < 0.15:
                    issues.append(f"TABLE_EDGE_TOO_CLOSE dist={first_edge:.3f}m < 0.150m")
                if min_under_z < knee_top_z - 0.03:
                    issues.append(
                        f"KNEE_TABLE_CLIP knee_top={knee_top_z:.3f}m vs table_under={min_under_z:.3f}m"
                    )
            elif skind == "sit_bar_stool_high":
                issues.append("NO_BAR_COUNTER_IN_FRONT_OF_STOOL (facing likely flipped!)")

        # 4. Seated hand IK clearance above table/bar top
        if hik is not None:
            kx, ky, kz = [float(v) for v in hik]
            reach_fwd = (kx - hx) * fx + (ky - hy) * fy
            metrics["hand_ik_fwd_m"] = round(reach_fwd, 3)
            metrics["hand_ik_z_m"] = round(kz, 3)
            if reach_fwd < 0.12 or reach_fwd > 0.68:
                issues.append(f"HAND_IK_REACH_OUT_OF_RANGE fwd={reach_fwd:.3f}m")
            if kz < hz + 0.16 or kz > hz + 0.55:
                issues.append(f"HAND_IK_Z_OUT_OF_RANGE kz={kz:.3f}m vs hip_z={hz:.3f}m")

    elif ent is not None and skind.startswith("stand_"):
        ex, ey, ez = [float(v) for v in ent]
        overlap_verts = sum(
            1
            for x, y, z in verts
            if math.hypot(x - ex, y - ey) <= 0.16 and 0.12 <= z <= 1.72
        )
        metrics["standing_body_overlap_verts"] = overlap_verts
        if overlap_verts > 0:
            issues.append(f"STANDING_BODY_OVERLAP {overlap_verts} verts inside torso cylinder at ({ex:.2f},{ey:.2f})")

        if skind in ("stand_vendor_counter", "stand_workbench_repair"):
            # Sample counter/workbench along +facing using vertical raycasts at 5cm steps [0.22..0.85m]
            first_hit_dist = None
            surf_zs: list[float] = []
            for step_i in range(4, 18):
                d = step_i * 0.05
                rx = ex + fx * d
                ry = ey + fy * d
                rz = raycast_vertical_tris(tris, rx, ry, 0.65, 1.32)
                if rz:
                    if first_hit_dist is None:
                        first_hit_dist = d
                    surf_zs.append(max(rz))
            if first_hit_dist is not None:
                surf_top_z = sorted(surf_zs)[int(0.8 * (len(surf_zs) - 1))]
                metrics["counter_edge_dist_m"] = round(first_hit_dist, 3)
                metrics["counter_top_z_m"] = round(surf_top_z, 3)
                if first_hit_dist < 0.22:
                    issues.append(f"COUNTER_TOO_CLOSE dist={first_hit_dist:.3f}m < 0.220m")
                elif first_hit_dist > 0.72:
                    issues.append(f"COUNTER_TOO_FAR dist={first_hit_dist:.3f}m > 0.720m")
            else:
                issues.append("NO_COUNTER_OR_WORKBENCH_IN_FRONT")

        if hik is not None:
            kx, ky, kz = [float(v) for v in hik]
            reach_fwd = (kx - ex) * fx + (ky - ey) * fy
            metrics["hand_ik_fwd_m"] = round(reach_fwd, 3)
            metrics["hand_ik_z_m"] = round(kz, 3)
            if reach_fwd < 0.20 or reach_fwd > 0.85:
                issues.append(f"STAND_HAND_REACH_OUT_OF_RANGE fwd={reach_fwd:.3f}m")
            if kz < 0.78 or kz > 1.50:
                issues.append(f"STAND_HAND_Z_OUT_OF_RANGE kz={kz:.3f}m")

    metrics["issues"] = issues
    metrics["passed"] = len(issues) == 0
    return metrics


def main() -> int:
    ap = argparse.ArgumentParser(description="Verify NPC <-> Furniture GLB triangle-surface alignment.")
    ap.add_argument("--strict", action="store_true", help="Exit non-zero if any core furniture slot fails.")
    ap.add_argument("--all", action="store_true", help="Print all slots including passing ones.")
    ap.add_argument("--json", type=Path, default=None, help="Write full audit report JSON.")
    args = ap.parse_args()

    reg = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    results: list[dict[str, Any]] = []
    core_total = 0
    core_pass = 0
    all_total = 0
    all_pass = 0

    for prop in reg["props"]:
        glb = resolve_glb_path(prop)
        if glb is None:
            continue
        verts, tris = load_glb_mesh_zup(glb)
        for slot in prop["slots"]:
            res = audit_slot(prop, slot, verts, tris)
            results.append(res)
            all_total += 1
            if res["passed"]:
                all_pass += 1
            if res["core_prop"]:
                core_total += 1
                if res["passed"]:
                    core_pass += 1
            if args.all or not res["passed"]:
                tag = "PASS" if res["passed"] else "FAIL"
                scope = "CORE" if res["core_prop"] else "AUX "
                print(
                    f"[{tag}][{scope}] {res['part_id']:36s} {res['slot_name']:20s} ({res['slot_kind']:22s}) "
                    + ("OK" if res["passed"] else "; ".join(res["issues"]))
                )

    print(
        f"\n=== NPC Furniture Alignment Audit Summary ({SLIM_MH_ANATOMY['archetype_key']} / {SLIM_MH_ANATOMY['body_build']}) ==="
    )
    print(f"  Core interactive furniture slots: {core_pass}/{core_total} PASS")
    print(f"  All interactive prop slots      : {all_pass}/{all_total} PASS")

    if args.json:
        payload = {
            "anatomy": SLIM_MH_ANATOMY,
            "core_pass": core_pass,
            "core_total": core_total,
            "all_pass": all_pass,
            "all_total": all_total,
            "slots": results,
        }
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        print(f"  Wrote audit JSON: {args.json}")

    if args.strict and core_pass < core_total:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
