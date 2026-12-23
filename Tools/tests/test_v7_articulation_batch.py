#!/usr/bin/env python3
"""Offline Verification Suite for `Tools/blender/ships_v7/build_v7_articulation_batch.py`.

`Tools/tests/test_v7_articulation_batch.py`

Pure CPU verification (ZERO Blender / UE5 / AWS dependency) enforcing:
  1. Valid Python syntax (`py_compile`) & canonical `v7_articulation_batch_report.json` path.
  2. Clean `--dry-run --shared-doors --ships wyvern_v7,halcyon_v7` execution (6 shared doors,
     2 ships, 21 planned parts, 2 colliders, 3 turrets, ready-to-run `cloud_ue.py` command).
  3. Clean `--dry-run --all-ships` & full `--dry-run --shared-doors --all-ships` execution
     (8 ships, 76 planned parts, 12 colliders, 16 turrets, 6 shared doors).
  4. Strict zero-triangle-loss guard logic (`verify_zero_triangle_loss`) — exact pass on
     conserved counts and deterministic rejection of dropped tris, zero-tri parts, bucket-sum
     drift, missing buckets, or top-level triangle mismatch.
  5. Strict `100.0%` cockpit sightline invariant + synthetic end-to-end `--verify-reports`
     disk check (including shared doors manifest, static hull, stripped `_c.glb`, `parts/*.glb`,
     and `parts/*_c.glb`).
  6. Shared doors `< 4,000` tri budget guard and CLI ship selection rules.

Usage:
    python3 -m unittest Tools/tests/test_v7_articulation_batch.py -v
"""

from __future__ import annotations

import copy
import json
import math
import py_compile
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
BLENDER_DIR = REPO_ROOT / "Tools" / "blender"
BATCH_SCRIPT = BLENDER_DIR / "ships_v7" / "build_v7_articulation_batch.py"

if str(BLENDER_DIR) not in sys.path:
    sys.path.insert(0, str(BLENDER_DIR))

from ships_v7 import build_v7_articulation_batch as batch  # noqa: E402
from ships_v7 import build_v7_shared_doors as shared_doors  # noqa: E402
from ships_v7 import v7_articulation as v7_art  # noqa: E402


def _mat_mul_4x4(a: list[list[float]], b: list[list[float]]) -> list[list[float]]:
    return [[sum(a[r][k] * b[k][c] for k in range(4)) for c in range(4)] for r in range(4)]


def _node_local_mat(nd: dict[str, Any]) -> list[list[float]]:
    if "matrix" in nd:
        m = nd["matrix"]
        return [[float(m[c * 4 + r]) for c in range(4)] for r in range(4)]
    tx, ty, tz = (float(v) for v in nd.get("translation", (0.0, 0.0, 0.0)))
    sx, sy, sz = (float(v) for v in nd.get("scale", (1.0, 1.0, 1.0)))
    qx, qy, qz, qw = (float(v) for v in nd.get("rotation", (0.0, 0.0, 0.0, 1.0)))
    rot_t = [
        [1.0 - 2.0 * (qy * qy + qz * qz), 2.0 * (qx * qy - qz * qw), 2.0 * (qx * qz + qy * qw), tx],
        [2.0 * (qx * qy + qz * qw), 1.0 - 2.0 * (qx * qx + qz * qz), 2.0 * (qy * qz - qx * qw), ty],
        [2.0 * (qx * qz - qy * qw), 2.0 * (qy * qz + qx * qw), 1.0 - 2.0 * (qx * qx + qy * qy), tz],
        [0.0, 0.0, 0.0, 1.0],
    ]
    scale_m = [
        [sx, 0.0, 0.0, 0.0],
        [0.0, sy, 0.0, 0.0],
        [0.0, 0.0, sz, 0.0],
        [0.0, 0.0, 0.0, 1.0],
    ]
    return _mat_mul_4x4(rot_t, scale_m)


