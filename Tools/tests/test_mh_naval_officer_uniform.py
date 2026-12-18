#!/usr/bin/env python3
"""Unit tests for the Tier-3 MetaHuman Sci-Fi Naval Officer Uniform pipeline.

Verifies:
  - Offline `--dry-run` CLI execution for both Blender builder and UE 5.8 importer
  - Epic UE 5.6–5.8 MetaHuman clothing format & 26-bone `metahuman_base_skel` hierarchy
  - Armature object naming (`"Armature"` for UE FBX wrapper stripping) & Z=0 barefoot root
  - Anatomical clearance (`>= +0.6 cm` over `m_med_nrw_body`) & zero translucent glass
  - Analytic skinning weight invariants (sum=1.0, max 4 bones, L/R isolation, rigid hardware)
  - 1:1 PBR material parity across Blender builder and UE 5.8 importer (`MI_PBR_Officer_*`)
  - Mocked UE 5.8 live import execution (skeleton binding, MATUSAGE_SKELETAL_MESH,
    UseTriplanar=0.0, SkeletalMesh + RenderMesh + KepiCap import, JSON report, `[script] done`)
"""

from __future__ import annotations

import json
import py_compile
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[2]
BLENDER_SCRIPT = REPO_ROOT / "Tools" / "blender" / "build_mh_naval_officer_uniform.py"
UNREAL_SCRIPT = REPO_ROOT / "Tools" / "unreal" / "import_mh_naval_officer_uniform.py"

for p in (str(REPO_ROOT / "Tools" / "blender"), str(REPO_ROOT / "Tools" / "unreal")):
    if p not in sys.path:
        sys.path.insert(0, p)

import build_mh_naval_officer_uniform as builder  # noqa: E402
import import_mh_naval_officer_uniform as importer  # noqa: E402


EXPECTED_REQUIRED_BONES = {
    "root",
    "pelvis",
    "spine_01",
    "spine_02",
    "spine_03",
    "spine_04",
    "spine_05",
    "neck_01",
    "neck_02",
    "head",
    "clavicle_l",
    "upperarm_l",
    "lowerarm_l",
    "hand_l",
    "clavicle_r",
    "upperarm_r",
    "lowerarm_r",
    "hand_r",
    "thigh_l",
    "calf_l",
    "foot_l",
    "ball_l",
    "thigh_r",
    "calf_r",
    "foot_r",
    "ball_r",
}

EXPECTED_MATERIAL_SLOTS = (
    "officer_wool_olive_grey",
    "officer_wool_trim_dark",
    "officer_leather_black",
    "officer_boot_gloss",
    "officer_steel_brushed",
    "officer_rank_blue",
    "officer_rank_red",
    "officer_brass_clasp",
)


