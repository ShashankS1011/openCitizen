#!/usr/bin/env python3
"""Unit & QA-Gate tests for Wave 0 Tier-3 Shared Sub-Assembly Library (`tier3_detail_lib.py`)
and Automated GLB QA Gate (`tier3_qa_gate.py`).

Runs completely offline in pure Python (ZERO Blender `bpy` or AWS calls required).
"""

from __future__ import annotations

import json
import py_compile
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
LOC_KIT_DIR = REPO_ROOT / "Tools" / "blender" / "loc_kit"
if str(LOC_KIT_DIR) not in sys.path:
    sys.path.insert(0, str(LOC_KIT_DIR))

import tier3_detail_lib as t3  # noqa: E402
import tier3_qa_gate as qa  # noqa: E402

# Canonical slot lists mirrored from micro_kit.py / ship_materials_lib.py / va_materials_lib.py / aw_materials_lib.py
MICRO_SLOTS: frozenset[str] = frozenset(
    {
        "mk_armor_hull",
        "mk_gunmetal",
        "mk_steel_frame",
        "mk_steel_dark",
        "mk_chrome",
        "mk_ceramic_tile",
        "mk_interior_wall",
        "mk_concrete",
        "mk_accent_paint",
        "mk_accent_red",
        "mk_accent_blue",
        "mk_hazard_yellow",
        "mk_upholstery",
        "mk_grate",
        "mk_glass",
        "mk_emissive_cyan",
        "mk_emissive_amber",
        "mk_emissive_warm",
        "mk_emissive_red",
        "mk_ui_screen",
        "mk_signage_plate",
    }
)

TY_SLOTS: frozenset[str] = frozenset(t3.TESSEL_SHIP_PALETTE.values())
VA_SLOTS: frozenset[str] = frozenset(t3.VARDA_SHIP_PALETTE.values())
AW_SLOTS: frozenset[str] = frozenset(t3.AURELIAN_SHIP_PALETTE.values())

EXPECTED_30_FUNCTIONS: tuple[str, ...] = (
    # Family 1: Fasteners & Structural Joints (6)
    "add_recessed_hex_bolt_plate",
    "add_rivet_seam_strip",
    "add_gusset_bracket_rib",
    "add_machined_anchor_flange",
    "add_hinge_knuckle_pin",
    "add_compression_latch_handle",
    # Family 2: Mechanical & Hydraulic (6)
    "add_telescoping_hydraulic_piston",
    "add_braided_hose_loom",
    "add_flanged_pipe_elbow_manifold",
    "add_rotary_handwheel_valve",
    "add_cooling_fin_heatsink_block",
    "add_angled_louver_vent_grille",
    # Family 3: Electronics & Diegetic UI (6)
    "add_recessed_mfd_bezel_screen",
    "add_industrial_toggle_breaker_panel",
    "add_holo_projector_emitter_lens",
    "add_cable_gland_junction_box",
    "add_fresnel_strobe_beacon",
    "add_keypad_access_terminal",
    # Family 4: Furniture & Interior Architecture (6)
    "add_tufted_bolster_cushion",
    "add_bullnose_slat_bench_deck",
    "add_cantilever_desk_leg_frame",
    "add_recessed_drawer_pull_front",
    "add_sliding_door_track_and_seal",
    "add_architectural_coping_drip_trim",
    # Family 5: Exterior, Foundation & Tactical (6)
    "add_ballistic_reactive_armor_tile",
    "add_tie_down_d_ring_recess",
    "add_corrugated_ribbed_sheet_panel",
    "add_grated_trench_frame",
    "add_awning_tension_strut_and_grommet",
    "add_structural_support_pylon_truss",
)

REFERENCE_TIER3_GLBS: tuple[Path, ...] = (
    REPO_ROOT / "SourceAssets/generated/loc_kit/micro_kit_frontier/mkf_civic_planter_bench_4m.glb",
    REPO_ROOT / "SourceAssets/generated/loc_kit/micro_kit/mk_deck_strobe_bollard.glb",
    REPO_ROOT / "SourceAssets/generated/loc_kit/micro_kit_hangar_armory/mkh_deployable_cover_barricade.glb",
    REPO_ROOT / "SourceAssets/generated/loc_kit/micro_kit_underworld_grunge/mku_battered_concrete_bollard_row_4m.glb",
)


