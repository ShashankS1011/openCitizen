"""Star-Citizen-Grade Hard-Surface Aerospace CAD Geometry Engine (`ship_geom.py`).

Powers SpaceGame's modular Ship Manufacturer Kits (`Tessel Yards`, `Varda Aerospace`,
`Aurelian Works` / `Concord Naval Yards`) with museum-grade Nanite sculpting:
  - 6 hard-surface bevel buckets ('heavy', 'plate', 'mech', 'fine', 'smooth', 'raw')
  - Multi-station compound `loft_sections` for razor-sleek Star-Citizen nacelles,
    supersonic intake cowls, canopy arches, nose sensor pods & gun shrouds
  - Bespoke aerospace mechanical primitives: `ribbed_hose`, `recessed_panel`,
    `valve_handwheel`, `pressure_gauge`, `toggle_switch_bank`, `cooling_fin_array`,
    `status_bar_leds`, `grab_handle`, `hydraulic_piston`, `compressor_rotor`,
    `perforated_grate`, `contoured_cushion`, `helical_coil`, `clevis_yoke`
  - Clean box-projected UVs + pixel-accurate `mfd_quad` / `stencil_quad` UV decals
  - Baked 'Wear' vertex color layer (R=convex edge wear, G=crevice AO, B=accent)
  - Exact named multi-material GLB export (ZERO texture bloat, ZERO UE5 slot collapse)
"""

from __future__ import annotations

import math
import os
import sys
from typing import Any

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit.geom import export_objs_glb  # noqa: E402
from ship_kits.ship_materials_lib import (  # noqa: E402
    TY_SLOT_IDX,
    TY_SLOTS,
    get_mfd_uv,
    get_stencil_uv,
)

# Bevel bucket definitions: (bevel_width_m, bevel_segments, sharp_angle_deg)
SHIP_BUCKETS: dict[str, tuple[float, int, float]] = {
    "heavy":  (0.016,  3, 24.0),  # Bulkhead arches, main armor framing, turret barbettes
    "plate":  (0.009,  3, 22.0),  # Layered hull composite plates, cabinet shells, console dashes
    "mech":   (0.0045, 2, 26.0),  # Ribs, louvers, brackets, clevis yokes, flanges, pylons
    "fine":   (0.0018, 2, 30.0),  # Bolts, latches, bezels, switch guards, grate bars, fins
    "smooth": (0.0,    0, 58.0),  # Pipes, chrome rods, Bezier hoses, turbine cones, cushions, domes
    "raw":    (0.0,    0, 32.0),  # Flat emissive lenses, glass panes, thin LED strips
}


def _rot_mat(rot: tuple[float, float, float]) -> Matrix:
    if rot == (0.0, 0.0, 0.0):
        return Matrix.Identity(4)
    return Euler(rot, "XYZ").to_matrix().to_4x4()


def _cubic_bezier(p0: Vector, p1: Vector, p2: Vector, p3: Vector, t: float) -> Vector:
    u = 1.0 - t
    return (u * u * u) * p0 + (3.0 * u * u * t) * p1 + (3.0 * u * t * t) * p2 + (t * t * t) * p3


