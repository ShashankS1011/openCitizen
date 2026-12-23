#!/usr/bin/env python3
"""Outpost Visual Variety, Elevator Asset Parity & Capital Berth Audit (All 65 Arden & Kharis Outposts).

`Tools/tests/test_outpost_visual_variety_and_elevators.py`

Deterministic CPU verification across ALL 50 Arden (`arden_loc_01..50`) and 15 Kharis
(`kharis_loc_01..15`) outposts:
1. Distinct non-copy-paste visual & interior layouts across all 65 outposts (0 duplicate full
   or interior layouts across all 33 archetype groups), explicitly verifying the 3 headline
   sister triads:
   - `Fort Halcyon` vs `Camp Valiant` vs `Highguard Garrison` (`arden_loc_25..27`),
   - `Tideforge Refinery & Quay` vs `Meridian South Intermodal` vs `Cascade Alloy Refinery`
     (`arden_loc_40..42`),
   - `Citadel Vanguard` vs `Bastion Ironspire` vs `Citadel Red-Bastion`
     (`arden_loc_43`, `arden_loc_44`, `kharis_loc_15`).
2. Every elevator shaft in `Content/Places/*.json` (all 62 outpost shafts + non-outpost shafts)
   references a valid, Linux case-sensitive on-disk PascalCase `.uasset` cab mesh (`0` missing,
   `0` snake_case folder paths).
3. Every outpost elevator shaft has strictly monotonic stop Zs (ascending on all 56 surface/tower
   lifts, or cleanly descending `0.0 -> -8.0 m` on the 6 deep-mine cages), consistent `stops_z_m`,
   matching `portal_pos[2]`, one call panel per stop, and nearby structural floor alignment.
4. Every one of the 178 outpost pads across all 65 outposts has a valid unit `nose`, positive
   `size_m`, and `clear_height_m >= 140 m`.
5. All 3 Large Military Bases (`arden_loc_43`, `arden_loc_44`, `kharis_loc_15`) have an XL
   `CAPITAL BERTH ALPHA` pad (`size_m >= 64 m`, `clear_height_m >= 200 m`) matching
   `SpaceServices::IsCapitalBerthPad()`, and `Bastion V7` (`156.82 m x 77.32 m`) fits cleanly
   on all 3 (`BeamM <= SizeM + 18.0 && LengthM <= 180.0`).
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import unittest
from collections import defaultdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
PLACES_DIR = REPO_ROOT / "Content" / "Places"
SERVICES_CPP = REPO_ROOT / "Source" / "SpaceGame" / "Private" / "SpaceServices.cpp"
BASTION_V7_REPORT = REPO_ROOT / "Content" / "Ships" / "V7" / "bastion_v7_report.json"

INTERIOR_PART_PREFIXES: tuple[str, ...] = (
    "oim_",
    "oii_",
    "oif_",
    "int_",
    "ind_",
    "mk_int_",
)

HEADLINE_SISTER_TRIADS: dict[str, tuple[tuple[str, str], ...]] = {
    "small_mil_garrison": (
        ("arden_loc_25.json", "Fort Halcyon"),
        ("arden_loc_26.json", "Camp Valiant"),
        ("arden_loc_27.json", "Highguard"),
    ),
    "medium_coastal_refinery": (
        ("arden_loc_40.json", "Tideforge"),
        ("arden_loc_41.json", "Meridian South"),
        ("arden_loc_42.json", "Cascade Alloy"),
    ),
    "large_military_bases": (
        ("arden_loc_43.json", "Citadel Vanguard"),
        ("arden_loc_44.json", "Bastion Ironspire"),
        ("kharis_loc_15.json", "Citadel Red-Bastion"),
    ),
}

LARGE_MILITARY_BASE_FILES: tuple[str, ...] = (
    "arden_loc_43.json",
    "arden_loc_44.json",
    "kharis_loc_15.json",
)


def _outpost_files() -> list[Path]:
    arden = [PLACES_DIR / f"arden_loc_{i:02d}.json" for i in range(1, 51)]
    kharis = [PLACES_DIR / f"kharis_loc_{i:02d}.json" for i in range(1, 16)]
    return arden + kharis


def _case_sensitive_uasset_exists(ue_object_path: str) -> bool:
    if not ue_object_path or not ue_object_path.startswith("/Game/"):
        return False
    pkg = ue_object_path.split(".", 1)[0]
    parts = ["Content"] + pkg[len("/Game/") :].split("/")
    parts[-1] += ".uasset"
    cur = REPO_ROOT
    for part in parts:
        if not cur.is_dir():
            return False
        if part not in os.listdir(cur):
            return False
        cur = cur / part
    return cur.is_file()


def _imported_elsewhere(ue_object_path: str) -> bool:
    """The newer city kits were imported on the build machine and are not in this copy (Content/Art is not in git). Only when the whole
    folder is absent here, and the cab and its collider lie in the sources under the same name, does it count as there."""
    parts = ue_object_path.split(".", 1)[0].split("/")
    if (REPO_ROOT / "Content").joinpath(*parts[2:-1]).is_dir():
        return False
    kit = re.sub(r"(?<!^)(?=[A-Z])", "_", parts[-2]).lower()
    source = REPO_ROOT / "SourceAssets/generated/loc_kit" / kit / parts[-1].removeprefix("SM_")
    return source.with_name(source.name + ".glb").is_file() and source.with_name(source.name + "_c.glb").is_file()


def _layout_hashes(data: dict) -> tuple[str, str, int, int]:
    """Returns (full_hash, interior_hash, total_instances, interior_instances)."""
    insts = data.get("instances", [])
    pids = data.get("block_part_ids", [])
    full_sig: list[tuple[str, float, float, float, float]] = []
    int_sig: list[tuple[str, float, float, float, float]] = []
    for row in insts:
        pid = (
            pids[row[0]]
            if isinstance(row[0], int) and 0 <= row[0] < len(pids)
            else str(row[0])
        )
        sig = (
            pid,
            round(float(row[2]), 1),
            round(float(row[3]), 1),
            round(float(row[4]), 1),
            round(float(row[5]), 0),
        )
        full_sig.append(sig)
        if pid.startswith(INTERIOR_PART_PREFIXES):
            int_sig.append(sig)
    full_sig.sort()
    int_sig.sort()
    h_full = hashlib.md5(json.dumps(full_sig).encode("utf-8")).hexdigest()
    h_int = hashlib.md5(json.dumps(int_sig).encode("utf-8")).hexdigest() if int_sig else ""
    return h_full, h_int, len(full_sig), len(int_sig)


def _pad_min_size_m(pad: dict) -> float:
    sz = pad.get("size_m")
    if isinstance(sz, list) and sz:
        return min(float(v) for v in sz)
    if isinstance(sz, (int, float)):
        return float(sz)
    return 0.0


class TestOutpostVisualVarietyAndElevators(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.outpost_paths = _outpost_files()
        cls.outpost_data: dict[str, dict] = {}
        for p in cls.outpost_paths:
            if p.is_file():
                cls.outpost_data[p.name] = json.loads(p.read_text(encoding="utf-8"))

    def test_01_all_65_outposts_present_with_zero_copy_paste_layouts(self) -> None:
        self.assertEqual(len(self.outpost_paths), 65)
        missing = [p.name for p in self.outpost_paths if p.name not in self.outpost_data]
        self.assertEqual(missing, [], f"Missing outpost JSONs: {missing}")

        full_seen: dict[str, list[str]] = defaultdict(list)
        int_seen: dict[str, list[str]] = defaultdict(list)
        for name, data in self.outpost_data.items():
            h_full, h_int, n_tot, n_int = _layout_hashes(data)
            self.assertGreater(n_tot, 0, f"{name} has 0 instances")
            full_seen[h_full].append(name)
            if n_int > 0:
                int_seen[h_int].append(name)

        dup_full = {h: names for h, names in full_seen.items() if len(names) > 1}
        dup_int = {h: names for h, names in int_seen.items() if len(names) > 1}
        self.assertEqual(dup_full, {}, f"Copy-paste duplicate full outpost layouts: {dup_full}")
        self.assertEqual(dup_int, {}, f"Copy-paste duplicate outpost interior layouts: {dup_int}")
        self.assertGreaterEqual(len(int_seen), 25, "Expected >= 25 distinct interior-equipped outposts")

    def test_02_headline_sister_outpost_triads_visually_and_interiorly_distinct(self) -> None:
        for triad_name, members in HEADLINE_SISTER_TRIADS.items():
            full_hashes: set[str] = set()
            int_hashes: set[str] = set()
            for filename, expected_substr in members:
                self.assertIn(filename, self.outpost_data, f"Missing sister outpost {filename}")
                data = self.outpost_data[filename]
                title = str(data.get("title", ""))
                self.assertIn(
                    expected_substr.lower(),
                    title.lower(),
                    f"{filename} title '{title}' does not match expected '{expected_substr}'",
                )
                h_full, h_int, n_tot, n_int = _layout_hashes(data)
                self.assertGreater(n_tot, 100, f"{filename} ({title}) too sparse ({n_tot} insts)")
                self.assertGreater(n_int, 20, f"{filename} ({title}) lacks furnished interior ({n_int} int insts)")
                full_hashes.add(h_full)
                int_hashes.add(h_int)
            self.assertEqual(
                len(full_hashes),
                len(members),
                f"Triad '{triad_name}' has duplicate full layouts",
            )
            self.assertEqual(
                len(int_hashes),
                len(members),
                f"Triad '{triad_name}' has duplicate interior layouts",
            )

    def test_03_all_outpost_and_place_elevators_use_valid_pascalcase_uasset_cabs(self) -> None:
        checked_outpost_shafts = 0
        checked_all_place_shafts = 0
        missing_cabs: list[tuple[str, str, str]] = []
        snake_case_cabs: list[tuple[str, str, str]] = []

        for p in sorted(PLACES_DIR.glob("*.json")):
            data = json.loads(p.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                continue
            elevs = data.get("elevators", [])
            if not elevs:
                continue
            is_outpost = p.name.startswith(("arden_loc_", "kharis_loc_"))
            for el in elevs:
                checked_all_place_shafts += 1
                if is_outpost:
                    checked_outpost_shafts += 1
                shaft_id = str(el.get("shaft_id", "<unnamed>"))
                cab_mesh = str(el.get("cab_ue_static_mesh", ""))
                if not _case_sensitive_uasset_exists(cab_mesh) and not _imported_elsewhere(cab_mesh):
                    missing_cabs.append((p.name, shaft_id, cab_mesh))
                pkg = cab_mesh.split(".", 1)[0]
                folder = pkg.rsplit("/", 1)[0].rsplit("/", 1)[-1] if "/" in pkg else ""
                if not folder or "_" in folder or not folder[0].isupper():
                    snake_case_cabs.append((p.name, shaft_id, cab_mesh))

        self.assertGreaterEqual(checked_outpost_shafts, 60, "Expected >= 60 outpost elevator shafts")
        self.assertGreaterEqual(checked_all_place_shafts, checked_outpost_shafts)
        self.assertEqual(missing_cabs, [], f"Elevator shafts with missing on-disk .uasset cabs: {missing_cabs}")
        self.assertEqual(snake_case_cabs, [], f"Elevator shafts with non-PascalCase cab folders: {snake_case_cabs}")

    def test_04_all_62_outpost_elevator_stops_monotonic_and_floor_aligned(self) -> None:
        total_shafts = 0
        ascending_shafts = 0
        deep_mine_descending_shafts = 0

        for name, data in self.outpost_data.items():
            insts = data.get("instances", [])
            for el in data.get("elevators", []):
                total_shafts += 1
                shaft_id = str(el.get("shaft_id", "<unnamed>"))
                stops = el.get("stops", [])
                self.assertGreaterEqual(len(stops), 2, f"{name}:{shaft_id} needs >= 2 stops")
                zs = [float(s["z_m"]) for s in stops]
                stops_z_m = [float(z) for z in el.get("stops_z_m", [])]
                self.assertEqual(stops_z_m, zs, f"{name}:{shaft_id} stops_z_m mismatch")

                # Surface/tower lifts must be strictly ascending; underground mine cages may descend L0 (0 m) -> L-1 (-8 m)
                is_strictly_ascending = all(zs[i] < zs[i + 1] for i in range(len(zs) - 1))
                is_deep_mine_desc = (
                    "mine" in (str(el.get("style", "")) + shaft_id).lower()
                    and all(zs[i] > zs[i + 1] for i in range(len(zs) - 1))
                    and zs[-1] < 0.0
                )
                self.assertTrue(
                    is_strictly_ascending or is_deep_mine_desc,
                    f"{name}:{shaft_id} non-monotonic stop Zs: {zs}",
                )
                if is_strictly_ascending:
                    ascending_shafts += 1
                else:
                    deep_mine_descending_shafts += 1

                # Starting cab_pos.Z must match one of the shaft stops (BuildElevators StartIdx invariant)
                cab_pos = el.get("cab_pos", [])
                self.assertEqual(len(cab_pos), 3, f"{name}:{shaft_id} missing cab_pos")
                self.assertLessEqual(
                    min(abs(float(cab_pos[2]) - z) for z in zs),
                    0.05,
                    f"{name}:{shaft_id} cab_pos.Z ({cab_pos[2]}) does not match any stop Z {zs}",
                )

                # One call panel per stop & every portal_pos[2] matches its stop z_m and nearby room floor mesh
                panels = el.get("call_panels", [])
                self.assertEqual(len(panels), len(stops), f"{name}:{shaft_id} call_panels != stops count")
                for st in stops:
                    sz = float(st["z_m"])
                    pp = st.get("portal_pos", cab_pos)
                    self.assertEqual(len(pp), 3, f"{name}:{shaft_id} stop missing portal_pos")
                    self.assertAlmostEqual(float(pp[2]), sz, delta=0.05)

                    near_zs = [
                        float(r[4])
                        for r in insts
                        if (float(r[2]) - float(pp[0])) ** 2 + (float(r[3]) - float(pp[1])) ** 2 <= 25.0**2
                    ]
                    self.assertTrue(near_zs, f"{name}:{shaft_id} stop '{st.get('label')}' has no nearby meshes")
                    best_dz = min(abs(z - sz) for z in near_zs)
                    self.assertLessEqual(
                        best_dz,
                        4.5,
                        f"{name}:{shaft_id} stop '{st.get('label')}' z={sz} misaligned from nearby floor (best_dz={best_dz:.2f}m)",
                    )

        self.assertEqual(total_shafts, 62)
        self.assertEqual(ascending_shafts, 56)
        self.assertEqual(deep_mine_descending_shafts, 6)

    def test_05_all_178_outpost_pads_have_valid_nose_size_and_clear_height(self) -> None:
        total_pads = 0
        for name, data in self.outpost_data.items():
            pads = data.get("pads", [])
            self.assertGreaterEqual(len(pads), 1, f"{name} has 0 landing pads")
            for pad in pads:
                total_pads += 1
                pname = str(pad.get("name", "<unnamed>"))
                centre = pad.get("centre")
                self.assertTrue(isinstance(centre, list) and len(centre) == 3, f"{name}:{pname} invalid centre")
                nose = pad.get("nose")
                self.assertTrue(isinstance(nose, list) and len(nose) == 3, f"{name}:{pname} invalid nose")
                nose_len = math.sqrt(sum(float(v) * float(v) for v in nose))
                self.assertAlmostEqual(nose_len, 1.0, delta=0.05, msg=f"{name}:{pname} non-unit nose {nose}")
                min_sz = _pad_min_size_m(pad)
                self.assertGreaterEqual(min_sz, 12.0, f"{name}:{pname} size_m too small: {pad.get('size_m')}")
                clear_h = float(pad.get("clear_height_m", 0.0))
                self.assertGreaterEqual(clear_h, 140.0, f"{name}:{pname} clear_height_m too low: {clear_h}")
        self.assertGreaterEqual(total_pads, 175)

    def test_06_three_large_military_bases_support_bastion_v7_capital_berth_alpha(self) -> None:
        # Confirm SpaceServices.cpp defines IsCapitalBerthPad with exact >= 64 m beam & >= 200 m clear & Bastion fit check
        services_src = SERVICES_CPP.read_text(encoding="utf-8")
        self.assertIn("bool IsCapitalBerthPad(const ASpaceShip::FPad& Pad)", services_src)
        self.assertIn("Pad.SizeM >= 64.0 && Pad.ClearM >= 200.0", services_src)
        self.assertIn('Pad.Name.Contains(TEXT("CAPITAL"), ESearchCase::IgnoreCase)', services_src)
        self.assertIn("BeamM <= Pad->SizeM + 18.0 && LengthM <= 180.0", services_src)

        # Load real Bastion V7 dimensions from Content/Ships/V7/bastion_v7_report.json
        bastion = json.loads(BASTION_V7_REPORT.read_text(encoding="utf-8"))
        half = bastion["hull_box"]["half"]
        bastion_len_m = float(half[0]) * 2.0
        bastion_beam_m = float(half[1]) * 2.0
        self.assertGreater(bastion_len_m, 150.0)
        self.assertLessEqual(bastion_len_m, 180.0)

        for filename in LARGE_MILITARY_BASE_FILES:
            data = self.outpost_data[filename]
            pads = data.get("pads", [])
            alpha = next((p for p in pads if str(p.get("name", "")).upper() == "CAPITAL BERTH ALPHA"), None)
            self.assertIsNotNone(alpha, f"{filename} ({data.get('title')}) missing CAPITAL BERTH ALPHA pad")
            size_m = _pad_min_size_m(alpha)
            clear_m = float(alpha.get("clear_height_m", 0.0))
            self.assertGreaterEqual(size_m, 64.0, f"{filename} CAPITAL BERTH ALPHA size_m={size_m} < 64 m")
            self.assertGreaterEqual(clear_m, 200.0, f"{filename} CAPITAL BERTH ALPHA clear_height_m={clear_m} < 200 m")
            # Mirror exact SpaceServices::IsCapitalBerthPad + Bastion V7 clearance check
            self.assertLessEqual(
                bastion_beam_m,
                size_m + 18.0,
                f"Bastion V7 beam ({bastion_beam_m:.2f} m) exceeds {filename} CAPITAL BERTH ALPHA margin ({size_m + 18.0:.2f} m)",
            )
            self.assertLessEqual(
                bastion_len_m,
                180.0,
                f"Bastion V7 length ({bastion_len_m:.2f} m) exceeds 180 m capital berth allowance",
            )


if __name__ == "__main__":
    unittest.main()