# ---------------------------------------------------------------------------
# Offline Mock Builders Mirroring Real MicroBuilder & ShipKitBuilder Contracts
# ---------------------------------------------------------------------------

class MockMicroBuilder:
    """Faithful offline mock of `micro_kit.MicroBuilder` (no `push_tr`, no `torus`, uses `atlas_quad`)."""

    def __init__(self, name: str = "mock_micro"):
        self.name = name
        self.calls: list[tuple[str, str, str]] = []  # (primitive, mat, bucket)
        self.stack_depth = 0
        self.valid_slots = MICRO_SLOTS

    def _record(self, prim: str, mat: str, bucket: str) -> None:
        if mat not in self.valid_slots:
            raise AssertionError(f"MockMicroBuilder received invalid slot '{mat}'")
        self.calls.append((prim, mat, bucket))

    def push_xform(self, mat4: Any) -> None:
        self.stack_depth += 1

    def pop_xform(self) -> None:
        assert self.stack_depth > 0, "pop_xform called on empty stack"
        self.stack_depth -= 1

    def box(self, center, size, mat="mk_armor_hull", bucket="plate", rot=(0, 0, 0)):
        self._record("box", mat, bucket)

    def chamfer_box(self, center, size, cut=0.05, mat="mk_armor_hull", bucket="plate", rot=(0, 0, 0), axis="Z"):
        self._record("chamfer_box", mat, bucket)

    def extrude_poly(self, pts_2d, depth, axis="Y", center=(0, 0, 0), mat="mk_armor_hull", bucket="plate", rot=(0, 0, 0)):
        assert len(pts_2d) >= 3
        self._record("extrude_poly", mat, bucket)

    def cylinder(self, center, radius, height, mat="mk_gunmetal", segs=20, bucket="smooth", rot=(0, 0, 0), r_top=None, cap_ends=True):
        self._record("cylinder", mat, bucket)

    def sphere(self, center, radius, mat="mk_armor_hull", u_segs=28, v_segs=18, bucket="smooth", rot=(0, 0, 0)):
        self._record("sphere", mat, bucket)

    def beam(self, p0, p1, width, depth, mat="mk_steel_frame", bucket="mech"):
        self._record("beam", mat, bucket)

    def tube(self, p0, p1, radius, mat="mk_gunmetal", segs=16, bucket="smooth", r1=None):
        self._record("tube", mat, bucket)

    def ring(self, center, r_out, r_in, height, mat="mk_gunmetal", segs=24, bucket="mech", rot=(0, 0, 0)):
        assert r_out > r_in
        self._record("ring", mat, bucket)

    def lathe(self, profile_rz, center=(0, 0, 0), segs=28, mat="mk_armor_hull", bucket="smooth", rot=(0, 0, 0), closed=True):
        assert len(profile_rz) >= 2
        self._record("lathe", mat, bucket)

    def sweep_polyline(self, pts, radius, ring_segs=12, mat="mk_upholstery", bucket="smooth", cap_ends=True):
        assert len(pts) >= 2
        self._record("sweep_polyline", mat, bucket)

    def contoured_cushion(self, center, width, depth, thick, bolster_h=0.025, curve_y=0.02, nx=8, ny=8, mat="mk_upholstery", rot=(0, 0, 0)):
        self._record("contoured_cushion", mat, "smooth")

    def atlas_quad(self, center, width, height, atlas="ui", region="nav_starchart", facing="-Y", tilt_x=0.0, yaw_z=0.0, roll_y=0.0):
        mat = "mk_ui_screen" if atlas == "ui" else "mk_signage_plate"
        self._record("atlas_quad", mat, "raw")