def _read_glb_ship_vertices(glb_path: Path) -> list[tuple[float, float, float]]:
    raw = glb_path.read_bytes()
    if raw[:4] != b"glTF":
        raise AssertionError(f"Invalid GLB header in {glb_path}")
    pos = 12
    j_len, _ = struct.unpack_from("<II", raw, pos)
    pos += 8
    gltf = json.loads(raw[pos : pos + j_len].decode("utf-8"))
    pos += j_len
    b_len, _ = struct.unpack_from("<II", raw, pos)
    pos += 8
    bin_buf = raw[pos : pos + b_len]

    nodes = gltf.get("nodes", [])
    parent_of: dict[int, int] = {}
    for idx, nd in enumerate(nodes):
        for ch in nd.get("children", []):
            parent_of[int(ch)] = idx

    def _world_mat(idx: int) -> list[list[float]]:
        m = _node_local_mat(nodes[idx])
        cur = idx
        while cur in parent_of:
            cur = parent_of[cur]
            m = _mat_mul_4x4(_node_local_mat(nodes[cur]), m)
        return m

    verts: list[tuple[float, float, float]] = []
    for idx, nd in enumerate(nodes):
        if "mesh" not in nd:
            continue
        m = _world_mat(idx)
        mesh = gltf["meshes"][nd["mesh"]]
        for prim in mesh.get("primitives", []):
            acc_idx = prim.get("attributes", {}).get("POSITION")
            if acc_idx is None:
                continue
            acc = gltf["accessors"][acc_idx]
            bv = gltf["bufferViews"][acc["bufferView"]]
            stride = int(bv.get("byteStride", 12))
            base = int(bv.get("byteOffset", 0)) + int(acc.get("byteOffset", 0))
            for i in range(int(acc["count"])):
                xg, yg, zg = struct.unpack_from("<fff", bin_buf, base + i * stride)
                wx = m[0][0] * xg + m[0][1] * yg + m[0][2] * zg + m[0][3]
                wy = m[1][0] * xg + m[1][1] * yg + m[1][2] * zg + m[1][3]
                wz = m[2][0] * xg + m[2][1] * yg + m[2][2] * zg + m[2][3]
                # glTF (+X fwd, +Y up, +Z stbd) -> UE ship space (+f, +r, +u)
                verts.append((wx, wz, wy))
    return verts


def _rot_axis_angle(
    v: tuple[float, float, float],
    axis: tuple[float, float, float],
    deg: float,
) -> tuple[float, float, float]:
    ax, ay, az = axis
    n = math.sqrt(ax * ax + ay * ay + az * az)
    if n <= 1.0e-6:
        raise AssertionError(f"Zero rotation axis: {axis}")
    ax, ay, az = ax / n, ay / n, az / n
    rad = math.radians(deg)
    c, s = math.cos(rad), math.sin(rad)
    vx, vy, vz = v
    dot = ax * vx + ay * vy + az * vz
    cx = ay * vz - az * vy
    cy = az * vx - ax * vz
    cz = ax * vy - ay * vx
    return (
        vx * c + cx * s + ax * dot * (1.0 - c),
        vy * c + cy * s + ay * dot * (1.0 - c),
        vz * c + cz * s + az * dot * (1.0 - c),
    )


def _make_valid_wyvern_split_report() -> dict[str, Any]:
    plan = v7_art.get_v7_articulation_plan("wyvern_v7")
    part_tris = {p.name: 10_000 + idx * 500 for idx, p in enumerate(plan["parts"])}
    parts_sum = sum(part_tris.values())
    static_tris = 820_000
    combined = static_tris + parts_sum
    return {
        "ship_id": "wyvern_v7",
        "articulation_schema_version": v7_art.ARTICULATION_SCHEMA_VERSION,
        "triangles": combined,
        "cockpit_sightline_audit": {
            "clear_pct": 100.0,
            "center_cone_clear": True,
            "pass_100pct_clear": True,
        },
        "clearcoat_audit": {"zero_clearcoat_pass": True},
        "collision_glb": {"valid_collision_mesh": True},
        "articulated_parts": [p.to_import_entry() for p in plan["parts"]],
        "parts": [p.to_report_dict(include_ue_mesh=True) for p in plan["parts"]],
        "articulation_export": {
            "static_hull_triangles": static_tris,
            "articulated_parts_triangles": parts_sum,
            "combined_triangles": combined,
            "triangle_conservation_pass": True,
            "part_triangles": part_tris,
        },
    }


def _make_valid_shared_doors_manifest() -> dict[str, Any]:
    return {
        "schema_version": 1,
        "shared_doors_ue_dir": v7_art.SHARED_DOORS_UE_DIR,
        "max_tris_budget": shared_doors.MAX_LEAF_TRIS,
        "door_count": 6,
        "all_under_budget": True,
        "doors": [
            {
                "door_id": spec["door_id"],
                "kit": spec["kit"],
                "side": spec["side"],
                "glb": spec["glb_filename"],
                "ue_static_mesh": spec["ue_static_mesh"],
                "triangles": 1850,
                "max_tris": shared_doors.MAX_LEAF_TRIS,
                "zero_clearcoat_pass": True,
            }
            for spec in shared_doors.V7_SHARED_DOOR_SPECS
        ],
    }


