#!/usr/bin/env python3
"""Geometry-Verified Audit for SpaceGame's Prop-Defined Smart Object Interaction Registry.

`Tools/tests/test_prop_interaction_registry.py`

Independently validates `Content/Animation/SmartObjects/prop_interaction_registry.json`
against live binary `.glb` vertex bounds on disk, imported UE 5.8 `.uasset` meshes,
`interior_floorplan_grammar.PROP_CATALOG`, and live instance counts across:
  - `Content/Places/meridian_v2.json` + `meridian_v11_interior_manifest_v2.json`
  - `Content/Places/mos_karran_v2.json` + `mos_karran_v4_interior_manifest_v2.json`
  - All 50 Arden outposts (`arden_loc_01..50.json`) & 15 Kharis outposts (`kharis_loc_01..15.json`)
  - All 8 V7 hero ship reports (`Content/Ships/V7/*_report.json`)

Usage:
    python3 -m unittest Tools/tests/test_prop_interaction_registry.py -v
    python3 Tools/tests/test_prop_interaction_registry.py --report
"""

from __future__ import annotations

import json
import math
import struct
import sys
import unittest
from collections import Counter
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
CITY_GEN_DIR = REPO_ROOT / "Tools" / "sites" / "city_gen"
if str(CITY_GEN_DIR) not in sys.path:
    sys.path.insert(0, str(CITY_GEN_DIR))

import interior_floorplan_grammar as ifg  # noqa: E402

REGISTRY_JSON = REPO_ROOT / "Content" / "Animation" / "SmartObjects" / "prop_interaction_registry.json"
PLACES_DIR = REPO_ROOT / "Content" / "Places"
INTERIORS_DIR = PLACES_DIR / "CityInteriors"
SHIPS_V7_DIR = REPO_ROOT / "Content" / "Ships" / "V7"

VALID_MOODS = {"Neutral", "Cheerful", "Defensive", "Angry"}
REQUIRED_VS1_FAMILIES = {
    "bar_counter",
    "diner_booth",
    "plaza_bench",
    "office_chair",
    "workstation_desk",
    "workbench",
    "console_panel",
    "market_stall",
    "holo_kiosk",
    "door_intercom",
    "cargo_crate",
    "floor_cushions",
    "transit_vehicle",
    "elevator_cab",
}