class TestNavalOfficerUniformDesignAndCLI(unittest.TestCase):
    def test_scripts_compile_cleanly(self) -> None:
        py_compile.compile(str(BLENDER_SCRIPT), doraise=True)
        py_compile.compile(str(UNREAL_SCRIPT), doraise=True)

    def test_blender_script_dry_run_cli(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(BLENDER_SCRIPT), "--dry-run"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=f"stderr={proc.stderr}\nstdout={proc.stdout}")
        self.assertIn("[NavalOfficerUniform][Dry-Run] PASS", proc.stdout)
        self.assertIn("bones=26", proc.stdout)
        self.assertIn("materials=8", proc.stdout)
        self.assertIn("0 translucent", proc.stdout)

    def test_blender_double_dash_cli_parsing(self) -> None:
        args = builder._parse_args(["--background", "--python", "script.py", "--", "--samples", "64", "--dry-run"])
        self.assertTrue(args.dry_run)
        self.assertEqual(args.samples, 64)

    def test_unreal_script_dry_run_cli(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(UNREAL_SCRIPT), "--dry-run"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=f"stderr={proc.stderr}\nstdout={proc.stdout}")
        self.assertIn("[Dry-Run] PASS", proc.stdout)
        self.assertIn("[script] done", proc.stdout)

    def test_metahuman_skeleton_hierarchy_and_ue58_format(self) -> None:
        audit = builder.validate_design_spec()
        self.assertTrue(audit["valid"], msg=f"Design errors: {audit['errors']}")
        self.assertEqual(audit["armature_object_name"], "Armature")
        self.assertEqual(set(audit["bone_names"]), EXPECTED_REQUIRED_BONES)
        self.assertEqual(len(audit["bone_names"]), 26)

        # UE 5.6–5.8 barefoot standard: root at world origin
        self.assertEqual(builder.BONE_MAP["root"].head_m, (0.0, 0.0, 0.0))
        self.assertIsNone(builder.BONE_MAP["root"].parent)

        # Exact spine & limb parent chains
        self.assertEqual(builder.BONE_MAP["pelvis"].parent, "root")
        self.assertEqual(builder.BONE_MAP["spine_01"].parent, "pelvis")
        self.assertEqual(builder.BONE_MAP["spine_05"].parent, "spine_04")
        self.assertEqual(builder.BONE_MAP["clavicle_l"].parent, "spine_05")
        self.assertEqual(builder.BONE_MAP["clavicle_r"].parent, "spine_05")
        self.assertEqual(builder.BONE_MAP["thigh_l"].parent, "pelvis")
        self.assertEqual(builder.BONE_MAP["thigh_r"].parent, "pelvis")
        self.assertEqual(builder.BONE_MAP["ball_l"].parent, "foot_l")
        self.assertEqual(builder.BONE_MAP["ball_r"].parent, "foot_r")

        # Strict left (+X) / right (-X) mirror symmetry across paired bones
        for base in ("clavicle", "upperarm", "lowerarm", "hand", "thigh", "calf", "foot", "ball"):
            bl = builder.BONE_MAP[f"{base}_l"]
            br = builder.BONE_MAP[f"{base}_r"]
            self.assertGreater(bl.head_m[0], 0.0)
            self.assertAlmostEqual(bl.head_m[0], -br.head_m[0], places=6)
            self.assertAlmostEqual(bl.head_m[1], br.head_m[1], places=6)
            self.assertAlmostEqual(bl.head_m[2], br.head_m[2], places=6)

    def test_anatomical_clearance_exceeds_minimum(self) -> None:
        clearances = builder.compute_min_clearance_cm()
        self.assertGreaterEqual(len(clearances), 10)
        for zone, cm in clearances.items():
            self.assertGreaterEqual(
                cm,
                builder.MIN_ANATOMICAL_CLEARANCE_CM,
                msg=f"Zone '{zone}' clearance {cm} cm < {builder.MIN_ANATOMICAL_CLEARANCE_CM} cm",
            )
        # Verify sculpted torso profile keeps waist cinched below chest breadth
        rx_chest, _, _, _ = builder._torso_profile(1.285)
        rx_waist, _, _, _ = builder._torso_profile(1.035)
        self.assertGreater(rx_chest, rx_waist)

    def test_analytic_skinning_weights_invariants(self) -> None:
        # 1. All zones normalize strictly to 1.0 with <= 4 valid bones
        probes = [
            ((0.00, -0.13, 1.32), "torso"),
            ((0.05, -0.12, 0.78), "torso"),
            ((0.18,  0.01, 1.40), "torso"),
            ((0.00, -0.075, 1.49), "collar"),
            ((0.26,  0.01, 1.28), "sleeve_l"),
            ((-0.38, -0.05, 1.12), "sleeve_r"),
            ((0.11, -0.02, 0.72), "leg_l"),
            ((-0.11, -0.02, 0.72), "leg_r"),
            ((0.135, -0.14, 0.03), "boot_l"),
            ((-0.135, 0.02, 0.30), "boot_r"),
            ((0.00, 0.00, 0.90), "pelvis_trousers"),
            ((0.12, -0.14, 1.33), "rigid_chest_hardware"),
            ((0.00, -0.08, 1.49), "rigid_collar_clasp"),
            ((0.00, -0.13, 1.04), "rigid_belt"),
            ((-0.18, 0.00, 1.00), "rigid_pouch"),
        ]
        for pt, zone in probes:
            w = builder.compute_vertex_skin_weights(pt, zone)
            self.assertGreaterEqual(len(w), 1)
            self.assertLessEqual(len(w), builder.MAX_BONE_INFLUENCES)
            self.assertAlmostEqual(sum(w.values()), 1.0, places=5, msg=f"zone={zone} weights={w}")
            for bname, val in w.items():
                self.assertIn(bname, EXPECTED_REQUIRED_BONES)
                self.assertGreater(val, 0.0)

        # 2. Strict L/R isolation on sleeves, legs, and boots
        w_sl = builder.compute_vertex_skin_weights((0.35, -0.02, 1.18), "sleeve_l")
        self.assertFalse(any(b.endswith("_r") for b in w_sl), msg=f"sleeve_l leaked right bone: {w_sl}")
        w_sr = builder.compute_vertex_skin_weights((-0.35, -0.02, 1.18), "sleeve_r")
        self.assertFalse(any(b.endswith("_l") for b in w_sr), msg=f"sleeve_r leaked left bone: {w_sr}")
        w_ll = builder.compute_vertex_skin_weights((0.10, -0.01, 0.65), "leg_l")
        self.assertFalse(any(b.endswith("_r") for b in w_ll), msg=f"leg_l leaked right bone: {w_ll}")
        w_br = builder.compute_vertex_skin_weights((-0.135, -0.13, 0.03), "boot_r")
        self.assertFalse(any(b.endswith("_l") for b in w_br), msg=f"boot_r leaked left bone: {w_br}")
        self.assertIn("ball_r", w_br)

        # 3. Rigid chest hardware produces identical weights across the entire plaque (zero shear!)
        w_p1 = builder.compute_vertex_skin_weights((0.08, -0.13, 1.31), "rigid_chest_hardware")
        w_p2 = builder.compute_vertex_skin_weights((0.15, -0.12, 1.36), "rigid_chest_hardware")
        self.assertEqual(w_p1, w_p2)

        # 4. Regression guard: ALL MetaHuman toe helper bones (including indextoe/middletoe/ringtoe/pinkytoe)
        #    MUST map to ball_{l,r} and NEVER to hand_{l,r} (which previously ripped boot toe caps across the floor!).
        for side in ("l", "r"):
            for toe_prefix in ("bigtoe_01", "bigtoe_02", "indextoe_01", "indextoe_02", "middletoe_01", "middletoe_02", "ringtoe_01", "ringtoe_02", "littletoe_01", "littletoe_02", "pinkytoe_01"):
                self.assertEqual(builder._map_ref_bone_to_26(f"{toe_prefix}_{side}"), f"ball_{side}")
            for foot_bone in ("foot", "ankle_fwd", "ankle_bck"):
                self.assertEqual(builder._map_ref_bone_to_26(f"{foot_bone}_{side}"), f"foot_{side}")
            for finger_bone in ("thumb_01", "index_01", "middle_02", "ring_01", "pinky_02", "index_metacarpal"):
                self.assertEqual(builder._map_ref_bone_to_26(f"{finger_bone}_{side}"), f"hand_{side}")

    def test_material_parity_and_zero_translucent_glass(self) -> None:
        self.assertEqual(builder.MATERIAL_ORDER, EXPECTED_MATERIAL_SLOTS)
        self.assertEqual(tuple(importer.OFFICER_MATERIAL_RECIPES.keys()), EXPECTED_MATERIAL_SLOTS)

        for slot in EXPECTED_MATERIAL_SLOTS:
            b_spec = builder.MATERIAL_SPECS[slot]
            u_spec = importer.OFFICER_MATERIAL_RECIPES[slot]
            self.assertFalse(b_spec["translucent"])
            self.assertFalse(u_spec["translucent"])
            self.assertEqual(b_spec["ue_mi_name"], u_spec["mi_name"])
            self.assertTrue(u_spec["mi_name"].startswith("MI_PBR_Officer_"))
            # Verify slot routing handles exact, Blender `.001`, and keyword names
            self.assertEqual(importer.resolve_slot_recipe_key(slot), slot)
            self.assertEqual(importer.resolve_slot_recipe_key(f"{slot}.001"), slot)

        self.assertEqual(importer.resolve_slot_recipe_key("chrome_buckle_mat"), "officer_steel_brushed")
        self.assertEqual(importer.resolve_slot_recipe_key("kepi_visor_mat"), "officer_boot_gloss")
        self.assertEqual(importer.resolve_slot_recipe_key("collar_brass"), "officer_brass_clasp")

    def test_chest_outward_frame_points_outward_for_plaque_and_pockets(self) -> None:
        # Rank plaque (left chest) and both code-cylinder pockets must face strictly OUTWARD (-Y)
        for z, theta, label in ((1.312, 0.25, "rank_plaque"), (1.316, 0.82, "left_pocket"), (1.316, -0.78, "right_pocket")):
            origin, ax_x, ax_y, ax_z = builder._chest_outward_frame(z, theta, offset_r=0.008)
            self.assertLess(ax_y[1], -0.45, msg=f"{label} outward normal must point forward (-Y), got {ax_y}")
            # Radial dot product from torso center must be strictly positive (never buried inside chest!)
            radial_dot = ax_y[0] * origin[0] + ax_y[1] * (origin[1] - 0.004)
            self.assertGreater(radial_dot, 0.0, msg=f"{label} normal pointed inward! radial_dot={radial_dot}")
            self.assertGreater(ax_z[2], 0.90, msg=f"{label} up axis not upward: {ax_z}")
            self.assertGreater(ax_x[0], 0.45, msg=f"{label} +X axis not pointing character-left: {ax_x}")

    def test_sleeve_shoulder_cap_has_zero_upward_spike(self) -> None:
        # Regression check: no sleeve ring may jut above the tailored shoulder yoke (Z <= 1.445 m)
        for side in ("l", "r"):
            centers, radii, _ts = builder._compute_sleeve_centerline_and_radii(side, n_rings=38)
            max_z = -1e9
            for ir, (c, (r_maj, r_min)) in enumerate(zip(centers, radii)):
                p_prev = centers[max(0, ir - 1)]
                p_next = centers[min(len(centers) - 1, ir + 1)]
                tang = builder._v_norm(builder._v_sub(p_next, p_prev))
                u_ax = builder._v_norm(builder._v_cross((0.0, -1.0, 0.0), tang))
                v_ax = builder._v_norm(builder._v_cross(tang, u_ax))
                ring_top_z = c[2] + abs(u_ax[2]) * r_maj + abs(v_ax[2]) * r_min
                max_z = max(max_z, ring_top_z)
            self.assertLessEqual(
                max_z,
                1.488,
                msg=f"Sleeve '{side}' shoulder cap spiked to Z={max_z:.4f} m (> 1.488 m real-MetaHuman yoke ceiling!)",
            )
            self.assertGreaterEqual(max_z, 1.440, msg=f"Sleeve '{side}' shoulder cap too low: Z={max_z:.4f} m")

    def test_include_cap_flag_defaults_false(self) -> None:
        args_default = builder._parse_args(["--dry-run"])
        self.assertFalse(args_default.include_cap)
        args_with_cap = builder._parse_args(["--include-cap", "--dry-run"])
        self.assertTrue(args_with_cap.include_cap)

    def test_boot_forefoot_and_toe_sole_sit_flat_on_floor(self) -> None:
        for side in ("l", "r"):
            _shaft_rings, sole_rings = builder._compute_boot_shaft_and_sole_rings(side)
            bottom_ring = sole_rings[0]
            # Forefoot + toe pad (everything forward of ball joint region `y < -0.06`) must rest flat at Z <= 0.004 m
            forefoot_pts = [p for p in bottom_ring if p[1] < -0.06]
            self.assertGreater(len(forefoot_pts), 6)
            forefoot_z_min = min(p[2] for p in forefoot_pts)
            forefoot_z_max = max(p[2] for p in forefoot_pts)
            self.assertLessEqual(forefoot_z_min, 0.004, msg=f"Boot '{side}' forefoot floating: z_min={forefoot_z_min:.4f} m")
            self.assertLessEqual(forefoot_z_max, 0.004, msg=f"Boot '{side}' toe curled up: z_max={forefoot_z_max:.4f} m")

            # Frontmost toe tip must touch the ground plane cleanly (<= 0.004 m)
            front_tip = min(bottom_ring, key=lambda p: p[1])
            self.assertLessEqual(front_tip[2], 0.004, msg=f"Boot '{side}' toe tip floating at Z={front_tip[2]:.4f} m")

            # Pass 4 check: glossy black leather vamp/toe base ring must sit flush on the low sole welt (Z <= 0.011 m)
            vamp_base_z = max(p[2] for p in _shaft_rings[0])
            self.assertLessEqual(
                vamp_base_z,
                0.011,
                msg=f"Boot '{side}' glossy vamp/toe base floating at Z={vamp_base_z:.4f} m (> 0.011 m)",
            )

    def test_tunic_skirt_is_sleek_non_flared_and_clears_trousers(self) -> None:
        rx_hip, _, _, _ = builder._torso_profile(0.940)
        rx_hem, _, _, _ = builder._torso_profile(0.715)
        flare_cm = (rx_hem - rx_hip) * 100.0
        self.assertLessEqual(
            flare_cm,
            2.2,
            msg=f"Tunic skirt flares too much: +{flare_cm:.2f} cm from hip to hem (> 2.2 cm sleek officer limit)",
        )

    def test_tunic_skirt_strictly_clears_trousers_across_overlap_band(self) -> None:
        # Check every trouser ring (pelvis + L/R legs) inside the tunic skirt overlap band Z = 0.74..0.98 m
        pelvis_rings = builder._compute_pelvis_trouser_rings()
        leg_l_rings = builder._compute_jodhpur_leg_rings("l")
        leg_r_rings = builder._compute_jodhpur_leg_rings("r")

        checked_rings = 0
        min_margin_cm = 1e9
        for rings_group, label in ((pelvis_rings, "pelvis"), (leg_l_rings, "leg_l"), (leg_r_rings, "leg_r")):
            for ring in rings_group:
                z = ring[0][2]
                if not (0.74 <= z <= 0.98):
                    continue
                checked_rings += 1
                rx_tunic, ry_f_tunic, ry_b_tunic, yc_tunic = builder._torso_profile(z)
                # Account for inner-shell wall thickness (5.5 mm) so even the tunic's inner surface clears trousers!
                inner_rx = rx_tunic - 0.0055
                inner_ry_f = ry_f_tunic - 0.0055
                inner_ry_b = ry_b_tunic - 0.0055
                for px, py, _pz in ring:
                    dy = py - yc_tunic
                    ry_eff = inner_ry_f if dy <= 0.0 else inner_ry_b
                    # Elliptical normalized radius inside tunic skirt (`rho < 1` => strictly inside skirt)
                    rho = ((px / inner_rx) ** 2 + (dy / ry_eff) ** 2) ** 0.5
                    # Approximate radial clearance in cm along the local ellipse direction
                    r_pt = (px * px + dy * dy) ** 0.5
                    clearance_cm = ((1.0 / max(rho, 1e-6)) - 1.0) * r_pt * 100.0
                    min_margin_cm = min(min_margin_cm, clearance_cm)
                    self.assertGreaterEqual(
                        clearance_cm,
                        1.2,
                        msg=(
                            f"Trouser '{label}' at Z={z:.3f} m clipped/too close to tunic skirt: "
                            f"pt=({px:.3f},{py:.3f}) clearance={clearance_cm:.2f} cm < 1.2 cm"
                        ),
                    )
        self.assertGreaterEqual(checked_rings, 15)


