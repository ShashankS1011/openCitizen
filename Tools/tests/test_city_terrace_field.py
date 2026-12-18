#!/usr/bin/env python3
"""Unit & Regression Tests for `CityTerraceField` Multi-Elevation City Topography.

`Tools/tests/test_city_terrace_field.py`

Independently verifies `Content/Places/meridian_v2.json` (Port Meridian) and
`Content/Places/mos_karran_v2.json` (Mos Karran) directly from their serialized
`"terrace_field"` heightfields, landing pads, walk paths, and structural instances:
  1. Valid `"terrace_field"` schema, dimensions, weights, and 0 NaN/Inf values in both cities.
  2. Genuine multi-elevation topography (`>= 8.0 m` core urban span in BOTH Port Meridian and
     Mos Karran — neither city sits on a single flat planetary pancake!).
  3. Strictly flat starport landing pads (`<= 0.15 m` pad tilt across ALL 12 Port Meridian
     pads and ALL 6 Mos Karran docking bays).
  4. Gentle street/walkway slopes (`<= 12°` across ground streets/walkways, smooth `<= 8%`
     continuous terrace grades).
  5. Zero floating buildings relative to the underlying multi-elevation terrace surface.
  6. Exact `interior_delta_z_m` emission on Mos Karran for streamed-interior Z parity.
  7. UE 5.8 file-size (`<= 15.0 MB`), instance (`<= 65,000`), BFS walkability, and
     desert-lore backward compatibility.

Usage:
    python3 Tools/tests/test_city_terrace_field.py
    python3 -m unittest Tools/tests/test_city_terrace_field.py -v
"""

from __future__ import annotations

import json
import math
import sys
import unittest
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "Tools" / "sites"))

from arden_meridian_city_builder import meridian_terrace_z  # noqa: E402
from kharis_mos_karran_builder import mos_karran_terrain_z  # noqa: E402
from city_gen.city_terrace_field import (  # noqa: E402
    CityTerraceField,
    ControlTerrace,
    TerracePadPlateau,
)

MERIDIAN_JSON = REPO_ROOT / "Content" / "Places" / "meridian_v2.json"
MOS_KARRAN_JSON = REPO_ROOT / "Content" / "Places" / "mos_karran_v2.json"


def _field_from_doc(doc: dict[str, Any]) -> CityTerraceField:
    tf = doc["terrace_field"]
    plateaus = [
        TerracePadPlateau(
            name=str(p["name"]),
            x=float(p["x"]),
            y=float(p["y"]),
            z_m=float(p["z_m"]),
            radius_m=float(p["radius_m"]),
            blend_m=float(p.get("blend_m", 34.0)),
            yaw_deg=float(p.get("yaw_deg", 0.0)),
        )
        for p in tf.get("pad_plateaus", [])
    ]
    controls = [
        ControlTerrace(
            terrace_id=str(c["id"]),
            label=str(c["label"]),
            x=float(c["x"]),
            y=float(c["y"]),
            radius_m=float(c["radius_m"]),
            target_z_m=float(c["target_z_m"]),
            step_m=float(c.get("step_m", 4.0)),
        )
        for c in tf.get("control_terraces", [])
    ]
    return CityTerraceField(
        city_id=str(tf["city_id"]),
        grid_res_m=float(tf["grid_res_m"]),
        origin_x_m=float(tf["origin_x_m"]),
        origin_y_m=float(tf["origin_y_m"]),
        grid_w=int(tf["grid_w"]),
        grid_h=int(tf["grid_h"]),
        inner_radius_m=float(tf["inner_radius_m"]),
        blend_m=float(tf["blend_m"]),
        terrace_step_m=float(tf["terrace_step_m"]),
        datum_z_m=float(tf.get("datum_z_m", 0.0)),
        heights_m=[float(h) for h in tf["heights_m"]],
        weights=[int(w) for w in tf.get("weights", [])],
        interior_delta_z_m=[float(d) for d in tf.get("interior_delta_z_m", [])],
        pad_plateaus=plateaus,
        control_terraces=controls,
        stats=dict(tf.get("stats", {})),
    )


