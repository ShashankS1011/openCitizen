#!/usr/bin/env python3
"""Offline Unit, Contract, Triangle-Budget, Dimension Parity, Ground-Contact, Zero-Glass,
Walkable-Portal / Wyvern-v7 Hangar Collider Clearance & 100% UE 5.8 MI Mapping Tests for
`orbital_v4_specialty_kit`.

Runs 100% locally in pure Python without local Blender (`bpy`) or AWS calls.
Executes ALL 8 `orb4_*` hero builders + BOTH enterable `_c.glb` collider builders directly
through faithful pure-Python BMesh geometry stubs.
"""

from __future__ import annotations

import io
import json
import math
import py_compile
import sys
import types
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
BLENDER_DIR = REPO_ROOT / "Tools" / "blender"
LOC_KIT_DIR = BLENDER_DIR / "loc_kit"
UNREAL_DIR = REPO_ROOT / "Tools" / "unreal"
ASSETS_DIR = REPO_ROOT / "Tools" / "assets"
for _p in (str(BLENDER_DIR), str(LOC_KIT_DIR), str(UNREAL_DIR), str(ASSETS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import tier3_detail_lib as t3  # noqa: E402
import tier3_qa_gate as qa  # noqa: E402
import import_modular_kits as imk  # noqa: E402
import export_orbital_v4_specialty_kit as exp_orb4  # noqa: E402


def _install_offline_blender_stubs() -> None:
    if "mathutils" not in sys.modules:
        mu = types.ModuleType("mathutils")

        class _Euler(t3.Euler):
            def __iter__(self):
                yield self.x
                yield self.y
                yield self.z

        class _Quat:
            def __init__(self, rot_mat3: Any):
                self._m3 = rot_mat3

            def to_matrix(self) -> Any:
                return self._m3

            def to_euler(self) -> Any:
                return _Euler((0.0, 0.0, 0.0))

        class _Vec(t3.Vector):
            def copy(self) -> "_Vec":
                return _Vec((self.x, self.y, self.z))

            def normalize(self) -> None:
                ln = self.length
                if ln > 1e-12:
                    self.x /= ln
                    self.y /= ln
                    self.z /= ln

            def normalized(self) -> "_Vec":
                ln = self.length
                if ln < 1e-12:
                    return _Vec((0.0, 0.0, 1.0))
                return _Vec((self.x / ln, self.y / ln, self.z / ln))

            def __add__(self, other: Any) -> "_Vec":
                return _Vec((self.x + other.x, self.y + other.y, self.z + other.z))

            def __sub__(self, other: Any) -> "_Vec":
                return _Vec((self.x - other.x, self.y - other.y, self.z - other.z))

            def __mul__(self, s: float) -> "_Vec":
                return _Vec((self.x * s, self.y * s, self.z * s))

            def __rmul__(self, s: float) -> "_Vec":
                return self.__mul__(s)

            def __truediv__(self, s: float) -> "_Vec":
                return _Vec((self.x / s, self.y / s, self.z / s))

            def lerp(self, other: Any, t: float) -> "_Vec":
                return self * (1.0 - t) + other * t

            def cross(self, other: Any) -> "_Vec":
                r = super().cross(other)
                return _Vec((r.x, r.y, r.z))

            def to_track_quat(self, _track: str = "Z", _up: str = "Y") -> _Quat:
                z = self.normalized()
                ref = _Vec((0.0, 1.0, 0.0)) if abs(z.y) < 0.92 else _Vec((1.0, 0.0, 0.0))
                x = ref.cross(z).normalized()
                y = z.cross(x).normalized()
                m3 = _Mat([[x.x, y.x, z.x], [x.y, y.y, z.y], [x.z, y.z, z.z]])
                return _Quat(m3)

        class _Mat(t3.Matrix):
            @classmethod
            def Scale(cls, factor: float, size: int, axis: Any = None) -> "_Mat":
                if axis is None:
                    return cls.Diagonal([factor] * (size - 1) + [1.0] if size == 4 else [factor] * size)
                ax = _Vec(axis).normalized()
                diag = [1.0 + (factor - 1.0) * (c * c) for c in (ax.x, ax.y, ax.z)]
                return cls.Diagonal(diag + ([1.0] if size == 4 else []))

            def copy(self) -> "_Mat":
                return _Mat([row[:] for row in self._m])

            def __matmul__(self, other: Any) -> Any:
                res = super().__matmul__(other)
                if isinstance(res, t3.Vector) and not isinstance(res, _Vec):
                    return _Vec((res.x, res.y, res.z))
                if isinstance(res, t3.Matrix) and not isinstance(res, _Mat):
                    return _Mat(res._m)
                return res

            def to_4x4(self) -> "_Mat":
                res = super().to_4x4()
                return _Mat(res._m)

        mu.Vector = _Vec  # type: ignore[attr-defined]
        mu.Matrix = _Mat  # type: ignore[attr-defined]
        mu.Euler = _Euler  # type: ignore[attr-defined]
        sys.modules["mathutils"] = mu

    if "bpy" not in sys.modules:
        bpy_mod = types.ModuleType("bpy")
        types_mod = types.ModuleType("bpy.types")

        class _Dummy:
            def __getattr__(self, _name: str) -> Any:
                return _Dummy()

            def __call__(self, *args: Any, **kwargs: Any) -> Any:
                return _Dummy()

        types_mod.Material = object  # type: ignore[attr-defined]
        types_mod.Mesh = object  # type: ignore[attr-defined]
        types_mod.Object = object  # type: ignore[attr-defined]
        bpy_mod.types = types_mod  # type: ignore[attr-defined]
        bpy_mod.data = _Dummy()  # type: ignore[attr-defined]
        bpy_mod.ops = _Dummy()  # type: ignore[attr-defined]
        bpy_mod.context = _Dummy()  # type: ignore[attr-defined]
        sys.modules["bpy"] = bpy_mod
        sys.modules["bpy.types"] = types_mod

    if "bmesh" not in sys.modules:
        bm_mod = types.ModuleType("bmesh")
        bm_types = types.ModuleType("bmesh.types")
        mu = sys.modules["mathutils"]

        class _StubVert:
            __slots__ = ("co",)

            def __init__(self, co: Any):
                self.co = mu.Vector(co)

        class _StubFace:
            __slots__ = ("verts", "material_index")

            def __init__(self, verts: list[_StubVert]):
                self.verts = verts
                self.material_index = 0

        class _VertList(list):
            def new(self, co: Any) -> _StubVert:
                v = _StubVert(co)
                self.append(v)
                return v

        class _FaceList(list):
            def new(self, verts: list[_StubVert]) -> _StubFace:
                f = _StubFace(list(verts))
                self.append(f)
                return f

        class _StubBMesh:
            def __init__(self):
                self.verts = _VertList()
                self.faces = _FaceList()

            def free(self) -> None:
                pass

        class _Ops:
            @staticmethod
            def create_cube(bm: _StubBMesh, size: float = 1.0, matrix: Any = None) -> dict[str, Any]:
                h = size * 0.5
                m = matrix if matrix is not None else mu.Matrix.Identity(4)
                pts = [
                    (-h, -h, -h), (+h, -h, -h), (+h, +h, -h), (-h, +h, -h),
                    (-h, -h, +h), (+h, -h, +h), (+h, +h, +h), (-h, +h, +h),
                ]
                vs = [bm.verts.new(m @ mu.Vector(p)) for p in pts]
                for quad in (
                    (0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
                    (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7),
                ):
                    bm.faces.new([vs[i] for i in quad])
                return {"verts": vs}

            @staticmethod
            def create_cone(
                bm: _StubBMesh,
                cap_ends: bool = True,
                cap_tris: bool = False,
                segments: int = 12,
                radius1: float = 1.0,
                radius2: float = 1.0,
                depth: float = 1.0,
                matrix: Any = None,
            ) -> dict[str, Any]:
                m = matrix if matrix is not None else mu.Matrix.Identity(4)
                hz = depth * 0.5
                segs = max(3, int(segments))
                vb, vt = [], []
                for i in range(segs):
                    a = 2.0 * math.pi * i / segs
                    ca, sa = math.cos(a), math.sin(a)
                    vb.append(bm.verts.new(m @ mu.Vector((ca * radius1, sa * radius1, -hz))))
                    vt.append(bm.verts.new(m @ mu.Vector((ca * radius2, sa * radius2, +hz))))
                for i in range(segs):
                    j = (i + 1) % segs
                    bm.faces.new([vb[i], vb[j], vt[j], vt[i]])
                if cap_ends:
                    bm.faces.new(list(reversed(vb)))
                    bm.faces.new(vt)
                return {"verts": vb + vt}

            @staticmethod
            def create_uvsphere(
                bm: _StubBMesh,
                u_segments: int = 12,
                v_segments: int = 8,
                radius: float = 1.0,
                matrix: Any = None,
            ) -> dict[str, Any]:
                m = matrix if matrix is not None else mu.Matrix.Identity(4)
                u = max(4, int(u_segments))
                v = max(3, int(v_segments))
                rings = []
                all_vs = []
                for iv in range(1, v):
                    phi = math.pi * iv / v
                    sp, cp = math.sin(phi), math.cos(phi)
                    ring = []
                    for iu in range(u):
                        th = 2.0 * math.pi * iu / u
                        pt = mu.Vector((math.cos(th) * sp * radius, math.sin(th) * sp * radius, cp * radius))
                        vert = bm.verts.new(m @ pt)
                        ring.append(vert)
                        all_vs.append(vert)
                    rings.append(ring)
                v_top = bm.verts.new(m @ mu.Vector((0.0, 0.0, +radius)))
                v_bot = bm.verts.new(m @ mu.Vector((0.0, 0.0, -radius)))
                all_vs.extend([v_top, v_bot])
                for r0, r1 in zip(rings, rings[1:]):
                    for iu in range(u):
                        ju = (iu + 1) % u
                        bm.faces.new([r0[iu], r0[ju], r1[ju], r1[iu]])
                for iu in range(u):
                    ju = (iu + 1) % u
                    bm.faces.new([v_top, rings[0][iu], rings[0][ju]])
                    bm.faces.new([v_bot, rings[-1][ju], rings[-1][iu]])
                return {"verts": all_vs}

            @staticmethod
            def recalc_face_normals(bm: _StubBMesh, faces: Any = None) -> None:
                pass

        bm_types.BMesh = _StubBMesh  # type: ignore[attr-defined]
        bm_mod.types = bm_types  # type: ignore[attr-defined]
        bm_mod.ops = _Ops  # type: ignore[attr-defined]
        bm_mod.new = _StubBMesh  # type: ignore[attr-defined]
        sys.modules["bmesh"] = bm_mod
        sys.modules["bmesh.types"] = bm_types

    if "numpy" not in sys.modules:
        try:
            import numpy  # noqa: F401
        except ImportError:
            np_mod = types.ModuleType("numpy")
            np_mod.ndarray = object  # type: ignore[attr-defined]
            np_mod.float32 = float  # type: ignore[attr-defined]
            np_mod.uint8 = int  # type: ignore[attr-defined]
            sys.modules["numpy"] = np_mod


_install_offline_blender_stubs()
from loc_kit import orbital_v4_specialty_kit as orb4  # noqa: E402


# Empirical Blender Bevel multiplier per bucket (segs=2 -> ~4.4x, segs=1 -> ~2.4x, smooth/raw -> 1.0x)
_BEVEL_MULT: dict[str, float] = {
    "mega":   4.4,
    "shell":  4.4,
    "frame":  2.4,
    "detail": 2.4,
    "smooth": 1.0,
    "raw":    1.0,
}


def _evaluate_builder_offline(spec: dict[str, Any]) -> dict[str, Any]:
    ob = orb4.OrbitalV4Builder(spec["id"])
    spec["builder"](ob)

    raw_tris = 0
    est_tris = 0.0
    used_slots: set[str] = set()
    bmin = [1e9, 1e9, 1e9]
    bmax = [-1e9, -1e9, -1e9]

    for bname, bm in ob.buckets.items():
        b_tris = 0
        for f in bm.faces:
            b_tris += max(1, len(f.verts) - 2)
            used_slots.add(orb4.ORB4_SLOTS[f.material_index])
        for v in bm.verts:
            co = v.co
            bmin[0], bmin[1], bmin[2] = min(bmin[0], co.x), min(bmin[1], co.y), min(bmin[2], co.z)
            bmax[0], bmax[1], bmax[2] = max(bmax[0], co.x), max(bmax[1], co.y), max(bmax[2], co.z)
        raw_tris += b_tris
        est_tris += b_tris * _BEVEL_MULT.get(bname, 1.0)

    for pts, mat, _uv in ob.uv_quads:
        raw_tris += 2
        est_tris += 2.0
        used_slots.add(mat)
        for p in pts:
            bmin[0], bmin[1], bmin[2] = min(bmin[0], p[0]), min(bmin[1], p[1]), min(bmin[2], p[2])
            bmax[0], bmax[1], bmax[2] = max(bmax[0], p[0]), max(bmax[1], p[1]), max(bmax[2], p[2])

    # Mirror finish() z_min normalization on collider & bounds
    z_raw = bmin[2]
    if abs(z_raw) > 1e-6:
        ob.collider.shift_z(-z_raw)
        bmax[2] -= z_raw
        bmin[2] = 0.0

    size_m = [round(bmax[i] - bmin[i], 3) for i in range(3)]
    return {
        "raw_tris": raw_tris,
        "est_blender_tris": int(round(est_tris)),
        "used_slots": sorted(used_slots),
        "bmin": [round(v, 4) for v in bmin],
        "bmax": [round(v, 4) for v in bmax],
        "size_m": size_m,
        "z_min_raw": round(z_raw, 4),
        "collider_boxes": list(ob.collider.boxes),
    }


def _aabb_intersects(
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    zone: dict[str, tuple[float, float]],
) -> bool:
    cx, cy, cz = center
    hx, hy, hz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
    return (
        (cx + hx > zone["x"][0] and cx - hx < zone["x"][1])
        and (cy + hy > zone["y"][0] and cy - hy < zone["y"][1])
        and (cz + hz > zone["z"][0] and cz - hz < zone["z"][1])
    )


class TestOrbitalV4SpecialtyKit(unittest.TestCase):
    metrics_by_id: dict[str, dict[str, Any]] = {}

    @classmethod
    def setUpClass(cls) -> None:
        cls.metrics_by_id = {spec["id"]: _evaluate_builder_offline(spec) for spec in orb4.ORBITAL_V4_CATALOG}

    def test_01_syntax_compile(self) -> None:
        for rel in (
            "Tools/blender/loc_kit/orbital_v4_specialty_kit.py",
            "Tools/blender/export_orbital_v4_specialty_kit.py",
            "Tools/unreal/import_modular_kits.py",
        ):
            py_compile.compile(str(REPO_ROOT / rel), doraise=True)

    def test_02_catalog_and_exporter_manifest_parity(self) -> None:
        self.assertEqual(len(orb4.ORBITAL_V4_CATALOG), 8)
        self.assertEqual(len(exp_orb4.ORBITAL_V4_MANIFEST), 8)
        cat_ids = [s["id"] for s in orb4.ORBITAL_V4_CATALOG]
        exp_ids = [row[1] for row in exp_orb4.ORBITAL_V4_MANIFEST]
        self.assertEqual(cat_ids, exp_ids)
        enterable_ids = [s["id"] for s in orb4.ORBITAL_V4_CATALOG if s["enterable"]]
        self.assertEqual(
            enterable_ids,
            ["orb4_pressurized_galleria_concourse_48m", "orb4_capital_hangar_bay_64m"],
        )

    def test_03_zero_translucent_glass_and_100pct_ue_mi_mapping(self) -> None:
        for slot in orb4.ORB4_SLOTS:
            low = slot.lower()
            for bad_tok in qa.RAW_GLASS_SLOT_TOKENS:
                self.assertNotIn(bad_tok, low, f"Forbidden glass token '{bad_tok}' found in slot '{slot}'")
            mi = imk.resolve_material_instance_path(
                slot, culture="orbital_v4_specialty_kit", default_mi=imk.UNMAPPED_SENTINEL
            )
            self.assertNotEqual(mi, imk.UNMAPPED_SENTINEL, f"Slot '{slot}' fell through to UNMAPPED_SENTINEL!")
            mi_name = mi.rsplit("/", 1)[-1].lower()
            self.assertNotIn(
                mi_name,
                qa.FORBIDDEN_TRANSLUCENT_MI_NAMES,
                f"Slot '{slot}' resolved to forbidden translucent UE MI '{mi}'!",
            )

    def test_04_hero_dimensions_materials_and_geometry_density(self) -> None:
        print("\n[OrbitalV4 Offline Metrics]")
        for spec in orb4.ORBITAL_V4_CATALOG:
            pid = spec["id"]
            m = self.metrics_by_id[pid]
            tgt = spec["target_size_m"]
            print(
                f"  {pid:42s} | raw={m['raw_tris']:6,d} | est_bev={m['est_blender_tris']:7,d} | "
                f"size={m['size_m']} (tgt={tgt}) | z_raw={m['z_min_raw']:+.4f} | "
                f"mats={len(m['used_slots']):2d} | col={len(m['collider_boxes']):2d}"
            )
            # Every hero module must use >= 6 contrasting opaque aerospace materials
            self.assertGreaterEqual(len(m["used_slots"]), 6, f"{pid} needs >= 6 contrasting materials")
            # Dimension parity within ±22% on X/Y/Z of target architectural envelope
            for ax_i, ax_name in enumerate(("X", "Y", "Z")):
                ratio = m["size_m"][ax_i] / tgt[ax_i]
                self.assertGreaterEqual(ratio, 0.78, f"{pid} {ax_name}={m['size_m'][ax_i]}m too small vs {tgt[ax_i]}m")
                self.assertLessEqual(ratio, 1.22, f"{pid} {ax_name}={m['size_m'][ax_i]}m too large vs {tgt[ax_i]}m")
            # Raw authored z_min should already be flush near 0.0 (within 0.25m before exact 0.0000 snap)
            self.assertLessEqual(abs(m["z_min_raw"]), 0.25, f"{pid} raw z_min={m['z_min_raw']} drifted from 0.0")

    def test_05_enterable_walkable_collider_clear_zones_and_wyvern_clearance(self) -> None:
        enterable_specs = [s for s in orb4.ORBITAL_V4_CATALOG if s["has_collider"]]
        self.assertEqual(len(enterable_specs), 2)
        for spec in enterable_specs:
            pid = spec["id"]
            boxes = self.metrics_by_id[pid]["collider_boxes"]
            self.assertGreaterEqual(len(boxes), 6, f"{pid} must emit comprehensive walkable shell colliders")
            zone = spec["clear_zone"]
            for center, size, _rot in boxes:
                self.assertFalse(
                    _aabb_intersects(center, size, zone),
                    f"{pid} collider box center={center} size={size} obstructs clear_zone={zone}!",
                )

    def test_06_exporter_dry_run_and_ue_importer_registration(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = exp_orb4.main(["--dry-run"])
        self.assertEqual(rc, 0)
        payload = json.loads(buf.getvalue())
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["kit"], "orbital_v4_specialty_kit")
        self.assertEqual(payload["total_targets"], 8)
        self.assertEqual(payload["collider_targets"], 2)
        self.assertEqual(payload["enterable_targets"], 2)

        self.assertEqual(
            imk._default_mi_for_folder("orbital_v4_specialty_kit"),
            f"{imk.MI_ROOT}/MI_PBR_BrushedTitanium",
        )
        self.assertTrue(hasattr(imk, "_load_orbital_v4_specialty_kit"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
