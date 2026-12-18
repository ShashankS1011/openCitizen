#!/usr/bin/env python3
"""SpaceGame Hero 6-Set Hard-Sci-Fi Modular Character Wardrobe, Armor & Helmet Kit.

Builds 6 AAA Star Citizen / Mass Effect / Andor-grade modular hard-sci-fi outfits
draped and raycast-sculpted cleanly over exact 176 cm UE5 MetaHuman / SK_Mannequin
A-pose human anatomy (Z = 0.000 m boot soles to Z = 1.760 m crown, facing -Y in
Blender / +Y in Unreal, +X character left):

  1. outfit_concord_flightsuit_pilot.glb  (torso, arms, legs, boots, gear, helmet)
  2. outfit_arden_marine_armor.glb        (torso, arms, legs, boots, gear, helmet)
  3. outfit_industrial_rig_jumpsuit.glb   (torso, arms, legs, boots, gear)
  4. outfit_concord_civic_coat.glb        (torso, arms, legs, boots, gear)
  5. outfit_frontier_spacer_jacket.glb    (torso, arms, legs, boots, gear)
  6. outfit_dockworker_vest_rig.glb       (torso, arms, legs, boots, gear)

Also exports companion sculpted human stand-in heads/hands/hair into
`<out_dir>/showcase_bodies/body_<archetype>.glb` strictly for Cycles studio &
in-world scale renders (standalone `outfit_*.glb` files contain ONLY modular
garment, armor, gear, and toggleable helmet geometry ready for UE 5.8 MetaHuman
fitting), plus `wardrobe_v1_manifest.json` with exact UE5 bone-socket metadata.

Usage (always run on AWS NVIDIA L4 via Tools/cloud_gpu.py):
  python3 Tools/cloud_gpu.py blender Tools/blender/characters/scifi_character_wardrobe_kit.py \\
    --sync-in SourceAssets/people/downloads/human-base-meshes-bundle-v1.4.1/human_base_meshes_bundle.blend \\
    --sync-in Intermediate/mannequin/SKM_Manny_Simple.fbx \\
    --sync-in SourceAssets/generated/ship_textures \\
    --sync-out SourceAssets/generated/characters/wardrobe_v1 \\
    -- --out-dir SourceAssets/generated/characters/wardrobe_v1
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from pathlib import Path
from typing import Any

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
BLENDER_DIR = HERE.parent
PROJECT = HERE.parents[2]
for p in (str(BLENDER_DIR), str(HERE)):
    if p not in sys.path:
        sys.path.insert(0, p)

import character_pbr as cpbr  # noqa: E402
import people_base  # noqa: E402
import people_cloth as cl  # noqa: E402
import people_fit as fit_  # noqa: E402
import people_hair as hair_  # noqa: E402
import people_head as head_  # noqa: E402
import people_outfits as po  # noqa: E402
import people_paint as paint_  # noqa: E402
from people_figure import Figure  # noqa: E402
from people_mesh import (  # noqa: E402
    Mesh,
    Surface,
    X,
    Y,
    Z,
    box,
    bump,
    cylinder,
    disc,
    frame,
    grid_faces,
    join,
    lerp,
    loft,
    orient_outward,
    perpendiculars,
    resample,
    ring,
    rotation,
    smooth_path,
    smoothstep,
    solidify,
    tube,
    unit,
    value_noise,
)
from people_morph import morph_body, morph_face  # noqa: E402

BUNDLE = PROJECT / "SourceAssets" / "people" / "downloads" / "human-base-meshes-bundle-v1.4.1" / "human_base_meshes_bundle.blend"
MANNEQUIN = PROJECT / "Intermediate" / "mannequin" / "SKM_Manny_Simple.fbx"
FRONT = np.array((0.0, -1.0, 0.0))
REF_HEIGHT_M = 1.760


# ---------------------------------------------------------------------------
# Slot Registry & Modular Part Collector
# ---------------------------------------------------------------------------

class SlotRegistry:
    """Tracks material slot names in first-use order and links to character_pbr specs."""

    def __init__(self, extra_specs: dict[str, dict[str, Any]] | None = None):
        self.names: list[str] = []
        self.extra_specs = dict(extra_specs or {})

    def __call__(self, name: str) -> int:
        if name not in self.names:
            self.names.append(name)
        return self.names.index(name)


class ModularOutfit:
    """Collects cloth and sculpted hard-surface meshes into clean modular groups."""

    GROUPS = ("torso", "arms", "legs", "boots", "gear", "helmet")

    def __init__(self, fig: Figure, slots: SlotRegistry, archetype: str):
        self.fig = fig
        self.slots = slots
        self.archetype = archetype
        self.wardrobe = cl.Wardrobe(fig)
        self.hidden = np.zeros(len(fig.v), bool)
        self.groups: dict[str, list[Mesh]] = {g: [] for g in self.GROUPS}
        self._group_for_idx: list[str] = []

    def add(self, mesh: Mesh | None, group: str = "torso"):
        if mesh is None or len(mesh.f) == 0:
            return None
        if group not in self.groups:
            raise ValueError(f"Unknown modular group '{group}'")
        if "w" not in mesh.a or mesh.a["w"].ndim != 2 or mesh.a["w"].shape[1] != self.fig.w.shape[1]:
            w_dummy = np.zeros((len(mesh.v), self.fig.w.shape[1]), dtype=np.float32)
            w_dummy[:, 0] = 1.0
            self.wardrobe.add(Mesh(mesh.v, mesh.f, mesh.slot, mesh.angle, w=w_dummy))
        else:
            self.wardrobe.add(mesh)
        self.groups[group].append(mesh)
        return mesh

    def cover(self, field: np.ndarray, margin: float = 0.014):
        self.hidden |= field > margin

    def register(self, name: str, field: np.ndarray):
        self.fig.mesh.a["g_" + name] = field
        return field


def _ensure_color(mesh: Mesh, default=(1.0, 1.0, 1.0)) -> Mesh:
    if "c" not in mesh.a:
        mesh.a["c"] = np.broadcast_to(np.asarray(default, np.float32), (len(mesh.v), 3)).copy()
    return mesh


def _clean_attrs(mesh: Mesh) -> Mesh:
    _ensure_color(mesh)
    for k in list(mesh.a.keys()):
        if k != "c":
            del mesh.a[k]
    return mesh


def _tint_mesh(mesh: Mesh, colour=(1.0, 1.0, 1.0)) -> Mesh:
    mesh.a["c"] = np.broadcast_to(np.asarray(colour, np.float32), (len(mesh.v), 3)).copy()
    return mesh


def _add_wear_tint(mesh: Mesh, base_rgb=(1.0, 1.0, 1.0), edge_boost=0.06, grime=0.06, seed=7) -> Mesh:
    """Subtle vertex-color shading (crevice variation + noise breakup) carried into Paint."""
    n = value_noise(mesh.v, 0.045, seed)
    c = np.broadcast_to(np.asarray(base_rgb, np.float32), (len(mesh.v), 3)).copy()
    c *= (1.0 - grime * (0.5 - 0.5 * n))[:, None]
    # Brighter upward-facing normals subtly catch sky light
    vn = mesh.normals()
    c *= (0.96 + edge_boost * np.clip(vn[:, 2], -0.5, 1.0))[:, None]
    mesh.a["c"] = np.clip(c, 0.08, 1.15).astype(np.float32)
    return mesh


# ---------------------------------------------------------------------------
# Hard-Surface Sculpting Primitives (Zero Smooth Cylinders, Zero Boxy Blocks!)
# ---------------------------------------------------------------------------

def bmesh_to_mesh(bm: bmesh.types.BMesh, slot: int, angle: float = 32.0, colour=(1.0, 1.0, 1.0)) -> Mesh:
    """Converts a Blender BMesh (triangulated cleanly) into our numpy Mesh wrapper."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    verts = np.array([tuple(v.co) for v in bm.verts], dtype=float)
    tris = np.array([[v.index for v in f.verts] for f in bm.faces], dtype=np.int64)
    bm.free()
    m = Mesh(verts, tris, slot, angle)
    return _add_wear_tint(m, colour)


def beveled_block(
    center,
    axes,
    size,
    slot: int,
    bevel: float = 0.0035,
    segments: int = 2,
    taper_z: tuple[float, float] = (1.0, 1.0),
    taper_y: tuple[float, float] = (1.0, 1.0),
    colour=(1.0, 1.0, 1.0),
) -> Mesh:
    """Sculpted chamfered/tapered hard-surface block (never a raw 8-vert cube!)."""
    bm = bmesh.new()
    sx, sy, sz = float(size[0]), float(size[1]), float(size[2])
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        tz = taper_z[1] if v.co.z > 0 else taper_z[0]
        ty = taper_y[1] if v.co.y > 0 else taper_y[0]
        v.co.x *= sx * tz * ty
        v.co.y *= sy * tz
        v.co.z *= sz
    b_amt = min(bevel, min(sx, sy, sz) * 0.34)
    if b_amt > 1e-5:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=b_amt, segments=segments, affect="EDGES", clamp_overlap=True)
    axes_arr = np.asarray(axes, float)
    c_arr = np.asarray(center, float)
    for v in bm.verts:
        p = c_arr + axes_arr @ np.array((v.co.x, v.co.y, v.co.z))
        v.co = Vector(p)
    return bmesh_to_mesh(bm, slot, angle=32.0, colour=colour)


def sculpted_cylinder(
    a,
    b,
    r0: float,
    r1: float,
    slot: int,
    sides: int = 20,
    bevel: float = 0.0022,
    rings: int = 0,
    ring_depth: float = 0.0014,
    colour=(1.0, 1.0, 1.0),
) -> Mesh:
    """Machined cylinder with chamfered end caps and optional circumferential cooling/grip ribs."""
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    d = b - a
    length = float(np.linalg.norm(d))
    if length < 1e-5:
        return Mesh(np.zeros((0, 3)), np.zeros((0, 3), np.int64), slot)
    z_ax = d / length
    e1, e2 = perpendiculars(z_ax)
    axes_m = np.stack((e1, e2, z_ax), axis=1)

    bm = bmesh.new()
    if rings > 0:
        n_steps = rings * 2 + 2
        prev_ring = None
        for i in range(n_steps + 1):
            t = i / n_steps
            z_loc = (t - 0.5) * length
            r_base = lerp(r0, r1, t)
            if i == 0 or i == n_steps:
                r = max(1e-4, r_base - bevel)
            elif 1 <= i <= n_steps - 1 and (i % 2 == 0):
                r = r_base - ring_depth
            else:
                r = r_base
            cur = []
            for k in range(sides):
                ang = 2.0 * math.pi * k / sides
                cur.append(bm.verts.new((r * math.cos(ang), r * math.sin(ang), z_loc)))
            if prev_ring is not None:
                for k in range(sides):
                    k2 = (k + 1) % sides
                    bm.faces.new((prev_ring[k], prev_ring[k2], cur[k2], cur[k]))
            if i == 0:
                bm.faces.new(list(reversed(cur)))
            if i == n_steps:
                bm.faces.new(cur)
            prev_ring = cur
    else:
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=sides,
            radius1=r0, radius2=r1, depth=length,
        )
        cap_edges = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-4]
        b_amt = min(bevel, min(r0, r1) * 0.35, length * 0.25)
        if b_amt > 1e-5 and cap_edges:
            bmesh.ops.bevel(bm, geom=cap_edges, offset=b_amt, segments=2, affect="EDGES", clamp_overlap=True)

    mid = 0.5 * (a + b)
    for v in bm.verts:
        p = mid + axes_m @ np.array((v.co.x, v.co.y, v.co.z))
        v.co = Vector(p)
    return bmesh_to_mesh(bm, slot, angle=36.0, colour=colour)


def sculpted_ring_collar(
    center,
    normal_up,
    rx: float,
    ry: float,
    height: float,
    thick: float,
    slot: int,
    ribs: int = 4,
    sides: int = 48,
    colour=(1.0, 1.0, 1.0),
) -> Mesh:
    """Machined ribbed pressure neck-seal ring or joint collar."""
    center = np.asarray(center, float)
    up = unit(normal_up)
    e1 = unit(np.cross(Y, up)) if abs(up[1]) < 0.9 else X
    e2 = np.cross(up, e1)
    axes_m = np.stack((e1, e2, up), axis=1)

    # Profile cross-section (dr_out, dz) around the perimeter
    prof = []
    # Outer ribbed face bottom -> top
    steps = max(6, ribs * 3 + 1)
    for i in range(steps + 1):
        t = i / steps
        dz = (t - 0.5) * height
        # Soft ribbed corrugation + chamfered ends
        chamf = smoothstep(0.0, 0.12, t) * smoothstep(1.0, 0.88, t)
        rib = 0.5 + 0.5 * math.cos(t * ribs * 2.0 * math.pi)
        dr = thick * (0.68 + 0.32 * chamf) + (0.0022 * rib * chamf if ribs > 0 else 0.0)
        prof.append((dr, dz))
    # Inner face top -> bottom
    prof.append((0.0, 0.5 * height))
    prof.append((0.0, -0.5 * height))

    bm = bmesh.new()
    rings_v = []
    for k in range(sides):
        ang = 2.0 * math.pi * k / sides
        ca, sa = math.cos(ang), math.sin(ang)
        col_v = []
        for dr, dz in prof:
            lx = (rx + dr) * ca
            ly = (ry + dr) * sa
            p = center + axes_m @ np.array((lx, ly, dz))
            col_v.append(bm.verts.new(p))
        rings_v.append(col_v)

    np_len = len(prof)
    for k in range(sides):
        k2 = (k + 1) % sides
        for j in range(np_len):
            j2 = (j + 1) % np_len
            bm.faces.new((rings_v[k][j], rings_v[k2][j], rings_v[k2][j2], rings_v[k][j2]))

    return bmesh_to_mesh(bm, slot, angle=35.0, colour=colour)


def _resample_spacing(pts, spacing: float, closed: bool = False) -> np.ndarray:
    pts = np.asarray(pts, float)
    if len(pts) < 2:
        return pts
    diffs = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    total = float(diffs.sum())
    count = max(6, int(math.ceil(total / max(spacing, 1e-4))) + 1)
    return resample(pts, count, closed=closed)


def sculpted_hose(
    points: np.ndarray,
    radius: float,
    slot: int,
    corrugate: float = 0.22,
    ribs_per_m: float = 110.0,
    sides: int = 12,
    colour=(1.0, 1.0, 1.0),
) -> Mesh:
    """Corrugated ribbed pressure / hydraulic hose swept smoothly along a 3D path."""
    pts = _resample_spacing(smooth_path(np.asarray(points, float), 2), 0.005)
    diffs = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    arc_s = np.concatenate(([0.0], np.cumsum(diffs)))
    tangents = np.zeros_like(pts)
    tangents[1:-1] = unit(pts[2:] - pts[:-2])
    tangents[0] = unit(pts[1] - pts[0])
    tangents[-1] = unit(pts[-1] - pts[-2])

    # Parallel-transport frame along the curve
    u_vec, v_vec = perpendiculars(tangents[0])
    bm = bmesh.new()
    rings_v = []
    for i, (p, t, s_val) in enumerate(zip(pts, tangents, arc_s)):
        if i > 0:
            u_vec = unit(u_vec - t * float(np.dot(u_vec, t)))
            v_vec = np.cross(t, u_vec)
        end_mask = smoothstep(0.0, 0.018, s_val) * smoothstep(arc_s[-1], max(arc_s[-1] - 0.018, 1e-4), s_val)
        r = radius * (1.0 + corrugate * end_mask * math.sin(s_val * ribs_per_m * 2.0 * math.pi))
        cur = []
        for k in range(sides):
            ang = 2.0 * math.pi * k / sides
            cur.append(bm.verts.new(p + r * (math.cos(ang) * u_vec + math.sin(ang) * v_vec)))
        rings_v.append(cur)

    for i in range(len(rings_v) - 1):
        for k in range(sides):
            k2 = (k + 1) % sides
            bm.faces.new((rings_v[i][k], rings_v[i][k2], rings_v[i + 1][k2], rings_v[i + 1][k]))
    bm.faces.new(list(reversed(rings_v[0])))
    bm.faces.new(rings_v[-1])
    return bmesh_to_mesh(bm, slot, angle=48.0, colour=colour)


def conform_plate_grid(
    surf: Surface,
    origins: np.ndarray,
    ray_dirs: np.ndarray,
    standoff: float,
    thick: float,
    slot: int,
    *,
    ridge_fn=None,
    chamfer: float = 0.0045,
    trim_mask=None,
    colour=(1.0, 1.0, 1.0),
) -> Mesh:
    """Raycasts an (nu, nv) grid of rays onto `surf` to build a sculpted, curved, beveled armor plate!

    Guarantees millimeter-tight conformal wrap over chest, shoulders, back, thighs, knees, or shins
    with zero floating geometry and crisp chamfered outer edges.
    """
    nu, nv = origins.shape[:2]
    hits, faces, _ = surf.ray(origins.reshape(-1, 3), ray_dirs.reshape(-1, 3), reach=0.55)
    # Fallback to nearest for any grazing ray that missed
    missed = faces < 0
    if missed.any():
        nh, nf, _ = surf.nearest(origins.reshape(-1, 3)[missed] + ray_dirs.reshape(-1, 3)[missed] * 0.14)
        hits[missed] = nh
        faces[missed] = nf
    nrm = unit(surf.read("n", hits, faces))
    # Ensure normal opposes ray direction (outward)
    flip = (nrm * ray_dirs.reshape(-1, 3)).sum(axis=1) > 0
    nrm[flip] = -nrm[flip]

    hits = hits.reshape(nu, nv, 3)
    nrm = nrm.reshape(nu, nv, 3)

    # Smooth normals slightly for sleek aerospace curvature
    for _ in range(2):
        n_pad = np.pad(nrm, ((1, 1), (1, 1), (0, 0)), mode="edge")
        nrm = unit(0.5 * nrm + 0.125 * (n_pad[:-2, 1:-1] + n_pad[2:, 1:-1] + n_pad[1:-1, :-2] + n_pad[1:-1, 2:]))
        h_pad = np.pad(hits, ((1, 1), (1, 1), (0, 0)), mode="edge")
        hits = 0.72 * hits + 0.07 * (h_pad[:-2, 1:-1] + h_pad[2:, 1:-1] + h_pad[1:-1, :-2] + h_pad[1:-1, 2:])

    u_grid = np.linspace(-1.0, 1.0, nu)[:, None]
    v_grid = np.linspace(-1.0, 1.0, nv)[None, :]
    # Perimeter edge falloff creates crisp sculpted chamfer slopes along plate edges
    edge_u = np.minimum(1.0 - np.abs(u_grid), 1.0)
    edge_v = np.minimum(1.0 - np.abs(v_grid), 1.0)
    edge_d = np.minimum(edge_u, edge_v)
    chamf_prof = smoothstep(0.0, 0.22, edge_d)

    extra_h = np.zeros((nu, nv), float)
    if ridge_fn is not None:
        extra_h = np.asarray(ridge_fn(u_grid, v_grid), float)

    back = hits + nrm * standoff
    front = hits + nrm * (standoff + thick * (0.42 + 0.58 * chamf_prof) + extra_h * chamf_prof)[..., None]

    # Optional perimeter rounding mask (e.g. hexagonal/octagonal/tapered armor outlines!)
    keep_cell = np.ones((nu - 1, nv - 1), bool)
    if trim_mask is not None:
        um = 0.5 * (u_grid[:-1, :] + u_grid[1:, :])
        vm = 0.5 * (v_grid[:, :-1] + v_grid[:, 1:])
        keep_cell = np.broadcast_to(np.asarray(trim_mask(um, vm), bool), (nu - 1, nv - 1)).copy()

    bm = bmesh.new()
    f_verts = [[bm.verts.new(front[i, j]) for j in range(nv)] for i in range(nu)]
    b_verts = [[bm.verts.new(back[i, j]) for j in range(nv)] for i in range(nu)]

    for i in range(nu - 1):
        for j in range(nv - 1):
            if not keep_cell[i, j]:
                continue
            bm.faces.new((f_verts[i][j], f_verts[i + 1][j], f_verts[i + 1][j + 1], f_verts[i][j + 1]))
            bm.faces.new((b_verts[i][j], b_verts[i][j + 1], b_verts[i + 1][j + 1], b_verts[i + 1][j]))
            # Side walls where cell borders an inactive cell or grid edge
            if i == 0 or not keep_cell[i - 1, j]:
                bm.faces.new((b_verts[i][j], f_verts[i][j], f_verts[i][j + 1], b_verts[i][j + 1]))
            if i == nu - 2 or not keep_cell[i + 1, j]:
                bm.faces.new((f_verts[i + 1][j], b_verts[i + 1][j], b_verts[i + 1][j + 1], f_verts[i + 1][j + 1]))
            if j == 0 or not keep_cell[i, j - 1]:
                bm.faces.new((f_verts[i][j], b_verts[i][j], b_verts[i + 1][j], f_verts[i + 1][j]))
            if j == nv - 2 or not keep_cell[i, j + 1]:
                bm.faces.new((b_verts[i][j + 1], f_verts[i][j + 1], f_verts[i + 1][j + 1], b_verts[i + 1][j + 1]))

    # Remove unused vertices
    unused = [v for v in bm.verts if not v.link_faces]
    if unused:
        bmesh.ops.delete(bm, geom=unused, context="VERTS")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # Bevel sharp perimeter rim edges
    sharp_edges = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(38.0)]
    if sharp_edges and chamfer > 1e-5:
        bmesh.ops.bevel(bm, geom=sharp_edges, offset=min(chamfer, thick * 0.42), segments=1, affect="EDGES", clamp_overlap=True)
    return bmesh_to_mesh(bm, slot, angle=30.0, colour=colour)