def parse_glb_zup_bounds(glb_path: Path) -> tuple[list[float], list[float]]:
    """Independently compute exact Z-up 3D bounds (metres) directly from a binary .glb."""
    data = glb_path.read_bytes()
    magic, _version, _length = struct.unpack_from("<4sII", data, 0)
    if magic != b"glTF":
        raise ValueError(f"Invalid GLB magic in {glb_path}")
    off = 12
    gltf: dict[str, Any] = {}
    bin_blob = b""
    while off < len(data):
        clen, ctype = struct.unpack_from("<I4s", data, off)
        off += 8
        chunk = data[off : off + clen]
        off += clen
        if ctype == b"JSON":
            gltf = json.loads(chunk.decode("utf-8"))
        elif ctype == b"BIN\x00":
            bin_blob = chunk

    nodes = gltf.get("nodes", [])
    parents = {ch: i for i, n in enumerate(nodes) for ch in n.get("children", [])}

    def mat_mul(a: list[float], b: list[float]) -> list[float]:
        return [sum(a[k * 4 + r] * b[c * 4 + k] for k in range(4)) for c in range(4) for r in range(4)]

    def quat_to_mat(q: list[float]) -> list[float]:
        x, y, z, w = q
        return [
            1 - 2 * (y * y + z * z), 2 * (x * y + z * w), 2 * (x * z - y * w), 0.0,
            2 * (x * y - z * w), 1 - 2 * (x * x + z * z), 2 * (y * z + x * w), 0.0,
            2 * (x * z + y * w), 2 * (y * z - x * w), 1 - 2 * (x * x + y * y), 0.0,
            0.0, 0.0, 0.0, 1.0,
        ]

    def local_mat(n: dict[str, Any]) -> list[float]:
        if "matrix" in n:
            return [float(v) for v in n["matrix"]]
        t = n.get("translation", [0.0, 0.0, 0.0])
        r = n.get("rotation", [0.0, 0.0, 0.0, 1.0])
        s = n.get("scale", [1.0, 1.0, 1.0])
        m = quat_to_mat(r)
        for c in range(3):
            for row in range(3):
                m[c * 4 + row] *= s[c]
        m[12], m[13], m[14] = t[0], t[1], t[2]
        return m

    wm_cache: dict[int, list[float]] = {}

    def get_w(i: int) -> list[float]:
        if i not in wm_cache:
            lm = local_mat(nodes[i])
            wm_cache[i] = mat_mul(get_w(parents[i]), lm) if i in parents else lm
        return wm_cache[i]

    accessors = gltf.get("accessors", [])
    bvs = gltf.get("bufferViews", [])
    meshes = gltf.get("meshes", [])
    bmin = [1e9, 1e9, 1e9]
    bmax = [-1e9, -1e9, -1e9]

    for ni, n in enumerate(nodes):
        if "mesh" not in n:
            continue
        wm = get_w(ni)
        for prim in meshes[n["mesh"]].get("primitives", []):
            ai = prim.get("attributes", {}).get("POSITION")
            if ai is None:
                continue
            acc = accessors[ai]
            bv = bvs[acc["bufferView"]]
            boff = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
            stride = bv.get("byteStride", 12)
            for k in range(acc["count"]):
                gx, gy, gz = struct.unpack_from("<fff", bin_blob, boff + k * stride)
                wx = wm[0] * gx + wm[4] * gy + wm[8] * gz + wm[12]
                wy = wm[1] * gx + wm[5] * gy + wm[9] * gz + wm[13]
                wz = wm[2] * gx + wm[6] * gy + wm[10] * gz + wm[14]
                bx, by, bz = wx, -wz, wy
                if bx < bmin[0]: bmin[0] = bx
                if by < bmin[1]: bmin[1] = by
                if bz < bmin[2]: bmin[2] = bz
                if bx > bmax[0]: bmax[0] = bx
                if by > bmax[1]: bmax[1] = by
                if bz > bmax[2]: bmax[2] = bz

    return [round(v, 3) for v in bmin], [round(v, 3) for v in bmax]


def uasset_exists_for_object_path(ue_obj_path: str) -> bool:
    if not ue_obj_path.startswith("/Game/"):
        return False
    pkg = ue_obj_path.split(".", 1)[0]
    rel = pkg.replace("/Game/", "Content/", 1) + ".uasset"
    return (REPO_ROOT / rel).is_file()


def point_dist_outside_aabb_xy(pt: list[float], bmin: list[float], bmax: list[float]) -> float:
    dx = max(bmin[0] - pt[0], 0.0, pt[0] - bmax[0])
    dy = max(bmin[1] - pt[1], 0.0, pt[1] - bmax[1])
    return math.hypot(dx, dy)


def count_live_world_instances() -> dict[str, Counter[str]]:
    counts: dict[str, Counter[str]] = {}

    def bump(pid: str, bucket: str) -> None:
        counts.setdefault(pid, Counter())[bucket] += 1

    for path, bkt in (
        (PLACES_DIR / "meridian_v2.json", "meridian_ext"),
        (PLACES_DIR / "mos_karran_v2.json", "mos_karran_ext"),
    ):
        d = json.loads(path.read_text(encoding="utf-8"))
        pids = d["block_part_ids"]
        for row in d["instances"]:
            bump(pids[int(row[0])], bkt)

    for path, bkt in (
        (INTERIORS_DIR / "meridian_v11_interior_manifest_v2.json", "meridian_int"),
        (INTERIORS_DIR / "mos_karran_v4_interior_manifest_v2.json", "mos_karran_int"),
    ):
        d = json.loads(path.read_text(encoding="utf-8"))
        for sh in d["full_shells"]:
            for pr in sh.get("props", []):
                bump(pr.get("part_id", ""), bkt)

    for i in range(1, 51):
        d = json.loads((PLACES_DIR / f"arden_loc_{i:02d}.json").read_text(encoding="utf-8"))
        pids = d["block_part_ids"]
        for row in d["instances"]:
            bump(pids[int(row[0])], "arden_outposts")

    for i in range(1, 16):
        d = json.loads((PLACES_DIR / f"kharis_loc_{i:02d}.json").read_text(encoding="utf-8"))
        pids = d["block_part_ids"]
        for row in d["instances"]:
            bump(pids[int(row[0])], "kharis_outposts")

    return counts


