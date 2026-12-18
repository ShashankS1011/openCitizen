#!/usr/bin/env python3
"""Offline Unit, Contract, Triangle-Budget, Ground-Contact, Zero-Glass, Walkable-Doorway
Collider Parity & 100% UE 5.8 MI Mapping Tests for `jakku_village_kit`.

Runs 100% locally in pure Python without local Blender (`bpy`) or AWS calls.
Executes ALL 14 `jv_*` builders + ALL 9 `_c.glb` collider builders directly through
faithful pure-Python BMesh geometry stubs.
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
import export_jakku_village_kit as exp_jv  # noqa: E402


# ---------------------------------------------------------------------------
# Pure-Python Blender / BMesh Geometry Stubs (real verts, faces & mat indices)
# ---------------------------------------------------------------------------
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
                self.verts = list(verts)
                self.material_index = 0

        class _StubVerts(list):
            def new(self, co: Any) -> _StubVert:
                v = _StubVert(co)
                self.append(v)
                return v

        class _StubFaces(list):
            def new(self, verts: list[_StubVert]) -> _StubFace:
                f = _StubFace(verts)
                self.append(f)
                return f

        class _StubBMesh:
            def __init__(self) -> None:
                self.verts = _StubVerts()
                self.faces = _StubFaces()

            def free(self) -> None:
                pass

        class _StubOps:
            @staticmethod
            def create_cube(bm: _StubBMesh, size: float = 1.0, matrix: Any = None) -> dict[str, Any]:
                hs = size * 0.5
                m = matrix if matrix is not None else mu.Matrix.Identity(4)
                local_pts = [
                    (-hs, -hs, -hs), (hs, -hs, -hs), (hs, hs, -hs), (-hs, hs, -hs),
                    (-hs, -hs, hs), (hs, -hs, hs), (hs, hs, hs), (-hs, hs, hs),
                ]
                vs = [bm.verts.new(m @ mu.Vector(p)) for p in local_pts]
                quads = [
                    (0, 3, 2, 1), (4, 5, 6, 7),
                    (0, 1, 5, 4), (2, 3, 7, 6),
                    (1, 2, 6, 5), (3, 0, 4, 7),
                ]
                for q in quads:
                    bm.faces.new([vs[i] for i in q])
                return {"verts": vs}

            @staticmethod
            def create_cone(
                bm: _StubBMesh,
                cap_ends: bool = True,
                cap_tris: bool = False,
                segments: int = 16,
                radius1: float = 1.0,
                radius2: float = 1.0,
                depth: float = 2.0,
                matrix: Any = None,
            ) -> dict[str, Any]:
                m = matrix if matrix is not None else mu.Matrix.Identity(4)
                hd = depth * 0.5
                v_bot = []
                v_top = []
                for i in range(segments):
                    a = 2.0 * math.pi * i / segments
                    ca, sa = math.cos(a), math.sin(a)
                    v_bot.append(bm.verts.new(m @ mu.Vector((ca * radius1, sa * radius1, -hd))))
                    v_top.append(bm.verts.new(m @ mu.Vector((ca * radius2, sa * radius2, +hd))))
                for i in range(segments):
                    j = (i + 1) % segments
                    bm.faces.new([v_bot[i], v_bot[j], v_top[j], v_top[i]])
                if cap_ends:
                    bm.faces.new(list(reversed(v_bot)))
                    bm.faces.new(v_top)
                return {"verts": v_bot + v_top}

            @staticmethod
            def create_uvsphere(
                bm: _StubBMesh,
                u_segments: int = 16,
                v_segments: int = 8,
                radius: float = 1.0,
                matrix: Any = None,
            ) -> dict[str, Any]:
                m = matrix if matrix is not None else mu.Matrix.Identity(4)
                all_v: list[_StubVert] = []
                rings: list[list[_StubVert]] = []
                for iv in range(1, v_segments):
                    phi = math.pi * iv / v_segments - math.pi * 0.5
                    cp, sp = math.cos(phi), math.sin(phi)
                    ring = []
                    for iu in range(u_segments):
                        th = 2.0 * math.pi * iu / u_segments
                        v = bm.verts.new(m @ mu.Vector((math.cos(th) * cp * radius, math.sin(th) * cp * radius, sp * radius)))
                        ring.append(v)
                        all_v.append(v)
                    rings.append(ring)
                v_south = bm.verts.new(m @ mu.Vector((0.0, 0.0, -radius)))
                v_north = bm.verts.new(m @ mu.Vector((0.0, 0.0, +radius)))
                all_v.extend([v_south, v_north])
                for ri in range(len(rings) - 1):
                    r0, r1 = rings[ri], rings[ri + 1]
                    for iu in range(u_segments):
                        jn = (iu + 1) % u_segments
                        bm.faces.new([r0[iu], r0[jn], r1[jn], r1[iu]])
                if rings:
                    for iu in range(u_segments):
                        jn = (iu + 1) % u_segments
                        bm.faces.new([v_south, rings[0][jn], rings[0][iu]])
                        bm.faces.new([v_north, rings[-1][iu], rings[-1][jn]])
                return {"verts": all_v}

            @staticmethod
            def recalc_face_normals(bm: _StubBMesh, faces: Any = None) -> None:
                pass

        bm_types.BMesh = _StubBMesh  # type: ignore[attr-defined]
        bm_types.BMVert = _StubVert  # type: ignore[attr-defined]
        bm_mod.types = bm_types  # type: ignore[attr-defined]
        bm_mod.ops = _StubOps  # type: ignore[attr-defined]
        bm_mod.new = lambda: _StubBMesh()  # type: ignore[attr-defined]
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

from loc_kit import jakku_village_kit as jv  # noqa: E402


def _eval_builder_metrics(spec: dict[str, Any]) -> dict[str, Any]:
    """Runs a single `jv_*` builder offline and computes raw + estimated beveled metrics."""
    pid = spec["id"]
    jb = jv.JakkuVillageBuilder(pid)
    spec["builder"](jb)

    raw_tris = 0
    bevel_est_tris = 0
    used_mat_indices: set[int] = set()
    bmin = [float("inf"), float("inf"), float("inf")]
    bmax = [float("-inf"), float("-inf"), float("-inf")]

    for bucket, bm in jb.buckets.items():
        b_width, b_segs, _ang, _subd = jv.JV_BUCKETS[bucket]
        b_raw = 0
        for v in bm.verts:
            co = v.co
            bmin[0] = min(bmin[0], co.x)
            bmin[1] = min(bmin[1], co.y)
            bmin[2] = min(bmin[2], co.z)
            bmax[0] = max(bmax[0], co.x)
            bmax[1] = max(bmax[1], co.y)
            bmax[2] = max(bmax[2], co.z)
        for f in bm.faces:
            t_here = max(0, len(f.verts) - 2)
            b_raw += t_here
            used_mat_indices.add(f.material_index)
        raw_tris += b_raw
        # Realistic Blender Bevel modifier expansion multiplier (1-seg ~2.4x, 2-seg ~4.2x on cubes)
        mult = 1.0 if (b_width <= 0.0 or b_segs <= 0) else (2.4 if b_segs == 1 else 4.2)
        bevel_est_tris += int(round(b_raw * mult))

    used_slots = [jv.JV_SLOTS[i] for i in sorted(used_mat_indices) if 0 <= i < len(jv.JV_SLOTS)]
    return {
        "id": pid,
        "raw_tris": raw_tris,
        "est_blender_tris": bevel_est_tris,
        "bmin": [round(v, 4) for v in bmin],
        "bmax": [round(v, 4) for v in bmax],
        "size_m": [round(bmax[i] - bmin[i], 3) for i in range(3)],
        "z_min": round(bmin[2], 4),
        "used_slots": used_slots,
        "collider_boxes": list(jb.collider.boxes),
    }


def _aabb_intersects(
    box_center: tuple[float, float, float],
    box_size: tuple[float, float, float],
    zone: dict[str, tuple[float, float]],
) -> bool:
    cx, cy, cz = box_center
    hx, hy, hz = box_size[0] * 0.5, box_size[1] * 0.5, box_size[2] * 0.5
    return (
        (cx + hx > zone["x"][0] and cx - hx < zone["x"][1])
        and (cy + hy > zone["y"][0] and cy - hy < zone["y"][1])
        and (cz + hz > zone["z"][0] and cz - hz < zone["z"][1])
    )


class TestJakkuVillageKit(unittest.TestCase):
    metrics_by_id: dict[str, dict[str, Any]] = {}

    @classmethod
    def setUpClass(cls) -> None:
        cls.metrics_by_id = {spec["id"]: _eval_builder_metrics(spec) for spec in jv.JAKKU_VILLAGE_CATALOG}

    def test_01_py_compile_all_deliverables(self) -> None:
        files = [
            LOC_KIT_DIR / "jakku_village_kit.py",
            BLENDER_DIR / "export_jakku_village_kit.py",
            UNREAL_DIR / "import_modular_kits.py",
            ASSETS_DIR / "build_master_registry.py",
            Path(__file__).resolve(),
        ]
        for path in files:
            self.assertTrue(path.exists(), f"Missing deliverable file: {path}")
            py_compile.compile(str(path), doraise=True)

    def test_02_catalog_and_exporter_manifest_parity(self) -> None:
        cat_ids = [s["id"] for s in jv.JAKKU_VILLAGE_CATALOG]
        exp_ids = list(exp_jv.JAKKU_PART_IDS)
        self.assertEqual(len(cat_ids), 14, "Expected exactly 14 jv_* modular/hero assets")
        self.assertEqual(cat_ids, exp_ids, "Exporter manifest must match catalog order & IDs 1:1")
        for pid in cat_ids:
            self.assertTrue(pid.startswith("jv_"), f"Part ID must use jv_ prefix: {pid}")
        for spec, row in zip(jv.JAKKU_VILLAGE_CATALOG, exp_jv.JAKKU_VILLAGE_MANIFEST):
            self.assertEqual(spec["tier_band"], row[3], f"Tier band mismatch for {spec['id']}")
            self.assertEqual(spec["has_collider"], row[4], f"Collider flag mismatch for {spec['id']}")
            self.assertEqual(spec["enterable"], row[5], f"Enterable flag mismatch for {spec['id']}")

    def test_03_zero_unmapped_ue58_materials_and_zero_translucent_glass(self) -> None:
        unmapped: list[str] = []
        glass_leaks: list[str] = []
        for slot in jv.JV_SLOTS:
            low = slot.lower()
            if any(tok in low for tok in t3.FORBIDDEN_TRANSLUCENT_TOKENS):
                glass_leaks.append(f"slot_token:{slot}")
            if any(tok in low for tok in qa.RAW_GLASS_SLOT_TOKENS):
                glass_leaks.append(f"raw_glass:{slot}")
            mi_chk = imk.resolve_material_instance_path(
                slot, culture="jakku_village_kit", default_mi=imk.UNMAPPED_SENTINEL
            )
            if mi_chk == imk.UNMAPPED_SENTINEL:
                unmapped.append(slot)
                continue
            fam = imk.classify_material_family(mi_chk)
            mi_leaf = mi_chk.rsplit("/", 1)[-1].lower()
            if fam == "M_SpaceGame_Glass" or mi_leaf in qa.FORBIDDEN_TRANSLUCENT_MI_NAMES:
                glass_leaks.append(f"mapped_glass:{slot}->{mi_chk}")
        self.assertEqual(unmapped, [], f"Unmapped UE 5.8 MIs found: {unmapped}")
        self.assertEqual(glass_leaks, [], f"Forbidden translucent glass slots/MIs found: {glass_leaks}")

    def test_04_all_14_assets_tier3_triangle_budget_grounding_and_material_contrast(self) -> None:
        print("\n[JakkuVillageKit Offline Geometry Summary]")
        for spec in jv.JAKKU_VILLAGE_CATALOG:
            pid = spec["id"]
            m = self.metrics_by_id[pid]
            tier = spec["tier_band"]
            min_tris = 35_000 if tier == "hero" else 25_000
            max_tris = 140_000
            print(
                f"  {pid:34s} | raw={m['raw_tris']:6,d} | est_bev={m['est_blender_tris']:7,d} | "
                f"size={m['size_m']} | z_min={m['z_min']:+.4f} | mats={len(m['used_slots']):2d} | "
                f"col_boxes={len(m['collider_boxes']):2d}"
            )
            self.assertGreaterEqual(
                m["raw_tris"], min_tris,
                f"{pid} raw BMesh tris ({m['raw_tris']:,}) below Tier-3 {tier} minimum ({min_tris:,})",
            )
            self.assertLessEqual(
                m["est_blender_tris"], max_tris,
                f"{pid} estimated beveled tris ({m['est_blender_tris']:,}) exceeds Tier-3 cap ({max_tris:,})",
            )
            self.assertGreaterEqual(
                len(m["used_slots"]), 4,
                f"{pid} must use >= 4 contrasting opaque materials (got {len(m['used_slots'])})",
            )
            self.assertLessEqual(
                abs(m["z_min"]), 0.06,
                f"{pid} base z_min={m['z_min']} drifted too far from flush ground z=0.0",
            )

    def test_05_collider_parity_and_open_walkable_doorways(self) -> None:
        collider_specs = [s for s in jv.JAKKU_VILLAGE_CATALOG if s["has_collider"]]
        self.assertEqual(len(collider_specs), 9, "Expected 9 buildings/tents/stalls/berms with _c.glb colliders")
        for spec in collider_specs:
            pid = spec["id"]
            boxes = self.metrics_by_id[pid]["collider_boxes"]
            self.assertGreater(len(boxes), 0, f"{pid} declares has_collider=True but emitted 0 collider boxes")
            if spec.get("enterable") and "clear_zone" in spec:
                zone = spec["clear_zone"]
                for center, size, _rot in boxes:
                    self.assertFalse(
                        _aabb_intersects(center, size, zone),
                        f"{pid} collider box center={center} size={size} blocks enterable clear_zone={zone}!",
                    )

    def test_06_exporter_dry_run_cli(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = exp_jv.main(["--dry-run"])
        self.assertEqual(rc, 0, "export_jakku_village_kit.py --dry-run must exit 0")
        payload = json.loads(buf.getvalue())
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["kit"], "jakku_village_kit")
        self.assertEqual(payload["total_targets"], 14)
        self.assertEqual(payload["collider_targets"], 9)
        self.assertEqual(payload["enterable_targets"], 6)

    def test_07_import_modular_kits_registration_and_folder_default(self) -> None:
        self.assertEqual(
            imk._default_mi_for_folder("jakku_village_kit"),
            f"{imk.MI_ROOT}/MI_PBR_WarmPlaster",
        )
        self.assertTrue(hasattr(imk, "_load_jakku_village_kit"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
