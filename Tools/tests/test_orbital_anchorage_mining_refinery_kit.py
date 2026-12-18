#!/usr/bin/env python3
"""Offline Unit, Contract, Zero-Glass, 100% UE 5.8 MI Mapping & Walkable Rock-Bay Collider Tests
for `orbital_anchorage_mining_refinery_kit` (`anc4_*`)."""

from __future__ import annotations

import io
import json
import py_compile
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
for _p in (
    str(REPO_ROOT / "Tools" / "tests"),
    str(REPO_ROOT / "Tools" / "blender"),
    str(REPO_ROOT / "Tools" / "blender" / "loc_kit"),
    str(REPO_ROOT / "Tools" / "unreal"),
    str(REPO_ROOT / "Tools" / "assets"),
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import test_orbital_v4_specialty_kit as _orb4_test  # installs pure-Python bpy/bmesh/mathutils stubs!
import tier3_qa_gate as qa  # noqa: E402
import import_modular_kits as imk  # noqa: E402
import export_orbital_anchorage_mining_refinery_kit as exp_anc4  # noqa: E402
from loc_kit import orbital_anchorage_mining_refinery_kit as anc4  # noqa: E402

_BEVEL_MULT = {"mega": 4.4, "shell": 4.4, "frame": 2.4, "detail": 2.4, "smooth": 1.0, "rock": 1.0, "raw": 1.0}


def _eval_offline(spec: dict[str, Any]) -> dict[str, Any]:
    ab = anc4.AnchorageV4Builder(spec["id"])
    spec["builder"](ab)
    raw_tris = 0
    est_tris = 0.0
    used_slots: set[str] = set()
    bmin = [1e9, 1e9, 1e9]
    bmax = [-1e9, -1e9, -1e9]
    for bname, bm in ab.buckets.items():
        b_tris = 0
        for f in bm.faces:
            b_tris += max(1, len(f.verts) - 2)
            used_slots.add(anc4.ANC4_SLOTS[f.material_index])
        for v in bm.verts:
            co = v.co
            bmin[0], bmin[1], bmin[2] = min(bmin[0], co.x), min(bmin[1], co.y), min(bmin[2], co.z)
            bmax[0], bmax[1], bmax[2] = max(bmax[0], co.x), max(bmax[1], co.y), max(bmax[2], co.z)
        raw_tris += b_tris
        est_tris += b_tris * _BEVEL_MULT.get(bname, 1.0)
    for pts, mat, _uv in ab.uv_quads:
        raw_tris += 2
        est_tris += 2.0
        used_slots.add(mat)
        for p in pts:
            bmin[0], bmin[1], bmin[2] = min(bmin[0], p[0]), min(bmin[1], p[1]), min(bmin[2], p[2])
            bmax[0], bmax[1], bmax[2] = max(bmax[0], p[0]), max(bmax[1], p[1]), max(bmax[2], p[2])
    z_raw = bmin[2]
    if abs(z_raw) > 1e-6:
        ab.collider.shift_z(-z_raw)
        bmax[2] -= z_raw
        bmin[2] = 0.0
    return {
        "raw_tris": raw_tris,
        "est_blender_tris": int(round(est_tris)),
        "used_slots": sorted(used_slots),
        "size_m": [round(bmax[i] - bmin[i], 3) for i in range(3)],
        "z_min_raw": round(z_raw, 4),
        "collider_boxes": list(ab.collider.boxes),
    }


class TestOrbitalAnchorageKit(unittest.TestCase):
    metrics_by_id: dict[str, dict[str, Any]] = {}

    @classmethod
    def setUpClass(cls) -> None:
        cls.metrics_by_id = {s["id"]: _eval_offline(s) for s in anc4.ANCHORAGE_V4_CATALOG}

    def test_01_compile_and_parity(self) -> None:
        py_compile.compile(str(REPO_ROOT / "Tools/blender/loc_kit/orbital_anchorage_mining_refinery_kit.py"), doraise=True)
        py_compile.compile(str(REPO_ROOT / "Tools/blender/export_orbital_anchorage_mining_refinery_kit.py"), doraise=True)
        self.assertEqual(len(anc4.ANCHORAGE_V4_CATALOG), 6)
        self.assertEqual([s["id"] for s in anc4.ANCHORAGE_V4_CATALOG], [r[1] for r in exp_anc4.ANCHORAGE_V4_MANIFEST])

    def test_02_zero_glass_and_100pct_ue_mi_mapping(self) -> None:
        for slot in anc4.ANC4_SLOTS:
            for bad in qa.RAW_GLASS_SLOT_TOKENS:
                self.assertNotIn(bad, slot.lower())
            mi = imk.resolve_material_instance_path(slot, culture="orbital_anchorage_mining_refinery_kit", default_mi=imk.UNMAPPED_SENTINEL)
            self.assertNotEqual(mi, imk.UNMAPPED_SENTINEL, f"Unmapped slot '{slot}'!")
            self.assertNotIn(mi.rsplit("/", 1)[-1].lower(), qa.FORBIDDEN_TRANSLUCENT_MI_NAMES, f"Translucent MI on '{slot}': {mi}")

    def test_03_geometry_rock_materials_and_ground_contact(self) -> None:
        print("\n[AnchorageV4 Offline Metrics]")
        for spec in anc4.ANCHORAGE_V4_CATALOG:
            pid = spec["id"]
            m = self.metrics_by_id[pid]
            print(
                f"  {pid:42s} | raw={m['raw_tris']:6,d} | est_bev={m['est_blender_tris']:7,d} | "
                f"size={m['size_m']} | z_raw={m['z_min_raw']:+.4f} | mats={len(m['used_slots']):2d} | col={len(m['collider_boxes']):2d}"
            )
            self.assertIn("anc4_asteroid_rock", m["used_slots"], f"{pid} must include asteroid rock foundation!")
            self.assertGreaterEqual(len(m["used_slots"]), 8)
            self.assertLessEqual(abs(m["z_min_raw"]), 0.25)

    def test_04_rock_bolted_docking_bay_collider_clears_wyvern(self) -> None:
        spec = anc4.ANCHORAGE_V4_BY_ID["anc4_rock_bolted_docking_bay_64m"]
        boxes = self.metrics_by_id[spec["id"]]["collider_boxes"]
        self.assertGreaterEqual(len(boxes), 6)
        for center, size, _rot in boxes:
            self.assertFalse(
                _orb4_test._aabb_intersects(center, size, spec["clear_zone"]),
                f"Rock bay collider box center={center} size={size} blocks wyvern clear_zone!",
            )

    def test_05_dry_run_cli(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = exp_anc4.main(["--dry-run"])
        self.assertEqual(rc, 0)
        payload = json.loads(buf.getvalue())
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["total_targets"], 6)
        self.assertEqual(payload["collider_targets"], 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
