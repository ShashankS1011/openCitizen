#!/usr/bin/env python3
"""Comprehensive CPU Audit Suite for V7 Ship Cockpit Sightlines, Walkable Interior Density,
Elevator/Stair Alignment, Collision Walkability, and Exterior Material/Geometry Sanity.

Runs 100% offline in pure stdlib Python 3 (ZERO Blender invocation, ZERO AWS GPU calls) across
ALL 8 V7 ships:
  wyvern_v7, shrike_v7, halcyon_v7, bastion_v7, kestrel_v7, sovereign_v7, nightjar_v7, foundry_v7

Audit Pillars:
  1. Pilot Cockpit / Bridge Sightlines:
       - Mathematical clearance of forward nose, brow, chin, canopy rails, and bridge mullions from
         each ship's `PILOT_EYE_POS` / `BRIDGE_EYE_POS` (`>= 95%` forward cone, `100%` center cone,
         downward nose visibility strictly below `-6 deg`).
       - Strict build-time BVH sightline gates (`clear_pct >= 95.0` & `center_cone_clear`) in all 8 builders.
       - Pure-Python exact 2-degree Möller-Trumbore 3D `.glb` raycaster verifying exported `.glb` meshes
         (automatically enforces on every up-to-date `.glb`, or ALL 8 when `STRICT_EXPORTED_GLB=1`).
  2. Walkable Multi-Room Interior Density, Lighting & Vertical Access:
       - Connected `walk_graph` BFS across all decks of all 7 walkable ships.
       - Dedicated UE5 interior `lights` covering EVERY walkable room (ZERO dark/unlit rooms!).
       - Verified multi-room furniture, wall cladding, cargo/locker, and conduit props in every
         large walkable compartment (including Halcyon cargo/quarters, Bastion mess/medbay/catwalks,
         Foundry aft cargo bay & Deck 1 crew hab/galley, Sovereign mess/ready room, Kestrel/Nightjar/Wyvern).
       - Elevator stop Z alignment vs `decks`, Track E2 call panel height (`z + 1.38 m`), `walk_links`,
         open shaft/stairwell floor cutouts, and `_c.glb` collision walkability raycast!
  3. Exterior Material, Zero-Clearcoat, Zero-Orange/Olive & Grounded Ramp Sanity:
       - `0` generic `sc_ext_*` kit parts, `8` unique ship-specific bespoke parts per ship.
       - `Coat Weight == 0.0` in builder scripts, JSON reports, AND exported `.glb` `KHR_materials_clearcoat`.
       - `0` unmapped material slots, `0` `MI_PBR_IndustrialAmber`, `0` `MI_PBR_OliveArmor` via
         `import_modular_kits.resolve_material_instance_path()`, and `0` orange/olive hull PBR colors.
       - Valid `_c.glb` collision proxy and flush grounded boarding ramps / landing gear on all 8 ships.

Usage:
    python3 -m unittest Tools/tests/test_ships_v7_cockpit_and_interiors.py -v
    STRICT_EXPORTED_GLB=1 python3 -m unittest Tools/tests/test_ships_v7_cockpit_and_interiors.py -v
"""

from __future__ import annotations

import ast
import importlib
import json
import math
import os
import py_compile
import re
import struct
import sys
import unittest
from collections import defaultdict, deque
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
BLENDER_DIR = REPO_ROOT / "Tools" / "blender"
SHIPS_V7_DIR = BLENDER_DIR / "ships_v7"
GEN_SHIPS_V7_DIR = REPO_ROOT / "SourceAssets" / "generated" / "ships_v7"
CONTENT_V7_DIR = REPO_ROOT / "Content" / "Ships" / "V7"
UNREAL_DIR = REPO_ROOT / "Tools" / "unreal"