class MockShipKitBuilder(MockMicroBuilder):
    """Faithful offline mock of `ship_geom.ShipKitBuilder` (with `slots`, `push_tr`, `torus`, `mfd_quad`)."""

    def __init__(self, name: str = "mock_ship", slots: frozenset[str] = TY_SLOTS):
        super().__init__(name=name)
        self.slots = list(slots)
        self.valid_slots = slots

    def push_tr(self, pos=(0, 0, 0), rot=(0, 0, 0), scale=1.0) -> None:
        self.stack_depth += 1

    def torus(self, center, major_r, minor_r, mat="ty_copper_coil", major_segs=40, minor_segs=18, bucket="smooth", rot=(0, 0, 0)):
        self._record("torus", mat, bucket)

    def mfd_quad(self, center, width, height, tile="flight_horizon", facing="-Y", tilt_x=0.0, yaw_z=0.0, roll_y=0.0):
        ui_mat = next((s for s in self.slots if s.endswith("ui_mfd")), "ty_ui_mfd")
        self._record("mfd_quad", ui_mat, "raw")


# ---------------------------------------------------------------------------
# Synthetic Minimal Binary GLB Writer for Negative QA-Gate Unit Tests
# ---------------------------------------------------------------------------

def _write_synthetic_glb(
    path: Path,
    *,
    z_min: float = 0.0,
    size_xyz: tuple[float, float, float] = (1.0, 1.0, 1.0),
    triangles: int = 12_000,
    materials: list[dict[str, Any]] | None = None,
) -> Path:
    """Writes a valid binary glTF 2.0 `.glb` with exact Z-up bounds, triangle count, and materials."""
    if materials is None:
        materials = [
            {"name": "MK_armor_hull"},
            {"name": "MK_gunmetal"},
            {"name": "MK_chrome"},
        ]
    sx, sy, sz = size_xyz
    # Convert desired Blender Z-up box [-sx/2..+sx/2, -sy/2..+sy/2, z_min..z_min+sz] to glTF Y-up:
    # gx = x, gy = z, gz = -y
    g_min = [-sx * 0.5, z_min, -sy * 0.5]
    g_max = [sx * 0.5, z_min + sz, sy * 0.5]
    prims = []
    n_mats = len(materials)
    tris_per = [triangles // n_mats] * n_mats
    tris_per[0] += triangles - sum(tris_per)
    accessors = []
    for mi in range(n_mats):
        pos_acc_idx = len(accessors)
        accessors.append(
            {
                "componentType": 5126,
                "count": 3,
                "type": "VEC3",
                "min": g_min,
                "max": g_max,
            }
        )
        idx_acc_idx = len(accessors)
        accessors.append(
            {
                "componentType": 5125,
                "count": tris_per[mi] * 3,
                "type": "SCALAR",
            }
        )
        prims.append(
            {
                "attributes": {"POSITION": pos_acc_idx},
                "indices": idx_acc_idx,
                "material": mi,
                "mode": 4,
            }
        )
    gltf = {
        "asset": {"version": "2.0"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0}],
        "meshes": [{"name": path.stem, "primitives": prims}],
        "materials": materials,
        "accessors": accessors,
    }
    json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    pad = (4 - (len(json_bytes) % 4)) % 4
    json_bytes += b" " * pad
    total_len = 12 + 8 + len(json_bytes)
    header = struct.pack("<4sIIII", b"glTF", 2, total_len, len(json_bytes), 0x4E4F534A)
    path.write_bytes(header + json_bytes)
    return path


# ---------------------------------------------------------------------------
# Test Cases
# ---------------------------------------------------------------------------

