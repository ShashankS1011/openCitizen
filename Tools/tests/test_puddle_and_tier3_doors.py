#!/usr/bin/env python3
"""Verification tests for Fix 1 (Pure-Shader Mirror Puddle Physics & Coverage)
and Fix 2 (AAA Tier-3 Sculpted Interior Sliding Doors — Meridian Sci-Fi + Mos Karran Cantina).

Run:
  python3 -m unittest Tools/tests/test_puddle_and_tier3_doors.py
"""

from __future__ import annotations

import ast
import json
import math
import sys
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
TOOLS_UNREAL = PROJECT / "Tools" / "unreal"
TOOLS_BLENDER = PROJECT / "Tools" / "blender"
for p in (TOOLS_UNREAL, TOOLS_BLENDER):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import tiered_materials as tm  # noqa: E402
import upgrade_master_pbr_weathering as uwp  # noqa: E402
import import_modular_kits as imk  # noqa: E402
import import_arch_interior_furniture as iaf  # noqa: E402
import export_tier3_interior_doors as t3doors  # noqa: E402


# ---------------------------------------------------------------------------
# Exact Python Mirror of TIERED_MASTER_HLSL (SM6) Noise + Full Puddle/Layer-3 Stack
# ---------------------------------------------------------------------------

def _frac(x: float) -> float:
    return x - math.floor(x)


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _saturate(x: float) -> float:
    return max(0.0, min(1.0, x))


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    t = _saturate((x - edge0) / (edge1 - edge0))
    return t * t * (3.0 - 2.0 * t)


def _hash31(px: float, py: float, pz: float) -> float:
    px, py, pz = _frac(px * 0.1031), _frac(py * 0.1031), _frac(pz * 0.1031)
    d = px * (py + 33.33) + py * (pz + 33.33) + pz * (px + 33.33)
    px += d
    py += d
    pz += d
    return _frac((px + py) * pz)


def _noise3d(px: float, py: float, pz: float) -> float:
    ix, iy, iz = math.floor(px), math.floor(py), math.floor(pz)
    fx, fy, fz = _frac(px), _frac(py), _frac(pz)
    fx = fx * fx * (3.0 - 2.0 * fx)
    fy = fy * fy * (3.0 - 2.0 * fy)
    fz = fz * fz * (3.0 - 2.0 * fz)
    n000 = _hash31(ix, iy, iz)
    n100 = _hash31(ix + 1, iy, iz)
    n010 = _hash31(ix, iy + 1, iz)
    n110 = _hash31(ix + 1, iy + 1, iz)
    n001 = _hash31(ix, iy, iz + 1)
    n101 = _hash31(ix + 1, iy, iz + 1)
    n011 = _hash31(ix, iy + 1, iz + 1)
    n111 = _hash31(ix + 1, iy + 1, iz + 1)
    return _lerp(
        _lerp(_lerp(n000, n100, fx), _lerp(n010, n110, fx), fy),
        _lerp(_lerp(n001, n101, fx), _lerp(n011, n111, fx), fy),
        fz,
    )


def _fbm3d(px: float, py: float, pz: float) -> float:
    return (
        _noise3d(px, py, pz) * 0.52
        + _noise3d(px * 2.07 + 11.3, py * 2.07 + 5.1, pz * 2.07 + 7.9) * 0.30
        + _noise3d(px * 4.31 + 3.7, py * 4.31 + 13.7, pz * 4.31 + 2.3) * 0.18
    )