class TestUnrealImporterMockedUE58(unittest.TestCase):
    def test_live_import_pipeline_with_mocked_unreal(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            src_dir = tmp_path / "naval_officer"
            src_dir.mkdir(parents=True, exist_ok=True)
            (src_dir / f"{importer.UE_SKM_NAME}.fbx").write_bytes(b"FAKE_FBX_SKM")
            (src_dir / f"{importer.UE_RENDER_SM_NAME}.fbx").write_bytes(b"FAKE_FBX_SM")
            (src_dir / f"{importer.UE_KEPI_NAME}.glb").write_bytes(b"FAKE_GLB_CAP")
            report_path = tmp_path / "report.json"

            # Build realistic fake UE 5.8 Editor API
            assets_store: dict[str, object] = {}
            dirs_store: set[str] = set()
            saved_assets: list[str] = []
            logs: list[str] = []
            master_usages: list[tuple[object, object, bool]] = []
            mi_scalars: dict[str, dict[str, float]] = {}

            class _FakeAsset:
                def __init__(self, path: str):
                    self._path = path

                def get_path_name(self) -> str:
                    return self._path

            class _FakeSkeleton(_FakeAsset):
                pass

            class _FakeSlot:
                def __init__(self, name: str):
                    self.material_slot_name = name
                    self.material_interface = None

                def get_editor_property(self, k: str):
                    return getattr(self, k)

                def set_editor_property(self, k: str, v):
                    setattr(self, k, v)

            class _FakeSkeletalMesh(_FakeAsset):
                def __init__(self, path: str, skeleton=None, slots=None):
                    super().__init__(path)
                    self.skeleton = skeleton
                    self.materials = [_FakeSlot(s) for s in (slots or EXPECTED_MATERIAL_SLOTS)]

                def get_editor_property(self, k: str):
                    return getattr(self, k)

                def set_editor_property(self, k: str, v):
                    setattr(self, k, v)

            class _FakeStaticMesh(_FakeAsset):
                def __init__(self, path: str, slots=None):
                    super().__init__(path)
                    self.static_materials = [_FakeSlot(s) for s in (slots or EXPECTED_MATERIAL_SLOTS)]
                    self.assigned = {}

                def get_editor_property(self, k: str):
                    return getattr(self, k)

                def set_material(self, idx: int, mat):
                    self.assigned[idx] = mat

            class _FakeMaterialInstance(_FakeAsset):
                def __init__(self, path: str):
                    super().__init__(path)
                    self.parent = None

            mh_skel = _FakeSkeleton("/Game/MetaHumans/Common/Female/Tall/NormalWeight/Body/metahuman_base_skel")
            pilot_body = _FakeSkeletalMesh("/Game/MetaHumans/MHC_pilot/Body/SKM_MHC_pilot_BodyMesh", skeleton=mh_skel)
            tiered_master = _FakeAsset(importer.TIERED_MASTER_PATH)
            assets_store[pilot_body.get_path_name()] = pilot_body
            assets_store[importer.TIERED_MASTER_PATH] = tiered_master

            fake_unreal = types.ModuleType("unreal")
            fake_unreal.log = lambda m: logs.append(str(m))
            fake_unreal.log_warning = lambda m: logs.append(f"WARN:{m}")
            fake_unreal.LinearColor = lambda r, g, b, a=1.0: (r, g, b, a)
            fake_unreal.MaterialUsage = types.SimpleNamespace(MATUSAGE_SKELETAL_MESH="MATUSAGE_SKELETAL_MESH")
            fake_unreal.FBXImportType = types.SimpleNamespace(
                FBXIT_SKELETAL_MESH="FBXIT_SKELETAL_MESH",
                FBXIT_STATIC_MESH="FBXIT_STATIC_MESH",
            )
            fake_unreal.MaterialInstanceConstant = _FakeMaterialInstance
            fake_unreal.MaterialInstanceConstantFactoryNew = lambda: object()

            class _FakeAssetImportTask:
                def __init__(self):
                    self.filename = ""
                    self.destination_path = ""
                    self.destination_name = ""
                    self.automated = False
                    self.save = False
                    self.replace_existing = False
                    self.options = None
                    self.imported_object_paths = []

            class _FakeFbxImportUI:
                def __init__(self):
                    self.import_mesh = False
                    self.import_as_skeletal = False
                    self.import_animations = False
                    self.import_materials = False
                    self.import_textures = False
                    self.mesh_type_to_import = None
                    self.skeleton = None
                    self.skeletal_mesh_import_data = types.SimpleNamespace(
                        update_skeleton_reference_pose=True,
                        import_meshes_in_bone_hierarchy=False,
                        import_morph_targets=True,
                    )
                    self.static_mesh_import_data = types.SimpleNamespace(
                        combine_meshes=False,
                        auto_generate_collision=True,
                    )

            fake_unreal.AssetImportTask = _FakeAssetImportTask
            fake_unreal.FbxImportUI = _FakeFbxImportUI

            class _FakeEAL:
                @staticmethod
                def does_directory_exist(d: str) -> bool:
                    return d in dirs_store

                @staticmethod
                def make_directory(d: str) -> bool:
                    dirs_store.add(d)
                    return True

                @staticmethod
                def does_asset_exist(p: str) -> bool:
                    return p in assets_store

                @staticmethod
                def load_asset(p: str):
                    return assets_store.get(p)

                @staticmethod
                def save_asset(p: str, only_if_is_dirty: bool = False) -> bool:
                    saved_assets.append(p)
                    return True

            class _FakeMEL:
                @staticmethod
                def set_base_material_usage(mat, flag, enabled: bool):
                    master_usages.append((mat, flag, enabled))

                @staticmethod
                def recompile_material(mat):
                    pass

                @staticmethod
                def set_material_instance_parent(mi, parent):
                    mi.parent = parent

                @staticmethod
                def set_material_instance_scalar_parameter_value(mi, name: str, val: float):
                    mi_scalars.setdefault(mi.get_path_name(), {})[name] = val

                @staticmethod
                def set_material_instance_vector_parameter_value(mi, name: str, val):
                    pass

                @staticmethod
                def set_material_instance_texture_parameter_value(mi, name: str, val):
                    pass

                @staticmethod
                def update_material_instance(mi):
                    pass

            imported_tasks_seen: list[_FakeAssetImportTask] = []

            class _FakeAssetTools:
                @staticmethod
                def create_asset(name: str, folder: str, cls, factory):
                    path = f"{folder}/{name}"
                    obj = cls(path)
                    assets_store[path] = obj
                    return obj

                @staticmethod
                def import_asset_tasks(tasks):
                    for t in tasks:
                        imported_tasks_seen.append(t)
                        dest = f"{t.destination_path}/{t.destination_name}"
                        if t.options is not None and getattr(t.options, "import_as_skeletal", False):
                            assets_store[dest] = _FakeSkeletalMesh(dest, skeleton=t.options.skeleton)
                        else:
                            slots = (
                                ("officer_wool_olive_grey", "officer_wool_trim_dark", "officer_boot_gloss", "officer_steel_brushed", "officer_brass_clasp")
                                if "KepiCap" in dest
                                else EXPECTED_MATERIAL_SLOTS
                            )
                            assets_store[dest] = _FakeStaticMesh(dest, slots=slots)
                        t.imported_object_paths = [dest]

            fake_unreal.EditorAssetLibrary = _FakeEAL
            fake_unreal.MaterialEditingLibrary = _FakeMEL
            fake_unreal.AssetToolsHelpers = types.SimpleNamespace(get_asset_tools=lambda: _FakeAssetTools)

            with mock.patch.object(importer, "unreal", fake_unreal), mock.patch.object(importer, "HAS_UNREAL", True):
                code, report = importer.run_import(
                    source_dir=src_dir,
                    dest_root=importer.UE_DEST_ROOT,
                    overwrite=True,
                    report_out=report_path,
                    dry_run=False,
                )

            self.assertEqual(code, 0, msg=f"errors={report['errors']}")
            self.assertEqual(report["resolved_skeleton"], mh_skel.get_path_name())
            self.assertEqual(report["imported"]["uniform_skm"], importer.UE_SKM_PATH)
            self.assertEqual(report["imported"]["uniform_render_sm"], importer.UE_RENDER_SM_PATH)
            self.assertEqual(report["imported"]["kepi_cap_sm"], importer.UE_KEPI_PATH)
            self.assertEqual(len(report["material_assignments"]["uniform_skm"]), 8)
            self.assertEqual(len(report["material_assignments"]["kepi_cap_sm"]), 5)

            # Verify MATUSAGE_SKELETAL_MESH enabled on M_SpaceGame_TieredMaster
            self.assertTrue(any(f == "MATUSAGE_SKELETAL_MESH" and en for _, f, en in master_usages))

            # Verify all 8 MI_PBR_Officer_* instances set UseTriplanar = 0.0 (UV-locked for skinning!)
            self.assertEqual(len(mi_scalars), 8)
            for mi_path, params in mi_scalars.items():
                self.assertEqual(params.get("UseTriplanar"), 0.0, msg=f"{mi_path} must set UseTriplanar=0.0")

            # Verify FBX SkeletalMesh task targeted metahuman_base_skel directly
            skm_task = next(t for t in imported_tasks_seen if t.destination_name == importer.UE_SKM_NAME)
            self.assertIs(skm_task.options.skeleton, mh_skel)
            self.assertTrue(skm_task.options.import_as_skeletal)
            self.assertFalse(skm_task.options.import_animations)

            # Verify JSON report persisted and `[script] done` logged
            self.assertTrue(report_path.is_file())
            loaded_report = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(loaded_report["schema"], importer.IMPORT_REPORT_SCHEMA)
            self.assertIn("[script] done", logs)


if __name__ == "__main__":
    unittest.main()