def trunk_plate(
    surf: Surface,
    x_range: tuple[float, float],
    z_range: tuple[float, float],
    side: str,
    standoff: float,
    thick: float,
    slot: int,
    *,
    nu: int = 16,
    nv: int = 14,
    wrap_deg: float = 28.0,
    ridge_fn=None,
    trim_mask=None,
    chamfer: float = 0.0035,
    colour=(1.0, 1.0, 1.0),
) -> Mesh:
    """Builds a curved front or back torso armor plate hugging the chest or back cleanly."""
    us = np.linspace(0.0, 1.0, nu)
    vs = np.linspace(0.0, 1.0, nv)
    origins = np.zeros((nu, nv, 3), float)
    dirs = np.zeros((nu, nv, 3), float)
    sign_y = -1.0 if side == "front" else 1.0
    for i, u in enumerate(us):
        x = lerp(x_range[0], x_range[1], u)
        ang = math.radians(wrap_deg) * (2.0 * u - 1.0)
        dx = -math.sin(ang) * 0.42
        dy = -sign_y * math.cos(ang)
        d = unit((dx, dy, 0.0))
        for j, v in enumerate(vs):
            z = lerp(z_range[0], z_range[1], v)
            origins[i, j] = (x + math.sin(ang) * 0.14, sign_y * 0.44, z)
            dirs[i, j] = d
    return conform_plate_grid(
        surf, origins, dirs, standoff, thick, slot,
        ridge_fn=ridge_fn, trim_mask=trim_mask, chamfer=chamfer, colour=colour,
    )


def limb_plate(
    fig: Figure,
    surf: Surface,
    limb: str,
    side: str,
    t_range: tuple[float, float],
    ang_range_deg: tuple[float, float],
    standoff: float,
    thick: float,
    slot: int,
    *,
    nu: int = 14,
    nv: int = 12,
    ridge_fn=None,
    trim_mask=None,
    chamfer: float = 0.0028,
    colour=(1.0, 1.0, 1.0),
) -> Mesh:
    """Builds a body-hugging curved armor plate around any upper/lower arm or thigh/knee/shin."""
    a, b, c = cl.limb_axis(fig, limb, side)
    us = np.linspace(ang_range_deg[0], ang_range_deg[1], nu)
    vs = np.linspace(t_range[0], t_range[1], nv)
    origins = np.zeros((nu, nv, 3), float)
    dirs = np.zeros((nu, nv, 3), float)
    sign_x = 1.0 if side == "l" else -1.0

    for j, t in enumerate(vs):
        if t <= 1.0:
            p_ax = lerp(a, b, np.clip(t, 0.0, 1.0))
            seg_d = unit(b - a)
        else:
            p_ax = lerp(b, c, np.clip(t - 1.0, 0.0, 1.0))
            seg_d = unit(c - b)
        # Outward reference: front (-Y) and lateral (+sign_x * X)
        fwd = unit(FRONT - seg_d * float(np.dot(FRONT, seg_d)))
        lat = unit(np.cross(fwd, seg_d))
        if lat[0] * sign_x < 0:
            lat = -lat
        for i, deg in enumerate(us):
            rad = math.radians(deg)
            rad_dir = unit(math.cos(rad) * fwd + math.sin(rad) * lat)
            origins[i, j] = p_ax + rad_dir * 0.34
            dirs[i, j] = -rad_dir

    return conform_plate_grid(
        surf, origins, dirs, standoff, thick, slot,
        ridge_fn=ridge_fn, trim_mask=trim_mask, chamfer=chamfer, colour=colour,
    )


def sculpted_pouch(
    surf: Surface,
    center,
    outward_hint,
    size: tuple[float, float, float],
    slot: int,
    metal_slot: int,
    *,
    flap_slot: int | None = None,
    colour=(1.0, 1.0, 1.0),
) -> Mesh:
    """Multi-part utility/ammo pouch: contoured body + folded stitched flap + metal snap stud."""
    hit, face, _ = surf.nearest(np.asarray([center], float))
    p0 = hit[0]
    nrm = unit(surf.read("n", hit, face)[0])
    if float(np.dot(nrm, outward_hint)) < 0:
        nrm = -nrm
    up = unit(Z - nrm * float(np.dot(Z, nrm)))
    across = unit(np.cross(up, nrm))
    axes_m = np.stack((across, nrm, up), axis=1)

    w, d, h = size
    parts = []
    # Main tapered pouch body
    body_c = p0 + nrm * (d * 0.45)
    parts.append(beveled_block(body_c, axes_m, (w, d, h), slot, bevel=0.0045, segments=2, taper_z=(0.94, 1.0), colour=colour))
    # Overlapping curved top flap
    f_slot = flap_slot if flap_slot is not None else slot
    flap_c = p0 + nrm * (d * 0.54) + up * (h * 0.24)
    parts.append(beveled_block(flap_c, axes_m, (w * 1.04, d * 1.08, h * 0.46), f_slot, bevel=0.005, segments=2, taper_y=(1.0, 0.92), colour=(0.92, 0.92, 0.92)))
    # Metallic snap latch + loop
    snap_c = p0 + nrm * (d * 1.06) + up * (h * 0.04)
    parts.append(beveled_block(snap_c, axes_m, (w * 0.24, 0.006, 0.014), metal_slot, bevel=0.0015, segments=1))
    return join(parts)


def sculpted_d_ring(center, normal, up, radius: float, metal_slot: int, web_slot: int) -> Mesh:
    """Machined brushed-metal harness D-ring mounted in a folded webbing anchor loop."""
    nrm = unit(normal)
    up_v = unit(up - nrm * float(np.dot(up, nrm)))
    ac = unit(np.cross(up_v, nrm))
    axes_m = np.stack((ac, nrm, up_v), axis=1)
    c = np.asarray(center, float)

    parts = []
    # Folded webbing anchor tab
    parts.append(beveled_block(c + up_v * (radius * 0.85), axes_m, (radius * 1.9, 0.008, radius * 1.5), web_slot, bevel=0.002))
    # D-ring loop path (flat top bar + curved bottom arc)
    pts = []
    pts.append(c + ac * (-radius) + up_v * (radius * 0.35))
    pts.append(c + ac * (radius) + up_v * (radius * 0.35))
    for k in range(13):
        ang = -math.pi * k / 12.0
        pts.append(c + ac * (radius * math.cos(ang)) + up_v * (radius * 0.25 + radius * 1.15 * math.sin(ang)))
    pts.append(pts[0])
    pts_arr = np.array(pts)
    # Sweep rounded metal wire
    r_wire = max(0.0026, radius * 0.19)
    parts.append(sculpted_hose(pts_arr, r_wire, metal_slot, corrugate=0.0, sides=10))
    return join(parts)


def sculpted_sidearm_holster(fig: Figure, surf: Surface, side: str, body_slot: int, metal_slot: int, strap_slot: int) -> Mesh:
    """Drop-leg / hip holstered sci-fi sidearm with contoured holster shell, thigh strap & pistol grip."""
    sign_x = 1.0 if side == "l" else -1.0
    hip = fig.head("thigh_" + side)
    knee = fig.head("calf_" + side)
    p_mid = lerp(hip, knee, 0.28)
    out_dir = unit((sign_x * 0.92, -0.34, 0.0))
    hit, face, _ = surf.ray(np.array([p_mid + out_dir * 0.35]), np.array([-out_dir]), reach=0.50)
    if face[0] < 0:
        hit, face, _ = surf.nearest(np.array([p_mid + out_dir * 0.10]))
    p0 = hit[0]
    nrm = unit(surf.read("n", hit, face)[0])
    if float(np.dot(nrm, out_dir)) < 0:
        nrm = -nrm
    down = unit(knee - hip)
    fwd = unit(np.cross(down, nrm))
    if fwd[1] > 0:
        fwd = -fwd
    axes_m = np.stack((fwd, nrm, -down), axis=1)

    parts = []
    # Contoured drop-leg holster shell
    parts.append(beveled_block(p0 + nrm * 0.022, axes_m, (0.072, 0.044, 0.165), body_slot, bevel=0.008, segments=2, taper_z=(0.74, 1.08)))
    # Retention clasp + mounting plate
    parts.append(beveled_block(p0 + nrm * 0.008 + (-down) * 0.065, axes_m, (0.088, 0.016, 0.055), strap_slot, bevel=0.003))
    parts.append(beveled_block(p0 + nrm * 0.046 + (-down) * 0.02, axes_m, (0.028, 0.010, 0.022), metal_slot, bevel=0.002))
    # Exposed contoured sci-fi sidearm grip & rear slide protruding from holster top
    grip_dir = unit(fwd * (-0.58) + (-down) * 0.81)
    slide_ax = np.stack((unit(np.cross(grip_dir, nrm)), nrm, grip_dir), axis=1)
    parts.append(beveled_block(p0 + nrm * 0.024 + (-down) * 0.105 + fwd * (-0.022), slide_ax, (0.032, 0.028, 0.095), metal_slot, bevel=0.005, segments=2))
    parts.append(beveled_block(p0 + nrm * 0.024 + (-down) * 0.095 + fwd * 0.018, axes_m, (0.052, 0.030, 0.042), metal_slot, bevel=0.004, segments=2))
    # Thigh retention strap wrapping around the leg
    ring_pts = []
    seg_d = unit(knee - hip)
    e1, e2 = perpendiculars(seg_d)
    for k in range(36):
        ang = 2.0 * math.pi * k / 36.0
        d_ray = unit(math.cos(ang) * e1 + math.sin(ang) * e2)
        h_s, f_s, _ = surf.ray(np.array([p_mid + d_ray * 0.28]), np.array([-d_ray]), reach=0.40)
        if f_s[0] >= 0:
            ring_pts.append(h_s[0] + d_ray * 0.0115)
    if len(ring_pts) >= 12:
        rp = np.array(ring_pts)
        rn = unit(rp - p_mid)
        parts.append(cl.sweep(rp, rn, np.zeros((len(rp), 1)), cl.rounded_band(0.028, 0.0045), strap_slot, closed=True))
    return join(parts)


def sculpted_tablet_on_limb(
    fig: Figure,
    surf: Surface,
    limb: str,
    side: str,
    t_pos: float,
    out_hint,
    size: tuple[float, float, float],
    frame_slot: int,
    screen_slot: int,
    strap_slot: int,
    metal_slot: int,
) -> Mesh:
    """Sculpted forearm wrist-manifest tablet or thigh aerospace nav-pad with glowing HUD screen & straps."""
    a, b, c = cl.limb_axis(fig, limb, side)
    if t_pos <= 1.0:
        p_ax = lerp(a, b, t_pos)
        seg_d = unit(b - a)
    else:
        p_ax = lerp(b, c, t_pos - 1.0)
        seg_d = unit(c - b)

    out_dir = unit(np.asarray(out_hint, float) - seg_d * float(np.dot(out_hint, seg_d)))
    hit, face, _ = surf.ray(np.array([p_ax + out_dir * 0.30]), np.array([-out_dir]), reach=0.45)
    if face[0] < 0:
        hit, face, _ = surf.nearest(np.array([p_ax + out_dir * 0.08]))
    p0 = hit[0]
    nrm = unit(surf.read("n", hit, face)[0])
    if float(np.dot(nrm, out_dir)) < 0:
        nrm = -nrm
    along = unit(seg_d - nrm * float(np.dot(seg_d, nrm)))
    across = unit(np.cross(nrm, along))
    axes_m = np.stack((across, nrm, along), axis=1)

    w, d, h = size
    parts = []
    # Protective beveled housing cradle
    parts.append(beveled_block(p0 + nrm * (d * 0.55), axes_m, (w, d, h), frame_slot, bevel=0.0045, segments=2, taper_y=(1.04, 0.94)))
    # Recessed glowing emissive manifest / nav screen
    parts.append(beveled_block(p0 + nrm * (d * 1.04), axes_m, (w * 0.78, 0.004, h * 0.76), screen_slot, bevel=0.001, segments=1))
    # Side physical thumb keys
    for k_i in (-1, 0, 1):
        kp = p0 + nrm * (d * 0.96) + across * (w * 0.45) + along * (k_i * h * 0.19)
        parts.append(beveled_block(kp, axes_m, (0.008, 0.005, 0.010), metal_slot, bevel=0.0012))
    # Dual retention straps around the limb
    e1, e2 = perpendiculars(seg_d)
    for dt in (-h * 0.32, h * 0.32):
        p_ring_c = p_ax + seg_d * dt
        rpts = []
        for k in range(30):
            ang = 2.0 * math.pi * k / 30.0
            rd = unit(math.cos(ang) * e1 + math.sin(ang) * e2)
            hs, fs, _ = surf.ray(np.array([p_ring_c + rd * 0.25]), np.array([-rd]), reach=0.35)
            if fs[0] >= 0:
                rpts.append(hs[0] + rd * 0.004)
        if len(rpts) >= 10:
            rp = np.array(rpts)
            parts.append(cl.sweep(rp, unit(rp - p_ring_c), np.zeros((len(rp), 1)), cl.rounded_band(0.016, 0.004), strap_slot, closed=True))
    return join(parts)


def sculpted_scifi_boot(
    fig: Figure,
    side: str,
    upper_slot: int,
    sole_slot: int,
    trim_slot: int,
    metal_slot: int,
    *,
    style: str = "maglock",
    top_t: float = 1.66,
    sole_h: float = 0.026,
    accent_slot: int | None = None,
) -> Mesh:
    """Anatomical sci-fi boot with lugged rubber tread, armored toe cap, heel/ankle mag-locks & shin gaiter."""
    base_boot = cl.boot(
        fig, side, upper_slot, sole_slot,
        top=top_t, thickness=0.0065, sole=sole_h, triangles=2600,
        toe_lift=0.005, cuff=0.007, toe_cap=True,
    )
    _clean_attrs(base_boot)
    parts = [base_boot]
    surf = Surface(base_boot)
    sign_x = 1.0 if side == "l" else -1.0

    ankle = fig.head("foot_" + side)
    knee = fig.head("calf_" + side)
    # Find toe & heel extents directly from base boot mesh
    v = base_boot.v
    y_min = float(v[:, 1].min())  # toe tip (-Y)
    y_max = float(v[:, 1].max())  # heel (+Y)
    x_mid = float(np.median(v[:, 0]))
    z_sole = float(v[:, 2].min())

    # Armored toe bumper / steel-toe cap
    toe_c = np.array((x_mid, y_min + 0.036, z_sole + 0.032))
    toe_slot = accent_slot if (style in ("industrial", "dockworker") and accent_slot is not None) else trim_slot
    axes_id = np.eye(3)
    if style != "dress":
        parts.append(beveled_block(toe_c, axes_id, (0.088, 0.056, 0.038), toe_slot, bevel=0.012, segments=2, taper_z=(1.05, 0.82)))
        # Side rubber lugged sole ribs
        for ky in np.linspace(y_min + 0.04, y_max - 0.03, 5):
            for sx in (-1.0, 1.0):
                lug_p = np.array((x_mid + sx * 0.048, ky, z_sole + 0.013))
                parts.append(beveled_block(lug_p, axes_id, (0.012, 0.018, 0.018), sole_slot, bevel=0.0025))

    # Brushed titanium mag-lock ankle clamps & shin buckle straps
    if style in ("maglock", "combat", "dockworker"):
        # Twin side ankle mag-clamp housings
        for sx in (-1.0, 1.0):
            clamp_p = np.array((x_mid + sx * 0.050, ankle[1] - 0.005, ankle[2] + 0.012))
            parts.append(beveled_block(clamp_p, axes_id, (0.016, 0.052, 0.042), metal_slot, bevel=0.0035, segments=2))
            if accent_slot is not None:
                parts.append(beveled_block(clamp_p + np.array((sx * 0.007, 0.0, 0.0)), axes_id, (0.005, 0.028, 0.012), accent_slot, bevel=0.0012))
        # Heel stabilizer spur
        heel_p = np.array((x_mid, y_max - 0.004, z_sole + 0.044))
        parts.append(beveled_block(heel_p, axes_id, (0.068, 0.024, 0.056), trim_slot, bevel=0.005, segments=2))

    if style in ("maglock", "combat", "frontier", "industrial", "dockworker"):
        # Sculpted upper-boot shin strap + metal buckle
        strap_z = ankle[2] + 0.095
        ring_pts = []
        for k in range(32):
            ang = 2.0 * math.pi * k / 32.0
            d_ray = np.array((math.cos(ang), math.sin(ang), 0.0))
            o_ray = np.array((x_mid, ankle[1], strap_z)) + d_ray * 0.20
            hs, fs, _ = surf.ray(np.array([o_ray]), np.array([-d_ray]), reach=0.30)
            if fs[0] >= 0:
                ring_pts.append(hs[0] + d_ray * 0.004)
        if len(ring_pts) >= 12:
            rp = np.array(ring_pts)
            rn = unit(rp - np.array((x_mid, ankle[1], strap_z)))
            parts.append(cl.sweep(rp, rn, np.zeros((len(rp), 1)), cl.rounded_band(0.024, 0.005), trim_slot, closed=True))
            # Outer metal buckle
            bk_p = np.array((x_mid + sign_x * 0.056, ankle[1] - 0.012, strap_z))
            parts.append(beveled_block(bk_p, axes_id, (0.012, 0.024, 0.030), metal_slot, bevel=0.0025))
    elif style == "dress":
        # Sleek Meridian executive metallic heel rand & collar trim
        heel_p = np.array((x_mid, y_max - 0.004, z_sole + 0.018))
        parts.append(beveled_block(heel_p, axes_id, (0.064, 0.028, 0.014), metal_slot, bevel=0.0025))

    return join(parts)


# ---------------------------------------------------------------------------
# Hero Sculpted Sci-Fi Helmets (Pilot Open-Visor + Arden Marine Sealed Visor)
# ---------------------------------------------------------------------------