class TestTier3DetailLib(unittest.TestCase):
    def test_py_compile_both_modules(self) -> None:
        py_compile.compile(str(LOC_KIT_DIR / "tier3_detail_lib.py"), doraise=True)
        py_compile.compile(str(LOC_KIT_DIR / "tier3_qa_gate.py"), doraise=True)

    def test_exports_all_30_assemblies_and_adapter(self) -> None:
        self.assertTrue(hasattr(t3, "Tier3Adapter"))
        self.assertEqual(len(t3.TIER3_FAMILIES), 5)
        for fam_name, fam_fns in t3.TIER3_FAMILIES.items():
            self.assertEqual(len(fam_fns), 6, f"Family {fam_name} should have 6 assemblies")
        self.assertEqual(len(t3.ALL_TIER3_ASSEMBLIES), 30)
        for fn_name in EXPECTED_30_FUNCTIONS:
            self.assertIn(fn_name, t3.ALL_TIER3_ASSEMBLIES, f"Missing from registry: {fn_name}")
            fn = getattr(t3, fn_name, None)
            self.assertTrue(callable(fn), f"Missing callable export: {fn_name}")

    def test_smoke_all_30_on_micro_and_ship_builders(self) -> None:
        builder_factories = [
            ("micro", lambda: MockMicroBuilder("test_micro")),
            ("tessel_ship", lambda: MockShipKitBuilder("test_ty", slots=TY_SLOTS)),
            ("varda_ship", lambda: MockShipKitBuilder("test_va", slots=VA_SLOTS)),
            ("aurelian_ship", lambda: MockShipKitBuilder("test_aw", slots=AW_SLOTS)),
        ]
        for kind_name, make_builder in builder_factories:
            for fn_name in EXPECTED_30_FUNCTIONS:
                b = make_builder()
                fn = getattr(t3, fn_name)
                fn(b)
                self.assertEqual(
                    b.stack_depth,
                    0,
                    f"{fn_name} left unbalanced xform stack ({b.stack_depth}) on {kind_name}",
                )
                self.assertGreaterEqual(
                    len(b.calls),
                    3,
                    f"{fn_name} produced too few primitives ({len(b.calls)}) on {kind_name}",
                )
                used_mats = {m for _, m, _ in b.calls}
                self.assertGreaterEqual(
                    len(used_mats),
                    2,
                    f"{fn_name} lacked multi-material contrast on {kind_name}: {used_mats}",
                )
                for m in used_mats:
                    low = m.lower()
                    for tok in t3.FORBIDDEN_TRANSLUCENT_TOKENS:
                        self.assertNotIn(
                            tok,
                            low,
                            f"{fn_name} emitted forbidden translucent glass slot '{m}' on {kind_name}",
                        )

    def test_adapter_rejects_translucent_glass_override(self) -> None:
        ad = t3.Tier3Adapter(MockMicroBuilder(), palette={"hull": "MI_PBR_Glass_Tinted"})
        with self.assertRaises(ValueError):
            ad.box((0.0, 0.0, 0.0), (1.0, 1.0, 1.0), mat="hull")
        ad2 = t3.Tier3Adapter(MockMicroBuilder())
        with self.assertRaises(ValueError):
            ad2.box((0.0, 0.0, 0.0), (1.0, 1.0, 1.0), mat="mk_glass")