for p in (str(BLENDER_DIR), str(UNREAL_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import import_modular_kits as imk  # noqa: E402

ALL_V7_SHIPS: tuple[str, ...] = (
    "wyvern_v7",
    "shrike_v7",
    "halcyon_v7",
    "bastion_v7",
    "kestrel_v7",
    "sovereign_v7",
    "nightjar_v7",
    "foundry_v7",
)

WALKABLE_V7_SHIPS: tuple[str, ...] = (
    "wyvern_v7",
    "halcyon_v7",
    "bastion_v7",
    "kestrel_v7",
    "sovereign_v7",
    "nightjar_v7",
    "foundry_v7",
)

MULTI_DECK_V7_SHIPS: tuple[str, ...] = (
    "halcyon_v7",
    "bastion_v7",
    "sovereign_v7",
    "foundry_v7",
)

ELEVATOR_V7_SHIPS: tuple[str, ...] = (
    "bastion_v7",
    "foundry_v7",
)

STRICT_EXPORTED_GLB = os.environ.get("STRICT_EXPORTED_GLB", "0") == "1"


# ---------------------------------------------------------------------------
# Pure-Stdlib GLB Loader + Möller-Trumbore Raycaster Helpers
# ---------------------------------------------------------------------------
def _mat4_mul(a: list[list[float]], b: list[list[float]]) -> list[list[float]]:
    out = [[0.0] * 4 for _ in range(4)]
    for i in range(4):
        ai0, ai1, ai2, ai3 = a[i]
        for j in range(4):
            out[i][j] = ai0 * b[0][j] + ai1 * b[1][j] + ai2 * b[2][j] + ai3 * b[3][j]
    return out


def _node_local_matrix(node: dict[str, Any]) -> list[list[float]]:
    if "matrix" in node:
        m = node["matrix"]
        return [
            [m[0], m[4], m[8], m[12]],
            [m[1], m[5], m[9], m[13]],
            [m[2], m[6], m[10], m[14]],
            [m[3], m[7], m[11], m[15]],
        ]
    t = node.get("translation", [0.0, 0.0, 0.0])
    r = node.get("rotation", [0.0, 0.0, 0.0, 1.0])
    s = node.get("scale", [1.0, 1.0, 1.0])
    x, y, z, w = r
    xx, yy, zz = x * x, y * y, z * z
    xy, xz, yz = x * y, x * z, y * z
    wx, wy, wz = w * x, w * y, w * z
    sx, sy, sz = s
    return [
        [(1.0 - 2.0 * (yy + zz)) * sx, (2.0 * (xy - wz)) * sy, (2.0 * (xz + wy)) * sz, t[0]],
        [(2.0 * (xy + wz)) * sx, (1.0 - 2.0 * (xx + zz)) * sy, (2.0 * (yz - wx)) * sz, t[1]],
        [(2.0 * (xz - wy)) * sx, (2.0 * (yz + wx)) * sy, (1.0 - 2.0 * (xx + yy)) * sz, t[2]],
        [0.0, 0.0, 0.0, 1.0],
    ]


def _xform_pt(m: list[list[float]], p: tuple[float, float, float]) -> tuple[float, float, float]:
    x, y, z = p
    return (
        m[0][0] * x + m[0][1] * y + m[0][2] * z + m[0][3],
        m[1][0] * x + m[1][1] * y + m[1][2] * z + m[1][3],
        m[2][0] * x + m[2][1] * y + m[2][2] * z + m[2][3],
    )


def _gltf_to_blender(p: tuple[float, float, float]) -> tuple[float, float, float]:
    return (p[0], -p[2], p[1])


def _load_glb(path: Path) -> tuple[dict[str, Any], bytes]:
    with path.open("rb") as f:
        magic, _ver, total_len = struct.unpack("<4sII", f.read(12))
        if magic != b"glTF":
            raise ValueError(f"{path}: invalid GLB magic {magic!r}")
        json_len, _json_type = struct.unpack("<II", f.read(8))
        gltf = json.loads(f.read(json_len))
        bin_data = b""
        if f.tell() < total_len:
            bin_len, _bin_type = struct.unpack("<II", f.read(8))
            bin_data = f.read(bin_len)
    return gltf, bin_data


def _read_accessor(gltf: dict[str, Any], bin_data: bytes, acc_idx: int) -> list[Any]:
    acc = gltf["accessors"][acc_idx]
    bv = gltf["bufferViews"][acc["bufferView"]]
    offset = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    count = acc["count"]
    ctype = acc["componentType"]
    atype = acc["type"]
    ncomp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[atype]
    fmt_char = {5120: "b", 5121: "B", 5122: "h", 5123: "H", 5125: "I", 5126: "f"}[ctype]
    comp_size = struct.calcsize(fmt_char)
    stride = bv.get("byteStride", ncomp * comp_size)
    if stride == ncomp * comp_size:
        vals = struct.unpack_from(f"<{count * ncomp}{fmt_char}", bin_data, offset)
        if ncomp == 1:
            return list(vals)
        return [vals[i : i + ncomp] for i in range(0, len(vals), ncomp)]
    out = []
    for i in range(count):
        v = struct.unpack_from(f"<{ncomp}{fmt_char}", bin_data, offset + i * stride)
        out.append(v[0] if ncomp == 1 else v)
    return out


def _ray_aabb(
    orig: tuple[float, float, float],
    inv_dir: tuple[float, float, float],
    bmin: list[float],
    bmax: list[float],
    t_max: float,
) -> bool:
    tx1 = (bmin[0] - orig[0]) * inv_dir[0]
    tx2 = (bmax[0] - orig[0]) * inv_dir[0]
    tmin = tx1 if tx1 < tx2 else tx2
    tmax = tx2 if tx1 < tx2 else tx1

    ty1 = (bmin[1] - orig[1]) * inv_dir[1]
    ty2 = (bmax[1] - orig[1]) * inv_dir[1]
    tymin = ty1 if ty1 < ty2 else ty2
    tymax = ty2 if ty1 < ty2 else ty1
    if tymin > tmin:
        tmin = tymin
    if tymax < tmax:
        tmax = tymax

    tz1 = (bmin[2] - orig[2]) * inv_dir[2]
    tz2 = (bmax[2] - orig[2]) * inv_dir[2]
    tzmin = tz1 if tz1 < tz2 else tz2
    tzmax = tz2 if tz1 < tz2 else tz1
    if tzmin > tmin:
        tmin = tzmin
    if tzmax < tmax:
        tmax = tzmax

    return tmax >= max(0.0, tmin) and tmin <= t_max


def _ray_tri(
    ox: float, oy: float, oz: float,
    dx: float, dy: float, dz: float,
    v0: tuple[float, float, float],
    v1: tuple[float, float, float],
    v2: tuple[float, float, float],
    t_min: float,
    t_max: float,
) -> float | None:
    e1x, e1y, e1z = v1[0] - v0[0], v1[1] - v0[1], v1[2] - v0[2]
    e2x, e2y, e2z = v2[0] - v0[0], v2[1] - v0[1], v2[2] - v0[2]
    px = dy * e2z - dz * e2y
    py = dz * e2x - dx * e2z
    pz = dx * e2y - dy * e2x
    det = e1x * px + e1y * py + e1z * pz
    if -1e-8 < det < 1e-8:
        return None
    inv_det = 1.0 / det
    tx, ty, tz = ox - v0[0], oy - v0[1], oz - v0[2]
    u = (tx * px + ty * py + tz * pz) * inv_det
    if u < 0.0 or u > 1.0:
        return None
    qx = ty * e1z - tz * e1y
    qy = tz * e1x - tx * e1z
    qz = tx * e1y - ty * e1x
    v = (dx * qx + dy * qy + dz * qz) * inv_det
    if v < 0.0 or u + v > 1.0:
        return None
    t = (e2x * qx + e2y * qy + e2z * qz) * inv_det
    if t_min < t < t_max:
        return t
    return None


def _raycast_glb_sightline_dense(
    glb_path: Path,
    eye_bl: tuple[float, float, float],
    max_dist: float = 40.0,
) -> dict[str, Any]:
    """Runs an exact 2-degree Möller-Trumbore raycast directly on exported GLB geometry."""
    gltf, bin_data = _load_glb(glb_path)
    nodes = gltf.get("nodes", [])
    parent_of: dict[int, int] = {}
    for idx, n in enumerate(nodes):
        for ch in n.get("children", []):
            parent_of[ch] = idx
    world_mats: dict[int, list[list[float]]] = {}

    def get_world(idx: int) -> list[list[float]]:
        if idx in world_mats:
            return world_mats[idx]
        lm = _node_local_matrix(nodes[idx])
        wm = _mat4_mul(get_world(parent_of[idx]), lm) if idx in parent_of else lm
        world_mats[idx] = wm
        return wm

    mat_names = [m.get("name", f"mat_{i}") for i, m in enumerate(gltf.get("materials", []))]
    ignore_subs = (
        "canopy_glass", "canopy_gold_glass", "bridge_glass",
        "glass_clear", "glass_sapphire", "glass_smoked", "emi_",
    )
    meshes = gltf.get("meshes", [])
    pos_cache: dict[int, list[Any]] = {}
    idx_cache: dict[int, list[Any]] = {}
    fwd_prims: list[tuple[str, str, list[float], list[float], list[Any]]] = []
    ex, ey, ez = eye_bl

    for n_idx, node in enumerate(nodes):
        if "mesh" not in node:
            continue
        wm = get_world(n_idx)
        n_name = node.get("name", f"node_{n_idx}")
        for prim in meshes[node["mesh"]].get("primitives", []):
            pos_acc = prim["attributes"].get("POSITION")
            if pos_acc is None:
                continue
            mat_idx = prim.get("material")
            mname = mat_names[mat_idx] if mat_idx is not None else "none"
            if any(sub in mname.lower() for sub in ignore_subs):
                continue
            acc = gltf["accessors"][pos_acc]
            lmin, lmax = acc.get("min", [0, 0, 0]), acc.get("max", [0, 0, 0])
            pbmin, pbmax = [1e9, 1e9, 1e9], [-1e9, -1e9, -1e9]
            for cx in (lmin[0], lmax[0]):
                for cy in (lmin[1], lmax[1]):
                    for cz in (lmin[2], lmax[2]):
                        wp = _gltf_to_blender(_xform_pt(wm, (cx, cy, cz)))
                        for k in range(3):
                            pbmin[k] = min(pbmin[k], wp[k])
                            pbmax[k] = max(pbmax[k], wp[k])
            if pbmax[0] < ex + 0.15 or pbmin[0] > ex + max_dist:
                continue
            dx_hi = max(0.2, pbmax[0] - ex)
            if pbmin[1] > ey + dx_hi * 0.85 or pbmax[1] < ey - dx_hi * 0.85:
                continue
            if pbmin[2] > ez + dx_hi * 0.55 or pbmax[2] < ez - dx_hi * 0.45:
                continue

            if pos_acc not in pos_cache:
                pos_cache[pos_acc] = _read_accessor(gltf, bin_data, pos_acc)
            wverts = [_gltf_to_blender(_xform_pt(wm, v)) for v in pos_cache[pos_acc]]
            idx_acc = prim.get("indices")
            if idx_acc is not None:
                if idx_acc not in idx_cache:
                    idx_cache[idx_acc] = _read_accessor(gltf, bin_data, idx_acc)
                indices = idx_cache[idx_acc]
            else:
                indices = list(range(len(wverts)))

            tris = []
            tbmin, tbmax = [1e9, 1e9, 1e9], [-1e9, -1e9, -1e9]
            for ti in range(0, len(indices) - 2, 3):
                v0, v1, v2 = wverts[indices[ti]], wverts[indices[ti + 1]], wverts[indices[ti + 2]]
                mx = max(v0[0], v1[0], v2[0])
                mnx = min(v0[0], v1[0], v2[0])
                if mx < ex + 0.15 or mnx > ex + max_dist:
                    continue
                dxf = max(0.2, mx - ex)
                mny, mxy = min(v0[1], v1[1], v2[1]), max(v0[1], v1[1], v2[1])
                if mny > ey + dxf * 0.70 or mxy < ey - dxf * 0.70:
                    continue
                mnz, mxz = min(v0[2], v1[2], v2[2]), max(v0[2], v1[2], v2[2])
                if mnz > ez + dxf * 0.45 or mxz < ez - dxf * 0.35:
                    continue
                tris.append((v0, v1, v2))
                tbmin[0], tbmax[0] = min(tbmin[0], mnx), max(tbmax[0], mx)
                tbmin[1], tbmax[1] = min(tbmin[1], mny), max(tbmax[1], mxy)
                tbmin[2], tbmax[2] = min(tbmin[2], mnz), max(tbmax[2], mxz)

            if tris:
                if len(tris) > 256:
                    bins: dict[tuple[int, int], list[Any]] = defaultdict(list)
                    ys = max(0.01, tbmax[1] - tbmin[1])
                    zs = max(0.01, tbmax[2] - tbmin[2])
                    for tri in tris:
                        cy = (tri[0][1] + tri[1][1] + tri[2][1]) / 3.0
                        cz = (tri[0][2] + tri[1][2] + tri[2][2]) / 3.0
                        bins[(min(7, max(0, int(8 * (cy - tbmin[1]) / ys))),
                              min(7, max(0, int(8 * (cz - tbmin[2]) / zs))))].append(tri)
                    for btris in bins.values():
                        bb0, bb1 = [1e9, 1e9, 1e9], [-1e9, -1e9, -1e9]
                        for v0, v1, v2 in btris:
                            for v in (v0, v1, v2):
                                for k in range(3):
                                    bb0[k] = min(bb0[k], v[k])
                                    bb1[k] = max(bb1[k], v[k])
                        fwd_prims.append((n_name, mname, bb0, bb1, btris))
                else:
                    fwd_prims.append((n_name, mname, tbmin, tbmax, tris))

    def cast_one(yaw_d: float, pitch_d: float) -> tuple[str, str, float] | None:
        yr, pr = math.radians(yaw_d), math.radians(pitch_d)
        dx, dy, dz = math.cos(pr) * math.cos(yr), math.cos(pr) * math.sin(yr), math.sin(pr)
        inv_d = (
            1.0 / dx if abs(dx) > 1e-9 else 1e9,
            1.0 / dy if abs(dy) > 1e-9 else 1e9,
            1.0 / dz if abs(dz) > 1e-9 else 1e9,
        )
        best_t = max_dist
        best_hit = None
        for n_name, mname, bb0, bb1, tris in fwd_prims:
            if not _ray_aabb(eye_bl, inv_d, bb0, bb1, best_t):
                continue
            for v0, v1, v2 in tris:
                t = _ray_tri(ex, ey, ez, dx, dy, dz, v0, v1, v2, 0.22, best_t)
                if t is not None:
                    best_t = t
                    best_hit = (n_name, mname, round(t, 2))
        return best_hit

    total, clear, center_total, center_clear = 0, 0, 0, 0
    blockers: dict[str, int] = defaultdict(int)
    for pitch_d in range(-6, 15, 2):
        for yaw_d in range(-24, 25, 2):
            total += 1
            in_center = abs(yaw_d) <= 16 and -2 <= pitch_d <= 10
            if in_center:
                center_total += 1
            hit = cast_one(yaw_d, pitch_d)
            if hit is None:
                clear += 1
                if in_center:
                    center_clear += 1
            else:
                blockers[f"{hit[0]}::{hit[1]}"] += 1

    return {
        "total_rays": total,
        "clear_rays": clear,
        "clear_pct": round(100.0 * clear / max(1, total), 2),
        "center_clear_pct": round(100.0 * center_clear / max(1, center_total), 2),
        "blockers": dict(blockers),
    }


def _extract_collision_tris(col_glb: Path) -> list[tuple[Any, Any, Any]]:
    gltf, bin_data = _load_glb(col_glb)
    tris = []
    for n in gltf.get("nodes", []):
        if "mesh" not in n:
            continue
        wm = _node_local_matrix(n)
        for p in gltf["meshes"][n["mesh"]]["primitives"]:
            verts = [_gltf_to_blender(_xform_pt(wm, v)) for v in _read_accessor(gltf, bin_data, p["attributes"]["POSITION"])]
            indices = _read_accessor(gltf, bin_data, p["indices"]) if "indices" in p else list(range(len(verts)))
            for i in range(0, len(indices) - 2, 3):
                tris.append((verts[indices[i]], verts[indices[i + 1]], verts[indices[i + 2]]))
    return tris


def _load_builder_module(ship_id: str):
    return importlib.import_module(f"ships_v7.build_{ship_id}")


def _offline_report(ship_id: str) -> dict[str, Any]:
    mod = _load_builder_module(ship_id)
    fn = getattr(mod, f"build_{ship_id}_report_dict")
    return fn()


def _is_walk_graph_connected(walk_graph: dict[str, Any]) -> bool:
    nodes = walk_graph.get("nodes", [])
    edges = walk_graph.get("edges", [])
    if not nodes:
        return False
    adj: dict[int, set[int]] = {i: set() for i in range(len(nodes))}
    for e in edges:
        a, b = int(e[0]), int(e[1])
        if a not in adj or b not in adj:
            return False
        adj[a].add(b)
        adj[b].add(a)
    vis = {0}
    q = deque([0])
    while q:
        u = q.popleft()
        for v in adj[u]:
            if v not in vis:
                vis.add(v)
                q.append(v)
    return len(vis) == len(nodes)


# ---------------------------------------------------------------------------
# 1. Builder Syntax & Strict Cockpit / Bridge Sightline Invariants (All 8 Ships)
# ---------------------------------------------------------------------------
class TestV7CockpitSightlines(unittest.TestCase):
    def test_all_eight_builders_compile_and_enforce_strict_sightline_gates(self) -> None:
        for ship_id in ALL_V7_SHIPS:
            script = SHIPS_V7_DIR / f"build_{ship_id}.py"
            self.assertTrue(script.is_file(), f"Missing builder {script}")
            py_compile.compile(str(script), doraise=True)
            src = script.read_text(encoding="utf-8")
            ast.parse(src, filename=str(script))
            with self.subTest(ship=ship_id):
                # Must run a 3D BVH sightline audit AND gate on >= 95% clear or 100% unobstructed!
                has_100_gate = 'pass_100pct_clear' in src
                has_95_gate = 'clear_pct"]) < 95.0' in src or "clear_pct'] < 95.0" in src
                self.assertTrue(
                    has_100_gate or has_95_gate,
                    f"{ship_id}: builder must enforce >= 95.0% clear (or pass_100pct_clear) BVH sightline gate!",
                )

    def test_wyvern_v7_frameless_forward_canopy_eliminates_diagonal_bars(self) -> None:
        src = (SHIPS_V7_DIR / "build_wyvern_v7.py").read_text(encoding="utf-8")
        # Structural c_top rails must begin at i >= 2 (behind pilot eye), NOT i == 0 across ±14..24 deg!
        self.assertRegex(
            src,
            r"\(c_top_r,\s*0\.068,\s*2\)",
            "Wyvern V7 c_top_r canopy rail must start at i_start=2 so forward windshield is frameless!",
        )
        self.assertRegex(
            src,
            r"\(c_top_l,\s*0\.068,\s*2\)",
            "Wyvern V7 c_top_l canopy rail must start at i_start=2 so forward windshield is frameless!",
        )

    def test_sovereign_v7_bridge_uses_wide_span_glazing_without_center_mullions(self) -> None:
        src = (SHIPS_V7_DIR / "build_sovereign_v7.py").read_text(encoding="utf-8")
        # Must NOT place aw_bridge_panoramic_mullion_bay (whose ±0.66m mullions cut ±12 deg center cone!)
        self.assertNotIn(
            'place_aw("aw_bridge_panoramic_mullion_bay"',
            src,
            "Sovereign V7 must NOT use narrow-mullion aw_bridge_panoramic_mullion_bay across center bridge view!",
        )
        # Wide-span glazing posts must sit strictly outside ±28 deg arc!
        self.assertIn("ang_posts = (-68.0, -28.0, +28.0, +68.0)", src)
        # Verify mathematically that ±28 deg posts sit > 30 deg yaw from BRIDGE_EYE_POS
        mod = _load_builder_module("sovereign_v7")
        eye_x = float(mod.BRIDGE_EYE_POS[0])
        arc_cx, rx_g, ry_p = 17.50, 5.35, 4.25
        post_x = arc_cx + rx_g * math.cos(math.radians(28.0))
        post_dy = ry_p * math.sin(math.radians(28.0))
        yaw_deg = math.degrees(math.atan2(post_dy, post_x - eye_x))
        self.assertGreater(yaw_deg, 30.0, f"Sovereign V7 inner bridge post yaw={yaw_deg:.1f} deg too narrow!")

    def test_kestrel_and_nightjar_nose_and_tub_clear_downward_sightline_no_flat_hud_wall(self) -> None:
        for ship_id, min_down_deg in (("kestrel_v7", 9.0), ("nightjar_v7", 9.0)):
            mod = _load_builder_module(ship_id)
            src = (SHIPS_V7_DIR / f"build_{ship_id}.py").read_text(encoding="utf-8")
            with self.subTest(ship=ship_id):
                # Hollow U-tub MUST NOT cap_end=True across the open front behind the HUD!
                self.assertIn(
                    "cap_end=False",
                    src,
                    f"{ship_id}: cockpit U-tub must use cap_end=False to avoid flat vertical wall behind HUD!",
                )
                eye_x, _eye_y, eye_z = mod.PILOT_EYE_POS
                if ship_id == "kestrel_v7":
                    for idx_n, (x, *_mid, zcr) in enumerate(mod.PORT_NOSE_STATIONS):
                        if x > eye_x + 0.5:
                            el_deg = math.degrees(math.atan2(zcr - eye_z, x - eye_x))
                            limit = -min_down_deg if idx_n == 0 else -6.8
                            self.assertLess(
                                el_deg, limit,
                                f"Kestrel nose station x={x} z={zcr} sits at {el_deg:.1f} deg (need < {limit} deg)!",
                            )
                else:
                    for tag, x, z_top in mod.NIGHTJAR_V7_BOW_SIGHTLINE_STATIONS:
                        el_deg = math.degrees(math.atan2(z_top - eye_z, x - eye_x))
                        limit = -min_down_deg if "canopy_nose" in tag else -6.2
                        self.assertLess(
                            el_deg, limit,
                            f"Nightjar bow station {tag} (x={x}, z={z_top}) sits at {el_deg:.1f} deg (need < {limit} deg)!",
                        )

    def test_shrike_halcyon_bastion_foundry_mathematical_sightlines(self) -> None:
        # Shrike mandibles strictly below -6 deg
        shk = _load_builder_module("shrike_v7")
        ex, _, ez = shk.PILOT_EYE_POS
        for st in shk.MANDIBLE_STATIONS:
            x, zt = st[0], max(st[-2], st[-1])
            if x > ex + 0.5:
                el = math.degrees(math.atan2(zt - ez, x - ex))
                self.assertLess(el, -6.0, f"Shrike mandible x={x} blocks -6 deg downward sightline ({el:.1f} deg)")

        # Halcyon nose beak strictly below -6 deg
        hal = _load_builder_module("halcyon_v7")
        ex, _, ez = hal.PILOT_EYE_POS
        for x, _yb, _yc, _yt, _zb, _zc, zt in hal.NOSE_BEAK_STATIONS:
            if x > ex + 0.5:
                el = math.degrees(math.atan2(zt - ez, x - ex))
                self.assertLess(el, -6.0, f"Halcyon nose beak x={x} blocks -6 deg sightline ({el:.1f} deg)")

        # Foundry bridge glazing mullions strictly outside ±28 deg & bow gantry below -6 deg
        fnd = _load_builder_module("foundry_v7")
        ex, _, ez = fnd.BRIDGE_EYE_POS
        for tag, x, z_top in fnd.FOUNDRY_V7_BRIDGE_SIGHTLINE_STATIONS:
            el = math.degrees(math.atan2(z_top - ez, x - ex))
            self.assertLess(el, -6.0, f"Foundry bow element {tag} blocks -6 deg downward sightline ({el:.1f} deg)")
        self.assertGreater(fnd.BRIDGE_GLAZING_HEAD_Z, ez + 1.50)

        # Bastion bridge center pane unobstructed (> 4.5m wide at X=16.75 -> yaw > 35 deg!)
        bst = _load_builder_module("bastion_v7")
        ex, ey, ez = bst.BRIDGE_EYE_POS
        self.assertGreater(ez, 17.5)
        self.assertLess(abs(ey + 12.40), 0.1)


# ---------------------------------------------------------------------------
# 2. Walkable Interior Room Density, Lighting, Elevators & Stairs (All 7 Walkable)
# ---------------------------------------------------------------------------
class TestV7InteriorDensityLightingAndElevators(unittest.TestCase):
    def test_all_walkable_ships_have_connected_walk_graph_and_every_room_lit(self) -> None:
        for ship_id in WALKABLE_V7_SHIPS:
            rep = _offline_report(ship_id)
            with self.subTest(ship=ship_id):
                rooms = rep.get("rooms", [])
                self.assertGreaterEqual(len(rooms), 4, f"{ship_id}: expected >= 4 rooms")
                self.assertTrue(
                    _is_walk_graph_connected(rep["walk_graph"]),
                    f"{ship_id}: walk_graph is disconnected!",
                )
                lights = rep.get("lights", [])
                for rm in rooms:
                    box = rm["box"]
                    f0, f1 = box["f"]
                    r0, r1 = box["r"]
                    u0, u1 = box["u"]
                    matched = [
                        lt for lt in lights
                        if (f0 - 1.5 <= lt["point"][0] <= f1 + 1.5)
                        and (r0 - 1.5 <= lt["point"][1] <= r1 + 1.5)
                        and (u0 - 0.5 <= lt["point"][2] <= u1 + 1.0)
                    ]
                    self.assertTrue(
                        len(matched) >= 1,
                        f"{ship_id}: room '{rm['name']}' ({box}) has ZERO report lights inside its bounds!",
                    )

    def test_all_multi_deck_ships_declare_stairs_and_valid_elevator_stops(self) -> None:
        for ship_id in MULTI_DECK_V7_SHIPS:
            rep = _offline_report(ship_id)
            with self.subTest(ship=ship_id):
                decks = rep.get("decks", {})
                self.assertGreaterEqual(len(decks), 2, f"{ship_id}: expected >= 2 decks")
                stairs = rep.get("stairs", [])
                self.assertGreaterEqual(len(stairs), 1, f"{ship_id}: multi-deck ship missing stairs[]!")
                for st in stairs:
                    self.assertIn("foot", st)
                    self.assertIn("head", st)
                    self.assertGreater(
                        st["head"][2], st["foot"][2] + 1.5,
                        f"{ship_id}: stair '{st['name']}' does not climb between decks!",
                    )

        for ship_id in ELEVATOR_V7_SHIPS:
            rep = _offline_report(ship_id)
            decks = rep["decks"]
            deck_zs = {round(float(z), 2) for z in decks.values()}
            elevs = rep.get("elevators", [])
            self.assertGreaterEqual(len(elevs), 1, f"{ship_id}: missing elevators[]")
            for ev in elevs:
                stops_z = [round(float(z), 2) for z in ev["stops_z_m"]]
                self.assertEqual(stops_z, sorted(stops_z), f"{ship_id}: elevator stops_z_m not sorted")
                for sz in stops_z:
                    self.assertIn(sz, deck_zs, f"{ship_id}: elevator stop z={sz} not aligned with decks {deck_zs}")
                self.assertEqual(len(ev["stops"]), len(stops_z))
                self.assertEqual(len(ev["call_panels"]), len(stops_z))
                for st, cp in zip(ev["stops"], ev["call_panels"]):
                    self.assertAlmostEqual(float(st["z_m"]), float(cp["pos"][2]) - 1.38, places=2)
                self.assertGreaterEqual(len(ev["walk_links"]), len(stops_z) + 1)
                self.assertEqual(
                    ev.get("cab_ue_static_mesh"),
                    "/Game/Art/Modular/OutpostInteriorMilitaryKit/"
                    "SM_oim_elevator_cab_interactive.SM_oim_elevator_cab_interactive",
                    f"{ship_id}: elevator cab_ue_static_mesh must use canonical PascalCase OutpostInteriorMilitaryKit!",
                )

    def test_all_eight_builders_avoid_snake_case_elevator_kit_paths_and_reports_byte_synced(self) -> None:
        canonical_cab = (
            "/Game/Art/Modular/OutpostInteriorMilitaryKit/"
            "SM_oim_elevator_cab_interactive.SM_oim_elevator_cab_interactive"
        )
        for ship_id in ALL_V7_SHIPS:
            script = SHIPS_V7_DIR / f"build_{ship_id}.py"
            rep_gen = GEN_SHIPS_V7_DIR / ship_id / f"{ship_id}_report.json"
            rep_cnt = CONTENT_V7_DIR / f"{ship_id}_report.json"
            with self.subTest(ship=ship_id):
                src = script.read_text(encoding="utf-8")
                self.assertNotIn(
                    "outpost_interior_military_kit",
                    src,
                    f"{ship_id}: builder must not reference snake_case outpost_interior_military_kit!",
                )
                if ship_id in ELEVATOR_V7_SHIPS:
                    self.assertIn(
                        "OutpostInteriorMilitaryKit",
                        src,
                        f"{ship_id}: elevator builder must reference PascalCase OutpostInteriorMilitaryKit!",
                    )
                    rep_offline = _offline_report(ship_id)
                    for ev in rep_offline.get("elevators", []):
                        self.assertEqual(ev.get("cab_ue_static_mesh"), canonical_cab)

                self.assertTrue(rep_gen.is_file(), f"Missing generated report {rep_gen}")
                self.assertTrue(rep_cnt.is_file(), f"Missing Content report {rep_cnt}")
                self.assertEqual(
                    rep_gen.read_bytes(),
                    rep_cnt.read_bytes(),
                    f"{ship_id}: byte mismatch between {rep_gen} and {rep_cnt}!",
                )

    def test_multi_room_interior_density_and_walkability_fixes_in_builders(self) -> None:
        # Bastion V7: Deck A split flank, Deck B lobby gallery, Deck D vestibule, Mess/Medbay walls & Hangar catwalk stairs
        bst_src = (SHIPS_V7_DIR / "build_bastion_v7.py").read_text(encoding="utf-8")
        for needle in (
            "bst7_catwalk_stairs_p",
            "bst7_mess_wall_",
            "bst7_medbay_wall_",
            "Deck B Elevator Lobby Gallery",
            "Pressurized Deck D Bridge Elevator Lobby",
            "cb.box((-22.2,  -5.6, DECK_CREW_REACTOR_Z - 0.14)",
        ):
            self.assertIn(needle, bst_src, f"Bastion V7 missing interior/elevator fix: {needle}")

        # Foundry V7: Aft cargo bay outfitted, Deck 1 hab outfitted, Deck 1 stairwell cutout, Port eng wall outfitted
        fnd_src = (SHIPS_V7_DIR / "build_foundry_v7.py").read_text(encoding="utf-8")
        for needle in (
            "cargo_wall_p_",
            "cargo_airlock_sb",
            "hab_wall_port_aft",
            "hab_switchboard",
            "eng_wall_p_",
            "open backup stairwell cutout",
        ):
            self.assertIn(needle, fnd_src, f"Foundry V7 missing interior/stair fix: {needle}")

        # Halcyon V7: Cargo crates/conduits/lights, Quarters console, Mezzanine/spine racks, Stair collision landing
        hal_src = (SHIPS_V7_DIR / "build_halcyon_v7.py").read_text(encoding="utf-8")
        for needle in (
            "Cargo Hold overhead warm strip lights",
            "Crew Quarters forward rec/mess console",
            "Stair Landing & Ramp",
        ):
            self.assertIn(needle, hal_src, f"Halcyon V7 missing interior/collision fix: {needle}")

        # Wyvern V7: Airlock panels & copilot console
        wyv_src = (SHIPS_V7_DIR / "build_wyvern_v7.py").read_text(encoding="utf-8")
        self.assertIn("jbox_airlock_p", wyv_src)
        self.assertIn("copilot_mfd", wyv_src)

        # Kestrel V7: Aft eng & airlock panels + port ladder well opening
        kes_src = (SHIPS_V7_DIR / "build_kestrel_v7.py").read_text(encoding="utf-8")
        self.assertIn("fuse_panel_aft", kes_src)
        self.assertIn("fuse_panel_airlock", kes_src)

        # Nightjar V7: Drop bay armory lockers & conduits + airlock relay
        nj_src = (SHIPS_V7_DIR / "build_nightjar_v7.py").read_text(encoding="utf-8")
        self.assertIn("Spec-Ops Drop Bay Armory Weapon", nj_src)
        self.assertIn("drop_conduit_p", nj_src)
        self.assertIn("airlock_relay_p", nj_src)

        # Sovereign V7: Mezzanine & stair collision floors
        sov_src = (SHIPS_V7_DIR / "build_sovereign_v7.py").read_text(encoding="utf-8")
        self.assertIn("Reactor Mezzanine!", sov_src)


# ---------------------------------------------------------------------------
# 3. Exterior Material, Zero-Coat, Zero-Orange/Olive, Collision & Ramp Sanity
# ---------------------------------------------------------------------------
class TestV7ExteriorMaterialsAndArtifacts(unittest.TestCase):
    def test_all_eight_exported_reports_and_glbs_pass_material_clearcoat_collision_ramp_sanity(self) -> None:
        for ship_id in ALL_V7_SHIPS:
            rep_gen = GEN_SHIPS_V7_DIR / ship_id / f"{ship_id}_report.json"
            rep_cnt = CONTENT_V7_DIR / f"{ship_id}_report.json"
            glb_path = GEN_SHIPS_V7_DIR / ship_id / f"{ship_id}.glb"
            col_path = GEN_SHIPS_V7_DIR / ship_id / f"{ship_id}_c.glb"
            with self.subTest(ship=ship_id):
                self.assertTrue(rep_gen.is_file(), f"Missing generated report {rep_gen}")
                self.assertTrue(rep_cnt.is_file(), f"Missing Content report {rep_cnt}")
                self.assertTrue(glb_path.is_file(), f"Missing visual GLB {glb_path}")
                self.assertTrue(col_path.is_file(), f"Missing collision GLB {col_path}")

                rep = json.loads(rep_gen.read_text(encoding="utf-8"))

                # 1. Zero generic sc_ext_* parts & 8 unique ship-specific bespoke parts
                kit_parts = rep.get("kit_parts_used", [])
                generic_sc = [p for p in kit_parts if p.startswith("sc_ext_")]
                self.assertEqual(generic_sc, [], f"{ship_id}: forbidden generic sc_ext_* parts: {generic_sc}")
                self.assertEqual(len(rep.get("bespoke_ext_parts_used", {})), 8)
                self.assertGreaterEqual(int(rep.get("bespoke_ext_instances", 0)), 14)

                # 2. Zero Clearcoat in report AND in exported GLB KHR_materials_clearcoat!
                cc = rep.get("clearcoat_audit", {})
                self.assertTrue(cc.get("zero_clearcoat_pass"), f"{ship_id}: clearcoat_audit failed")
                self.assertEqual(cc.get("clearcoat_violations"), [])

                gltf, _ = _load_glb(glb_path)
                for m in gltf.get("materials", []):
                    ext = m.get("extensions", {})
                    if "KHR_materials_clearcoat" in ext:
                        cf = float(ext["KHR_materials_clearcoat"].get("clearcoatFactor", 0.0))
                        self.assertEqual(cf, 0.0, f"{ship_id}: GLB mat '{m.get('name')}' has clearcoatFactor={cf}")

                # 3. Zero unmapped materials, zero toy orange (MI_PBR_IndustrialAmber), zero olive (MI_PBR_OliveArmor)
                for mat_name in rep.get("materials", []):
                    mi = imk.resolve_material_instance_path(mat_name)
                    self.assertNotEqual(mi, imk.UNMAPPED_SENTINEL, f"{ship_id}: unmapped material '{mat_name}'")
                    self.assertNotIn("MI_PBR_IndustrialAmber", mi, f"{ship_id}: orange MI on '{mat_name}': {mi}")
                    self.assertNotIn("MI_PBR_OliveArmor", mi, f"{ship_id}: olive MI on '{mat_name}': {mi}")

                # 4. Valid collision proxy GLB
                col_info = rep.get("collision_glb", {})
                self.assertTrue(col_info.get("valid_collision_mesh"), f"{ship_id}: invalid collision_glb")
                self.assertGreater(col_path.stat().st_size, 5_000, f"{ship_id}: _c.glb suspiciously small")

                # 5. Grounded boarding ramps / landing gear alignment
                gear_m = float(rep["gear_m"])
                self.assertGreater(gear_m, 0.5)
                u_min = float(rep["bounds"]["u"][0])
                self.assertLessEqual(
                    abs(u_min + gear_m), 0.35,
                    f"{ship_id}: gear_m={gear_m} diverges from bounds.u_min={u_min}",
                )
                ramp = rep.get("ramp")
                if isinstance(ramp, dict):
                    self.assertAlmostEqual(float(ramp["hinge_u"]), 0.0, places=2)
                bp = rep.get("boarding_point")
                if isinstance(bp, dict):
                    self.assertAlmostEqual(float(bp["u"]), -gear_m, places=2)
                rf = rep.get("ramp_foot")
                if isinstance(rf, dict):
                    self.assertAlmostEqual(float(rf["u"]), -gear_m, places=2)

    def test_zero_clearcoat_in_all_eight_builder_scripts(self) -> None:
        for ship_id in ALL_V7_SHIPS:
            script = SHIPS_V7_DIR / f"build_{ship_id}.py"
            src = script.read_text(encoding="utf-8")
            bad = re.findall(r'Coat Weight["\']?\s*\]\s*\.default_value\s*=\s*([0-9.]+)', src)
            for v in bad:
                self.assertEqual(float(v), 0.0, f"{ship_id}: non-zero Coat Weight {v} in builder!")

    def test_all_eight_builders_implement_pass2_flush_and_recessed_exterior_upgrades(self) -> None:
        """Verifies every V7 ship builder carries the Pass 2 Polaris-tier flush/recessed exterior polish."""
        checks: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
            "shrike_v7": (
                (
                    "Recessed dorsal mandible gun-gas louver slots",
                    "Dual flush recessed lateral mandible micro-RCS attitude ports",
                    "Recessed 5-vane cooling gill vent",
                    "(-2.15, sy * 3.12, +0.745)",
                ),
                (
                    "(-2.15, sy * 3.12, +0.81)",
                ),
            ),
            "nightjar_v7": (
                (
                    "Flush Wing-Conformed Thermal Baffle Surround Bezel",
                    "w_inlay",
                    "(-3.85, sy * 10.65, +1.82)",
                ),
                (
                    "(-1.05, sy * 6.35, +1.76)",
                ),
            ),
            "bastion_v7": (
                (
                    "Flush-Stepped Split Cool-Chalk Glacis Armor",
                    "(-15.2, -22.06, 13.4), (9.8,  0.28, 4.20)",
                    "(-6.2, -21.95, 13.4)",
                    "(9.2, -12.4, 21.24), (12.8, 8.2, 0.24)",
                    "Armored Ventral Landing-Gear Sponson Wells",
                ),
                (
                    "(18.5, 1.25, 4.20)",
                    "(9.2, -12.4, 21.32), (12.8, 8.2, 0.48)",
                ),
            ),
            "sovereign_v7": (
                (
                    "_chalk_curved_bay(-4.60, -3.92, side, t_off=0.28, thick=0.30, mat=\"aw_hull_pearl_titanium\")",
                    "_chalk_curved_bay(-3.84, -2.54, side, t_off=0.28, thick=0.30, mat=\"aw_accent_deep_teal\")",
                    "_chalk_curved_bay(-2.46, -2.30, side, t_off=0.28, thick=0.30, mat=\"aw_hull_pearl_titanium\")",
                ),
                (
                    "t_off=0.305",
                ),
            ),
            "halcyon_v7": (
                (
                    "wy = side * (ym * 0.968 + 0.04)",
                    "b.push_tr((wx, wy, wz), (side * math.radians(+22.0), 0.0, yaw))",
                    "((+16.6, 4.10, 3.65), (-18.2, 7.85, 4.95))",
                ),
                (
                    "math.radians(-18.0)",
                ),
            ),
            "foundry_v7": (
                (
                    "(-14.50, sy * 8.98, +5.25)",
                    "for rx_r in (-11.5, -4.5, +2.5):",
                    "for lx_v in (-10.5, +3.5):",
                    "(+13.8, sy * 7.85, +4.95)",
                ),
                (),
            ),
            "wyvern_v7": (
                (
                    "(+9.85, sy * 1.46, +0.44)",
                    "(+2.85, sy * 2.38, +1.52)",
                    "(+3.15, 0.0, +2.76), (2.02, 1.82, 0.08)",
                ),
                (),
            ),
            "kestrel_v7": (
                (
                    "stbd_inlay.append(list(reversed([",
                    "port_inlay.append([",
                    "(-1.15, -7.65, +1.44)",
                    "(-5.20, -14.10, +0.86)",
                    "(-3.85, +9.30, +0.82)",
                ),
                (),
            ),
        }
        for ship_id, (required, forbidden) in checks.items():
            src = (SHIPS_V7_DIR / f"build_{ship_id}.py").read_text(encoding="utf-8")
            with self.subTest(ship=ship_id):
                for needle in required:
                    self.assertIn(needle, src, f"{ship_id}: missing Pass 2 exterior upgrade '{needle}'")
                for bad_needle in forbidden:
                    self.assertNotIn(bad_needle, src, f"{ship_id}: stale protruding/z-fighting code '{bad_needle}' still present!")


# ---------------------------------------------------------------------------
# 4. Exported GLB Exact 2-Degree 3D Raycast & Collision Walkability Gate
# ---------------------------------------------------------------------------
class TestExportedGlbDenseRaycastAndCollision(unittest.TestCase):
    """Runs exact 3D triangle raycasting on exported `.glb` and `_c.glb` binaries.

    Automatically audits every ship whose `.glb` is up-to-date with its builder `.py` script
    (or ALL 8 ships unconditionally when `STRICT_EXPORTED_GLB=1` is set in the environment).
    """

    def test_up_to_date_exported_glbs_pass_dense_2deg_sightline_and_collision_walkability(self) -> None:
        audited = 0
        stale: list[str] = []
        for ship_id in ALL_V7_SHIPS:
            script = SHIPS_V7_DIR / f"build_{ship_id}.py"
            glb_path = GEN_SHIPS_V7_DIR / ship_id / f"{ship_id}.glb"
            col_path = GEN_SHIPS_V7_DIR / ship_id / f"{ship_id}_c.glb"
            rep_path = GEN_SHIPS_V7_DIR / ship_id / f"{ship_id}_report.json"
            if not (glb_path.is_file() and rep_path.is_file()):
                continue
            is_stale = script.stat().st_mtime > glb_path.stat().st_mtime
            if is_stale and not STRICT_EXPORTED_GLB:
                stale.append(ship_id)
                continue

            audited += 1
            rep = json.loads(rep_path.read_text(encoding="utf-8"))
            pe = rep["pilot_eye"]
            eye_bl = (float(pe["f"]), -float(pe["r"]), float(pe["u"]))
            max_d = 60.0 if ship_id in ("bastion_v7", "foundry_v7") else 35.0
            with self.subTest(ship=ship_id, check="dense_2deg_sightline"):
                res = _raycast_glb_sightline_dense(glb_path, eye_bl, max_dist=max_d)
                self.assertGreaterEqual(
                    res["clear_pct"], 95.0,
                    f"{ship_id}: dense 2-deg sightline {res['clear_pct']}% < 95.0%! blockers={res['blockers']}",
                )
                self.assertEqual(
                    res["center_clear_pct"], 100.0,
                    f"{ship_id}: center cone {res['center_clear_pct']}% < 100%! blockers={res['blockers']}",
                )

            if ship_id in WALKABLE_V7_SHIPS and col_path.is_file():
                with self.subTest(ship=ship_id, check="collision_walkability"):
                    tris = _extract_collision_tris(col_path)
                    wg = rep["walk_graph"]
                    nodes = wg["nodes"]
                    for a, b in wg["edges"]:
                        pa = (float(nodes[a]["at"][0]), -float(nodes[a]["at"][1]), float(nodes[a]["at"][2]))
                        pb = (float(nodes[b]["at"][0]), -float(nodes[b]["at"][1]), float(nodes[b]["at"][2]))
                        dx, dy, dz = pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2]
                        dist = math.sqrt(dx * dx + dy * dy + dz * dz)
                        if dist < 0.1:
                            continue
                        ox, oy, oz = pa[0], pa[1], pa[2] + 1.0
                        ux, uy, uz = dx / dist, dy / dist, dz / dist
                        hit_t = None
                        for v0, v1, v2 in tris:
                            t = _ray_tri(ox, oy, oz, ux, uy, uz, v0, v1, v2, 0.05, dist - 0.05)
                            if t is not None and (hit_t is None or t < hit_t):
                                hit_t = t
                        self.assertIsNone(
                            hit_t,
                            f"{ship_id}: collision _c.glb blocks walk_graph edge {a}->{b} at t={hit_t}m!",
                        )
        # Ensure at least non-edited ships (e.g. shrike_v7) or strict mode ran
        self.assertGreaterEqual(audited + len(stale), len(ALL_V7_SHIPS))