class TestV7ArticulationBatch(unittest.TestCase):
    def test_01_py_compile_and_default_report_path(self) -> None:
        self.assertTrue(BATCH_SCRIPT.is_file(), f"Missing batch runner: {BATCH_SCRIPT}")
        py_compile.compile(str(BATCH_SCRIPT), doraise=True)
        self.assertEqual(
            batch.DEFAULT_BATCH_REPORT_PATH,
            REPO_ROOT / "SourceAssets" / "generated" / "ships_v7" / "v7_articulation_batch_report.json",
        )

    def test_02_dry_run_shared_doors_and_wyvern_halcyon(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            out_rep = Path(tmpdir) / "v7_articulation_batch_report.json"
            proc = subprocess.run(
                [
                    sys.executable,
                    str(BATCH_SCRIPT),
                    "--dry-run",
                    "--shared-doors",
                    "--ships",
                    "wyvern_v7,halcyon_v7",
                    "--out-report",
                    str(out_rep),
                ],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(
                proc.returncode,
                0,
                f"Dry-run failed (rc={proc.returncode}):\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
            )
            self.assertTrue(out_rep.is_file(), "Batch report JSON was not written")
            data = json.loads(out_rep.read_text(encoding="utf-8"))

        self.assertTrue(data["ok"], f"Unexpected dry-run errors: {data.get('errors')}")
        self.assertEqual(data["mode"], "dry_run")
        self.assertTrue(data["include_shared_doors"])
        self.assertTrue(data["include_turrets"])
        self.assertEqual(data["total_planned_shared_doors"], 6)
        self.assertEqual(data["ships_selected"], 2)
        self.assertEqual([s["ship_id"] for s in data["ships"]], ["wyvern_v7", "halcyon_v7"])
        self.assertEqual(data["total_planned_parts"], 21)
        self.assertEqual(data["total_planned_colliders"], 2)
        self.assertEqual(data["total_planned_turrets"], 3)
        self.assertEqual(data["total_planned_turret_assemblies"], 3)
        self.assertEqual(data["total_planned_turret_glbs"], 6)
        self.assertEqual(data["warnings"], [], f"Expected zero warnings for wyvern+halcyon, got {data['warnings']}")

        cmd = data["followup_ue_import_command"]
        self.assertIn("Tools/cloud_ue.py script Tools/unreal/import_v7_articulated_ships.py", cmd)
        self.assertIn("wyvern_v7,halcyon_v7", cmd)
        self.assertIn("SourceAssets/generated/ships_v7/shared_doors", cmd)
        self.assertIn("SourceAssets/generated/ships_v7/turrets", cmd)
        self.assertIn("Content/Art/Ships/V7/SharedDoors", cmd)
        self.assertIn("Tools/cloud_ue.py script Tools/unreal/import_v7_articulated_ships.py", proc.stdout)

    def test_03_dry_run_all_ships_and_full_default(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            rep_all = Path(tmpdir) / "all_ships.json"
            proc = subprocess.run(
                [
                    sys.executable,
                    str(BATCH_SCRIPT),
                    "--dry-run",
                    "--all-ships",
                    "--out-report",
                    str(rep_all),
                ],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(
                proc.returncode,
                0,
                f"--dry-run --all-ships failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
            )
            data = json.loads(rep_all.read_text(encoding="utf-8"))

        self.assertTrue(data["ok"], f"Errors: {data.get('errors')}")
        self.assertFalse(data["include_shared_doors"])
        self.assertEqual(data["ships_selected"], 8)
        self.assertEqual(data["total_planned_parts"], 76)
        self.assertEqual(data["total_planned_colliders"], 12)
        self.assertEqual(data["total_planned_turrets"], 16)
        self.assertEqual(data["total_planned_shared_doors"], 0)
        self.assertIn("Tools/cloud_ue.py script Tools/unreal/import_v7_articulated_ships.py", data["followup_ue_import_command"])

        # Combined `--shared-doors --all-ships`
        full = batch.run_dry_run(include_shared_doors=True, specs=list(batch.V7_FLEET_SPECS), out_report_path=None)
        self.assertTrue(full["ok"])
        self.assertEqual(full["ships_selected"], 8)
        self.assertEqual(full["total_planned_parts"], 76)
        self.assertEqual(full["total_planned_colliders"], 12)
        self.assertEqual(full["total_planned_shared_doors"], 6)
        self.assertIn("--all", full["followup_ue_import_command"])

    def test_04_zero_triangle_loss_guard_logic(self) -> None:
        plan = v7_art.get_v7_articulation_plan("wyvern_v7")
        expected_names = {p.name for p in plan["parts"]}
        valid_rep = _make_valid_wyvern_split_report()

        # 1. Exact conservation passes
        ok_res = batch.verify_zero_triangle_loss("wyvern_v7", valid_rep, expected_part_names=expected_names)
        self.assertTrue(ok_res["ok"], f"Expected valid conservation to pass: {ok_res['errors']}")

        # 2. Missing articulation_export (monolithic report) fails
        bad_mono = copy.deepcopy(valid_rep)
        del bad_mono["articulation_export"]
        r = batch.verify_zero_triangle_loss("wyvern_v7", bad_mono, expected_part_names=expected_names)
        self.assertFalse(r["ok"])

        # 3. Dropped single triangle (static + parts != combined) fails
        bad_drop = copy.deepcopy(valid_rep)
        bad_drop["articulation_export"]["static_hull_triangles"] -= 1
        r = batch.verify_zero_triangle_loss("wyvern_v7", bad_drop, expected_part_names=expected_names)
        self.assertFalse(r["ok"])
        self.assertTrue(any("triangle loss" in e for e in r["errors"]))

        # 4. Part bucket sum != articulated_parts_triangles fails
        bad_sum = copy.deepcopy(valid_rep)
        bad_sum["articulation_export"]["part_triangles"]["ramp_main"] -= 42
        r = batch.verify_zero_triangle_loss("wyvern_v7", bad_sum, expected_part_names=expected_names)
        self.assertFalse(r["ok"])
        self.assertTrue(any("sum(part_triangles)" in e for e in r["errors"]))

        # 5. Zero-triangle part bucket fails
        bad_zero = copy.deepcopy(valid_rep)
        lost = bad_zero["articulation_export"]["part_triangles"]["gear_nose"]
        bad_zero["articulation_export"]["part_triangles"]["gear_nose"] = 0
        bad_zero["articulation_export"]["articulated_parts_triangles"] -= lost
        bad_zero["articulation_export"]["combined_triangles"] -= lost
        bad_zero["triangles"] -= lost
        r = batch.verify_zero_triangle_loss("wyvern_v7", bad_zero, expected_part_names=expected_names)
        self.assertFalse(r["ok"])
        self.assertTrue(any("<= 0 triangles" in e for e in r["errors"]))

        # 6. Missing expected part bucket fails
        bad_missing = copy.deepcopy(valid_rep)
        dropped_tris = bad_missing["articulation_export"]["part_triangles"].pop("gear_stbd")
        bad_missing["articulation_export"]["articulated_parts_triangles"] -= dropped_tris
        bad_missing["articulation_export"]["combined_triangles"] -= dropped_tris
        bad_missing["triangles"] -= dropped_tris
        r = batch.verify_zero_triangle_loss("wyvern_v7", bad_missing, expected_part_names=expected_names)
        self.assertFalse(r["ok"])
        self.assertTrue(any("missing articulated part buckets" in e for e in r["errors"]))

        # 7. Flag set False or top-level triangles drift fails
        bad_flag = copy.deepcopy(valid_rep)
        bad_flag["articulation_export"]["triangle_conservation_pass"] = False
        self.assertFalse(batch.verify_zero_triangle_loss("wyvern_v7", bad_flag)["ok"])

        bad_top = copy.deepcopy(valid_rep)
        bad_top["triangles"] += 10
        r = batch.verify_zero_triangle_loss("wyvern_v7", bad_top, expected_part_names=expected_names)
        self.assertFalse(r["ok"])
        self.assertTrue(any("top-level triangles" in e for e in r["errors"]))

    def test_05_sightline_100pct_and_verify_reports_synthetic_disk(self) -> None:
        valid_rep = _make_valid_wyvern_split_report()
        self.assertTrue(batch.verify_cockpit_sightline_100pct("wyvern_v7", valid_rep)["ok"])

        # Sightline drop below 100.0% must fail strictly
        bad_sight = copy.deepcopy(valid_rep)
        bad_sight["cockpit_sightline_audit"]["clear_pct"] = 99.4
        self.assertFalse(batch.verify_cockpit_sightline_100pct("wyvern_v7", bad_sight)["ok"])

        bad_center = copy.deepcopy(valid_rep)
        bad_center["cockpit_sightline_audit"]["center_cone_clear"] = False
        self.assertFalse(batch.verify_cockpit_sightline_100pct("wyvern_v7", bad_center)["ok"])

        # Full synthetic post-build verification via run_verify_reports()
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            doors_dir = root / "shared_doors"
            doors_dir.mkdir(parents=True)
            mf = _make_valid_shared_doors_manifest()
            (doors_dir / "shared_doors_manifest.json").write_text(json.dumps(mf), encoding="utf-8")
            for spec in shared_doors.V7_SHARED_DOOR_SPECS:
                (doors_dir / spec["glb_filename"]).write_bytes(b"glTF" + b"\x00" * 2048)

            ship_dir = root / "wyvern_v7"
            (ship_dir / "parts").mkdir(parents=True)
            (ship_dir / "wyvern_v7_report.json").write_text(json.dumps(valid_rep), encoding="utf-8")
            (ship_dir / "wyvern_v7.glb").write_bytes(b"glTF" + b"\x00" * 60_000)
            (ship_dir / "wyvern_v7_c.glb").write_bytes(b"glTF" + b"\x00" * 4_000)
            plan = v7_art.get_v7_articulation_plan("wyvern_v7")
            for p in plan["parts"]:
                (ship_dir / p.glb_relpath).write_bytes(b"glTF" + b"\x00" * 1024)
                if p.collider_glb:
                    (ship_dir / p.collider_glb).write_bytes(b"glTF" + b"\x00" * 1024)

            wyv_spec = [batch.V7_SPECS_BY_ID["wyvern_v7"]]
            res_ok = batch.run_verify_reports(
                include_shared_doors=True,
                specs=wyv_spec,
                shared_doors_dir=doors_dir,
                ships_root=root,
                check_files_on_disk=True,
            )
            self.assertTrue(res_ok["ok"], f"Synthetic verify_reports failed: {res_ok['errors']}")
            self.assertEqual(res_ok["ships_passed"], 1)
            self.assertEqual(res_ok["shared_doors"]["glbs_verified"], 6)
            self.assertEqual(res_ok["ships"][0]["parts_glbs_verified"], 12)
            self.assertEqual(res_ok["ships"][0]["collider_glbs_verified"], 1)

            # Removing paired walkable ramp collider must cause verify_reports to fail
            (ship_dir / "parts" / "wyvern_v7_ramp_main_c.glb").unlink()
            res_missing_col = batch.run_verify_reports(
                include_shared_doors=True,
                specs=wyv_spec,
                shared_doors_dir=doors_dir,
                ships_root=root,
                check_files_on_disk=True,
            )
            self.assertFalse(res_missing_col["ok"])
            self.assertTrue(any("wyvern_v7_ramp_main_c.glb" in e for e in res_missing_col["errors"]))

    def test_06_shared_doors_budget_and_selection_rules(self) -> None:
        mf = _make_valid_shared_doors_manifest()
        self.assertTrue(batch.verify_shared_doors_export(mf, check_files_on_disk=False)["ok"])

        over_budget = copy.deepcopy(mf)
        over_budget["doors"][0]["triangles"] = shared_doors.MAX_LEAF_TRIS + 500
        self.assertFalse(batch.verify_shared_doors_export(over_budget, check_files_on_disk=False)["ok"])

        bad_cc = copy.deepcopy(mf)
        bad_cc["doors"][0]["zero_clearcoat_pass"] = False
        self.assertFalse(batch.verify_shared_doors_export(bad_cc, check_files_on_disk=False)["ok"])

        # CLI selection resolution
        do_doors, specs = batch.resolve_ship_selection(ships_arg=None, all_ships=False, shared_doors=False)
        self.assertTrue(do_doors)
        self.assertEqual(len(specs), 8)

        do_doors, specs = batch.resolve_ship_selection(ships_arg=None, all_ships=False, shared_doors=True)
        self.assertTrue(do_doors)
        self.assertEqual(specs, [])

        do_doors, specs = batch.resolve_ship_selection(ships_arg=["wyvern"], all_ships=False, shared_doors=False)
        self.assertFalse(do_doors)
        self.assertEqual([s["ship_id"] for s in specs], ["wyvern_v7"])

        with self.assertRaises(ValueError):
            batch.resolve_ship_selection(ships_arg=["nonexistent_ship"], all_ships=False, shared_doors=False)

    def test_07_non_destructive_hull_static_glass_turret_wiring_and_clip_guards(self) -> None:
        # 1. Verify zero-triangle-loss with separated static hull + hull glass overlay + articulated parts
        plan = v7_art.get_v7_articulation_plan("wyvern_v7")
        rep = _make_valid_wyvern_split_report()
        rep["turrets"] = [t.to_report_dict(include_split_meshes=True) for t in plan["turrets"]]
        glass_tris = 1_240
        rep["articulation_export"]["static_hull_glb"] = "wyvern_v7_hull_static.glb"
        rep["articulation_export"]["hull_glass_glb"] = "wyvern_v7_glass.glb"
        rep["articulation_export"]["hull_glass_triangles"] = glass_tris
        rep["articulation_export"]["combined_triangles"] += glass_tris
        rep["triangles"] += glass_tris

        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            ship_dir = root / "wyvern_v7"
            (ship_dir / "parts").mkdir(parents=True)
            (ship_dir / "wyvern_v7_report.json").write_text(json.dumps(rep), encoding="utf-8")
            (ship_dir / "wyvern_v7_hull_static.glb").write_bytes(b"glTF" + b"\x00" * 60_000)
            (ship_dir / "wyvern_v7_glass.glb").write_bytes(b"glTF" + b"\x00" * 2_048)
            (ship_dir / "wyvern_v7_c.glb").write_bytes(b"glTF" + b"\x00" * 4_000)
            for p in plan["parts"]:
                (ship_dir / p.glb_relpath).write_bytes(b"glTF" + b"\x00" * 1024)
                if p.collider_glb:
                    (ship_dir / p.collider_glb).write_bytes(b"glTF" + b"\x00" * 1024)

            turrets_dir = root / "turrets"
            wyv_t = batch.turrets_mod.get_unique_turret_mesh_assemblies("wyvern_v7")
            for asm in wyv_t:
                for rel in (asm["base_glb_rel"], asm["guns_glb_rel"]):
                    p_out = turrets_dir / rel
                    p_out.parent.mkdir(parents=True, exist_ok=True)
                    p_out.write_bytes(b"glTF" + b"\x00" * 2048)
            tmf = {
                "schema_version": 2,
                "assemblies": [
                    {
                        "mesh_group": asm["mesh_group"],
                        "base_glb_rel": asm["base_glb_rel"],
                        "guns_glb_rel": asm["guns_glb_rel"],
                        "base_tris": 4200,
                        "guns_tris": 3800,
                        "zero_clearcoat_pass": True,
                    }
                    for asm in wyv_t
                ],
            }
            (turrets_dir / "turrets_manifest.json").write_text(json.dumps(tmf), encoding="utf-8")

            res = batch.run_verify_reports(
                include_shared_doors=False,
                include_turrets=True,
                specs=[batch.V7_SPECS_BY_ID["wyvern_v7"]],
                turrets_dir=turrets_dir,
                ships_root=root,
                check_files_on_disk=True,
            )
            self.assertTrue(res["ok"], f"Split hull_static + glass + turrets verify failed: {res['errors']}")
            self.assertEqual(res["turrets"]["glbs_verified"], 2)
            self.assertEqual(res["ships"][0]["hull_glass_triangles"], glass_tris)

        # 2. Static turret clip guard & non-destructive hull_static export checks in wyvern & halcyon builders
        wyv_src = (BLENDER_DIR / "ships_v7" / "build_wyvern_v7.py").read_text(encoding="utf-8")
        hal_src = (BLENDER_DIR / "ships_v7" / "build_halcyon_v7.py").read_text(encoding="utf-8")
        self.assertIn('split_parts and spec["part_id"] == "tyv7_wyv_flush_turret_barbette"', wyv_src)
        self.assertIn("wyvern_v7_hull_static.glb", wyv_src)
        self.assertIn('split_parts and spec["part_id"] == "tyv7_hal_sunken_corvette_barbette"', hal_src)
        self.assertIn("if not split_parts:", hal_src)
        self.assertIn("halcyon_v7_hull_static.glb", hal_src)

    def test_08_stowed_ramp_kinematics_and_hull_roof_envelope_gate(self) -> None:
        """Verifies stowed boarding ramps seal flush inside aft openings with zero roof/belly protrusion."""
        ramp_roof_limits_m: dict[str, tuple[str, float]] = {
            "wyvern_v7": ("ramp_main", 2.75),
            "nightjar_v7": ("ventral_drop_ramp", 3.10),
            "halcyon_v7": ("stern_ramp", 4.00),
            "sovereign_v7": ("ramp_salvage", 6.00),
            "foundry_v7": ("aft_cargo_ramp", 4.50),
        }

        for ship_id, (part_name, max_roof_u_m) in ramp_roof_limits_m.items():
            plan = v7_art.get_v7_articulation_plan(ship_id)
            plan_parts = {p.name: p.to_report_dict(include_ue_mesh=True) for p in plan["parts"]}
            self.assertIn(part_name, plan_parts, f"{ship_id} plan missing ramp part {part_name}")
            plan_ramp = plan_parts[part_name]

            content_report_path = REPO_ROOT / "Content" / "Ships" / "V7" / f"{ship_id}_report.json"
            self.assertTrue(content_report_path.is_file(), f"Missing runtime report: {content_report_path}")
            content_doc = json.loads(content_report_path.read_text(encoding="utf-8"))
            content_ramps = [p for p in content_doc.get("parts", []) if p.get("name") == part_name]
            self.assertEqual(len(content_ramps), 1, f"{content_report_path} missing ramp {part_name}")
            rep_ramp = content_ramps[0]

            # 1. Exact plan <-> Content report parity for deg & stow_scale
            plan_turn = plan_ramp["turns"][0]
            rep_turn = rep_ramp["turns"][0]
            self.assertAlmostEqual(float(rep_turn["deg"]), float(plan_turn["deg"]), places=4)
            self.assertEqual(rep_ramp.get("stow_scale"), plan_ramp.get("stow_scale"))

            stow_scale = plan_ramp.get("stow_scale")
            self.assertIsInstance(stow_scale, list, f"{ship_id}.{part_name} missing stow_scale")
            self.assertEqual(len(stow_scale), 3, f"{ship_id}.{part_name} stow_scale must be 3-vector")
            for comp in stow_scale:
                self.assertGreater(float(comp), 0.05, f"{ship_id}.{part_name} stow_scale out of bounds: {stow_scale}")
                self.assertLessEqual(float(comp), 1.0, f"{ship_id}.{part_name} stow_scale > 1.0: {stow_scale}")
            self.assertAlmostEqual(
                float(stow_scale[1]),
                1.0,
                places=6,
                msg=f"{ship_id}.{part_name} stow_scale[1] must be 1.0 to preserve exact ramp width",
            )

            # Also verify SourceAssets report stays synced when present on disk
            src_report_path = REPO_ROOT / "SourceAssets" / "generated" / "ships_v7" / ship_id / f"{ship_id}_report.json"
            if src_report_path.is_file():
                src_doc = json.loads(src_report_path.read_text(encoding="utf-8"))
                src_ramps = [p for p in src_doc.get("parts", []) if p.get("name") == part_name]
                self.assertEqual(len(src_ramps), 1)
                self.assertAlmostEqual(float(src_ramps[0]["turns"][0]["deg"]), float(plan_turn["deg"]), places=4)
                self.assertEqual(src_ramps[0].get("stow_scale"), stow_scale)

            # 2. Geometric stowed-vertex check against real ramp GLB when present on disk
            glb_rel = str(plan_ramp.get("glb", f"parts/{ship_id}_{part_name}.glb"))
            ramp_glb = REPO_ROOT / "SourceAssets" / "generated" / "ships_v7" / ship_id / glb_rel
            if ramp_glb.is_file():
                verts = _read_glb_ship_vertices(ramp_glb)
                self.assertGreater(len(verts), 0, f"{ramp_glb} contained zero vertices")

                piv = tuple(float(v) for v in plan_turn["pivot"])
                axis = tuple(float(v) for v in plan_turn["axis"])
                deg = float(plan_turn["deg"])
                sc = tuple(float(v) for v in stow_scale)
                slide = tuple(float(v) for v in plan_ramp.get("slide", (0.0, 0.0, 0.0)))

                # Exact ASpaceShip::PartPoses transform at Amount = 1.0 (stowed):
                # scale anchored at turns[0].pivot before turning, then turn around pivot, then slide.
                stowed_f: list[float] = []
                stowed_u: list[float] = []
                for vx, vy, vz in verts:
                    scaled = ((vx - piv[0]) * sc[0], (vy - piv[1]) * sc[1], (vz - piv[2]) * sc[2])
                    rx, ry, rz = _rot_axis_angle(scaled, axis, deg)
                    stowed_f.append(piv[0] + rx + slide[0])
                    stowed_u.append(piv[2] + rz + slide[2])

                f_min, f_max = min(stowed_f), max(stowed_f)
                u_min, u_max = min(stowed_u), max(stowed_u)
                f_thickness = f_max - f_min
                hinge_f = piv[0]

                self.assertGreaterEqual(
                    u_min,
                    -0.25,
                    f"{ship_id}.{part_name} stowed belly protrusion: u_min={u_min:.3f}m < -0.25m",
                )
                self.assertLessEqual(
                    u_max,
                    max_roof_u_m,
                    f"{ship_id}.{part_name} stowed roof protrusion: u_max={u_max:.3f}m > {max_roof_u_m:.2f}m",
                )
                self.assertLessEqual(
                    f_thickness,
                    0.45,
                    f"{ship_id}.{part_name} stowed slab not flush vertical: f_thickness={f_thickness:.3f}m > 0.45m",
                )
                self.assertLessEqual(
                    max(abs(f_min - hinge_f), abs(f_max - hinge_f)),
                    0.45,
                    f"{ship_id}.{part_name} stowed slab drifts from hinge_f={hinge_f:.2f}: f=[{f_min:.2f},{f_max:.2f}]",
                )

    def test_09_shrike_flight_service_hatch_and_canopy_seal_gate(self) -> None:
        """Verifies SpaceShipParts.cpp seals shrike_v7 service hatch (0.0) & canopy (1.0) in flight and hatch closes flush."""
        parts_cpp_path = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceShipParts.cpp"
        self.assertTrue(parts_cpp_path.is_file(), f"Missing {parts_cpp_path}")
        parts_cpp = parts_cpp_path.read_text(encoding="utf-8")

        # 1. Verify PlaceInFlight() snaps "service" -> 0.0 and "canopy" -> 1.0 before SnapParts(...)
        pif_start = parts_cpp.find("void ASpaceShip::PlaceInFlight(")
        self.assertNotEqual(pif_start, -1, "PlaceInFlight definition not found in SpaceShipParts.cpp")
        pif_end = parts_cpp.find("\n}", pif_start)
        pif_body = parts_cpp[pif_start:pif_end]
        self.assertIn('DriveNow.Add(TEXT("service"), 0.0);', pif_body)
        self.assertIn('DriveWant.Add(TEXT("service"), 0.0);', pif_body)
        self.assertIn('DriveNow.Add(TEXT("canopy"), 1.0);', pif_body)
        self.assertIn('DriveWant.Add(TEXT("canopy"), 1.0);', pif_body)
        self.assertLess(
            pif_body.find('DriveNow.Add(TEXT("service"), 0.0);'),
            pif_body.find("SnapParts("),
            "PlaceInFlight must set service drive before calling SnapParts()",
        )

        # 2. Verify TickParts() airborne safety assist auto-closes service & canopy on liftoff
        tp_start = parts_cpp.find("void ASpaceShip::TickParts(")
        self.assertNotEqual(tp_start, -1, "TickParts definition not found in SpaceShipParts.cpp")
        tp_end = parts_cpp.find("\n}", tp_start)
        tp_body = parts_cpp[tp_start:tp_end]
        self.assertIn('SetDrive(TEXT("service"), 0.0);', tp_body)
        self.assertIn('SetDrive(TEXT("canopy"), 1.0);', tp_body)

        # 3. Verify shrike_v7 service_hatch_port GLB closes flush (u_max <= 1.30 m) at Amount = 1.0 (Drive = 0.0)
        shrike_rep_path = REPO_ROOT / "Content" / "Ships" / "V7" / "shrike_v7_report.json"
        self.assertTrue(shrike_rep_path.is_file(), f"Missing {shrike_rep_path}")
        shrike_doc = json.loads(shrike_rep_path.read_text(encoding="utf-8"))
        parts_by_name = {p["name"]: p for p in shrike_doc.get("parts", []) if isinstance(p, dict) and "name" in p}
        self.assertIn("service_hatch_port", parts_by_name)
        self.assertIn("canopy_glass", parts_by_name)
        hatch = parts_by_name["service_hatch_port"]
        self.assertEqual(hatch.get("drive"), "service")
        self.assertEqual(parts_by_name["canopy_glass"].get("drive"), "canopy")

        # (The report's hinge belongs to the rebuilt ship: SpaceShrike.h shows its lid.)
        hatch_glb = REPO_ROOT / "SourceAssets" / "generated" / "ships_v7" / "shrike_refit" / "shrike_service_hatch_port.glb"
        if hatch_glb.is_file():
            verts = _read_glb_ship_vertices(hatch_glb)
            self.assertGreater(len(verts), 0)
            turn = hatch["turns"][0]
            piv = tuple(float(v) for v in turn["pivot"])
            axis = tuple(float(v) for v in turn["axis"])
            deg = float(turn["deg"])
            stowed_u: list[float] = []
            for vx, vy, vz in verts:
                _, _, rz = _rot_axis_angle((vx - piv[0], vy - piv[1], vz - piv[2]), axis, deg)
                stowed_u.append(piv[2] + rz)
            u_min, u_max = min(stowed_u), max(stowed_u)
            self.assertGreaterEqual(u_min, 0.66, f"shrike_v7 service_hatch_port closed u_min={u_min:.3f}m < 0.66m")
            self.assertLessEqual(u_max, 1.24, f"shrike_v7 service_hatch_port closed u_max={u_max:.3f}m > 1.24m")


if __name__ == "__main__":
    unittest.main()