class TestTier3QaGate(unittest.TestCase):
    def test_4_reference_tier3_glbs_pass_100_percent(self) -> None:
        for glb in REFERENCE_TIER3_GLBS:
            self.assertTrue(glb.exists(), f"Missing Tier-3 reference GLB: {glb}")
        report = qa.validate_glbs(REFERENCE_TIER3_GLBS)
        self.assertTrue(report["ok"], f"Reference Tier-3 GLBs failed QA gate: {json.dumps(report, indent=2)}")
        self.assertEqual(report["passed"], 4)
        self.assertEqual(report["failed"], 0)

        by_id = {r["part_id"]: r for r in report["results"]}
        # Verify Smart-Object bounding-box parity was actively checked on mkf_civic_planter_bench_4m
        bench = by_id["mkf_civic_planter_bench_4m"]
        self.assertTrue(bench["smart_object_registered"])
        self.assertTrue(bench["checks"]["smart_object_bbox"])
        for ax in ("x", "y", "z"):
            self.assertLessEqual(bench["smart_object_delta_pct"][ax], 1.0)
        self.assertGreaterEqual(bench["triangles"], 35_000)

        # Verify small prop tier band on mk_deck_strobe_bollard
        bollard = by_id["mk_deck_strobe_bollard"]
        self.assertEqual(bollard["tier_band"], "small")
        self.assertGreaterEqual(bollard["triangles"], 8_000)

        # Verify barricade & concrete bollard row pass medium/hero bands
        self.assertGreaterEqual(by_id["mkh_deployable_cover_barricade"]["triangles"], 35_000)
        self.assertGreaterEqual(by_id["mku_battered_concrete_bollard_row_4m"]["triangles"], 20_000)

    def test_qa_gate_catches_all_5_failure_modes(self) -> None:
        with tempfile.TemporaryDirectory(prefix="t3_qa_test_") as td:
            root = Path(td)
            # 0. Control: valid small Tier-3 GLB passes 100%
            ok_glb = _write_synthetic_glb(root / "valid_terminal.glb", z_min=0.002, size_xyz=(0.6, 0.4, 1.1), triangles=9_500)
            res_ok = qa.validate_glb(ok_glb, smart_object_bounds={})
            self.assertTrue(res_ok.passed, f"Expected valid synthetic GLB to pass: {res_ok.errors}")

            # 1. Ground contact violation (z_min = 0.04 m > 0.008 m)
            float_glb = _write_synthetic_glb(root / "floating_prop.glb", z_min=0.04, size_xyz=(0.6, 0.4, 1.1), triangles=9_500)
            res_float = qa.validate_glb(float_glb, smart_object_bounds={})
            self.assertFalse(res_float.passed)
            self.assertFalse(res_float.checks["ground_contact"])
            # Wall-mounted mode skips ground contact
            res_wall = qa.validate_glb(float_glb, mount_mode="wall", smart_object_bounds={})
            self.assertTrue(res_wall.passed)

            # 2. Triangle budget violation
            low_tri_glb = _write_synthetic_glb(root / "low_poly_bench.glb", z_min=0.0, size_xyz=(2.0, 0.6, 0.8), triangles=4_200)
            res_low = qa.validate_glb(low_tri_glb, smart_object_bounds={})
            self.assertFalse(res_low.passed)
            self.assertFalse(res_low.checks["tri_budget"])

            # 3. Smart-Object bounding-box drift (> 5%)
            so_bounds = {"mk_int_ergo_chair": {"size": [0.728, 0.665, 1.236]}}
            drifted_glb = _write_synthetic_glb(root / "mk_int_ergo_chair.glb", z_min=0.0, size_xyz=(0.95, 0.665, 1.236), triangles=12_000)
            res_drift = qa.validate_glb(drifted_glb, smart_object_bounds=so_bounds)
            self.assertFalse(res_drift.passed)
            self.assertFalse(res_drift.checks["smart_object_bbox"])

            # 4. Forbidden translucent glass (both UE MI name and glTF BLEND)
            mi_glass_glb = _write_synthetic_glb(
                root / "bad_mi_glass.glb",
                z_min=0.0,
                size_xyz=(0.5, 0.5, 1.0),
                triangles=10_000,
                materials=[{"name": "MK_hull"}, {"name": "MK_chrome"}, {"name": "MI_PBR_Glass_Tinted"}],
            )
            res_mi = qa.validate_glb(mi_glass_glb, smart_object_bounds={})
            self.assertFalse(res_mi.passed)
            self.assertFalse(res_mi.checks["no_translucent_glass"])

            blend_glb = _write_synthetic_glb(
                root / "bad_blend_glass.glb",
                z_min=0.0,
                size_xyz=(0.5, 0.5, 1.0),
                triangles=10_000,
                materials=[{"name": "MK_hull"}, {"name": "MK_chrome"}, {"name": "OpticDome", "alphaMode": "BLEND"}],
            )
            res_blend = qa.validate_glb(blend_glb, smart_object_bounds={})
            self.assertFalse(res_blend.passed)
            self.assertFalse(res_blend.checks["no_translucent_glass"])

            # 5. Multi-material contrast (< 3 materials)
            two_mat_glb = _write_synthetic_glb(
                root / "flat_two_mat.glb",
                z_min=0.0,
                size_xyz=(0.5, 0.5, 1.0),
                triangles=10_000,
                materials=[{"name": "MK_hull"}, {"name": "MK_dark"}],
            )
            res_mat = qa.validate_glb(two_mat_glb, smart_object_bounds={})
            self.assertFalse(res_mat.passed)
            self.assertFalse(res_mat.checks["material_contrast"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