def build_pilot_open_visor_helmet(fig: Figure, slots: SlotRegistry) -> Mesh:
    """Concord Aerospace open-visor flight helmet (raised amber-gold visor, cheek guards, comms boom)."""
    L = fig.L
    eye_c = 0.5 * (L["eye_l"] + L["eye_r"])
    ear_c = 0.5 * (L["ear_l"] + L["ear_r"])
    crown_z = float(L["crown"][2])
    chin_z = float(L["chin"][2])

    # Center of helmet dome
    hc = np.array((0.0, ear_c[1] + 0.006, 0.5 * (crown_z + ear_c[2]) - 0.010))
    rx, ry, rz = 0.106, 0.124, 0.122

    s_shell = slots("pilot_armor_white")
    s_orange = slots("pilot_accent_orange")
    s_dark = slots("gunmetal_dark")
    s_ti = slots("titanium_brushed")
    s_rub = slots("rubber_seal")
    s_visor = slots("pilot_visor_gold")
    s_led = slots("emissive_green_led")

    parts = []

    # 1. Contoured open-face aerospace shell (parametric dome with front face cutout!)
    nu, nv = 40, 22
    # phi: azimuth around Z (0 = front -Y, pi = back +Y); theta: elevation (-0.42..+pi/2)
    phis = np.linspace(-math.pi, math.pi, nu)
    thetas = np.linspace(-0.55, 0.49 * math.pi, nv)
    bm = bmesh.new()
    outer_v = [[None] * nv for _ in range(nu)]
    inner_v = [[None] * nv for _ in range(nu)]
    keep_f = np.ones((nu - 1, nv - 1), bool)

    for i, phi in enumerate(phis):
        for j, th in enumerate(thetas):
            ct, st = math.cos(th), math.sin(th)
            # Super-ellipse subtle aerospace faceting
            nx = math.sin(phi) * ct
            ny = -math.cos(phi) * ct
            nz = st
            # Slightly narrower cheeks, broader rear aero tail
            back_flare = 1.0 + 0.08 * smoothstep(-0.2, 0.8, ny) * smoothstep(0.5, -0.2, nz)
            cheek_in = 1.0 - 0.06 * smoothstep(0.0, -0.5, nz) * (1.0 - abs(ny))
            px = hc[0] + rx * nx * cheek_in
            py = hc[1] + ry * ny * back_flare
            pz = hc[2] + rz * nz + (0.008 * smoothstep(0.65, 1.0, nz))
            p_out = np.array((px, py, pz))
            n_dir = unit((nx / rx, ny / ry, nz / rz))
            p_in = p_out - n_dir * 0.011
            outer_v[i][j] = bm.verts.new(p_out)
            inner_v[i][j] = bm.verts.new(p_in)

    # Open-face cutout: remove front face opening below brow ridge while keeping cheek guards!
    for i in range(nu - 1):
        phi_m = 0.5 * (phis[i] + phis[i + 1])
        for j in range(nv - 1):
            th_m = 0.5 * (thetas[j] + thetas[j + 1])
            # Cut front face opening: |phi| < 62 deg and th < +18 deg (eye/nose/mouth open!)
            in_face_window = (abs(phi_m) < math.radians(60.0)) and (th_m < math.radians(17.0))
            # Lower nape cutout at back
            in_nape_cut = (abs(phi_m) > math.radians(118.0)) and (th_m < math.radians(-24.0))
            if in_face_window or in_nape_cut:
                keep_f[i, j] = False

    for i in range(nu - 1):
        for j in range(nv - 1):
            if not keep_f[i, j]:
                continue
            bm.faces.new((outer_v[i][j], outer_v[i + 1][j], outer_v[i + 1][j + 1], outer_v[i][j + 1]))
            bm.faces.new((inner_v[i][j], inner_v[i][j + 1], inner_v[i + 1][j + 1], inner_v[i + 1][j]))
            if i == 0 or not keep_f[i - 1, j]:
                bm.faces.new((inner_v[i][j], outer_v[i][j], outer_v[i][j + 1], inner_v[i][j + 1]))
            if i == nu - 2 or not keep_f[i + 1, j]:
                bm.faces.new((outer_v[i + 1][j], inner_v[i + 1][j], inner_v[i + 1][j + 1], outer_v[i + 1][j + 1]))
            if j == 0 or not keep_f[i, j - 1]:
                bm.faces.new((outer_v[i][j], inner_v[i][j], inner_v[i + 1][j], outer_v[i + 1][j]))
            if j == nv - 2 or not keep_f[i, j + 1]:
                bm.faces.new((inner_v[i][j + 1], outer_v[i][j + 1], outer_v[i + 1][j + 1], inner_v[i + 1][j + 1]))

    unused = [v for v in bm.verts if not v.link_faces]
    if unused:
        bmesh.ops.delete(bm, geom=unused, context="VERTS")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    parts.append(bmesh_to_mesh(bm, s_shell, angle=34.0))

    # 2. Inner Dark Neoprene Flight-Cap Liner (hugs scalp cleanly under the helmet shell — zero bare scalp!)
    bm_lin = bmesh.new()
    l_phis = np.linspace(-math.pi, math.pi, 32)
    l_ths = np.linspace(-0.48, 0.49 * math.pi, 16)
    lv = [[None] * len(l_ths) for _ in range(len(l_phis))]
    l_keep = np.ones((len(l_phis) - 1, len(l_ths) - 1), bool)
    for i, phi in enumerate(l_phis):
        for j, th in enumerate(l_ths):
            ct, st = math.cos(th), math.sin(th)
            lv[i][j] = bm_lin.verts.new((
                hc[0] + (rx * 0.89) * math.sin(phi) * ct,
                hc[1] - (ry * 0.90) * math.cos(phi) * ct,
                hc[2] + (rz * 0.90) * st,
            ))
    for i in range(len(l_phis) - 1):
        pm = 0.5 * (l_phis[i] + l_phis[i + 1])
        for j in range(len(l_ths) - 1):
            tm = 0.5 * (l_ths[j] + l_ths[j + 1])
            if (abs(pm) < math.radians(66.0)) and (tm < math.radians(15.0)):
                l_keep[i, j] = False
            elif (abs(pm) > math.radians(120.0)) and (tm < math.radians(-26.0)):
                l_keep[i, j] = False
            if l_keep[i, j]:
                bm_lin.faces.new((lv[i][j], lv[i + 1][j], lv[i + 1][j + 1], lv[i][j + 1]))
    unused_l = [v for v in bm_lin.verts if not v.link_faces]
    if unused_l:
        bmesh.ops.delete(bm_lin, geom=unused_l, context="VERTS")
    bmesh.ops.recalc_face_normals(bm_lin, faces=bm_lin.faces)
    parts.append(bmesh_to_mesh(bm_lin, s_rub, angle=50.0))

    # 3. Central aerospace crest ridge + Concord orange squadron stripe
    crest_pts = []
    for k in range(18):
        th = lerp(math.radians(22.0), math.radians(150.0), k / 17.0)
        py = hc[1] - (ry + 0.006) * math.cos(th)
        pz = hc[2] + (rz + 0.010) * math.sin(th)
        crest_pts.append((0.0, py, pz))
    crest_arr = np.array(crest_pts)
    cn = unit(crest_arr - hc)
    parts.append(cl.sweep(crest_arr, cn, np.zeros((len(crest_arr), 1)), cl.rounded_band(0.032, 0.008), s_orange, closed=False))
    for sx in (-1.0, 1.0):
        rib_arr = crest_arr.copy()
        rib_arr[:, 0] = sx * 0.026
        rib_arr[:, 2] -= 0.003
        parts.append(cl.sweep(rib_arr, cn, np.zeros((len(rib_arr), 1)), cl.rounded_band(0.011, 0.005), s_dark, closed=False))

    # 4. Swept Curved Amber-Gold Dichroic Sun Visor (gleaming right above brow, clearly exposing pilot eyes & face!)
    bm_v = bmesh.new()
    v_phis = np.linspace(math.radians(-70.0), math.radians(70.0), 28)
    v_ths = np.linspace(math.radians(6.0), math.radians(36.0), 12)
    vo = [[None] * len(v_ths) for _ in range(len(v_phis))]
    vi = [[None] * len(v_ths) for _ in range(len(v_phis))]
    for i, phi in enumerate(v_phis):
        for j, th in enumerate(v_ths):
            th_eff = th + (0.055 * math.cos(phi * 1.45) ** 2 if j == 0 else 0.0)
            ct, st = math.cos(th_eff), math.sin(th_eff)
            p_o = np.array((hc[0] + (rx + 0.013) * math.sin(phi) * ct, hc[1] - (ry + 0.015) * math.cos(phi) * ct, hc[2] + (rz + 0.012) * st))
            n_v = unit(p_o - hc)
            vo[i][j] = bm_v.verts.new(p_o)
            vi[i][j] = bm_v.verts.new(p_o - n_v * 0.004)
    for i in range(len(v_phis) - 1):
        for j in range(len(v_ths) - 1):
            bm_v.faces.new((vo[i][j], vo[i + 1][j], vo[i + 1][j + 1], vo[i][j + 1]))
            bm_v.faces.new((vi[i][j], vi[i][j + 1], vi[i + 1][j + 1], vi[i + 1][j]))
    parts.append(bmesh_to_mesh(bm_v, s_visor, angle=48.0))

    # Brow rubber seal trim along visor upper edge
    brow_pts = np.array([(hc[0] + (rx + 0.012) * math.sin(p) * math.cos(0.32),
                          hc[1] - (ry + 0.014) * math.cos(p) * math.cos(0.32),
                          hc[2] + (rz + 0.012) * math.sin(0.32)) for p in np.linspace(-1.12, 1.12, 22)])
    parts.append(cl.sweep(brow_pts, unit(brow_pts - hc), np.zeros((len(brow_pts), 1)), cl.rounded_band(0.012, 0.006), s_rub))

    # 4. Twin Circular Machined Ear-Cup Visor Pivot Housings + Cheek Oxygen Bayonet Locks
    for sx in (-1.0, 1.0):
        ear_p = np.array((sx * (rx + 0.004), ear_c[1] - 0.006, ear_c[2] + 0.012))
        parts.append(sculpted_cylinder(ear_p - X * (sx * 0.012), ear_p + X * (sx * 0.016), 0.036, 0.030, s_dark, sides=22, bevel=0.003))
        parts.append(sculpted_cylinder(ear_p + X * (sx * 0.014), ear_p + X * (sx * 0.022), 0.024, 0.020, s_ti, sides=20, bevel=0.0025))
        # Cheek oxygen bayonet receiver pod
        chk_p = np.array((sx * (rx * 0.80), eye_c[1] - 0.020, chin_z + 0.036))
        parts.append(beveled_block(chk_p, np.eye(3), (0.020, 0.034, 0.028), s_ti, bevel=0.0035))
        if sx > 0:
            # Green comms telemetry LED on left ear pod
            parts.append(beveled_block(ear_p + np.array((0.020, -0.018, 0.006)), np.eye(3), (0.007, 0.010, 0.007), s_led, bevel=0.001))

    # 5. Curved Flexible Comms Boom Microphone (left cheek toward mouth corner)
    boom_pts = np.array([
        (rx * 0.96, ear_c[1] - 0.016, ear_c[2] - 0.008),
        (rx * 0.86, eye_c[1] - 0.038, chin_z + 0.046),
        (0.044, L["mouth_front"][1] - 0.022, L["mouth_front"][2] - 0.005),
    ])
    parts.append(sculpted_hose(boom_pts, 0.0035, s_dark, corrugate=0.14, sides=8))
    parts.append(sculpted_cylinder(boom_pts[-1], boom_pts[-1] + np.array((-0.016, -0.002, 0.002)), 0.007, 0.006, s_rub, sides=12, bevel=0.002))

    return join(parts)


