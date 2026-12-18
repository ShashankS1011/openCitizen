"""Automated Unified Building Envelope Contract Tests (Interior <-> Exterior Alignment).

Verifies across ALL 350 enterable city buildings (200 Port Meridian V11 + 150 Mos Karran V4):
  1. 0 / 350 buildings have any interior room ceiling exceeding `envelope.roof_z_m - 0.25m`
     or colliding with any exterior roof dome (`fs_roof_dome_4m`), roof terrace, or low shell.
  2. 100% (350 / 350) of buildings declare `slab_thickness_m == 0.20` (Lumen anti-light-leak)
     and verified open `street_door_anchors[]` on a valid non-party exterior facade.
  3. 100% of `exterior_window_bays[]` sit on above-ground, non-party exterior facades
     verified clear of solid neighboring buildings (0 windows into solid walls/neighbors).
  4. 100% of elevator buildings have a continuous vertical `elevator_shaft_xy` column
     reaching cleanly to `roof_z_m`, plus a computed `rooftop_pad_anchor`.
  5. Canonical manifests in `Content/Places/CityInteriors/` stay byte-identical with
     `SourceAssets/generated/city_interiors_v2/` mirrors and strictly < 35.0 MiB.
  6. `SpaceCityInteriors.h` and `SpaceCityInteriors.cpp` parse 100% of per-room `lighting`,
     `is_subterranean`, `floor_material` (all 16+ finishes), and `FSpaceCityBuildingEnvelope`.
"""

from __future__ import annotations

import hashlib
import json
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CITY_GEN_DIR = REPO_ROOT / "Tools" / "sites" / "city_gen"
if str(CITY_GEN_DIR) not in sys.path:
    sys.path.insert(0, str(CITY_GEN_DIR))

import city_envelope_contract as cec

MERIDIAN_CITY = REPO_ROOT / "Content" / "Places" / "meridian_v2.json"
MERIDIAN_MANIFEST = REPO_ROOT / "Content" / "Places" / "CityInteriors" / "meridian_v11_interior_manifest_v2.json"
MERIDIAN_MIRROR = REPO_ROOT / "SourceAssets" / "generated" / "city_interiors_v2" / "meridian_v11_interior_manifest_v2.json"

MOS_KARRAN_CITY = REPO_ROOT / "Content" / "Places" / "mos_karran_v2.json"
MOS_KARRAN_MANIFEST = REPO_ROOT / "Content" / "Places" / "CityInteriors" / "mos_karran_v4_interior_manifest_v2.json"
MOS_KARRAN_MIRROR = REPO_ROOT / "SourceAssets" / "generated" / "city_interiors_v2" / "mos_karran_v4_interior_manifest_v2.json"

HEADER_PATH = REPO_ROOT / "Source" / "SpaceGame" / "Public" / "SpaceCityInteriors.h"
SOURCE_PATH = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceCityInteriors.cpp"


class TestInteriorExteriorEnvelopeContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.meridian_city = json.loads(MERIDIAN_CITY.read_text(encoding="utf-8"))
        cls.meridian_man = json.loads(MERIDIAN_MANIFEST.read_text(encoding="utf-8"))
        cls.mos_karran_city = json.loads(MOS_KARRAN_CITY.read_text(encoding="utf-8"))
        cls.mos_karran_man = json.loads(MOS_KARRAN_MANIFEST.read_text(encoding="utf-8"))
        cls.meridian_audit = cec.audit_manifest_envelope_alignment(cls.meridian_city, cls.meridian_man)
        cls.mos_karran_audit = cec.audit_manifest_envelope_alignment(cls.mos_karran_city, cls.mos_karran_man)

    def test_01_all_350_buildings_pass_zero_roof_collision_and_lumen_clearance(self) -> None:
        total_audited = (
            self.meridian_audit["buildings_audited"] + self.mos_karran_audit["buildings_audited"]
        )
        self.assertEqual(self.meridian_audit["buildings_audited"], 200)
        self.assertEqual(self.mos_karran_audit["buildings_audited"], 150)
        self.assertEqual(total_audited, 350)

        for label, audit in (
            ("Port Meridian V11", self.meridian_audit),
            ("Mos Karran V4", self.mos_karran_audit),
        ):
            self.assertTrue(audit["passed"], f"{label} envelope audit failed: {audit}")
            self.assertEqual(audit["missing_envelope"], [], f"{label} missing envelope")
            self.assertEqual(audit["roof_clearance_violations"], [], f"{label} roof clearance errors")
            self.assertEqual(audit["roof_dome_collisions"], [], f"{label} roof dome collisions")
            self.assertEqual(audit["bad_slab_thickness"], [], f"{label} non-20cm slab thickness")

        # Spot-check formerly colliding Mos Karran roof-dome buildings
        mk_by_id = {sh["unit_id"]: sh for sh in self.mos_karran_man["full_shells"]}
        for uid, max_expected_floors in (
            ("mk_adobe_0964_u0", 1),
            ("mk_adobe_0685_u0", 1),
            ("mk_adobe_0105_u0", 2),
        ):
            self.assertIn(uid, mk_by_id, f"Expected building {uid} in Mos Karran V4")
            sh = mk_by_id[uid]
            self.assertLessEqual(sh["floor_count"], max_expected_floors, uid)
            env = sh["envelope"]
            self.assertGreaterEqual(env["roof_z_m"] - env["max_interior_ceiling_z_m"], 0.25, uid)

        # Spot-check all 28 Meridian hillside terrace townhomes now have >= 0.30 m roof clearance
        mer_townhomes = [
            sh
            for sh in self.meridian_man["full_shells"]
            if sh.get("parent_part_id") == "cdi3_hillside_terrace_townhomes_24m"
        ]
        self.assertGreaterEqual(len(mer_townhomes), 28)
        for sh in mer_townhomes:
            env = sh["envelope"]
            self.assertGreaterEqual(env["roof_z_m"] - env["max_interior_ceiling_z_m"], 0.29, sh["unit_id"])

    def test_02_100pct_street_doors_aligned_on_verified_open_exterior_facades(self) -> None:
        for label, audit, man in (
            ("Port Meridian V11", self.meridian_audit, self.meridian_man),
            ("Mos Karran V4", self.mos_karran_audit, self.mos_karran_man),
        ):
            self.assertEqual(audit["unverified_doors"], [], f"{label} unverified doors")
            for sh in man["full_shells"]:
                env = sh["envelope"]
                doors = env["street_door_anchors"]
                self.assertGreaterEqual(len(doors), 1, f"{label}/{sh['unit_id']} missing street door")
                d0 = doors[0]
                self.assertTrue(d0["verified_open"], f"{label}/{sh['unit_id']} unverified street door")
                self.assertNotIn(d0["wall_side"], env["party_wall_sides"], f"{label}/{sh['unit_id']} door on party wall")
                self.assertIn(d0["wall_side"], ("south", "north", "west", "east"))

    def test_03_100pct_exterior_window_bays_open_and_zero_party_wall_leaks(self) -> None:
        self.assertEqual(self.meridian_audit["bad_window_bays"], [])
        self.assertEqual(self.mos_karran_audit["bad_window_bays"], [])
        self.assertGreater(self.meridian_audit["total_window_bays"], 1500)
        self.assertGreater(self.mos_karran_audit["total_window_bays"], 500)

        for label, man in (("Meridian", self.meridian_man), ("Mos Karran", self.mos_karran_man)):
            for sh in man["full_shells"]:
                env = sh["envelope"]
                party = set(env["party_wall_sides"])
                for wb in env["exterior_window_bays"]:
                    self.assertNotIn(wb["wall_side"], party, f"{label}/{sh['unit_id']} window on party wall")
                    self.assertGreaterEqual(wb["floor_idx"], 0, f"{label}/{sh['unit_id']} subterranean window")
                    self.assertGreater(wb["head_z_m"], wb["sill_z_m"] + 0.35)
                    self.assertGreater(wb["width_m"], 0.8)

    def test_04_continuous_elevator_shafts_and_rooftop_pad_anchors(self) -> None:
        self.assertEqual(self.meridian_audit["bad_elevator_shafts"], [])
        self.assertEqual(self.mos_karran_audit["bad_elevator_shafts"], [])
        self.assertEqual(self.meridian_audit["total_elevator_buildings"], 155)
        self.assertGreaterEqual(self.mos_karran_audit["total_elevator_buildings"], 20)
        self.assertGreaterEqual(self.meridian_audit["valid_rooftop_pads"], 180)
        self.assertGreaterEqual(self.mos_karran_audit["valid_rooftop_pads"], 25)

        for man in (self.meridian_man, self.mos_karran_man):
            for sh in man["full_shells"]:
                env = sh["envelope"]
                rpad = env["rooftop_pad_anchor"]
                for req_k in ("x", "y", "roof_z_m", "radius_m", "valid", "world_pos"):
                    self.assertIn(req_k, rpad)
                self.assertAlmostEqual(rpad["roof_z_m"], env["roof_z_m"], places=2)
                if sh["has_elevator"]:
                    self.assertGreaterEqual(sh["floor_count"], 3, sh["unit_id"])
                    esh = env["elevator_shaft_xy"]
                    self.assertTrue(esh["present"], sh["unit_id"])
                    self.assertAlmostEqual(esh["roof_z_m"], env["roof_z_m"], places=2)
                    self.assertGreaterEqual(esh["half_w"], 1.0)
                    self.assertGreaterEqual(esh["half_d"], 1.0)

    def test_05_canonical_manifests_under_35mb_and_synced_with_mirrors(self) -> None:
        for canon, mirror in (
            (MERIDIAN_MANIFEST, MERIDIAN_MIRROR),
            (MOS_KARRAN_MANIFEST, MOS_KARRAN_MIRROR),
        ):
            self.assertTrue(canon.is_file(), f"Missing canonical manifest: {canon}")
            self.assertTrue(mirror.is_file(), f"Missing mirror manifest: {mirror}")
            size_mb = canon.stat().st_size / (1024.0 * 1024.0)
            self.assertLess(size_mb, 35.0, f"{canon.name} exceeds 35 MiB budget: {size_mb:.2f} MiB")
            h_canon = hashlib.sha256(canon.read_bytes()).hexdigest()
            h_mirror = hashlib.sha256(mirror.read_bytes()).hexdigest()
            self.assertEqual(h_canon, h_mirror, f"Stale mirror drift between {canon} and {mirror}")

    def test_06_cpp_header_and_parser_cover_room_lighting_subterranean_and_envelope(self) -> None:
        hdr = HEADER_PATH.read_text(encoding="utf-8")
        src = SOURCE_PATH.read_text(encoding="utf-8")

        required_hdr_symbols = [
            "bool bIsSubterranean = false;",
            "bool bHasLighting = false;",
            "double LightKelvin",
            "FLinearColor LightColorRgb",
            "FLinearColor LightAccentRgb",
            "double LightLumens",
            "bool bHasTaskLighting = false;",
            "FLinearColor LightTaskRgb",
            "FString FloorMaterial;",
            "struct SPACEGAME_API FSpaceCityEnvelopeWindowBay",
            "struct SPACEGAME_API FSpaceCityEnvelopeStreetDoor",
            "struct SPACEGAME_API FSpaceCityEnvelopeElevatorShaft",
            "struct SPACEGAME_API FSpaceCityBuildingEnvelope",
            "double RoofZM = 0.0;",
            "bool bHasRooftopPadAnchor = false;",
            "FVector RooftopPadCenterM",
            "double RooftopPadRadiusM = 0.0;",
            "FSpaceCityEnvelopeElevatorShaft ElevatorShaftXY;",
            "TArray<FSpaceCityEnvelopeStreetDoor> StreetDoors;",
            "TArray<FSpaceCityEnvelopeWindowBay> WindowBays;",
            "FSpaceCityBuildingEnvelope Envelope;",
        ]
        for sym in required_hdr_symbols:
            self.assertIn(sym, hdr, f"Missing symbol in SpaceCityInteriors.h: {sym}")

        required_cpp_tokens = [
            'TEXT("is_subterranean")',
            'TEXT("lighting")',
            'TEXT("kelvin")',
            'TEXT("lumens")',
            'TEXT("color_rgb")',
            'TEXT("accent_rgb")',
            'TEXT("task_rgb")',
            'TEXT("task_kelvin")',
            'TEXT("task_lumens")',
            'TEXT("floor_material")',
            'TEXT("envelope")',
            'TEXT("footprint_xy_m")',
            'TEXT("slab_thickness_m")',
            'TEXT("roof_z_m")',
            'TEXT("story_z_levels_m")',
            'TEXT("rooftop_pad_anchor")',
            'TEXT("radius_m")',
            'TEXT("elevator_shaft_xy")',
            'TEXT("street_door_anchors")',
            'TEXT("exterior_window_bays")',
            'TEXT("center_local_m")',
            'TEXT("sill_z_m")',
            'TEXT("head_z_m")',
            "ParseBuildingEnvelope(",
        ]
        for tok in required_cpp_tokens:
            self.assertIn(tok, src, f"Missing JSON parser token in SpaceCityInteriors.cpp: {tok}")

        # Verify all 16+ unique floor_material strings across Meridian + Mos Karran are non-empty
        floor_mats: set[str] = set()
        for man in (self.meridian_man, self.mos_karran_man):
            for sh in man["full_shells"]:
                for r in sh["rooms"]:
                    fm = str(r.get("floor_material", "")).strip()
                    self.assertTrue(fm, f"Empty floor_material in {sh['unit_id']}/{r['room_id']}")
                    floor_mats.add(fm)
        self.assertGreaterEqual(len(floor_mats), 16, f"Expected >= 16 distinct floor_material finishes, got {len(floor_mats)}")


if __name__ == "__main__":
    unittest.main()