# ---------------------------------------------------------------------------
# 5. Track A1 V7 Sub-Part Articulation & Shared Interior Door Leaf Kit Contracts
# ---------------------------------------------------------------------------
class TestV7ArticulationAndSharedDoors(unittest.TestCase):
    EXPECTED_COUNTS: dict[str, tuple[int, int, int, float]] = {
        # ship_id: (parts, turrets, colliders, belly_m)
        "wyvern_v7":    (12, 1, 1, 0.54),
        "shrike_v7":    (11, 0, 0, 0.44),
        "halcyon_v7":   (9,  2, 1, 1.15),
        "bastion_v7":   (12, 7, 6, 6.40),
        "kestrel_v7":   (6,  1, 1, 0.56),
        "sovereign_v7": (11, 2, 1, 1.58),
        "nightjar_v7":  (8,  1, 1, 0.68),
        "foundry_v7":   (7,  2, 1, 2.35),
    }

    def test_all_eight_v7_articulation_plans_validate_with_exact_counts(self) -> None:
        art = importlib.import_module("ships_v7.v7_articulation")
        py_compile.compile(str(SHIPS_V7_DIR / "v7_articulation.py"), doraise=True)

        self.assertEqual(set(art.ALL_V7_ARTICULATION_PLAN_BUILDERS.keys()), set(ALL_V7_SHIPS))
        total_parts = 0
        total_turrets = 0
        total_colliders = 0
        for ship_id, (exp_parts, exp_turrets, exp_cols, exp_belly) in self.EXPECTED_COUNTS.items():
            with self.subTest(ship=ship_id):
                plan = art.get_v7_articulation_plan(ship_id)
                res = art.validate_articulation_plan(plan)
                self.assertTrue(res["valid"], f"{ship_id} articulation plan invalid: {res['errors']}")
                self.assertEqual(res["part_count"], exp_parts)
                self.assertEqual(res["turret_count"], exp_turrets)
                self.assertEqual(res["collider_count"], exp_cols)
                self.assertAlmostEqual(float(plan["belly_m"]), exp_belly, places=2)
                self.assertGreater(float(plan["gear_m"]), float(plan["belly_m"]))
                total_parts += res["part_count"]
                total_turrets += res["turret_count"]
                total_colliders += res["collider_count"]

        self.assertEqual(total_parts, 76)
        self.assertEqual(total_turrets, 16)
        self.assertEqual(total_colliders, 12)

    def test_all_eight_builders_support_opt_in_split_parts_and_preserve_monolithic_default(self) -> None:
        art = importlib.import_module("ships_v7.v7_articulation")
        for ship_id, (exp_parts, exp_turrets, _exp_cols, exp_belly) in self.EXPECTED_COUNTS.items():
            src = (SHIPS_V7_DIR / f"build_{ship_id}.py").read_text(encoding="utf-8")
            with self.subTest(ship=ship_id):
                self.assertIn("split_parts: bool = False", src)
                self.assertIn("--split-parts", src)
                self.assertIn("include_moving_parts: bool = True", src)
                # Varda & Aurelian builders MUST NOT invoke ShipKitBuilder.hydraulic_piston() (hardcodes ty_* slots!)
                if ship_id in ("kestrel_v7", "nightjar_v7", "sovereign_v7", "foundry_v7"):
                    self.assertNotIn("hydraulic_piston(", src)

                # Default monolithic offline report: opt-in backwards-compatible (no split meshes emitted!)
                mono_rep = _offline_report(ship_id)
                self.assertEqual(mono_rep.get("articulation_schema_version"), art.ARTICULATION_SCHEMA_VERSION)
                self.assertAlmostEqual(float(mono_rep.get("belly_m", 0.0)), exp_belly, places=2)
                self.assertEqual(len(mono_rep.get("parts", [])), exp_parts)
                self.assertEqual(len(mono_rep.get("turrets", [])), exp_turrets)
                self.assertNotIn("articulated_parts", mono_rep)
                for p in mono_rep["parts"]:
                    self.assertNotIn("ue_static_mesh", p)

                # Synthetic split_parts=True export matching V7PartPartitioner.export_all() exact keys
                plan = art.get_v7_articulation_plan(ship_id)
                mock_export = {
                    "articulation_schema_version": art.ARTICULATION_SCHEMA_VERSION,
                    "split_parts_exported": True,
                    "static_hull_triangles": 500_000,
                    "articulated_parts_triangles": 50_000,
                    "combined_triangles": 550_000,
                    "triangle_conservation_pass": True,
                    "part_triangles": {p.name: 1000 for p in plan["parts"]},
                    "articulated_parts": [p.to_import_entry() for p in plan["parts"]],
                    "parts_report_entries": [p.to_report_dict(include_ue_mesh=True) for p in plan["parts"]],
                }
                mod = _load_builder_module(ship_id)
                fn = getattr(mod, f"build_{ship_id}_report_dict")
                split_rep = fn(articulation_export=mock_export)
                self.assertEqual(len(split_rep["parts"]), exp_parts)
                self.assertEqual(len(split_rep["articulated_parts"]), exp_parts)
                self.assertTrue(split_rep["articulation_export"]["triangle_conservation_pass"])
                for p in split_rep["parts"]:
                    self.assertTrue(p.get("ue_static_mesh", "").startswith("/Game/Art/Ships/V7/"))

                if ship_id in ("kestrel_v7", "nightjar_v7", "sovereign_v7", "foundry_v7", "bastion_v7"):
                    interior_doors = [
                        d for d in split_rep.get("doors", [])
                        if "outside" not in [str(b).lower() for b in d.get("between", [])]
                    ]
                    self.assertGreater(len(interior_doors), 0)
                    for d in interior_doors:
                        self.assertTrue(d.get("leaf_mesh_l", "").startswith(art.SHARED_DOORS_UE_DIR))
                        self.assertTrue(d.get("leaf_mesh_r", "").startswith(art.SHARED_DOORS_UE_DIR))

        # Bastion V7 hangar openings must bind to bow/stern blast gate drives
        bst_rep = _offline_report("bastion_v7")
        drives = {o["name"]: o.get("door_drive") for o in bst_rep.get("deck_openings", [])}
        self.assertEqual(drives.get("bow"), "hangar_bow")
        self.assertEqual(drives.get("stern"), "hangar_stern")

    def test_v7_shared_doors_generator_specs_budget_and_mi_mapping(self) -> None:
        script = SHIPS_V7_DIR / "build_v7_shared_doors.py"
        self.assertTrue(script.is_file(), f"Missing {script}")
        py_compile.compile(str(script), doraise=True)
        sd = importlib.import_module("ships_v7.build_v7_shared_doors")
        res = sd.validate_shared_door_specs()
        self.assertTrue(res["valid"], f"Shared doors validation failed: {res['errors']}")
        self.assertEqual(res["door_count"], 6)
        self.assertLessEqual(res["max_tris_budget"], 48000)
        self.assertTrue(res["mi_audit_performed"])
        self.assertGreaterEqual(res["unique_materials_audited"], 20)
        ids = {d["door_id"] for d in res["doors"]}
        self.assertEqual(
            ids,
            {
                "tessel_leaf_l",
                "tessel_leaf_r",
                "varda_chevron_l",
                "varda_chevron_r",
                "aurelian_blast_l",
                "aurelian_blast_r",
            },
        )


if __name__ == "__main__":
    unittest.main()
