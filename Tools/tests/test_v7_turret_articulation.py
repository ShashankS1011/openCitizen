#!/usr/bin/env python3
"""Offline verification suite for V7 Ship Articulated Turret Splitting & Weapon Mount Specs.

Validates `Tools/blender/ships_v7/v7_turret_splitter.py` without launching Blender or AWS:
  1. `py_compile` clean compilation + CLI `--dry-run --json` execution (fleet + per-ship filters).
  2. Exact 16/16 turret count, name, mount, basis, gunner_station & manufacturer parity
     against all 8 `Content/Ships/V7/*_report.json` files (including 0 turrets on `shrike_v7`).
  3. Bastion's 6x heavy barbette mesh deduplication (`SM_bastion_v7_turret_heavy_{base,guns}`),
     distinct stern spine assembly, 16 -> 11 fleet deduplication (22 GLBs), and port/starboard
     mount & yaw-arc mirror symmetry.
  4. Mathematical line-of-fire & optic-eye clearance (trunnion pivot outward +Z, muzzle forward
     clearance & Y-symmetry, coaxial & base-space +X ray vs shroud/bustle occlusion proofs,
     plus negative-case defect detection).
  5. Kinematics bounds, Schema v2 `SpaceShipSystems.cpp` report compatibility, non-banned
     Polaris blue-slate UE 5.8 MI audit, and static zero-clearcoat / kit-safety AST audit.
"""

from __future__ import annotations

import ast
from dataclasses import replace
import json
import math
import os
import py_compile
import subprocess
import sys
import unittest

_TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
_TOOLS_DIR = os.path.dirname(_TESTS_DIR)
_PROJECT_ROOT = os.path.dirname(_TOOLS_DIR)
_BLENDER_DIR = os.path.join(_TOOLS_DIR, "blender")
_UNREAL_DIR = os.path.join(_TOOLS_DIR, "unreal")
_SPLITTER_PATH = os.path.join(_BLENDER_DIR, "ships_v7", "v7_turret_splitter.py")
_REPORTS_DIR = os.path.join(_PROJECT_ROOT, "Content", "Ships", "V7")