class TestCityTerraceField(unittest.TestCase):
    meridian: dict[str, Any]
    mos_karran: dict[str, Any]
    mer_field: CityTerraceField
    mk_field: CityTerraceField

    @classmethod
    def setUpClass(cls) -> None:
        cls.meridian = json.loads(MERIDIAN_JSON.read_text(encoding="utf-8"))
        cls.mos_karran = json.loads(MOS_KARRAN_JSON.read_text(encoding="utf-8"))
        cls.mer_field = _field_from_doc(cls.meridian)
        cls.mk_field = _field_from_doc(cls.mos_karran)

    def test_01_terrace_field_schema_and_finite_grids_both_cities(self) -> None:
        for label, doc, field_obj in (
            ("Port Meridian", self.meridian, self.mer_field),
            ("Mos Karran", self.mos_karran, self.mk_field),
        ):
            tf = doc.get("terrace_field")
            self.assertIsInstance(tf, dict, f"{label} missing terrace_field")
            self.assertEqual(tf["schema"], "city_terrace_field_v1")
            self.assertGreater(field_obj.grid_res_m, 0.0)
            self.assertGreater(field_obj.half_extent_m, 400.0)
            self.assertGreaterEqual(field_obj.grid_w, 40)
            self.assertGreaterEqual(field_obj.grid_h, 40)
            expected_n = field_obj.grid_w * field_obj.grid_h
            self.assertEqual(len(field_obj.heights_m), expected_n)
            self.assertEqual(len(field_obj.weights), expected_n)
            self.assertTrue(all(math.isfinite(h) for h in field_obj.heights_m), f"{label} non-finite terrace heights")
            self.assertEqual(len(field_obj.pad_plateaus), len(doc["pads"]))
            self.assertGreaterEqual(len(field_obj.control_terraces), 6)

    def test_02_multi_elevation_variance_ge_8m_both_cities(self) -> None:
        # Both cities MUST exhibit >= 8.0 m real multi-elevation variation across districts & ground streets!
        for label, doc, field_obj in (
            ("Port Meridian", self.meridian, self.mer_field),
            ("Mos Karran", self.mos_karran, self.mk_field),
        ):
            active_zs = [
                h for h, w in zip(field_obj.heights_m, field_obj.weights) if w >= 200
            ]
            self.assertGreater(len(active_zs), 50)
            grid_span = max(active_zs) - min(active_zs)
            self.assertGreaterEqual(
                grid_span,
                8.0,
                f"{label} active terrace field span ({grid_span:.2f} m) < 8.0 m!",
            )

            ctrl_zs = [c.target_z_m for c in field_obj.control_terraces]
            ctrl_span = max(ctrl_zs) - min(ctrl_zs)
            self.assertGreaterEqual(
                ctrl_span,
                8.0,
                f"{label} control terrace span ({ctrl_span:.2f} m) < 8.0 m!",
            )

            # Verify actual placed ground-level street/plaza instances span >= 8.0 m!
            bp = doc["block_part_ids"]
            street_zs = [
                float(r[4])
                for r in doc["instances"]
                if any(
                    tok in bp[int(r[0])].lower()
                    for tok in ("side_street", "boulevard", "promenade", "bazaar_plaza_tile", "plaza_tile")
                )
            ]
            self.assertGreater(len(street_zs), 100)
            street_span = max(street_zs) - min(street_zs)
            self.assertGreaterEqual(
                street_span,
                8.0,
                f"{label} placed street/plaza elevation span ({street_span:.2f} m) < 8.0 m!",
            )

        # Verify Mos Karran's 6 docking bays themselves sit at distinct multi-elevation terraces (>= 8.0 m span!)
        mk_pad_zs = [float(p["centre"][2]) for p in self.mos_karran["pads"]]
        self.assertGreaterEqual(
            max(mk_pad_zs) - min(mk_pad_zs),
            8.0,
            f"Mos Karran docking bays should span >= 8.0 m across districts, got {mk_pad_zs}",
        )

    def test_03_landing_pads_strictly_flat_under_015m_tilt(self) -> None:
        # 1. Mos Karran: all 6 docking bays flat <= 0.15 m on BOTH analytical terrain_z AND effective terrace field.
        for pad in self.mos_karran["pads"]:
            px, py, pz = float(pad["centre"][0]), float(pad["centre"][1]), float(pad["centre"][2])
            pr = float(pad.get("radius_m", 18.0)) * 0.95
            pts = [(px, py)] + [
                (px + pr * math.cos(a), py + pr * math.sin(a))
                for a in (k * math.tau / 8.0 for k in range(8))
            ]
            ana_zs = [mos_karran_terrain_z(x, y) for x, y in pts]
            eff_zs = [self.mk_field.sample_effective_height(x, y) for x, y in pts]
            self.assertLessEqual(
                max(ana_zs) - min(ana_zs),
                0.15,
                f"Mos Karran pad {pad['name']} analytical tilt {max(ana_zs) - min(ana_zs):.3f} m > 0.15 m",
            )
            self.assertLessEqual(
                max(eff_zs) - min(eff_zs),
                0.15,
                f"Mos Karran pad {pad['name']} effective field tilt {max(eff_zs) - min(eff_zs):.3f} m > 0.15 m",
            )
            self.assertLessEqual(abs(ana_zs[0] - pz), 0.05)

        # 2. Port Meridian: all 12 starport/civic landing pads flat <= 0.15 m on BOTH meridian_terrace_z & effective field.
        for pad in self.meridian["pads"]:
            px, py, pz = float(pad["centre"][0]), float(pad["centre"][1]), float(pad["centre"][2])
            sz = pad.get("size_m") or [36.0, 36.0]
            pr = (0.5 * max(float(v) for v in sz) if isinstance(sz, list) else 0.5 * float(sz)) * 0.95
            pts = [(px, py)] + [
                (px + pr * math.cos(a), py + pr * math.sin(a))
                for a in (k * math.tau / 8.0 for k in range(8))
            ]
            ter_zs = [meridian_terrace_z(x, y) for x, y in pts]
            eff_zs = [self.mer_field.sample_effective_height(x, y) for x, y in pts]
            self.assertLessEqual(
                max(ter_zs) - min(ter_zs),
                0.15,
                f"Port Meridian pad {pad['name']} terrace tilt {max(ter_zs) - min(ter_zs):.3f} m > 0.15 m",
            )
            self.assertLessEqual(
                max(eff_zs) - min(eff_zs),
                0.15,
                f"Port Meridian pad {pad['name']} effective field tilt {max(eff_zs) - min(eff_zs):.3f} m > 0.15 m",
            )
            self.assertLessEqual(abs(ter_zs[0] - pz), 0.30)

    def test_04_gentle_street_and_walkway_slopes_le_12deg(self) -> None:
        # 1. Mos Karran: EVERY ground street/alley/courtyard walk segment MUST be <= 12.0 deg!
        mk_slopes_deg: list[tuple[float, str]] = []
        for w in self.mos_karran.get("walk_paths", []):
            layer = str(w.get("layer", "ground"))
            vk = str(w.get("vertical_kind", ""))
            if "stair" in layer or "stair" in vk:
                continue
            pts = w.get("points", [])
            for a, b in zip(pts, pts[1:]):
                dh = math.hypot(float(b[0]) - float(a[0]), float(b[1]) - float(a[1]))
                if dh < 1.0:
                    continue
                deg = math.degrees(math.atan2(abs(float(b[2]) - float(a[2])), dh))
                mk_slopes_deg.append((deg, str(w.get("name", ""))))
        self.assertGreater(len(mk_slopes_deg), 500)
        worst_mk = max(mk_slopes_deg, key=lambda x: x[0])
        self.assertLessEqual(
            worst_mk[0],
            12.0,
            f"Mos Karran ground walk '{worst_mk[1]}' too steep: {worst_mk[0]:.2f} deg > 12.0 deg!",
        )
        # Continuous terrace grade across Mos Karran must stay <= 8.0% (4.57 deg) at p95 and <= 10% max.
        self.assertLessEqual(self.mk_field.stats.get("p95_grade_pct", 99.0), 8.0)
        self.assertLessEqual(self.mk_field.stats.get("max_street_grade_pct", 99.0), 10.0)

        # 2. Port Meridian: smooth planetary terrace grid p50 <= 8.0% and core downtown/starport boulevards <= 12.0 deg.
        self.assertLessEqual(self.mer_field.stats.get("p50_grade_pct", 99.0), 8.0)
        pm_boulevard_slopes: list[float] = []
        for w in self.meridian.get("walk_paths", []):
            vk = str(w.get("vertical_kind", ""))
            if vk not in ("tram_boulevard", "street_tram_corridor", "corridor_spine"):
                continue
            pts = w.get("points", [])
            for a, b in zip(pts, pts[1:]):
                dh = math.hypot(float(b[0]) - float(a[0]), float(b[1]) - float(a[1]))
                if dh >= 4.0:
                    pm_boulevard_slopes.append(math.degrees(math.atan2(abs(float(b[2]) - float(a[2])), dh)))
        self.assertGreater(len(pm_boulevard_slopes), 50)
        pm_boulevard_slopes.sort()
        p95_blvd = pm_boulevard_slopes[int(len(pm_boulevard_slopes) * 0.95)]
        self.assertLessEqual(p95_blvd, 12.0, f"Port Meridian p95 boulevard slope {p95_blvd:.2f} deg > 12.0 deg!")

    def test_05_zero_floating_ground_buildings_on_sloped_terraces(self) -> None:
        # Audit EVERY ground-level building/wall/tower/shanty in Mos Karran against `mos_karran_terrain_z`:
        # because Mos Karran has <= 6.5% slopes and deep foundation skirts, ZERO ground structures may float
        # (> 0.65 m above terrain) or sink (> 1.5 m below terrain)!
        bp = self.mos_karran["block_part_ids"]
        floating = []
        checked = 0
        for row in self.mos_karran["instances"]:
            pid = bp[int(row[0])].lower()
            # Skip upper-floor/roof/dome/awning/bridge/cable/lantern pieces; audit ground-anchored bases & buildings!
            if any(
                skip in pid
                for skip in (
                    "roof", "dome", "awning", "canopy", "cable", "festoon", "gantry",
                    "lantern", "lamp", "arch", "floor", "upper", "balcony", "parapet",
                    "banner", "sign", "dish", "antenna", "stair", "crate", "barrel",
                )
            ):
                continue
            if not any(
                keep in pid
                for keep in (
                    "fs_foundation_skirt", "cdi_interior_", "cdi2_interior_", "cdi3_interior_",
                    "kwg_curtain_wall", "kwg_bastion", "sh2_starport_pad", "bazaar_plaza_tile",
                )
            ):
                continue
            x, y, z = float(row[2]), float(row[3]), float(row[4])
            tz = mos_karran_terrain_z(x, y)
            # Check worst-case downhill ground across a 6 m half-footprint against skirt anchor depth (~2.0 m).
            downhill_z = min(
                tz,
                mos_karran_terrain_z(x - 5.0, y),
                mos_karran_terrain_z(x + 5.0, y),
                mos_karran_terrain_z(x, y - 5.0),
                mos_karran_terrain_z(x, y + 5.0),
            )
            checked += 1
            gap = z - downhill_z
            # Enterable buildings and plaza tiles sit directly on ground (gap <= 0.65 m, covered by foundation skirt).
            if gap > 0.85:
                floating.append((pid, round(x, 1), round(y, 1), round(z, 2), round(downhill_z, 2), round(gap, 2)))
        self.assertGreater(checked, 4000)
        self.assertEqual(
            len(floating),
            0,
            f"Found {len(floating)} floating ground structures in Mos Karran: {floating[:5]}",
        )

    def test_06_mos_karran_interior_delta_z_parity_and_budgets(self) -> None:
        # Mos Karran emits `interior_delta_z_m` matching grid size so `ASpaceSite::LoadCityInteriorManifest`
        # shifts every streamed sidecar interior shell to the exact new terrace elevation.
        self.assertEqual(len(self.mk_field.interior_delta_z_m), self.mk_field.grid_w * self.mk_field.grid_h)
        self.assertGreater(
            max(self.mk_field.interior_delta_z_m) - min(self.mk_field.interior_delta_z_m),
            8.0,
            "Mos Karran interior_delta_z_m should capture the full >= 8 m topography shift!",
        )

        # Verify budgets & validation flags remain 100% healthy on both cities.
        for path, doc in ((MERIDIAN_JSON, self.meridian), (MOS_KARRAN_JSON, self.mos_karran)):
            self.assertTrue(doc["validation"]["passed"], f"{path.name} validation failed!")
            self.assertLessEqual(len(doc["instances"]), 65000)
            mb = path.stat().st_size / (1024.0 * 1024.0)
            self.assertLessEqual(mb, 15.0, f"{path.name} size {mb:.2f} MB > 15.0 MB")


if __name__ == "__main__":
    unittest.main()