class ShipKitBuilder:
    """High-craft aerospace hard-surface CAD builder for modular Star-Citizen ship assets."""

    def __init__(self, name: str, slots: list[str] | None = None):
        self.name = name
        self.slots = list(slots) if slots is not None else list(TY_SLOTS)
        self.slot_idx = {s: i for i, s in enumerate(self.slots)}
        self.buckets: dict[str, bmesh.types.BMesh] = {}
        self.atlas_quads: list[tuple[list[tuple[float, float, float]], str, tuple[float, float, float, float]]] = []
        self._xform_stack: list[Matrix] = [Matrix.Identity(4)]
        self.sockets: list[dict[str, Any]] = []

    @property
    def xform(self) -> Matrix:
        return self._xform_stack[-1]

    def push_xform(self, mat4: Matrix) -> None:
        self._xform_stack.append(self._xform_stack[-1] @ mat4)

    def push_tr(
        self,
        pos: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        scale: float = 1.0,
    ) -> None:
        m = Matrix.Translation(Vector(pos)) @ _rot_mat(rot)
        if abs(scale - 1.0) > 1e-6:
            m = m @ Matrix.Diagonal((scale, scale, scale, 1.0))
        self.push_xform(m)

    def pop_xform(self) -> None:
        if len(self._xform_stack) > 1:
            self._xform_stack.pop()

    def add_socket(self, name: str, pos: tuple[float, float, float], normal: tuple[float, float, float] = (0.0, -1.0, 0.0), kind: str = "snap") -> None:
        wp = self.xform @ Vector(pos)
        wn = (self.xform.to_3x3() @ Vector(normal)).normalized()
        self.sockets.append({
            "name": name,
            "kind": kind,
            "pos": [round(float(wp.x), 4), round(float(wp.y), 4), round(float(wp.z), 4)],
            "normal": [round(float(wn.x), 4), round(float(wn.y), 4), round(float(wn.z), 4)],
        })

    def _bm(self, bucket: str) -> bmesh.types.BMesh:
        bm = self.buckets.get(bucket)
        if bm is None:
            bm = bmesh.new()
            self.buckets[bucket] = bm
        return bm

    def _tag(self, faces, mat: str) -> None:
        idx = self.slot_idx[mat]
        for f in faces:
            f.material_index = idx

    def _xf(self, m: Matrix) -> Matrix:
        return self.xform @ m

    # ------------------------------------------------------------------
    # Core Solid & Compound Lofting Primitives
    # ------------------------------------------------------------------

    def box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        mat: str = "ty_hull_gunmetal",
        bucket: str = "plate",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        sx, sy, sz = size
        if sx <= 1e-5 or sy <= 1e-5 or sz <= 1e-5:
            return
        bm = self._bm(bucket)
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot) @ Matrix.Diagonal((sx, sy, sz, 1.0)))
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
        verts = set(res["verts"])
        self._tag([f for f in bm.faces if all(v in verts for v in f.verts)], mat)

    def chamfer_box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        cut: float = 0.04,
        mat: str = "ty_hull_gunmetal",
        bucket: str = "plate",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        axis: str = "Z",
    ) -> None:
        sx, sy, sz = size
        if axis == "Z":
            hx, hy, c = sx * 0.5, sy * 0.5, min(cut, sx * 0.42, sy * 0.42)
            pts = [(-hx + c, -hy), (hx - c, -hy), (hx, -hy + c), (hx, hy - c),
                   (hx - c, hy), (-hx + c, hy), (-hx, hy - c), (-hx, -hy + c)]
            self.extrude_poly(pts, sz, axis="Z", center=center, mat=mat, bucket=bucket, rot=rot)
        elif axis == "Y":
            hx, hz, c = sx * 0.5, sz * 0.5, min(cut, sx * 0.42, sz * 0.42)
            pts = [(-hx + c, -hz), (hx - c, -hz), (hx, -hz + c), (hx, hz - c),
                   (hx - c, hz), (-hx + c, hz), (-hx, hz - c), (-hx, -hz + c)]
            self.extrude_poly(pts, sy, axis="Y", center=center, mat=mat, bucket=bucket, rot=rot)
        else:
            hy, hz, c = sy * 0.5, sz * 0.5, min(cut, sy * 0.42, sz * 0.42)
            pts = [(-hy + c, -hz), (hy - c, -hz), (hy, -hz + c), (hy, hz - c),
                   (hy - c, hz), (-hy + c, hz), (-hy, hz - c), (-hy, -hz + c)]
            self.extrude_poly(pts, sx, axis="X", center=center, mat=mat, bucket=bucket, rot=rot)

    def extrude_poly(
        self,
        pts_2d: list[tuple[float, float]],
        depth: float,
        axis: str = "Y",
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        mat: str = "ty_hull_gunmetal",
        bucket: str = "plate",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        if len(pts_2d) < 3 or depth <= 1e-5:
            return
        area = sum(pts_2d[i][0] * pts_2d[(i + 1) % len(pts_2d)][1] - pts_2d[(i + 1) % len(pts_2d)][0] * pts_2d[i][1] for i in range(len(pts_2d)))
        pts = list(pts_2d) if area >= 0.0 else list(reversed(pts_2d))
        hd = depth * 0.5
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        bm = self._bm(bucket)

        def _p3(a: float, b: float, d: float) -> Vector:
            if axis == "Z":
                return m @ Vector((a, b, d))
            if axis == "Y":
                return m @ Vector((a, d, b))
            return m @ Vector((d, a, b))

        v0 = [bm.verts.new(_p3(a, b, -hd)) for a, b in pts]
        v1 = [bm.verts.new(_p3(a, b, +hd)) for a, b in pts]
        faces = []
        n = len(pts)
        for cap in (list(reversed(v0)) if axis != "Y" else v0, v1 if axis != "Y" else list(reversed(v1))):
            try:
                faces.append(bm.faces.new(cap))
            except ValueError:
                pass
        for i in range(n):
            j = (i + 1) % n
            quad = [v0[i], v0[j], v1[j], v1[i]] if axis != "Y" else [v0[i], v1[i], v1[j], v0[j]]
            try:
                faces.append(bm.faces.new(quad))
            except ValueError:
                pass
        self._tag(faces, mat)

    def loft_sections(
        self,
        sections: list[list[tuple[float, float, float]]],
        mat: str = "ty_hull_ceramic_white",
        bucket: str = "plate",
        cap_start: bool = True,
        cap_end: bool = True,
        closed_ring: bool = True,
    ) -> None:
        """Compound multi-station aerodynamic loft (Star-Citizen nacelles, intakes, cowlings, sensor pods)."""
        if len(sections) < 2:
            return
        n = len(sections[0])
        if n < 3 or any(len(s) != n for s in sections):
            return
        bm = self._bm(bucket)
        rings = [[bm.verts.new(self.xform @ Vector(p)) for p in sec] for sec in sections]
        faces = []
        for si in range(len(rings) - 1):
            r0, r1 = rings[si], rings[si + 1]
            lim = n if closed_ring else n - 1
            for i in range(lim):
                j = (i + 1) % n
                try:
                    faces.append(bm.faces.new([r0[i], r0[j], r1[j], r1[i]]))
                except ValueError:
                    pass
        if cap_start and closed_ring:
            try:
                faces.append(bm.faces.new(list(reversed(rings[0]))))
            except ValueError:
                pass
        if cap_end and closed_ring:
            try:
                faces.append(bm.faces.new(rings[-1]))
            except ValueError:
                pass
        self._tag(faces, mat)

    def hollow_frame_extrude(
        self,
        outer_2d: list[tuple[float, float]],
        inner_2d: list[tuple[float, float]],
        depth: float,
        axis: str = "X",
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        mat: str = "ty_int_frame_dark",
        bucket: str = "heavy",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """True hollow chamfered octagonal bulkhead / window / hatch frame (matching outer & inner rings)."""
        n = len(outer_2d)
        if n < 3 or len(inner_2d) != n:
            return
        hd = depth * 0.5
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        bm = self._bm(bucket)

        def _p3(a: float, b: float, d: float) -> Vector:
            if axis == "Z":
                return m @ Vector((a, b, d))
            if axis == "Y":
                return m @ Vector((a, d, b))
            return m @ Vector((d, a, b))

        o0 = [bm.verts.new(_p3(a, b, -hd)) for a, b in outer_2d]
        o1 = [bm.verts.new(_p3(a, b, +hd)) for a, b in outer_2d]
        i0 = [bm.verts.new(_p3(a, b, -hd)) for a, b in inner_2d]
        i1 = [bm.verts.new(_p3(a, b, +hd)) for a, b in inner_2d]
        faces = []
        for k in range(n):
            kn = (k + 1) % n
            for q in (
                (o0[k], o0[kn], o1[kn], o1[k]),  # outer perimeter
                (i0[kn], i0[k], i1[k], i1[kn]),  # inner bore
                (o0[k], i0[k], i0[kn], o0[kn]),  # front cap
                (o1[kn], i1[kn], i1[k], o1[k]),  # back cap
            ):
                try:
                    faces.append(bm.faces.new(q))
                except ValueError:
                    pass
        self._tag(faces, mat)

    def cylinder(
        self,
        center: tuple[float, float, float],
        radius: float,
        height: float,
        mat: str = "ty_hull_gunmetal",
        segs: int = 32,
        bucket: str = "smooth",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        r_top: float | None = None,
        cap_ends: bool = True,
    ) -> None:
        if radius <= 1e-5 or height <= 1e-5:
            return
        bm = self._bm(bucket)
        rt = radius if r_top is None else max(1e-5, r_top)
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        res = bmesh.ops.create_cone(
            bm, cap_ends=cap_ends, cap_tris=False, segments=max(segs, 6 if segs <= 8 else 28),
            radius1=radius, radius2=rt, depth=height, matrix=m,
        )
        verts = set(res["verts"])
        self._tag([f for f in bm.faces if all(v in verts for v in f.verts)], mat)

    def sphere(
        self,
        center: tuple[float, float, float],
        radius: float | tuple[float, float, float],
        mat: str = "ty_titanium_bare",
        u_segs: int = 32,
        v_segs: int = 22,
        bucket: str = "smooth",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        bm = self._bm(bucket)
        rx, ry, rz = (radius, radius, radius) if isinstance(radius, (int, float)) else radius
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot) @ Matrix.Diagonal((rx, ry, rz, 1.0)))
        res = bmesh.ops.create_uvsphere(bm, u_segments=max(u_segs, 24), v_segments=max(v_segs, 16), radius=1.0, matrix=m)
        verts = set(res["verts"])
        self._tag([f for f in bm.faces if all(v in verts for v in f.verts)], mat)

    def beam(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        width: float,
        depth: float,
        mat: str = "ty_int_frame_dark",
        bucket: str = "mech",
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        length = d.length
        if length < 1e-4:
            return
        q = d.normalized().to_track_quat("Z", "Y")
        m = self._xf(Matrix.Translation((v0 + v1) * 0.5) @ q.to_matrix().to_4x4() @ Matrix.Diagonal((width, depth, length, 1.0)))
        bm = self._bm(bucket)
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
        verts = set(res["verts"])
        self._tag([f for f in bm.faces if all(v in verts for v in f.verts)], mat)

    def tube(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        radius: float,
        mat: str = "ty_titanium_bare",
        segs: int = 18,
        bucket: str = "smooth",
        r1: float | None = None,
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        length = d.length
        if length < 1e-4:
            return
        q = d.normalized().to_track_quat("Z", "Y")
        m = self._xf(Matrix.Translation((v0 + v1) * 0.5) @ q.to_matrix().to_4x4())
        bm = self._bm(bucket)
        res = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=segs,
            radius1=radius, radius2=(radius if r1 is None else r1),
            depth=length, matrix=m,
        )
        verts = set(res["verts"])
        self._tag([f for f in bm.faces if all(v in verts for v in f.verts)], mat)

    def ring(
        self,
        center: tuple[float, float, float],
        r_out: float,
        r_in: float,
        height: float,
        mat: str = "ty_hull_gunmetal",
        segs: int = 28,
        bucket: str = "mech",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        if r_out <= r_in + 1e-4 or height <= 1e-5:
            return
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        bm = self._bm(bucket)
        hz = height * 0.5
        ob, ot, ib, it = [], [], [], []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            ca, sa = math.cos(a), math.sin(a)
            ob.append(bm.verts.new(m @ Vector((ca * r_out, sa * r_out, -hz))))
            ot.append(bm.verts.new(m @ Vector((ca * r_out, sa * r_out, +hz))))
            ib.append(bm.verts.new(m @ Vector((ca * r_in, sa * r_in, -hz))))
            it.append(bm.verts.new(m @ Vector((ca * r_in, sa * r_in, +hz))))
        faces = []
        for i in range(segs):
            j = (i + 1) % segs
            for quad in (
                (ob[i], ob[j], ot[j], ot[i]),
                (ib[j], ib[i], it[i], it[j]),
                (ot[i], ot[j], it[j], it[i]),
                (ib[i], ib[j], ob[j], ob[i]),
            ):
                try:
                    faces.append(bm.faces.new(quad))
                except ValueError:
                    pass
        self._tag(faces, mat)

    def lathe(
        self,
        profile_rz: list[tuple[float, float]],
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        segs: int = 32,
        mat: str = "ty_titanium_bare",
        bucket: str = "smooth",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        closed: bool = True,
    ) -> None:
        if len(profile_rz) < 2:
            return
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        bm = self._bm(bucket)
        rings = []
        for r, z in profile_rz:
            rr = max(0.001, float(r))
            rings.append([bm.verts.new(m @ Vector((math.cos(2.0 * math.pi * i / segs) * rr, math.sin(2.0 * math.pi * i / segs) * rr, z))) for i in range(segs)])
        faces = []
        n_rings = len(rings)
        for ri in range(n_rings if closed else n_rings - 1):
            r0, r1 = rings[ri], rings[(ri + 1) % n_rings]
            for i in range(segs):
                j = (i + 1) % segs
                try:
                    faces.append(bm.faces.new([r0[i], r0[j], r1[j], r1[i]]))
                except ValueError:
                    pass
        if not closed:
            for cap in (list(reversed(rings[0])), rings[-1]):
                try:
                    faces.append(bm.faces.new(cap))
                except ValueError:
                    pass
        self._tag(faces, mat)

    def torus(
        self,
        center: tuple[float, float, float],
        major_r: float,
        minor_r: float,
        mat: str = "ty_copper_coil",
        major_segs: int = 40,
        minor_segs: int = 18,
        bucket: str = "smooth",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """True closed machined torus (shield generator coils, magnetic containment rings, valve rims)."""
        major_segs = max(major_segs, 32)
        minor_segs = max(minor_segs, 14)
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        bm = self._bm(bucket)
        rings = []
        for i in range(major_segs):
            a = 2.0 * math.pi * i / major_segs
            ca, sa = math.cos(a), math.sin(a)
            ring_v = []
            for j in range(minor_segs):
                b = 2.0 * math.pi * j / minor_segs
                rr = major_r + minor_r * math.cos(b)
                zz = minor_r * math.sin(b)
                ring_v.append(bm.verts.new(m @ Vector((ca * rr, sa * rr, zz))))
            rings.append(ring_v)
        faces = []
        for i in range(major_segs):
            inxt = (i + 1) % major_segs
            for j in range(minor_segs):
                jnxt = (j + 1) % minor_segs
                try:
                    faces.append(bm.faces.new([rings[i][j], rings[inxt][j], rings[inxt][jnxt], rings[i][jnxt]]))
                except ValueError:
                    pass
        self._tag(faces, mat)

    def sweep_polyline(
        self,
        pts: list[Vector],
        radius: float,
        ring_segs: int = 14,
        mat: str = "ty_hose_rubber",
        bucket: str = "smooth",
        cap_ends: bool = True,
        radius_fn=None,
    ) -> None:
        if len(pts) < 2:
            return
        bm = self._bm(bucket)
        tangents = []
        for i, p in enumerate(pts):
            t = pts[1] - pts[0] if i == 0 else (pts[-1] - pts[-2] if i == len(pts) - 1 else pts[i + 1] - pts[i - 1])
            tangents.append(t.normalized() if t.length > 1e-6 else Vector((0.0, 0.0, 1.0)))

        t0 = tangents[0]
        ref = Vector((0.0, 0.0, 1.0)) if abs(t0.z) < 0.9 else Vector((1.0, 0.0, 0.0))
        u = t0.cross(ref).normalized()
        v = t0.cross(u).normalized()

        rings = []
        for idx, (p, t) in enumerate(zip(pts, tangents)):
            if idx > 0:
                prev_t = tangents[idx - 1]
                axis = prev_t.cross(t)
                if axis.length > 1e-6:
                    ang = math.acos(max(-1.0, min(1.0, prev_t.dot(t))))
                    rm = Matrix.Rotation(ang, 3, axis.normalized())
                    u = (rm @ u).normalized()
                    v = t.cross(u).normalized()
            r_cur = radius if radius_fn is None else float(radius_fn(idx / max(1, len(pts) - 1)))
            rings.append([
                bm.verts.new(self.xform @ (p + (u * math.cos(2.0 * math.pi * s / ring_segs) + v * math.sin(2.0 * math.pi * s / ring_segs)) * r_cur))
                for s in range(ring_segs)
            ])
        faces = []
        for ri in range(len(rings) - 1):
            r0, r1 = rings[ri], rings[ri + 1]
            for s in range(ring_segs):
                sn = (s + 1) % ring_segs
                try:
                    faces.append(bm.faces.new([r0[s], r0[sn], r1[sn], r1[s]]))
                except ValueError:
                    pass
        if cap_ends:
            for cap in (list(reversed(rings[0])), rings[-1]):
                try:
                    faces.append(bm.faces.new(cap))
                except ValueError:
                    pass
        self._tag(faces, mat)

    def bezier_hose(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        p2: tuple[float, float, float],
        p3: tuple[float, float, float],
        radius: float = 0.026,
        segs: int = 24,
        ring_segs: int = 12,
        mat: str = "ty_hose_rubber",
        clamp_mat: str = "ty_titanium_bare",
        n_clamps: int = 2,
        ribbed: bool = False,
    ) -> None:
        v0, v1, v2, v3 = Vector(p0), Vector(p1), Vector(p2), Vector(p3)
        n_steps = segs * 2 if ribbed else segs
        pts = [_cubic_bezier(v0, v1, v2, v3, i / n_steps) for i in range(n_steps + 1)]
        r_fn = (lambda t: radius * (1.0 + 0.14 * math.sin(t * n_steps * math.pi))) if ribbed else None
        self.sweep_polyline(pts, radius=radius, ring_segs=ring_segs, mat=mat, bucket="smooth", radius_fn=r_fn)

        def _collar_at(idx: int, r_mult: float, length: float, m_name: str, seg_n: int = 10) -> None:
            p = pts[idx]
            i0, i1 = max(0, idx - 1), min(len(pts) - 1, idx + 1)
            t = (pts[i1] - pts[i0]).normalized()
            q = t.to_track_quat("Z", "Y").to_euler()
            self.cylinder(tuple(p), radius * r_mult, length, m_name, segs=seg_n, bucket="fine", rot=tuple(q))

        _collar_at(0, 1.50, radius * 2.4, clamp_mat, seg_n=8)
        _collar_at(len(pts) - 1, 1.50, radius * 2.4, clamp_mat, seg_n=8)
        for ci in range(n_clamps):
            idx = int(round((ci + 1) * n_steps / (n_clamps + 1)))
            _collar_at(idx, 1.38, radius * 1.4, clamp_mat, seg_n=10)

    def helical_coil(
        self,
        center: tuple[float, float, float],
        coil_r: float,
        height: float,
        turns: float,
        tube_r: float,
        steps_per_turn: int = 22,
        ring_segs: int = 10,
        mat: str = "ty_copper_coil",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        total_steps = max(10, int(round(turns * steps_per_turn)))
        self.push_tr(center, rot)
        pts = [
            Vector((math.cos(i / total_steps * turns * 2.0 * math.pi) * coil_r,
                    math.sin(i / total_steps * turns * 2.0 * math.pi) * coil_r,
                    (i / total_steps - 0.5) * height))
            for i in range(total_steps + 1)
        ]
        self.sweep_polyline(pts, radius=tube_r, ring_segs=ring_segs, mat=mat, bucket="smooth")
        self.pop_xform()

    # ------------------------------------------------------------------
    # Star-Citizen Aerospace Mechanical Sub-Assemblies
    # ------------------------------------------------------------------

    def fastener_bolt(
        self,
        pos: tuple[float, float, float],
        radius: float = 0.012,
        height: float = 0.010,
        mat: str = "ty_titanium_bare",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """Machined countersunk aerospace hex-head fastener + washer ring."""
        self.push_tr(pos, rot)
        self.cylinder((0.0, 0.0, height * 0.2), radius * 1.35, height * 0.4, "ty_int_frame_dark", segs=12, bucket="fine")
        self.cylinder((0.0, 0.0, height * 0.6), radius, height * 0.8, mat, segs=6, bucket="fine")
        self.pop_xform()

    def grab_handle(
        self,
        center: tuple[float, float, float],
        length: float = 0.34,
        standoff: float = 0.065,
        radius: float = 0.014,
        mat: str = "ty_hazard_yellow",
        base_mat: str = "ty_int_frame_dark",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """Aerospace bolted U-handle / zero-G corridor grip bar (extends along local X, stands off +Z)."""
        self.push_tr(center, rot)
        hl = length * 0.5
        for sx in (-1.0, 1.0):
            self.box((sx * hl, 0.0, 0.010), (0.048, 0.048, 0.020), base_mat, bucket="fine")
            self.cylinder((sx * hl, 0.0, standoff * 0.5), radius * 1.15, standoff, base_mat, segs=10, bucket="mech")
        self.tube((-hl, 0.0, standoff), (hl, 0.0, standoff), radius, mat, segs=14, bucket="smooth")
        for sx in (-1.0, 1.0):
            self.sphere((sx * hl, 0.0, standoff), radius * 1.12, base_mat, u_segs=10, v_segs=8, bucket="smooth")
        self.pop_xform()

    def valve_handwheel(
        self,
        center: tuple[float, float, float],
        radius: float = 0.13,
        mat: str = "ty_hull_accent_crimson",
        stem_mat: str = "ty_brass_fitting",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        n_spokes: int = 5,
    ) -> None:
        """Tactile manual override valve handwheel (local Z = valve stem axis, wheel at +Z)."""
        self.push_tr(center, rot)
        # Valve body collar + brass packing nut + stem
        self.cylinder((0.0, 0.0, -0.045), radius * 0.32, 0.055, "ty_int_frame_dark", segs=14, bucket="mech")
        self.cylinder((0.0, 0.0, -0.012), radius * 0.22, 0.028, stem_mat, segs=6, bucket="fine")
        self.cylinder((0.0, 0.0, 0.032), radius * 0.12, 0.088, "ty_chrome_rod", segs=12, bucket="smooth")
        # Outer torus wheel rim + central hub + radial spokes
        self.torus((0.0, 0.0, 0.072), radius, max(0.012, radius * 0.13), mat, major_segs=28, minor_segs=12, bucket="smooth")
        self.cylinder((0.0, 0.0, 0.072), radius * 0.24, 0.030, "ty_hull_gunmetal", segs=16, bucket="mech")
        self.cylinder((0.0, 0.0, 0.090), radius * 0.12, 0.014, stem_mat, segs=6, bucket="fine")
        for i in range(n_spokes):
            a = 2.0 * math.pi * i / n_spokes
            self.tube((0.0, 0.0, 0.072), (math.cos(a) * radius * 0.96, math.sin(a) * radius * 0.96, 0.072), max(0.008, radius * 0.075), mat, segs=10, bucket="smooth")
        self.pop_xform()

    def pressure_gauge(
        self,
        center: tuple[float, float, float],
        radius: float = 0.058,
        glow_mat: str = "ty_emi_cyan",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """Analog aerospace dial gauge with machined brass rim, printed needle, clear glass cover & pipe neck (faces +Z)."""
        self.push_tr(center, rot)
        self.cylinder((0.0, 0.0, 0.0), radius, radius * 0.60, "ty_hull_gunmetal", segs=20, bucket="mech")
        self.ring((0.0, 0.0, radius * 0.30), radius * 1.08, radius * 0.86, radius * 0.20, "ty_brass_fitting", segs=20, bucket="fine")
        self.cylinder((0.0, 0.0, radius * 0.24), radius * 0.86, 0.006, "ty_armor_carbon", segs=18, bucket="raw")
        # Dial tick marks around arc
        for ti in range(9):
            ang = math.radians(-135 + ti * 33.75)
            tx, ty = math.sin(ang) * radius * 0.68, math.cos(ang) * radius * 0.68
            tmat = "ty_emi_red" if ti >= 7 else glow_mat
            self.box((tx, ty, radius * 0.28), (radius * 0.08, radius * 0.18, 0.004), tmat, bucket="raw", rot=(0.0, 0.0, -ang))
        # Indicator needle + center pin + glass lens
        self.box((radius * 0.14, radius * 0.18, radius * 0.31), (radius * 0.07, radius * 0.56, 0.005), "ty_emi_amber", bucket="raw", rot=(0.0, 0.0, -0.62))
        self.cylinder((0.0, 0.0, radius * 0.32), radius * 0.12, 0.010, "ty_chrome_rod", segs=10, bucket="fine")
        self.cylinder((0.0, 0.0, radius * 0.37), radius * 0.88, 0.004, "ty_glass_clear", segs=18, bucket="raw")
        self.cylinder((0.0, -radius * 1.18, 0.0), radius * 0.22, radius * 0.65, "ty_brass_fitting", segs=8, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
        self.pop_xform()

    def status_bar_leds(
        self,
        center: tuple[float, float, float],
        width: float = 0.26,
        height: float = 0.042,
        segments: int = 8,
        lit_count: int = 7,
        glow_mat: str = "ty_emi_green",
        warn_mat: str = "ty_emi_amber",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """Recessed segmented LED power/health telemetry bar (faces -Y)."""
        self.push_tr(center, rot)
        self.box((0.0, 0.010, 0.0), (width + 0.024, 0.022, height + 0.020), "ty_int_frame_dark", bucket="fine")
        step = width / max(1, segments)
        for i in range(segments):
            lx = -width * 0.5 + (i + 0.5) * step
            m = (warn_mat if i >= segments - 2 else glow_mat) if i < lit_count else "ty_armor_carbon"
            self.box((lx, -0.002, 0.0), (step * 0.72, 0.008, height * 0.76), m, bucket="raw")
        self.pop_xform()

    def toggle_switch_bank(
        self,
        center: tuple[float, float, float],
        cols: int = 6,
        rows: int = 2,
        pitch_x: float = 0.044,
        pitch_z: float = 0.056,
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """Tactile cockpit/engineering guarded metal flip-toggle switch matrix with backlit status LEDs (faces -Y)."""
        self.push_tr(center, rot)
        w = cols * pitch_x + 0.036
        h = rows * pitch_z + 0.036
        self.box((0.0, 0.012, 0.0), (w, 0.024, h), "ty_armor_carbon", bucket="fine")
        led_cycle = ("ty_emi_green", "ty_emi_cyan", "ty_emi_green", "ty_emi_amber", "ty_emi_green", "ty_emi_red")
        for r in range(rows):
            for c in range(cols):
                lx = (c - (cols - 1) * 0.5) * pitch_x
                lz = (r - (rows - 1) * 0.5) * pitch_z
                # Hex mounting bushing
                self.cylinder((lx, -0.002, lz), 0.008, 0.010, "ty_titanium_bare", segs=6, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
                # Angled chrome toggle bat lever
                tilt = 0.38 if (c + r) % 3 != 0 else -0.36
                self.tube((lx, -0.004, lz), (lx, -0.026, lz + tilt * 0.026), 0.0036, "ty_chrome_rod", segs=8, bucket="smooth")
                # Protective twin wire/fin switch guard on critical switches
                if (c + r) % 2 == 0:
                    for sx in (-0.012, 0.012):
                        self.box((lx + sx, -0.012, lz), (0.003, 0.020, 0.028), "ty_hull_accent_crimson" if c == cols - 1 else "ty_hull_gunmetal", bucket="fine")
                # Mini LED indicator above toggle
                lmat = led_cycle[(c + r * 2) % len(led_cycle)]
                self.box((lx, -0.002, lz + 0.020), (0.012, 0.006, 0.006), lmat, bucket="raw")
        self.pop_xform()

    def cooling_fin_array(
        self,
        center: tuple[float, float, float],
        width: float,
        depth: float,
        height: float,
        count: int = 18,
        mat: str = "ty_titanium_bare",
        tie_mat: str = "ty_copper_coil",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """Densely stacked aerospace cryogenic heat-exchanger / radiator fin bank with cross manifold rods."""
        self.push_tr(center, rot)
        step = height / max(2, count)
        fin_t = max(0.006, min(0.014, step * 0.34))
        for i in range(count):
            lz = -height * 0.5 + (i + 0.5) * step
            self.box((0.0, 0.0, lz), (width, depth, fin_t), mat, bucket="fine")
        for sx in (-0.34, 0.0, 0.34):
            self.cylinder((sx * width, 0.0, 0.0), max(0.012, depth * 0.14), height * 1.04, tie_mat, segs=12, bucket="smooth")
        self.pop_xform()

    def perforated_grate(
        self,
        center: tuple[float, float, float],
        sx: float,
        sy: float,
        thick: float = 0.036,
        cell_x: float = 0.14,
        cell_y: float = 0.11,
        bar_t: float = 0.015,
        mat: str = "ty_floor_grate",
        frame_mat: str = "ty_hull_gunmetal",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """True 3D open-bar industrial floor grating revealing glowing sub-floor conduits underneath!"""
        self.push_tr(center, rot)
        ft = max(0.028, bar_t * 1.9)
        for sy_s in (-1.0, 1.0):
            self.box((0.0, sy_s * (sy - ft) * 0.5, 0.0), (sx, ft, thick * 1.15), frame_mat, bucket="fine")
        for sx_s in (-1.0, 1.0):
            self.box((sx_s * (sx - ft) * 0.5, 0.0, 0.0), (ft, sy - ft * 1.8, thick * 1.15), frame_mat, bucket="fine")
        ny = max(2, int((sy - ft * 2.0) / cell_y))
        for i in range(1, ny):
            ly = -sy * 0.5 + ft + (sy - ft * 2.0) * (i / ny)
            self.box((0.0, ly, 0.0), (sx - ft * 1.8, bar_t, thick), mat, bucket="fine")
        nx = max(2, int((sx - ft * 2.0) / cell_x))
        for i in range(1, nx):
            lx = -sx * 0.5 + ft + (sx - ft * 2.0) * (i / nx)
            self.box((lx, 0.0, thick * 0.18), (bar_t * 0.75, sy - ft * 1.8, thick * 0.55), mat, bucket="fine")
        self.pop_xform()

    def louver_slats(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        depth: float,
        count: int,
        angle_deg: float = 28.0,
        mat: str = "ty_hull_gunmetal",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        self.push_tr(center, rot)
        step = height / max(1, count)
        blade_t = max(0.010, min(0.024, step * 0.24))
        for i in range(count):
            lz = -height * 0.5 + (i + 0.5) * step
            self.box((0.0, 0.0, lz), (width, depth, blade_t), mat, bucket="mech", rot=(math.radians(angle_deg), 0.0, 0.0))
        self.pop_xform()

    def hydraulic_piston(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        barrel_r: float = 0.042,
        barrel_frac: float = 0.56,
        barrel_mat: str = "ty_hull_gunmetal",
        collar_mat: str = "ty_hull_accent_amber",
    ) -> None:
        """Two-stage hydraulic actuator cylinder + painted gland nut + gleaming chrome rod + clevis eyes."""
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        L = d.length
        if L < 1e-4:
            return
        u = d.normalized()
        vmid = v0 + u * (L * barrel_frac)
        self.tube(tuple(v0), tuple(vmid), barrel_r, barrel_mat, segs=18, bucket="smooth")
        self.tube(tuple(vmid - u * (barrel_r * 1.2)), tuple(vmid + u * (barrel_r * 0.6)), barrel_r * 1.18, collar_mat, segs=14, bucket="mech")
        self.tube(tuple(vmid), tuple(v1), barrel_r * 0.54, "ty_chrome_rod", segs=16, bucket="smooth")
        for end_p in (v0, v1):
            self.sphere(tuple(end_p), barrel_r * 0.92, "ty_titanium_bare", u_segs=12, v_segs=10, bucket="smooth")

    def compressor_rotor(
        self,
        center: tuple[float, float, float],
        radius: float = 0.36,
        n_blades: int = 16,
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """Jet turbine compressor spinner cone + radially pitched titanium fan blades (faces +Z)."""
        self.push_tr(center, rot)
        self.lathe([(0.002, radius * 0.55), (radius * 0.18, radius * 0.28), (radius * 0.28, 0.0), (radius * 0.28, -radius * 0.25)],
                   segs=22, mat="ty_titanium_bare", bucket="smooth", closed=False)
        for i in range(n_blades):
            a = 2.0 * math.pi * i / n_blades
            self.push_tr((0.0, 0.0, -radius * 0.05), (0.0, 0.0, a))
            self.box((radius * 0.60, 0.0, 0.0), (radius * 0.74, radius * 0.16, 0.012), "ty_hull_gunmetal", bucket="fine", rot=(0.48, 0.0, 0.0))
            self.pop_xform()
        self.pop_xform()

    def clevis_yoke(
        self,
        center: tuple[float, float, float],
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        width: float = 0.22,
        depth: float = 0.20,
        pin_r: float = 0.036,
        mat: str = "ty_hull_gunmetal",
    ) -> None:
        self.push_tr(center, rot)
        ear_t = max(0.028, width * 0.22)
        self.box((0.0, 0.0, 0.0), (width, depth * 0.72, ear_t * 1.3), mat, bucket="mech")
        for sx in (-1.0, 1.0):
            ex = sx * (width * 0.5 - ear_t * 0.5)
            self.box((ex, 0.0, depth * 0.45), (ear_t, depth * 0.70, depth * 0.82), mat, bucket="mech")
            self.cylinder((ex, 0.0, depth * 0.78), depth * 0.34, ear_t * 1.08, mat, segs=16, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
        self.cylinder((0.0, 0.0, depth * 0.78), pin_r, width * 1.26, "ty_chrome_rod", segs=16, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        self.pop_xform()

    def contoured_cushion(
        self,
        center: tuple[float, float, float],
        width: float,
        depth: float,
        thick: float,
        bolster_h: float = 0.030,
        curve_y: float = 0.018,
        nx: int = 16,
        ny: int = 16,
        mat: str = "ty_fabric_seat",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """Sculpted ergonomic bolstered flight-seat / bunk cushion (ZERO boxy rectangles!)."""
        m = self._xf(Matrix.Translation(Vector(center)) @ _rot_mat(rot))
        bm = self._bm("smooth")
        top_grid, bot_grid = [], []
        for iy in range(ny + 1):
            uy = (iy / ny) * 2.0 - 1.0
            rt, rb = [], []
            for ix in range(nx + 1):
                ux = (ix / nx) * 2.0 - 1.0
                r2 = max(0.0, 1.0 - 0.14 * (ux ** 4 + uy ** 4))
                x = ux * width * 0.5 * (0.92 + 0.08 * r2)
                y = uy * depth * 0.5 * (0.92 + 0.08 * r2)
                edge = max(0.0, 1.0 - (ux ** 4) * 0.65 - (uy ** 4) * 0.65)
                bolster = bolster_h * (ux * ux) * (1.0 - 0.45 * uy * uy)
                arch = curve_y * (1.0 - uy * uy)
                rib_groove = -0.006 * (math.sin(uy * math.pi * 3.0) ** 2) * (1.0 - ux * ux)
                zt = thick * 0.5 * (0.35 + 0.65 * edge) + bolster + arch + rib_groove
                zb = -thick * 0.5 * (0.45 + 0.55 * edge) + arch * 0.5
                rt.append(bm.verts.new(m @ Vector((x, y, zt))))
                rb.append(bm.verts.new(m @ Vector((x, y, zb))))
            top_grid.append(rt)
            bot_grid.append(rb)

        faces = []
        for iy in range(ny):
            for ix in range(nx):
                for q in (
                    (top_grid[iy][ix], top_grid[iy][ix + 1], top_grid[iy + 1][ix + 1], top_grid[iy + 1][ix]),
                    (bot_grid[iy][ix], bot_grid[iy + 1][ix], bot_grid[iy + 1][ix + 1], bot_grid[iy][ix + 1]),
                ):
                    try:
                        faces.append(bm.faces.new(q))
                    except ValueError:
                        pass
        for ix in range(nx):
            for row_i, flip in ((0, False), (ny, True)):
                a, b, c, d = bot_grid[row_i][ix], bot_grid[row_i][ix + 1], top_grid[row_i][ix + 1], top_grid[row_i][ix]
                try:
                    faces.append(bm.faces.new([a, b, c, d] if not flip else [b, a, d, c]))
                except ValueError:
                    pass
        for iy in range(ny):
            for col_i, flip in ((0, True), (nx, False)):
                a, b, c, d = bot_grid[iy][col_i], bot_grid[iy + 1][col_i], top_grid[iy + 1][col_i], top_grid[iy][col_i]
                try:
                    faces.append(bm.faces.new([a, b, c, d] if not flip else [b, a, d, c]))
                except ValueError:
                    pass
        self._tag(faces, mat)

    def mfd_quad(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        tile: str = "flight_horizon",
        facing: str = "-Y",
        tilt_x: float = 0.0,
        yaw_z: float = 0.0,
        roll_y: float = 0.0,
    ) -> None:
        self._atlas_quad(center, width, height, "ty_ui_mfd", get_mfd_uv(tile), facing, tilt_x, yaw_z, roll_y)

    def stencil_quad(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        region: str = "tessel_badge",
        facing: str = "-Y",
        tilt_x: float = 0.0,
        yaw_z: float = 0.0,
        roll_y: float = 0.0,
    ) -> None:
        self._atlas_quad(center, width, height, "ty_decal_stencil", get_stencil_uv(region), facing, tilt_x, yaw_z, roll_y)

    def _atlas_quad(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        mat: str,
        uv_rect: tuple[float, float, float, float],
        facing: str,
        tilt_x: float,
        yaw_z: float,
        roll_y: float,
    ) -> None:
        hw, hh = width * 0.5, height * 0.5
        local_pts = [Vector((-hw, 0.0, -hh)), Vector((+hw, 0.0, -hh)), Vector((+hw, 0.0, +hh)), Vector((-hw, 0.0, +hh))]
        base_yaw = {"-Y": 0.0, "+Y": math.pi, "+X": math.pi * 0.5, "-X": -math.pi * 0.5}.get(facing, 0.0)
        if facing == "+Z":
            rot_m = Euler((-math.pi * 0.5 + tilt_x, roll_y, yaw_z), "XYZ").to_matrix()
        elif facing == "-Z":
            rot_m = Euler((math.pi * 0.5 + tilt_x, roll_y, yaw_z), "XYZ").to_matrix()
        else:
            rot_m = Euler((tilt_x, roll_y, base_yaw + yaw_z), "XYZ").to_matrix()
        c = Vector(center)
        pts = [tuple(self.xform @ (c + (rot_m @ p))) for p in local_pts]
        self.atlas_quads.append((pts, mat, uv_rect))

    # ------------------------------------------------------------------
    # Finalization: Multi-Bucket Bevel + Weighted Normals + UVs + Wear
    # ------------------------------------------------------------------

    def _build_bucket_obj(self, bucket: str, bm: bmesh.types.BMesh, mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(f"{self.name}_{bucket}")
        bm.to_mesh(mesh)
        bm.free()

        for slot_name in self.slots:
            mesh.materials.append(mats[slot_name])

        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)

        b_width, b_segs, angle_deg = SHIP_BUCKETS[bucket]
        if b_width > 0.0 and b_segs > 0:
            bev = obj.modifiers.new("Bevel", "BEVEL")
            bev.width = b_width
            bev.segments = b_segs
            bev.limit_method = "ANGLE"
            bev.angle_limit = math.radians(angle_deg)
            bev.harden_normals = False
            bev.use_clamp_overlap = True

        dg = bpy.context.evaluated_depsgraph_get()
        eval_mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(dg))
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

    def _build_atlas_obj(self, mats: dict[str, bpy.types.Material]) -> bpy.types.Object | None:
        if not self.atlas_quads:
            return None
        bm = bmesh.new()
        uv_layer = bm.loops.layers.uv.verify()
        for pts, mat, (u0, v0, u1, v1) in self.atlas_quads:
            vs = [bm.verts.new(Vector(p)) for p in pts]
            try:
                f = bm.faces.new(vs)
                f.material_index = self.slot_idx[mat]
                uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                for lp, uv in zip(f.loops, uvs):
                    lp[uv_layer].uv = uv
            except ValueError:
                pass
        mesh = bpy.data.meshes.new(f"{self.name}_atlas")
        bm.to_mesh(mesh)
        bm.free()
        for slot_name in self.slots:
            mesh.materials.append(mats[slot_name])
        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj

    def _bake_wear_vertex_colors(self, mesh: bpy.types.Mesh) -> None:
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bm.verts.ensure_lookup_table()
        n_verts = len(bm.verts)
        wear_r = np.zeros(n_verts, dtype=np.float32)
        wear_g = np.zeros(n_verts, dtype=np.float32)
        for v in bm.verts:
            convex = 0.0
            concave = 0.0
            for e in v.link_edges:
                if len(e.link_faces) == 2:
                    f0, f1 = e.link_faces[0], e.link_faces[1]
                    dot_n = max(-1.0, min(1.0, f0.normal.dot(f1.normal)))
                    ang = math.acos(dot_n)
                    if ang > 0.22:
                        delta = f1.calc_center_median() - f0.calc_center_median()
                        if f0.normal.dot(delta) < 0.0:
                            convex = max(convex, min(1.0, (ang - 0.22) / 1.15))
                        else:
                            concave = max(concave, min(1.0, (ang - 0.22) / 1.15))
            wear_r[v.index] = convex
            wear_g[v.index] = concave
        bm.free()

        col_attr = mesh.color_attributes.get("Wear")
        if col_attr is None:
            col_attr = mesh.color_attributes.new("Wear", "BYTE_COLOR", "CORNER")
        loop_verts = np.empty(len(mesh.loops), dtype=np.int32)
        mesh.loops.foreach_get("vertex_index", loop_verts)
        rgba = np.ones((len(mesh.loops), 4), dtype=np.float32)
        rgba[:, 0] = wear_r[loop_verts]
        rgba[:, 1] = wear_g[loop_verts]
        rgba[:, 2] = 0.0
        col_attr.data.foreach_set("color", rgba.reshape(-1))

    def finish(self, mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
        objs: list[bpy.types.Object] = []
        for bucket in ("heavy", "plate", "mech", "fine", "smooth", "raw"):
            bm = self.buckets.pop(bucket, None)
            if bm is None:
                continue
            if len(bm.verts) == 0:
                bm.free()
                continue
            objs.append(self._build_bucket_obj(bucket, bm, mats))
        atlas_obj = self._build_atlas_obj(mats)
        if atlas_obj is not None:
            objs.append(atlas_obj)
        if not objs:
            raise RuntimeError(f"ShipKitBuilder '{self.name}' produced zero geometry")

        bpy.ops.object.select_all(action="DESELECT")
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        if len(objs) > 1:
            bpy.ops.object.join()
        obj = bpy.context.view_layer.objects.active
        obj.name = self.name
        obj.data.name = self.name
        bpy.ops.object.material_slot_remove_unused()
        self._bake_wear_vertex_colors(obj.data)
        obj.data.calc_loop_triangles()
        return obj


def export_ship_glb(obj: bpy.types.Object, filepath: str) -> None:
    """Exports a ShipKitBuilder asset as binary glTF (.glb) preserving exact named multi-material slots."""
    export_objs_glb([obj], filepath)