for _p in (_BLENDER_DIR, _UNREAL_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from ships_v7 import v7_turret_splitter as ts  # noqa: E402


class TestV7TurretArticulation(unittest.TestCase):
    """Comprehensive offline quality gate for V7 split articulated turrets."""

    def test_01_py_compile_and_cli_dry_run(self) -> None:
        """Module compiles cleanly and `--dry-run --json` exits 0 with exact fleet counts."""
        py_compile.compile(_SPLITTER_PATH, doraise=True)

        proc = subprocess.run(
            [sys.executable, _SPLITTER_PATH, "--dry-run", "--json"],
            cwd=_PROJECT_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(
            proc.returncode,
            0,
            f"--dry-run failed (rc={proc.returncode}):\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
        )
        payload = json.loads(proc.stdout)
        self.assertTrue(payload["valid"], f"Dry-run reported errors: {payload['errors']}")
        self.assertEqual(payload["errors"], [])
        self.assertEqual(payload["total_turrets"], 16)
        self.assertEqual(payload["armed_ship_count"], 7)
        self.assertEqual(payload["unique_mesh_assemblies"], 11)
        self.assertEqual(payload["total_glb_files"], 22)

        # Verify per-ship filter works cleanly for both armed (bastion_v7) & 0-turret (shrike_v7)
        for sid, exp_turrets, exp_unique in (("bastion_v7", 7, 2), ("shrike_v7", 0, 0)):
            sub = subprocess.run(
                [sys.executable, _SPLITTER_PATH, "--dry-run", "--json", "--ship", sid],
                cwd=_PROJECT_ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(sub.returncode, 0, f"--ship {sid} failed: {sub.stderr}")
            data = json.loads(sub.stdout)
            self.assertTrue(data["valid"], f"--ship {sid} errors: {data['errors']}")
            self.assertEqual(data["total_turrets"], exp_turrets)
            self.assertEqual(data["unique_mesh_assemblies"], exp_unique)

    def test_02_exact_16_turret_parity_against_v7_reports(self) -> None:
        """All 16 turrets across all 7 armed ships match `Content/Ships/V7/*_report.json` bit-for-bit."""
        expected_counts = {
            "wyvern_v7": 1,
            "shrike_v7": 0,
            "halcyon_v7": 2,
            "bastion_v7": 7,
            "kestrel_v7": 1,
            "sovereign_v7": 2,
            "nightjar_v7": 1,
            "foundry_v7": 2,
        }
        self.assertEqual(sum(expected_counts.values()), 16)

        total_seen = 0
        ventral_turrets_checked = 0
        for ship_id, exp_count in expected_counts.items():
            report_path = os.path.join(_REPORTS_DIR, f"{ship_id}_report.json")
            self.assertTrue(os.path.isfile(report_path), f"Missing report JSON: {report_path}")
            with open(report_path, "r", encoding="utf-8") as fh:
                report = json.load(fh)

            rep_turrets = report.get("turrets", [])
            specs = ts.get_turret_specs_for_ship(ship_id)
            self.assertEqual(len(rep_turrets), exp_count, f"{ship_id} report count mismatch")
            self.assertEqual(len(specs), exp_count, f"{ship_id} spec count mismatch")

            rep_names = [t["name"] for t in rep_turrets]
            spec_names = [s.name for s in specs]
            self.assertEqual(spec_names, rep_names, f"{ship_id} turret name order mismatch")

            rep_mfr = report.get("manufacturer", "")
            for spec, rt in zip(specs, rep_turrets):
                total_seen += 1
                self.assertEqual(spec.manufacturer, rep_mfr, f"{ship_id}::{spec.name} manufacturer mismatch")
                self.assertEqual(
                    spec.gunner_station,
                    rt["gunner_station"],
                    f"{ship_id}::{spec.name} gunner_station mismatch",
                )
                for field, sval in (("mount", spec.mount_m), ("up", spec.up), ("forward", spec.forward)):
                    rval = rt[field]
                    for axis in range(3):
                        self.assertAlmostEqual(
                            sval[axis],
                            float(rval[axis]),
                            places=4,
                            msg=f"{ship_id}::{spec.name}.{field}[{axis}] mismatch",
                        )
                # Verify ventral turrets (up=[0,0,-1]) keep positive turret-local +Z pivot/eye!
                if spec.up[2] < -0.5:
                    ventral_turrets_checked += 1
                    self.assertGreater(
                        spec.pivot_m[2],
                        0.0,
                        f"Ventral turret {ship_id}::{spec.name} must have positive local pivot_m.z",
                    )
                    self.assertGreater(
                        spec.camera_eye_m[2],
                        spec.pivot_m[2],
                        f"Ventral turret {ship_id}::{spec.name} optic must sit outward beyond pivot",
                    )

        self.assertEqual(total_seen, 16)
        self.assertEqual(ventral_turrets_checked, 2)  # halcyon ventral_belly + kestrel stbd_chin_rotary_pod

    def test_03_bastion_six_barbette_mesh_deduplication_and_symmetry(self) -> None:
        """Bastion's 6 heavy barbettes share ONE mesh pair and mirror symmetrically across Y=0."""
        bastion_specs = {s.name: s for s in ts.get_turret_specs_for_ship("bastion_v7")}
        self.assertEqual(len(bastion_specs), 7)

        heavy_names = ("prow_port", "prow_stbd", "mid_port", "mid_stbd", "aft_port", "aft_stbd")
        expected_base = "/Game/Art/Ships/V7/Bastion/Turrets/SM_bastion_v7_turret_heavy_base"
        expected_guns = "/Game/Art/Ships/V7/Bastion/Turrets/SM_bastion_v7_turret_heavy_guns"

        for name in heavy_names:
            spec = bastion_specs[name]
            self.assertEqual(spec.mesh_group, "bastion_v7_turret_heavy")
            self.assertEqual(spec.base_mesh, expected_base)
            self.assertEqual(spec.guns_mesh, expected_guns)
            self.assertEqual(spec.barrel_count, 4)

        # Stern spine must remain its own distinct assembly
        stern = bastion_specs["stern_spine"]
        self.assertEqual(stern.mesh_group, "bastion_v7_turret_stern_spine")
        self.assertNotEqual(stern.base_mesh, expected_base)
        self.assertNotEqual(stern.guns_mesh, expected_guns)
        self.assertAlmostEqual(stern.mount_m[1], 0.0, places=4)

        # Deduplication assertions: 7 -> 2 on Bastion, 16 -> 11 fleet-wide
        bastion_unique = ts.get_unique_turret_mesh_assemblies("bastion_v7")
        self.assertEqual(len(bastion_unique), 2)
        heavy_asm = next(a for a in bastion_unique if a["mesh_group"] == "bastion_v7_turret_heavy")
        self.assertEqual(len(heavy_asm["mounted_turrets"]), 6)
        self.assertEqual(tuple(heavy_asm["mounted_turrets"]), heavy_names)

        fleet_unique = ts.get_unique_turret_mesh_assemblies()
        self.assertEqual(len(fleet_unique), 11)
        self.assertEqual(sum(len(a["mounted_turrets"]) for a in fleet_unique), 16)

        # Port/Starboard mirror symmetry across all 3 barbette pairs
        for port_name, stbd_name in (
            ("prow_port", "prow_stbd"),
            ("mid_port", "mid_stbd"),
            ("aft_port", "aft_stbd"),
        ):
            p = bastion_specs[port_name]
            s = bastion_specs[stbd_name]
            self.assertAlmostEqual(p.mount_m[0], s.mount_m[0], places=4)
            self.assertLess(p.mount_m[1], 0.0)
            self.assertAlmostEqual(p.mount_m[1], -s.mount_m[1], places=4)
            self.assertAlmostEqual(p.mount_m[2], s.mount_m[2], places=4)
            self.assertAlmostEqual(p.yaw_limits_deg[0], -s.yaw_limits_deg[1], places=4)
            self.assertAlmostEqual(p.yaw_limits_deg[1], -s.yaw_limits_deg[0], places=4)

    def test_04_geometric_line_of_fire_and_optic_clearance(self) -> None:
        """Every turret satisfies strict muzzle projection, Y-symmetry & unobstructed +X optic sightline."""
        specs = ts.get_all_v7_turret_specs()
        self.assertEqual(len(specs), 16)

        for spec in specs:
            res = ts.validate_turret_geometry_and_lof(spec)
            self.assertTrue(res["valid"], f"{spec.ship_id}::{spec.name} failed LoF check: {res['errors']}")
            self.assertGreaterEqual(res["coaxial_optic_clearance_m"], ts.MIN_OPTIC_CLEARANCE_M)
            self.assertGreaterEqual(res["base_optic_clearance_m"], ts.MIN_OPTIC_CLEARANCE_M)
            self.assertGreater(res["barrel_length_m"], 1.5)
            self.assertEqual(spec.asset_forward, "+X")
            self.assertGreater(spec.pivot_m[2], 0.15)
            # Explicit muzzle forward check vs trunnion and shroud front
            smax_x = spec.shroud_bounds_guns_m[1][0]
            for muzzle in spec.muzzles_m:
                self.assertGreater(muzzle[0], spec.pivot_m[0])
                self.assertGreater(muzzle[0], smax_x)

        # Negative tests: verify validator genuinely catches optic occlusion & aft-muzzle bugs!
        sample = specs[0]
        occluded_eye = replace(sample, camera_eye_m=(-0.22, 0.0, sample.pivot_m[2]))
        occluded_res = ts.validate_turret_geometry_and_lof(occluded_eye)
        self.assertFalse(occluded_res["valid"], "Validator failed to catch occluded camera_eye_m")

        bad_muzzle = replace(sample, muzzles_m=((-0.20, -0.26, 0.0), (-0.20, 0.26, 0.0)))
        bad_muzzle_res = ts.validate_turret_geometry_and_lof(bad_muzzle)
        self.assertFalse(bad_muzzle_res["valid"], "Validator failed to catch aft muzzle behind trunnion")

    def test_05_kinematics_schema_v2_and_pbr_mi_audit(self) -> None:
        """Schema v2 report serialization, kinematics bounds, MI audit & zero-clearcoat AST audit pass."""
        validation = ts.validate_all_v7_turrets()
        self.assertTrue(validation["valid"], f"Fleet validation failed: {validation['errors']}")
        self.assertTrue(validation["mi_audit_performed"], "Expected import_modular_kits MI resolver available")
        self.assertGreaterEqual(validation["unique_materials_audited"], 25)

        required_cpp_keys = {
            "name",
            "mount",
            "up",
            "forward",
            "gunner_station",
            "asset_forward",
            "base_mesh",
            "guns_mesh",
            "pivot_m",
            "muzzles_m",
            "camera_eye_m",
            "yaw_limits_deg",
            "pitch_limits_deg",
            "slew_deg_per_s",
            "slew_rate_rad_s",
            "recoil_m",
        }
        for spec in ts.get_all_v7_turret_specs():
            row = spec.to_report_dict()
            self.assertTrue(required_cpp_keys.issubset(row.keys()))
            self.assertAlmostEqual(
                row["slew_deg_per_s"],
                round(math.degrees(spec.slew_rate_rad_s), 2),
                places=2,
            )
            self.assertTrue(row["base_mesh"].startswith(f"/Game/Art/Ships/V7/{spec.ship_title}/Turrets/SM_"))
            self.assertTrue(row["guns_mesh"].startswith(f"/Game/Art/Ships/V7/{spec.ship_title}/Turrets/SM_"))
            base_imp, guns_imp = spec.to_import_entries()
            self.assertEqual(base_imp["ue_static_mesh"], spec.base_mesh)
            self.assertEqual(guns_imp["ue_static_mesh"], spec.guns_mesh)

        # Verify non-destructive report merge helper
        dummy_report = {"ship_id": "wyvern_v7", "turrets": []}
        merged = ts.merge_turret_specs_into_report("wyvern_v7", dummy_report)
        self.assertEqual(dummy_report["turrets"], [])
        self.assertEqual(len(merged["turrets"]), 1)
        self.assertEqual(merged["turrets"][0]["name"], "dorsal_remote")

        # Static AST audit of Blender builder: enforces zero clearcoat & avoids hardcoded TY helpers
        with open(_SPLITTER_PATH, "r", encoding="utf-8") as fh:
            src = fh.read()
        tree = ast.parse(src)
        called_names: set[str] = set()
        called_attrs: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name):
                    called_names.add(node.func.id)
                elif isinstance(node.func, ast.Attribute):
                    called_attrs.add(node.func.attr)
        self.assertIn("enforce_zero_clearcoat_material", called_names)
        self.assertIn("enforce_and_audit_zero_clearcoat_objs", called_names)
        # Ensure we never call ShipKitBuilder helpers that hardcode ty_* slots across Varda/Aurelian kits
        self.assertNotIn("fastener_bolt", called_attrs)
        self.assertNotIn("hydraulic_piston", called_attrs)


if __name__ == "__main__":
    unittest.main(verbosity=2)