def build_marine_tactical_helmet(fig: Figure, slots: SlotRegistry) -> Mesh:
    """Arden Defense full enclosed charcoal-titanium tactical visor helmet with respirators & comms."""
    L = fig.L
    eye_c = 0.5 * (L["eye_l"] + L["eye_r"])
    ear_c = 0.5 * (L["ear_l"] + L["ear_r"])
    crown_z = float(L["crown"][2])
    chin_z = float(L["chin"][2])

    hc = np.array((0.0, ear_c[1] + 0.002, 0.5 * (crown_z + chin_z) + 0.004))
    rx, ry, rz = 0.114, 0.136, 0.132

    s_car = slots("marine_carapace_charcoal")
    s_gun = slots("marine_carapace_gunmetal")
    s_org = slots("marine_stripe_orange")
    s_ti = slots("titanium_brushed")
    s_rub = slots("rubber_seal")
    s_vis = slots("marine_visor_blue")
    s_hud = slots("emissive_cyan_hud")

    parts = []

    # 1. Angular multi-tier tactical ballistic dome (closed armored shell with sculpted brow & mandible)
    nu, nv = 36, 24
    phis = np.linspace(-math.pi, math.pi, nu)
    thetas = np.linspace(-0.78, 0.495 * math.pi, nv)
    bm = bmesh.new()
    verts = [[None] * nv for _ in range(nu)]
    for i, phi in enumerate(phis):
        for j, th in enumerate(thetas):
            ct, st = math.cos(th), math.sin(th)
            nx = math.sin(phi) * ct
            ny = -math.cos(phi) * ct
            nz = st
            # Subtle angular military carapace shaping: brow overhang, jaw taper, rear armored nape
            in_front = smoothstep(-0.1, 0.65, -ny)
            brow_bump = 0.016 * in_front * bump(th, 0.28, 0.16)
            visor_recess = -0.014 * smoothstep(0.32, 0.72, -ny) * bump(th, 0.02, 0.20)
            jaw_fwd = 0.022 * in_front * smoothstep(-0.08, -0.52, th)
            jaw_taper = 1.0 - 0.16 * smoothstep(-0.10, -0.65, th) * (1.0 - 0.5 * in_front)
            back_skirt = 1.0 + 0.10 * smoothstep(0.1, 0.85, ny) * smoothstep(0.2, -0.55, th)

            px = hc[0] + rx * nx * jaw_taper
            py = hc[1] + ry * ny * back_skirt - brow_bump - jaw_fwd - visor_recess
            pz = hc[2] + rz * nz + 0.008 * smoothstep(0.55, 1.0, nz)
            verts[i][j] = bm.verts.new((px, py, pz))

    for i in range(nu - 1):
        for j in range(nv - 1):
            bm.faces.new((verts[i][j], verts[i + 1][j], verts[i + 1][j + 1], verts[i][j + 1]))
    # Cap bottom neck opening
    bm.faces.new(list(reversed([verts[i][0] for i in range(nu - 1)])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    parts.append(bmesh_to_mesh(bm, s_car, angle=26.0))

    # 2. Deeply inset Smoked Sapphire-Iridium Curved Battle Visor (wide aggressive wrap-around!)
    bm_v = bmesh.new()
    v_phis = np.linspace(math.radians(-70.0), math.radians(70.0), 28)
    v_ths = np.linspace(math.radians(-14.0), math.radians(20.0), 12)
    vv = [[None] * len(v_ths) for _ in range(len(v_phis))]
    for i, phi in enumerate(v_phis):
        for j, th in enumerate(v_ths):
            # Subtle angular nose-notch at bottom center
            th_eff = th + (0.042 * smoothstep(0.38, 0.0, abs(phi)) if j <= 2 else 0.0)
            ct, st = math.cos(th_eff), math.sin(th_eff)
            p_v = np.array((
                hc[0] + (rx * 0.98) * math.sin(phi) * ct,
                hc[1] - (ry * 0.99) * math.cos(phi) * ct,
                hc[2] + (rz * 0.96) * st,
            ))
            vv[i][j] = bm_v.verts.new(p_v)
    for i in range(len(v_phis) - 1):
        for j in range(len(v_ths) - 1):
            bm_v.faces.new((vv[i][j], vv[i + 1][j], vv[i + 1][j + 1], vv[i][j + 1]))
    bmesh.ops.recalc_face_normals(bm_v, faces=bm_v.faces)
    parts.append(bmesh_to_mesh(bm_v, s_vis, angle=48.0))

    # 3. Overhanging Armored Brow Shield + Raised Crown Armor Crest with Orange Squad Stripe
    brow_pts = np.array([(hc[0] + (rx + 0.008) * math.sin(p) * 0.94,
                          hc[1] - (ry + 0.015) * math.cos(p) * 0.94,
                          hc[2] + rz * 0.28 + 0.006 * math.cos(p * 1.5)) for p in np.linspace(-1.08, 1.08, 22)])
    parts.append(cl.sweep(brow_pts, unit(brow_pts - hc), np.zeros((len(brow_pts), 1)), cl.rounded_band(0.022, 0.010), s_gun, angle=26.0))

    crest_pts = np.array([(0.0, hc[1] - (ry + 0.010) * math.cos(t), hc[2] + (rz + 0.012) * math.sin(t))
                          for t in np.linspace(math.radians(22.0), math.radians(155.0), 20)])
    cn = unit(crest_pts - hc)
    parts.append(cl.sweep(crest_pts, cn, np.zeros((len(crest_pts), 1)), cl.rounded_band(0.044, 0.012), s_gun, angle=24.0))
    # Tactical burnt-orange squad stripe offset along right crown ridge
    stripe_pts = crest_pts.copy()
    stripe_pts[:, 0] = -0.032
    stripe_pts[:, 2] -= 0.002
    parts.append(cl.sweep(stripe_pts, cn, np.zeros((len(stripe_pts), 1)), cl.rounded_band(0.018, 0.005), s_org, angle=28.0))

    # 4. Twin Angled Circular Respirator Filter Canisters + Central Armored Vocoder Grille
    for sx in (-1.0, 1.0):
        r_base = np.array((sx * 0.056, hc[1] - ry * 0.88, chin_z + 0.018))
        r_dir = unit((sx * 0.45, -0.84, -0.28))
        parts.append(sculpted_cylinder(r_base - r_dir * 0.012, r_base + r_dir * 0.022, 0.024, 0.022, s_gun, sides=18, rings=2, ring_depth=0.002))
        parts.append(sculpted_cylinder(r_base + r_dir * 0.018, r_base + r_dir * 0.026, 0.019, 0.016, s_ti, sides=18, bevel=0.002))
    # Central armored chin respirator block
    chin_p = np.array((0.0, hc[1] - ry * 1.04, chin_z + 0.022))
    parts.append(beveled_block(chin_p, np.eye(3), (0.052, 0.028, 0.042), s_gun, bevel=0.005, segments=2))
    parts.append(beveled_block(chin_p + np.array((0.0, -0.015, 0.006)), np.eye(3), (0.030, 0.006, 0.018), s_ti, bevel=0.0015))

    # 5. Side Comms / Rangefinder Module + Slim Whip Antenna + Cyan HUD Optic
    pod_p = np.array((rx + 0.008, ear_c[1] - 0.010, ear_c[2] + 0.016))
    parts.append(beveled_block(pod_p, np.eye(3), (0.028, 0.068, 0.056), s_gun, bevel=0.0045, segments=2))
    parts.append(beveled_block(pod_p + np.array((0.004, -0.036, 0.006)), np.eye(3), (0.016, 0.008, 0.014), s_hud, bevel=0.0015))
    # Swept-back comms whip antenna
    ant_a = pod_p + np.array((0.010, 0.012, 0.028))
    ant_b = ant_a + np.array((0.014, 0.042, 0.135))
    parts.append(sculpted_cylinder(ant_a, ant_b, 0.0042, 0.0018, s_ti, sides=10, bevel=0.001))
    # Right ear armor boss
    r_pod = np.array((-rx - 0.004, ear_c[1] - 0.006, ear_c[2] + 0.012))
    parts.append(sculpted_cylinder(r_pod + X * 0.014, r_pod - X * 0.012, 0.034, 0.028, s_gun, sides=18, bevel=0.003))
    # Full sealed ribbed ballistic rubber neck balaclava bridging helmet base straight into torso gorget (ZERO skin gap!)
    neck_z_bot = fig.z["neck"] - 0.015
    neck_z_top = chin_z + 0.018
    neck_h = max(0.085, neck_z_top - neck_z_bot)
    neck_mid_z = 0.5 * (neck_z_bot + neck_z_top)
    parts.append(sculpted_ring_collar(np.array((0.0, ear_c[1] + 0.004, neck_mid_z)), Z, 0.070, 0.078, neck_h, 0.016, s_rub, ribs=6, sides=36))
    parts.append(sculpted_ring_collar(np.array((0.0, ear_c[1] + 0.004, neck_z_bot + 0.018)), Z, 0.084, 0.090, 0.032, 0.018, s_gun, ribs=0, sides=36))

    return join(parts)


# ---------------------------------------------------------------------------
# Helpers for Cloth Shells cleanly split into Modular Groups (torso/arms/legs)
# ---------------------------------------------------------------------------

def _split_top_torso_arms(garment: Mesh, fig: Figure) -> tuple[Mesh, Mesh]:
    """Splits a full upper-body cloth shell cleanly into `torso` and `arms` along the arm-sleeve seam."""
    arm_mask = (garment.a["arm_l"] > 0.52) | (garment.a["arm_r"] > 0.52)
    face_arm = arm_mask[garment.f].mean(axis=1) > 0.5
    arms = garment.keep_faces(face_arm)
    torso = garment.keep_faces(~face_arm)
    return _ensure_color(torso), _ensure_color(arms)


def _split_coverall_groups(garment: Mesh) -> tuple[Mesh, Mesh, Mesh]:
    """Splits a one-piece coverall cleanly into `torso`, `arms`, and `legs` modular meshes."""
    arm_mask = (garment.a["arm_l"] > 0.52) | (garment.a["arm_r"] > 0.52)
    leg_mask = (garment.a["leg_l"] > 0.52) | (garment.a["leg_r"] > 0.52)
    f_arm = arm_mask[garment.f].mean(axis=1) > 0.5
    f_leg = (~f_arm) & (leg_mask[garment.f].mean(axis=1) > 0.5)
    f_torso = (~f_arm) & (~f_leg)
    return _ensure_color(garment.keep_faces(f_torso)), _ensure_color(garment.keep_faces(f_arm)), _ensure_color(garment.keep_faces(f_leg))


def _make_fitted_gloves(fig: Figure, slot: int, cuff_slot: int) -> Mesh:
    """Sculpted anatomical fitted tactical/flight gloves covering hands & wrists."""
    parts = []
    for side in "lr":
        cuts = {"wrist": fig.arm_beyond(1.86, side)}
        g = cl.shell(fig, cuts, 0.0028, slot, relax=1)
        cl.start_colour(g, 0.04, 41 if side == "l" else 42)
        g = _clean_attrs(g)
        parts.append(g)
        # Wrist seal ring
        w_pos = fig.head("hand_" + side)
        e_pos = fig.head("lowerarm_" + side)
        w_dir = unit(w_pos - e_pos)
        parts.append(sculpted_ring_collar(w_pos - w_dir * 0.015, w_dir, 0.036, 0.030, 0.022, 0.008, cuff_slot, ribs=2, sides=24))
    return join(parts)


# ---------------------------------------------------------------------------
# THE 6 HERO HARD-SCI-FI OUTFIT BUILDERS
# ---------------------------------------------------------------------------

def build_outfit_concord_flightsuit_pilot(o: ModularOutfit):
    """1. Concord Civic Aerospace Flight Suit (pressure neck-seal, chest oxygen harness, thigh nav-pad, open-visor helmet)."""
    fig, s = o.fig, o.slots
    sc = fig.s

    s_suit = s("pilot_suit_slate")
    s_panel = s("pilot_suit_panel")
    s_white = s("pilot_armor_white")
    s_org = s("pilot_accent_orange")
    s_ti = s("titanium_brushed")
    s_gun = s("gunmetal_dark")
    s_web = s("webbing_dark")
    s_rub = s("rubber_seal")
    s_hud = s("emissive_cyan_hud")
    s_amb = s("emissive_amber_hud")
    s_boot = s("boot_leather")
    s_sole = s("boot_sole_rubber")

    # Fitted aerospace pressure flightsuit (base coverall split into torso / arms / legs)
    cuts = {
        "neck": fig.below_collar(0.012),
        "cuff_l": fig.arm_before(1.94, "l"),
        "cuff_r": fig.arm_before(1.94, "r"),
        "hem_l": fig.leg_before(1.88, "l"),
        "hem_r": fig.leg_before(1.88, "r"),
    }
    suit = cl.shell(fig, cuts, 0.0055, s_suit, relax=2)
    o.cover(po.combine(cuts), 0.010)
    # Subtle aerospace leg/arm taper & real compression creases at elbows/knees
    for side, k in (("l", 0), ("r", 1)):
        cl.widen_limb(suit, fig, "arm", side, 1.04, lambda t: 0.044 * sc, t_range=(0.25, 1.95))
        cl.widen_limb(suit, fig, "leg", side, 1.05, lambda t: 0.068 * sc, t_range=(0.20, 1.90))
        cl.fold_limb(suit, fig, "arm", side, 1.0, 0.22, 0.0028, 0.024, 101 + k)
        cl.fold_limb(suit, fig, "leg", side, 1.0, 0.25, 0.0032, 0.028, 105 + k)
        cl.fold_limb(suit, fig, "leg", side, 1.72, 0.16, 0.0022, 0.025, 109 + k)
    cl.crumple(suit, 0.0009, 0.038, 111)
    cl.start_colour(suit, 0.032, 112)
    cl.shade_folds(suit, 16.0)
    suit = cl.reduce(suit, 13000)

    # Stitched aerospace piping seam welts down legs & arms
    welts_legs, welts_arms = [], []
    for side in "lr":
        foot_l, _ = cl.radial(suit.v, cl.limb_axis(fig, "leg", side))
        on_l = (suit.a["leg_" + side] > 0.55) & (suit.a["leg_t_" + side] > 0.12)
        welts_legs.append(_clean_attrs(cl.welt(suit, suit.v[:, 1] - foot_l[:, 1], s_panel, where=on_l, width=0.0032, height=0.0018)))
        foot_a, _ = cl.radial(suit.v, cl.limb_axis(fig, "arm", side))
        on_a = (suit.a["arm_" + side] > 0.55) & (suit.a["arm_t_" + side] > 0.15)
        welts_arms.append(_clean_attrs(cl.welt(suit, suit.v[:, 2] - foot_a[:, 2], s_panel, where=on_a, width=0.0028, height=0.0016)))

    suit_surf = Surface(suit)
    torso_m, arms_m, legs_m = _split_coverall_groups(suit)
    o.add(torso_m, "torso")
    o.add(arms_m, "arms")
    for w in welts_arms:
        o.add(w, "arms")
    o.add(legs_m, "legs")
    for w in welts_legs:
        o.add(w, "legs")

    # Fitted flight gloves + forearm pressure cuff seal rings
    o.add(_make_fitted_gloves(fig, s_panel, s_ti), "arms")
    o.cover(np.maximum(fig.arm_beyond(1.86, "l"), fig.arm_beyond(1.86, "r")), 0.004)

    # 1. Ribbed Titanium Pressure Neck-Seal Collar Ring (+ 4 bayonet lock lugs!)
    neck_p = fig.head("neck_01")
    neck_c = np.array((0.0, neck_p[1] - 0.012, fig.z["neck"] + 0.014))
    neck_up = unit((0.0, -0.22, 0.975))
    o.add(sculpted_ring_collar(neck_c, neck_up, 0.088, 0.092, 0.036, 0.016, s_ti, ribs=3, sides=44), "torso")
    o.add(sculpted_ring_collar(neck_c + neck_up * 0.022, neck_up, 0.078, 0.082, 0.016, 0.011, s_rub, ribs=2, sides=40), "torso")
    for ang_d in (-45, 45, 135, -135):
        ar = math.radians(ang_d)
        lug_p = neck_c + np.array((0.102 * math.sin(ar), -0.104 * math.cos(ar), 0.0))
        o.add(beveled_block(lug_p, np.eye(3), (0.018, 0.018, 0.020), s_gun, bevel=0.0025), "torso")

    # 2. Sculpted White-Titanium Aerospace Chest Harness Plate + Twin Oxygen Couplings + Crisp Glowing Telemetry
    chest_z0 = fig.z["chest"] - 0.068
    chest_z1 = fig.z["neck"] - 0.010
    o.add(
        trunk_plate(
            suit_surf, (-0.152, 0.152), (chest_z0, chest_z1), "front",
            standoff=0.009, thick=0.018, slot=s_white, nu=18, nv=14, wrap_deg=28.0,
            ridge_fn=lambda u, v: 0.006 * (1.0 - 0.35 * u * u) * smoothstep(-0.85, 0.55, v),
            trim_mask=lambda u, v: (np.abs(u) + 0.32 * np.maximum(-v, 0.0)) < 0.98,
        ),
        "torso",
    )
    # Sleek beveled dark-gunmetal sternum telemetry console + crisp recessed cyan & amber gauges
    c_hit, _, _ = suit_surf.ray(np.array([(0.0, -0.40, 0.5 * (chest_z0 + chest_z1) + 0.008)]), np.array([(0.0, 1.0, 0.0)]), reach=0.55)
    cp_mid = c_hit[0] + np.array((0.0, -0.040, 0.0))
    o.add(beveled_block(cp_mid, np.eye(3), (0.104, 0.022, 0.138), s_gun, bevel=0.006, segments=2, taper_z=(0.88, 1.0)), "gear")
    o.add(beveled_block(cp_mid + np.array((0.0, -0.012, 0.024)), np.eye(3), (0.072, 0.006, 0.042), s_hud, bevel=0.0012), "gear")
    o.add(beveled_block(cp_mid + np.array((0.0, -0.012, -0.024)), np.eye(3), (0.056, 0.006, 0.014), s_amb, bevel=0.0012), "gear")
    o.add(beveled_block(cp_mid + np.array((0.0, -0.012, -0.046)), np.eye(3), (0.072, 0.006, 0.010), s_ti, bevel=0.0012), "gear")
    # Orange aerospace squadron stripe along upper left & right chest
    o.add(
        trunk_plate(
            suit_surf, (0.068, 0.138), (chest_z1 - 0.042, chest_z1 - 0.016), "front",
            standoff=0.027, thick=0.005, slot=s_org, nu=8, nv=6, wrap_deg=14.0,
        ),
        "torso",
    )

    # Twin Machined Oxygen/Coolant Manifold Couplings + Ribbed Pressure Hoses arching to Back Pack!
    pack_z0 = fig.z["chest"] - 0.075
    pack_z1 = fig.z["neck"] - 0.015
    # Compact contoured aerospace dorsal life-support pack
    o.add(
        trunk_plate(
            suit_surf, (-0.115, 0.115), (pack_z0, pack_z1), "back",
            standoff=0.010, thick=0.048, slot=s_white, nu=14, nv=12, wrap_deg=18.0,
            ridge_fn=lambda u, v: 0.012 * (1.0 - 0.5 * u * u),
        ),
        "gear",
    )
    o.add(
        trunk_plate(
            suit_surf, (-0.065, 0.065), (pack_z0 + 0.02, pack_z1 - 0.02), "back",
            standoff=0.056, thick=0.018, slot=s_gun, nu=10, nv=8, wrap_deg=10.0,
        ),
        "gear",
    )
    for sx in (-1.0, 1.0):
        # Chest coupling boss
        ch_ray = np.array([(sx * 0.092, -0.40, chest_z1 - 0.045)])
        ch_h, _, _ = suit_surf.ray(ch_ray, np.array([(0.0, 1.0, 0.0)]), reach=0.55)
        cp = ch_h[0] + np.array((0.0, -0.024, 0.0))
        o.add(sculpted_cylinder(cp + np.array((0.0, 0.010, 0.0)), cp + np.array((0.0, -0.024, 0.0)), 0.019, 0.016, s_ti, sides=16, rings=2), "gear")
        o.add(sculpted_cylinder(cp + np.array((0.0, -0.020, 0.0)), cp + np.array((0.0, -0.030, 0.0)), 0.012, 0.010, s_org, sides=14), "gear")
        # Ribbed oxygen hose curving cleanly over collarbone into dorsal life-support pack
        sh_top = np.array((sx * 0.105, neck_p[1] - 0.010, fig.z["neck"] + 0.026))
        bk_in = np.array((sx * 0.075, neck_p[1] + 0.145, pack_z1 - 0.025))
        hose_pts = np.array([
            cp + np.array((0.0, -0.016, 0.010)),
            cp + np.array((sx * 0.018, -0.022, 0.042)),
            sh_top,
            sh_top + np.array((-sx * 0.010, 0.085, 0.008)),
            bk_in,
        ])
        o.add(sculpted_hose(hose_pts, 0.0105, s_rub, corrugate=0.22, ribs_per_m=115.0, sides=12), "gear")

    # Compact Shoulder Pads + Flight Harness Webbing Straps + Quick-Release Waist/Chest Buckle
    for side, sx in (("l", 1.0), ("r", -1.0)):
        o.add(
            limb_plate(
                fig, suit_surf, "arm", side, (0.04, 0.36), (12.0, 128.0),
                standoff=0.006, thick=0.011, slot=s_white, nu=12, nv=10,
                ridge_fn=lambda u, v: 0.004 * bump(u, 0.0, 0.6),
            ),
            "arms",
        )
        # Forearm aerodynamic cuff guard
        o.add(
            limb_plate(
                fig, suit_surf, "arm", side, (1.35, 1.84), (20.0, 145.0),
                standoff=0.005, thick=0.009, slot=s_panel, nu=12, nv=10,
            ),
            "arms",
        )
        # Articulated white-titanium knee armor guards
        o.add(
            limb_plate(
                fig, suit_surf, "leg", side, (0.86, 1.16), (-50.0, 50.0),
                standoff=0.006, thick=0.014, slot=s_white, nu=12, nv=10,
                ridge_fn=lambda u, v: 0.007 * bump(u, 0.0, 0.65) * bump(v, 0.0, 0.70),
                trim_mask=lambda u, v: (np.abs(u) * 0.85 + np.abs(v) * 0.65) < 1.15,
            ),
            "legs",
        )
        # Vertical flight harness straps running from chest armor down to waist harness belt
        str_pts = np.array([
            (sx * 0.095, -0.15, chest_z0 + 0.01),
            (sx * 0.090, -0.14, 0.5 * (chest_z0 + fig.z["belt"])),
            (sx * 0.088, -0.14, fig.z["belt"]),
        ])
        h_s, f_s, _ = suit_surf.ray(str_pts + np.array((0.0, -0.22, 0.0)), np.tile((0.0, 1.0, 0.0), (3, 1)), reach=0.45)
        rp = _resample_spacing(h_s + np.array((0.0, -0.007, 0.0)), 0.015)
        o.add(cl.sweep(rp, np.tile(FRONT, (len(rp), 1)), np.zeros((len(rp), 1)), cl.rounded_band(0.032, 0.005), s_web), "gear")

    # Aerospace Flight Harness Belt + Quick-Release Center Titanium Buckle + Pouches
    belt_m, _ = cl.belt(o.wardrobe, fig.z["belt"], s_web, s_ti, width=0.044, thick=0.007, buckle=True, holes=False)
    o.add(_clean_attrs(belt_m), "gear")
    for sx in (-1.0, 1.0):
        o.add(sculpted_pouch(suit_surf, (sx * 0.165, -0.04, fig.z["belt"] - 0.025), (sx, -0.4, 0.0), (0.068, 0.032, 0.082), s_panel, s_ti, flap_slot=s_web), "gear")

    # Right-Thigh Glowing Aerospace Nav-Pad
    o.add(
        sculpted_tablet_on_limb(
            fig, suit_surf, "leg", "r", 0.42, (-0.35, -0.92, 0.0),
            (0.105, 0.018, 0.135), s_gun, s_hud, s_web, s_ti,
        ),
        "gear",
    )

    # Mag-Lock Aerospace Flight Boots
    for side in "lr":
        o.add(sculpted_scifi_boot(fig, side, s_boot, s_sole, s_white, s_ti, style="maglock", top_t=1.68, accent_slot=s_org), "boots")

    # Toggleable Open-Visor Aerospace Flight Helmet
    o.add(build_pilot_open_visor_helmet(fig, s), "helmet")


def build_outfit_arden_marine_armor(o: ModularOutfit):
    """2. Heavy Arden Defense Tactical Marine Carapace Armor (sloped charcoal-titanium, pauldrons, backpack, visor helmet)."""
    fig, s = o.fig, o.slots
    sc = fig.s

    s_car = s("marine_carapace_charcoal")
    s_gun = s("marine_carapace_gunmetal")
    s_org = s("marine_stripe_orange")
    s_und = s("marine_undersuit")
    s_ti = s("titanium_brushed")
    s_web = s("webbing_dark")
    s_rub = s("rubber_seal")
    s_hud = s("emissive_cyan_hud")
    s_boot = s("boot_leather")
    s_sole = s("boot_sole_rubber")

    # Dark Ribbed Ballistic Undersuit extending cleanly up the neck into the helmet balaclava (ZERO exposed skin!)
    cuts = {
        "neck": fig.below_collar(-0.045),
        "cuff_l": fig.arm_before(1.94, "l"),
        "cuff_r": fig.arm_before(1.94, "r"),
        "hem_l": fig.leg_before(1.88, "l"),
        "hem_r": fig.leg_before(1.88, "r"),
    }
    und = cl.shell(fig, cuts, 0.0042, s_und, relax=2)
    o.cover(po.combine(cuts), 0.008)
    for side, k in (("l", 0), ("r", 1)):
        cl.fold_limb(und, fig, "arm", side, 1.0, 0.20, 0.0024, 0.020, 201 + k)
        cl.fold_limb(und, fig, "leg", side, 1.0, 0.22, 0.0028, 0.022, 205 + k)
    cl.start_colour(und, 0.025, 208)
    cl.shade_folds(und, 12.0)
    und = cl.reduce(und, 10500)
    surf = Surface(und)

    t_m, a_m, l_m = _split_coverall_groups(und)
    o.add(t_m, "torso")
    o.add(a_m, "arms")
    o.add(l_m, "legs")
    o.add(_make_fitted_gloves(fig, s_gun, s_car), "arms")
    o.cover(np.maximum(fig.arm_beyond(1.86, "l"), fig.arm_beyond(1.86, "r")), 0.004)

    # 1. Sloped Angular Charcoal-Titanium Multi-Plate Chest Carapace + Collar Guard + Segmented Ab Lames
    cz0, cz1 = fig.z["chest"] - 0.072, fig.z["neck"] - 0.004
    # Main angular pectoral carapace (crisp bevels + center tactical keel, zero marshmallow puff!)
    o.add(
        trunk_plate(
            surf, (-0.178, 0.178), (cz0, cz1), "front",
            standoff=0.010, thick=0.024, slot=s_car, nu=20, nv=16, wrap_deg=34.0,
            ridge_fn=lambda u, v: 0.012 * (1.0 - 0.55 * np.abs(u)) * smoothstep(-0.85, 0.50, v),
            trim_mask=lambda u, v: (np.abs(u) + 0.34 * np.maximum(-v, 0.0)) < 1.04,
            chamfer=0.0055,
        ),
        "torso",
    )
    # Sleek beveled sternum armor spine housing glowing cyan tactical readout + orange unit chevron
    ch_h, _, _ = surf.ray(np.array([(0.0, -0.45, 0.5 * (cz0 + cz1) + 0.010)]), np.array([(0.0, 1.0, 0.0)]), reach=0.60)
    sp_c = ch_h[0] + np.array((0.0, -0.040, 0.0))
    o.add(beveled_block(sp_c, np.eye(3), (0.088, 0.024, 0.148), s_gun, bevel=0.006, segments=2, taper_z=(0.76, 1.02)), "torso")
    o.add(beveled_block(sp_c + np.array((0.0, -0.013, 0.028)), np.eye(3), (0.052, 0.006, 0.018), s_hud, bevel=0.0012), "torso")
    o.add(beveled_block(sp_c + np.array((0.0, -0.013, -0.004)), np.eye(3), (0.046, 0.006, 0.010), s_org, bevel=0.0012), "torso")
    o.add(beveled_block(sp_c + np.array((0.0, -0.013, -0.032)), np.eye(3), (0.042, 0.006, 0.008), s_ti, bevel=0.0012), "torso")
    # Tactical orange squad stripes on upper-left chest plate
    o.add(
        trunk_plate(
            surf, (0.074, 0.152), (cz1 - 0.048, cz1 - 0.022), "front",
            standoff=0.034, thick=0.006, slot=s_org, nu=8, nv=6, wrap_deg=16.0,
        ),
        "torso",
    )
    # Armored raised gorget & wide collarbone shoulder seal locking seamlessly onto marine helmet neck balaclava
    neck_p = fig.head("neck_01")
    o.add(sculpted_ring_collar(np.array((0.0, neck_p[1] - 0.006, fig.z["neck"] + 0.014)), unit((0.0, -0.16, 0.985)), 0.104, 0.108, 0.048, 0.024, s_gun, ribs=0, sides=40), "torso")
    o.add(sculpted_ring_collar(np.array((0.0, neck_p[1] - 0.002, fig.z["neck"] - 0.008)), unit((0.0, -0.10, 0.995)), 0.128, 0.118, 0.034, 0.022, s_und, ribs=2, sides=40), "torso")

    # 3 Overlapping Segmented Horizontal Abdominal Armor Lames
    ab_z0 = fig.z["belt"] + 0.025
    ab_z1 = cz0 + 0.005
    for k in range(3):
        z_a = lerp(ab_z0, ab_z1, k / 3.0)
        z_b = lerp(ab_z0, ab_z1, (k + 1) / 3.0) - 0.005
        w_lame = lerp(0.118, 0.136, k / 2.0)
        o.add(
            trunk_plate(
                surf, (-w_lame, w_lame), (z_a, z_b), "front",
                standoff=0.008 + k * 0.003, thick=0.014, slot=s_gun if k % 2 == 0 else s_car,
                nu=14, nv=6, wrap_deg=30.0,
            ),
            "torso",
        )

    # Curved Back Carapace + Sculpted Heavy Tactical Backpack Rig
    o.add(
        trunk_plate(
            surf, (-0.165, 0.165), (cz0 - 0.02, cz1), "back",
            standoff=0.010, thick=0.024, slot=s_car, nu=16, nv=14, wrap_deg=32.0,
        ),
        "torso",
    )
    # Beveled tactical backpack main unit + twin side power-cell canisters + top comms antenna
    bk_h, _, _ = surf.ray(np.array([(0.0, 0.45, 0.5 * (cz0 + cz1) - 0.02)]), np.array([(0.0, -1.0, 0.0)]), reach=0.60)
    bp_c = bk_h[0] + np.array((0.0, 0.072, 0.0))
    o.add(beveled_block(bp_c, np.eye(3), (0.255, 0.115, 0.305), s_car, bevel=0.014, segments=2, taper_z=(0.90, 1.02)), "gear")
    o.add(beveled_block(bp_c + np.array((0.0, 0.056, 0.035)), np.eye(3), (0.165, 0.024, 0.125), s_gun, bevel=0.006, segments=2), "gear")
    o.add(beveled_block(bp_c + np.array((0.0, 0.068, 0.045)), np.eye(3), (0.095, 0.008, 0.018), s_hud, bevel=0.0015), "gear")
    o.add(beveled_block(bp_c + np.array((0.0, 0.064, -0.080)), np.eye(3), (0.180, 0.014, 0.022), s_org, bevel=0.002), "gear")
    for sx in (-1.0, 1.0):
        can_a = bp_c + np.array((sx * 0.132, 0.005, -0.105))
        can_b = bp_c + np.array((sx * 0.132, 0.005, 0.105))
        o.add(sculpted_cylinder(can_a, can_b, 0.032, 0.032, s_gun, sides=16, rings=3, ring_depth=0.003), "gear")
        o.add(sculpted_cylinder(can_b, can_b + np.array((0.0, 0.0, 0.024)), 0.022, 0.018, s_ti, sides=14), "gear")
    # Tactical whip antenna on backpack right shoulder
    o.add(sculpted_cylinder(bp_c + np.array((-0.10, 0.02, 0.15)), bp_c + np.array((-0.11, 0.05, 0.36)), 0.005, 0.002, s_ti, sides=10), "gear")

    # 2. Multi-Layer Broad Flared Angular Shoulder Pauldrons, Upper-Arm Guards & Forearm Vambraces
    for side, sx in (("l", 1.0), ("r", -1.0)):
        # Broad inner deltoid shell
        o.add(
            limb_plate(
                fig, surf, "arm", side, (0.00, 0.48), (-15.0, 158.0),
                standoff=0.010, thick=0.016, slot=s_gun, nu=16, nv=12,
                ridge_fn=lambda u, v: 0.008 * bump(u, 0.0, 0.72),
            ),
            "arms",
        )
        # Commanding stepped flared outer titanium pauldron carapace
        o.add(
            limb_plate(
                fig, surf, "arm", side, (0.02, 0.38), (-4.0, 148.0),
                standoff=0.024, thick=0.018, slot=s_car, nu=16, nv=12,
                ridge_fn=lambda u, v: 0.012 * bump(u, 0.0, 0.55) * smoothstep(1.0, -0.45, v),
                trim_mask=lambda u, v: (np.abs(u) * 0.78 + np.maximum(v, 0.0) * 0.40) < 1.05,
                chamfer=0.0045,
            ),
            "arms",
        )
        # Bold tactical burnt-orange chevron stripe on outer pauldron
        o.add(
            limb_plate(
                fig, surf, "arm", side, (0.08, 0.19), (26.0, 122.0),
                standoff=0.042, thick=0.005, slot=s_org, nu=10, nv=6,
            ),
            "arms",
        )
        # Sculpted Forearm Vambrace (wrist-to-elbow)
        o.add(
            limb_plate(
                fig, surf, "arm", side, (1.14, 1.88), (-15.0, 165.0),
                standoff=0.007, thick=0.014, slot=s_car, nu=14, nv=12,
                ridge_fn=lambda u, v: 0.006 * bump(u, 0.1, 0.55),
                chamfer=0.0035,
            ),
            "arms",
        )
        if side == "l":
            # Left forearm glowing cyan tac-link bar
            o.add(
                limb_plate(
                    fig, surf, "arm", side, (1.40, 1.72), (55.0, 95.0),
                    standoff=0.022, thick=0.005, slot=s_hud, nu=8, nv=8,
                ),
                "arms",
            )

        # 3. Sculpted Thigh Carapace, Articulated Hex Knee-Guards & Combat Shin Greaves
        o.add(
            limb_plate(
                fig, surf, "leg", side, (0.14, 0.78), (-42.0, 115.0),
                standoff=0.009, thick=0.016, slot=s_car, nu=14, nv=14,
                ridge_fn=lambda u, v: 0.007 * bump(u, 0.15, 0.65),
                trim_mask=lambda u, v: (np.abs(u) * 0.82 + np.abs(v) * 0.35) < 1.08,
                chamfer=0.004,
            ),
            "legs",
        )
        # Articulated Hexagonal Knee Guard
        o.add(
            limb_plate(
                fig, surf, "leg", side, (0.84, 1.18), (-58.0, 58.0),
                standoff=0.012, thick=0.020, slot=s_gun, nu=12, nv=12,
                ridge_fn=lambda u, v: 0.010 * bump(u, 0.0, 0.6) * bump(v, 0.0, 0.6),
                trim_mask=lambda u, v: (np.abs(u) * 0.72 + np.abs(v) * 0.72) < 1.12,
                chamfer=0.004,
            ),
            "legs",
        )
        # Contoured Shin Greave
        o.add(
            limb_plate(
                fig, surf, "leg", side, (1.20, 1.76), (-62.0, 68.0),
                standoff=0.008, thick=0.016, slot=s_car, nu=14, nv=12,
                ridge_fn=lambda u, v: 0.008 * bump(u, 0.0, 0.55),
                chamfer=0.0038,
            ),
            "legs",
        )

    # 4. Heavy Utility Belt + 6 Contoured Ammo/Grenade Pouches + Right-Thigh Holstered Sidearm
    belt_m, _ = cl.belt(o.wardrobe, fig.z["belt"], s_web, s_ti, width=0.052, thick=0.009, buckle=True, holes=False)
    o.add(_clean_attrs(belt_m), "gear")
    pouch_angles = (-68, -38, 38, 68, 128, -128)
    for ang_d in pouch_angles:
        ar = math.radians(ang_d)
        out_h = np.array((math.sin(ar), -math.cos(ar), 0.0))
        p_c = np.array((0.185 * math.sin(ar), -0.155 * math.cos(ar), fig.z["belt"] - 0.018))
        o.add(sculpted_pouch(surf, p_c, out_h, (0.056, 0.036, 0.088), s_gun, s_ti, flap_slot=s_car), "gear")
    # Twin cylindrical tactical grenades clipped at left front hip
    for kx in (0.11, 0.155):
        gh, _, _ = surf.ray(np.array([(kx, -0.35, fig.z["belt"] - 0.025)]), np.array([(0.0, 1.0, 0.0)]), reach=0.50)
        gp = gh[0] + np.array((0.0, -0.028, 0.0))
        o.add(sculpted_cylinder(gp - Z * 0.042, gp + Z * 0.042, 0.019, 0.019, s_gun, sides=14, rings=2), "gear")
        o.add(sculpted_cylinder(gp + Z * 0.038, gp + Z * 0.052, 0.013, 0.011, s_org, sides=12), "gear")

    # Right-thigh holstered tactical sidearm
    o.add(sculpted_sidearm_holster(fig, surf, "r", s_gun, s_ti, s_web), "gear")

    # Armored Combat Boots
    for side in "lr":
        o.add(sculpted_scifi_boot(fig, side, s_boot, s_sole, s_car, s_ti, style="combat", top_t=1.68, accent_slot=s_org), "boots")

    # Full Enclosed Arden Tactical Visor Helmet
    o.add(build_marine_tactical_helmet(fig, s), "helmet")


def build_outfit_industrial_rig_jumpsuit(o: ModularOutfit):
    """3. Weathered Mining/Refinery Engineer Exosuit Workwear (stitched coveralls, safety-amber yoke, dorsal hydraulic lift-harness, tool belt)."""
    fig, s = o.fig, o.slots
    sc = fig.s

    s_cov = s("ind_canvas_coverall")
    s_och = s("ind_canvas_ochre")
    s_amb = s("ind_safety_amber")
    s_stl = s("ind_hydraulic_steel")
    s_hose = s("ind_hazard_hose")
    s_gun = s("gunmetal_dark")
    s_web = s("webbing_dark")
    s_led = s("emissive_amber_hud")
    s_lamp = s("emissive_white_lamp")
    s_boot = s("boot_leather")
    s_sole = s("boot_sole_rubber")

    # Heavy Stitched Canvas/Polymer Coveralls
    cuts = {
        "neck": fig.below_collar(0.010),
        "cuff_l": fig.arm_before(1.88, "l"),
        "cuff_r": fig.arm_before(1.88, "r"),
        "hem_l": fig.leg_before(1.90, "l"),
        "hem_r": fig.leg_before(1.90, "r"),
    }
    cov = cl.shell(fig, cuts, 0.0085, s_cov, relax=3)
    o.cover(po.combine(cuts), 0.012)
    for side, k in (("l", 0), ("r", 1)):
        cl.widen_limb(cov, fig, "arm", side, 1.12, lambda t: 0.056 * sc, t_range=(0.20, 1.90))
        cl.widen_limb(cov, fig, "leg", side, 1.12, lambda t: 0.088 * sc, t_range=(0.20, 1.92))
        cl.fold_limb(cov, fig, "arm", side, 1.0, 0.25, 0.0042, 0.028, 301 + k)
        cl.fold_limb(cov, fig, "leg", side, 1.02, 0.30, 0.0050, 0.032, 305 + k)
        cl.fold_limb(cov, fig, "leg", side, 1.72, 0.20, 0.0038, 0.028, 309 + k)
    cl.crumple(cov, 0.0016, 0.042, 311)
    cl.start_colour(cov, 0.045, 312)
    cl.shade_folds(cov, 20.0)
    # Oil & quarry dust staining around knees & cuffs (clean seamless coverall, zero jagged cl.panel!)
    t_leg = np.maximum(cov.a["leg_t_l"] * (cov.a["leg_l"] > 0.5), cov.a["leg_t_r"] * (cov.a["leg_r"] > 0.5))
    grime = 0.38 * bump(t_leg, 1.02, 0.20) + 0.42 * smoothstep(1.55, 1.90, t_leg)
    cl.darken(cov, grime * (0.55 + 0.45 * value_noise(cov.v, 0.03, 315)), (0.55, 0.48, 0.38))
    cov = cl.reduce(cov, 13500)

    # Padded Work Collar & Heavy Front Zipper + Seam Welts
    collar_m = None
    cov_neck_runs = cl.edge_runs(cov, "neck")
    if cov_neck_runs:
        cp, cn, cw, _ = cl.path_of(cov, cov_neck_runs[0][0], True, 0.012)
        collar_m = cl.sweep(cp, cn, cw, cl.stand_profile(0.038, 0.008, 0.004), s_cov, closed=True)

    surf = Surface(cov)
    t_m, a_m, l_m = _split_coverall_groups(cov)
    o.add(t_m, "torso")
    if collar_m is not None:
        o.add(_clean_attrs(collar_m), "torso")
    o.add(a_m, "arms")
    o.add(l_m, "legs")
    # Heavy ribbed work gloves
    o.add(_make_fitted_gloves(fig, s_och, s_gun), "arms")
    o.cover(np.maximum(fig.arm_beyond(1.86, "l"), fig.arm_beyond(1.86, "r")), 0.004)

    # 1. Weathered Safety-Amber Armored Shoulder Yoke Plates + Chest Bumper Rail + Twin Work-Lamps
    cz0, cz1 = fig.z["chest"] - 0.035, fig.z["neck"] - 0.004
    for side, sx in (("l", 1.0), ("r", -1.0)):
        # Heavy safety-amber shoulder guard
        o.add(
            limb_plate(
                fig, surf, "arm", side, (0.02, 0.38), (4.0, 145.0),
                standoff=0.008, thick=0.017, slot=s_amb, nu=14, nv=12,
                ridge_fn=lambda u, v: 0.008 * bump(u, 0.0, 0.65),
                chamfer=0.004,
            ),
            "arms",
        )
        # Bolted gunmetal shoulder roll-bar bracket
        o.add(
            limb_plate(
                fig, surf, "arm", side, (0.05, 0.14), (25.0, 125.0),
                standoff=0.024, thick=0.009, slot=s_gun, nu=10, nv=6,
            ),
            "arms",
        )
        # Heavy reinforced industrial knee pads (dark rubberized shell + amber side clips)
        o.add(
            limb_plate(
                fig, surf, "leg", side, (0.85, 1.18), (-55.0, 55.0),
                standoff=0.008, thick=0.018, slot=s_gun, nu=12, nv=10,
                ridge_fn=lambda u, v: 0.006 * bump(u, 0.0, 0.7),
            ),
            "legs",
        )
        o.add(
            limb_plate(
                fig, surf, "leg", side, (0.94, 1.08), (-35.0, 35.0),
                standoff=0.025, thick=0.006, slot=s_amb, nu=8, nv=6,
            ),
            "legs",
        )

    # Chest safety-amber armored lift-yoke plate + central gunmetal manifold & harness straps + twin LED work-lamps
    o.add(
        trunk_plate(
            surf, (-0.158, 0.158), (cz0, cz1), "front",
            standoff=0.009, thick=0.017, slot=s_amb, nu=16, nv=10, wrap_deg=28.0,
            trim_mask=lambda u, v: (np.abs(u) > 0.26) | (v < 0.24),
            chamfer=0.0045,
        ),
        "torso",
    )
    ch_m, _, _ = surf.ray(np.array([(0.0, -0.45, 0.5 * (cz0 + cz1) - 0.012)]), np.array([(0.0, 1.0, 0.0)]), reach=0.60)
    o.add(beveled_block(ch_m[0] + np.array((0.0, -0.028, 0.0)), np.eye(3), (0.110, 0.024, 0.095), s_gun, bevel=0.005, segments=2), "gear")
    o.add(beveled_block(ch_m[0] + np.array((0.0, -0.041, 0.014)), np.eye(3), (0.068, 0.006, 0.014), s_led, bevel=0.0012), "gear")
    for sx in (-1.0, 1.0):
        lh, _, _ = surf.ray(np.array([(sx * 0.112, -0.40, cz1 - 0.032)]), np.array([(0.0, 1.0, 0.0)]), reach=0.55)
        lp = lh[0] + np.array((0.0, -0.028, 0.0))
        o.add(beveled_block(lp, np.eye(3), (0.040, 0.024, 0.030), s_gun, bevel=0.0035), "gear")
        o.add(beveled_block(lp + np.array((0.0, -0.013, 0.0)), np.eye(3), (0.026, 0.006, 0.016), s_lamp, bevel=0.0012), "gear")
        # Heavy webbing lift harness straps down to tool belt
        s_pts = np.array([(sx * 0.088, -0.40, cz0 + 0.01), (sx * 0.088, -0.40, fig.z["belt"] + 0.01)])
        hs, fs, _ = surf.ray(s_pts, np.tile((0.0, 1.0, 0.0), (2, 1)), reach=0.55)
        if (fs >= 0).all():
            rp = _resample_spacing(hs + np.array((0.0, -0.008, 0.0)), 0.014)
            o.add(cl.sweep(rp, np.tile(FRONT, (len(rp), 1)), np.zeros((len(rp), 1)), cl.rounded_band(0.036, 0.006), s_web), "gear")

    # 2. HERO DORSAL HYDRAULIC LIFT-HARNESS (Raised clearly visible behind/above shoulders even in front 3/4 view!)
    bk_h, _, _ = surf.ray(np.array([(0.0, 0.45, fig.z["chest"] - 0.04)]), np.array([(0.0, -1.0, 0.0)]), reach=0.60)
    bp = bk_h[0] + np.array((0.0, 0.056, 0.0))
    # Main lumbar hydraulic battery housing
    o.add(beveled_block(bp + np.array((0.0, 0.020, -0.10)), np.eye(3), (0.255, 0.098, 0.150), s_amb, bevel=0.010, segments=2), "gear")
    o.add(beveled_block(bp + np.array((0.0, 0.068, -0.10)), np.eye(3), (0.145, 0.018, 0.070), s_gun, bevel=0.004), "gear")
    o.add(beveled_block(bp + np.array((0.0, 0.078, -0.095)), np.eye(3), (0.078, 0.006, 0.018), s_led, bevel=0.0012), "gear")
    # High-visibility exo-frame shoulder gantry arch rising behind shoulders!
    o.add(beveled_block(bp + np.array((0.0, 0.025, 0.255)), np.eye(3), (0.340, 0.044, 0.036), s_amb, bevel=0.006, segments=2), "gear")
    o.add(beveled_block(bp + np.array((0.0, 0.025, 0.145)), np.eye(3), (0.310, 0.052, 0.044), s_gun, bevel=0.006), "gear")
    for sx in (-1.0, 1.0):
        cyl_bot = bp + np.array((sx * 0.128, 0.024, -0.035))
        cyl_mid = bp + np.array((sx * 0.138, 0.022, 0.155))
        cyl_top = bp + np.array((sx * 0.148, 0.016, 0.295))
        o.add(sculpted_cylinder(cyl_bot, cyl_mid, 0.028, 0.026, s_gun, sides=16, rings=3), "gear")
        o.add(sculpted_cylinder(cyl_mid, cyl_top, 0.016, 0.016, s_stl, sides=16), "gear")
        o.add(beveled_block(cyl_top + np.array((0.0, -0.015, 0.008)), np.eye(3), (0.044, 0.052, 0.038), s_amb, bevel=0.005), "gear")
        arch_pts = np.array([
            cyl_top + np.array((0.0, -0.022, 0.0)),
            cyl_top + np.array((sx * 0.015, -0.090, 0.018)),
            np.array((sx * 0.132, -0.055, fig.z["neck"] + 0.042)),
            np.array((sx * 0.118, -0.125, cz1 - 0.022)),
        ])
        o.add(sculpted_hose(arch_pts, 0.0125, s_hose, corrugate=0.24, ribs_per_m=90.0, sides=10), "gear")

    # 3. Heavy Industrial Utility Belt with Wrench, Diagnostic Scanner & Tool Pouches
    belt_m, _ = cl.belt(o.wardrobe, fig.z["belt"], s_web, s_stl, width=0.054, thick=0.009, buckle=True, holes=False)
    o.add(_clean_attrs(belt_m), "gear")
    # Tool pouches
    o.add(sculpted_pouch(surf, (0.175, -0.06, fig.z["belt"] - 0.025), (0.85, -0.5, 0.0), (0.075, 0.040, 0.105), s_och, s_stl, flap_slot=s_gun), "gear")
    o.add(sculpted_pouch(surf, (-0.175, -0.06, fig.z["belt"] - 0.025), (-0.85, -0.5, 0.0), (0.075, 0.040, 0.105), s_gun, s_stl, flap_slot=s_amb), "gear")
    # Sculpted heavy open-end steel wrench tucked into right hip loop
    wh, _, _ = surf.ray(np.array([(-0.35, -0.04, fig.z["belt"] - 0.02)]), np.array([(1.0, 0.0, 0.0)]), reach=0.50)
    wp = wh[0] + np.array((-0.028, 0.0, -0.04))
    o.add(beveled_block(wp, np.eye(3), (0.012, 0.022, 0.215), s_stl, bevel=0.0025), "gear")
    o.add(beveled_block(wp + np.array((0.0, 0.0, 0.105)), np.eye(3), (0.016, 0.048, 0.036), s_stl, bevel=0.003), "gear")
    # Handheld diagnostic scanner clipped at left front hip with glowing amber readout
    sh_h, _, _ = surf.ray(np.array([(0.12, -0.35, fig.z["belt"] - 0.03)]), np.array([(0.0, 1.0, 0.0)]), reach=0.50)
    sp = sh_h[0] + np.array((0.0, -0.028, -0.015))
    o.add(beveled_block(sp, np.eye(3), (0.056, 0.028, 0.115), s_gun, bevel=0.004), "gear")
    o.add(beveled_block(sp + np.array((0.0, -0.015, 0.018)), np.eye(3), (0.038, 0.005, 0.048), s_led, bevel=0.001), "gear")

    # Reinforced Steel-Toe Work Boots with Safety-Amber Toe Bumpers
    for side in "lr":
        o.add(sculpted_scifi_boot(fig, side, s_boot, s_sole, s_gun, s_stl, style="industrial", top_t=1.68, accent_slot=s_amb), "boots")


def build_outfit_concord_civic_coat(o: ModularOutfit):
    """4. Tailored Port Meridian Concord Civic Executive Long Coat (Andor Coruscant/Meridian high-collar silhouette)."""
    fig, s = o.fig, o.slots
    sc = fig.s

    s_cream = s("civic_wool_cream")
    s_slate = s("civic_wool_slate")
    s_silk = s("civic_silk_lining")
    s_gold = s("civic_gold_clasp")
    s_leath = s("civic_dress_leather")
    s_sole = s("boot_sole_rubber")
    s_hud = s("emissive_cyan_hud")

    # 1. Slim Tailored Charcoal-Slate Trousers with Crisp Center Pleat Crease
    waist_z = fig.z["belt"] + 0.018
    t_cuts = {"waist": fig.below(waist_z), "hem_l": fig.leg_before(1.94, "l"), "hem_r": fig.leg_before(1.94, "r"), "arms": fig.not_arms()}
    trous = cl.shell(fig, t_cuts, 0.0055, s_slate, relax=2)
    o.cover(po.combine(t_cuts), 0.012)
    for side, k in (("l", 0), ("r", 1)):
        cl.widen_limb(trous, fig, "leg", side, 1.05, lambda t: lerp(0.088 * sc, 0.074 * sc, np.clip(t / 2.0, 0.0, 1.0)), t_range=(0.25, 2.0))
        cl.fold_limb(trous, fig, "leg", side, 1.02, 0.24, 0.0024, 0.034, 401 + k)
        cl.fold_limb(trous, fig, "leg", side, 1.82, 0.16, 0.0018, 0.028, 405 + k)
        # Crisp tailored front pleat ridge
        foot, _ = cl.radial(trous.v, cl.limb_axis(fig, "leg", side))
        on_f = (trous.a["leg_" + side] > 0.5) & (trous.a["front"] > 0.35) & (trous.a["leg_t_" + side] > 0.25)
        trous.v = trous.v + trous.a["n"] * (0.0038 * bump(trous.v[:, 0] - foot[:, 0], 0.0, 0.010) * on_f)[:, None]
    cl.start_colour(trous, 0.022, 408)
    cl.shade_folds(trous, 14.0)
    trous = cl.reduce(trous, 7600)
    o.add(_clean_attrs(trous), "legs")

    # 2. Inner Tailored Dark-Slate High-Neck Tunic / Waistcoat (peeking cleanly under asymmetric coat overlap!)
    in_cuts = {
        "neck": fig.below_collar(0.014),
        "hem": fig.above(fig.z["crotch"] - 0.02),
        "cuff_l": fig.arm_before(0.45, "l"),
        "cuff_r": fig.arm_before(0.45, "r"),
    }
    tunic = cl.shell(fig, in_cuts, 0.005, s_slate, relax=2)
    o.cover(po.combine(in_cuts), 0.010)
    cl.start_colour(tunic, 0.020, 410)
    tunic = cl.reduce(tunic, 3800)
    o.add(_clean_attrs(tunic), "torso")

    # 3. HERO TAILORED CREAM-AND-SLATE LAYERED LONG COAT (TWO CLEAN GEOMETRIC SHELLS — ZERO SAWTOOTH SEAMS!)
    coat_hem = fig.z["belt"] - 0.06
    c_cuts = {
        "neck": fig.below_collar(0.008),
        "hem": fig.above(coat_hem),
        "cuff_l": fig.arm_before(1.90, "l"),
        "cuff_r": fig.arm_before(1.90, "r"),
    }
    # Base tailored inner coat & sleeves in deep charcoal-indigo slate (100% seamless!)
    coat = cl.shell(fig, c_cuts, 0.0115, s_slate, relax=3)
    o.cover(po.combine(c_cuts), 0.014)
    for side, k in (("l", 0), ("r", 1)):
        cl.widen_limb(coat, fig, "arm", side, 1.09, lambda t: lerp(0.058 * sc, 0.046 * sc, np.clip(t / 2.0, 0.0, 1.0)), t_range=(0.18, 1.92))
        cl.fold_limb(coat, fig, "arm", side, 1.0, 0.22, 0.0030, 0.028, 415 + k)
    cl.hang(coat, fig, fig.z["chest"] - 0.03, flare=0.025, straight=0.88)
    cl.crumple(coat, 0.0007, 0.045, 418)
    cl.start_colour(coat, 0.022, 419)
    cl.shade_folds(coat, 16.0)
    coat = cl.reduce(coat, 11000)

    # REAL SEPARATE CLIPPED IVORY-CREAM ASYMMETRIC DOUBLE-BREASTED OUTER OVERCOAT SHELL!
    # Clipped mathematically along exact diagonal overlap -> RAZOR-SHARP Andor tailored edge!
    diag_x = lerp(-0.042 * sc, 0.052 * sc, smoothstep(coat_hem, fig.z["neck"], fig.v[:, 2]))
    asym_front_clip = np.where(fig.v[:, 1] < 0.01, fig.v[:, 0] - diag_x, 1.0)
    outer_cuts = {
        "neck": fig.below_collar(0.006),
        "hem": fig.above(coat_hem - 0.004),
        "arms": fig.not_arms(),
        "diag": asym_front_clip,
    }
    coat_outer = cl.shell(fig, outer_cuts, 0.0175, s_cream, relax=3)
    cl.hang(coat_outer, fig, fig.z["chest"] - 0.03, flare=0.030, straight=0.90)
    cl.crumple(coat_outer, 0.0006, 0.045, 422)
    cl.start_colour(coat_outer, 0.020, 423)
    cl.shade_folds(coat_outer, 15.0)
    coat_outer = cl.reduce(coat_outer, 7200)
    # Real 4 mm cloth hem edge thickness along the razor-sharp diagonal overlap!
    coat_outer = po.finish(coat_outer, depth=0.0045)
    o.add(coat_outer, "torso")

    # Crimson-burgundy silk lapel piping & raised placket welt hugging the exact diagonal seam
    diag_f = coat.v[:, 0] - lerp(-0.042 * sc, 0.052 * sc, smoothstep(coat_hem, fig.z["neck"], coat.v[:, 2]))
    on_front_trunk = (coat.a["front"] > 0.35) & (coat.a["trunk"] > 0.50)
    placket = _clean_attrs(cl.welt(coat, diag_f, s_cream, where=on_front_trunk, width=0.010, height=0.007, colour=(0.96, 0.96, 0.96)))
    silk_piping = _clean_attrs(cl.welt(coat, diag_f + 0.008, s_silk, where=on_front_trunk, width=0.0045, height=0.0065))

    # Tailored Long Coat Mid-Calf Skirt hanging cleanly from coat hem (offset +8 mm outside trousers so ZERO poke-through!)
    hem_runs = cl.edge_runs(coat, "hem")
    skirt_mesh = None
    if hem_runs:
        run, closed = hem_runs[0]
        ring_p, ring_n, ring_w, _ = cl.path_of(coat, run, closed, spacing=0.014, smooth=2)
        skirt_len = 0.56 * sc
        rows = 12
        layers = []
        n_ring = len(ring_p)
        angs = np.arctan2(ring_p[:, 0], -ring_p[:, 1])
        for r_i in range(rows + 1):
            frac = r_i / rows
            dz = -frac * skirt_len
            flare = 0.012 + 0.095 * (frac ** 1.22)
            wave = 0.008 * (frac ** 1.3) * np.sin(angs * 7.0 + 0.6) + 0.005 * (frac ** 1.4) * np.cos(angs * 11.0 - 0.4)
            out_r = unit(np.column_stack((ring_n[:, 0], ring_n[:, 1], np.zeros(n_ring))))
            pts_row = ring_p + out_r * (flare + wave)[:, None] + Z * dz
            layers.append(pts_row)
        # Build open front-slit coat skirt (slit along front asymmetric line!)
        front_idx = int(np.argmin(np.abs(angs + 0.14)))
        ordered = [(front_idx + k) % n_ring for k in range(n_ring)]
        # Leave a clean 3-segment tailored front walking gap at the hem that closes at the waist
        bm_s = bmesh.new()
        s_out = [[None] * (rows + 1) for _ in range(n_ring)]
        s_in = [[None] * (rows + 1) for _ in range(n_ring)]
        for ci, idx in enumerate(ordered):
            for r_i in range(rows + 1):
                frac = r_i / rows
                p_o = layers[r_i][idx].copy()
                # Subtle walking gap flare at the two front edges
                if ci <= 2:
                    p_o[0] -= (0.018 * frac) * (3 - ci) / 3.0
                elif ci >= n_ring - 3:
                    p_o[0] += (0.018 * frac) * (3 - (n_ring - 1 - ci)) / 3.0
                out_r = unit((ring_n[idx, 0], ring_n[idx, 1], 0.0))
                s_out[ci][r_i] = bm_s.verts.new(p_o)
                s_in[ci][r_i] = bm_s.verts.new(p_o - out_r * 0.0055)
        for ci in range(n_ring - 1):
            for r_i in range(rows):
                bm_s.faces.new((s_out[ci][r_i], s_out[ci + 1][r_i], s_out[ci + 1][r_i + 1], s_out[ci][r_i + 1]))
                bm_s.faces.new((s_in[ci][r_i], s_in[ci][r_i + 1], s_in[ci + 1][r_i + 1], s_in[ci + 1][r_i]))
        # Close bottom hem & front vertical lapel edges
        for ci in range(n_ring - 1):
            bm_s.faces.new((s_out[ci][rows], s_out[ci + 1][rows], s_in[ci + 1][rows], s_in[ci][rows]))
        for r_i in range(rows):
            bm_s.faces.new((s_in[0][r_i], s_out[0][r_i], s_out[0][r_i + 1], s_in[0][r_i + 1]))
            bm_s.faces.new((s_out[n_ring - 1][r_i], s_in[n_ring - 1][r_i], s_in[n_ring - 1][r_i + 1], s_out[n_ring - 1][r_i + 1]))
        bmesh.ops.recalc_face_normals(bm_s, faces=bm_s.faces)
        skirt_mesh = bmesh_to_mesh(bm_s, s_cream, angle=58.0)

    # 4. HERO STRUCTURED ASYMMETRICAL HIGH ARCHITECTURAL COLLAR (*Andor* Meridian Senate Signature!)
    neck_p = fig.head("neck_01")
    collar_c = np.array((0.0, neck_p[1] - 0.006, fig.z["neck"] + 0.008))
    bm_c = bmesh.new()
    nc_sides, nc_rows = 40, 7
    c_out = [[None] * (nc_rows + 1) for _ in range(nc_sides)]
    c_in = [[None] * (nc_rows + 1) for _ in range(nc_sides)]
    # Open slightly at front-left asymmetric notch
    c_angs = np.linspace(-math.pi * 0.88, math.pi * 0.96, nc_sides)
    for i, ang in enumerate(c_angs):
        # Asymmetric tall sweep: higher around back & right jawline (0.095 m), crisp diagonal taper at left front (0.042 m)
        sweep_h = 0.052 + 0.046 * smoothstep(-0.9, 0.5, math.cos(ang - 0.7))
        for j in range(nc_rows + 1):
            frac = j / nc_rows
            flare = 0.018 * (frac ** 1.35)
            rx_c = 0.076 + flare
            ry_c = 0.082 + flare
            px = collar_c[0] + rx_c * math.sin(ang)
            py = collar_c[1] + ry_c * math.cos(ang)
            pz = collar_c[2] + frac * sweep_h
            out_n = unit((math.sin(ang), math.cos(ang), 0.0))
            c_out[i][j] = bm_c.verts.new((px, py, pz))
            c_in[i][j] = bm_c.verts.new((px - out_n[0] * 0.007, py - out_n[1] * 0.007, pz))
    for i in range(nc_sides - 1):
        for j in range(nc_rows):
            bm_c.faces.new((c_out[i][j], c_out[i + 1][j], c_out[i + 1][j + 1], c_out[i][j + 1]))
            bm_c.faces.new((c_in[i][j], c_in[i][j + 1], c_in[i + 1][j + 1], c_in[i + 1][j]))
    for i in range(nc_sides - 1):
        bm_c.faces.new((c_out[i][nc_rows], c_out[i + 1][nc_rows], c_in[i + 1][nc_rows], c_in[i][nc_rows]))
    for j in range(nc_rows):
        bm_c.faces.new((c_in[0][j], c_out[0][j], c_out[0][j + 1], c_in[0][j + 1]))
        bm_c.faces.new((c_out[nc_sides - 1][j], c_in[nc_sides - 1][j], c_in[nc_sides - 1][j + 1], c_out[nc_sides - 1][j + 1]))
    bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces)
    high_collar = bmesh_to_mesh(bm_c, s_cream, angle=44.0)
    # Inner dark-crimson silk inner collar trim ring
    silk_collar = sculpted_ring_collar(collar_c + Z * 0.032, Z, 0.068, 0.074, 0.034, 0.005, s_silk, ribs=0, sides=36)

    coat_surf = Surface(coat)
    t_m, a_m = _split_top_torso_arms(coat, fig)
    o.add(t_m, "torso")
    o.add(placket, "torso")
    o.add(silk_piping, "torso")
    if skirt_mesh is not None:
        o.add(skirt_mesh, "torso")
    o.add(high_collar, "torso")
    o.add(silk_collar, "torso")
    o.add(a_m, "arms")

    # Sculpted Tailored Shoulder Cap Piping & Gold Sleeve Cuff Bars
    for side in "lr":
        w_p = fig.head("hand_" + side)
        e_p = fig.head("lowerarm_" + side)
        w_d = unit(w_p - e_p)
        o.add(sculpted_ring_collar(w_p - w_d * 0.042, w_d, 0.046, 0.042, 0.012, 0.005, s_gold, ribs=0, sides=24), "arms")

    # 5. Three Sculpted Horizontal Brushed Champagne-Gold Chest Bar Clasps + Senate Lapel Rank Pin!
    for k in range(3):
        frac = 0.25 + k * 0.28
        cz = lerp(fig.z["belt"] + 0.075, fig.z["neck"] - 0.055, frac)
        cx = lerp(-0.038 * sc, 0.042 * sc, frac)
        ch, cn_f, _ = coat_surf.ray(np.array([(cx, -0.45, cz)]), np.array([(0.0, 1.0, 0.0)]), reach=0.60)
        if cn_f[0] >= 0:
            cp = ch[0] + np.array((0.0, -0.009, 0.0))
            o.add(beveled_block(cp, np.eye(3), (0.068, 0.010, 0.011), s_gold, bevel=0.0022, segments=2), "gear")
            # Twin anchor rivets
            for dx in (-0.026, 0.026):
                o.add(beveled_block(cp + np.array((dx, -0.004, 0.0)), np.eye(3), (0.009, 0.006, 0.016), s_slate, bevel=0.0015), "gear")
    # Geometric Meridian Senate Lapel Badge (upper left chest)
    bh, bf, _ = coat_surf.ray(np.array([(0.095, -0.45, fig.z["neck"] - 0.065)]), np.array([(0.0, 1.0, 0.0)]), reach=0.60)
    if bf[0] >= 0:
        o.add(beveled_block(bh[0] + np.array((0.0, -0.008, 0.0)), np.eye(3), (0.034, 0.008, 0.022), s_gold, bevel=0.002), "gear")
        o.add(beveled_block(bh[0] + np.array((0.0, -0.012, 0.0)), np.eye(3), (0.016, 0.004, 0.008), s_hud, bevel=0.001), "gear")

    # Sleek Dark Executive Sash Belt with Champagne-Gold Bar Buckle + Slim Hip Datapad Holster
    belt_m, _ = cl.belt(o.wardrobe, fig.z["belt"] + 0.010, s_leath, s_gold, width=0.036, thick=0.006, buckle=True, holes=False)
    o.add(_clean_attrs(belt_m), "gear")
    o.add(sculpted_pouch(coat_surf, (-0.175, -0.03, fig.z["belt"] - 0.015), (-0.9, -0.3, 0.0), (0.065, 0.020, 0.112), s_leath, s_gold, flap_slot=s_slate), "gear")

    # Sleek Polished Urban Dress Boots
    for side in "lr":
        o.add(sculpted_scifi_boot(fig, side, s_leath, s_sole, s_slate, s_gold, style="dress", top_t=1.74, sole_h=0.022), "boots")


def build_outfit_frontier_spacer_jacket(o: ModularOutfit):
    """5. Rugged Frontier Trader/Smuggler Outfit (worn waxed-leather asymmetric spacer jacket, draped rust scarf, satchel, sidearm holster)."""
    fig, s = o.fig, o.slots
    sc = fig.s

    s_leath = s("frontier_waxed_leather")
    s_ldrk = s("frontier_leather_dark")
    s_canv = s("frontier_canvas_olive")
    s_scarf = s("frontier_scarf_rust")
    s_henl = s("frontier_henley")
    s_pant = s("frontier_pants_brown")
    s_brass = s("frontier_brass")
    s_gun = s("gunmetal_dark")
    s_boot = s("boot_leather")
    s_sole = s("boot_sole_rubber")

    # 1. Layered Frontier Cargo Trousers with Gusseted Thigh Pockets & Reinforced Knee Patches
    waist_z = fig.z["belt"] + 0.012
    t_cuts = {"waist": fig.below(waist_z), "hem_l": fig.leg_before(1.90, "l"), "hem_r": fig.leg_before(1.90, "r"), "arms": fig.not_arms()}
    pants = cl.shell(fig, t_cuts, 0.0080, s_pant, relax=3)
    o.cover(po.combine(t_cuts), 0.012)
    for side, k in (("l", 0), ("r", 1)):
        cl.widen_limb(pants, fig, "leg", side, 1.11, lambda t: 0.088 * sc, t_range=(0.22, 1.92))
        cl.fold_limb(pants, fig, "leg", side, 1.02, 0.28, 0.0046, 0.030, 501 + k)
        cl.fold_limb(pants, fig, "leg", side, 1.72, 0.20, 0.0038, 0.026, 505 + k)
    cl.crumple(pants, 0.0014, 0.042, 508)
    cl.start_colour(pants, 0.042, 509)
    cl.shade_folds(pants, 18.0)
    # Dust on frontier knees & cuffs (seamless trousers + REAL 3D stitched canvas knee pads — zero sawtooth!)
    t_leg = np.maximum(pants.a["leg_t_l"] * (pants.a["leg_l"] > 0.5), pants.a["leg_t_r"] * (pants.a["leg_r"] > 0.5))
    cl.darken(pants, 0.35 * bump(t_leg, 1.0, 0.22) + 0.38 * smoothstep(1.55, 1.90, t_leg), (0.68, 0.58, 0.45))
    pants = cl.reduce(pants, 8400)
    pants_surf = Surface(pants)
    o.add(_clean_attrs(pants), "legs")
    for side in "lr":
        o.add(
            limb_plate(
                fig, pants_surf, "leg", side, (0.86, 1.15), (-48.0, 48.0),
                standoff=0.004, thick=0.008, slot=s_canv, nu=12, nv=10,
                ridge_fn=lambda u, v: 0.003 * bump(u, 0.0, 0.7),
                chamfer=0.003,
            ),
            "legs",
        )

    # Gusseted cargo thigh pocket on left leg (right leg has holstered sidearm!)
    o.add(sculpted_pouch(pants_surf, (0.165, -0.02, fig.z["crotch"] - 0.14), (0.95, -0.25, 0.0), (0.105, 0.032, 0.138), s_canv, s_brass, flap_slot=s_pant), "legs")

    # 2. Inner Off-White Thermal Henley Shirt
    sh_cuts = {"neck": fig.below_collar(0.015), "hem": fig.above(fig.z["belt"] - 0.04), "cuff_l": fig.arm_before(0.45, "l"), "cuff_r": fig.arm_before(0.45, "r")}
    shirt = cl.shell(fig, sh_cuts, 0.005, s_henl, relax=2)
    o.cover(po.combine(sh_cuts), 0.010)
    cl.start_colour(shirt, 0.030, 511)
    shirt = cl.reduce(shirt, 3600)
    o.add(_clean_attrs(shirt), "torso")

    # 3. HERO OPEN-FRONT WORN WAXED-LEATHER SPACER JACKET + REAL 3D LAYERED SHOULDER YOKES & DRAPED CLOTH SCARF!
    j_hem = fig.z["belt"] - 0.055
    j_cuts = {
        "neck": fig.below_collar(0.006),
        "hem": fig.above(j_hem),
        "cuff_l": fig.arm_before(1.88, "l"),
        "cuff_r": fig.arm_before(1.88, "r"),
        "front": fig.front_gap(0.036 * sc, fig.z["belt"] + 0.05, widen=0.14),
    }
    jack = cl.shell(fig, j_cuts, 0.0135, s_leath, relax=3)
    o.cover(po.combine({k: v for k, v in j_cuts.items() if k != "front"}), 0.014)
    for side, k in (("l", 0), ("r", 1)):
        cl.widen_limb(jack, fig, "arm", side, 1.12, lambda t: 0.055 * sc, t_range=(0.18, 1.90))
        cl.fold_limb(jack, fig, "arm", side, 1.0, 0.25, 0.0044, 0.026, 515 + k)
    cl.hang(jack, fig, fig.z["chest"] - 0.02, flare=0.018, straight=0.72)
    cl.crumple(jack, 0.0014, 0.040, 518)
    cl.start_colour(jack, 0.045, 519)
    cl.shade_folds(jack, 20.0)
    jack = cl.reduce(jack, 12500)
    jack = po.finish(jack, depth=0.0045, keep=("w", "c", "arm_l", "arm_r"))

    jack_surf = Surface(jack)
    t_m, a_m = _split_top_torso_arms(jack, fig)
    o.add(t_m, "torso")
    o.add(a_m, "arms")

    # Real separate 3D beveled dark-espresso waxed-leather shoulder yokes & elbow pads (ZERO sawtooth cl.panel!)
    for side in "lr":
        o.add(
            limb_plate(
                fig, jack_surf, "arm", side, (0.02, 0.36), (-8.0, 148.0),
                standoff=0.003, thick=0.007, slot=s_ldrk, nu=14, nv=10,
                ridge_fn=lambda u, v: 0.0025 * bump(u, 0.0, 0.7),
                chamfer=0.0028,
            ),
            "arms",
        )
        o.add(
            limb_plate(
                fig, jack_surf, "arm", side, (0.85, 1.16), (40.0, 175.0),
                standoff=0.003, thick=0.006, slot=s_ldrk, nu=12, nv=8,
                chamfer=0.0025,
            ),
            "arms",
        )
    # Turned-up waxed leather jacket collar wrapping cleanly behind the neck
    neck_p = fig.head("neck_01")
    jcol_c = np.array((0.0, neck_p[1] + 0.002, fig.z["neck"] + 0.012))
    bm_jc = bmesh.new()
    jc_angs = np.linspace(math.radians(-125.0), math.radians(125.0), 28)
    jc_o, jc_i = [], []
    for ang in jc_angs:
        # Back-to-sides collar (ang=0 is back +Y!)
        ca, sa = math.cos(ang), math.sin(ang)
        h_c = 0.056 * smoothstep(2.25, 0.7, abs(ang)) + 0.016
        r_b = 0.088
        col_o, col_i = [], []
        for j in range(5):
            fr = j / 4.0
            rx_j = r_b + 0.016 * fr
            ry_j = r_b + 0.018 * fr
            p = np.array((rx_j * sa, jcol_c[1] + ry_j * ca, jcol_c[2] + fr * h_c))
            n_o = unit((sa, ca, 0.0))
            col_o.append(bm_jc.verts.new(p))
            col_i.append(bm_jc.verts.new(p - n_o * 0.006))
        jc_o.append(col_o)
        jc_i.append(col_i)
    for i in range(len(jc_angs) - 1):
        for j in range(4):
            bm_jc.faces.new((jc_o[i][j], jc_o[i + 1][j], jc_o[i + 1][j + 1], jc_o[i][j + 1]))
            bm_jc.faces.new((jc_i[i][j], jc_i[i][j + 1], jc_i[i + 1][j + 1], jc_i[i + 1][j]))
        bm_jc.faces.new((jc_o[i][4], jc_o[i + 1][4], jc_i[i + 1][4], jc_i[i][4]))
    bmesh.ops.recalc_face_normals(bm_jc, faces=bm_jc.faces)
    o.add(bmesh_to_mesh(bm_jc, s_ldrk, angle=44.0), "torso")

    # REAL SCULPTED SMOOTH DRAPED WOVEN RUST-CRIMSON CLOTH SCARF / SHEMAGH (ZERO corrugated pipe sausage!)
    sc_c = np.array((0.0, neck_p[1] - 0.014, fig.z["neck"] + 0.028))
    bm_sc = bmesh.new()
    n_u, n_v = 48, 16
    s_verts = [[None] * n_v for _ in range(n_u)]
    for i in range(n_u):
        ang = 2.0 * math.pi * i / n_u
        # Organic asymmetric cowl droop in front (-Y, ang ~ pi)
        front_w = smoothstep(-0.2, 0.9, -math.cos(ang))
        fold_r = 0.008 * math.sin(ang * 3.0 + 0.5) + 0.005 * math.cos(ang * 5.0 - 0.8)
        fold_z = -0.044 * front_w + 0.009 * math.sin(ang * 4.0)
        rx_s = 0.092 + 0.022 * front_w + fold_r
        ry_s = 0.096 + 0.026 * front_w + fold_r
        for j in range(n_v):
            phi = 2.0 * math.pi * j / n_v
            rad_th = 0.018 + 0.007 * front_w
            h_th = 0.038 + 0.018 * front_w
            crease = 0.003 * math.sin(phi * 3.0 + ang * 2.0)
            dr = (rad_th + crease) * math.cos(phi)
            dz = h_th * math.sin(phi) + fold_z
            px = sc_c[0] + (rx_s + dr) * math.sin(ang)
            py = sc_c[1] + (ry_s + dr) * math.cos(ang)
            pz = sc_c[2] + dz
            s_verts[i][j] = bm_sc.verts.new((px, py, pz))
    for i in range(n_u):
        i2 = (i + 1) % n_u
        for j in range(n_v):
            j2 = (j + 1) % n_v
            bm_sc.faces.new((s_verts[i][j], s_verts[i2][j], s_verts[i2][j2], s_verts[i][j2]))
    bmesh.ops.recalc_face_normals(bm_sc, faces=bm_sc.faces)
    o.add(bmesh_to_mesh(bm_sc, s_scarf, angle=68.0), "torso")

    # 4. Cross-Body Leather Bandolier / Satchel Strap riding cleanly OVER both jacket & henley + Brass Buckle + Hip Satchel!
    front_surf = Surface(join([_clean_attrs(jack.copy()), _clean_attrs(shirt.copy())]))
    strap_raw = []
    for k in range(48):
        t = k / 47.0
        ang = t * 2.0 * math.pi
        sx_p = 0.165 * math.cos(ang)
        sz_p = lerp(fig.z["belt"] - 0.015, fig.z["neck"] + 0.012, 0.5 + 0.5 * math.cos(ang))
        sy_p = -0.38 if math.sin(ang) >= 0 else 0.38
        d_ray = unit((-sx_p * 0.28, -math.copysign(1.0, sy_p), 0.0))
        o_ray = np.array((sx_p, sy_p, sz_p))
        hs, fs, _ = front_surf.ray(np.array([o_ray]), np.array([d_ray]), reach=0.60)
        if fs[0] >= 0:
            strap_raw.append(hs[0] - d_ray * 0.015)
    if len(strap_raw) >= 16:
        sp = smooth_path(np.array(strap_raw), 2, True)
        sn = unit(sp - np.array((0.0, 0.0, 0.5 * (fig.z["belt"] + fig.z["neck"]))))
        o.add(cl.sweep(sp, sn, np.zeros((len(sp), 1)), cl.rounded_band(0.044, 0.008), s_ldrk, closed=True), "gear")
        bh, bf, _ = front_surf.ray(np.array([(0.052, -0.42, fig.z["chest"] + 0.01)]), np.array([(0.0, 1.0, 0.0)]), reach=0.60)
        if bf[0] >= 0:
            o.add(beveled_block(bh[0] + np.array((0.0, -0.022, 0.0)), np.eye(3), (0.048, 0.014, 0.056), s_brass, bevel=0.003), "gear")
        o.add(sculpted_pouch(front_surf, (-0.125, -0.10, fig.z["belt"] + 0.055), (-0.55, -0.82, 0.0), (0.115, 0.046, 0.135), s_ldrk, s_brass, flap_slot=s_leath), "gear")

    # Heavy Worn Leather Utility Belt + Brass Buckle + Pouches + Right-Thigh Holstered Sidearm
    belt_m, _ = cl.belt(o.wardrobe, fig.z["belt"], s_ldrk, s_brass, width=0.048, thick=0.008, buckle=True, holes=True)
    o.add(_clean_attrs(belt_m), "gear")
    o.add(sculpted_pouch(pants_surf, (0.175, -0.05, fig.z["belt"] - 0.025), (0.85, -0.45, 0.0), (0.072, 0.036, 0.088), s_ldrk, s_brass, flap_slot=s_leath), "gear")
    o.add(sculpted_sidearm_holster(fig, pants_surf, "r", s_ldrk, s_gun, s_leath), "gear")

    # Scuffed Multi-Strap Frontier Boots
    for side in "lr":
        o.add(sculpted_scifi_boot(fig, side, s_ldrk, s_sole, s_leath, s_brass, style="frontier", top_t=1.68), "boots")


def build_outfit_dockworker_vest_rig(o: ModularOutfit):
    """6. Starport Handler & Mechanic Outfit (padded charcoal/amber utility vest with harness D-rings over ribbed thermal tunic, glowing wrist manifest tablet, mag-boots)."""
    fig, s = o.fig, o.slots
    sc = fig.s

    s_vest = s("dock_vest_charcoal")
    s_amb = s("dock_vest_amber")
    s_tunic = s("dock_tunic_ribbed")
    s_cargo = s("dock_cargo_slate")
    s_ti = s("titanium_brushed")
    s_gun = s("gunmetal_dark")
    s_web = s("webbing_dark")
    s_hud = s("emissive_cyan_hud")
    s_strobe = s("emissive_amber_hud")
    s_boot = s("boot_leather")
    s_sole = s("boot_sole_rubber")

    # 1. Reinforced Starport Cargo Pants with Double Thigh Pockets & Knee Pads
    waist_z = fig.z["belt"] + 0.012
    t_cuts = {"waist": fig.below(waist_z), "hem_l": fig.leg_before(1.90, "l"), "hem_r": fig.leg_before(1.90, "r"), "arms": fig.not_arms()}
    pants = cl.shell(fig, t_cuts, 0.0075, s_cargo, relax=3)
    o.cover(po.combine(t_cuts), 0.012)
    for side, k in (("l", 0), ("r", 1)):
        cl.widen_limb(pants, fig, "leg", side, 1.10, lambda t: 0.086 * sc, t_range=(0.22, 1.92))
        cl.fold_limb(pants, fig, "leg", side, 1.02, 0.28, 0.0044, 0.030, 601 + k)
        cl.fold_limb(pants, fig, "leg", side, 1.72, 0.18, 0.0036, 0.026, 605 + k)
    cl.crumple(pants, 0.0013, 0.040, 608)
    cl.start_colour(pants, 0.038, 609)
    cl.shade_folds(pants, 18.0)
    pants = cl.reduce(pants, 8200)
    pants_surf = Surface(pants)
    o.add(_clean_attrs(pants), "legs")

    # Reinforced cargo thigh pockets & protective knee pads on both legs
    for side, sx in (("l", 1.0), ("r", -1.0)):
        o.add(sculpted_pouch(pants_surf, (sx * 0.165, -0.02, fig.z["crotch"] - 0.13), (sx * 0.94, -0.28, 0.0), (0.098, 0.030, 0.130), s_vest, s_ti, flap_slot=s_cargo), "legs")
        o.add(
            limb_plate(
                fig, pants_surf, "leg", side, (0.86, 1.15), (-50.0, 50.0),
                standoff=0.007, thick=0.014, slot=s_gun, nu=12, nv=10,
                ridge_fn=lambda u, v: 0.005 * bump(u, 0.0, 0.65),
            ),
            "legs",
        )

    # 2. Ribbed Thermal Work Tunic (sleeves rolled neatly to mid-forearm so glowing wrist manifest tablet pops cleanly!)
    tu_cuts = {
        "neck": fig.below_collar(0.012),
        "hem": fig.above(fig.z["belt"] - 0.045),
        "cuff_l": fig.arm_before(1.48, "l"),
        "cuff_r": fig.arm_before(1.48, "r"),
    }
    tunic = cl.shell(fig, tu_cuts, 0.0060, s_tunic, relax=2)
    o.cover(po.combine(tu_cuts), 0.011)
    for side, k in (("l", 0), ("r", 1)):
        cl.widen_limb(tunic, fig, "arm", side, 1.06, lambda t: 0.049 * sc, t_range=(0.20, 1.48))
        # Subtle ribbed thermal sleeve corrugation
        cl.fold_limb(tunic, fig, "arm", side, 0.65, 0.45, 0.0022, 0.016, 612 + k)
    cl.start_colour(tunic, 0.030, 615)
    cl.shade_folds(tunic, 15.0)
    tunic = cl.reduce(tunic, 7200)
    # Rolled sleeve cuffs at mid-forearm
    cuff_parts = []
    for side in "lr":
        e_p = fig.head("lowerarm_" + side)
        w_p = fig.head("hand_" + side)
        c_pos = lerp(e_p, w_p, 0.45)
        c_dir = unit(w_p - e_p)
        cuff_parts.append(sculpted_ring_collar(c_pos, c_dir, 0.049, 0.046, 0.026, 0.010, s_tunic, ribs=2, sides=24))
    t_tunic, a_tunic = _split_top_torso_arms(tunic, fig)
    o.add(t_tunic, "torso")
    o.add(a_tunic, "arms")
    for cm in cuff_parts:
        o.add(cm, "arms")

    # 3. HERO PADDED CHARCOAL & HIGH-VIS AMBER UTILITY VEST (Quilted Baffles + Heavy Center Zip + Harness D-Rings!)
    v_cuts = {
        "neck": fig.below_collar(0.004),
        "hem": fig.above(fig.z["belt"] - 0.015),
        "arms": fig.not_arms(),
    }
    vest = cl.shell(fig, v_cuts, 0.0165, s_vest, relax=3)
    cl.hang(vest, fig, fig.z["chest"] - 0.02, flare=0.010, straight=0.65)
    # Quilted horizontal baffled padding ridges across vest torso (seamless — high-vis amber mounted as crisp 3D panels!)
    cl.fold_field(vest, vest.v[:, 2] * 38.0, (vest.a["trunk"] > 0.55).astype(float), 0.0040, seed=620, warp=0.15)
    cl.start_colour(vest, 0.036, 621)
    cl.shade_folds(vest, 22.0)
    vest = cl.reduce(vest, 7400)
    vest_surf = Surface(vest)

    # Raised 3D High-Vis Safety-Amber Padded Ballistic Shoulder/Chest Yoke Panels (clean geometric edges!)
    for side_str in ("front", "back"):
        o.add(
            trunk_plate(
                vest_surf, (-0.148, 0.148), (fig.z["chest"] + 0.018, fig.z["neck"] - 0.008), side_str,
                standoff=0.004, thick=0.010, slot=s_amb, nu=16, nv=8, wrap_deg=26.0,
                trim_mask=lambda u, v: (np.abs(u) > 0.14) if side_str == "front" else np.ones_like(u, dtype=bool),
                chamfer=0.0035,
            ),
            "torso",
        )

    # Thick ribbed stand collar on utility vest + heavy center front zip line
    vest_neck_runs = cl.edge_runs(vest, "neck")
    if vest_neck_runs:
        vp, vn, vw, _ = cl.path_of(vest, vest_neck_runs[0][0], True, 0.012)
        vcol = cl.sweep(vp, vn, vw, cl.stand_profile(0.044, 0.009, 0.005), s_vest, closed=True)
        o.add(_clean_attrs(vcol), "torso")
    zip_w = _clean_attrs(cl.welt(vest, vest.v[:, 0], s_gun, where=(vest.a["front"] > 0.45) & (vest.a["trunk"] > 0.5), width=0.009, height=0.0045))
    o.add(_clean_attrs(vest), "torso")
    o.add(zip_w, "torso")

    # Twin Prominent Brushed-Titanium Shoulder Harness D-Rings + Load-Bearing Webbing Straps + Chest Strobe & Radio Mic!
    for sx in (-1.0, 1.0):
        # Vertical harness webbing strap over vest front
        s_pts = np.array([
            (sx * 0.095, -0.40, fig.z["neck"] - 0.025),
            (sx * 0.092, -0.40, fig.z["chest"] - 0.02),
            (sx * 0.092, -0.40, fig.z["belt"] + 0.02),
        ])
        hs, fs, _ = vest_surf.ray(s_pts, np.tile((0.0, 1.0, 0.0), (3, 1)), reach=0.55)
        ok = fs >= 0
        if ok.sum() >= 2:
            rp = _resample_spacing(hs[ok] + np.array((0.0, -0.008, 0.0)), 0.014)
            o.add(cl.sweep(rp, np.tile(FRONT, (len(rp), 1)), np.zeros((len(rp), 1)), cl.rounded_band(0.036, 0.006), s_web), "gear")
        # Prominent brushed-titanium harness D-ring mounted on upper chest strap!
        dh, df, _ = vest_surf.ray(np.array([(sx * 0.095, -0.40, fig.z["chest"] + 0.050)]), np.array([(0.0, 1.0, 0.0)]), reach=0.55)
        if df[0] >= 0:
            o.add(sculpted_d_ring(dh[0] + np.array((0.0, -0.016, 0.0)), FRONT, Z, 0.022, s_ti, s_web), "gear")
        # Lower vest cargo pockets
        o.add(sculpted_pouch(vest_surf, (sx * 0.112, -0.14, fig.z["belt"] + 0.068), (sx * 0.35, -0.92, 0.0), (0.088, 0.032, 0.098), s_vest, s_ti, flap_slot=s_amb), "gear")

    # Left Shoulder Safety Strobe Beacon & Right Shoulder Radio Hand-Mic
    sh_l, fl, _ = vest_surf.ray(np.array([(0.135, -0.40, fig.z["neck"] - 0.018)]), np.array([(0.0, 1.0, 0.0)]), reach=0.55)
    if fl[0] >= 0:
        sp_l = sh_l[0] + np.array((0.0, -0.018, 0.0))
        o.add(beveled_block(sp_l, np.eye(3), (0.036, 0.020, 0.044), s_gun, bevel=0.003), "gear")
        o.add(beveled_block(sp_l + np.array((0.0, -0.011, 0.006)), np.eye(3), (0.024, 0.006, 0.018), s_strobe, bevel=0.0012), "gear")
    sh_r, fr, _ = vest_surf.ray(np.array([(-0.130, -0.40, fig.z["neck"] - 0.026)]), np.array([(0.0, 1.0, 0.0)]), reach=0.55)
    if fr[0] >= 0:
        sp_r = sh_r[0] + np.array((0.0, -0.020, 0.0))
        o.add(beveled_block(sp_r, np.eye(3), (0.042, 0.024, 0.058), s_gun, bevel=0.004), "gear")
        o.add(beveled_block(sp_r + np.array((0.0, -0.013, 0.010)), np.eye(3), (0.026, 0.005, 0.020), s_ti, bevel=0.0012), "gear")

    # 4. HERO GLOWING WRIST-MOUNTED CARGO MANIFEST TABLET (Left Forearm!)
    body_surf = fig.surface()
    o.add(
        sculpted_tablet_on_limb(
            fig, body_surf, "arm", "l", 1.66, (0.35, -0.82, 0.45),
            (0.082, 0.018, 0.128), s_gun, s_hud, s_web, s_ti,
        ),
        "gear",
    )

    # Heavy Utility Belt + Mag-Clamp Hooks
    belt_m, _ = cl.belt(o.wardrobe, fig.z["belt"], s_web, s_ti, width=0.050, thick=0.0085, buckle=True, holes=False)
    o.add(_clean_attrs(belt_m), "gear")
    for sx in (-1.0, 1.0):
        o.add(sculpted_d_ring(np.array((sx * 0.175, -0.04, fig.z["belt"] - 0.025)), (sx, -0.2, 0.0), Z, 0.020, s_ti, s_web), "gear")

    # Heavy Magnetic-Lock Starport Work Boots with Safety-Amber Toe Bumpers
    for side in "lr":
        o.add(sculpted_scifi_boot(fig, side, s_boot, s_sole, s_gun, s_ti, style="dockworker", top_t=1.68, accent_slot=s_amb), "boots")


# ---------------------------------------------------------------------------
# 6 Distinct Sculpted Realistic Stand-In Human Figures (Showcase Only!)
# ---------------------------------------------------------------------------

SHOWCASE_PROFILES: dict[str, dict[str, Any]] = {
    "concord_flightsuit_pilot": {
        "title": "Concord Flightsuit Pilot",
        "glb": "outfit_concord_flightsuit_pilot.glb",
        "builder": build_outfit_concord_flightsuit_pilot,
        "roles": ["pilot", "flight_controller", "shuttle_captain", "recon_scout", "medbay_medic"],
        "faction_theme": "concord_aerospace",
        "helmet_mode": "optional_open_visor",
        "standin": {
            "sex": "female", "sole": 0.024,
            "face": {"mix": 0.08, "cheekbones": 0.45, "jaw_wide": 0.1, "nose_bridge": 0.25, "eye_open": 0.18, "lips_full": 0.15},
            "skin": {"age": 0.18, "flush_amount": 0.40, "lips": (0.78, 0.50, 0.50), "lip_amount": 0.72},
            "skin_base": (0.64, 0.42, 0.30),
            "iris": (0.14, 0.34, 0.44),
            "brows": {"brow_thick": 0.92, "brow_arch": 1.0},
            "hair": {"style": "bun", "front": 0.96, "temples": 0.1, "sideburn": 0.15,
                     "thickness": {"top": 0.007, "front": 0.008, "side": 0.005, "back": 0.007, "nape": 0.004, "edge": 0.0018},
                     "flow": ("meridian", (0.0, 0.85, 0.35)), "spacing": 0.0065, "depth": 0.0014, "bun_size": 0.032, "bun_dir": (0.0, 0.88, 0.20)},
            "hair_base": (0.055, 0.035, 0.024),
            "hide_hair_under_helmet": True,
        },
    },
    "arden_marine_armor": {
        "title": "Arden Marine Armor",
        "glb": "outfit_arden_marine_armor.glb",
        "builder": build_outfit_arden_marine_armor,
        "roles": ["guard", "officer", "marine_trooper", "citadel_commander", "raider"],
        "faction_theme": "arden_defense",
        "helmet_mode": "full_tactical_visor",
        "standin": {
            "sex": "male", "sole": 0.026,
            "face": {"jaw_wide": 0.45, "chin_fwd": 0.35, "brow_ridge": 0.40},
            "skin": {"age": 0.35, "stubble": 0.80, "stubble_colour": (0.48, 0.46, 0.48), "flush_amount": 0.30, "lips": (0.76, 0.54, 0.52), "lip_amount": 0.6},
            "skin_base": (0.44, 0.27, 0.18),
            "iris": (0.16, 0.20, 0.22),
            "brows": {"brow_thick": 1.15, "brow_arch": 0.7},
            "hair": {"style": "none"},
            "hair_base": (0.04, 0.03, 0.025),
            "hide_head_under_helmet": True,
        },
    },
    "industrial_rig_jumpsuit": {
        "title": "Industrial Rig Engineer",
        "glb": "outfit_industrial_rig_jumpsuit.glb",
        "builder": build_outfit_industrial_rig_jumpsuit,
        "roles": ["engineer", "miner_foreman", "refinery_tech", "surveyor"],
        "faction_theme": "mining_consortium",
        "helmet_mode": "none",
        "standin": {
            "sex": "male", "sole": 0.026,
            "face": {"jaw_wide": 0.55, "chin_fwd": 0.30, "nose_wide": 0.45, "brow_ridge": 0.45, "cheeks_full": 0.35},
            "skin": {"age": 0.55, "flush_amount": 0.50, "lips": (0.76, 0.52, 0.50), "lip_amount": 0.65},
            "skin_base": (0.68, 0.44, 0.34),
            "iris": (0.22, 0.26, 0.18),
            "brows": {"brow_thick": 1.25, "brow_arch": 0.75},
            "hair": {"style": "swept", "front": 1.15, "temples": 0.35, "sideburn": 0.70,
                     "thickness": {"top": 0.013, "front": 0.016, "side": 0.008, "back": 0.011, "nape": 0.005, "edge": 0.002},
                     "flow": ("parallel", (1.0, 0.0, 0.0)), "part": 0.024, "spacing": 0.009, "depth": 0.0024, "wave": 0.004, "grey": 0.35, "dark": (0.14, 0.11, 0.09), "budget": 4800},
            "beard": {"beard_length": 0.62, "grey": 0.35, "dark": (0.14, 0.11, 0.09), "budget": 3800},
            "hair_base": (0.18, 0.14, 0.11),
        },
    },
    "concord_civic_coat": {
        "title": "Meridian Concord Civic Coat",
        "glb": "outfit_concord_civic_coat.glb",
        "builder": build_outfit_concord_civic_coat,
        "roles": ["merchant", "senate_aide", "meridian_citizen_a", "meridian_citizen_b"],
        "faction_theme": "meridian_civic",
        "helmet_mode": "none",
        "standin": {
            "sex": "female", "sole": 0.022,
            "face": {"mix": 0.05, "cheekbones": 0.65, "jaw_wide": -0.25, "nose_bridge": 0.35, "eye_open": 0.16, "lips_full": 0.25, "chin_long": 0.15},
            "skin": {"age": 0.22, "flush_amount": 0.30, "lips": (0.72, 0.42, 0.44), "lip_amount": 0.82},
            "skin_base": (0.74, 0.54, 0.44),
            "iris": (0.16, 0.26, 0.36),
            "brows": {"brow_thick": 0.82, "brow_arch": 1.15},
            "hair": {"style": "bun", "front": 0.96, "temples": 0.0, "sideburn": 0.12,
                     "thickness": {"top": 0.008, "front": 0.010, "side": 0.006, "back": 0.008, "nape": 0.004, "edge": 0.0018},
                     "flow": ("meridian", (0.0, 0.78, 0.48)), "spacing": 0.0062, "depth": 0.0016, "bun_size": 0.042, "bun_dir": (0.0, 0.78, 0.48)},
            "hair_base": (0.038, 0.026, 0.022),
        },
    },
    "frontier_spacer_jacket": {
        "title": "Frontier Spacer Jacket",
        "glb": "outfit_frontier_spacer_jacket.glb",
        "builder": build_outfit_frontier_spacer_jacket,
        "roles": ["trader", "colonist", "bartender", "traveller", "smuggler"],
        "faction_theme": "free_merchants",
        "helmet_mode": "none",
        "standin": {
            "sex": "male", "sole": 0.024,
            "face": {"mix": 0.06, "jaw_wide": 0.28, "chin_fwd": 0.25, "cheekbones": 0.42, "nose_bridge": 0.38, "brow_ridge": 0.24, "eye_open": 0.05},
            "skin": {"age": 0.38, "stubble": 0.90, "stubble_colour": (0.48, 0.45, 0.44), "flush_amount": 0.38, "lips": (0.78, 0.54, 0.52), "lip_amount": 0.65},
            "skin_base": (0.50, 0.31, 0.21),
            "iris": (0.14, 0.09, 0.04),
            "brows": {"brow_thick": 1.08, "brow_arch": 0.85},
            "hair": {"style": "swept", "front": 0.98, "temples": 0.45, "sideburn": 0.55,
                     "thickness": {"top": 0.018, "front": 0.024, "side": 0.009, "back": 0.012, "nape": 0.006, "edge": 0.002},
                     "flow": ("parallel", (1.0, 0.0, 0.0)), "part": 0.028, "spacing": 0.0085, "depth": 0.0028, "wave": 0.005, "tousle": 0.16, "budget": 5200},
            "hair_base": (0.065, 0.042, 0.026),
        },
    },
    "dockworker_vest_rig": {
        "title": "Dockworker Vest Rig",
        "glb": "outfit_dockworker_vest_rig.glb",
        "builder": build_outfit_dockworker_vest_rig,
        "roles": ["dock_master", "cargo_loader", "mechanic"],
        "faction_theme": "starport_authority",
        "helmet_mode": "none",
        "standin": {
            "sex": "female", "sole": 0.026,
            "face": {"mix": 0.10, "head_wide": 0.45, "jaw_wide": 0.35, "cheekbones": 0.65, "nose_wide": 0.60, "lips_full": 0.45, "eye_open": 0.10},
            "skin": {"age": 0.40, "flush_amount": 0.22, "lips": (0.72, 0.48, 0.50), "lip_amount": 0.75},
            "skin_base": (0.34, 0.18, 0.11),
            "iris": (0.11, 0.06, 0.03),
            "brows": {"brow_thick": 0.95, "brow_arch": 0.95},
            "hair": {"style": "braid", "front": 0.92, "temples": 0.0, "sideburn": 0.18,
                     "thickness": {"top": 0.008, "front": 0.010, "side": 0.006, "back": 0.008, "nape": 0.005, "edge": 0.0018},
                     "flow": ("meridian", (0.0, 0.92, -0.38)), "spacing": 0.008, "depth": 0.0018, "braid_lumps": 10},
            "hair_base": (0.026, 0.022, 0.022),
        },
    },
}

ARCHETYPE_ORDER = list(SHOWCASE_PROFILES.keys())


# ---------------------------------------------------------------------------
# Blender Mesh Creation (with Clean Box UVs + Paint Vertex Colors + Smooth Shading)
# ---------------------------------------------------------------------------

def _box_project_uvs(mesh_data: bpy.types.Mesh, scale: float = 2.2):
    """Generates distortion-free box-projected UVs (1 UV unit = ~0.45 m) for UE 5.8 glTF import."""
    uv_layer = mesh_data.uv_layers.new(name="UVMap")
    uvs = uv_layer.data
    verts = mesh_data.vertices
    for poly in mesh_data.polygons:
        nx, ny, nz = abs(poly.normal.x), abs(poly.normal.y), abs(poly.normal.z)
        for li in poly.loop_indices:
            co = verts[mesh_data.loops[li].vertex_index].co
            if nz >= nx and nz >= ny:
                u, v = co.x * scale, co.y * scale
            elif nx >= ny:
                u, v = co.y * scale, co.z * scale
            else:
                u, v = co.x * scale, co.z * scale
            uvs[li].uv = (u, v)


def _create_blender_object(name: str, mesh: Mesh, slots: SlotRegistry, parent_obj=None) -> bpy.types.Object:
    data = bpy.data.meshes.new(name)
    data.from_pydata(mesh.v.tolist(), [], mesh.f.tolist())
    data.polygons.foreach_set("use_smooth", [True] * len(data.polygons))

    # Material slots
    used_slots = sorted(set(int(x) for x in mesh.slot))
    remap = {}
    for local_i, global_i in enumerate(used_slots):
        remap[global_i] = local_i
        slot_name = slots.names[global_i]
        extra = slots.extra_specs.get(slot_name)
        mat = cpbr.build_export_material(slot_name, extra_spec=extra)
        data.materials.append(mat)
    mapped_slots = [remap[int(s_i)] for s_i in mesh.slot]
    data.polygons.foreach_set("material_index", mapped_slots)

    # Vertex Color layer "Paint" on CORNER domain (glTF COLOR_0)
    _ensure_color(mesh)
    col_attr = data.color_attributes.new(name="Paint", type="BYTE_COLOR", domain="CORNER")
    c_arr = np.clip(mesh.a["c"], 0.0, 1.0)
    # Encode sRGB for glTF BYTE_COLOR
    srgb = np.where(c_arr <= 0.0031308, c_arr * 12.92, 1.055 * np.power(np.maximum(c_arr, 1e-6), 1.0 / 2.4) - 0.055)
    loop_verts = np.empty(len(data.loops), dtype=np.int32)
    data.loops.foreach_get("vertex_index", loop_verts)
    rgba = np.ones((len(loop_verts), 4), dtype=np.float32)
    rgba[:, :3] = srgb[loop_verts]
    col_attr.data.foreach_set("color", rgba.ravel())

    _box_project_uvs(data, scale=2.2)
    data.update()

    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    if parent_obj is not None:
        obj.parent = parent_obj

    # Clean edge split / weighted sharp shading for crisp armor bevels without faceted cloth
    if mesh.angle < 52.0:
        mod = obj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
        mod.split_angle = math.radians(mesh.angle)
        mod.use_edge_angle = True
    return obj


def _export_objects_glb(objects: list[bpy.types.Object], out_path: Path):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(out_path),
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_normals=True,
        export_texcoords=True,
        export_vertex_color="ACTIVE",
        export_materials="EXPORT",
    )