def _eval_sm6_ground_pixel(
    lx: float,
    ly: float,
    *,
    seed: float,
    eff_wet: float,
    eff_scuff: float = 0.80,
    base_rough_in: float = 0.74,
    dust_amount: float = 0.12,
    moss_amount: float = 0.08,
    wealth: float = 0.86,
    base_nor_xy: tuple[float, float] = (0.28, -0.22),
) -> dict[str, float]:
    """Exact mirror of `TIERED_MASTER_HLSL` lines 296-494 on upward horizontal stone (`nLS=(0,0,1)`)."""
    offx, offy, offz = seed * 17.3, seed * 9.7, seed * 5.1
    nx, ny, nz = lx + offx, ly + offy, offz
    macro_var = _fbm3d(nx * 0.14, ny * 0.14, nz * 0.14)
    drift_noise = _fbm3d(nx * 0.65 + macro_var * 1.4, ny * 0.65 - macro_var * 1.0, nz * 0.65 + macro_var * 0.6)
    fine_noise = _noise3d(nx * 4.5 + seed * 5.3, ny * 4.5 + 1.7, nz * 4.5 + 3.1)

    wet_enable = _saturate(eff_wet * 2.5)
    puddle_thresh = _lerp(0.78, 0.50, _saturate(eff_wet))
    wx = (_noise3d(nx * 0.25 + 4.1, ny * 0.25 - 2.7, 1.3 + seed * 2.3) - 0.5) * 1.35
    wy = (_noise3d(nx * 0.25 - 6.3, ny * 0.25 + 5.9, 2.7 + seed * 1.9) - 0.5) * 1.35
    puddle_fbm = _fbm3d((nx + wx) * 0.38, (ny + wy) * 0.38, 0.35 + seed * 3.1)
    puddle_halo = _smoothstep(puddle_thresh - 0.065, puddle_thresh + 0.008, puddle_fbm) * wet_enable
    puddle_core = _smoothstep(puddle_thresh, puddle_thresh + 0.035, puddle_fbm) * wet_enable

    wet_base_rough = _lerp(base_rough_in, 0.24, puddle_halo * 0.88)
    base_rough = _lerp(wet_base_rough, 0.016, puddle_core * 0.995)

    # Normal flatten
    bnx, bny = base_nor_xy
    bnz = math.sqrt(max(1.0 - bnx * bnx - bny * bny, 1e-4))
    fnx = _lerp(bnx, 0.0, puddle_core * 0.98)
    fny = _lerp(bny, 0.0, puddle_core * 0.98)
    fnz = _lerp(bnz, 1.0, puddle_core * 0.98)
    nlen = math.sqrt(fnx * fnx + fny * fny + fnz * fnz)
    normal_z = fnz / max(nlen, 1e-6)

    # Post-puddle layers: floor scuff + moss + dust (ALL gated by 1 - puddleCore!)
    scuff_fbm = _fbm3d(nx * 0.92 + fine_noise * 0.35, ny * 0.92 - fine_noise * 0.25, nz * 0.92 + seed * 6.7)
    total_scuff = _saturate(_smoothstep(0.36, 0.68, scuff_fbm) * eff_scuff * 0.60)
    base_rough = _lerp(base_rough, _lerp(0.82, 0.95, fine_noise), _saturate(total_scuff * 0.62) * (1.0 - puddle_core))

    moss_weight = _saturate(moss_amount) * max(0.05, min(0.85, 1.15 - 0.85 * wealth))
    moss_shed = _lerp(1.0, 0.16, _smoothstep(0.72, 0.92, wealth))
    moss_mask = _smoothstep(0.34, 0.74, drift_noise) * moss_weight * moss_shed * 0.72 * (1.0 - puddle_core)
    base_rough = _lerp(base_rough, 0.78, moss_mask)

    dust_mask = _saturate(_smoothstep(0.25, 0.75, drift_noise) * _saturate(dust_amount) * 0.75) * (1.0 - puddle_core)
    base_rough = _lerp(base_rough, 0.90, dust_mask)

    return {
        "puddle_halo": puddle_halo,
        "puddle_core": puddle_core,
        "roughness": base_rough,
        "normal_z": normal_z,
    }


