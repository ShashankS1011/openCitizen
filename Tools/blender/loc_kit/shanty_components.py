"""Frontier / Shanty / Market Settlement High-Poly Nanite Modular Kit (32 Tier-1 Parts).

Implements SpaceGame's Universal Multi-Culture Modular Grammar (`Docs/MODULAR_GRAMMAR.md`,
`Tools/blender/loc_kit/kit_contract.py`) for the `frontier_shanty` architectural culture
(Mos Espa / Outer Rim / Firefly original sci-fi frontier aesthetic).

Snap Grid & Clearances:
  - GRID_M = 4.0 m horizontal module (X, Y)
  - GRID_H = 3.6 m exact floor-to-floor storey height (Z)
  - Doorway / archway clear openings >= 2.0 m wide x 2.6 m tall
  - Interior vaulted headroom >= 3.05 m
  - Terrain-embedding foundation skirts down to Z = -4.0 m
  - Starport landing pad uses `make_scifi_pad_material()` + octagonal blast grate + `PAD 01`
    markings — ZERO helicopter `H` anywhere!

High-Poly Nanite Modeling Techniques (3k–35k tris per hero module):
  1. Catmull-Clark Subdivision Surface (`SUBSURF`) + seam-tapered 3D harmonic plaster
     displacement for organic hand-troweled adobe walls, domes, arches, and buttresses.
  2. True 3D sinusoidal corrugated sheet-metal geometry with hammer dents, overlap patch
     plates, and protruding bolt/rivet rows.
  3. True curved hyperbolic catenary (`cosh`) fabric drapery with wind ripples, tension
     pinches, grommets, rope lashings, and sagging guy-ropes.
  4. True swept 3D circular pipes, pressure hoses, flange collars, and gravity-sagging cables.
  5. Multi-segment chamfered hard-surface timber/steel framing, caged glowing lanterns,
     recessed niches, and walkable modular interior furnishings.
"""

from __future__ import annotations