def _clear_scene():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for m in list(bpy.data.meshes):
        if m.users == 0:
            bpy.data.meshes.remove(m)
    for mat in list(bpy.data.materials):
        if mat.users == 0:
            bpy.data.materials.remove(mat)


# ---------------------------------------------------------------------------
# Stand-In Realistic Human Head/Neck/Hands/Hair Builder (Showcase Only)
# ---------------------------------------------------------------------------

def build_standin_body(fig: Figure, hidden: np.ndarray, profile: dict[str, Any]) -> tuple[list[Mesh], SlotRegistry, dict[str, Any]]:
    st = profile["standin"]
    skin_base = st["skin_base"]
    hair_base = st["hair_base"]
    extra_specs = {
        "standin_skin": {"kind": "skin", "base": skin_base, "rough": 0.48, "metal": 0.0},
        "standin_eyes": {"kind": "eye", "base": (0.86, 0.85, 0.83), "rough": 0.04, "metal": 0.0},
        "standin_brows": {"kind": "hair", "base": (hair_base[0] * 0.75, hair_base[1] * 0.75, hair_base[2] * 0.75), "rough": 0.48, "metal": 0.0},
        "standin_hair": {"kind": "hair", "base": hair_base, "rough": 0.40, "metal": 0.0},
    }
    slots = SlotRegistry(extra_specs)
    parts: list[Mesh] = []
    hid = hidden.copy()

    # Hide full head if marine helmet completely encloses it (avoids any cheek/ear poke-through!)
    if st.get("hide_head_under_helmet"):
        hid |= fig.topo.of("head", "jaw", "ear_l", "ear_r", "socket_l", "socket_r", "mouth_up", "mouth_low")

    gaze = np.array((0.0, -1.0, 0.0))
    radius, lid_drop = head_.fit_lids(fig, gaze, 7.0, 1.5)
    fig.n = fig.mesh.normals()
    fig.mesh.a["n"] = fig.n
    fig.lash_line = head_.lash_line(fig)

    hair_spec = st.get("hair", {"style": "none"})
    if hair_spec.get("style", "none") != "none" and not st.get("hide_head_under_helmet") and not st.get("hide_hair_under_helmet"):
        hs = slots("standin_hair")
        parts.append(_clean_attrs(hair_.hair_shell(fig, hair_spec, hs, hair_spec.get("budget", 4800))))
        hid |= hair_.hairline_field(fig, hair_spec) > 0.007
        if hair_spec["style"] == "bun":
            parts.append(_clean_attrs(hair_.bun(fig, hair_spec, hs)))
        elif hair_spec["style"] == "braid":
            parts.append(_clean_attrs(hair_.braid(fig, hair_spec, hs)))

    if st.get("beard") and not st.get("hide_head_under_helmet"):
        bmask = paint_.beard_mask(fig)
        parts.append(_clean_attrs(hair_.beard(fig, st["beard"], slots("standin_hair"), bmask, st["beard"].get("budget", 3800))))
        hid |= bmask > 0.93

    brow_spec = st.get("brows", {})
    brow_field = head_.brow_field(fig, brow_spec)
    paint_spec = {"skin": st["skin"], "iris": st["iris"], "brows": brow_spec}
    colours = paint_.paint_skin(fig, paint_spec, brow_field)
    skin_slot = slots("standin_skin")
    skin_m = head_.head_skin(fig, hid, lid_drop, skin_slot, skin_slot, colours, body_triangles=2200)
    parts.insert(0, _clean_attrs(skin_m))

    if not st.get("hide_head_under_helmet"):
        eye_slot = slots("standin_eyes")
        brow_slot = slots("standin_brows")
        for side_i, sign in ((0, 1.0), (1, -1.0)):
            parts.append(_clean_attrs(head_.eyeball(fig.eyes[side_i], radius, gaze, st["iris"], eye_slot, sign)))
        parts.append(_clean_attrs(head_.lashes(fig, brow_slot)))
        parts.append(_clean_attrs(head_.brows(fig, brow_field, brow_slot)))

    return parts, slots, extra_specs