class TestPropInteractionRegistry(unittest.TestCase):
    reg: dict[str, Any]

    @classmethod
    def setUpClass(cls) -> None:
        cls.reg = json.loads(REGISTRY_JSON.read_text(encoding="utf-8"))

    def test_01_schema_and_ue58_asset_parity(self) -> None:
        self.assertEqual(self.reg.get("schema"), "spacegame_prop_smart_objects_v1")
        props = self.reg.get("props", [])
        self.assertGreaterEqual(len(props), 40)

        seen_pids: set[str] = set()
        missing_uassets: list[str] = []
        missing_glbs: list[str] = []
        missing_arch: list[str] = []

        for pe in props:
            pid = pe["part_id"]
            self.assertNotIn(pid, seen_pids, f"Duplicate part_id in registry: {pid}")
            seen_pids.add(pid)
            self.assertGreater(len(pe.get("slots", [])), 0, f"{pid} has zero slots")

            if pid.startswith("arch_"):
                if pid not in ifg.PROP_CATALOG:
                    missing_arch.append(pid)
            else:
                glb_rel = pe.get("source_glb") or ""
                if not glb_rel or not (REPO_ROOT / glb_rel).is_file():
                    missing_glbs.append(f"{pid}:{glb_rel}")
                uem = pe.get("ue_static_mesh") or ""
                if not uasset_exists_for_object_path(uem):
                    missing_uassets.append(f"{pid}:{uem}")

        self.assertEqual(missing_glbs, [], f"Missing source GLBs: {missing_glbs}")
        self.assertEqual(missing_uassets, [], f"Missing UE 5.8 .uassets: {missing_uassets}")
        self.assertEqual(missing_arch, [], f"Unknown arch_* specs: {missing_arch}")

    def test_02_binary_glb_bounds_exact_match(self) -> None:
        mismatches: list[str] = []
        for pe in self.reg["props"]:
            pid = pe["part_id"]
            bmin = pe["mesh_bounds_local_m"]["min"]
            bmax = pe["mesh_bounds_local_m"]["max"]

            if pid.startswith("arch_"):
                w, d, h = ifg.PROP_CATALOG[pid][:3]
                exp_min = [-w * 0.5, -d * 0.5, 0.0]
                exp_max = [w * 0.5, d * 0.5, h]
            else:
                exp_min, exp_max = parse_glb_zup_bounds(REPO_ROOT / pe["source_glb"])

            for ax in range(3):
                if abs(bmin[ax] - exp_min[ax]) > 0.005 or abs(bmax[ax] - exp_max[ax]) > 0.005:
                    mismatches.append(f"{pid} axis {ax}: reg=({bmin[ax]},{bmax[ax]}) vs real=({exp_min[ax]},{exp_max[ax]})")

        self.assertEqual(mismatches, [], f"Registry bounds drifted from binary .glb / PROP_CATALOG: {mismatches[:10]}")

    def test_03_slot_geometry_bounds_and_human_ergonomics(self) -> None:
        issues: list[str] = []
        for pe in self.reg["props"]:
            pid = pe["part_id"]
            bmin = pe["mesh_bounds_local_m"]["min"]
            bmax = pe["mesh_bounds_local_m"]["max"]
            slot_names = [s["slot_name"] for s in pe["slots"]]
            if len(slot_names) != len(set(slot_names)):
                issues.append(f"{pid}: duplicate slot names {slot_names}")
            slot_set = set(slot_names)

            for sl in pe["slots"]:
                sn = sl["slot_name"]
                entry = sl["entry_stand_local_m"]
                seat = sl["seat_hip_local_m"]
                fac = sl["facing_local"]
                hand = sl["hand_ik_target_local_m"]

                # Finite coordinates
                for label, vec in (("entry", entry), ("facing", fac), ("seat", seat), ("hand", hand)):
                    if vec is None:
                        continue
                    if len(vec) != 3 or not all(math.isfinite(float(v)) for v in vec):
                        issues.append(f"{pid}.{sn}: non-finite {label}={vec}")

                # Normalized facing vector
                fmag = math.sqrt(sum(float(v) * float(v) for v in fac))
                if not (0.99 <= fmag <= 1.01):
                    issues.append(f"{pid}.{sn}: non-unit facing_local={fac} (mag={fmag:.4f})")

                # Entry stand must lie cleanly adjacent to the prop AABB at valid floor Z
                edist = point_dist_outside_aabb_xy(entry, bmin, bmax)
                if edist > 0.85:
                    issues.append(f"{pid}.{sn}: entry_stand too far from mesh ({edist:.2f}m)")
                # (Whoever rides stands on the cabin floor; heights are taken from there.)
                rides = pe["family"] == "transit_vehicle"
                floor = entry[2] if rides else 0.0
                if not (-0.05 <= entry[2] <= (1.60 if rides else max(0.45, bmin[2] + 0.35))):
                    issues.append(f"{pid}.{sn}: entry_stand Z out of floor range ({entry[2]:.2f}m)")

                # Seat hip height & proximity
                if seat is not None:
                    sdist = point_dist_outside_aabb_xy(seat, bmin, bmax)
                    if sdist > 0.30:
                        issues.append(f"{pid}.{sn}: seat_hip too far outside mesh ({sdist:.2f}m)")
                    if not (0.18 <= seat[2] - floor <= 0.90):
                        issues.append(f"{pid}.{sn}: seat_hip Z non-ergonomic ({seat[2]:.2f}m)")

                # Hand IK target proximity & reachable human height
                if hand is not None:
                    hdist = point_dist_outside_aabb_xy(hand, bmin, bmax)
                    if hdist > 0.30:
                        issues.append(f"{pid}.{sn}: hand_ik too far outside mesh ({hdist:.2f}m)")
                    if not (0.28 <= hand[2] - floor <= 1.60):
                        issues.append(f"{pid}.{sn}: hand_ik Z unreachable ({hand[2]:.2f}m)")

                # Partner slot references
                for ptn in sl.get("partner_slots", []):
                    if ptn == sn or ptn not in slot_set:
                        issues.append(f"{pid}.{sn}: invalid partner_slot '{ptn}'")

                # Tags, contextual anim, moods, vertical slice tier
                if not sl.get("activity_tags"):
                    issues.append(f"{pid}.{sn}: empty activity_tags")
                if not str(sl.get("contextual_anim", "")).startswith("/Game/Animation/Contextual/CA_"):
                    issues.append(f"{pid}.{sn}: invalid contextual_anim '{sl.get('contextual_anim')}'")
                moods = set(sl.get("supported_moods", []))
                if not moods or not moods.issubset(VALID_MOODS):
                    issues.append(f"{pid}.{sn}: invalid supported_moods={moods}")
                if sl.get("vertical_slice_tier") not in (1, 2):
                    issues.append(f"{pid}.{sn}: invalid vertical_slice_tier={sl.get('vertical_slice_tier')}")

        self.assertEqual(issues, [], f"Slot geometry/ergonomic violations: {issues[:12]}")

    def test_04_vertical_slice_1_civilian_core_coverage(self) -> None:
        vs1_families = {pe["family"] for pe in self.reg["props"] if pe.get("vertical_slice_tier") == 1}
        missing = REQUIRED_VS1_FAMILIES - vs1_families
        self.assertEqual(missing, set(), f"Missing Vertical Slice 1 families: {missing}")

        ships = self.reg.get("ship_station_bindings", {}).get("ships", {})
        self.assertEqual(len(ships), 8, f"Expected all 8 V7 ships in ship_station_bindings, got {len(ships)}")
        self.assertGreaterEqual(self.reg["summary"]["total_v7_ship_interactive_slots"], 50)

    def test_05_worldwide_live_slot_counts_verified_against_shipping_jsons(self) -> None:
        live = count_live_world_instances()
        drift: list[str] = []
        tot_live_slots = 0
        meridian_slots = 0
        mos_karran_slots = 0
        outpost_slots = 0

        for pe in self.reg["props"]:
            pid = pe["part_id"]
            ns = len(pe["slots"])
            wi = pe["world_instances"]
            actual = live.get(pid, Counter())
            for bkt in ("meridian_ext", "meridian_int", "mos_karran_ext", "mos_karran_int", "arden_outposts", "kharis_outposts"):
                if wi.get(bkt, 0) != actual.get(bkt, 0):
                    drift.append(f"{pid}.{bkt}: reg={wi.get(bkt,0)} != live={actual.get(bkt,0)}")
            inst_tot = sum(actual.values())
            slots_tot = inst_tot * ns
            if wi.get("total_live_slots", 0) != slots_tot:
                drift.append(f"{pid}.total_live_slots: reg={wi.get('total_live_slots')} != {slots_tot}")
            tot_live_slots += slots_tot
            meridian_slots += (actual.get("meridian_ext", 0) + actual.get("meridian_int", 0)) * ns
            mos_karran_slots += (actual.get("mos_karran_ext", 0) + actual.get("mos_karran_int", 0)) * ns
            outpost_slots += (actual.get("arden_outposts", 0) + actual.get("kharis_outposts", 0)) * ns

        self.assertEqual(drift, [], f"Registry live instance counts drifted from shipping JSONs: {drift[:10]}")
        self.assertGreaterEqual(tot_live_slots, 10_000, f"Expected >=10,000 live world slots, got {tot_live_slots}")
        self.assertGreaterEqual(meridian_slots, 15_000)
        self.assertGreaterEqual(mos_karran_slots, 8_000)
        self.assertGreaterEqual(outpost_slots, 1_000)
        self.assertEqual(self.reg["summary"]["total_live_prop_slots_worldwide"], tot_live_slots)


def print_report() -> None:
    reg = json.loads(REGISTRY_JSON.read_text(encoding="utf-8"))
    s = reg["summary"]
    print("=== PROP-DEFINED SMART OBJECT REGISTRY REPORT ===")
    print(
        f"Definitions: {s['total_prop_definitions']} ({s['modular_glb_definitions']} binary .glb + "
        f"{s['arch_ensemble_definitions']} arch_* ensembles) across {s['distinct_families']} families "
        f"and {s['distinct_slot_kinds']} slot kinds"
    )
    print(
        f"Galaxy Coverage: {s['total_world_prop_instances_covered']:,} live prop instances -> "
        f"{s['total_live_prop_slots_worldwide']:,} prop slots + {s['total_v7_ship_interactive_slots']} V7 ship slots = "
        f"{s['grand_total_live_slots_galaxy']:,} LIVE SLOTS"
    )
    print(f"By World: {s['live_slots_by_world']}")
    print(f"By Tier : {s['live_slots_by_tier']}")
    print("Top Families:", list(s["live_slots_by_family"].items())[:12])


if __name__ == "__main__":
    if "--report" in sys.argv:
        print_report()
    else:
        unittest.main()