def _site_world_to_tile_local(
    wx: float, wy: float, tile_cx: float, tile_cy: float, tile_yaw_deg: float
) -> tuple[float, float]:
    dx, dy = wx - tile_cx, wy - tile_cy
    rad = math.radians(-tile_yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    return dx * ca - dy * sa, dx * sa + dy * ca


class TestPuddleMathAndCoverage(unittest.TestCase):
    """Fix 1: Verify pure-shader mirror puddle math, post-puddle layer gating, and 25-38% coverage."""

    def test_01_hlsl_sampler_budget_and_puddle_gating(self) -> None:
        audit = uwp.audit_material_sampler_budget()
        self.assertTrue(audit["ok"], f"Sampler/HLSL audit failed: {audit}")
        self.assertEqual(audit["sm6_unique_samplers"], 6)
        self.assertEqual(audit["sm5_unique_samplers"], 3)

        # Verify SM6 & SM5 HLSL gate dustMask, mossMask, snowMask & scuffBlend by (1 - puddleCore)
        for label, src, core_var in (
            ("SM6", tm.TIERED_MASTER_HLSL, "puddleCore"),
            ("SM5", tm.TIERED_MASTER_SM5_HLSL, "puddleCoreL"),
        ):
            self.assertEqual(src.count("{"), src.count("}"), f"Unbalanced braces in {label}")
            self.assertEqual(src.count("("), src.count(")"), f"Unbalanced parens in {label}")
            self.assertIn(f"dustAmt * 0.75) * (1.0 - {core_var})", src, f"{label} dustMask not gated by puddle core!")
            self.assertIn(f"mossShed * 0.72 * (1.0 - {core_var})", src, f"{label} mossMask not gated by puddle core!")
            self.assertIn(f"snowAmt * 1.15) * (1.0 - {core_var})", src, f"{label} snowMask not gated by puddle core!")
            self.assertIn(f"* (1.0 - {core_var});", src, f"{label} scuffBlend not gated by puddle core!")

        # Verify material_spec.json matches HLSL thresholds 1:1
        spec = json.loads((PROJECT / "Content" / "Data" / "material_spec.json").read_text(encoding="utf-8"))
        sc = spec["shader_calibration"]
        self.assertAlmostEqual(float(sc["puddle_mirror_roughness"]), 0.016, places=6)
        self.assertAlmostEqual(float(sc["puddle_thresh_dry"]), 0.78, places=6)
        self.assertAlmostEqual(float(sc["puddle_thresh_wet"]), 0.50, places=6)

    def test_02_wet_alley_tile_coverage_25_to_38_percent_and_mirror_physics(self) -> None:
        """Verifies 25-38% puddleCore > 0.9 coverage with Roughness <= 0.018 & Normal.z >= 0.98
        across 16x16 m wet alley tiles AND exact m1_neonoir_alley / m2_dockside_industrial foregrounds."""
        # Exact meridian_v2.json GW_plaza_courtyard_tile_16m placements & parity camera lines:
        alley_shots = [
            (
                "m1_neonoir_alley",
                (1900.0, -130.8),
                (1924.0, -140.6),
                (1910.0, -135.0, -22.0),
                0.82,
            ),
            (
                "m2_dockside_industrial",
                (3608.2, -469.6),
                (3634.0, -481.2),
                (3612.69, -471.75, -24.0),
                0.82,
            ),
        ]

        for shot_name, eye_xy, tgt_xy, (tile_cx, tile_cy, tile_yaw), eff_wet in alley_shots:
            dx, dy = tgt_xy[0] - eye_xy[0], tgt_xy[1] - eye_xy[1]
            dlen = math.hypot(dx, dy)
            fwd_x, fwd_y = dx / dlen, dy / dlen
            rgt_x, rgt_y = -fwd_y, fwd_x

            tile_core_fracs = []
            fg_core_fracs = []
            dry_fracs = []
            max_core_rough = 0.0
            min_core_nor_z = 1.0

            for si in range(24):
                seed = 0.02 + si * 0.04
                # 1. Full 16x16 m tile audit
                t_core = t_dry = t_n = 0
                for ix in range(24):
                    for iy in range(24):
                        lx = -8.0 + (ix + 0.5) * (16.0 / 24.0)
                        ly = -8.0 + (iy + 0.5) * (16.0 / 24.0)
                        px = _eval_sm6_ground_pixel(lx, ly, seed=seed, eff_wet=eff_wet)
                        if px["puddle_core"] > 0.9:
                            t_core += 1
                            if px["puddle_core"] >= 0.999:
                                max_core_rough = max(max_core_rough, px["roughness"])
                                min_core_nor_z = min(min_core_nor_z, px["normal_z"])
                        if px["puddle_halo"] < 0.05:
                            t_dry += 1
                        t_n += 1
                tile_core_fracs.append(t_core / t_n)
                dry_fracs.append(t_dry / t_n)

                # 2. Exact camera foreground corridor (2..14 m ahead, -3..+3 m left/right of center grate)
                f_core = f_n = 0
                for step_d in range(24):
                    dist_m = 2.0 + (step_d + 0.5) * 0.5
                    for step_s in range(12):
                        side_m = -3.0 + (step_s + 0.5) * 0.5
                        wx = eye_xy[0] + fwd_x * dist_m + rgt_x * side_m
                        wy = eye_xy[1] + fwd_y * dist_m + rgt_y * side_m
                        lx, ly = _site_world_to_tile_local(wx, wy, tile_cx, tile_cy, tile_yaw)
                        px = _eval_sm6_ground_pixel(lx, ly, seed=seed, eff_wet=eff_wet)
                        if px["puddle_core"] > 0.9:
                            f_core += 1
                        f_n += 1
                fg_core_fracs.append(f_core / f_n)

            mean_tile = sum(tile_core_fracs) / len(tile_core_fracs)
            mean_fg = sum(fg_core_fracs) / len(fg_core_fracs)
            mean_dry = sum(dry_fracs) / len(dry_fracs)

            self.assertGreaterEqual(mean_tile, 0.25, f"{shot_name} tile puddle coverage too low: {mean_tile:.3f}")
            self.assertLessEqual(mean_tile, 0.38, f"{shot_name} tile puddle coverage too high: {mean_tile:.3f}")
            self.assertGreaterEqual(mean_fg, 0.25, f"{shot_name} foreground puddle coverage too low: {mean_fg:.3f}")
            self.assertLessEqual(mean_fg, 0.38, f"{shot_name} foreground puddle coverage too high: {mean_fg:.3f}")
            self.assertGreaterEqual(min(fg_core_fracs), 0.14, f"{shot_name} had a nearly-dry foreground seed!")
            self.assertGreaterEqual(mean_dry, 0.45, f"{shot_name} dry stone contrast too low: {mean_dry:.3f}")
            self.assertLessEqual(
                max_core_rough,
                0.018,
                f"{shot_name} puddle core roughness polluted above 0.018 (got {max_core_rough:.4f})!",
            )
            self.assertGreaterEqual(
                min_core_nor_z,
                0.98,
                f"{shot_name} puddle core normal_z not flat mirror (got {min_core_nor_z:.4f})!",
            )

    def test_03_dry_biomes_stay_strictly_zero_puddles(self) -> None:
        for ix in range(16):
            for iy in range(16):
                px = _eval_sm6_ground_pixel(-7.5 + ix, -7.5 + iy, seed=0.37, eff_wet=0.0)
                self.assertEqual(px["puddle_core"], 0.0)
                self.assertEqual(px["puddle_halo"], 0.0)
                self.assertGreaterEqual(px["roughness"], 0.65)


class TestTier3InteriorDoorsAndWiring(unittest.TestCase):
    """Fix 2: Verify sculpted Tier-3 sliding door exporter, 0 unmapped slots, importer & showcase wiring."""

    def test_01_scripts_parse_cleanly(self) -> None:
        for rel in (
            "Tools/blender/export_tier3_interior_doors.py",
            "Tools/blender/render_interior_24_showcase.py",
            "Tools/unreal/import_modular_kits.py",
            "Tools/unreal/tiered_materials.py",
        ):
            src = (PROJECT / rel).read_text(encoding="utf-8")
            ast.parse(src, filename=rel)

    def test_02_door_specs_footprint_and_zero_unmapped_slots(self) -> None:
        self.assertEqual(
            set(t3doors.DOOR_SPECS.keys()),
            {"arch_door_meridian_scifi_sliding", "arch_door_kharis_cantina_sliding"},
        )
        fp = t3doors.DOOR_FOOTPRINT_M
        self.assertAlmostEqual(fp["width"], 1.60, places=4)
        self.assertAlmostEqual(fp["height"], 2.40, places=4)
        self.assertAlmostEqual(fp["depth"], 0.24, places=4)
        self.assertAlmostEqual(fp["z_min"], 0.0, places=4)
        self.assertGreaterEqual(fp["portal_clear_width"], 1.20)
        self.assertGreaterEqual(fp["portal_clear_height"], 2.10)

        unmapped: list[str] = []
        forbidden_translucent: list[str] = []
        for pid, spec in t3doors.DOOR_SPECS.items():
            self.assertTrue(spec["visual_glb"].endswith(f"{pid}.glb"))
            self.assertTrue(spec["collision_glb"].endswith(f"{pid}_c.glb"))
            self.assertGreaterEqual(len(spec["material_slots"]), 6)
            for slot in spec["material_slots"]:
                self.assertIn(slot, t3doors.DOOR_MATERIAL_SPECS, f"Missing DOOR_MATERIAL_SPECS for {slot}")
                mi = imk.resolve_material_instance_path(
                    slot, culture="arch_interior_furniture", default_mi=imk.UNMAPPED_SENTINEL
                )
                if mi == imk.UNMAPPED_SENTINEL:
                    unmapped.append(f"{pid}:{slot}")
                arch_mi = iaf.resolve_arch_furniture_mi_path(slot, part_id=pid)
                short = arch_mi.rsplit("/", 1)[-1]
                if short in iaf.FORBIDDEN_TRANSLUCENT_MI_NAMES:
                    forbidden_translucent.append(f"{pid}:{slot}->{short}")

        self.assertEqual(unmapped, [], f"Unmapped Tier-3 door material slots: {unmapped}")
        self.assertEqual(forbidden_translucent, [], f"Translucent MI on Nanite door: {forbidden_translucent}")

    def test_03_exporter_uses_geom_color0_colliders_and_render_sheet(self) -> None:
        src = (PROJECT / "Tools" / "blender" / "export_tier3_interior_doors.py").read_text(encoding="utf-8")
        for token in (
            "bake_vertex_ao_pointiness",
            'attr_name="COLOR_0"',
            "build_open_portal_frame_collider",
            "export_glb",
            "--render-sheet",
            "render_doors_beauty_sheet",
            "build_meridian_scifi_sliding_door",
            "build_kharis_cantina_sliding_door",
        ):
            self.assertIn(token, src, f"export_tier3_interior_doors.py missing {token}")

    def test_04_import_modular_kits_registers_both_doors_under_arch_interior_furniture(self) -> None:
        kit = imk._load_arch_interior_furniture_kit(include_unexported_doors=True)
        self.assertIsNotNone(kit)
        self.assertEqual(kit["ue_content_folder"], "/Game/Art/Modular/ArchInteriorFurniture")
        by_id = {p["id"]: p for p in kit["parts"]}
        for pid in ("arch_door_meridian_scifi_sliding", "arch_door_kharis_cantina_sliding"):
            self.assertIn(pid, by_id, f"Missing {pid} in ArchInteriorFurniture kit!")
            part = by_id[pid]
            self.assertTrue(part["is_portal"])
            self.assertTrue(part["is_interior"])
            self.assertEqual(part["bounds_min"], [-0.80, -0.12, 0.0])
            self.assertEqual(part["bounds_max"], [0.80, 0.12, 2.40])
            for slot in part["material_slots"]:
                mi = imk.resolve_material_instance_path(
                    slot, culture=kit["culture"], default_mi=imk.UNMAPPED_SENTINEL
                )
                self.assertNotEqual(mi, imk.UNMAPPED_SENTINEL, f"Unmapped slot {pid}:{slot}")

        # Verify manifest builder maps 100% of door slots cleanly
        km = imk.build_kit_ue_manifest(kit)
        rows_by_id = {r["Name"]: r for r in km["rows"]}
        for pid in ("arch_door_meridian_scifi_sliding", "arch_door_kharis_cantina_sliding"):
            self.assertIn(pid, rows_by_id)
            row = rows_by_id[pid]
            self.assertEqual(row["StaticMesh"], f"/Game/Art/Modular/ArchInteriorFurniture/SM_{pid}.SM_{pid}")
            self.assertGreaterEqual(len(row["MaterialSlotMappings"]), 6)

    def test_05_render_interior_24_showcase_wires_tier3_doors(self) -> None:
        src = (PROJECT / "Tools" / "blender" / "render_interior_24_showcase.py").read_text(encoding="utf-8")
        for token in (
            "arch_door_meridian_scifi_sliding.glb",
            "arch_door_kharis_cantina_sliding.glb",
            "resolve_tier3_sliding_door_glb",
            "place_tier3_sliding_door_glb",
            "door_leaf_mat=(None if has_tier3_door_glb else mats[\"door\"])",
            'elif o_kind == "door":',
        ):
            self.assertIn(token, src, f"render_interior_24_showcase.py missing door wiring token: {token}")


if __name__ == "__main__":
    unittest.main()