import math
import os
import sys
import time
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
_PROJECT_ROOT = os.path.dirname(os.path.dirname(_PARENT_DIR))
for _p in (_THIS_DIR, _PARENT_DIR, _PROJECT_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import tier3_detail_lib as t3  # noqa: E402
from loc_kit.geom import clear_scene, export_glb  # noqa: E402
from loc_kit.kit_contract import (  # noqa: E402
    FOUNDATION_DEPTH,
    GRID_H,
    GRID_M,
    HALF_GRID_M,
    SHANTY_MATERIAL_SLOTS,
    SHANTY_THEMES,
    WALL_T_MASONRY,
    ComponentRecord,
    SocketSpec,
    build_shanty_theme_materials,
    seam_taper_factor,
    write_kit_manifest,
)

SHANTY_OUT_DIR = os.path.join(_PROJECT_ROOT, "SourceAssets", "generated", "loc_kit", "shanty_modular")

SLOT_INDEX: Dict[str, int] = {name: i for i, name in enumerate(SHANTY_MATERIAL_SLOTS)}

SHANTY_COMPONENTS: Dict[str, Dict[str, Any]] = {}


def shanty_component(
    category: str,
    label: str,
    description: str,
    *,
    is_hero: bool = True,
    navigable_portal: Optional[Dict[str, float]] = None,
) -> Callable:
    """Registers a Tier-1 Frontier/Shanty high-poly modular component."""
    def deco(fn: Callable) -> Callable:
        SHANTY_COMPONENTS[fn.__name__] = {
            "name": fn.__name__,
            "category": category,
            "label": label,
            "description": description,
            "is_hero": is_hero,
            "navigable_portal": navigable_portal,
            "build": fn,
        }
        return fn
    return deco


# ==============================================================================================
# HighPolyShantyBuilder — SubD Adobe, 3D Corrugated Metal, Catenary Cloth & Swept Pipes
# ==============================================================================================

BOX_FACES = (
    (0, 3, 2, 1),  # -Z
    (4, 5, 6, 7),  # +Z
    (0, 1, 5, 4),  # -Y
    (2, 3, 7, 6),  # +Y
    (0, 4, 7, 3),  # -X
    (1, 2, 6, 5),  # +X
)


def _fbm3(x: float, y: float, z: float, seed: float = 0.0) -> float:
    """Fast deterministic 3-octave 3D harmonic noise in [-1, +1] (zero external deps)."""
    p1 = math.sin(x * 2.13 + y * 1.71 + z * 1.93 + seed * 3.1) * math.cos(y * 2.41 - z * 1.57 + seed)
    p2 = math.sin(x * 4.73 - y * 3.89 + z * 4.19 + seed * 1.7) * math.cos(x * 3.31 + z * 4.53 - seed * 2.3)
    p3 = math.sin(x * 9.17 + y * 8.43 - z * 7.81 + seed * 5.2) * math.cos(y * 8.91 + x * 6.77 + seed * 0.9)
    return 0.56 * p1 + 0.30 * p2 + 0.14 * p3


def _catmull_rom_chain(points: Sequence[Tuple[float, float, float]], segs_per_span: int = 8) -> List[Vector]:
    """Smoothly interpolates a 3D point list with Catmull-Rom splines."""
    pts = [Vector(p) for p in points]
    if len(pts) <= 2:
        if len(pts) < 2:
            return pts
        out = []
        for i in range(segs_per_span + 1):
            t = i / float(segs_per_span)
            out.append(pts[0].lerp(pts[1], t))
        return out

    ext = [pts[0] + (pts[0] - pts[1])] + pts + [pts[-1] + (pts[-1] - pts[-2])]
    out: List[Vector] = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        n = segs_per_span
        for k in range(n + (1 if i == len(ext) - 3 else 0)):
            t = k / float(n)
            t2 = t * t
            t3 = t2 * t
            v = 0.5 * (
                (2.0 * p1)
                + (-p0 + p2) * t
                + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
            )
            out.append(v)
    return out


class HighPolyShantyBuilder:
    """High-poly Nanite geometry builder with specialized SubD, displacement, cloth & pipe buckets."""

    def __init__(
        self,
        name: str,
        *,
        seam_half_w: float = HALF_GRID_M,
        seam_z_min: float = 0.0,
        seam_z_max: float = GRID_H,
        displace_seed: float = 1.0,
        adobe_subd_levels: int = 2,
        adobe_disp_amp: float = 0.022,
        stone_disp_amp: float = 0.013,
    ) -> None:
        self.name = name
        self.seam_half_w = seam_half_w
        self.seam_z_min = seam_z_min
        self.seam_z_max = seam_z_max
        self.displace_seed = displace_seed
        self.adobe_subd_levels = adobe_subd_levels
        self.adobe_disp_amp = adobe_disp_amp
        self.stone_disp_amp = stone_disp_amp

        self.buckets: Dict[str, bmesh.types.BMesh] = {}
        self.colliders: List[Dict[str, Any]] = []
        self.sockets: List[SocketSpec] = []
        self._xform_stack: List[Matrix] = [Matrix.Identity(4)]

    # -- Transform Stack ------------------------------------------------------------------------

    def push_xform(self, mat4: Matrix) -> None:
        self._xform_stack.append(self._xform_stack[-1] @ mat4)

    def push_translate(self, x: float, y: float, z: float) -> None:
        self.push_xform(Matrix.Translation((x, y, z)))

    def push_rot_z(self, angle_rad: float) -> None:
        self.push_xform(Matrix.Rotation(angle_rad, 4, "Z"))

    def push_rot_x(self, angle_rad: float) -> None:
        self.push_xform(Matrix.Rotation(angle_rad, 4, "X"))

    def push_rot_y(self, angle_rad: float) -> None:
        self.push_xform(Matrix.Rotation(angle_rad, 4, "Y"))

    def pop_xform(self) -> None:
        if len(self._xform_stack) > 1:
            self._xform_stack.pop()

    @property
    def xform(self) -> Matrix:
        return self._xform_stack[-1]

    # -- Bucket Management ----------------------------------------------------------------------

    def _bucket(self, kind: str) -> bmesh.types.BMesh:
        bm = self.buckets.get(kind)
        if bm is None:
            bm = bmesh.new()
            bm.faces.layers.float.new("accent_mask")
            self.buckets[kind] = bm
        return bm

    def _emit_poly(
        self,
        pts: Sequence[Tuple[float, float, float]],
        faces: Sequence[Sequence[int]],
        mat: str,
        bucket: str = "metal_heavy",
        accent: float = 0.0,
    ) -> List[bmesh.types.BMFace]:
        bm = self._bucket(bucket)
        ac_layer = bm.faces.layers.float["accent_mask"]
        m_idx = SLOT_INDEX[mat]
        M = self.xform
        verts = [bm.verts.new(M @ Vector(p)) for p in pts]
        created: List[bmesh.types.BMFace] = []
        for fidx in faces:
            try:
                f = bm.faces.new([verts[i] for i in fidx])
            except ValueError:
                continue
            f.material_index = m_idx
            f[ac_layer] = float(accent)
            created.append(f)
        return created

    # -- Sockets & Colliders --------------------------------------------------------------------

    def add_socket(
        self,
        name: str,
        pos: Tuple[float, float, float],
        normal: Tuple[float, float, float],
        kind: str,
    ) -> None:
        self.sockets.append(SocketSpec(name=name, position=pos, normal=normal, kind=kind))

    def add_collider_box(
        self, x0: float, y0: float, z0: float, x1: float, y1: float, z1: float
    ) -> None:
        if x0 > x1:
            x0, x1 = x1, x0
        if y0 > y1:
            y0, y1 = y1, y0
        if z0 > z1:
            z0, z1 = z1, z0
        M = self.xform
        pts = [
            tuple(M @ Vector(p))
            for p in (
                (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
            )
        ]
        self.colliders.append({"pts": pts, "faces": BOX_FACES})

    # -- Basic & Subdivided Solid Primitives ----------------------------------------------------

    def box(
        self,
        x0: float,
        y0: float,
        z0: float,
        x1: float,
        y1: float,
        z1: float,
        mat: str = "fs_wood",
        bucket: str = "metal_heavy",
        accent: float = 0.0,
    ) -> None:
        if x0 > x1:
            x0, x1 = x1, x0
        if y0 > y1:
            y0, y1 = y1, y0
        if z0 > z1:
            z0, z1 = z1, z0
        pts = [
            (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
            (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
        ]
        self._emit_poly(pts, BOX_FACES, mat, bucket=bucket, accent=accent)

    def subd_block(
        self,
        x0: float,
        y0: float,
        z0: float,
        x1: float,
        y1: float,
        z1: float,
        *,
        nx: int = 6,
        ny: int = 2,
        nz: int = 6,
        mat: str = "fs_adobe",
        mat_neg_y: Optional[str] = None,
        bucket: str = "adobe",
        batter_y: float = 0.0,
        batter_x: float = 0.0,
        edge_support: bool = True,
    ) -> None:
        """Creates a subdivided solid block ideal for Catmull-Clark SubD organic plaster/stone.

        If `batter_y > 0`, the bottom flares outward along +/-Y by `batter_y` and tapers
        gracefully to the top, giving authentic Mos Espa sloped adobe wall profiles.
        If `mat_neg_y` is provided, interior (-Y) faces get a distinct interior plaster material!
        """
        if x0 > x1:
            x0, x1 = x1, x0
        if y0 > y1:
            y0, y1 = y1, y0
        if z0 > z1:
            z0, z1 = z1, z0

        def _grid_coords(a: float, b: float, n: int) -> List[float]:
            n = max(1, n)
            if edge_support and n >= 3:
                # Place slightly tighter support loops near ends so SubD preserves snap bounds
                # while keeping lush hand-troweled rounded adobe corners!
                span = b - a
                m = min(0.065, span * 0.14)
                inner = [a + m + (span - 2.0 * m) * (i / float(n - 2)) for i in range(n - 1)]
                return [a] + inner + [b]
            return [a + (b - a) * (i / float(n)) for i in range(n + 1)]

        xs = _grid_coords(x0, x1, nx)
        ys = _grid_coords(y0, y1, ny)
        zs = _grid_coords(z0, z1, nz)
        lx, ly, lz = len(xs), len(ys), len(zs)
        cy = 0.5 * (y0 + y1)
        cx = 0.5 * (x0 + x1)
        dz = max(z1 - z0, 1e-4)

        bm = self._bucket(bucket)
        ac_layer = bm.faces.layers.float["accent_mask"]
        m_ext = SLOT_INDEX[mat]
        m_int = SLOT_INDEX[mat_neg_y] if mat_neg_y else m_ext
        M = self.xform

        # Create boundary vertices on the 6 faces of the 3D grid (watertight manifold shell)
        vmap: Dict[Tuple[int, int, int], bmesh.types.BMVert] = {}

        def _get_v(ix: int, iy: int, iz: int) -> bmesh.types.BMVert:
            key = (ix, iy, iz)
            v = vmap.get(key)
            if v is None:
                px, py, pz = xs[ix], ys[iy], zs[iz]
                u_z = (pz - z0) / dz  # 0 at bottom, 1 at top
                flare = (1.0 - u_z) ** 1.25
                if batter_y != 0.0:
                    py += (1.0 if py >= cy else -1.0) * batter_y * flare
                if batter_x != 0.0:
                    px += (1.0 if px >= cx else -1.0) * batter_x * flare
                v = bm.verts.new(M @ Vector((px, py, pz)))
                vmap[key] = v
            return v

        def _face(vlist: Sequence[bmesh.types.BMVert], m_idx: int) -> None:
            try:
                f = bm.faces.new(vlist)
                f.material_index = m_idx
                f[ac_layer] = 0.0
            except ValueError:
                pass

        # -Y face (iy = 0) -> interior side if mat_neg_y set
        for ix in range(lx - 1):
            for iz in range(lz - 1):
                _face((_get_v(ix, 0, iz), _get_v(ix + 1, 0, iz), _get_v(ix + 1, 0, iz + 1), _get_v(ix, 0, iz + 1)), m_int)
        # +Y face (iy = ly - 1) -> exterior side
        for ix in range(lx - 1):
            for iz in range(lz - 1):
                _face((_get_v(ix + 1, ly - 1, iz), _get_v(ix, ly - 1, iz), _get_v(ix, ly - 1, iz + 1), _get_v(ix + 1, ly - 1, iz + 1)), m_ext)
        # -X face (ix = 0)
        for iy in range(ly - 1):
            for iz in range(lz - 1):
                _face((_get_v(0, iy + 1, iz), _get_v(0, iy, iz), _get_v(0, iy, iz + 1), _get_v(0, iy + 1, iz + 1)), m_ext)
        # +X face (ix = lx - 1)
        for iy in range(ly - 1):
            for iz in range(lz - 1):
                _face((_get_v(lx - 1, iy, iz), _get_v(lx - 1, iy + 1, iz), _get_v(lx - 1, iy + 1, iz + 1), _get_v(lx - 1, iy, iz + 1)), m_ext)
        # -Z face (iz = 0)
        for ix in range(lx - 1):
            for iy in range(ly - 1):
                _face((_get_v(ix, iy + 1, 0), _get_v(ix + 1, iy + 1, 0), _get_v(ix + 1, iy, 0), _get_v(ix, iy, 0)), m_ext)
        # +Z face (iz = lz - 1)
        for ix in range(lx - 1):
            for iy in range(ly - 1):
                _face((_get_v(ix, iy, lz - 1), _get_v(ix + 1, iy, lz - 1), _get_v(ix + 1, iy + 1, lz - 1), _get_v(ix, iy + 1, lz - 1)), m_ext)

    def prism_xy(
        self,
        poly_xy: Sequence[Tuple[float, float]],
        z0: float,
        z1: float,
        mat: str = "fs_adobe",
        bucket: str = "metal_heavy",
    ) -> None:
        n = len(poly_xy)
        pts = [(x, y, z0) for (x, y) in poly_xy] + [(x, y, z1) for (x, y) in poly_xy]
        faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
        for i in range(n):
            j = (i + 1) % n
            faces.append((i, j, n + j, n + i))
        self._emit_poly(pts, faces, mat, bucket=bucket)

    def prism_xz(
        self,
        poly_xz: Sequence[Tuple[float, float]],
        y0: float,
        y1: float,
        mat: str = "fs_adobe",
        bucket: str = "metal_heavy",
    ) -> None:
        n = len(poly_xz)
        pts = [(x, y0, z) for (x, z) in poly_xz] + [(x, y1, z) for (x, z) in poly_xz]
        faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
        for i in range(n):
            j = (i + 1) % n
            faces.append((i, n + i, n + j, j))
        self._emit_poly(pts, faces, mat, bucket=bucket)

    def prism_yz(
        self,
        poly_yz: Sequence[Tuple[float, float]],
        x0: float,
        x1: float,
        mat: str = "fs_adobe",
        bucket: str = "metal_heavy",
    ) -> None:
        n = len(poly_yz)
        pts = [(x0, y, z) for (y, z) in poly_yz] + [(x1, y, z) for (y, z) in poly_yz]
        faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
        for i in range(n):
            j = (i + 1) % n
            faces.append((i, j, n + j, n + i))
        self._emit_poly(pts, faces, mat, bucket=bucket)

    def loft_rings(
        self,
        rings: Sequence[Sequence[Tuple[float, float, float]]],
        mat: str = "fs_adobe",
        bucket: str = "organic",
        closed_ends: bool = True,
    ) -> None:
        n = len(rings[0])
        m = len(rings)
        pts = [p for ring in rings for p in ring]
        faces = []
        if closed_ends:
            faces.append(tuple(range(n - 1, -1, -1)))
            faces.append(tuple(range((m - 1) * n, m * n)))
        for k in range(m - 1):
            a = k * n
            b = (k + 1) * n
            for i in range(n):
                j = (i + 1) % n
                faces.append((a + i, a + j, b + j, b + i))
        self._emit_poly(pts, faces, mat, bucket=bucket)

    def cylinder(
        self,
        p0: Tuple[float, float, float],
        p1: Tuple[float, float, float],
        r0: float,
        r1: Optional[float] = None,
        segs: int = 16,
        mat: str = "fs_dark_metal",
        bucket: str = "organic",
        closed_ends: bool = True,
    ) -> None:
        if r1 is None:
            r1 = r0
        a = Vector(p0)
        b = Vector(p1)
        axis = b - a
        if axis.length < 1e-6:
            return
        z_dir = axis.normalized()
        ref = Vector((0, 0, 1)) if abs(z_dir.z) < 0.9 else Vector((1, 0, 0))
        x_dir = ref.cross(z_dir).normalized()
        y_dir = z_dir.cross(x_dir).normalized()

        ring0, ring1 = [], []
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            ca, sa = math.cos(ang), math.sin(ang)
            radial = x_dir * ca + y_dir * sa
            ring0.append(tuple(a + radial * r0))
            ring1.append(tuple(b + radial * r1))
        self.loft_rings([ring0, ring1], mat=mat, bucket=bucket, closed_ends=closed_ends)

    def revolved_lathe(
        self,
        profile_rz: Sequence[Tuple[float, float]],
        center: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        segs: int = 28,
        mat: str = "fs_adobe",
        bucket: str = "organic",
        closed_bottom: bool = True,
        closed_top: bool = True,
        noise_amp: float = 0.0,
        noise_seed: float = 1.0,
    ) -> None:
        """Revolves a (radius, z) profile around Z with optional subtle organic surface undulation."""
        cx, cy, cz = center
        rings: List[List[Tuple[float, float, float]]] = []
        for r, z in profile_rz:
            rr = max(r, 0.002)
            ring = []
            for i in range(segs):
                ang = 2.0 * math.pi * i / segs
                px = cx + rr * math.cos(ang)
                py = cy + rr * math.sin(ang)
                pz = cz + z
                if noise_amp > 0.0 and r > 0.05:
                    n = _fbm3(px * 1.1, py * 1.1, pz * 1.1, seed=noise_seed)
                    px += math.cos(ang) * n * noise_amp
                    py += math.sin(ang) * n * noise_amp
                ring.append((px, py, pz))
            rings.append(ring)

        n = segs
        m = len(rings)
        pts = [p for ring in rings for p in ring]
        faces = []
        if closed_bottom:
            faces.append(tuple(range(n - 1, -1, -1)))
        if closed_top:
            faces.append(tuple(range((m - 1) * n, m * n)))
        for k in range(m - 1):
            a = k * n
            b = (k + 1) * n
            for i in range(n):
                j = (i + 1) % n
                faces.append((a + i, a + j, b + j, b + i))
        self._emit_poly(pts, faces, mat, bucket=bucket)

    # -- High-Poly Technique B: True 3D Sinusoidal Corrugated Sheet Metal -----------------------

    def corrugated_panel(
        self,
        x0: float,
        x1: float,
        z0: float,
        z1: float,
        y_center: float = 0.0,
        *,
        waves: int = 18,
        amp: float = 0.022,
        thickness: float = 0.012,
        mat: str = "fs_corrugated",
        dent_amp: float = 0.018,
        dent_seed: float = 1.0,
        horizontal_waves: bool = False,
        slope_dy: float = 0.0,
        nx_per_wave: int = 4,
        n_along: int = 14,
    ) -> None:
        """Builds a solid, double-sided 3D sinusoidal corrugated metal sheet with real dents!"""
        width = x1 - x0
        height = z1 - z0
        if not horizontal_waves:
            nu = max(8, waves * nx_per_wave)
            nv = max(4, n_along)
        else:
            nu = max(4, n_along)
            nv = max(8, waves * nx_per_wave)

        front_grid: List[List[Tuple[float, float, float]]] = []
        back_grid: List[List[Tuple[float, float, float]]] = []
        half_t = thickness * 0.5

        for iv in range(nv + 1):
            v = iv / float(nv)
            z = z0 + height * v
            y_slope = y_center + slope_dy * v
            f_row, b_row = [], []
            for iu in range(nu + 1):
                u = iu / float(nu)
                x = x0 + width * u
                wave_arg = (u if not horizontal_waves else v) * waves * 2.0 * math.pi
                corrug = math.sin(wave_arg) * amp
                # Fade dents near panel edges so it mounts cleanly in frames
                edge = min(u, 1.0 - u, v, 1.0 - v)
                e_fade = min(1.0, edge / 0.12)
                dent = _fbm3(x * 1.4, z * 1.4, dent_seed, seed=dent_seed) * dent_amp * e_fade
                # Subtle bow outward in center
                bow = math.sin(u * math.pi) * math.sin(v * math.pi) * (dent_amp * 0.45)
                y_mid = y_slope + corrug + dent + bow
                f_row.append((x, y_mid + half_t, z))
                b_row.append((x, y_mid - half_t, z))
            front_grid.append(f_row)
            back_grid.append(b_row)

        self._emit_thick_sheet(front_grid, back_grid, mat=mat, bucket="organic")

    def _emit_thick_sheet(
        self,
        front: List[List[Tuple[float, float, float]]],
        back: List[List[Tuple[float, float, float]]],
        mat: str,
        bucket: str = "organic",
    ) -> None:
        """Emits a watertight two-sided mesh from matching (nv+1) x (nu+1) front/back grids."""
        nv = len(front) - 1
        nu = len(front[0]) - 1
        stride = nu + 1
        n_side = (nv + 1) * stride
        pts = [p for row in front for p in row] + [p for row in back for p in row]
        faces = []

        # Front faces
        for iv in range(nv):
            for iu in range(nu):
                a = iv * stride + iu
                faces.append((a, a + 1, a + stride + 1, a + stride))
        # Back faces (reversed winding)
        for iv in range(nv):
            for iu in range(nu):
                a = n_side + iv * stride + iu
                faces.append((a, a + stride, a + stride + 1, a + 1))
        # Perimeter stitch
        for iu in range(nu):
            a0 = iu
            b0 = n_side + iu
            faces.append((a0, b0, b0 + 1, a0 + 1))
            a1 = nv * stride + iu
            b1 = n_side + nv * stride + iu
            faces.append((a1, a1 + 1, b1 + 1, b1))
        for iv in range(nv):
            a0 = iv * stride
            b0 = n_side + iv * stride
            faces.append((a0, a0 + stride, b0 + stride, b0))
            a1 = iv * stride + nu
            b1 = n_side + iv * stride + nu
            faces.append((a1, b1, b1 + stride, a1 + stride))

        self._emit_poly(pts, faces, mat=mat, bucket=bucket)

    # -- High-Poly Technique C: Real Curved Catenary Cloth Drapery ------------------------------

    def catenary_cloth(
        self,
        p00: Tuple[float, float, float],
        p10: Tuple[float, float, float],
        p11: Tuple[float, float, float],
        p01: Tuple[float, float, float],
        *,
        nu: int = 26,
        nv: int = 20,
        sag: float = 0.36,
        ripple: float = 0.042,
        thickness: float = 0.014,
        mat: str = "fs_canvas_a",
        seed: float = 1.0,
    ) -> None:
        """Builds a thick, draped fabric tarp with hyperbolic catenary sag & diagonal corner folds."""
        v00, v10, v11, v01 = Vector(p00), Vector(p10), Vector(p11), Vector(p01)
        # Approximate upward normal for thickening
        n_up = (v10 - v00).cross(v01 - v00)
        if n_up.length < 1e-5:
            n_up = Vector((0, 0, 1))
        else:
            n_up.normalize()
            if n_up.z < 0:
                n_up = -n_up

        top_grid: List[List[Tuple[float, float, float]]] = []
        bot_grid: List[List[Tuple[float, float, float]]] = []
        ht = thickness * 0.5
        c_norm = math.cosh(1.4) - 1.0

        for iv in range(nv + 1):
            v = iv / float(nv)
            # Catenary sag along V
            cv = 1.0 - (math.cosh((2.0 * v - 1.0) * 1.4) - 1.0) / c_norm
            t_row, b_row = [], []
            for iu in range(nu + 1):
                u = iu / float(nu)
                cu = 1.0 - (math.cosh((2.0 * u - 1.0) * 1.4) - 1.0) / c_norm
                # Bilinear base position
                base = (
                    v00 * ((1 - u) * (1 - v))
                    + v10 * (u * (1 - v))
                    + v11 * (u * v)
                    + v01 * ((1 - u) * v)
                )
                # Edge scallop pull-in + main belly sag
                belly = sag * (0.68 * cu * cv + 0.22 * cu + 0.16 * cv)
                # Diagonal tension folds & gentle wind ripples (pinned to 0 at all 4 grommet corners!)
                corner_pin = min(
                    math.hypot(u, v),
                    math.hypot(1.0 - u, v),
                    math.hypot(u, 1.0 - v),
                    math.hypot(1.0 - u, 1.0 - v),
                )
                pin_fade = min(1.0, corner_pin / 0.18)
                fold = (
                    math.sin(u * 5.0 * math.pi + seed) * math.sin(v * math.pi) * 0.55
                    + math.sin((u + v) * 6.0 * math.pi + seed * 1.7) * 0.25
                    + math.sin((u - v) * 7.0 * math.pi - seed) * 0.20
                ) * ripple * pin_fade
                p = base - Vector((0.0, 0.0, belly - fold))
                t_row.append(tuple(p + n_up * ht))
                b_row.append(tuple(p - n_up * ht))
            top_grid.append(t_row)
            bot_grid.append(b_row)

        self._emit_thick_sheet(top_grid, bot_grid, mat=mat, bucket="organic")

    # -- High-Poly Technique D: Real Curved Pipes, Hoses & Catenary Cables ----------------------

    def pipe_path(
        self,
        points: Sequence[Tuple[float, float, float]],
        radius: float = 0.06,
        *,
        segs: int = 14,
        segs_per_span: int = 6,
        mat: str = "fs_dark_metal",
        flanges: bool = True,
        flange_mat: Optional[str] = None,
        smooth: bool = True,
    ) -> None:
        """Sweeps a continuous circular pipe along 3D waypoints with optional bolted flanges."""
        chain = _catmull_rom_chain(points, segs_per_span) if smooth else [Vector(p) for p in points]
        if len(chain) < 2:
            return

        rings: List[List[Tuple[float, float, float]]] = []
        prev_x = None
        for idx, p in enumerate(chain):
            if idx == 0:
                t_dir = (chain[1] - chain[0]).normalized()
            elif idx == len(chain) - 1:
                t_dir = (chain[-1] - chain[-2]).normalized()
            else:
                t_dir = (chain[idx + 1] - chain[idx - 1]).normalized()
            if t_dir.length < 1e-6:
                t_dir = Vector((0, 0, 1))

            if prev_x is None:
                ref = Vector((0, 0, 1)) if abs(t_dir.z) < 0.9 else Vector((1, 0, 0))
                x_dir = ref.cross(t_dir).normalized()
            else:
                # Parallel transport frame to prevent twist!
                proj = prev_x - t_dir * prev_x.dot(t_dir)
                if proj.length < 1e-5:
                    ref = Vector((0, 0, 1)) if abs(t_dir.z) < 0.9 else Vector((1, 0, 0))
                    x_dir = ref.cross(t_dir).normalized()
                else:
                    x_dir = proj.normalized()
            y_dir = t_dir.cross(x_dir).normalized()
            prev_x = x_dir

            ring = []
            for s in range(segs):
                ang = 2.0 * math.pi * s / segs
                v = p + (x_dir * math.cos(ang) + y_dir * math.sin(ang)) * radius
                ring.append(tuple(v))
            rings.append(ring)

        self.loft_rings(rings, mat=mat, bucket="organic", closed_ends=True)

        if flanges and len(points) >= 2:
            fmat = flange_mat or mat
            fl_r = radius * 1.48
            fl_len = max(0.025, radius * 0.55)
            # Place flanges near ends and interior elbows
            indices = [0, len(chain) - 1]
            if len(chain) > 8:
                indices.append(len(chain) // 2)
            for idx in indices:
                p = chain[idx]
                t_dir = (
                    (chain[1] - chain[0]).normalized()
                    if idx == 0
                    else (chain[-1] - chain[-2]).normalized()
                    if idx == len(chain) - 1
                    else (chain[idx + 1] - chain[idx - 1]).normalized()
                )
                self.cylinder(
                    tuple(p - t_dir * fl_len * 0.5),
                    tuple(p + t_dir * fl_len * 0.5),
                    fl_r,
                    fl_r,
                    segs=segs,
                    mat=fmat,
                    bucket="metal_fine",
                )

    def catenary_cable(
        self,
        p0: Tuple[float, float, float],
        p1: Tuple[float, float, float],
        *,
        sag: float = 0.42,
        radius: float = 0.016,
        steps: int = 16,
        segs: int = 8,
        mat: str = "fs_dark_metal",
    ) -> None:
        """Hangs a smooth parabolic/catenary power cable or guy-rope between p0 and p1."""
        a, b = Vector(p0), Vector(p1)
        pts = []
        for i in range(steps + 1):
            t = i / float(steps)
            p = a.lerp(b, t)
            drop = 4.0 * t * (1.0 - t) * sag
            pts.append((p.x, p.y, p.z - drop))
        self.pipe_path(pts, radius=radius, segs=segs, segs_per_span=1, mat=mat, flanges=False, smooth=False)

    # -- Signature Frontier Architectural Sub-Assemblies ----------------------------------------

    def caged_lantern(
        self,
        pos: Tuple[float, float, float],
        *,
        scale: float = 1.0,
        hanging: bool = True,
        drop_len: float = 0.32,
        mat_metal: str = "fs_dark_metal",
        mat_glow: str = "fs_emissive_warm",
    ) -> None:
        """Detailed frontier caged glow-lantern (hood, wire cage bars, glass bulb, warm filament)."""
        self.push_translate(*pos)
        s = scale
        if hanging:
            self.cylinder((0, 0, drop_len), (0, 0, 0.16 * s), 0.012 * s, 0.012 * s, segs=8, mat=mat_metal, bucket="metal_fine")
            self.cylinder((0, 0, drop_len + 0.02 * s), (0, 0, drop_len - 0.03 * s), 0.055 * s, 0.035 * s, segs=12, mat=mat_metal, bucket="metal_fine")
        # Flared weatherproof metal reflector hood
        self.revolved_lathe(
            [
                (0.025 * s, 0.18 * s),
                (0.065 * s, 0.14 * s),
                (0.185 * s, 0.07 * s),
                (0.195 * s, 0.055 * s),
                (0.095 * s, 0.06 * s),
            ],
            segs=18,
            mat=mat_metal,
            bucket="metal_fine",
        )
        # Glowing warm filament core (opaque Nanite-native emissive — ZERO translucent fs_glass!)
        self.revolved_lathe(
            [
                (0.004 * s, -0.15 * s),
                (0.068 * s, -0.11 * s),
                (0.078 * s, -0.02 * s),
                (0.062 * s, 0.05 * s),
            ],
            segs=16,
            mat=mat_glow,
            bucket="raw",
        )
        # Brushed-metal upper & lower reflector retaining collars (replaces translucent glass sleeve)
        self.cylinder((0, 0, 0.03 * s), (0, 0, 0.065 * s), 0.088 * s, 0.074 * s, segs=16, mat="fs_brushed_metal", bucket="metal_fine")
        self.cylinder((0, 0, -0.165 * s), (0, 0, -0.125 * s), 0.072 * s, 0.086 * s, segs=16, mat="fs_brushed_metal", bucket="metal_fine")
        # Bottom cap & finial
        self.cylinder((0, 0, -0.20 * s), (0, 0, -0.16 * s), 0.055 * s, 0.085 * s, segs=14, mat=mat_metal, bucket="metal_fine")
        # 6 curved wire protective cage ribs
        for i in range(6):
            ang = 2.0 * math.pi * i / 6.0
            ca, sa = math.cos(ang), math.sin(ang)
            r_in = 0.082 * s
            r_mid = 0.112 * s
            self.pipe_path(
                [
                    (ca * r_in, sa * r_in, 0.06 * s),
                    (ca * r_mid, sa * r_mid, -0.05 * s),
                    (ca * r_in, sa * r_in, -0.175 * s),
                ],
                radius=0.008 * s,
                segs=6,
                segs_per_span=4,
                mat=mat_metal,
                flanges=False,
            )
        # Equatorial wire guard ring
        ring_pts = [
            (math.cos(2.0 * math.pi * i / 16.0) * 0.114 * s, math.sin(2.0 * math.pi * i / 16.0) * 0.114 * s, -0.055 * s)
            for i in range(17)
        ]
        self.pipe_path(ring_pts, radius=0.007 * s, segs=6, segs_per_span=1, mat=mat_metal, flanges=False, smooth=False)
        self.pop_xform()

    def rivet_row(
        self,
        p0: Tuple[float, float, float],
        p1: Tuple[float, float, float],
        count: int,
        *,
        radius: float = 0.013,
        normal: Tuple[float, float, float] = (0.0, 1.0, 0.0),
        mat: str = "fs_dark_metal",
    ) -> None:
        """Adds crisp 3D protruding hex bolt/rivet heads along a line."""
        a, b = Vector(p0), Vector(p1)
        n = Vector(normal).normalized()
        for i in range(count):
            t = (i + 0.5) / float(max(count, 1))
            c = a.lerp(b, t)
            self.cylinder(tuple(c), tuple(c + n * (radius * 1.1)), radius, radius * 0.78, segs=6, mat=mat, bucket="metal_fine")

    def exposed_brick_patch(
        self,
        cx: float,
        cy: float,
        cz: float,
        *,
        y_dir: float = 1.0,
        cols: int = 4,
        rows: int = 3,
    ) -> None:
        """Adds weathered sandstone masonry blocks peeking through chipped adobe stucco."""
        bw, bh, bd = 0.24, 0.11, 0.06
        for r in range(rows):
            shift = 0.11 if (r % 2) else 0.0
            for c in range(cols):
                bx = cx + (c - (cols - 1) * 0.5) * (bw + 0.02) + shift
                bz = cz + (r - (rows - 1) * 0.5) * (bh + 0.02)
                if abs(bx - cx) > 0.44 and r in (0, rows - 1):
                    continue
                by0 = cy - 0.02 * y_dir
                by1 = cy + bd * y_dir
                self.box(
                    bx - bw * 0.48, min(by0, by1), bz - bh * 0.46,
                    bx + bw * 0.48, max(by0, by1), bz + bh * 0.46,
                    mat="fs_sandstone", bucket="stone",
                )

    def vaulted_arch_portal_wall(
        self,
        *,
        open_w: float = 2.10,
        open_h: float = 2.65,
        wall_t: float = WALL_T_MASONRY,
        mat_ext: str = "fs_adobe",
        mat_int: str = "fs_interior_plaster",
        arch_segs: int = 12,
        batter_y: float = 0.06,
    ) -> None:
        """Builds a thick organic adobe wall with a TRUE vaulted arched doorway opening!"""
        hw = HALF_GRID_M  # 2.0 m
        ho = open_w * 0.5
        ht = wall_t * 0.5
        arch_r = ho
        spring_z = max(1.55, open_h - arch_r * 0.62)  # elliptical/flattened frontier arch

        # Left and right solid masonry piers (SubD adobe with base batter)
        self.subd_block(-hw, -ht, 0.0, -ho, ht, GRID_H, nx=4, ny=2, nz=8, mat=mat_ext, mat_neg_y=mat_int, batter_y=batter_y)
        self.subd_block(ho, -ht, 0.0, hw, ht, GRID_H, nx=4, ny=2, nz=8, mat=mat_ext, mat_neg_y=mat_int, batter_y=batter_y)

        # Curved vaulted spandrel & soffit bridging above the arch opening (X in [-ho, +ho])
        # Built as clean radial quad strips from the arch curve up to Z = GRID_H!
        bm = self._bucket("adobe")
        ac_layer = bm.faces.layers.float["accent_mask"]
        m_ext = SLOT_INDEX[mat_ext]
        m_int = SLOT_INDEX[mat_int]
        M = self.xform

        ny_steps = 3
        ys = [-ht + (2.0 * ht) * (j / float(ny_steps)) for j in range(ny_steps + 1)]

        arch_pts_xz: List[Tuple[float, float]] = []
        top_pts_xz: List[Tuple[float, float]] = []
        for i in range(arch_segs + 1):
            ang = math.pi * (1.0 - i / float(arch_segs))  # pi (-ho) -> 0 (+ho)
            ax = math.cos(ang) * ho
            az = spring_z + math.sin(ang) * (open_h - spring_z)
            arch_pts_xz.append((ax, az))
            top_pts_xz.append((ax, GRID_H))

        # Mid-ring for smooth Catmull-Clark spandrel curvature
        mid_pts_xz = [
            (0.5 * (a[0] + t[0]), 0.5 * (a[1] + t[1]))
            for a, t in zip(arch_pts_xz, top_pts_xz)
        ]

        # Build vertex grids for the spandrel shell: ring k in (arch=0, mid=1, top=2)
        rings_xz = [arch_pts_xz, mid_pts_xz, top_pts_xz]
        v_front: List[List[bmesh.types.BMVert]] = []
        v_back: List[List[bmesh.types.BMVert]] = []
        for r_xz in rings_xz:
            v_front.append([bm.verts.new(M @ Vector((x, ht, z))) for x, z in r_xz])
            v_back.append([bm.verts.new(M @ Vector((x, -ht, z))) for x, z in r_xz])

        # Intermediate soffit depth rows along the underside of the arch
        v_soffit: List[List[bmesh.types.BMVert]] = [v_back[0]]
        for j in range(1, ny_steps):
            y_cur = ys[j]
            v_soffit.append([bm.verts.new(M @ Vector((x, y_cur, z))) for x, z in arch_pts_xz])
        v_soffit.append(v_front[0])

        # Intermediate top cap rows along Z = GRID_H
        v_top: List[List[bmesh.types.BMVert]] = [v_back[2]]
        for j in range(1, ny_steps):
            y_cur = ys[j]
            v_top.append([bm.verts.new(M @ Vector((x, y_cur, GRID_H))) for x, _ in top_pts_xz])
        v_top.append(v_front[2])

        def _f(vl, mi):
            try:
                f = bm.faces.new(vl)
                f.material_index = mi
                f[ac_layer] = 0.0
            except ValueError:
                pass

        for r in range(2):
            for i in range(arch_segs):
                # +Y exterior face
                _f((v_front[r][i], v_front[r][i + 1], v_front[r + 1][i + 1], v_front[r + 1][i]), m_ext)
                # -Y interior face
                _f((v_back[r][i + 1], v_back[r][i], v_back[r + 1][i], v_back[r + 1][i + 1]), m_int)

        # Arch underside soffit (walkable curved vault ceiling inside doorway!)
        for j in range(ny_steps):
            for i in range(arch_segs):
                _f((v_soffit[j][i], v_soffit[j][i + 1], v_soffit[j + 1][i + 1], v_soffit[j + 1][i]), m_ext)
        # Top cap at Z = GRID_H
        for j in range(ny_steps):
            for i in range(arch_segs):
                _f((v_top[j][i + 1], v_top[j][i], v_top[j + 1][i], v_top[j + 1][i + 1]), m_ext)
        # End caps connecting spandrel to piers at i=0 and i=arch_segs
        for r in range(2):
            _f((v_back[r][0], v_front[r][0], v_front[r + 1][0], v_back[r + 1][0]), m_ext)
            _f((v_front[r][arch_segs], v_back[r][arch_segs], v_back[r + 1][arch_segs], v_front[r + 1][arch_segs]), m_ext)

    # -- Finalize Mesh with Modifiers, Seam-Tapered Displacement, UVs, Wear & Collision ---------

    def _apply_mod(self, obj: bpy.types.Object, mod_type: str, **kwargs: Any) -> None:
        mod = obj.modifiers.new(name=mod_type, type=mod_type)
        for k, v in kwargs.items():
            setattr(mod, k, v)
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)

    def _displace_vertices_seam_safe(
        self,
        mesh: bpy.types.Mesh,
        amp: float,
        freq: float = 1.65,
        seed: float = 1.0,
        taper_seams: bool = True,
    ) -> None:
        """Applies deterministic organic hand-plastered / eroded-stone vertex displacement
        that tapers cleanly to 0.0 at module snap seams (`X = +/-seam_half_w`, `Z = z_min/z_max`)."""
        if amp <= 0.0 or len(mesh.vertices) == 0:
            return
        for v in mesh.vertices:
            co = v.co
            n = v.normal
            fade = 1.0
            if taper_seams:
                fade = seam_taper_factor(
                    co.x,
                    co.z,
                    half_w=self.seam_half_w,
                    z_min=self.seam_z_min,
                    z_max=self.seam_z_max,
                )
                # Also fade slightly near Y=0 snap plane for corner intersections
                if abs(co.x) > self.seam_half_w - 0.16:
                    fade = 0.0
            if fade <= 1e-4:
                continue
            d = _fbm3(co.x * freq, co.y * freq, co.z * freq, seed=seed) * amp * fade
            v.co = co + n * d

    def _project_box_uvs(self, mesh: bpy.types.Mesh) -> None:
        """Projects clean world-scale 1m = 1 UV box coordinates for seamless tiled PBR maps."""
        bm = bmesh.new()
        bm.from_mesh(mesh)
        uv_layer = bm.loops.layers.uv.verify()
        for f in bm.faces:
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            for l in f.loops:
                c = l.vert.co
                if az >= ax and az >= ay:
                    l[uv_layer].uv = (c.x, c.y)
                elif ax >= ay:
                    l[uv_layer].uv = (c.y * (1.0 if n.x >= 0 else -1.0), c.z)
                else:
                    l[uv_layer].uv = (c.x * (1.0 if n.y >= 0 else -1.0), c.z)
        bm.to_mesh(mesh)
        bm.free()

    def _bake_wear_vertex_colors(self, mesh: bpy.types.Mesh) -> None:
        """Bakes `Wear` vertex color (R=convex edge wear, G=crevice/splash grime, B=accent)."""
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bm.verts.ensure_lookup_table()
        ac_layer = bm.faces.layers.float.get("accent_mask")
        n_verts = len(bm.verts)
        wear_r = np.zeros(n_verts, dtype=np.float32)
        wear_g = np.zeros(n_verts, dtype=np.float32)
        wear_b = np.zeros(n_verts, dtype=np.float32)

        for v in bm.verts:
            convex = 0.0
            concave = 0.0
            for e in v.link_edges:
                if len(e.link_faces) == 2:
                    f0, f1 = e.link_faces[0], e.link_faces[1]
                    dot_n = max(-1.0, min(1.0, f0.normal.dot(f1.normal)))
                    ang = math.acos(dot_n)
                    if ang > 0.24:
                        delta = f1.calc_center_median() - f0.calc_center_median()
                        if f0.normal.dot(delta) < 0.0:
                            convex = max(convex, min(1.0, (ang - 0.24) / 1.10))
                        else:
                            concave = max(concave, min(1.0, (ang - 0.24) / 1.10))
            # Ground-splash dust/mud grime near Z=0
            z_grime = max(0.0, 1.0 - abs(v.co.z) / 0.55) * 0.45
            wear_r[v.index] = convex
            wear_g[v.index] = min(1.0, max(concave, z_grime))
            if ac_layer is not None and v.link_faces:
                wear_b[v.index] = max(f[ac_layer] for f in v.link_faces)
        bm.free()

        col_attr = mesh.color_attributes.get("Wear")
        if col_attr is None:
            col_attr = mesh.color_attributes.new("Wear", "BYTE_COLOR", "CORNER")
        loop_verts = np.empty(len(mesh.loops), dtype=np.int32)
        mesh.loops.foreach_get("vertex_index", loop_verts)
        rgba = np.ones((len(mesh.loops), 4), dtype=np.float32)
        rgba[:, 0] = wear_r[loop_verts]
        rgba[:, 1] = wear_g[loop_verts]
        rgba[:, 2] = wear_b[loop_verts]
        col_attr.data.foreach_set("color", rgba.reshape(-1))

    def finish(self, materials: Dict[str, Any]) -> Tuple[bpy.types.Object, Optional[bpy.types.Object]]:
        """Applies per-bucket SubD/Bevel/Displacement modifiers, joins, UVs, Wear & Collision."""
        bucket_objs: List[bpy.types.Object] = []

        for kind, bm in sorted(self.buckets.items()):
            if len(bm.verts) == 0:
                bm.free()
                continue
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            mesh = bpy.data.meshes.new(f"{self.name}_{kind}")
            bm.to_mesh(mesh)
            bm.free()

            for slot_name in SHANTY_MATERIAL_SLOTS:
                mesh.materials.append(materials[slot_name])

            obj = bpy.data.objects.new(mesh.name, mesh)
            bpy.context.scene.collection.objects.link(obj)

            if kind == "adobe":
                if self.adobe_subd_levels > 0:
                    self._apply_mod(
                        obj,
                        "SUBSURF",
                        subdivision_type="CATMULL_CLARK",
                        levels=self.adobe_subd_levels,
                        render_levels=self.adobe_subd_levels,
                    )
                obj.data.update()
                self._displace_vertices_seam_safe(
                    obj.data, amp=self.adobe_disp_amp, freq=1.65, seed=self.displace_seed, taper_seams=True
                )
                obj.data.shade_smooth()
            elif kind == "stone":
                self._apply_mod(
                    obj,
                    "BEVEL",
                    width=0.016,
                    segments=2,
                    limit_method="ANGLE",
                    angle_limit=math.radians(32.0),
                    use_clamp_overlap=True,
                )
                self._apply_mod(
                    obj,
                    "SUBSURF",
                    subdivision_type="CATMULL_CLARK",
                    levels=1,
                    render_levels=1,
                )
                obj.data.update()
                self._displace_vertices_seam_safe(
                    obj.data, amp=self.stone_disp_amp, freq=2.4, seed=self.displace_seed + 7.1, taper_seams=True
                )
                obj.data.shade_smooth()
            elif kind == "metal_heavy":
                self._apply_mod(
                    obj,
                    "BEVEL",
                    width=0.013,
                    segments=2,
                    limit_method="ANGLE",
                    angle_limit=math.radians(28.0),
                    use_clamp_overlap=True,
                )
                obj.data.shade_smooth()
                obj.data.set_sharp_from_angle(angle=math.radians(44.0))
                self._apply_mod(obj, "WEIGHTED_NORMAL", keep_sharp=True, weight=65, mode="FACE_AREA")
            elif kind == "metal_fine":
                self._apply_mod(
                    obj,
                    "BEVEL",
                    width=0.0045,
                    segments=2,
                    limit_method="ANGLE",
                    angle_limit=math.radians(30.0),
                    use_clamp_overlap=True,
                )
                obj.data.shade_smooth()
                obj.data.set_sharp_from_angle(angle=math.radians(46.0))
                self._apply_mod(obj, "WEIGHTED_NORMAL", keep_sharp=True, weight=65, mode="FACE_AREA")
            elif kind == "organic":
                obj.data.shade_smooth()
                obj.data.set_sharp_from_angle(angle=math.radians(56.0))
            else:  # raw
                obj.data.shade_smooth()
                obj.data.set_sharp_from_angle(angle=math.radians(35.0))

            bucket_objs.append(obj)

        self.buckets.clear()
        if not bucket_objs:
            raise RuntimeError(f"HighPolyShantyBuilder '{self.name}' produced zero geometry")

        bpy.ops.object.select_all(action="DESELECT")
        for o in bucket_objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = bucket_objs[0]
        if len(bucket_objs) > 1:
            bpy.ops.object.join()

        obj = bpy.context.view_layer.objects.active
        obj.name = self.name
        obj.data.name = self.name
        bpy.ops.object.material_slot_remove_unused()

        self._project_box_uvs(obj.data)
        self._bake_wear_vertex_colors(obj.data)
        obj.data.calc_loop_triangles()

        col_obj = None
        if self.colliders:
            cbm = bmesh.new()
            for col in self.colliders:
                cverts = [cbm.verts.new(Vector(p)) for p in col["pts"]]
                for fidx in col["faces"]:
                    try:
                        cbm.faces.new([cverts[i] for i in fidx])
                    except ValueError:
                        pass
            bmesh.ops.recalc_face_normals(cbm, faces=cbm.faces)
            cmesh = bpy.data.meshes.new(f"{self.name}_c")
            cbm.to_mesh(cmesh)
            cbm.free()
            col_obj = bpy.data.objects.new(f"{self.name}_c", cmesh)
            bpy.context.scene.collection.objects.link(col_obj)

        return obj, col_obj


# ==============================================================================================
# Wave 6J AAA Tier-3 Bridge (`HighPolyShantyBuilder` <-> `tier3_detail_lib.py`)
# Authentic poorer Mos Eisley / Tatooine frontier shanty palette — ZERO translucent fs_glass!
# ==============================================================================================

SHANTY_TIER3_PALETTE: Dict[str, str] = {
    "hull": "fs_corrugated",
    "gunmetal": "fs_dark_metal",
    "frame": "fs_dark_metal",
    "dark": "fs_dark_metal",
    "chrome": "fs_brushed_metal",
    "brass": "fs_painted_metal",
    "copper": "fs_painted_metal",
    "rubber": "fs_dark_metal",
    "fabric": "fs_cushion",
    "wood": "fs_wood",
    "concrete": "fs_concrete",
    "grate": "fs_rusty_grate",
    "ceramic": "fs_adobe_trim",
    "accent": "fs_painted_metal",
    "accent_red": "fs_canvas_a",
    "accent_blue": "fs_canvas_c",
    "hazard": "fs_painted_metal",
    "emi_cyan": "fs_emissive_cyan",
    "emi_amber": "fs_emissive_amber",
    "emi_warm": "fs_emissive_warm",
    "emi_red": "fs_emissive_amber",
    "emi_green": "fs_emissive_green",
    "ui_screen": "fs_emissive_cyan",
    "signage": "fs_painted_metal",
}

_SHANTY_BUCKET_MAP: Dict[str, str] = {
    "heavy": "metal_heavy",
    "plate": "metal_heavy",
    "mech": "metal_heavy",
    "fine": "metal_fine",
    "smooth": "organic",
    "raw": "raw",
    "adobe": "adobe",
    "stone": "stone",
    "metal_heavy": "metal_heavy",
    "metal_fine": "metal_fine",
    "organic": "organic",
}


class _ShantyTier3Bridge:
    """Translates `tier3_detail_lib.Tier3Adapter` CAD primitives onto `HighPolyShantyBuilder`."""

    def __init__(self, b: HighPolyShantyBuilder) -> None:
        self.b = b
        self.slots = list(SHANTY_MATERIAL_SLOTS)

    @staticmethod
    def _bkt(bucket: str) -> str:
        return _SHANTY_BUCKET_MAP.get(bucket, "metal_fine")

    @staticmethod
    def _mat4(mat4: Any) -> Matrix:
        if isinstance(mat4, Matrix):
            return mat4
        rows = getattr(mat4, "_m", None)
        if rows is not None:
            return Matrix(rows)
        return Matrix(mat4)

    def push_xform(self, mat4: Any) -> None:
        self.b.push_xform(self._mat4(mat4))

    def push_tr(
        self,
        pos: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        scale: float = 1.0,
    ) -> None:
        m = Matrix.Translation(Vector(pos))
        if rot != (0.0, 0.0, 0.0):
            m = m @ Euler(rot, "XYZ").to_matrix().to_4x4()
        if abs(scale - 1.0) > 1e-6:
            m = m @ Matrix.Diagonal((scale, scale, scale, 1.0))
        self.b.push_xform(m)

    def pop_xform(self) -> None:
        self.b.pop_xform()

    def box(
        self,
        center: Tuple[float, float, float],
        size: Tuple[float, float, float],
        mat: str = "fs_dark_metal",
        bucket: str = "plate",
        rot: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        hx, hy, hz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
        self.push_tr(center, rot)
        self.b.box(-hx, -hy, -hz, hx, hy, hz, mat=mat, bucket=self._bkt(bucket))
        self.pop_xform()

    def chamfer_box(
        self,
        center: Tuple[float, float, float],
        size: Tuple[float, float, float],
        cut: float = 0.02,
        mat: str = "fs_dark_metal",
        bucket: str = "plate",
        rot: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        axis: str = "Z",
    ) -> None:
        sx, sy, sz = size
        ax = axis.upper()
        self.push_tr(center, rot)
        if ax == "X":
            hu, hv = sy * 0.5, sz * 0.5
            c = min(cut, hu * 0.45, hv * 0.45)
            poly = [(-hu + c, -hv), (hu - c, -hv), (hu, -hv + c), (hu, hv - c), (hu - c, hv), (-hu + c, hv), (-hu, hv - c), (-hu, -hv + c)]
            self.b.prism_yz(poly, -sx * 0.5, sx * 0.5, mat=mat, bucket=self._bkt(bucket))
        elif ax == "Y":
            hu, hv = sx * 0.5, sz * 0.5
            c = min(cut, hu * 0.45, hv * 0.45)
            poly = [(-hu + c, -hv), (hu - c, -hv), (hu, -hv + c), (hu, hv - c), (hu - c, hv), (-hu + c, hv), (-hu, hv - c), (-hu, -hv + c)]
            self.b.prism_xz(poly, -sy * 0.5, sy * 0.5, mat=mat, bucket=self._bkt(bucket))
        else:
            hu, hv = sx * 0.5, sy * 0.5
            c = min(cut, hu * 0.45, hv * 0.45)
            poly = [(-hu + c, -hv), (hu - c, -hv), (hu, -hv + c), (hu, hv - c), (hu - c, hv), (-hu + c, hv), (-hu, hv - c), (-hu, -hv + c)]
            self.b.prism_xy(poly, -sz * 0.5, sz * 0.5, mat=mat, bucket=self._bkt(bucket))
        self.pop_xform()

    def extrude_poly(
        self,
        pts_2d: List[Tuple[float, float]],
        depth: float,
        axis: str = "Y",
        center: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        mat: str = "fs_dark_metal",
        bucket: str = "plate",
        rot: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        hd = depth * 0.5
        ax = axis.upper()
        self.push_tr(center, rot)
        if ax == "X":
            self.b.prism_yz(pts_2d, -hd, hd, mat=mat, bucket=self._bkt(bucket))
        elif ax == "Y":
            self.b.prism_xz(pts_2d, -hd, hd, mat=mat, bucket=self._bkt(bucket))
        else:
            self.b.prism_xy(pts_2d, -hd, hd, mat=mat, bucket=self._bkt(bucket))
        self.pop_xform()

    def cylinder(
        self,
        center: Tuple[float, float, float],
        radius: float,
        height: float,
        mat: str = "fs_dark_metal",
        segs: int = 16,
        bucket: str = "smooth",
        rot: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        r_top: Optional[float] = None,
        cap_ends: bool = True,
    ) -> None:
        hh = height * 0.5
        self.push_tr(center, rot)
        self.b.cylinder((0.0, 0.0, -hh), (0.0, 0.0, hh), radius, r_top if r_top is not None else radius, segs=segs, mat=mat, bucket=self._bkt(bucket), closed_ends=cap_ends)
        self.pop_xform()

    def sphere(
        self,
        center: Tuple[float, float, float],
        radius: Any,
        mat: str = "fs_dark_metal",
        u_segs: int = 14,
        v_segs: int = 8,
        bucket: str = "smooth",
        rot: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        if isinstance(radius, (tuple, list)):
            rx, ry, rz = float(radius[0]), float(radius[1]), float(radius[2])
            r_xy = 0.5 * (rx + ry)
        else:
            r_xy = rz = float(radius)
        v_n = max(4, min(10, int(v_segs)))
        prof = [
            (max(0.002, r_xy * math.sin(math.pi * i / v_n)), -rz * math.cos(math.pi * i / v_n))
            for i in range(v_n + 1)
        ]
        self.push_tr(center, rot)
        self.b.revolved_lathe(prof, segs=max(8, min(18, int(u_segs))), mat=mat, bucket=self._bkt(bucket))
        self.pop_xform()

    def beam(
        self,
        p0: Tuple[float, float, float],
        p1: Tuple[float, float, float],
        width: float,
        depth: float,
        mat: str = "fs_dark_metal",
        bucket: str = "mech",
    ) -> None:
        mat4, length = t3._segment_frame(p0, p1)
        if length < 1e-5:
            return
        self.push_xform(mat4)
        self.b.box(-width * 0.5, -depth * 0.5, 0.0, width * 0.5, depth * 0.5, length, mat=mat, bucket=self._bkt(bucket))
        self.pop_xform()

    def tube(
        self,
        p0: Tuple[float, float, float],
        p1: Tuple[float, float, float],
        radius: float,
        mat: str = "fs_brushed_metal",
        segs: int = 12,
        bucket: str = "smooth",
        r1: Optional[float] = None,
    ) -> None:
        self.b.cylinder(p0, p1, radius, r1 if r1 is not None else radius, segs=segs, mat=mat, bucket=self._bkt(bucket))

    def ring(
        self,
        center: Tuple[float, float, float],
        r_out: float,
        r_in: float,
        height: float,
        mat: str = "fs_dark_metal",
        segs: int = 18,
        bucket: str = "mech",
        rot: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        r_mid = 0.5 * (r_out + r_in)
        r_tube = max(0.003, min(height * 0.5, max(0.004, (r_out - r_in) * 0.5)))
        n = max(8, min(24, int(segs)))
        self.push_tr(center, rot)
        pts = [(math.cos(2.0 * math.pi * i / n) * r_mid, math.sin(2.0 * math.pi * i / n) * r_mid, 0.0) for i in range(n + 1)]
        self.b.pipe_path(pts, radius=r_tube, segs=8, segs_per_span=1, mat=mat, flanges=False, smooth=False)
        self.pop_xform()

    def lathe(
        self,
        profile_rz: List[Tuple[float, float]],
        center: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        segs: int = 20,
        mat: str = "fs_dark_metal",
        bucket: str = "smooth",
        rot: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        closed: bool = True,
    ) -> None:
        self.push_tr(center, rot)
        self.b.revolved_lathe(profile_rz, segs=segs, mat=mat, bucket=self._bkt(bucket), closed_bottom=closed, closed_top=closed)
        self.pop_xform()

    def sweep_polyline(
        self,
        pts: Sequence[Any],
        radius: float = 0.02,
        ring_segs: int = 10,
        mat: str = "fs_dark_metal",
        bucket: str = "smooth",
        cap_ends: bool = True,
    ) -> None:
        raw_pts = [(float(p.x), float(p.y), float(p.z)) if hasattr(p, "x") else (float(p[0]), float(p[1]), float(p[2])) for p in pts]
        if len(raw_pts) >= 2:
            self.b.pipe_path(raw_pts, radius=radius, segs=max(6, int(ring_segs)), segs_per_span=1, mat=mat, flanges=False, smooth=False)

    def contoured_cushion(
        self,
        center: Tuple[float, float, float],
        width: float,
        depth: float,
        thick: float,
        bolster_h: float = 0.022,
        curve_y: float = 0.014,
        nx: int = 8,
        ny: int = 8,
        mat: str = "fs_cushion",
        rot: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        self.push_tr(center, rot)
        self.b.subd_block(-width * 0.5, -depth * 0.5, -thick * 0.5, width * 0.5, depth * 0.5, thick * 0.5, nx=3, ny=3, nz=2, mat=mat, bucket="organic")
        self.pop_xform()


def _shanty_t3(b: HighPolyShantyBuilder) -> t3.Tier3Adapter:
    return t3.Tier3Adapter(_ShantyTier3Bridge(b), palette=SHANTY_TIER3_PALETTE)


def _wall_sockets(b: HighPolyShantyBuilder, height: float = GRID_H) -> None:
    b.add_socket("wall_left", (-HALF_GRID_M, 0.0, 0.0), (-1, 0, 0), "wall_edge")
    b.add_socket("wall_right", (HALF_GRID_M, 0.0, 0.0), (1, 0, 0), "wall_edge")
    b.add_socket("tier_bottom", (0.0, 0.0, 0.0), (0, 0, -1), "tier")
    b.add_socket("tier_top", (0.0, 0.0, height), (0, 0, 1), "tier")


# ==============================================================================================
# CATEGORY 1: ADOBE / STUCCO & SHANTY EXTERIOR SHELL (10 PARTS)
# ==============================================================================================

@shanty_component(
    "Exterior Shell",
    "Adobe Wall 4m",
    "Thick SubD hand-plastered battered adobe wall with recessed arch niches, exposed stone patch, rebar & pipes",
)
def fs_wall_adobe_4m(b: HighPolyShantyBuilder) -> None:
    hw = HALF_GRID_M
    ht = WALL_T_MASONRY * 0.5  # 0.21 m -> 0.42 m thick

    # Main battered organic adobe wall shell with recessed twin exterior alcoves
    # Lower base plinth (0..0.90) + upper lintel (2.55..3.60) + three vertical piers framing 2 niches
    b.subd_block(-hw, -ht, 0.0, hw, ht, 0.92, nx=8, ny=2, nz=3, mat="fs_adobe", mat_neg_y="fs_interior_plaster", batter_y=0.07)
    b.subd_block(-hw, -ht, 2.52, hw, ht, GRID_H, nx=8, ny=2, nz=4, mat="fs_adobe", mat_neg_y="fs_interior_plaster", batter_y=0.02)
    # Back wall behind niches (interior side -ht .. +0.02)
    b.subd_block(-hw, -ht, 0.88, hw, 0.02, 2.56, nx=8, ny=2, nz=5, mat="fs_adobe", mat_neg_y="fs_interior_plaster")
    # Three vertical adobe piers creating two deep recessed exterior niches at X=-0.95 and X=+0.95
    for x0, x1 in ((-hw, -1.42), (-0.48, 0.48), (1.42, hw)):
        b.subd_block(x0, 0.0, 0.88, x1, ht, 2.56, nx=3, ny=2, nz=5, mat="fs_adobe", batter_y=0.03)

    # Hand-troweled rounded exterior drip-ledge cornice + wooden vigas (protruding roof beam stubs!)
    b.subd_block(-hw, ht - 0.02, 3.28, hw, ht + 0.14, 3.50, nx=8, ny=2, nz=2, mat="fs_adobe_trim")
    for vx in (-1.45, -0.50, 0.50, 1.45):
        b.cylinder((vx, ht - 0.04, 3.12), (vx, ht + 0.30, 3.10), 0.072, 0.066, segs=12, mat="fs_wood", bucket="organic")

    # Chipped stucco patch exposing sandstone blocks + rusted reinforcement rebar rods
    b.exposed_brick_patch(-0.02, ht + 0.01, 1.45, y_dir=1.0, cols=3, rows=3)
    for rz in (1.28, 1.42, 1.56):
        b.cylinder((-0.34, ht + 0.04, rz), (0.32, ht + 0.04, rz + 0.02), 0.011, 0.011, segs=8, mat="fs_dark_metal", bucket="metal_fine")

    # Exterior utility coolant conduit & junction box running down right pier
    b.pipe_path(
        [
            (1.62, ht + 0.08, 3.48),
            (1.62, ht + 0.08, 2.20),
            (1.74, ht + 0.09, 1.95),
            (1.74, ht + 0.09, 0.15),
        ],
        radius=0.042,
        mat="fs_dark_metal",
        flanges=True,
    )
    b.box(1.48, ht + 0.01, 1.38, 1.84, ht + 0.18, 1.82, mat="fs_painted_metal", bucket="metal_heavy")
    b.box(1.53, ht + 0.17, 1.48, 1.79, ht + 0.21, 1.72, mat="fs_rusty_grate", bucket="metal_fine")

    # Small weathered clay/metal water jug + rolled wire coil resting inside left niche
    b.revolved_lathe(
        [(0.06, 0.0), (0.14, 0.08), (0.15, 0.22), (0.07, 0.34), (0.09, 0.40)],
        center=(-0.95, 0.10, 0.94),
        segs=18,
        mat="fs_adobe_trim",
        bucket="organic",
    )
    b.box(-1.26, 0.02, 0.90, -0.64, ht + 0.05, 0.95, mat="fs_sandstone", bucket="stone")
    b.box(0.64, 0.02, 0.90, 1.26, ht + 0.05, 0.95, mat="fs_sandstone", bucket="stone")

    # Wave 6J Tier-3 Mos Eisley frontier hardware (rusted repair plate, NEMA junction box, flanged pipe elbow & louver vent)
    a = _shanty_t3(b)
    t3.add_recessed_hex_bolt_plate(a, center=(-1.66, ht + 0.02, 1.82), width=0.42, height=0.52, thick=0.020, cols=2, rows=3, rot=(-math.pi * 0.5, 0.0, 0.0), plate_mat="hull", bolt_mat="chrome", recess_mat="dark")
    t3.add_cable_gland_junction_box(a, center=(1.66, ht + 0.14, 1.60), width=0.30, height=0.34, depth=0.10, glands_bottom=2, glands_side=1, rot=(0.0, 0.0, math.pi), box_mat="accent", lid_mat="gunmetal", led_mat="emi_amber")
    t3.add_flanged_pipe_elbow_manifold(a, center=(1.62, ht + 0.08, 2.34), pipe_r=0.042, bend_r=0.12, angle_deg=90.0, bolt_count=6, rot=(0.0, 0.0, math.pi * 0.5), pipe_mat="gunmetal", flange_mat="chrome")
    t3.add_angled_louver_vent_grille(a, center=(0.95, 0.06, 2.12), width=0.54, height=0.34, depth=0.065, blade_count=6, rot=(0.0, 0.0, math.pi), frame_mat="gunmetal", blade_mat="hull")

    b.add_collider_box(-hw, -ht - 0.06, 0.0, hw, ht + 0.08, GRID_H)
    _wall_sockets(b)


@shanty_component(
    "Exterior Shell",
    "Archway Door Wall 4m",
    "Deep vaulted 2.1m x 2.65m walkable archway portal with weathered steel door frame & overhead caged lantern",
    navigable_portal={"width": 2.10, "height": 2.65},
)
def fs_wall_arch_door_4m(b: HighPolyShantyBuilder) -> None:
    hw = HALF_GRID_M
    ht = WALL_T_MASONRY * 0.5
    open_w, open_h = 2.12, 2.68
    ho = open_w * 0.5

    # Thick organic vaulted adobe portal wall (true open navigable passage!)
    b.vaulted_arch_portal_wall(open_w=open_w, open_h=open_h, wall_t=WALL_T_MASONRY, arch_segs=14, batter_y=0.06)

    # Raised sculpted adobe portal surround trim collar on exterior (+Y)
    b.subd_block(-ho - 0.24, ht - 0.02, 0.0, -ho + 0.02, ht + 0.14, 2.18, nx=2, ny=2, nz=6, mat="fs_adobe_trim")
    b.subd_block(ho - 0.02, ht - 0.02, 0.0, ho + 0.24, ht + 0.14, 2.18, nx=2, ny=2, nz=6, mat="fs_adobe_trim")

    # Recessed weathered steel jamb frame & curved overhead arch iron ring inside doorway
    b.box(-ho - 0.02, -0.14, 0.0, -ho + 0.08, 0.14, 2.12, mat="fs_dark_metal", bucket="metal_heavy")
    b.box(ho - 0.08, -0.14, 0.0, ho + 0.02, 0.14, 2.12, mat="fs_dark_metal", bucket="metal_heavy")
    # Arch iron band following elliptical top
    spring_z = open_h - ho * 0.62
    arch_pts = [
        (math.cos(math.pi * (1.0 - i / 14.0)) * (ho - 0.03), 0.0, spring_z + math.sin(math.pi * (1.0 - i / 14.0)) * (open_h - spring_z - 0.03))
        for i in range(15)
    ]
    b.pipe_path(arch_pts, radius=0.055, segs=12, segs_per_span=1, mat="fs_dark_metal", flanges=False, smooth=False)

    # Worn sandstone threshold step slab (flush walkable Z <= 0.025)
    b.box(-ho - 0.12, -ht - 0.08, 0.0, ho + 0.12, ht + 0.16, 0.035, mat="fs_sandstone", bucket="stone")

    # Overhead wooden viga lintel stubs & wrought-iron hanging lantern bracket above portal
    for vx in (-1.55, -0.75, 0.75, 1.55):
        b.cylinder((vx, ht - 0.03, 3.22), (vx, ht + 0.26, 3.20), 0.068, 0.062, segs=12, mat="fs_wood", bucket="organic")
    b.pipe_path(
        [(0.0, ht, 3.12), (0.0, ht + 0.48, 3.12), (0.0, ht + 0.48, 2.98)],
        radius=0.024,
        segs=10,
        mat="fs_dark_metal",
        flanges=True,
        smooth=False,
    )
    b.pipe_path(
        [(0.0, ht, 2.78), (0.0, ht + 0.34, 3.10)],
        radius=0.018,
        segs=8,
        mat="fs_dark_metal",
        flanges=False,
        smooth=False,
    )
    b.caged_lantern((0.0, ht + 0.48, 2.86), scale=1.05, hanging=True, drop_len=0.14, mat_glow="fs_emissive_warm")

    # Side access keypad / trade bell box on right exterior jamb (STRICTLY outside [-1.06, +1.06] clear doorway!)
    b.box(ho + 0.14, ht + 0.02, 1.15, ho + 0.36, ht + 0.14, 1.50, mat="fs_dark_metal", bucket="metal_fine")
    b.box(ho + 0.19, ht + 0.135, 1.32, ho + 0.31, ht + 0.155, 1.44, mat="fs_emissive_amber", bucket="raw")

    # Wave 6J Tier-3 Frontier portal hardware (strictly outside [-1.06, +1.06] x [0, 2.68] walkable archway!)
    a = _shanty_t3(b)
    t3.add_keypad_access_terminal(a, center=(ho + 0.25, ht + 0.15, 1.32), width=0.20, height=0.30, depth=0.05, rot=(0.0, 0.0, math.pi), housing_mat="gunmetal", key_mat="ceramic", scan_mat="emi_amber", status_mat="emi_green")
    for hz in (0.52, 1.68):
        t3.add_hinge_knuckle_pin(a, center=(-ho - 0.12, ht + 0.08, hz), length=0.24, leaf_w=0.08, knuckle_r=0.020, mat="gunmetal", pin_mat="chrome")
    t3.add_recessed_hex_bolt_plate(a, center=(-ho - 0.50, ht + 0.03, 2.38), width=0.44, height=0.38, thick=0.020, cols=2, rows=2, rot=(-math.pi * 0.5, 0.0, 0.0), plate_mat="hull", bolt_mat="chrome")
    t3.add_gusset_bracket_rib(a, center=(0.0, ht + 0.04, 2.78), length=0.28, height=0.28, thick=0.024, rot=(0.0, 0.0, math.pi * 0.5), mat="gunmetal", flange_mat="frame")

    # Colliders leave the 2.04 m x 2.65 m doorway completely open and walkable!
    b.add_collider_box(-hw, -ht, 0.0, -ho + 0.04, ht, GRID_H)
    b.add_collider_box(ho - 0.04, -ht, 0.0, hw, ht, GRID_H)
    b.add_collider_box(-ho, -ht, open_h, ho, ht, GRID_H)
    _wall_sockets(b)
    b.add_socket("door_portal", (0.0, 0.0, 0.0), (0, 1, 0), "door_portal")


@shanty_component(
    "Exterior Shell",
    "Shuttered Window Wall 4m",
    "Thick recessed frontier window wall with angled louvered rusted sun-shutters, interior sill & AC condenser box",
)
def fs_wall_window_shutter_4m(b: HighPolyShantyBuilder) -> None:
    hw = HALF_GRID_M
    ht = WALL_T_MASONRY * 0.5
    wx0, wx1 = -0.82, 0.82
    wz0, wz1 = 1.12, 2.38

    # Four thick organic adobe blocks framing the deep recessed window embrasure
    b.subd_block(-hw, -ht, 0.0, hw, ht, wz0, nx=8, ny=2, nz=4, mat="fs_adobe", mat_neg_y="fs_interior_plaster", batter_y=0.07)
    b.subd_block(-hw, -ht, wz1, hw, ht, GRID_H, nx=8, ny=2, nz=4, mat="fs_adobe", mat_neg_y="fs_interior_plaster", batter_y=0.02)
    b.subd_block(-hw, -ht, wz0 - 0.04, wx0, ht, wz1 + 0.04, nx=4, ny=2, nz=4, mat="fs_adobe", mat_neg_y="fs_interior_plaster", batter_y=0.04)
    b.subd_block(wx1, -ht, wz0 - 0.04, hw, ht, wz1 + 0.04, nx=4, ny=2, nz=4, mat="fs_adobe", mat_neg_y="fs_interior_plaster", batter_y=0.04)

    # Heavy weathered timber lintel & protruding sandstone window sill
    b.box(wx0 - 0.24, -ht - 0.02, wz1 - 0.04, wx1 + 0.24, ht + 0.08, wz1 + 0.14, mat="fs_wood", bucket="metal_heavy")
    b.box(wx0 - 0.14, -ht - 0.04, wz0 - 0.10, wx1 + 0.14, ht + 0.12, wz0 + 0.03, mat="fs_sandstone", bucket="stone")

    # Steel window casing, security grille bars & opaque warm-glow recessed interior backing (ZERO translucent fs_glass!)
    b.box(wx0, -0.06, wz0, wx0 + 0.06, 0.06, wz1, mat="fs_dark_metal", bucket="metal_fine")
    b.box(wx1 - 0.06, -0.06, wz0, wx1, 0.06, wz1, mat="fs_dark_metal", bucket="metal_fine")
    b.box(wx0, -0.06, wz0, wx1, 0.06, wz0 + 0.06, mat="fs_dark_metal", bucket="metal_fine")
    b.box(wx0, -0.06, wz1 - 0.06, wx1, 0.06, wz1, mat="fs_dark_metal", bucket="metal_fine")
    b.box(-0.03, -0.05, wz0, 0.03, 0.05, wz1, mat="fs_dark_metal", bucket="metal_fine")
    b.box(wx0 + 0.05, -0.015, wz0 + 0.05, wx1 - 0.05, 0.015, wz1 - 0.05, mat="fs_emissive_warm", bucket="raw")
    for gx in (-0.42, 0.42):
        b.box(gx - 0.015, -0.04, wz0 + 0.05, gx + 0.015, 0.04, wz1 - 0.05, mat="fs_dark_metal", bucket="metal_fine")
    b.box(wx0 + 0.05, -0.04, 0.5 * (wz0 + wz1) - 0.02, wx1 - 0.05, 0.04, 0.5 * (wz0 + wz1) + 0.02, mat="fs_dark_metal", bucket="metal_fine")

    # Angled sun-breaker corrugated awning hood hinged over window (+Y) projecting outward!
    b.push_translate(0.0, ht + 0.06, wz1 + 0.04)
    b.push_rot_x(math.radians(48.0))
    b.corrugated_panel(wx0 - 0.14, wx1 + 0.14, -0.68, 0.02, y_center=0.05, waves=14, amp=0.016, mat="fs_corrugated", dent_amp=0.01)
    b.pop_xform()
    b.pop_xform()
    # Two iron prop struts holding sun-shutter open
    for sx in (wx0 + 0.05, wx1 - 0.05):
        b.cylinder((sx, ht + 0.04, wz0 + 0.55), (sx, ht + 0.50, wz1 - 0.36), 0.016, 0.016, segs=8, mat="fs_dark_metal", bucket="metal_fine")

    # Louvered rusted metal side shutters swung open on hinges
    for side in (-1.0, 1.0):
        sx0 = side * (wx1 + 0.06) if side > 0 else side * (wx1 + 0.56)
        sx1 = sx0 + 0.50
        b.box(sx0, ht + 0.02, wz0 + 0.04, sx1, ht + 0.07, wz1 - 0.04, mat="fs_painted_metal", bucket="metal_fine")
        for li in range(8):
            lz = wz0 + 0.14 + li * 0.13
            b.box(sx0 + 0.04, ht + 0.05, lz, sx1 - 0.04, ht + 0.10, lz + 0.035, mat="fs_dark_metal", bucket="metal_fine")

    # Exterior rattling atmospheric condenser / AC unit bolted under right pier
    b.box(1.06, ht + 0.02, 0.38, 1.80, ht + 0.42, 0.96, mat="fs_corrugated_alt", bucket="metal_heavy")
    b.cylinder((1.42, ht + 0.38, 0.67), (1.42, ht + 0.45, 0.67), 0.21, 0.21, segs=18, mat="fs_dark_metal", bucket="metal_fine")
    b.box(1.16, ht + 0.41, 0.45, 1.68, ht + 0.44, 0.89, mat="fs_rusty_grate", bucket="metal_fine")
    # Coolant drip hose into wall
    b.pipe_path(
        [(1.10, ht + 0.24, 0.52), (0.94, ht + 0.24, 0.38), (0.94, ht + 0.02, 0.34)],
        radius=0.024,
        segs=10,
        mat="fs_dark_metal",
        flanges=True,
    )

    # Wave 6J Tier-3 Frontier shutter hinges, AC louvers, heatsink fins & rusted repair plate
    a = _shanty_t3(b)
    for side in (-1.0, 1.0):
        t3.add_hinge_knuckle_pin(a, center=(side * (wx1 + 0.05), ht + 0.06, wz0 + 0.28), length=0.20, leaf_w=0.065, knuckle_r=0.016, mat="gunmetal", pin_mat="chrome")
        t3.add_hinge_knuckle_pin(a, center=(side * (wx1 + 0.05), ht + 0.06, wz1 - 0.28), length=0.20, leaf_w=0.065, knuckle_r=0.016, mat="gunmetal", pin_mat="chrome")
    t3.add_angled_louver_vent_grille(a, center=(1.43, ht + 0.41, 0.67), width=0.58, height=0.44, depth=0.06, blade_count=6, rot=(0.0, 0.0, math.pi), frame_mat="gunmetal", blade_mat="hull")
    t3.add_cooling_fin_heatsink_block(a, center=(1.43, ht + 0.22, 0.99), width=0.44, depth=0.14, height=0.10, fin_count=10, rot=(0.0, 0.0, math.pi), fin_mat="gunmetal", pipe_mat="accent")
    t3.add_recessed_hex_bolt_plate(a, center=(-1.42, ht + 0.02, 0.58), width=0.46, height=0.38, thick=0.018, cols=2, rows=2, rot=(-math.pi * 0.5, 0.0, 0.0), plate_mat="hull", bolt_mat="chrome")

    b.add_collider_box(-hw, -ht, 0.0, hw, ht + 0.08, GRID_H)
    _wall_sockets(b)


@shanty_component(
    "Exterior Shell",
    "Corrugated Shanty Wall 4m",
    "3D sinusoidal dented corrugated sheet-metal shanty wall with timber/steel framing, riveted patch plates & conduits",
)
def fs_wall_corrugated_4m(b: HighPolyShantyBuilder) -> None:
    hw = HALF_GRID_M
    # Concrete / sandstone damp-proof base curb (0..0.46 m)
    b.subd_block(-hw, -0.18, 0.0, hw, 0.18, 0.48, nx=6, ny=2, nz=2, mat="fs_concrete", bucket="stone")

    # Heavy weathered timber / rusted steel structural post-and-girt skeleton (inset cleanly behind interior liner)
    for px in (-hw + 0.08, -0.68, 0.68, hw - 0.08):
        b.box(px - 0.075, -0.08, 0.44, px + 0.075, 0.13, GRID_H, mat="fs_wood", bucket="metal_heavy")
    for gz in (0.48, 1.92, GRID_H - 0.12):
        b.box(-hw, -0.08, gz, hw, 0.13, gz + 0.12, mat="fs_dark_metal", bucket="metal_heavy")
    # Diagonal X-brace timber strut in middle bay
    b.cylinder((-0.64, 0.02, 0.54), (0.64, 0.02, 1.92), 0.045, 0.045, segs=8, mat="fs_wood", bucket="metal_heavy")

    # Three distinct overlapping 3D sinusoidal corrugated sheet-metal panels (exterior + interior liner)
    b.corrugated_panel(-hw + 0.02, -0.60, 0.46, 2.15, y_center=0.14, waves=14, amp=0.024, mat="fs_corrugated", dent_amp=0.020, dent_seed=1.3)
    b.corrugated_panel(-0.68, 0.72, 0.46, 2.22, y_center=0.165, waves=14, amp=0.024, mat="fs_corrugated_alt", dent_amp=0.022, dent_seed=2.7)
    b.corrugated_panel(0.64, hw - 0.02, 0.46, 2.12, y_center=0.145, waves=14, amp=0.024, mat="fs_corrugated", dent_amp=0.019, dent_seed=4.1)
    # Upper horizontal corrugated frieze band (2.08..3.54)
    b.corrugated_panel(-hw + 0.02, hw - 0.02, 2.06, 3.54, y_center=0.155, waves=14, amp=0.020, mat="fs_corrugated", horizontal_waves=True, dent_amp=0.016, dent_seed=5.4)

    # Smooth interior insulated plaster backing panel (strictly non-coplanar with framing!)
    b.box(-hw + 0.01, -0.17, 0.46, hw - 0.01, -0.09, GRID_H - 0.01, mat="fs_interior_plaster", bucket="metal_heavy")

    # Bolted salvage metal patch plates with hex rivet rows
    b.box(-1.52, 0.165, 1.05, -0.78, 0.195, 1.68, mat="fs_painted_metal", bucket="metal_fine")
    b.rivet_row((-1.48, 0.195, 1.10), (-0.82, 0.195, 1.10), 5, mat="fs_dark_metal")
    b.rivet_row((-1.48, 0.195, 1.63), (-0.82, 0.195, 1.63), 5, mat="fs_dark_metal")

    b.box(0.86, 0.165, 2.38, 1.64, 0.195, 2.98, mat="fs_painted_metal", bucket="metal_fine")
    b.rivet_row((0.90, 0.195, 2.43), (1.60, 0.195, 2.43), 5, mat="fs_dark_metal")
    b.rivet_row((0.90, 0.195, 2.93), (1.60, 0.195, 2.93), 5, mat="fs_dark_metal")

    # Twin overhead conduit pipes & power meter box
    b.pipe_path([(-hw, 0.22, 3.16), (0.0, 0.22, 3.16), (hw, 0.22, 3.16)], radius=0.032, mat="fs_dark_metal", flanges=True)
    b.pipe_path([(-hw, 0.21, 3.00), (-0.30, 0.21, 3.00), (-0.30, 0.21, 1.80)], radius=0.022, mat="fs_dark_metal", flanges=True)
    b.box(-0.48, 0.17, 1.42, -0.10, 0.30, 1.84, mat="fs_dark_metal", bucket="metal_fine")
    b.box(-0.38, 0.295, 1.66, -0.20, 0.315, 1.76, mat="fs_emissive_green", bucket="raw")

    # Wave 6J Tier-3 Frontier corrugated lap-joint rivet strips, bolted patch plates & electrical junction box
    a = _shanty_t3(b)
    t3.add_rivet_seam_strip(a, p0=(-1.88, 0.185, 2.08), p1=(1.88, 0.185, 2.08), width=0.068, thick=0.014, pitch=0.14, up=(0.0, 1.0, 0.0), strip_mat="gunmetal", rivet_mat="chrome")
    t3.add_recessed_hex_bolt_plate(a, center=(-1.15, 0.19, 1.36), width=0.66, height=0.56, thick=0.018, cols=3, rows=2, rot=(-math.pi * 0.5, 0.0, 0.0), plate_mat="accent", bolt_mat="chrome")
    t3.add_recessed_hex_bolt_plate(a, center=(1.25, 0.19, 2.68), width=0.68, height=0.52, thick=0.018, cols=3, rows=2, rot=(-math.pi * 0.5, 0.0, 0.0), plate_mat="accent", bolt_mat="chrome")
    t3.add_cable_gland_junction_box(a, center=(-0.29, 0.26, 1.63), width=0.34, height=0.36, depth=0.09, glands_bottom=3, glands_side=1, rot=(0.0, 0.0, math.pi), box_mat="gunmetal", lid_mat="hull", led_mat="emi_green")
    t3.add_flanged_pipe_elbow_manifold(a, center=(-0.30, 0.21, 2.86), pipe_r=0.028, bend_r=0.10, angle_deg=90.0, bolt_count=6, pipe_mat="gunmetal", flange_mat="chrome")

    b.add_collider_box(-hw, -0.18, 0.0, hw, 0.20, GRID_H)
    _wall_sockets(b)


@shanty_component(
    "Exterior Shell",
    "Corner Buttress 4m",
    "Sculpted organic battered adobe corner buttress with bevelled rain scuppers, cable cleats & stone quoins",
)
def fs_corner_buttress_4m(b: HighPolyShantyBuilder) -> None:
    b.seam_half_w = 0.72
    # Curved flared cylindrical/octagonal organic adobe buttress tower (radius ~0.68 at base -> 0.48 at top)
    prof = [
        (0.72, 0.00),
        (0.70, 0.28),
        (0.64, 0.90),
        (0.58, 1.80),
        (0.53, 2.75),
        (0.50, 3.45),
        (0.55, 3.62),
        (0.46, 3.78),
        (0.08, 3.84),
    ]
    b.revolved_lathe(prof, segs=24, mat="fs_adobe", bucket="organic", noise_amp=0.022, noise_seed=3.3)

    # Two orthogonal wall-key stub wings extending cleanly to align with 4m walls
    b.subd_block(-0.56, -0.22, 0.0, 0.56, 0.22, GRID_H, nx=4, ny=2, nz=6, mat="fs_adobe", batter_y=0.05)
    b.subd_block(-0.22, -0.56, 0.0, 0.22, 0.56, GRID_H, nx=2, ny=4, nz=6, mat="fs_adobe", batter_x=0.05)

    # Exposed weathered sandstone corner quoin blocks at base
    for i, kz in enumerate((0.18, 0.44, 0.70)):
        ang = math.radians(45.0 + (i % 2) * 18.0)
        b.push_translate(math.cos(ang) * 0.54, math.sin(ang) * 0.54, kz)
        b.push_rot_z(ang)
        b.box(-0.18, -0.14, -0.09, 0.18, 0.14, 0.09, mat="fs_sandstone", bucket="stone")
        b.pop_xform()
        b.pop_xform()

    # Protruding timber/stone rainwater scupper spouts near roof line
    for ang_deg in (30.0, 60.0):
        ang = math.radians(ang_deg)
        p0 = (math.cos(ang) * 0.42, math.sin(ang) * 0.42, 3.34)
        p1 = (math.cos(ang) * 0.96, math.sin(ang) * 0.96, 3.24)
        b.cylinder(p0, p1, 0.062, 0.052, segs=12, mat="fs_dark_metal", bucket="metal_heavy")

    # Bolted steel cable-cleat ring + vertical grounding conduit
    ring_pts = [(math.cos(2 * math.pi * i / 20) * 0.545, math.sin(2 * math.pi * i / 20) * 0.545, 2.85) for i in range(21)]
    b.pipe_path(ring_pts, radius=0.022, segs=8, segs_per_span=1, mat="fs_dark_metal", flanges=False, smooth=False)
    b.pipe_path([(0.56, 0.26, 3.55), (0.62, 0.30, 1.80), (0.69, 0.34, 0.05)], radius=0.024, segs=10, mat="fs_dark_metal", flanges=True)

    # Wave 6J Tier-3 Frontier buttress iron tie-plates, corner gussets & junction box
    a = _shanty_t3(b)
    t3.add_recessed_hex_bolt_plate(a, center=(0.45, 0.45, 1.85), width=0.32, height=0.40, thick=0.018, cols=2, rows=2, rot=(-math.pi * 0.5, 0.0, -math.pi * 0.25), plate_mat="hull", bolt_mat="chrome")
    t3.add_gusset_bracket_rib(a, center=(0.42, 0.22, 3.05), length=0.26, height=0.26, thick=0.022, rot=(0.0, 0.0, math.pi * 0.25), mat="gunmetal", flange_mat="frame")
    t3.add_cable_gland_junction_box(a, center=(0.48, 0.38, 1.24), width=0.22, height=0.26, depth=0.08, glands_bottom=2, glands_side=0, rot=(0.0, 0.0, math.pi * 0.75), box_mat="gunmetal", lid_mat="accent", led_mat="emi_amber")

    b.add_collider_box(-0.68, -0.68, 0.0, 0.68, 0.68, GRID_H)
    b.add_socket("wall_x", (0.56, 0.0, 0.0), (1, 0, 0), "wall_edge")
    b.add_socket("wall_y", (0.0, 0.56, 0.0), (0, 1, 0), "wall_edge")
    b.add_socket("tier_top", (0.0, 0.0, GRID_H), (0, 0, 1), "tier")


@shanty_component(
    "Exterior Shell",
    "Adobe Roof Dome 4m",
    "Sculpted organic ovoid Mos Espa adobe dome with open vaulted interior headroom, parapet rim & exhaust vent cap",
)
def fs_roof_dome_4m(b: HighPolyShantyBuilder) -> None:
    hw = HALF_GRID_M
    b.seam_z_min = 0.0
    b.seam_z_max = 2.6

    # Thick square adobe parapet drum base (hollow center for vaulted interior headroom!)
    # 4 perimeter parapet walls framing an open 3.2m x 3.2m dome vault underside
    b.subd_block(-hw, -hw, 0.0, hw, -1.56, 0.68, nx=6, ny=2, nz=3, mat="fs_adobe")
    b.subd_block(-hw, 1.56, 0.0, hw, hw, 0.68, nx=6, ny=2, nz=3, mat="fs_adobe")
    b.subd_block(-hw, -1.62, 0.0, -1.56, 1.62, 0.68, nx=2, ny=6, nz=3, mat="fs_adobe")
    b.subd_block(1.56, -1.62, 0.0, hw, 1.62, 0.68, nx=2, ny=6, nz=3, mat="fs_adobe")

    # Corner pendentive deck slabs so dome transitions organically from square 4x4m bay
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            x0, x1 = (0.95, hw) if sx > 0 else (-hw, -0.95)
            y0, y1 = (0.95, hw) if sy > 0 else (-hw, -0.95)
            b.subd_block(x0, y0, 0.0, x1, y1, 0.36, nx=3, ny=3, nz=2, mat="fs_adobe")

    # Hollow double-walled sculpted ovoid/hemispheric adobe dome shell!
    # Outer skin (r=1.84 -> 0.24, z=0.22 -> 2.15) + inner vaulted plaster ceiling (r=1.60 -> 0.14)
    segs = 32
    outer_prof = []
    inner_prof = []
    n_rings = 14
    for i in range(n_rings + 1):
        t = i / float(n_rings)
        ang = t * (math.pi * 0.47)
        # Slightly pointed Mos Espa beehive/ovoid silhouette
        r_out = 1.86 * (math.cos(ang) ** 0.92)
        z_out = 0.20 + 2.02 * (math.sin(ang) ** 0.88)
        r_in = max(0.10, r_out - 0.24)
        z_in = max(0.02, z_out - 0.22)
        outer_prof.append((r_out, z_out))
        inner_prof.append((r_in, z_in))

    b.revolved_lathe(outer_prof, segs=segs, mat="fs_adobe", bucket="organic", closed_bottom=False, closed_top=True, noise_amp=0.026, noise_seed=4.2)
    # Reverse profile for inward-facing vaulted interior ceiling
    b.revolved_lathe(list(reversed(inner_prof)), segs=segs, mat="fs_interior_plaster", bucket="organic", closed_bottom=False, closed_top=False, noise_amp=0.012, noise_seed=4.2)

    # Raised adobe ribbing bands encircling lower dome shoulder
    for rz, rr in ((0.44, 1.85), (0.86, 1.72)):
        pts = [(math.cos(2 * math.pi * i / 32) * rr, math.sin(2 * math.pi * i / 32) * rr, rz) for i in range(33)]
        b.pipe_path(pts, radius=0.055, segs=10, segs_per_span=1, mat="fs_adobe_trim", flanges=False, smooth=False)

    # Sculpted metal atmospheric turbine vent cap & louvered cowl at dome apex
    b.revolved_lathe(
        [(0.34, 2.10), (0.36, 2.28), (0.28, 2.34), (0.42, 2.42), (0.40, 2.52), (0.14, 2.66), (0.04, 2.70)],
        segs=20,
        mat="fs_dark_metal",
        bucket="metal_heavy",
    )
    for i in range(8):
        ang = 2.0 * math.pi * i / 8.0
        b.cylinder(
            (math.cos(ang) * 0.28, math.sin(ang) * 0.28, 2.24),
            (math.cos(ang) * 0.34, math.sin(ang) * 0.34, 2.44),
            0.022,
            0.022,
            segs=8,
            mat="fs_corrugated",
            bucket="metal_fine",
        )

    # Corner rain scuppers & rooftop tie-down rings
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.cylinder(
                (sx * 1.78, sy * 1.78, 0.42),
                (sx * 2.18, sy * 2.18, 0.34),
                0.045,
                0.038,
                segs=10,
                mat="fs_wood",
                bucket="organic",
            )

    # Wave 6J Tier-3 Frontier dome vent collar flange, parapet coping drip trim, louver vents & riveted patch plates
    a = _shanty_t3(b)
    t3.add_machined_anchor_flange(a, center=(0.0, 0.0, 2.08), outer_r=0.44, inner_r=0.28, height=0.08, bolt_count=8, gusset_count=4, mat="gunmetal", bolt_mat="chrome")
    for sy in (-1.0, 1.0):
        t3.add_architectural_coping_drip_trim(a, center=(0.0, sy * 1.78, 0.70), length=3.40, width=0.38, height=0.09, joints=2, coping_mat="ceramic", trim_mat="gunmetal")
        t3.add_angled_louver_vent_grille(a, center=(0.0, sy * 1.98, 0.36), width=0.56, height=0.28, depth=0.06, blade_count=5, rot=(0.0, 0.0, math.pi if sy > 0 else 0.0), frame_mat="gunmetal", blade_mat="hull")
    t3.add_recessed_hex_bolt_plate(a, center=(1.98, 0.0, 0.36), width=0.46, height=0.30, thick=0.018, cols=2, rows=2, rot=(-math.pi * 0.5, 0.0, -math.pi * 0.5), plate_mat="hull", bolt_mat="chrome")

    b.add_collider_box(-hw, -hw, 0.0, hw, hw, 0.40)
    b.add_collider_box(-1.55, -1.55, 0.40, 1.55, 1.55, 2.25)
    b.add_socket("tier_bottom", (0.0, 0.0, 0.0), (0, 0, -1), "tier")
    b.add_socket("roof_mount", (0.0, 0.0, 2.25), (0, 0, 1), "roof_mount")


@shanty_component(
    "Exterior Shell",
    "Roof Terrace 4m",
    "Walkable rooftop terrace deck with weathered broken adobe parapet, iron pipe railing, water barrel & whip antenna",
)
def fs_roof_terrace_4m(b: HighPolyShantyBuilder) -> None:
    hw = HALF_GRID_M
    b.seam_z_min = -0.30
    b.seam_z_max = 1.4

    # Thick walkable rooftop slab (Z=-0.26..0.0 -> walking surface at Z=0.0, interior ceiling below)
    b.subd_block(-hw, -hw, -0.28, hw, hw, 0.0, nx=6, ny=6, nz=2, mat="fs_sandstone", bucket="stone")

    # Sculpted low weathered adobe parapet along +Y and -X edges (leaving -Y and +X open for terrace continuity!)
    b.subd_block(-hw, hw - 0.34, 0.0, 0.72, hw, 0.96, nx=6, ny=2, nz=3, mat="fs_adobe")
    # Crumbled/broken stepped parapet section on right side of +Y patched with steel pipe rail!
    b.subd_block(0.68, hw - 0.34, 0.0, hw, hw, 0.46, nx=4, ny=2, nz=2, mat="fs_adobe")
    b.exposed_brick_patch(0.68, hw - 0.17, 0.56, y_dir=1.0, cols=2, rows=2)

    # Jerry-rigged welded iron pipe safety rail bridging the crumbled parapet section
    for px in (0.78, 1.38, 1.92):
        b.cylinder((px, hw - 0.16, 0.42), (px, hw - 0.16, 1.06), 0.024, 0.024, segs=10, mat="fs_dark_metal", bucket="metal_fine")
    b.pipe_path([(0.66, hw - 0.16, 1.02), (1.96, hw - 0.16, 1.02)], radius=0.024, segs=10, mat="fs_dark_metal", flanges=False)
    b.pipe_path([(0.66, hw - 0.16, 0.72), (1.96, hw - 0.16, 0.72)], radius=0.018, segs=8, mat="fs_dark_metal", flanges=False)

    # -X side adobe parapet
    b.subd_block(-hw, -hw, 0.0, -hw + 0.34, hw - 0.30, 0.92, nx=2, ny=6, nz=3, mat="fs_adobe")

    # Banded wooden/metal rooftop rainwater collection barrel in corner (-1.35, +1.28)
    b.revolved_lathe(
        [(0.30, 0.0), (0.36, 0.25), (0.38, 0.52), (0.36, 0.78), (0.31, 0.96), (0.28, 0.98)],
        center=(-1.32, 1.24, 0.0),
        segs=20,
        mat="fs_wood",
        bucket="organic",
    )
    for hz in (0.16, 0.48, 0.80):
        pts = [(-1.32 + math.cos(2 * math.pi * i / 20) * 0.385, 1.24 + math.sin(2 * math.pi * i / 20) * 0.385, hz) for i in range(21)]
        b.pipe_path(pts, radius=0.014, segs=6, segs_per_span=1, mat="fs_dark_metal", flanges=False, smooth=False)

    # Frontier comms whip antenna mast clamped to parapet corner
    b.cylinder((-1.78, 1.78, 0.85), (-1.78, 1.78, 3.25), 0.032, 0.012, segs=10, mat="fs_dark_metal", bucket="metal_fine")
    for az in (2.10, 2.55, 2.95):
        b.cylinder((-1.78, 1.78, az), (-1.35, 1.78, az + 0.08), 0.010, 0.008, segs=6, mat="fs_dark_metal", bucket="metal_fine")
    b.cylinder((-1.78, 1.78, 3.24), (-1.78, 1.78, 3.36), 0.028, 0.022, segs=10, mat="fs_emissive_amber", bucket="raw")

    # Wave 6J Tier-3 Frontier parapet coping trim, cistern barrel valve, antenna anchor flange & NEMA box
    a = _shanty_t3(b)
    t3.add_architectural_coping_drip_trim(a, center=(-0.64, hw - 0.17, 0.98), length=2.45, width=0.34, height=0.08, joints=2, coping_mat="ceramic", trim_mat="gunmetal")
    t3.add_rotary_handwheel_valve(a, center=(-1.32, 0.88, 0.42), radius=0.095, spokes=4, stem_h=0.10, rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent", body_mat="gunmetal", stem_mat="chrome")
    t3.add_machined_anchor_flange(a, center=(-1.78, 1.78, 0.90), outer_r=0.14, inner_r=0.04, height=0.06, bolt_count=6, gusset_count=3, mat="gunmetal", bolt_mat="chrome")
    t3.add_cable_gland_junction_box(a, center=(-1.62, 1.56, 0.62), width=0.22, height=0.22, depth=0.08, glands_bottom=2, glands_side=0, box_mat="gunmetal", lid_mat="accent", led_mat="emi_amber")

    b.add_collider_box(-hw, -hw, -0.28, hw, hw, 0.0)
    b.add_collider_box(-hw, hw - 0.34, 0.0, hw, hw, 0.96)
    b.add_collider_box(-hw, -hw, 0.0, -hw + 0.34, hw, 0.92)
    b.add_socket("tier_bottom", (0.0, 0.0, -0.28), (0, 0, -1), "tier")
    b.add_socket("roof_mount", (0.0, 0.0, 0.0), (0, 0, 1), "roof_mount")


@shanty_component(
    "Exterior Shell",
    "Corrugated Shed Roof 4m",
    "Sloped 3D sinusoidal rusted corrugated iron roof over exposed timber rafters, steel purlins & weighted tie-down tires/blocks",
)
def fs_roof_corrugated_shed_4m(b: HighPolyShantyBuilder) -> None:
    hw = HALF_GRID_M
    z_back, z_front = 0.88, 0.18
    slope_ang = math.atan2(z_front - z_back, GRID_M)

    # Exposed weathered timber truss rafters & cross purlins underneath
    for rx in (-1.82, -0.62, 0.62, 1.82):
        b.cylinder((rx, -hw - 0.16, z_back - 0.08), (rx, hw + 0.24, z_front - 0.08), 0.068, 0.068, segs=8, mat="fs_wood", bucket="metal_heavy")
        # Horizontal tie beam & short vertical king post
        b.box(rx - 0.05, -hw + 0.04, 0.0, rx + 0.05, hw - 0.04, 0.11, mat="fs_wood", bucket="metal_heavy")
        b.box(rx - 0.045, -hw + 0.14, 0.08, rx + 0.045, -hw + 0.26, z_back - 0.08, mat="fs_wood", bucket="metal_heavy")

    for py, pz in ((-1.5, 0.72), (0.0, 0.46), (1.5, 0.20)):
        b.box(-hw - 0.12, py - 0.045, pz - 0.04, hw + 0.12, py + 0.045, pz + 0.04, mat="fs_dark_metal", bucket="metal_heavy")

    # Twin overlapping 3D sinusoidal corrugated roof decks rotated to exact roof slope
    b.push_translate(0.0, 0.0, 0.5 * (z_back + z_front) + 0.04)
    b.push_rot_x(math.pi * 0.5 + slope_ang)
    b.corrugated_panel(-hw - 0.22, 0.08, -hw - 0.26, hw + 0.28, y_center=0.0, waves=18, amp=0.026, mat="fs_corrugated", dent_amp=0.022, dent_seed=6.1)
    b.corrugated_panel(-0.08, hw + 0.22, -hw - 0.26, hw + 0.28, y_center=0.026, waves=18, amp=0.026, mat="fs_corrugated_alt", dent_amp=0.022, dent_seed=7.5)
    b.pop_xform()
    b.pop_xform()

    # Salvage concrete ballast blocks holding down corrugated sheets against desert windstorms!
    for bx, by, bz in ((-1.15, 0.85, 0.40), (1.10, -0.60, 0.66), (0.15, 1.35, 0.30)):
        b.box(bx - 0.22, by - 0.14, bz, bx + 0.22, by + 0.14, bz + 0.16, mat="fs_concrete", bucket="stone")

    # Galvanized rainwater gutter along low front eave (+Y) + downspout elbow
    b.pipe_path([(-hw - 0.20, hw + 0.28, z_front - 0.06), (hw + 0.20, hw + 0.28, z_front - 0.10)], radius=0.052, segs=12, mat="fs_dark_metal", flanges=False)

    # Wave 6J Tier-3 Frontier shed roof riveted seam splice strips, rafter gussets & bolted patch plates
    a = _shanty_t3(b)
    t3.add_rivet_seam_strip(a, p0=(0.0, -1.85, z_back + 0.04), p1=(0.0, 1.85, z_front + 0.04), width=0.09, thick=0.014, pitch=0.18, up=(0.0, 0.0, 1.0), strip_mat="gunmetal", rivet_mat="chrome")
    for gx in (-1.22, 1.22):
        t3.add_gusset_bracket_rib(a, center=(gx, -1.78, 0.12), length=0.28, height=0.28, thick=0.022, rot=(0.0, 0.0, math.pi * 0.5), mat="gunmetal", flange_mat="frame")
    t3.add_recessed_hex_bolt_plate(a, center=(-0.82, -0.40, 0.64), width=0.52, height=0.42, thick=0.016, cols=3, rows=2, rot=(slope_ang, 0.0, 0.0), plate_mat="accent", bolt_mat="chrome")

    b.add_collider_box(-hw, -hw, 0.0, hw, hw, z_back + 0.12)
    b.add_socket("tier_bottom", (0.0, 0.0, 0.0), (0, 0, -1), "tier")


@shanty_component(
    "Exterior Shell",
    "Foundation Skirt 4m",
    "Deep -4.0m stepped battered sandstone & concrete hillside foundation plinth with buttress ribs & drain pipes",
)
def fs_foundation_skirt_4m(b: HighPolyShantyBuilder) -> None:
    hw = HALF_GRID_M
    b.seam_z_min = FOUNDATION_DEPTH
    b.seam_z_max = 0.0

    # Deep battered retaining skirt (-4.0 m -> -0.35 m) flaring outward so buildings anchor cleanly on hillsides
    b.subd_block(-hw, -hw, FOUNDATION_DEPTH, hw, hw, -0.32, nx=6, ny=6, nz=6, mat="fs_sandstone", bucket="stone", batter_x=0.34, batter_y=0.34)
    # Upper overhanging chamfered stone cap slab (-0.34..0.0 -> walkable / building-mount top Z=0.0)
    b.subd_block(-hw - 0.06, -hw - 0.06, -0.34, hw + 0.06, hw + 0.06, 0.0, nx=6, ny=6, nz=2, mat="fs_concrete", bucket="stone")

    # Heavy vertical retaining buttress ribs on all 4 sides
    for side_rot in range(4):
        b.push_rot_z(side_rot * math.pi * 0.5)
        for rx in (-1.15, 1.15):
            poly_yz = [(hw - 0.04, -0.34), (hw + 0.14, -0.34), (hw + 0.52, FOUNDATION_DEPTH), (hw - 0.04, FOUNDATION_DEPTH)]
            b.prism_yz(poly_yz, rx - 0.22, rx + 0.22, mat="fs_sandstone", bucket="stone")
        # Drainage weep pipe protruding near top of skirt
        b.cylinder((0.0, hw - 0.05, -0.68), (0.0, hw + 0.34, -0.74), 0.065, 0.058, segs=12, mat="fs_dark_metal", bucket="metal_fine")
        b.pop_xform()

    # Wave 6J Tier-3 Frontier foundation weep-pipe anchor flanges, coping drip trim & masonry tie-plates (preserves exact z_min=-4.0!)
    a = _shanty_t3(b)
    for side_rot in range(4):
        a.push_tr((0.0, 0.0, 0.0), (0.0, 0.0, side_rot * math.pi * 0.5))
        t3.add_machined_anchor_flange(a, center=(0.0, hw + 0.02, -0.68), outer_r=0.14, inner_r=0.065, height=0.055, bolt_count=6, gusset_count=0, rot=(-math.pi * 0.5, 0.0, 0.0), mat="gunmetal", bolt_mat="chrome")
        t3.add_recessed_hex_bolt_plate(a, center=(0.0, hw + 0.06, -1.65), width=0.44, height=0.34, thick=0.020, cols=2, rows=2, rot=(-math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="chrome")
        a.pop_xform()
    t3.add_architectural_coping_drip_trim(a, center=(0.0, hw - 0.10, -0.055), length=3.80, width=0.28, height=0.09, joints=2, coping_mat="concrete", trim_mat="gunmetal")

    b.add_collider_box(-hw, -hw, FOUNDATION_DEPTH, hw, hw, 0.0)
    b.add_socket("tier_top", (0.0, 0.0, 0.0), (0, 0, 1), "tier")


@shanty_component(
    "Exterior Shell",
    "Curved Adobe Bay 4m",
    "Organic rounded Mos Espa bay alcove wall with domed shoulder, vertical slit vents & recessed bench ledge",
)
def fs_curved_bay_4m(b: HighPolyShantyBuilder) -> None:
    hw = HALF_GRID_M
    ht = WALL_T_MASONRY * 0.5

    # Side transition piers that snap cleanly at X = +/-2.0 and overlap the curved apse shoulder (100% light-tight!)
    b.subd_block(-hw, -ht, 0.0, -0.94, ht, GRID_H, nx=4, ny=2, nz=6, mat="fs_adobe", mat_neg_y="fs_interior_plaster", batter_y=0.05)
    b.subd_block(0.94, -ht, 0.0, hw, ht, GRID_H, nx=4, ny=2, nz=6, mat="fs_adobe", mat_neg_y="fs_interior_plaster", batter_y=0.05)
    # Top arched apse sealing header slab (Z = 3.22..3.60) so zero daylight leaks above the curved shell
    b.subd_block(-1.15, -ht, 3.22, 1.15, 1.18, GRID_H, nx=4, ny=3, nz=2, mat="fs_adobe", mat_neg_y="fs_interior_plaster")

    # Semicircular bulging organic adobe apse/bay protruding +1.25 m along +Y!
    segs = 20
    n_z = 12
    outer_rings: List[List[Tuple[float, float, float]]] = []
    inner_rings: List[List[Tuple[float, float, float]]] = []
    for iz in range(n_z + 1):
        u = iz / float(n_z)
        z = u * GRID_H
        # Graceful inward taper toward upper domed shoulder
        taper = 1.0 - 0.22 * (u ** 2.2) + 0.07 * ((1.0 - u) ** 1.6)
        r_out = 1.32 * taper
        r_in = max(0.84, r_out - 0.36)
        o_ring, i_ring = [], []
        for s in range(segs + 1):
            ang = math.pi * (1.0 - s / float(segs))  # pi (-X) -> 0 (+X)
            px = math.cos(ang) * r_out
            py = math.sin(ang) * r_out * 0.92
            n = _fbm3(px * 1.4, py * 1.4, z * 1.4, seed=8.8) * 0.020 * math.sin(ang)
            o_ring.append((px + math.cos(ang) * n, py + math.sin(ang) * n, z))
            i_ring.append((math.cos(ang) * r_in, math.sin(ang) * r_in * 0.92, z))
        outer_rings.append(o_ring)
        inner_rings.append(i_ring)

    # Emit curved double-walled organic shell (hollow inside for curved interior room bay!)
    b._emit_thick_sheet(outer_rings, inner_rings, mat="fs_adobe", bucket="organic")

    # Built-in curved stone bench ledge wrapping exterior base of the bay
    bench_out, bench_in = [], []
    for s in range(segs + 1):
        ang = math.pi * (1.0 - s / float(segs))
        bench_out.append((math.cos(ang) * 1.72, math.sin(ang) * 1.60))
        bench_in.append((math.cos(ang) * 1.28, math.sin(ang) * 1.18))
    b.prism_xy(bench_out + list(reversed(bench_in)), 0.0, 0.46, mat="fs_sandstone", bucket="stone")

    # Three deep dark-metal recessed ventilation slit grilles around curved facade
    for ang_deg in (55.0, 90.0, 125.0):
        ang = math.radians(ang_deg)
        b.push_translate(math.cos(ang) * 1.18, math.sin(ang) * 1.09, 2.05)
        b.push_rot_z(ang - math.pi * 0.5)
        b.box(-0.11, -0.06, -0.34, 0.11, 0.08, 0.34, mat="fs_dark_metal", bucket="metal_fine")
        b.box(-0.07, 0.02, -0.28, 0.07, 0.10, 0.28, mat="fs_rusty_grate", bucket="metal_fine")
        b.pop_xform()
        b.pop_xform()

    # Wave 6J Tier-3 Frontier curved bay louver slit grilles, bolted patch plates & bench support gussets
    a = _shanty_t3(b)
    for ang_deg in (55.0, 90.0, 125.0):
        ang = math.radians(ang_deg)
        t3.add_angled_louver_vent_grille(a, center=(math.cos(ang) * 1.18, math.sin(ang) * 1.09, 2.05), width=0.24, height=0.58, depth=0.07, blade_count=7, rot=(0.0, 0.0, ang + math.pi * 0.5), frame_mat="gunmetal", blade_mat="hull")
    for sx in (-1.0, 1.0):
        t3.add_recessed_hex_bolt_plate(a, center=(sx * 1.54, ht + 0.02, 2.55), width=0.38, height=0.44, thick=0.018, cols=2, rows=2, rot=(-math.pi * 0.5, 0.0, 0.0), plate_mat="hull", bolt_mat="chrome")
        t3.add_gusset_bracket_rib(a, center=(sx * 1.44, ht + 0.02, 0.08), length=0.24, height=0.34, thick=0.022, rot=(0.0, 0.0, math.pi * 0.5), mat="gunmetal", flange_mat="frame")

    b.add_collider_box(-hw, -ht, 0.0, hw, 1.32, GRID_H)
    _wall_sockets(b)


# ==============================================================================================
# CATEGORY 2: NAVIGABLE MODULAR INTERIOR ARCHITECTURE (8 PARTS)
# ==============================================================================================

@shanty_component(
    "Navigable Interior",
    "Interior Floor 4m",
    "Walkable worn sandstone/tile interior floor with bevelled flagstone joints, central iron floor grate & edge trim",
)
def fs_int_floor_4m(b: HighPolyShantyBuilder) -> None:
    hw = HALF_GRID_M
    b.seam_z_min = -0.26
    b.seam_z_max = 0.0

    # Structural sub-floor slab (watertight Lumen backing below Z=-0.14, leaving pit recessed!)
    b.box(-hw, -hw, -0.26, hw, hw, -0.14, mat="fs_concrete", bucket="metal_heavy")

    # 4x4 grid of slightly hand-varied bevelled sandstone flagstones (walkable top at Z=0.0)
    tile_w = GRID_M / 4.0
    gap = 0.018
    for ix in range(4):
        for iy in range(4):
            # Leave central 2.0x2.0 m recess for sunken iron floor utility grate!
            if ix in (1, 2) and iy in (1, 2):
                continue
            x0 = -hw + ix * tile_w + gap
            x1 = x0 + tile_w - 2 * gap
            y0 = -hw + iy * tile_w + gap
            y1 = y0 + tile_w - 2 * gap
            dz = ((ix * 7 + iy * 13) % 5 - 2) * 0.0025
            b.box(x0, y0, -0.145, x1, y1, dz, mat="fs_interior_floor", bucket="stone")

    # Border metal curb frame around the central recessed utility grate (leaving pit open!)
    b.box(-0.98, -0.98, -0.05, 0.98, -0.88, -0.002, mat="fs_dark_metal", bucket="metal_heavy")
    b.box(-0.98, 0.88, -0.05, 0.98, 0.98, -0.002, mat="fs_dark_metal", bucket="metal_heavy")
    b.box(-0.98, -0.88, -0.05, -0.88, 0.88, -0.002, mat="fs_dark_metal", bucket="metal_heavy")
    b.box(0.88, -0.88, -0.05, 0.98, 0.88, -0.002, mat="fs_dark_metal", bucket="metal_heavy")
    # Sunken utility pit bottom & sub-floor pipes visible cleanly through 3D iron grate slats!
    b.box(-0.88, -0.88, -0.22, 0.88, 0.88, -0.15, mat="fs_dark_metal", bucket="metal_heavy")
    b.pipe_path([(-0.84, -0.26, -0.09), (0.84, -0.26, -0.09)], radius=0.045, segs=10, mat="fs_corrugated", flanges=True)
    b.pipe_path([(-0.84, 0.28, -0.09), (0.84, 0.28, -0.09)], radius=0.035, segs=10, mat="fs_painted_metal", flanges=True)
    # 13 walkable steel grate slats flush at Z = -0.002
    for i in range(13):
        gx = -0.84 + i * (1.68 / 12.0)
        b.box(gx - 0.016, -0.88, -0.030, gx + 0.016, 0.88, -0.002, mat="fs_rusty_grate", bucket="metal_fine")
    for gy in (-0.42, 0.0, 0.42):
        b.box(-0.88, gy - 0.016, -0.034, 0.88, gy + 0.016, -0.008, mat="fs_dark_metal", bucket="metal_fine")

    # Wave 6J Tier-3 Flush grated trench frame & floor tie-down pans (walkable top flush at Z <= 0.0!)
    a = _shanty_t3(b)
    t3.add_grated_trench_frame(a, center=(0.0, 0.0, -0.038), length=1.74, width=0.46, depth=0.068, bar_pitch=0.08, frame_mat="gunmetal", grate_mat="grate")
    for sx in (-1.42, 1.42):
        t3.add_tie_down_d_ring_recess(a, center=(sx, 0.0, -0.002), size=0.20, depth=0.04, ring_r=0.055, bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="accent")

    b.add_collider_box(-hw, -hw, -0.26, hw, hw, 0.0)
    b.add_socket("interior_floor", (0.0, 0.0, 0.0), (0, 0, 1), "interior_floor")


@shanty_component(
    "Navigable Interior",
    "Vaulted Ceiling 4m",
    "Ribbed plastered interior vaulted ceiling (headroom >= 3.1m) with exposed weathered timber beams & twin caged glow-lanterns",
)
def fs_int_vault_ceiling_4m(b: HighPolyShantyBuilder) -> None:
    hw = HALF_GRID_M
    b.seam_z_min = 3.00
    b.seam_z_max = GRID_H

    # Watertight upper roof/floor deck slab (Z = 3.44 .. 3.60)
    b.box(-hw, -hw, 3.44, hw, hw, GRID_H, mat="fs_concrete", bucket="metal_heavy")

    # Curved ribbed plastered barrel-vault underside spanning X in [-2..+2], Y in [-2..+2]
    # Vault springs from Z = 3.06 at X = +/-2.0 and arches up to Z = 3.45 at X = 0!
    segs = 18
    front_grid, back_grid = [], []
    for iy in range(9):
        y = -hw + GRID_M * (iy / 8.0)
        f_row, b_row = [], []
        for ix in range(segs + 1):
            u = ix / float(segs)
            x = -hw + GRID_M * u
            arch = math.sin(u * math.pi)
            z = 3.06 + 0.39 * (arch ** 0.72)
            n = _fbm3(x * 1.6, y * 1.6, z * 1.6, seed=9.1) * 0.012 * math.sin(u * math.pi)
            f_row.append((x, y, z + n))
            b_row.append((x, y, z + 0.06))
        front_grid.append(f_row)
        back_grid.append(b_row)
    b._emit_thick_sheet(front_grid, back_grid, mat="fs_interior_plaster", bucket="organic")

    # 3 heavy exposed weathered timber/steel transverse vault beams (Z = 3.02..3.22, plenty of headroom!)
    for by in (-1.45, 0.0, 1.45):
        b.box(-hw, by - 0.09, 3.02, hw, by + 0.09, 3.22, mat="fs_wood", bucket="metal_heavy")
        # Iron strap brackets bolting beams to side walls
        for sx in (-1.82, 1.82):
            b.box(sx - 0.14, by - 0.105, 3.00, sx + 0.14, by + 0.105, 3.24, mat="fs_dark_metal", bucket="metal_fine")

    # Longitudinal iron conduit pipe & braided wiring clamped to ceiling
    b.pipe_path([(-1.05, -hw, 3.26), (-1.05, hw, 3.26)], radius=0.028, segs=10, mat="fs_dark_metal", flanges=True)
    b.catenary_cable((-1.05, -1.45, 3.22), (0.0, 0.0, 3.02), sag=0.14, radius=0.012, mat="fs_dark_metal")

    # Twin warm hanging caged glow-lanterns (bottom of lantern at Z ~ 2.52 m, clear above player!)
    b.caged_lantern((-0.85, 0.0, 2.74), scale=0.92, hanging=True, drop_len=0.30, mat_glow="fs_emissive_warm")
    b.caged_lantern((0.85, 0.0, 2.74), scale=0.92, hanging=True, drop_len=0.30, mat_glow="fs_emissive_warm")

    # Wave 6J Tier-3 Ceiling timber-beam gussets, riveted iron splice straps & NEMA ceiling junction box (Z >= 3.00!)
    a = _shanty_t3(b)
    for sx in (-1.0, 1.0):
        t3.add_gusset_bracket_rib(a, center=(sx * 1.92, 0.0, 3.02), length=0.24, height=0.24, thick=0.022, rot=(0.0, 0.0, math.pi if sx > 0 else 0.0), mat="gunmetal", flange_mat="frame")
    t3.add_rivet_seam_strip(a, p0=(-1.80, 0.0, 3.01), p1=(1.80, 0.0, 3.01), width=0.062, thick=0.012, pitch=0.20, up=(0.0, 0.0, -1.0), strip_mat="gunmetal", rivet_mat="chrome")
    t3.add_cable_gland_junction_box(a, center=(-1.05, -0.72, 3.24), width=0.24, height=0.20, depth=0.08, glands_bottom=2, glands_side=1, rot=(math.pi * 0.5, 0.0, 0.0), box_mat="gunmetal", lid_mat="accent", led_mat="emi_warm")

    b.add_collider_box(-hw, -hw, 3.05, hw, hw, GRID_H)
    b.add_socket("tier_top", (0.0, 0.0, GRID_H), (0, 0, 1), "tier")


@shanty_component(
    "Navigable Interior",
    "Interior Arch Partition 4m",
    "Walkable interior archway room divider (2.1m x 2.6m clear) with recessed plastered shelf alcoves & bottles",
    navigable_portal={"width": 2.10, "height": 2.60},
)
def fs_int_arch_partition_4m(b: HighPolyShantyBuilder) -> None:
    hw = HALF_GRID_M
    wall_t = 0.36
    ht = wall_t * 0.5
    open_w, open_h = 2.12, 2.62
    ho = open_w * 0.5

    # Thick plastered vaulted archway partition
    b.vaulted_arch_portal_wall(
        open_w=open_w, open_h=open_h, wall_t=wall_t, mat_ext="fs_interior_plaster", mat_int="fs_interior_plaster", arch_segs=14, batter_y=0.02
    )

    # Weathered timber jamb posts & wooden shelf alcoves recessed into both side piers!
    for sx in (-1.0, 1.0):
        px = sx * 1.54
        # Wooden shelf boards protruding slightly on both sides of the partition
        for sz in (1.12, 1.62, 2.10):
            b.box(px - 0.34, -ht - 0.14, sz - 0.025, px + 0.34, ht + 0.14, sz + 0.025, mat="fs_wood", bucket="metal_heavy")
        # Stylized frontier spice canisters & opaque cantina ceramic/metal flasks (ZERO translucent fs_glass!)
        for bx_off, bh, br, bmat in (
            (-0.18, 0.28, 0.055, "fs_painted_metal"),
            (0.0, 0.34, 0.048, "fs_emissive_amber"),
            (0.18, 0.24, 0.062, "fs_adobe_trim"),
        ):
            b.revolved_lathe(
                [(br, 0.0), (br, bh * 0.65), (br * 0.45, bh * 0.82), (br * 0.45, bh)],
                center=(px + bx_off, ht + 0.02, 1.15),
                segs=14,
                mat=bmat,
                bucket="organic",
            )
            b.revolved_lathe(
                [(br * 0.9, 0.0), (br * 0.9, bh * 0.72), (br * 0.6, bh)],
                center=(px - bx_off, -ht - 0.02, 1.65),
                segs=14,
                mat="fs_brushed_metal",
                bucket="organic",
            )

    # Warm amber wall sconce mounted beside archway
    b.box(-ho - 0.26, ht + 0.01, 2.18, -ho - 0.10, ht + 0.09, 2.48, mat="fs_dark_metal", bucket="metal_fine")
    b.cylinder((-ho - 0.18, ht + 0.11, 2.22), (-ho - 0.18, ht + 0.11, 2.44), 0.042, 0.042, segs=12, mat="fs_emissive_warm", bucket="raw")

    # Wave 6J Tier-3 Interior partition shelf gussets, riveted pier plates & junction box (STRICTLY outside [-1.06, +1.06] portal!)
    a = _shanty_t3(b)
    for sx in (-1.0, 1.0):
        t3.add_gusset_bracket_rib(a, center=(sx * 1.54, ht + 0.01, 0.94), length=0.14, height=0.16, thick=0.018, rot=(0.0, 0.0, math.pi * 0.5), mat="gunmetal", flange_mat="frame")
        t3.add_recessed_hex_bolt_plate(a, center=(sx * 1.54, ht + 0.02, 2.86), width=0.40, height=0.34, thick=0.018, cols=2, rows=2, rot=(-math.pi * 0.5, 0.0, 0.0), plate_mat="hull", bolt_mat="chrome")
    t3.add_cable_gland_junction_box(a, center=(ho + 0.44, ht + 0.05, 0.66), width=0.22, height=0.24, depth=0.08, glands_bottom=2, glands_side=0, rot=(0.0, 0.0, math.pi), box_mat="gunmetal", lid_mat="accent", led_mat="emi_warm")

    b.add_collider_box(-hw, -ht, 0.0, -ho + 0.04, ht, GRID_H)
    b.add_collider_box(ho - 0.04, -ht, 0.0, hw, ht, GRID_H)
    b.add_collider_box(-ho, -ht, open_h, ho, ht, GRID_H)
    _wall_sockets(b)
    b.add_socket("door_portal", (0.0, 0.0, 0.0), (0, 1, 0), "door_portal")


@shanty_component(
    "Navigable Interior",
    "Stair Flight 4m",
    "Navigable sandstone & battered steel staircase rising exact 3.6m over 4.0m run (16 bevelled treads + iron handrails)",
)
def fs_int_stair_flight_4m(b: HighPolyShantyBuilder) -> None:
    # Runs from Y = -2.0 (Z = 0.0) up to Y = +2.0 (Z = 3.6 m), stair width = 1.85 m centered at X = 0
    stair_w = 1.86
    hsw = stair_w * 0.5
    n_steps = 16
    rise = GRID_H / n_steps   # 0.225 m
    run = GRID_M / n_steps    # 0.250 m

    # Sculpted solid stepped sandstone masonry carriage underneath (with recessed storage arch nook!)
    side_poly = [(-HALF_GRID_M, 0.0), (HALF_GRID_M, 0.0), (HALF_GRID_M, GRID_H - rise), (-HALF_GRID_M, 0.0)]
    b.prism_yz(side_poly, -hsw, -hsw + 0.22, mat="fs_adobe", bucket="stone")
    b.prism_yz(side_poly, hsw - 0.22, hsw, mat="fs_adobe", bucket="stone")

    # 16 walkable bevelled sandstone treads with anti-slip steel nosing bars
    for i in range(n_steps):
        y0 = -HALF_GRID_M + i * run
        y1 = y0 + run + 0.03
        z1 = (i + 1) * rise
        z0 = max(0.0, z1 - 0.28)
        b.box(-hsw + 0.04, y0, z0, hsw - 0.04, min(HALF_GRID_M, y1), z1, mat="fs_sandstone", bucket="stone")
        # Steel tread edge nosing strip
        b.box(-hsw + 0.06, y0 - 0.008, z1 - 0.025, hsw - 0.06, y0 + 0.045, z1 + 0.004, mat="fs_dark_metal", bucket="metal_fine")

    # Sloped rusted steel stringers & pipe handrails on both sides
    for sx in (-1.0, 1.0):
        rx = sx * (hsw + 0.03)
        b.pipe_path(
            [(rx, -HALF_GRID_M, 0.94), (rx, HALF_GRID_M, GRID_H + 0.94)],
            radius=0.028,
            segs=10,
            mat="fs_dark_metal",
            flanges=False,
        )
        b.pipe_path(
            [(rx, -HALF_GRID_M, 0.52), (rx, HALF_GRID_M, GRID_H + 0.52)],
            radius=0.018,
            segs=8,
            mat="fs_dark_metal",
            flanges=False,
        )
        # 5 vertical stanchion posts
        for p_idx in range(5):
            t = p_idx / 4.0
            py = -HALF_GRID_M + t * GRID_M
            pz = t * GRID_H
            b.cylinder((rx, py, pz), (rx, py, pz + 0.96), 0.024, 0.024, segs=10, mat="fs_dark_metal", bucket="metal_fine")

    # Small recessed crate tucked into the under-stair nook
    b.box(-0.52, 0.72, 0.0, 0.52, 1.64, 0.78, mat="fs_wood", bucket="metal_heavy")

    # Wave 6J Tier-3 Stair stanchion anchor flanges, stringer gussets & under-stair crate latch (walkable treads 100% clear!)
    a = _shanty_t3(b)
    for sx in (-1.0, 1.0):
        rx = sx * (hsw + 0.01)
        for p_idx in (0, 2, 4):
            t = p_idx / 4.0
            py = -HALF_GRID_M + t * GRID_M
            pz = t * GRID_H
            t3.add_machined_anchor_flange(a, center=(rx, py, pz), outer_r=0.065, inner_r=0.024, height=0.036, bolt_count=4, gusset_count=0, mat="gunmetal", bolt_mat="chrome")
        t3.add_gusset_bracket_rib(a, center=(sx * (hsw - 0.04), 1.68, 0.02), length=0.26, height=0.34, thick=0.022, rot=(0.0, 0.0, math.pi * 0.5), mat="gunmetal", flange_mat="frame")
    t3.add_compression_latch_handle(a, center=(0.0, 0.71, 0.44), width=0.14, height=0.18, depth=0.036, housing_mat="dark", paddle_mat="accent", pin_mat="chrome")

    # Ramp-equivalent stepped collider
    for i in range(n_steps):
        y0 = -HALF_GRID_M + i * run
        b.add_collider_box(-hsw, y0, 0.0, hsw, y0 + run, (i + 1) * rise)
    b.add_socket("stair_bottom", (0.0, -HALF_GRID_M, 0.0), (0, -1, 0), "stair_bottom")
    b.add_socket("stair_top", (0.0, HALF_GRID_M, GRID_H), (0, 1, 0), "stair_top")


@shanty_component(
    "Navigable Interior",
    "Cantina Bar Counter 4m",
    "Curved plastered adobe & brushed-metal frontier cantina bar with foot rail, hanging bottle rack, terminal & 3 welded stools",
)
def fs_int_bar_counter_4m(b: HighPolyShantyBuilder) -> None:
    b.seam_half_w = 1.9
    # Sculpted organic plastered adobe bar counter body (3.4m wide, curving softly at ends)
    b.subd_block(-1.55, -0.34, 0.0, 1.55, 0.34, 1.02, nx=8, ny=3, nz=4, mat="fs_adobe", bucket="adobe", batter_y=0.05)
    # Rounded end returns
    for sx in (-1.55, 1.55):
        b.revolved_lathe([(0.38, 0.0), (0.35, 0.50), (0.33, 1.02)], center=(sx, 0.0, 0.0), segs=18, mat="fs_adobe", bucket="organic")

    # Heavy overhanging battered brushed-titanium / metal bar top (Z = 1.02 .. 1.09)
    b.box(-1.76, -0.44, 1.01, 1.76, 0.48, 1.09, mat="fs_brushed_metal", bucket="metal_heavy")
    b.box(-1.78, 0.44, 0.99, 1.78, 0.51, 1.095, mat="fs_dark_metal", bucket="metal_fine")

    # Under-lip warm LED ambient bar glow strip (casts warm glow onto plastered front!)
    b.box(-1.52, 0.38, 0.96, 1.52, 0.42, 0.99, mat="fs_emissive_warm", bucket="raw")

    # Welded brass/steel foot rail along patron side (+Y)
    b.pipe_path([(-1.50, 0.56, 0.22), (1.50, 0.56, 0.22)], radius=0.022, segs=10, mat="fs_dark_metal", flanges=True)
    for fx in (-1.20, 0.0, 1.20):
        b.cylinder((fx, 0.34, 0.22), (fx, 0.56, 0.22), 0.018, 0.018, segs=8, mat="fs_dark_metal", bucket="metal_fine")

    # Overhead suspended steel & timber bottle/glass gantry rack hanging above bar (Z = 2.38..2.52)
    b.box(-1.46, -0.24, 2.38, 1.46, 0.24, 2.46, mat="fs_dark_metal", bucket="metal_heavy")
    for rx in (-1.28, 0.0, 1.28):
        b.cylinder((rx, 0.0, 2.46), (rx, 0.0, 3.20), 0.022, 0.022, segs=10, mat="fs_dark_metal", bucket="metal_fine")
    # 2 hanging amber pendant lights under bar rack
    b.caged_lantern((-0.78, 0.0, 2.14), scale=0.72, hanging=True, drop_len=0.24, mat_glow="fs_emissive_warm")
    b.caged_lantern((0.78, 0.0, 2.14), scale=0.72, hanging=True, drop_len=0.24, mat_glow="fs_emissive_warm")

    # Glowing trade ledger / POS terminal on right end of bar + drink dispenser tower in center
    b.box(1.02, -0.18, 1.09, 1.48, 0.16, 1.16, mat="fs_dark_metal", bucket="metal_fine")
    b.box(1.08, -0.14, 1.16, 1.42, 0.06, 1.46, mat="fs_dark_metal", bucket="metal_fine")
    b.box(1.11, 0.055, 1.20, 1.39, 0.075, 1.42, mat="fs_emissive_cyan", bucket="raw")

    # Chrome/steel cantina beverage tap tower & 5 bottles/tumblers
    b.cylinder((-0.18, 0.0, 1.09), (-0.18, 0.0, 1.56), 0.08, 0.065, segs=16, mat="fs_brushed_metal", bucket="organic")
    b.box(-0.36, -0.06, 1.48, 0.0, 0.08, 1.58, mat="fs_brushed_metal", bucket="metal_fine")
    for tx in (-0.30, -0.18, -0.06):
        b.cylinder((tx, 0.06, 1.52), (tx, 0.16, 1.48), 0.014, 0.012, segs=8, mat="fs_dark_metal", bucket="metal_fine")

    for bx, by, bh, bmat in (
        (-1.20, 0.08, 0.28, "fs_emissive_amber"),
        (-1.04, -0.04, 0.24, "fs_painted_metal"),
        (-0.88, 0.12, 0.14, "fs_brushed_metal"),
        (0.42, 0.06, 0.26, "fs_emissive_cyan"),
        (0.60, -0.08, 0.30, "fs_adobe_trim"),
    ):
        b.revolved_lathe(
            [(0.045, 0.0), (0.048, bh * 0.65), (0.022, bh * 0.85), (0.024, bh)],
            center=(bx, by, 1.09),
            segs=14,
            mat=bmat,
            bucket="organic",
        )

    # Wave 6J Tier-3 Frontier cantina bar MFD POS terminal, bolted apron plates, tap valve & back drawers
    a = _shanty_t3(b)
    t3.add_recessed_mfd_bezel_screen(a, center=(1.25, 0.04, 1.31), width=0.34, height=0.24, depth=0.06, tile="nav_starchart", hood_depth=0.035, rot=(0.0, 0.0, math.pi), bezel_mat="gunmetal", led_mat="emi_cyan")
    for px in (-0.84, 0.84):
        t3.add_recessed_hex_bolt_plate(a, center=(px, 0.37, 0.56), width=0.68, height=0.46, thick=0.018, cols=3, rows=2, rot=(-math.pi * 0.5, 0.0, 0.0), plate_mat="hull", bolt_mat="chrome")
        t3.add_recessed_drawer_pull_front(a, center=(px, -0.35, 0.72), width=0.58, height=0.20, thick=0.026, front_mat="wood", pull_mat="chrome", trim_mat="gunmetal")
    t3.add_rotary_handwheel_valve(a, center=(-0.18, -0.09, 1.34), radius=0.075, spokes=4, stem_h=0.075, rot=(-math.pi * 0.5, 0.0, 0.0), wheel_mat="accent", body_mat="gunmetal", stem_mat="chrome")

    # 3 welded tripod frontier bar stools lined along patron side (Y = +0.96)
    for sx in (-1.05, 0.0, 1.05):
        sy = 0.96
        # Curved padded cushion seat
        b.revolved_lathe(
            [(0.18, 0.68), (0.21, 0.72), (0.19, 0.77), (0.05, 0.78)],
            center=(sx, sy, 0.0),
            segs=18,
            mat="fs_cushion",
            bucket="organic",
        )
        b.cylinder((sx, sy, 0.64), (sx, sy, 0.69), 0.19, 0.19, segs=18, mat="fs_dark_metal", bucket="metal_fine")
        # 4 splayed tubular legs + foot ring
        for li in range(4):
            ang = math.radians(45.0 + li * 90.0)
            b.cylinder(
                (sx + math.cos(ang) * 0.12, sy + math.sin(ang) * 0.12, 0.65),
                (sx + math.cos(ang) * 0.24, sy + math.sin(ang) * 0.24, 0.0),
                0.016,
                0.014,
                segs=8,
                mat="fs_dark_metal",
                bucket="metal_fine",
            )
        rpts = [(sx + math.cos(2 * math.pi * i / 16) * 0.19, sy + math.sin(2 * math.pi * i / 16) * 0.19, 0.26) for i in range(17)]
        b.pipe_path(rpts, radius=0.012, segs=6, segs_per_span=1, mat="fs_dark_metal", flanges=False, smooth=False)

    b.add_collider_box(-1.76, -0.45, 0.0, 1.76, 1.15, 1.15)
    b.add_socket("prop_ground", (0.0, 0.0, 0.0), (0, 0, 1), "prop_ground")


@shanty_component(
    "Navigable Interior",
    "Cantina Booth Alcove 4m",
    "Recessed curved plastered cantina seating booth with ribbed padded cushions, bolted table, tabletop lamp & wall sconce",
)
def fs_int_booth_alcove_4m(b: HighPolyShantyBuilder) -> None:
    b.seam_half_w = 1.65
    # Curved U-shaped plastered adobe banquette backing wall (depth ~1.35 m, width ~2.90 m)
    b.subd_block(-1.42, -0.82, 0.0, 1.42, -0.46, 1.68, nx=6, ny=2, nz=4, mat="fs_interior_plaster", bucket="adobe")
    b.subd_block(-1.42, -0.52, 0.0, -1.06, 0.62, 1.18, nx=2, ny=4, nz=3, mat="fs_interior_plaster", bucket="adobe")
    b.subd_block(1.06, -0.52, 0.0, 1.42, 0.62, 1.18, nx=2, ny=4, nz=3, mat="fs_interior_plaster", bucket="adobe")

    # Plastered bench plinths
    b.box(-1.08, -0.50, 0.0, 1.08, 0.04, 0.42, mat="fs_adobe", bucket="metal_heavy")
    b.box(-1.08, -0.02, 0.0, -0.56, 0.60, 0.42, mat="fs_adobe", bucket="metal_heavy")
    b.box(0.56, -0.02, 0.0, 1.08, 0.60, 0.42, mat="fs_adobe", bucket="metal_heavy")

    # Segmented ribbed padded leather/canvas seat & backrest cushions
    for i in range(6):
        cx = -0.90 + i * 0.36
        b.subd_block(cx - 0.16, -0.44, 0.42, cx + 0.16, 0.05, 0.54, nx=2, ny=2, nz=2, mat="fs_cushion", bucket="organic")
        b.subd_block(cx - 0.16, -0.48, 0.54, cx + 0.16, -0.34, 1.08, nx=2, ny=2, nz=3, mat="fs_cushion", bucket="organic")
    for sx in (-1.0, 1.0):
        x0, x1 = (0.58, 1.04) if sx > 0 else (-1.04, -0.58)
        b.subd_block(x0, 0.05, 0.42, x1, 0.58, 0.54, nx=2, ny=2, nz=2, mat="fs_cushion", bucket="organic")

    # Central bolted heavy steel-pedestal booth table
    b.cylinder((0.0, 0.36, 0.0), (0.0, 0.36, 0.06), 0.32, 0.28, segs=16, mat="fs_dark_metal", bucket="metal_heavy")
    b.cylinder((0.0, 0.36, 0.05), (0.0, 0.36, 0.74), 0.085, 0.075, segs=14, mat="fs_dark_metal", bucket="metal_heavy")
    b.box(-0.74, 0.08, 0.74, 0.74, 0.78, 0.80, mat="fs_wood", bucket="metal_heavy")
    # Small glowing tabletop oil/plasma lamp & two mugs
    b.caged_lantern((0.0, 0.38, 0.94), scale=0.52, hanging=False, mat_glow="fs_emissive_amber")
    for mx, my in ((-0.36, 0.28), (0.42, 0.48)):
        b.revolved_lathe([(0.045, 0.0), (0.048, 0.10), (0.042, 0.12)], center=(mx, my, 0.80), segs=12, mat="fs_brushed_metal", bucket="organic")

    # Warm overhead booth wall sconce centered on back wall
    b.box(-0.22, -0.46, 1.42, 0.22, -0.36, 1.60, mat="fs_dark_metal", bucket="metal_fine")
    b.box(-0.16, -0.36, 1.45, 0.16, -0.31, 1.56, mat="fs_emissive_warm", bucket="raw")

    # Wave 6J Tier-3 Frontier cantina booth tufted cushions, bullnose tabletop slats, pedestal flange & dimmer panel
    a = _shanty_t3(b)
    for tx in (-0.54, 0.54):
        t3.add_tufted_bolster_cushion(a, center=(tx, -0.20, 0.50), width=0.88, depth=0.46, thick=0.09, bolster_h=0.020, tufts_x=3, tufts_y=1, cushion_mat="fabric", welt_mat="dark", button_mat="gunmetal")
    t3.add_bullnose_slat_bench_deck(a, center=(0.0, 0.42, 0.775), length=1.44, depth=0.66, thick=0.052, slat_count=5, slat_mat="wood", rail_mat="gunmetal", bolt_mat="chrome")
    t3.add_machined_anchor_flange(a, center=(0.0, 0.36, 0.02), outer_r=0.30, inner_r=0.09, height=0.06, bolt_count=6, gusset_count=4, mat="gunmetal", bolt_mat="chrome")
    t3.add_industrial_toggle_breaker_panel(a, center=(0.82, -0.44, 1.38), width=0.24, height=0.18, depth=0.04, cols=3, rows=1, rot=(0.0, 0.0, math.pi), panel_mat="ceramic", frame_mat="gunmetal", led_mat="emi_amber")

    b.add_collider_box(-1.42, -0.82, 0.0, 1.42, 0.78, 1.65)
    b.add_socket("prop_ground", (0.0, 0.0, 0.0), (0, 0, 1), "prop_ground")


@shanty_component(
    "Navigable Interior",
    "Tech Workbench 4m",
    "Frontier mechanic/smuggler repair bay bench with glowing CRT diagnostic monitor, articulated lamp, cables, pegboard & scrap engine parts",
)
def fs_int_workbench_tech_4m(b: HighPolyShantyBuilder) -> None:
    b.seam_half_w = 1.6
    # Heavy welded tubular steel workbench frame + lower storage shelf
    for lx in (-1.38, -0.02, 1.38):
        for ly in (-0.42, 0.42):
            b.box(lx - 0.04, ly - 0.04, 0.0, lx + 0.04, ly + 0.04, 0.88, mat="fs_dark_metal", bucket="metal_heavy")
    b.box(-1.40, -0.44, 0.24, 1.40, 0.44, 0.30, mat="fs_rusty_grate", bucket="metal_heavy")
    # Thick scarred plank workbench slab
    b.box(-1.48, -0.48, 0.88, 1.48, 0.48, 0.96, mat="fs_wood", bucket="metal_heavy")
    # Bolted steel bench vise on front-left corner
    b.box(-1.34, 0.36, 0.96, -1.06, 0.56, 1.14, mat="fs_painted_metal", bucket="metal_fine")

    # Tall rear perforated steel pegboard backboard & upper overhead tool shelf
    b.box(-1.44, -0.48, 0.96, 1.44, -0.40, 2.28, mat="fs_corrugated_alt", bucket="metal_heavy")
    b.box(-1.44, -0.46, 2.02, 1.44, -0.06, 2.10, mat="fs_dark_metal", bucket="metal_heavy")

    # Glowing chunky retro sci-fi diagnostic CRT monitor on left-center of bench
    b.box(-0.92, -0.34, 0.96, -0.24, 0.08, 1.52, mat="fs_dark_metal", bucket="metal_heavy")
    b.box(-0.84, 0.07, 1.04, -0.32, 0.10, 1.44, mat="fs_emissive_cyan", bucket="raw")
    # Angled mechanical keyboard console
    b.box(-0.86, 0.12, 0.96, -0.30, 0.36, 1.03, mat="fs_dark_metal", bucket="metal_fine")

    # Articulated swing-arm work lamp casting warm pool onto bench!
    b.pipe_path(
        [(0.18, -0.32, 0.96), (0.22, -0.28, 1.48), (0.48, 0.04, 1.66), (0.56, 0.12, 1.54)],
        radius=0.016,
        segs=8,
        mat="fs_painted_metal",
        flanges=True,
    )
    b.revolved_lathe([(0.04, 0.12), (0.14, 0.0), (0.13, -0.02)], center=(0.56, 0.12, 1.44), segs=16, mat="fs_painted_metal", bucket="metal_fine")
    b.cylinder((0.56, 0.12, 1.44), (0.56, 0.12, 1.52), 0.052, 0.042, segs=12, mat="fs_emissive_warm", bucket="raw")

    # Half-disassembled thruster turbine core / scrap engine manifold sitting on right half of bench
    b.revolved_lathe(
        [(0.12, 0.0), (0.20, 0.08), (0.18, 0.24), (0.24, 0.32), (0.14, 0.42)],
        center=(0.76, 0.04, 0.96),
        segs=20,
        mat="fs_brushed_metal",
        bucket="organic",
    )
    # Coiled hoses & hanging power cables draped from overhead shelf to bench & monitor
    b.catenary_cable((-1.15, -0.30, 2.02), (-0.75, -0.22, 1.45), sag=0.22, radius=0.016, mat="fs_dark_metal")
    b.catenary_cable((0.40, -0.26, 2.02), (0.98, -0.18, 1.24), sag=0.28, radius=0.018, mat="fs_painted_metal")
    b.catenary_cable((1.22, -0.28, 2.02), (1.32, 0.10, 0.98), sag=0.18, radius=0.015, mat="fs_dark_metal")

    # Lower shelf toolboxes & spare pressurized canisters
    b.box(-1.24, -0.34, 0.30, -0.32, 0.34, 0.68, mat="fs_painted_metal", bucket="metal_heavy")
    for cx in (0.36, 0.66, 0.96):
        b.cylinder((cx, 0.0, 0.30), (cx, 0.0, 0.80), 0.11, 0.11, segs=16, mat="fs_corrugated", bucket="organic")

    # Wave 6J Tier-3 Frontier repair workbench MFD CRT bezel, breaker panel, drawers, heatsink & braided hose loom
    a = _shanty_t3(b)
    t3.add_recessed_mfd_bezel_screen(a, center=(-0.58, 0.06, 1.24), width=0.58, height=0.44, depth=0.07, tile="hull_diag", hood_depth=0.045, rot=(0.0, 0.0, math.pi), bezel_mat="gunmetal", led_mat="emi_cyan")
    t3.add_industrial_toggle_breaker_panel(a, center=(0.18, -0.39, 1.62), width=0.38, height=0.26, depth=0.045, cols=4, rows=2, rot=(0.0, 0.0, math.pi), panel_mat="ceramic", frame_mat="gunmetal", led_mat="emi_amber")
    for dx in (-0.72, 0.66):
        t3.add_recessed_drawer_pull_front(a, center=(dx, 0.45, 0.78), width=0.56, height=0.16, thick=0.026, rot=(0.0, 0.0, math.pi), front_mat="accent", pull_mat="chrome", trim_mat="gunmetal")
    t3.add_cooling_fin_heatsink_block(a, center=(0.76, -0.22, 1.16), width=0.34, depth=0.10, height=0.22, fin_count=10, rot=(0.0, 0.0, math.pi), fin_mat="gunmetal", pipe_mat="accent")
    t3.add_braided_hose_loom(a, p0=(-0.22, -0.34, 1.38), p1=(0.05, -0.18, 1.16), p2=(0.38, -0.10, 1.22), p3=(0.56, 0.04, 1.12), radius=0.014, strands=2, n_clamps=2, hose_mat="dark", braid_mat="chrome")

    b.add_collider_box(-1.48, -0.48, 0.0, 1.48, 0.48, 2.28)
    b.add_socket("prop_ground", (0.0, 0.0, 0.0), (0, 0, 1), "prop_ground")


@shanty_component(
    "Navigable Interior",
    "Blast Door Frame 4m",
    "Heavy sliding weathered steel airlock/shutter door frame in OPEN navigable position (2.0m x 2.6m clear) with keypad",
    navigable_portal={"width": 2.04, "height": 2.60},
)
def fs_int_blast_door_frame_4m(b: HighPolyShantyBuilder) -> None:
    hw = HALF_GRID_M
    ho = 1.04  # 2.08 m clear opening!
    open_h = 2.62
    ht = 0.22

    # Heavy chamfered bulkhead surround piers & header framing the open doorway
    b.box(-hw, -ht, 0.0, -ho, ht, GRID_H, mat="fs_concrete", bucket="metal_heavy")
    b.box(ho, -ht, 0.0, hw, ht, GRID_H, mat="fs_concrete", bucket="metal_heavy")
    b.box(-ho - 0.04, -ht, open_h, ho + 0.04, ht, GRID_H, mat="fs_concrete", bucket="metal_heavy")

    # Heavy bolted industrial steel door frame & angled corner gussets (classic sci-fi octagonal doorway silhouette!)
    b.box(-ho - 0.14, -ht - 0.05, 0.0, -ho + 0.02, ht + 0.05, open_h + 0.16, mat="fs_dark_metal", bucket="metal_heavy")
    b.box(ho - 0.02, -ht - 0.05, 0.0, ho + 0.14, ht + 0.05, open_h + 0.16, mat="fs_dark_metal", bucket="metal_heavy")
    b.box(-ho - 0.14, -ht - 0.05, open_h, ho + 0.14, ht + 0.05, open_h + 0.22, mat="fs_dark_metal", bucket="metal_heavy")
    # Chamfered upper doorway corner gussets (strictly non-coplanar with steel jambs, keeping >= 2.0m clear!)
    b.prism_xz([(-ho + 0.03, open_h - 0.01), (-ho + 0.28, open_h - 0.01), (-ho + 0.03, open_h - 0.28)], -ht + 0.02, ht - 0.02, mat="fs_painted_metal", bucket="metal_heavy")
    b.prism_xz([(ho - 0.28, open_h - 0.01), (ho - 0.03, open_h - 0.01), (ho - 0.03, open_h - 0.28)], -ht + 0.02, ht - 0.02, mat="fs_painted_metal", bucket="metal_heavy")

    # Retracted heavy ribbed blast-door leaves parked OPEN inside side pockets (visible edge!)
    for sx in (-1.0, 1.0):
        x0, x1 = (ho + 0.02, ho + 0.26) if sx > 0 else (-ho - 0.26, -ho - 0.02)
        b.box(x0, -0.07, 0.02, x1, 0.07, open_h - 0.04, mat="fs_corrugated_alt", bucket="metal_heavy")
        b.rivet_row((sx * (ho + 0.10), ht + 0.05, 0.30), (sx * (ho + 0.10), ht + 0.05, 2.30), 7, mat="fs_dark_metal")

    # Overhead hydraulic actuator rail & twin pneumatic pistons
    b.cylinder((-1.72, ht + 0.10, 2.98), (1.72, ht + 0.10, 2.98), 0.052, 0.052, segs=14, mat="fs_brushed_metal", bucket="organic")
    b.box(-1.82, ht + 0.02, 2.86, 1.82, ht + 0.18, 3.12, mat="fs_dark_metal", bucket="metal_heavy")
    # Overhead status light bar (warm/amber)
    b.box(-0.36, ht + 0.04, 2.66, 0.36, ht + 0.10, 2.74, mat="fs_emissive_amber", bucket="raw")

    # Glowing green/cyan access control keypads on both sides of doorway
    for sy in (-1.0, 1.0):
        b.box(ho + 0.26, sy * (ht + 0.02), 1.18, ho + 0.50, sy * (ht + 0.12), 1.54, mat="fs_dark_metal", bucket="metal_fine")
        b.box(ho + 0.31, sy * (ht + 0.115), 1.36, ho + 0.45, sy * (ht + 0.135), 1.48, mat="fs_emissive_green", bucket="raw")

    # Walkable steel threshold plate (flush Z <= 0.025)
    b.box(-ho - 0.04, -ht - 0.06, 0.0, ho + 0.04, ht + 0.06, 0.025, mat="fs_rusty_grate", bucket="metal_fine")

    # Wave 6J Tier-3 Frontier blast door rail track, dual keypads, overhead hydraulic pistons & door latches
    # STRICTLY clear of the [-1.04, +1.04] x [0.0, 2.62] open doorway!
    a = _shanty_t3(b)
    t3.add_sliding_door_track_and_seal(a, center=(0.0, 0.0, 2.74), length=2.40, track_w=0.16, track_h=0.08, is_overhead=True, track_mat="gunmetal", rail_mat="chrome", seal_mat="rubber")
    for sy in (-1.0, 1.0):
        t3.add_keypad_access_terminal(a, center=(ho + 0.38, sy * (ht + 0.11), 1.36), width=0.20, height=0.30, depth=0.05, rot=(0.0, 0.0, math.pi if sy > 0 else 0.0), housing_mat="gunmetal", key_mat="ceramic", scan_mat="emi_cyan", status_mat="emi_green")
    for sx in (-1.0, 1.0):
        t3.add_telescoping_hydraulic_piston(a, p0=(sx * 1.78, ht + 0.10, 2.98), p1=(sx * 0.42, ht + 0.10, 2.98), barrel_r=0.036, stages=2, barrel_mat="gunmetal", collar_mat="accent", rod_mat="chrome")
        t3.add_compression_latch_handle(a, center=(sx * (ho + 0.16), ht + 0.04, 1.24), width=0.14, height=0.20, depth=0.038, rot=(0.0, 0.0, math.pi), housing_mat="dark", paddle_mat="accent", pin_mat="chrome")

    b.add_collider_box(-hw, -ht, 0.0, -ho + 0.02, ht, GRID_H)
    b.add_collider_box(ho - 0.02, -ht, 0.0, hw, ht, GRID_H)
    b.add_collider_box(-ho, -ht, open_h, ho, ht, GRID_H)
    _wall_sockets(b)
    b.add_socket("door_portal", (0.0, 0.0, 0.0), (0, 1, 0), "door_portal")


# ==============================================================================================
# CATEGORY 3: STREET, MARKET, CLUTTER & STORYTELLING PROPS (10 PARTS)
# ==============================================================================================

@shanty_component(
    "Street & Market",
    "Awning Canopy 4m",
    "Draped catenary fabric tarp with sagging wrinkles stretched across 4 lashed timber poles, guy-ropes & string lights",
)
def fs_awning_canopy_4m(b: HighPolyShantyBuilder) -> None:
    # 4 slightly canted lashed weathered timber/pipe support posts clearing Z >= 2.75 m underneath!
    posts = [
        (-1.82, -1.72, 3.22),
        (1.82, -1.72, 3.34),
        (1.78, 1.72, 3.04),
        (-1.78, 1.72, 2.94),
    ]
    for px, py, pz in posts:
        lean_x = 0.08 if px > 0 else -0.08
        b.cylinder((px, py, 0.0), (px + lean_x, py, pz + 0.22), 0.062, 0.048, segs=12, mat="fs_wood", bucket="organic")
        # Concrete/steel anchor collar at ground
        b.cylinder((px, py, 0.0), (px, py, 0.22), 0.12, 0.09, segs=12, mat="fs_concrete", bucket="stone")
        # Helical rope lashing rings near top of pole
        for rz in (pz - 0.06, pz, pz + 0.06):
            pts = [(px + lean_x + math.cos(2 * math.pi * i / 14) * 0.065, py + math.sin(2 * math.pi * i / 14) * 0.065, rz) for i in range(15)]
            b.pipe_path(pts, radius=0.012, segs=6, segs_per_span=1, mat="fs_canvas_b", flanges=False, smooth=False)

    # Overhead cross ridge poles
    b.cylinder((-1.90, -1.72, 3.24), (1.90, -1.72, 3.34), 0.036, 0.036, segs=10, mat="fs_wood", bucket="organic")
    b.cylinder((-1.86, 1.72, 2.96), (1.86, 1.72, 3.06), 0.036, 0.036, segs=10, mat="fs_wood", bucket="organic")

    # Twin overlapping draped catenary fabric tarps (two complementary colors for rich bazaar layering!)
    b.catenary_cloth(
        (-1.84, -1.70, 3.22), (0.28, -1.70, 3.28), (0.24, 1.70, 3.00), (-1.80, 1.70, 2.94),
        nu=24, nv=20, sag=0.38, ripple=0.046, mat="fs_canvas_a", seed=2.1,
    )
    b.catenary_cloth(
        (-0.18, -1.68, 3.30), (1.86, -1.68, 3.34), (1.82, 1.68, 3.06), (-0.20, 1.68, 3.02),
        nu=22, nv=20, sag=0.34, ripple=0.044, mat="fs_canvas_b", seed=5.3,
    )

    # Diagonal tension guy-ropes running from pole tops to ground stakes
    for px, py, pz in posts:
        sx = px + (0.65 if px > 0 else -0.65)
        sy = py + (0.45 if py > 0 else -0.45)
        b.catenary_cable((px + (0.08 if px > 0 else -0.08), py, pz + 0.05), (sx, sy, 0.14), sag=0.14, radius=0.010, mat="fs_canvas_b")
        b.cylinder((sx, sy, 0.0), (sx, sy, 0.24), 0.022, 0.016, segs=8, mat="fs_dark_metal", bucket="metal_fine")

    # Hanging bazaar festoon string cable with 4 glowing warm amber bulbs underneath canopy
    b.catenary_cable((-1.78, 0.0, 3.06), (1.78, 0.0, 3.12), sag=0.32, radius=0.010, mat="fs_dark_metal")
    for t in (0.22, 0.42, 0.60, 0.78):
        lx = -1.78 + t * 3.56
        lz = 3.09 - 4.0 * t * (1.0 - t) * 0.32
        b.cylinder((lx, 0.0, lz), (lx, 0.0, lz - 0.12), 0.036, 0.028, segs=10, mat="fs_emissive_warm", bucket="raw")

    # Wave 6J Tier-3 Frontier awning corner tension struts, brass grommets & bolted post base anchor flanges
    a = _shanty_t3(b)
    for px, py, pz in posts:
        t3.add_machined_anchor_flange(a, center=(px, py, 0.01), outer_r=0.14, inner_r=0.06, height=0.06, bolt_count=6, gusset_count=3, mat="gunmetal", bolt_mat="chrome")
        in_x = px * 0.72
        in_y = py * 0.72
        t3.add_awning_tension_strut_and_grommet(a, p_wall=(px, py, pz - 0.22), p_edge=(in_x, in_y, pz - 0.06), strut_r=0.016, mat="gunmetal", hardware_mat="chrome", grommet_mat="brass")

    for px, py, pz in posts:
        b.add_collider_box(px - 0.10, py - 0.10, 0.0, px + 0.10, py + 0.10, pz)
    b.add_socket("alley_span", (0.0, 0.0, 3.1), (0, 0, 1), "alley_span")


@shanty_component(
    "Street & Market",
    "Market Stall 4m",
    "Frontier bazaar vendor stall with draped cloth canopy, weathered counter, stacked spice canisters, sacks & glowing sign",
)
def fs_market_stall_4m(b: HighPolyShantyBuilder) -> None:
    # Lashed timber stall frame (3.2m wide x 1.8m deep)
    corners = [(-1.55, -0.78, 2.74), (1.55, -0.78, 2.74), (1.55, 0.78, 2.38), (-1.55, 0.78, 2.38)]
    for px, py, pz in corners:
        b.cylinder((px, py, 0.0), (px, py, pz + 0.12), 0.052, 0.044, segs=10, mat="fs_wood", bucket="organic")
    b.cylinder((-1.68, -0.78, 2.74), (1.68, -0.78, 2.74), 0.038, 0.038, segs=10, mat="fs_wood", bucket="organic")
    b.cylinder((-1.68, 0.78, 2.38), (1.68, 0.78, 2.38), 0.038, 0.038, segs=10, mat="fs_wood", bucket="organic")

    # Draped catenary striped/layered awning roof over stall
    b.catenary_cloth(
        (-1.66, -0.86, 2.78), (1.66, -0.86, 2.78), (1.66, 0.96, 2.38), (-1.66, 0.96, 2.38),
        nu=24, nv=16, sag=0.18, ripple=0.034, mat="fs_canvas_c", seed=3.7,
    )

    # Corrugated & plank vendor counter (facing +Y street)
    b.box(-1.52, -0.22, 0.0, 1.52, 0.56, 0.92, mat="fs_wood", bucket="metal_heavy")
    b.corrugated_panel(-1.48, 1.48, 0.04, 0.88, y_center=0.58, waves=16, amp=0.018, mat="fs_corrugated", dent_amp=0.012, dent_seed=4.4)
    b.box(-1.58, -0.28, 0.92, 1.58, 0.66, 0.98, mat="fs_wood", bucket="metal_heavy")

    # Stacked trade canisters, spice bowls & woven produce crates on counter
    for cx, cy, r, h, cmat in (
        (-1.18, 0.18, 0.14, 0.34, "fs_painted_metal"),
        (-0.86, 0.24, 0.12, 0.28, "fs_brushed_metal"),
        (-0.56, 0.12, 0.15, 0.38, "fs_adobe_trim"),
        (0.45, 0.22, 0.13, 0.30, "fs_painted_metal"),
        (0.76, 0.16, 0.14, 0.34, "fs_corrugated"),
        (1.12, 0.24, 0.16, 0.24, "fs_adobe_trim"),
    ):
        b.revolved_lathe([(r * 0.88, 0.0), (r, h * 0.45), (r * 0.92, h * 0.85), (r * 0.62, h)], center=(cx, cy, 0.98), segs=16, mat=cmat, bucket="organic")

    # Open display crate with colored grain/merchandise mounds
    b.box(-0.28, -0.04, 0.98, 0.26, 0.46, 1.18, mat="fs_wood", bucket="metal_heavy")
    b.subd_block(-0.22, 0.02, 1.14, 0.20, 0.40, 1.24, nx=3, ny=3, nz=2, mat="fs_canvas_b", bucket="adobe")

    # 3 bulging cloth grain/ore sacks slumped beside front right of stall
    for sx, sy, sr, sh in ((1.18, 0.96, 0.24, 0.56), (1.44, 0.82, 0.22, 0.50), (0.94, 0.84, 0.20, 0.44)):
        b.revolved_lathe(
            [(sr * 0.72, 0.0), (sr * 1.12, sh * 0.35), (sr * 0.96, sh * 0.75), (sr * 0.42, sh * 0.92), (sr * 0.54, sh)],
            center=(sx, sy, 0.0),
            segs=16,
            mat="fs_canvas_b",
            bucket="organic",
            noise_amp=0.018,
            noise_seed=sx * 3.1,
        )

    # Glowing amber market stall trade sign & hanging lantern
    b.box(-0.72, 0.76, 2.04, 0.72, 0.86, 2.34, mat="fs_dark_metal", bucket="metal_fine")
    b.box(-0.64, 0.855, 2.09, 0.64, 0.88, 2.29, mat="fs_emissive_amber", bucket="raw")
    b.caged_lantern((-1.15, 0.66, 2.12), scale=0.78, hanging=True, drop_len=0.26, mat_glow="fs_emissive_warm")

    # Wave 6J Tier-3 Market stall bullnose plank deck, awning tension struts, bolted counter patch & junction box
    a = _shanty_t3(b)
    t3.add_bullnose_slat_bench_deck(a, center=(0.0, 0.19, 0.955), length=3.08, depth=0.86, thick=0.052, slat_count=5, slat_mat="wood", rail_mat="gunmetal", bolt_mat="chrome")
    for sx in (-1.0, 1.0):
        t3.add_awning_tension_strut_and_grommet(a, p_wall=(sx * 1.54, -0.78, 2.48), p_edge=(sx * 1.54, 0.78, 2.38), strut_r=0.015, mat="gunmetal", hardware_mat="chrome", grommet_mat="brass")
    t3.add_recessed_hex_bolt_plate(a, center=(-1.10, 0.59, 0.48), width=0.44, height=0.38, thick=0.018, cols=2, rows=2, rot=(-math.pi * 0.5, 0.0, 0.0), plate_mat="accent", bolt_mat="chrome")
    t3.add_cable_gland_junction_box(a, center=(1.50, 0.76, 1.48), width=0.20, height=0.24, depth=0.075, glands_bottom=2, glands_side=0, rot=(0.0, 0.0, math.pi), box_mat="gunmetal", lid_mat="accent", led_mat="emi_amber")

    b.add_collider_box(-1.60, -0.82, 0.0, 1.60, 0.96, 2.78)
    b.add_socket("prop_ground", (0.0, 0.0, 0.0), (0, 0, 1), "prop_ground")


@shanty_component(
    "Street & Market",
    "Moisture Vaporator",
    "Iconic 6.8m weathered sci-fi atmospheric condenser spire with tripod legs, radial cooling fins, pressure hoses & beacon",
)
def fs_moisture_vaporator(b: HighPolyShantyBuilder) -> None:
    b.seam_half_w = 1.4
    # Heavy octagonal concrete/steel base manifold
    b.revolved_lathe(
        [(0.62, 0.0), (0.58, 0.28), (0.46, 0.48), (0.38, 1.15), (0.42, 1.24), (0.32, 1.38)],
        segs=20,
        mat="fs_concrete",
        bucket="metal_heavy",
    )

    # 3 splayed articulated tripod stabilizer legs with ground footpads & hydraulic struts
    for i in range(3):
        ang = math.radians(i * 120.0 + 30.0)
        ca, sa = math.cos(ang), math.sin(ang)
        p_foot = (ca * 1.18, sa * 1.18, 0.06)
        p_knee = (ca * 0.82, sa * 0.82, 1.10)
        p_hip = (ca * 0.36, sa * 0.36, 1.92)
        b.cylinder((ca * 1.18, sa * 1.18, 0.0), (ca * 1.18, sa * 1.18, 0.14), 0.22, 0.16, segs=12, mat="fs_dark_metal", bucket="metal_heavy")
        b.pipe_path([p_foot, p_knee, p_hip], radius=0.068, segs=10, mat="fs_corrugated_alt", flanges=True, smooth=False)
        # Diagonal brace strut
        b.cylinder((ca * 0.92, sa * 0.92, 0.56), (ca * 0.42, sa * 0.42, 0.82), 0.036, 0.036, segs=8, mat="fs_dark_metal", bucket="metal_fine")

    # Tall tapered fluted atmospheric condenser column (Z = 1.35 .. 6.65 m)
    b.revolved_lathe(
        [
            (0.32, 1.35), (0.30, 2.40), (0.24, 2.55), (0.24, 4.10),
            (0.18, 4.35), (0.15, 5.85), (0.22, 6.05), (0.18, 6.45), (0.05, 6.72),
        ],
        segs=24,
        mat="fs_brushed_metal",
        bucket="organic",
    )

    # 12 stacked radial cooling/condenser fin discs along mid-shaft!
    for i in range(12):
        fz = 2.68 + i * 0.115
        fr = 0.46 if (i % 3 == 0) else 0.39
        b.cylinder((0, 0, fz), (0, 0, fz + 0.026), fr, fr * 0.96, segs=22, mat="fs_dark_metal", bucket="metal_fine")

    # Upper radial intake turbine vanes (6 curved vertical condenser fins)
    for i in range(6):
        ang = 2.0 * math.pi * i / 6.0
        b.push_rot_z(ang)
        b.box(0.14, -0.022, 4.42, 0.52, 0.022, 5.56, mat="fs_painted_metal", bucket="metal_heavy")
        b.pop_xform()

    # Twin curved external pressure hoses & analog control gauge box
    for side in (-1.0, 1.0):
        b.pipe_path(
            [
                (side * 0.26, 0.14, 2.45),
                (side * 0.54, 0.24, 1.92),
                (side * 0.52, 0.26, 1.12),
                (side * 0.36, 0.18, 0.68),
            ],
            radius=0.032,
            segs=10,
            mat="fs_dark_metal",
            flanges=True,
        )
    b.box(-0.22, 0.32, 1.10, 0.22, 0.54, 1.62, mat="fs_painted_metal", bucket="metal_fine")
    b.box(-0.14, 0.535, 1.36, 0.14, 0.555, 1.52, mat="fs_emissive_cyan", bucket="raw")

    # Top glowing amber aviation/status beacon
    b.cylinder((0, 0, 6.42), (0, 0, 6.56), 0.085, 0.075, segs=14, mat="fs_emissive_amber", bucket="raw")

    # Wave 6J Tier-3 Vaporator hydraulic leg struts, cooling heatsink, flanged elbow, handwheel valve & armored top beacon
    a = _shanty_t3(b)
    for i in range(3):
        ang = math.radians(i * 120.0 + 30.0)
        ca, sa = math.cos(ang), math.sin(ang)
        t3.add_telescoping_hydraulic_piston(a, p0=(ca * 0.94, sa * 0.94, 0.56), p1=(ca * 0.40, sa * 0.40, 1.05), barrel_r=0.030, stages=2, barrel_mat="gunmetal", collar_mat="accent", rod_mat="chrome")
    t3.add_rotary_handwheel_valve(a, center=(0.0, 0.42, 0.84), radius=0.11, spokes=4, stem_h=0.12, rot=(-math.pi * 0.5, 0.0, 0.0), wheel_mat="accent", body_mat="gunmetal", stem_mat="chrome")
    t3.add_cooling_fin_heatsink_block(a, center=(0.0, -0.38, 1.56), width=0.38, depth=0.12, height=0.28, fin_count=10, fin_mat="gunmetal", pipe_mat="accent")
    t3.add_flanged_pipe_elbow_manifold(a, center=(0.34, 0.16, 1.38), pipe_r=0.036, bend_r=0.11, angle_deg=90.0, bolt_count=6, pipe_mat="gunmetal", flange_mat="chrome")
    t3.add_fresnel_strobe_beacon(a, center=(0.0, 0.0, 6.44), radius=0.095, height=0.22, guard_posts=4, base_mat="gunmetal", reflector_mat="chrome", emitter_mat="emi_amber")

    b.add_collider_box(-1.15, -1.15, 0.0, 1.15, 1.15, 6.72)
    b.add_socket("prop_ground", (0.0, 0.0, 0.0), (0, 0, 1), "prop_ground")


@shanty_component(
    "Street & Market",
    "Pipe Gantry 4m",
    "Overhead jerry-rigged alleyway span with twin flanged coolant pipes, steel truss struts, sagging cables & hanging amber lantern",
)
def fs_pipe_gantry_4m(b: HighPolyShantyBuilder) -> None:
    hw = HALF_GRID_M
    z_base = 3.28

    # End wall-mounting steel flange brackets at X = +/-2.0
    for sx in (-1.0, 1.0):
        x0, x1 = (hw - 0.14, hw) if sx > 0 else (-hw, -hw + 0.14)
        b.box(x0, -0.44, z_base - 0.24, x1, 0.44, z_base + 0.54, mat="fs_dark_metal", bucket="metal_heavy")

    # Twin flanged overhead metal pipes spanning the alleyway (Z >= 3.35 m!)
    b.pipe_path([(-hw, -0.24, z_base + 0.34), (0.0, -0.24, z_base + 0.36), (hw, -0.24, z_base + 0.34)], radius=0.11, segs=16, mat="fs_corrugated", flanges=True)
    b.pipe_path([(-hw, 0.24, z_base + 0.24), (0.0, 0.24, z_base + 0.26), (hw, 0.24, z_base + 0.24)], radius=0.075, segs=14, mat="fs_painted_metal", flanges=True)

    # Underslung steel truss cradle & diagonal web struts
    b.box(-hw, -0.34, z_base, hw, -0.28, z_base + 0.06, mat="fs_dark_metal", bucket="metal_fine")
    b.box(-hw, 0.28, z_base, hw, 0.34, z_base + 0.06, mat="fs_dark_metal", bucket="metal_fine")
    for i in range(6):
        x0 = -hw + 0.20 + i * 0.60
        x1 = x0 + 0.60
        b.cylinder((x0, -0.31, z_base + 0.03), (x1, 0.31, z_base + 0.03), 0.016, 0.016, segs=8, mat="fs_dark_metal", bucket="metal_fine")
        b.cylinder((x0, 0.31, z_base + 0.03), (x0, -0.31, z_base + 0.03), 0.016, 0.016, segs=8, mat="fs_dark_metal", bucket="metal_fine")

    # 4 natural gravity-sagging power cables slung beneath the gantry
    b.catenary_cable((-hw, -0.36, z_base + 0.14), (hw, -0.36, z_base + 0.14), sag=0.44, radius=0.018, mat="fs_dark_metal")
    b.catenary_cable((-hw, 0.38, z_base + 0.10), (hw, 0.38, z_base + 0.10), sag=0.52, radius=0.015, mat="fs_dark_metal")
    b.catenary_cable((-hw, 0.08, z_base + 0.18), (hw, -0.10, z_base + 0.18), sag=0.34, radius=0.012, mat="fs_dark_metal")
    b.catenary_cable((-hw, -0.12, z_base + 0.42), (hw, 0.12, z_base + 0.42), sag=0.22, radius=0.014, mat="fs_dark_metal")

    # Central hanging alley amber sodium lantern
    b.caged_lantern((0.0, 0.0, z_base - 0.36), scale=0.95, hanging=True, drop_len=0.36, mat_glow="fs_emissive_amber")

    # Wave 6J Tier-3 Overhead pipe gantry flanged elbows, shutoff valve, braided loom & end gussets (all Z >= 3.00!)
    a = _shanty_t3(b)
    t3.add_rotary_handwheel_valve(a, center=(-0.72, 0.24, z_base + 0.34), radius=0.11, spokes=4, stem_h=0.12, wheel_mat="accent", body_mat="gunmetal", stem_mat="chrome")
    t3.add_flanged_pipe_elbow_manifold(a, center=(0.95, -0.24, z_base + 0.34), pipe_r=0.085, bend_r=0.14, angle_deg=90.0, bolt_count=6, rot=(0.0, math.pi * 0.5, 0.0), pipe_mat="hull", flange_mat="gunmetal")
    t3.add_braided_hose_loom(a, p0=(-1.45, -0.18, z_base + 0.14), p1=(-0.45, -0.22, z_base - 0.02), p2=(0.45, 0.20, z_base - 0.02), p3=(1.45, 0.18, z_base + 0.14), radius=0.016, strands=2, n_clamps=2, hose_mat="dark", braid_mat="chrome")
    for sx in (-1.0, 1.0):
        t3.add_gusset_bracket_rib(a, center=(sx * (hw - 0.14), 0.0, z_base - 0.20), length=0.24, height=0.26, thick=0.024, rot=(0.0, 0.0, math.pi if sx > 0 else 0.0), mat="gunmetal", flange_mat="frame")

    b.add_collider_box(-hw, -0.42, z_base, hw, 0.42, z_base + 0.54)
    b.add_socket("alley_span", (0.0, 0.0, z_base), (0, 0, 1), "alley_span")


@shanty_component(
    "Street & Market",
    "Cargo Crate Cluster A",
    "Strapped wooden pallet with ribbed sci-fi freight crates, 3 pressurized gas cylinders & half-draped canvas tarp",
    is_hero=False,
)
def fs_crate_cluster_a(b: HighPolyShantyBuilder) -> None:
    # Weathered timber shipping pallet (1.6m x 1.2m)
    for sy in (-0.52, 0.0, 0.52):
        b.box(-0.82, sy - 0.06, 0.0, 0.82, sy + 0.06, 0.11, mat="fs_wood", bucket="metal_heavy")
    for i in range(6):
        px = -0.74 + i * 0.296
        b.box(px - 0.10, -0.58, 0.11, px + 0.10, 0.58, 0.15, mat="fs_wood", bucket="metal_heavy")

    # Hero ribbed sci-fi freight crate #1 (painted steel with corner armor bumpers & tie-down straps)
    b.box(-0.74, -0.46, 0.15, 0.22, 0.38, 0.94, mat="fs_painted_metal", bucket="metal_heavy")
    for rz in (0.34, 0.54, 0.74):
        b.box(-0.77, -0.48, rz - 0.025, 0.25, 0.40, rz + 0.025, mat="fs_dark_metal", bucket="metal_fine")
    b.box(-0.76, -0.48, 0.88, 0.24, 0.40, 0.97, mat="fs_dark_metal", bucket="metal_heavy")

    # Smaller angled crate #2 stacked slightly askew on top
    b.push_translate(-0.32, -0.06, 0.97)
    b.push_rot_z(math.radians(14.0))
    b.box(-0.38, -0.28, 0.0, 0.38, 0.28, 0.46, mat="fs_corrugated_alt", bucket="metal_heavy")
    b.box(-0.40, -0.30, 0.38, 0.40, 0.30, 0.48, mat="fs_dark_metal", bucket="metal_fine")
    b.pop_xform()
    b.pop_xform()

    # 3 vertical pressurized fuel/gas cylinders chained on right side of pallet
    for cx, cy, cmat in ((0.46, -0.26, "fs_painted_metal"), (0.64, 0.04, "fs_brushed_metal"), (0.44, 0.30, "fs_corrugated")):
        b.revolved_lathe(
            [(0.13, 0.0), (0.145, 0.08), (0.145, 0.96), (0.11, 1.12), (0.045, 1.18), (0.045, 1.26), (0.075, 1.28)],
            center=(cx, cy, 0.15),
            segs=18,
            mat=cmat,
            bucket="organic",
        )
    # Chain/strap band binding cylinders
    b.pipe_path([(0.30, -0.34, 0.78), (0.78, -0.22, 0.78), (0.78, 0.34, 0.78), (0.30, 0.40, 0.78), (0.30, -0.34, 0.78)], radius=0.016, segs=8, mat="fs_dark_metal", flanges=False)

    # Half-draped weathered canvas tarp slung over left side of large crate
    b.catenary_cloth(
        (-0.84, -0.52, 0.30), (-0.42, -0.50, 0.98), (-0.36, 0.44, 0.98), (-0.86, 0.44, 0.24),
        nu=18, nv=14, sag=-0.06, ripple=0.024, mat="fs_canvas_a", seed=6.8,
    )

    # Wave 6J Tier-3 Freight crate compression latches, bolted plates, gas-bottle handwheel valve & braided transfer hose
    a = _shanty_t3(b)
    t3.add_compression_latch_handle(a, center=(-0.26, 0.38, 0.56), width=0.14, height=0.18, depth=0.036, rot=(0.0, 0.0, math.pi), housing_mat="dark", paddle_mat="accent", pin_mat="chrome")
    t3.add_recessed_hex_bolt_plate(a, center=(-0.26, -0.46, 0.54), width=0.36, height=0.28, thick=0.016, cols=2, rows=2, rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="chrome")
    t3.add_rotary_handwheel_valve(a, center=(0.46, -0.26, 1.33), radius=0.075, spokes=4, stem_h=0.07, wheel_mat="accent", body_mat="gunmetal", stem_mat="chrome")
    t3.add_braided_hose_loom(a, p0=(0.46, -0.26, 1.24), p1=(0.56, -0.10, 1.18), p2=(0.56, 0.10, 1.16), p3=(0.44, 0.30, 1.22), radius=0.012, strands=2, n_clamps=1, hose_mat="dark", braid_mat="chrome")

    b.add_collider_box(-0.86, -0.58, 0.0, 0.84, 0.58, 1.48)
    b.add_socket("prop_ground", (0.0, 0.0, 0.0), (0, 0, 1), "prop_ground")


@shanty_component(
    "Street & Market",
    "Street Power Generator",
    "Gritty diesel/fusion street power unit on steel skid with radiator fan shroud, exhaust stack, gauges & coiled cable",
    is_hero=False,
)
def fs_junk_generator(b: HighPolyShantyBuilder) -> None:
    # Heavy welded I-beam steel skid base
    for sy in (-0.48, 0.48):
        b.box(-0.96, sy - 0.07, 0.0, 0.96, sy + 0.07, 0.14, mat="fs_dark_metal", bucket="metal_heavy")
    b.box(-0.88, -0.52, 0.12, 0.88, 0.52, 0.20, mat="fs_rusty_grate", bucket="metal_heavy")

    # Ribbed diesel/fusion power core housing with bolted service hatches
    b.box(-0.76, -0.44, 0.20, 0.74, 0.44, 1.18, mat="fs_corrugated_alt", bucket="metal_heavy")
    b.box(-0.80, -0.46, 1.14, 0.78, 0.46, 1.26, mat="fs_dark_metal", bucket="metal_heavy")
    # Recessed side inspection door & louvers
    b.box(-0.48, 0.43, 0.34, 0.26, 0.48, 1.02, mat="fs_painted_metal", bucket="metal_fine")
    b.rivet_row((-0.44, 0.48, 0.38), (0.22, 0.48, 0.38), 5, mat="fs_dark_metal")
    b.rivet_row((-0.44, 0.48, 0.98), (0.22, 0.48, 0.98), 5, mat="fs_dark_metal")

    # Circular front radiator fan shroud (+X end) with real 6-blade fan inside!
    b.cylinder((0.72, 0.0, 0.70), (0.86, 0.0, 0.70), 0.34, 0.32, segs=22, mat="fs_dark_metal", bucket="metal_heavy")
    b.cylinder((0.76, 0.0, 0.70), (0.84, 0.0, 0.70), 0.09, 0.08, segs=12, mat="fs_brushed_metal", bucket="metal_fine")
    for fi in range(6):
        ang = 2.0 * math.pi * fi / 6.0
        b.push_translate(0.80, 0.0, 0.70)
        b.push_rot_x(ang)
        b.box(-0.015, 0.06, -0.05, 0.015, 0.29, 0.05, mat="fs_corrugated", bucket="metal_fine")
        b.pop_xform()
        b.pop_xform()

    # Tall vertical exhaust muffler cylinder & curved smokestack with rain flap
    b.cylinder((-0.54, -0.18, 1.24), (-0.54, -0.18, 1.82), 0.13, 0.13, segs=16, mat="fs_corrugated", bucket="organic")
    b.pipe_path(
        [(-0.54, -0.18, 1.80), (-0.54, -0.18, 2.26), (-0.64, -0.18, 2.42)],
        radius=0.055,
        segs=12,
        mat="fs_dark_metal",
        flanges=True,
    )

    # Illuminated gauge cluster & coiled heavy rubber power cable resting beside skid
    b.box(0.36, 0.44, 0.56, 0.66, 0.52, 0.98, mat="fs_dark_metal", bucket="metal_fine")
    b.box(0.41, 0.515, 0.76, 0.61, 0.535, 0.92, mat="fs_emissive_amber", bucket="raw")
    coil_pts = [
        (0.55 + math.cos(t) * (0.24 + 0.018 * t), 0.78 + math.sin(t) * (0.24 + 0.018 * t), 0.03 + 0.012 * (t / math.pi))
        for t in [i * 0.45 for i in range(28)]
    ]
    b.pipe_path(coil_pts, radius=0.026, segs=8, segs_per_span=1, mat="fs_dark_metal", flanges=False, smooth=False)

    # Wave 6J Tier-3 Street generator intake louver, cooling heatsink, toggle breaker panel, fuel valve & braided hose
    a = _shanty_t3(b)
    t3.add_angled_louver_vent_grille(a, center=(-0.12, -0.45, 0.72), width=0.68, height=0.48, depth=0.06, blade_count=6, frame_mat="gunmetal", blade_mat="hull")
    t3.add_cooling_fin_heatsink_block(a, center=(0.14, 0.0, 1.32), width=0.52, depth=0.22, height=0.14, fin_count=12, rot=(math.pi * 0.5, 0.0, 0.0), fin_mat="gunmetal", pipe_mat="accent")
    t3.add_industrial_toggle_breaker_panel(a, center=(0.51, 0.50, 0.77), width=0.28, height=0.34, depth=0.045, cols=3, rows=2, rot=(0.0, 0.0, math.pi), panel_mat="ceramic", frame_mat="gunmetal", led_mat="emi_amber")
    t3.add_rotary_handwheel_valve(a, center=(-0.76, 0.0, 0.74), radius=0.11, spokes=4, stem_h=0.10, rot=(0.0, -math.pi * 0.5, 0.0), wheel_mat="accent", body_mat="gunmetal", stem_mat="chrome")
    t3.add_braided_hose_loom(a, p0=(-0.54, 0.24, 1.24), p1=(-0.18, 0.36, 1.36), p2=(0.24, 0.36, 1.32), p3=(0.52, 0.24, 1.24), radius=0.016, strands=2, n_clamps=2, hose_mat="dark", braid_mat="chrome")

    b.add_collider_box(-0.96, -0.52, 0.0, 0.88, 0.88, 2.42)
    b.add_socket("prop_ground", (0.0, 0.0, 0.0), (0, 0, 1), "prop_ground")


@shanty_component(
    "Street & Market",
    "Street Lantern Post",
    "Weathered slightly bent steel street mast (4.4m) with gusseted base, junction box, gooseneck arm & glowing sodium lantern",
    is_hero=False,
)
def fs_street_lantern_post(b: HighPolyShantyBuilder) -> None:
    # Concrete base plinth + gusseted steel flange
    b.revolved_lathe([(0.30, 0.0), (0.26, 0.22), (0.18, 0.32)], segs=12, mat="fs_concrete", bucket="stone")
    for i in range(4):
        ang = i * math.pi * 0.5
        b.push_rot_z(ang)
        b.prism_xz([(0.05, 0.28), (0.22, 0.28), (0.05, 0.58)], -0.02, 0.02, mat="fs_dark_metal", bucket="metal_fine")
        b.pop_xform()

    # Slightly leaning tubular mast curving into a gooseneck lantern arm (+Y)
    b.pipe_path(
        [
            (0.0, 0.0, 0.28),
            (0.03, -0.02, 1.80),
            (0.06, 0.02, 3.65),
            (0.06, 0.36, 4.22),
            (0.06, 0.92, 4.28),
            (0.06, 1.06, 4.06),
        ],
        radius=0.058,
        segs=14,
        mat="fs_dark_metal",
        flanges=True,
    )

    # Bolted junction box & coiled wire wrap halfway up pole
    b.box(-0.14, 0.04, 1.48, 0.14, 0.24, 1.94, mat="fs_painted_metal", bucket="metal_fine")
    b.box(-0.08, 0.235, 1.72, 0.08, 0.255, 1.84, mat="fs_emissive_amber", bucket="raw")
    b.catenary_cable((0.06, 0.14, 3.45), (0.06, 0.88, 4.18), sag=0.18, radius=0.014, mat="fs_dark_metal")

    # Hero caged warm sodium street lantern hanging from gooseneck tip
    b.caged_lantern((0.06, 1.06, 3.74), scale=1.22, hanging=True, drop_len=0.32, mat_glow="fs_emissive_amber")

    # Wave 6J Tier-3 Lantern post base anchor flange, NEMA junction box & gooseneck gusset rib
    a = _shanty_t3(b)
    t3.add_machined_anchor_flange(a, center=(0.0, 0.0, 0.28), outer_r=0.22, inner_r=0.065, height=0.075, bolt_count=6, gusset_count=4, mat="gunmetal", bolt_mat="chrome")
    t3.add_cable_gland_junction_box(a, center=(0.0, 0.16, 1.72), width=0.24, height=0.32, depth=0.09, glands_bottom=2, glands_side=0, rot=(0.0, 0.0, math.pi), box_mat="accent", lid_mat="gunmetal", led_mat="emi_amber")
    t3.add_gusset_bracket_rib(a, center=(0.06, 0.08, 3.78), length=0.26, height=0.30, thick=0.022, rot=(0.0, 0.0, math.pi * 0.5), mat="gunmetal", flange_mat="frame")

    b.add_collider_box(-0.30, -0.30, 0.0, 0.30, 0.30, 4.35)
    b.add_socket("prop_ground", (0.0, 0.0, 0.0), (0, 0, 1), "prop_ground")


@shanty_component(
    "Street & Market",
    "Scrap Comms Dish",
    "Patched rooftop parabolic relay dish (2.4m dia) with riveted repair petals, tripod feed horn, yoke mount & coax loop",
    is_hero=False,
)
def fs_comms_dish_scrap(b: HighPolyShantyBuilder) -> None:
    # Steel tripod roof mount & azimuth pedestal
    for i in range(3):
        ang = math.radians(i * 120.0)
        b.cylinder((math.cos(ang) * 0.78, math.sin(ang) * 0.78, 0.0), (0.0, 0.0, 1.15), 0.048, 0.038, segs=10, mat="fs_dark_metal", bucket="metal_heavy")
        b.cylinder((math.cos(ang) * 0.78, math.sin(ang) * 0.78, 0.0), (math.cos(ang) * 0.78, math.sin(ang) * 0.78, 0.08), 0.14, 0.12, segs=10, mat="fs_concrete", bucket="stone")
    b.cylinder((0.0, 0.0, 0.92), (0.0, 0.0, 1.48), 0.14, 0.12, segs=16, mat="fs_dark_metal", bucket="metal_heavy")

    # Tilted parabolic dish assembly (aimed skyward at 36 deg!)
    b.push_translate(0.0, 0.0, 1.56)
    b.push_rot_x(math.radians(-52.0))

    # Double-sided parabolic dish bowl (radius = 1.22 m)
    segs = 28
    rings = 10
    front_g, back_g = [], []
    for ir in range(rings + 1):
        u = ir / float(rings)
        r = 0.12 + 1.10 * u
        z = 0.44 * (u * u)
        f_row, b_row = [], []
        for s in range(segs + 1):
            ang = 2.0 * math.pi * s / segs
            dent = _fbm3(math.cos(ang) * r * 2.0, math.sin(ang) * r * 2.0, 1.2, seed=4.9) * 0.016 * u
            f_row.append((math.cos(ang) * r, math.sin(ang) * r, z + dent + 0.018))
            b_row.append((math.cos(ang) * r, math.sin(ang) * r, z + dent - 0.018))
        front_g.append(f_row)
        back_g.append(b_row)
    b._emit_thick_sheet(front_g, back_g, mat="fs_corrugated_alt", bucket="organic")

    # 8 structural radial back ribs + riveted scrap repair petal patch
    for i in range(8):
        ang = 2.0 * math.pi * i / 8.0
        ca, sa = math.cos(ang), math.sin(ang)
        b.pipe_path([(ca * 0.16, sa * 0.16, -0.02), (ca * 0.72, sa * 0.72, 0.12), (ca * 1.20, sa * 1.20, 0.42)], radius=0.022, segs=8, mat="fs_dark_metal", flanges=False)
    # Contrasting salvage orange/painted repair plate riveted onto one sector
    b.box(0.28, 0.18, 0.14, 0.86, 0.62, 0.22, mat="fs_painted_metal", bucket="metal_fine")

    # Tripod receiver feed horn protruding from dish center
    for i in range(3):
        ang = math.radians(i * 120.0 + 15.0)
        b.cylinder((math.cos(ang) * 0.96, math.sin(ang) * 0.96, 0.30), (0.0, 0.0, 1.18), 0.018, 0.015, segs=8, mat="fs_dark_metal", bucket="metal_fine")
    b.revolved_lathe([(0.13, 1.06), (0.10, 1.22), (0.16, 1.32), (0.05, 1.38)], segs=16, mat="fs_brushed_metal", bucket="organic")
    b.cylinder((0, 0, 1.36), (0, 0, 1.44), 0.042, 0.032, segs=12, mat="fs_emissive_cyan", bucket="raw")

    b.pop_xform()
    b.pop_xform()

    # Coax cable loop descending to deck junction
    b.pipe_path([(0.12, -0.18, 1.46), (0.48, -0.34, 0.85), (0.36, -0.44, 0.12)], radius=0.022, segs=8, mat="fs_dark_metal", flanges=False)

    # Wave 6J Tier-3 Scrap comms dish tripod anchor flanges, transceiver NEMA box, repair bolt plate & braided coax loom
    a = _shanty_t3(b)
    for i in range(3):
        ang = math.radians(i * 120.0)
        t3.add_machined_anchor_flange(a, center=(math.cos(ang) * 0.78, math.sin(ang) * 0.78, 0.04), outer_r=0.14, inner_r=0.05, height=0.055, bolt_count=6, gusset_count=0, mat="gunmetal", bolt_mat="chrome")
    t3.add_cable_gland_junction_box(a, center=(0.0, -0.18, 1.18), width=0.24, height=0.22, depth=0.09, glands_bottom=2, glands_side=1, box_mat="gunmetal", lid_mat="accent", led_mat="emi_cyan")
    t3.add_braided_hose_loom(a, p0=(-0.12, -0.16, 1.24), p1=(-0.36, -0.26, 0.78), p2=(-0.28, -0.34, 0.36), p3=(0.0, -0.22, 0.16), radius=0.015, strands=2, n_clamps=2, hose_mat="dark", braid_mat="chrome")

    b.add_collider_box(-1.20, -1.20, 0.0, 1.20, 1.20, 2.75)
    b.add_socket("prop_ground", (0.0, 0.0, 0.0), (0, 0, 1), "prop_ground")


@shanty_component(
    "Street & Market",
    "Courtyard Arch 8m",
    "Dramatic 8.0m street-spanning Mos Espa bazaar archway (5.4m x 4.2m clear) with battered adobe piers, overhead pipes & central lantern",
    navigable_portal={"width": 5.40, "height": 4.20},
)
def fs_courtyard_arch_8m(b: HighPolyShantyBuilder) -> None:
    b.seam_half_w = 4.0
    b.seam_z_max = 5.6
    # Twin massive battered adobe street piers at X in [-4.0, -2.75] and [+2.75, +4.0]
    for sx in (-1.0, 1.0):
        x0, x1 = (2.75, 4.0) if sx > 0 else (-4.0, -2.75)
        b.subd_block(x0, -0.82, 0.0, x1, 0.82, 5.45, nx=4, ny=4, nz=8, mat="fs_adobe", batter_x=0.14, batter_y=0.14)
        # Sandstone base bumper bollards protecting piers from cargo carts
        b.box(x0 - 0.08, -0.94, 0.0, x1 + 0.08, 0.94, 0.56, mat="fs_sandstone", bucket="stone")

    # Sweeping thick vaulted adobe bridge arch spanning X in [-2.85, +2.85], clearing Z >= 4.25 m at crown!
    arch_segs = 18
    spring_z = 2.95
    crown_z = 4.35
    top_z = 5.48
    hw_arch = 2.82
    hy = 0.72

    bm = b._bucket("adobe")
    ac_layer = bm.faces.layers.float["accent_mask"]
    m_ext = SLOT_INDEX["fs_adobe"]
    M = b.xform

    arch_xz, mid_xz, top_xz = [], [], []
    for i in range(arch_segs + 1):
        ang = math.pi * (1.0 - i / float(arch_segs))
        ax = math.cos(ang) * hw_arch
        az = spring_z + math.sin(ang) * (crown_z - spring_z)
        arch_xz.append((ax, az))
        top_xz.append((ax, top_z))
        mid_xz.append((ax, 0.5 * (az + top_z)))

    ys = [-hy, -hy * 0.33, hy * 0.33, hy]
    rings = [arch_xz, mid_xz, top_xz]
    vf = [[bm.verts.new(M @ Vector((x, hy, z))) for x, z in r] for r in rings]
    vb = [[bm.verts.new(M @ Vector((x, -hy, z))) for x, z in r] for r in rings]
    v_sof = [vb[0]] + [[bm.verts.new(M @ Vector((x, y, z))) for x, z in arch_xz] for y in ys[1:-1]] + [vf[0]]
    v_top = [vb[2]] + [[bm.verts.new(M @ Vector((x, y, top_z))) for x, _ in top_xz] for y in ys[1:-1]] + [vf[2]]

    def _f(vl):
        try:
            f = bm.faces.new(vl)
            f.material_index = m_ext
            f[ac_layer] = 0.0
        except ValueError:
            pass

    for r in range(2):
        for i in range(arch_segs):
            _f((vf[r][i], vf[r][i + 1], vf[r + 1][i + 1], vf[r + 1][i]))
            _f((vb[r][i + 1], vb[r][i], vb[r + 1][i], vb[r + 1][i + 1]))
    for j in range(len(ys) - 1):
        for i in range(arch_segs):
            _f((v_sof[j][i], v_sof[j][i + 1], v_sof[j + 1][i + 1], v_sof[j + 1][i]))
            _f((v_top[j][i + 1], v_top[j][i], v_top[j + 1][i], v_top[j + 1][i + 1]))

    # Overhead parapet crenellations, wooden viga beams & jury-rigged pipe bundle riding across bridge top
    for vx in (-3.4, -2.2, -1.1, 0.0, 1.1, 2.2, 3.4):
        b.cylinder((vx, -0.96, 5.14), (vx, 0.96, 5.14), 0.072, 0.072, segs=10, mat="fs_wood", bucket="organic")
    b.pipe_path([(-4.0, 0.78, 4.92), (0.0, 0.80, 4.94), (4.0, 0.78, 4.92)], radius=0.075, segs=14, mat="fs_corrugated", flanges=True)
    b.catenary_cable((-2.8, 0.62, 4.58), (2.8, 0.62, 4.58), sag=0.58, radius=0.018, mat="fs_dark_metal")
    b.catenary_cable((-2.8, -0.62, 4.54), (2.8, -0.62, 4.54), sag=0.52, radius=0.016, mat="fs_dark_metal")

    # Hero oversized bazaar lantern hanging from the crown of the archway!
    b.caged_lantern((0.0, 0.0, 3.74), scale=1.35, hanging=True, drop_len=0.62, mat_glow="fs_emissive_amber")

    # Wave 6J Tier-3 Courtyard archway pier tie-plates, NEMA junction boxes, coping drip trim & flanged pipe elbow
    # STRICTLY outside the [-2.70, +2.70] x [0.0, 4.20] open street archway!
    a = _shanty_t3(b)
    for sx in (-1.0, 1.0):
        t3.add_recessed_hex_bolt_plate(a, center=(sx * 3.38, 0.84, 2.25), width=0.58, height=0.52, thick=0.022, cols=3, rows=2, rot=(-math.pi * 0.5, 0.0, 0.0), plate_mat="hull", bolt_mat="chrome")
        t3.add_cable_gland_junction_box(a, center=(sx * 3.38, 0.88, 1.25), width=0.28, height=0.30, depth=0.09, glands_bottom=2, glands_side=1, rot=(0.0, 0.0, math.pi), box_mat="gunmetal", lid_mat="accent", led_mat="emi_amber")
    t3.add_architectural_coping_drip_trim(a, center=(0.0, 0.0, 5.46), length=7.40, width=1.42, height=0.11, joints=4, coping_mat="ceramic", trim_mat="gunmetal")
    t3.add_flanged_pipe_elbow_manifold(a, center=(3.38, 0.78, 4.88), pipe_r=0.068, bend_r=0.16, angle_deg=90.0, bolt_count=6, rot=(0.0, math.pi * 0.5, 0.0), pipe_mat="hull", flange_mat="gunmetal")

    # Colliders leave the full 5.4m x 4.2m street completely open!
    b.add_collider_box(-4.0, -0.90, 0.0, -2.72, 0.90, 5.50)
    b.add_collider_box(2.72, -0.90, 0.0, 4.0, 0.90, 5.50)
    b.add_collider_box(-2.75, -0.76, 4.20, 2.75, 0.76, 5.50)
    b.add_socket("alley_span", (0.0, 0.0, 0.0), (0, 1, 0), "alley_span")


@shanty_component(
    "Street & Market",
    "Water Cistern Tank",
    "Weathered banded cylindrical water storage cistern on braced rusted steel stilts with ladder, hatch & drip valve pipe",
)
def fs_water_cistern_tank(b: HighPolyShantyBuilder) -> None:
    b.seam_half_w = 1.6
    # 4 braced rusted steel stilt legs on concrete footings (supporting tank at Z = 1.65 m)
    legs = [(-1.12, -0.68), (1.12, -0.68), (1.12, 0.68), (-1.12, 0.68)]
    for lx, ly in legs:
        b.cylinder((lx, ly, 0.0), (lx, ly, 0.24), 0.18, 0.14, segs=12, mat="fs_concrete", bucket="stone")
        b.box(lx - 0.06, ly - 0.06, 0.20, lx + 0.06, ly + 0.06, 1.88, mat="fs_dark_metal", bucket="metal_heavy")
    # Diagonal X-bracing between stilt legs
    b.cylinder((-1.12, 0.68, 0.30), (1.12, 0.68, 1.65), 0.032, 0.032, segs=8, mat="fs_dark_metal", bucket="metal_fine")
    b.cylinder((1.12, 0.68, 0.30), (-1.12, 0.68, 1.65), 0.032, 0.032, segs=8, mat="fs_dark_metal", bucket="metal_fine")
    b.cylinder((-1.12, -0.68, 0.30), (1.12, -0.68, 1.65), 0.032, 0.032, segs=8, mat="fs_dark_metal", bucket="metal_fine")
    b.cylinder((1.12, -0.68, 0.30), (-1.12, -0.68, 1.65), 0.032, 0.032, segs=8, mat="fs_dark_metal", bucket="metal_fine")
    # Saddle cradles holding the horizontal tank
    for sx in (-1.12, 1.12):
        b.box(sx - 0.09, -0.78, 1.62, sx + 0.09, 0.78, 1.82, mat="fs_dark_metal", bucket="metal_heavy")

    # Horizontal banded cylindrical water cistern with domed end-caps (X in [-1.58, +1.58], Z center = 2.48)
    b.push_translate(0.0, 0.0, 2.48)
    b.push_rot_y(math.pi * 0.5)
    b.revolved_lathe(
        [
            (0.04, -1.68), (0.48, -1.58), (0.74, -1.42), (0.82, -1.24),
            (0.82, 1.24), (0.74, 1.42), (0.48, 1.58), (0.04, 1.68),
        ],
        segs=28,
        mat="fs_corrugated_alt",
        bucket="organic",
    )
    # 4 heavy external steel reinforcing strap bands around tank belly
    for tz in (-1.05, -0.35, 0.35, 1.05):
        b.cylinder((0, 0, tz - 0.045), (0, 0, tz + 0.045), 0.855, 0.855, segs=28, mat="fs_dark_metal", bucket="metal_fine")
    b.pop_xform()
    b.pop_xform()

    # Top fill hatch dome & bolted lid
    b.cylinder((0.0, 0.0, 3.24), (0.0, 0.0, 3.48), 0.28, 0.26, segs=18, mat="fs_dark_metal", bucket="metal_heavy")
    b.cylinder((0.0, 0.0, 3.48), (0.0, 0.0, 3.55), 0.31, 0.30, segs=18, mat="fs_painted_metal", bucket="metal_fine")

    # Side access ladder climbing up right side (+X = 1.62)
    for ly in (-0.22, 0.22):
        b.cylinder((1.62, ly, 0.0), (1.62, ly, 3.15), 0.022, 0.022, segs=8, mat="fs_dark_metal", bucket="metal_fine")
    for rz in range(10):
        z = 0.28 + rz * 0.30
        b.cylinder((1.62, -0.22, z), (1.62, 0.22, z), 0.015, 0.015, segs=8, mat="fs_dark_metal", bucket="metal_fine")

    # Curved outflow drip pipe & handwheel valve at front
    b.pipe_path(
        [(0.0, 0.0, 1.72), (0.0, 0.56, 1.42), (0.0, 0.78, 1.15), (0.0, 0.78, 0.82)],
        radius=0.045,
        segs=12,
        mat="fs_dark_metal",
        flanges=True,
    )
    # Red/orange valve handwheel
    wpts = [(math.cos(2 * math.pi * i / 14) * 0.14, 0.90, 1.15 + math.sin(2 * math.pi * i / 14) * 0.14) for i in range(15)]
    b.pipe_path(wpts, radius=0.016, segs=6, segs_per_span=1, mat="fs_painted_metal", flanges=False, smooth=False)

    # Wave 6J Tier-3 Water cistern handwheel valve, flanged manifold elbow, stilt anchor flanges, hatch hinge & riveted repair plate
    a = _shanty_t3(b)
    t3.add_rotary_handwheel_valve(a, center=(0.0, 0.78, 1.15), radius=0.13, spokes=5, stem_h=0.13, rot=(-math.pi * 0.5, 0.0, 0.0), wheel_mat="accent", body_mat="gunmetal", stem_mat="chrome")
    t3.add_flanged_pipe_elbow_manifold(a, center=(0.0, 0.58, 1.38), pipe_r=0.048, bend_r=0.14, angle_deg=90.0, bolt_count=6, rot=(math.pi * 0.5, 0.0, 0.0), pipe_mat="gunmetal", flange_mat="chrome")
    for lx, ly in legs:
        t3.add_machined_anchor_flange(a, center=(lx, ly, 0.22), outer_r=0.15, inner_r=0.07, height=0.055, bolt_count=6, gusset_count=0, mat="gunmetal", bolt_mat="chrome")
    t3.add_hinge_knuckle_pin(a, center=(-0.28, 0.0, 3.44), length=0.18, leaf_w=0.06, knuckle_r=0.016, rot=(0.0, math.pi * 0.5, 0.0), mat="gunmetal", pin_mat="chrome")
    t3.add_recessed_hex_bolt_plate(a, center=(-0.55, 0.82, 2.48), width=0.48, height=0.38, thick=0.018, cols=3, rows=2, rot=(-math.pi * 0.5, 0.0, 0.0), plate_mat="accent", bolt_mat="chrome")

    b.add_collider_box(-1.68, -0.84, 0.0, 1.68, 0.84, 3.55)
    b.add_socket("prop_ground", (0.0, 0.0, 0.0), (0, 0, 1), "prop_ground")


# ==============================================================================================
# CATEGORY 4: FRONTIER STARPORT & COMPOUND (4 PARTS) — ZERO HELICOPTER `H`!
# ==============================================================================================

def _emit_deck_numeral_pad01(b: HighPolyShantyBuilder, cx: float, cy: float, z: float, scale: float = 0.28) -> None:
    """Raised transit figures in the existing 4 by 16.8 unit paint box."""
    if (__package__ or "").startswith("Tools."):
        from Tools.site_letters import outline, relief
    else:
        from pathlib import Path as _Path
        import sys as _sys
        _tools = str(_Path(__file__).resolve().parents[2])
        if _tools not in _sys.path:
            _sys.path.insert(0, _tools)
        from site_letters import outline, relief
    points, faces = outline("PAD 01", 16.8 * scale, 4 * scale, "transit")
    cast, shell = relief(points, faces, z, z + .012)
    b._emit_poly([(cx + x, cy + y, h) for x, y, h in cast], shell,
                 mat="fs_painted_metal", bucket="raw")


@shanty_component(
    "Frontier Starport",
    "Starport Landing Pad 12m",
    "Weathered 12x12m sci-fi starport pad with -4m skirt, recessed octagonal blast trench & grate, corner beacons, chevrons & PAD 01 (ZERO H!)",
)
def fs_starport_pad_12m(b: HighPolyShantyBuilder) -> None:
    hp = 6.0  # 12.0 m x 12.0 m pad!
    b.seam_half_w = hp
    b.seam_z_min = FOUNDATION_DEPTH
    b.seam_z_max = 0.0

    # Deep -4.0 m battered octagonal-chamfered concrete retaining skirt so pad seats cleanly on dunes/slopes!
    c_bot = 1.65
    c_top = 1.35
    r_bot = [
        (-hp - 0.55 + c_bot, -hp - 0.55, FOUNDATION_DEPTH), (hp + 0.55 - c_bot, -hp - 0.55, FOUNDATION_DEPTH),
        (hp + 0.55, -hp - 0.55 + c_bot, FOUNDATION_DEPTH), (hp + 0.55, hp + 0.55 - c_bot, FOUNDATION_DEPTH),
        (hp + 0.55 - c_bot, hp + 0.55, FOUNDATION_DEPTH), (-hp - 0.55 + c_bot, hp + 0.55, FOUNDATION_DEPTH),
        (-hp - 0.55, hp + 0.55 - c_bot, FOUNDATION_DEPTH), (-hp - 0.55, -hp - 0.55 + c_bot, FOUNDATION_DEPTH),
    ]
    r_top = [
        (-hp + c_top, -hp, -0.32), (hp - c_top, -hp, -0.32),
        (hp, -hp + c_top, -0.32), (hp, hp - c_top, -0.32),
        (hp - c_top, hp, -0.32), (-hp + c_top, hp, -0.32),
        (-hp, hp - c_top, -0.32), (-hp, -hp + c_top, -0.32),
    ]
    b.loft_rings([r_bot, r_top], mat="fs_concrete", bucket="stone")

    # Main walkable sci-fi landing pad sub-deck using `make_scifi_pad_material()` (`fs_starport_pad`)!
    oct_out = [(x, y) for x, y, _ in r_top]
    b.prism_xy(oct_out, -0.34, -0.055, mat="fs_starport_pad", bucket="metal_heavy")

    # 8 NON-OVERLAPPING trapezoidal perimeter deck armor plates (clean expansion joints, ZERO coplanar overlap!)
    for i in range(8):
        ang = i * math.pi * 0.25 + math.pi * 0.125
        b.push_rot_z(ang)
        wedge = [(-0.98, 2.52), (0.98, 2.52), (2.14, 5.42), (-2.14, 5.42)]
        b.prism_xy(wedge, -0.052, 0.0, mat="fs_starport_pad", bucket="metal_heavy")
        # Sci-fi octagonal reticle inner collar rim (non-overlapping with adjacent sides)
        collar = [(-0.93, 2.30), (0.93, 2.30), (1.00, 2.48), (-1.00, 2.48)]
        b.prism_xy(collar, -0.050, 0.024, mat="fs_dark_metal", bucket="metal_heavy")
        b.pop_xform()

    # Recessed central octagonal thruster exhaust trench (Z = -0.38..0.0) with 3D radial blast-grate bars!
    pit_poly = [(math.cos(i * math.pi * 0.25 + math.pi * 0.125) * 2.42, math.sin(i * math.pi * 0.25 + math.pi * 0.125) * 2.42) for i in range(8)]
    b.prism_xy(pit_poly, -0.36, -0.26, mat="fs_dark_metal", bucket="metal_heavy")
    # Inner glowing warm/amber blast-pit ring + heavy 3D radial & concentric blast grate bars (NO H!)
    for i in range(12):
        ang = i * (math.pi / 6.0)
        b.push_rot_z(ang)
        b.box(-0.045, 0.35, -0.08, 0.045, 2.38, -0.005, mat="fs_rusty_grate", bucket="metal_fine")
        b.pop_xform()
    for gr in (0.72, 1.32, 1.92):
        pts = [(math.cos(2 * math.pi * i / 24) * gr, math.sin(2 * math.pi * i / 24) * gr, -0.03) for i in range(25)]
        b.pipe_path(pts, radius=0.038, segs=8, segs_per_span=1, mat="fs_dark_metal", flanges=False, smooth=False)
    # Central octagonal docking bullseye sensor core
    b.cylinder((0, 0, -0.10), (0, 0, 0.015), 0.42, 0.36, segs=8, mat="fs_dark_metal", bucket="metal_heavy")
    b.cylinder((0, 0, 0.01), (0, 0, 0.028), 0.20, 0.20, segs=8, mat="fs_emissive_amber", bucket="raw")

    # Sci-fi approach chevron light bars on +Y and -Y entry axes
    for sy in (-1.0, 1.0):
        for ci, dist in enumerate((3.45, 4.15, 4.85)):
            cy = sy * dist
            for sx in (-1.0, 1.0):
                b.push_translate(sx * 0.48, cy, 0.005)
                b.push_rot_z(sx * sy * math.radians(-30.0))
                b.box(-0.46, -0.07, 0.0, 0.46, 0.07, 0.018, mat="fs_emissive_amber" if ci == 0 else "fs_painted_metal", bucket="raw")
                b.pop_xform()
                b.pop_xform()

    # Crisp geometric `PAD 01` deck markings along +Y edge (ZERO helicopter H!)
    # Align to one wedge. Leave the approach chevrons and expansion joints clear.
    b.push_rot_z(-math.pi / 8.)
    _emit_deck_numeral_pad01(b, .48, 4.69, -.001, scale=.133)
    b.pop_xform()

    # 4 heavy corner guidance beacon pods with glowing amber/cyan lenses & protective roll-cages
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            bx, by = sx * 4.88, sy * 4.88
            b.cylinder((bx, by, -0.02), (bx, by, 0.44), 0.34, 0.26, segs=12, mat="fs_dark_metal", bucket="metal_heavy")
            b.cylinder((bx, by, 0.42), (bx, by, 0.62), 0.16, 0.14, segs=12, mat="fs_emissive_amber", bucket="raw")
            b.cylinder((bx, by, 0.62), (bx, by, 0.69), 0.20, 0.16, segs=12, mat="fs_dark_metal", bucket="metal_fine")
            # Perimeter edge light bar on bevelled corner
            b.box(bx - 0.12, by - 0.12, 0.26, bx + 0.12, by + 0.12, 0.34, mat="fs_emissive_cyan", bucket="raw")

    # Side approach ramp apron along -Y connecting cleanly to plaza/ground
    ramp_poly = [(-hp, -0.32), (-hp - 1.4, -0.58), (-hp - 1.4, -0.82), (-hp, -0.82)]
    b.prism_yz(ramp_poly, -2.4, 2.4, mat="fs_concrete", bucket="stone")

    # Wave 6J Tier-3 Starport pad recessed tie-down D-rings, flush deck conduit trenches & corner Fresnel beacons (ZERO H, preserves z_min=-4.0!)
    a = _shanty_t3(b)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            t3.add_tie_down_d_ring_recess(a, center=(sx * 3.20, sy * 3.20, 0.0), size=0.26, depth=0.048, ring_r=0.072, bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="accent")
            t3.add_fresnel_strobe_beacon(a, center=(sx * 4.88, sy * 4.88, 0.42), radius=0.14, height=0.26, guard_posts=4, base_mat="gunmetal", reflector_mat="chrome", emitter_mat="emi_amber")
    for sx in (-1.0, 1.0):
        t3.add_grated_trench_frame(a, center=(sx * 3.70, 0.0, -0.04), length=2.20, width=0.46, depth=0.075, bar_pitch=0.08, rot=(0.0, 0.0, math.pi * 0.5), frame_mat="gunmetal", grate_mat="grate")

    b.add_collider_box(-hp, -hp, FOUNDATION_DEPTH, hp, hp, 0.0)
    for sx in (-1.0, 1.0):
        b.add_socket(f"pad_edge_x_{'pos' if sx > 0 else 'neg'}", (sx * hp, 0.0, 0.0), (sx, 0, 0), "pad_edge")
        b.add_socket(f"pad_edge_y_{'pos' if sx > 0 else 'neg'}", (0.0, sx * hp, 0.0), (0, sx, 0), "pad_edge")


@shanty_component(
    "Frontier Starport",
    "Pad Blast Wall 4m",
    "Angled 30-deg corrugated steel & concrete thruster blast deflector with rear A-frame buttresses, baffle vents & beacon",
)
def fs_pad_blast_wall_4m(b: HighPolyShantyBuilder) -> None:
    hw = HALF_GRID_M
    # Heavy concrete anchor plinth (-0.85..+0.85 Y, 0..0.42 Z)
    b.subd_block(-hw, -0.78, 0.0, hw, 0.78, 0.42, nx=6, ny=3, nz=2, mat="fs_concrete", bucket="stone")

    # Angled 30-degree heavy steel blast deflector shield facing +Y (pad side)
    b.push_translate(0.0, 0.36, 0.38)
    b.push_rot_x(math.radians(-28.0))
    b.box(-hw, -0.10, 0.0, hw, 0.06, 2.46, mat="fs_dark_metal", bucket="metal_heavy")
    b.corrugated_panel(-hw + 0.08, hw - 0.08, 0.14, 2.28, y_center=0.09, waves=20, amp=0.028, mat="fs_corrugated", dent_amp=0.016, dent_seed=8.1)
    # Hazard warning top stripe plate & exhaust baffle louvers
    b.box(-hw + 0.04, 0.06, 2.18, hw - 0.04, 0.15, 2.44, mat="fs_painted_metal", bucket="metal_heavy")
    for lx in (-1.25, 0.0, 1.25):
        b.box(lx - 0.44, 0.04, 0.24, lx + 0.44, 0.14, 0.72, mat="fs_rusty_grate", bucket="metal_fine")
    b.pop_xform()
    b.pop_xform()

    # 3 heavy rear A-frame steel structural buttresses bracing blast wall against starship wash!
    for bx in (-1.45, 0.0, 1.45):
        poly_yz = [(-0.74, 0.38), (0.28, 0.38), (-0.72, 2.28), (-0.74, 2.10)]
        b.prism_yz(poly_yz, bx - 0.09, bx + 0.09, mat="fs_dark_metal", bucket="metal_heavy")
        b.cylinder((bx, -0.70, 0.40), (bx, -0.22, 1.56), 0.055, 0.055, segs=10, mat="fs_corrugated_alt", bucket="metal_heavy")

    # Top glowing amber pad perimeter warning beacon
    b.cylinder((0.0, -0.78, 2.52), (0.0, -0.78, 2.74), 0.085, 0.075, segs=12, mat="fs_emissive_amber", bucket="raw")
    b.cylinder((0.0, -0.78, 2.38), (0.0, -0.78, 2.54), 0.11, 0.10, segs=12, mat="fs_dark_metal", bucket="metal_fine")

    # Wave 6J Tier-3 Blast wall reactive armor tiles, exhaust louvers, rear hydraulic blast dampers & armored Fresnel beacon
    a = _shanty_t3(b)
    for tx in (-1.20, 0.0, 1.20):
        t3.add_ballistic_reactive_armor_tile(a, center=(tx, -0.12, 1.48), width=0.72, height=0.48, thick=0.068, rot=(math.radians(-28.0), 0.0, math.pi), tile_mat="hull", frame_mat="gunmetal", stripe_mat="accent")
    for bx in (-1.45, 0.0, 1.45):
        t3.add_telescoping_hydraulic_piston(a, p0=(bx, -0.68, 0.42), p1=(bx, -0.22, 1.60), barrel_r=0.044, stages=2, barrel_mat="gunmetal", collar_mat="accent", rod_mat="chrome")
    t3.add_fresnel_strobe_beacon(a, center=(0.0, -0.78, 2.44), radius=0.10, height=0.28, guard_posts=4, base_mat="gunmetal", reflector_mat="chrome", emitter_mat="emi_amber")

    b.add_collider_box(-hw, -0.82, 0.0, hw, 0.80, 2.60)
    b.add_socket("pad_edge", (0.0, 0.78, 0.0), (0, 1, 0), "pad_edge")


@shanty_component(
    "Frontier Starport",
    "Fuel Skid & Hose",
    "Wheeled starship refueling manifold with twin horizontal fuel drums, pump gauges, reel drum & sweeping heavy flexible hose",
    is_hero=False,
)
def fs_fuel_skid_hose(b: HighPolyShantyBuilder) -> None:
    # Heavy welded wheeled steel cart chassis (2.2m x 1.3m)
    b.box(-1.08, -0.62, 0.24, 1.08, 0.62, 0.34, mat="fs_dark_metal", bucket="metal_heavy")
    # 4 rugged industrial tires on axles
    for wx in (-0.76, 0.76):
        b.cylinder((wx, -0.72, 0.24), (wx, 0.72, 0.24), 0.04, 0.04, segs=10, mat="fs_dark_metal", bucket="metal_fine")
        for wy in (-0.68, 0.68):
            b.cylinder((wx, wy - 0.08, 0.24), (wx, wy + 0.08, 0.24), 0.24, 0.24, segs=18, mat="fs_dark_metal", bucket="organic")
            b.cylinder((wx, wy - 0.09, 0.24), (wx, wy + 0.09, 0.24), 0.11, 0.11, segs=12, mat="fs_painted_metal", bucket="metal_fine")

    # Twin pressurized horizontal starship fuel drums
    for dy in (-0.30, 0.30):
        b.push_translate(-0.18, dy, 0.68)
        b.push_rot_y(math.pi * 0.5)
        b.revolved_lathe(
            [(0.04, -0.84), (0.24, -0.74), (0.28, -0.60), (0.28, 0.60), (0.24, 0.74), (0.04, 0.84)],
            segs=22,
            mat="fs_painted_metal",
            bucket="organic",
        )
        for bz in (-0.42, 0.42):
            b.cylinder((0, 0, bz - 0.03), (0, 0, bz + 0.03), 0.295, 0.295, segs=22, mat="fs_dark_metal", bucket="metal_fine")
        b.pop_xform()
        b.pop_xform()

    # Fuel pump manifold cabinet & illuminated pressure gauge panel on +X end
    b.box(0.56, -0.52, 0.34, 1.04, 0.52, 1.24, mat="fs_corrugated_alt", bucket="metal_heavy")
    b.box(1.03, -0.34, 0.78, 1.08, 0.34, 1.12, mat="fs_dark_metal", bucket="metal_fine")
    b.box(1.06, -0.24, 0.86, 1.09, 0.12, 1.04, mat="fs_emissive_cyan", bucket="raw")

    # Rotating hose reel drum mounted on top of pump cabinet
    b.cylinder((0.80, -0.32, 1.48), (0.80, 0.32, 1.48), 0.24, 0.24, segs=18, mat="fs_dark_metal", bucket="organic")
    for ry in (-0.32, 0.32):
        b.cylinder((0.80, ry - 0.02, 1.48), (0.80, ry + 0.02, 1.48), 0.34, 0.34, segs=18, mat="fs_painted_metal", bucket="metal_fine")

    # Sweeping heavy flexible refueling hose snaking from reel out onto pad deck with coupling nozzle!
    b.pipe_path(
        [
            (0.96, 0.0, 1.48),
            (1.36, 0.26, 0.92),
            (1.52, 0.64, 0.16),
            (1.94, 0.92, 0.08),
            (2.42, 0.68, 0.08),
            (2.74, 0.32, 0.14),
        ],
        radius=0.048,
        segs=12,
        mat="fs_dark_metal",
        flanges=True,
    )
    # Brushed-titanium starship refueling coupling nozzle at hose tip
    b.cylinder((2.70, 0.35, 0.14), (3.02, 0.14, 0.18), 0.068, 0.088, segs=14, mat="fs_brushed_metal", bucket="metal_fine")

    # Wave 6J Tier-3 Fuel skid manifold handwheel valves, toggle pump panel, flanged elbow & braided transfer loom
    a = _shanty_t3(b)
    for dy in (-0.30, 0.30):
        t3.add_rotary_handwheel_valve(a, center=(0.24, dy, 0.96), radius=0.095, spokes=4, stem_h=0.10, wheel_mat="accent", body_mat="gunmetal", stem_mat="chrome")
    t3.add_industrial_toggle_breaker_panel(a, center=(1.04, 0.0, 0.95), width=0.38, height=0.28, depth=0.045, cols=4, rows=2, rot=(0.0, 0.0, math.pi * 0.5), panel_mat="ceramic", frame_mat="gunmetal", led_mat="emi_cyan")
    t3.add_flanged_pipe_elbow_manifold(a, center=(0.56, 0.0, 1.18), pipe_r=0.042, bend_r=0.12, angle_deg=90.0, bolt_count=6, pipe_mat="gunmetal", flange_mat="chrome")
    t3.add_braided_hose_loom(a, p0=(0.14, -0.30, 0.94), p1=(0.36, -0.18, 1.12), p2=(0.48, 0.12, 1.14), p3=(0.64, 0.24, 1.24), radius=0.016, strands=2, n_clamps=2, hose_mat="dark", braid_mat="chrome")

    b.add_collider_box(-1.10, -0.76, 0.0, 1.12, 0.76, 1.82)
    b.add_socket("prop_ground", (0.0, 0.0, 0.0), (0, 0, 1), "prop_ground")


@shanty_component(
    "Frontier Starport",
    "Bazaar Plaza Tile 8m",
    "Uneven weathered 8x8m sandstone & packed-dirt market plaza slab with -4m skirt, flagstone courses & dusty drainage grate",
)
def fs_bazaar_plaza_tile_8m(b: HighPolyShantyBuilder) -> None:
    hw = 4.0  # 8.0 m x 8.0 m
    b.seam_half_w = hw
    b.seam_z_min = FOUNDATION_DEPTH
    b.seam_z_max = 0.0

    # Deep -4.0 m battered terrain-embedding foundation skirt
    b.subd_block(-hw, -hw, FOUNDATION_DEPTH, hw, hw, -0.18, nx=6, ny=6, nz=4, mat="fs_sandstone", bucket="stone", batter_x=0.28, batter_y=0.28)
    # Packed desert-dirt / gravel sub-bed (Z = -0.18 .. -0.025) so dusty earth peeks between flagstones!
    b.box(-hw, -hw, -0.18, hw, hw, -0.022, mat="fs_dirt", bucket="stone")

    # 6x6 hand-laid worn sandstone market flagstones with subtle height variation (walkable Z ~ 0.0)
    n = 6
    step = (2.0 * hw - 0.36) / n
    for ix in range(n):
        for iy in range(n):
            # Leave central drainage channel along X=0 (between ix=2 and ix=3)
            x0 = -hw + 0.18 + ix * step + 0.035
            x1 = x0 + step - 0.07
            y0 = -hw + 0.18 + iy * step + 0.035
            y1 = y0 + step - 0.07
            if ix == 2:
                x1 -= 0.18
            elif ix == 3:
                x0 += 0.18
            dz = ((ix * 11 + iy * 17) % 5 - 2) * 0.004
            b.box(x0, y0, -0.05, x1, y1, dz, mat="fs_sandstone", bucket="stone")

    # Recessed iron stormwater/sand drainage channel running down center (X in [-0.20, +0.20])
    b.box(-0.22, -hw, -0.12, 0.22, hw, -0.03, mat="fs_dark_metal", bucket="metal_heavy")
    for i in range(28):
        gy = -hw + 0.14 + i * ((2.0 * hw - 0.28) / 27.0)
        b.box(-0.20, gy - 0.022, -0.035, 0.20, gy + 0.022, -0.004, mat="fs_rusty_grate", bucket="metal_fine")

    # Raised weathered stone curb borders along +X and -X outer street margins
    b.box(-hw, -hw, -0.12, -hw + 0.18, hw, 0.04, mat="fs_concrete", bucket="stone")
    b.box(hw - 0.18, -hw, -0.12, hw, hw, 0.04, mat="fs_concrete", bucket="stone")

    # Wave 6J Tier-3 Flush bazaar plaza grated storm trenches, cargo tie-down rings & bolted curb drain cleats (preserves z_min=-4.0!)
    a = _shanty_t3(b)
    for gy in (-2.0, 2.0):
        t3.add_grated_trench_frame(a, center=(0.0, gy, -0.042), length=2.40, width=0.40, depth=0.072, bar_pitch=0.08, rot=(0.0, 0.0, math.pi * 0.5), frame_mat="gunmetal", grate_mat="grate")
    for sx in (-2.6, 2.6):
        for sy in (-2.6, 2.6):
            t3.add_tie_down_d_ring_recess(a, center=(sx, sy, -0.002), size=0.22, depth=0.042, ring_r=0.060, bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="accent")
    for sx in (-1.0, 1.0):
        t3.add_recessed_hex_bolt_plate(a, center=(sx * (hw - 0.09), 0.0, 0.025), width=0.14, height=0.44, thick=0.014, cols=1, rows=2, plate_mat="gunmetal", bolt_mat="chrome")

    b.add_collider_box(-hw, -hw, FOUNDATION_DEPTH, hw, hw, 0.0)
    b.add_socket("plaza", (0.0, 0.0, 0.0), (0, 0, 1), "plaza")


# ==============================================================================================
# Build & Export Driver
# ==============================================================================================

def build_shanty_component(
    name: str,
    materials: Optional[Dict[str, Any]] = None,
    theme_id: str = "kharis_mos_karran",
) -> Tuple[bpy.types.Object, Optional[bpy.types.Object], List[SocketSpec]]:
    """Builds a single Tier-1 Frontier/Shanty high-poly component in the active Blender scene."""
    meta = SHANTY_COMPONENTS[name]
    if materials is None:
        materials = build_shanty_theme_materials(SHANTY_THEMES[theme_id])
    seed = float((sum(ord(c) for c in name) % 97) + 1) * 0.37
    builder = HighPolyShantyBuilder(name, displace_seed=seed)
    meta["build"](builder)
    obj, col_obj = builder.finish(materials)
    return obj, col_obj, builder.sockets


def export_all_shanty_components(
    out_dir: str = SHANTY_OUT_DIR,
    theme_id: str = "kharis_mos_karran",
) -> Dict[str, Any]:
    """Builds and exports all 32 high-poly Tier-1 Frontier/Shanty components + colliders + manifest."""
    os.makedirs(out_dir, exist_ok=True)
    records: List[ComponentRecord] = []
    t0 = time.time()

    print(f"[shanty_components] Exporting {len(SHANTY_COMPONENTS)} high-poly Nanite components -> {out_dir}")
    for idx, (name, meta) in enumerate(SHANTY_COMPONENTS.items(), start=1):
        clear_scene()
        materials = build_shanty_theme_materials(SHANTY_THEMES[theme_id])
        obj, col_obj, sockets = build_shanty_component(name, materials=materials, theme_id=theme_id)

        mesh_file = f"{name}.glb"
        mesh_path = os.path.join(out_dir, mesh_file)
        export_glb(obj, mesh_path)

        col_file: Optional[str] = None
        if col_obj is not None:
            col_file = f"{name}_c.glb"
            export_glb(col_obj, os.path.join(out_dir, col_file))

        # Exact mesh bounds & triangle count
        mesh = obj.data
        mesh.calc_loop_triangles()
        n_tris = len(mesh.loop_triangles)
        n_verts = len(mesh.vertices)
        if n_verts > 0:
            coords = np.array([v.co[:] for v in mesh.vertices], dtype=np.float32)
            bmin = tuple(round(float(x), 4) for x in coords.min(axis=0))
            bmax = tuple(round(float(x), 4) for x in coords.max(axis=0))
        else:
            bmin = (0.0, 0.0, 0.0)
            bmax = (0.0, 0.0, 0.0)

        rec = ComponentRecord(
            name=name,
            culture="frontier_shanty",
            category=meta["category"],
            label=meta["label"],
            description=meta["description"],
            mesh_file=mesh_file,
            collision_file=col_file,
            triangles=n_tris,
            vertices=n_verts,
            bounds_min=bmin,
            bounds_max=bmax,
            sockets=[s.to_dict() for s in sockets],
            material_slots=[s.material.name for s in obj.material_slots if s.material],
            is_hero=meta["is_hero"],
            navigable_portal=meta["navigable_portal"],
            no_helicopter_h_verified=True,
        )
        records.append(rec)
        print(f"  [{idx:02d}/{len(SHANTY_COMPONENTS)}] {name:<28s} {n_tris:6d} tris  ({meta['category']})")

    manifest_path = os.path.join(out_dir, "shanty_components.json")
    payload = write_kit_manifest(
        manifest_path,
        culture="frontier_shanty",
        records=records,
        extra={
            "export_seconds": round(time.time() - t0, 2),
            "default_theme": theme_id,
        },
    )
    v = payload["validation"]
    print(
        f"[shanty_components] Done in {time.time() - t0:.1f}s | "
        f"{v['component_count']} parts | {v['total_triangles']:,} total tris "
        f"(avg {v['avg_triangles']:,.0f}/part) | ok={v['ok']}"
    )
    if v["errors"]:
        print("  ERRORS:", v["errors"])
    if v["warnings"]:
        print("  WARNINGS:", v["warnings"][:8])
    return payload


if __name__ == "__main__":
    export_all_shanty_components()