# ---------------------------------------------------------------------------
# Main Build Pipeline
# ---------------------------------------------------------------------------

def build_all(out_dir: Path, only: list[str] | None = None):
    t0 = time.time()
    out_dir.mkdir(parents=True, exist_ok=True)
    cache_dir = out_dir / "_cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    standin_dir = out_dir / "showcase_bodies"
    standin_dir.mkdir(parents=True, exist_ok=True)

    print(f"[wardrobe_kit] Loading Blender Studio CC0 human anatomy + UE5 SK_Mannequin A-pose...")
    _clear_scene()
    bundle = people_base.load_bundle(str(BUNDLE), str(cache_dir))
    manny = people_base.Mannequin(str(MANNEQUIN))
    topo = fit_.Topology(bundle["quads"], bundle["sets"])
    w_tree = fit_.WeightSource(manny)
    # Clear mannequin armature from scene after reading its rest pose
    _clear_scene()

    targets = [a for a in ARCHETYPE_ORDER if (not only or a in only)]
    manifest: dict[str, Any] = {
        "kit": "SpaceGame_HardSciFi_Character_Wardrobe_V1",
        "version": "1.0",
        "reference_skeleton": "/Game/Characters/Mannequins/Meshes/SK_Mannequin",
        "reference_pose": "UE5_SK_Mannequin_A_Pose",
        "reference_height_cm": round(REF_HEIGHT_M * 100.0, 1),
        "coordinate_convention": "Blender GLB (+Y up in glTF, Z-up in Blender with soles on Z=0.000 m, facing -Y; UE5 = (x, -y, z) * 100 cm)",
        "outfits": {},
    }

    for archetype in targets:
        t_start = time.time()
        profile = SHOWCASE_PROFILES[archetype]
        st = profile["standin"]
        sex = st["sex"]
        other = "female" if sex == "male" else "male"

        # Fit realistic anatomical body onto exact 176.0 cm UE5 SK_Mannequin A-pose!
        src = morph_body(topo, bundle[sex], st.get("body"))
        src, eyes = morph_face(topo, src, bundle["eyes"][sex], st.get("face", {}), bundle[other], bundle["eyes"][other], log=lambda _: None)
        posed, skeleton, eyes, info = fit_.fit(
            topo, src, eyes, manny, REF_HEIGHT_M, sole=st.get("sole", 0.024),
            shoulders=1.0, hips=1.0, head_scale=1.0, build=None, log=lambda _: None, shoulder_fit=0.85,
        )
        weights = fit_.skin_weights(topo, posed, skeleton, w_tree, info)
        fig = Figure(topo, posed, weights, skeleton, eyes, info, st)

        slots = SlotRegistry()
        outfit = ModularOutfit(fig, slots, archetype)
        profile["builder"](outfit)

        # Build modular Blender objects & ground boot soles cleanly at Z = 0.000 m
        _clear_scene()
        root = bpy.data.objects.new(archetype, None)
        bpy.context.scene.collection.objects.link(root)

        export_objs = [root]
        group_stats: dict[str, dict[str, Any]] = {}
        all_min = np.array([1e9, 1e9, 1e9])
        all_max = np.array([-1e9, -1e9, -1e9])
        total_tris = 0

        # Compute sole Z offset from boots so soles rest dead-flush on Z = 0.000 m
        z_shift = 0.0
        if outfit.groups["boots"]:
            boot_min_z = min(float(m.v[:, 2].min()) for m in outfit.groups["boots"])
            z_shift = -boot_min_z

        for grp in ModularOutfit.GROUPS:
            meshes = outfit.groups[grp]
            if not meshes:
                continue
            cleaned = [_clean_attrs(m) for m in meshes]
            merged = join(cleaned)
            if abs(z_shift) > 1e-6:
                merged.v = merged.v + np.array((0.0, 0.0, z_shift))
            obj = _create_blender_object(grp, merged, slots, parent_obj=root)
            export_objs.append(obj)
            n_tris = int(len(merged.f))
            total_tris += n_tris
            bmin = merged.v.min(axis=0)
            bmax = merged.v.max(axis=0)
            all_min = np.minimum(all_min, bmin)
            all_max = np.maximum(all_max, bmax)
            group_stats[grp] = {
                "tris": n_tris,
                "verts": int(len(merged.v)),
                "bounds_min_m": [round(float(x), 4) for x in bmin],
                "bounds_max_m": [round(float(x), 4) for x in bmax],
            }

        glb_path = out_dir / profile["glb"]
        _export_objects_glb(export_objs, glb_path)

        # Export companion sculpted human stand-in head/hands/hair strictly for showcase renders
        standin_parts, standin_slots, standin_extra = build_standin_body(fig, outfit.hidden, profile)
        _clear_scene()
        st_root = bpy.data.objects.new(f"standin_{archetype}", None)
        bpy.context.scene.collection.objects.link(st_root)
        st_merged = join(standin_parts)
        if abs(z_shift) > 1e-6:
            st_merged.v = st_merged.v + np.array((0.0, 0.0, z_shift))
        st_obj = _create_blender_object("standin_body", st_merged, standin_slots, parent_obj=st_root)
        standin_glb = standin_dir / f"body_{archetype}.glb"
        _export_objects_glb([st_root, st_obj], standin_glb)

        # Record exact UE5 bone-socket fitting metadata (cm, UE coords = (x, -y, z) * 100)
        key_bones = ("pelvis", "spine_03", "spine_05", "neck_01", "head", "clavicle_l", "clavicle_r",
                     "upperarm_l", "lowerarm_l", "hand_l", "upperarm_r", "lowerarm_r", "hand_r",
                     "thigh_l", "calf_l", "foot_l", "thigh_r", "calf_r", "foot_r")
        sockets_ue_cm = {}
        for bname in key_bones:
            if bname in skeleton.index:
                bp = skeleton.head(bname) + np.array((0.0, 0.0, z_shift))
                sockets_ue_cm[bname] = [round(float(bp[0] * 100.0), 2), round(float(-bp[1] * 100.0), 2), round(float(bp[2] * 100.0), 2)]

        crown_m = float(fig.L["crown"][2] + z_shift)
        manifest["outfits"][archetype] = {
            "title": profile["title"],
            "glb": profile["glb"],
            "standin_showcase_glb": f"showcase_bodies/body_{archetype}.glb",
            "faction_theme": profile["faction_theme"],
            "helmet_mode": profile["helmet_mode"],
            "target_roles": profile["roles"],
            "total_tris": total_tris,
            "human_crown_height_cm": round(crown_m * 100.0, 1),
            "bounds_min_m": [round(float(x), 4) for x in all_min],
            "bounds_max_m": [round(float(x), 4) for x in all_max],
            "materials": list(slots.names),
            "standin_skin_overrides": standin_extra,
            "modules": group_stats,
            "ue5_bone_sockets_cm": sockets_ue_cm,
        }
        print(
            f"[wardrobe_kit] Built {profile['glb']:38s} | {total_tris:6d} tris | "
            f"modules={list(group_stats.keys())} | crown={crown_m * 100:.1f} cm | {time.time() - t_start:.1f}s"
        )

    manifest_path = out_dir / "wardrobe_v1_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"[wardrobe_kit] Wrote {manifest_path} ({len(manifest['outfits'])} outfits) in {time.time() - t0:.1f}s")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Build SpaceGame Hard-Sci-Fi 6-Set Character Wardrobe Kit")
    parser.add_argument("--out-dir", default="SourceAssets/generated/characters/wardrobe_v1")
    parser.add_argument("--only", default="", help="Comma-separated subset of archetypes to build")
    args = parser.parse_args(argv)
    only = [x.strip() for x in args.only.split(",") if x.strip()] or None
    out_dir = Path(args.out_dir)
    if not out_dir.is_absolute():
        out_dir = PROJECT / out_dir
    build_all(out_dir, only=only)


if __name__ == "__main__":
    main()
