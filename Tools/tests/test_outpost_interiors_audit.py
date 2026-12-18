"""Comprehensive Outpost Interior Architecture, Connectivity, Density & Uniqueness Audit.

Directly verifies all four player/reviewer requirements across BOTH:
  1. `Tools/sites/outpost_interiors_composer.py` (all 17 archetypes & shell profiles x 4 variant_seeds = 68 layouts)
  2. Live generated `spacegame_modular_site_v2` JSONs in `Content/Places/` (50 Arden + 15 Kharis outposts)

Checks enforced:
  1. Flush Thresholds & Zero Popping-Out Hallways:
     - Every portal on every room module lies strictly on its outer AABB wall plane (`<= 0.025 m`)
     - Every mated portal pair kisses flush (`<= 0.05 m`, `|dz| <= 0.015 m`)
     - 0 module AABB overlaps, 0 unplugged interior portals, 0 exterior-shell protrusions,
       100% carved exterior doorway alignment (`<= 0.05 m`), 100.0% 3D BFS room & node reachability
  2. Meaningful Location-Appropriate Interiors:
     - Military Bases (Fort Halcyon, Citadel Vanguard, Aegis, Fort Dust-7, Red-Bastion):
       hangars wired directly into interior corridors + canonical physicalized `elevators[]` reaching
       elevated Control Tower HQ Bridge (`Z >= 24..32 m`)
     - Refineries (Cascade Alloy, Tideforge, Meridian South, Port Solace, Northsea, Red-Slag):
       vast 36x24x16m (864 m^2) high-bay smelter cavern (`oii_monumental_smelter_hall_36m`) +
       3-stop industrial foundry elevator + connected East/West wings
     - Cargo Ports (Amberfield, Cascade Alloy, Highreach, Port Solace, Northsea):
       walkable 24x16x8m (384 m^2) cargo loading bay (`oii_cargo_loading_bay_24m`) connected directly
       to 1F/2F customs/logistics/manifest rooms + 2-stop freight elevator
     - Mines & Settlements (Obsidian Rift, Deepvein Gorge, Crimson Maw, Lars-Ridge, Sirocco Arch):
       deep mine cage elevator (0m -> -8m) & domed adobe homestead/waystation interiors
  3. Zero Empty Rooms & Zero Collisions:
     - Every non-shaft walkable room `>= 25 m^2` has `>= 4` verified `mk*` props with 0 prop overlaps,
       0 baked-furniture overlaps, 0 out-of-bounds, 0 doorway intrusions, 0 walkway intrusions,
       0 NPC-obstacle collisions (including HQ Bridge Commander clear of holographic war-table!),
       and 100% imported `.uasset` availability under `Content/Art/Modular/`
  4. No Copy-Paste Outposts:
     - All 15 multi-room composer profiles generate 4/4 pairwise distinct layouts across `variant_seed` 0..3
     - Generated Arden & Kharis JSONs have distinct interior compositions across sister military bases,
       refineries, cargo ports, mines, and grand citadels
  5. Zero Terrace-Pad Curb/Bollard Floor Intrusion:
     - 0 `gw_concrete_terrace_pad_*` curbs/bollards poking through ANY walkable interior or hangar floor
       across all 65 regenerated Arden & Kharis site JSONs
"""

from __future__ import annotations

import collections
import json
import math
import pathlib
import sys
import unittest
from typing import Any

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
SITES_DIR = REPO_ROOT / "Tools" / "sites"
PLACES_DIR = REPO_ROOT / "Content" / "Places"
MODULAR_ART_DIR = REPO_ROOT / "Content" / "Art" / "Modular"

if str(SITES_DIR) not in sys.path:
    sys.path.insert(0, str(SITES_DIR))

import outpost_interiors_composer as oic  # noqa: E402


def _load_site(site_id: str) -> dict[str, Any]:
    path = PLACES_DIR / f"{site_id}.json"
    if not path.is_file():
        raise AssertionError(f"Expected generated outpost JSON missing: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def _site_part_counts(doc: dict[str, Any]) -> collections.Counter[str]:
    pids = doc.get("block_part_ids") or []
    counts: collections.Counter[str] = collections.Counter()
    for row in doc.get("instances", []):
        bi = int(row[0])
        if 0 <= bi < len(pids):
            counts[pids[bi]] += 1
    return counts


def _site_interior_room_signature(doc: dict[str, Any]) -> tuple[tuple[str, int], ...]:
    """Counts of walkable interior room modules (`oim_*`/`oii_*`/`oif_*`) excluding shafts/caps."""
    c = _site_part_counts(doc)
    return tuple(
        sorted(
            (pid, cnt)
            for pid, cnt in c.items()
            if pid in oic.PART_SPECS and pid not in oic.NON_FURNISHED_SHAFT_PARTS
        )
    )


class TestOutpostInteriorsAudit(unittest.TestCase):
    """End-to-end verification of all outpost interior architecture & connectivity requirements."""

    def test_01_flush_thresholds_zero_protrusions_and_full_3d_bfs_all_68_variants(self) -> None:
        # First verify vestibule / decon modules have 100% flush back-wall portals (no mid-room frame!)
        for pid in ("oim_airlock_blast_vestibule_8m", "oii_miner_locker_and_decon_10m"):
            spec = oic.PART_SPECS[pid]
            fw, fd, _ = spec["footprint_m"]
            for p in spec["portals"]:
                px, py, _ = p["pos"]
                nx, ny, _ = p["normal"]
                if abs(nx) > abs(ny):
                    self.assertAlmostEqual(abs(px), fw * 0.5, places=3, msg=f"{pid}.{p['id']} not flush on X wall")
                else:
                    self.assertAlmostEqual(abs(py), fd * 0.5, places=3, msg=f"{pid}.{p['id']} not flush on Y wall")

        # Audit all 17 archetypes/shell profiles across variant_seed 0..3 AND rotated world placement
        all_profiles = oic.ARCHETYPES + oic.SHELL_PROFILES
        self.assertEqual(len(all_profiles), 17)
        for arch in all_profiles:
            for vs in range(4):
                yaw = (vs * 90.0 - 90.0) % 360.0 if vs < 3 else 22.5
                origin = (10.0 * vs, -15.0 * vs, 3.6 if vs % 2 else 0.0)
                layout = oic.compose_outpost_interior(arch, origin=origin, yaw_deg=yaw, variant_seed=vs)
                v = layout["validation"]
                fl = v["flush_thresholds"]
                sc = v["shell_containment"]

                self.assertTrue(v["passed"], f"{arch} (vs={vs}) failed validation: {v}")
                self.assertEqual(v["overlap_count"], 0, f"{arch} (vs={vs}) overlaps: {v['overlaps']}")
                self.assertEqual(v["unplugged_portal_count"], 0, f"{arch} (vs={vs}) unplugged: {v['unplugged_portals']}")
                self.assertEqual(v["bfs_room_pct"], 100.0, f"{arch} (vs={vs}) unreachable rooms: {v['unreachable_rooms']}")
                self.assertEqual(v["bfs_node_pct"], 100.0, f"{arch} (vs={vs}) incomplete walk graph")

                # Flush thresholds & wall junctions
                self.assertTrue(fl["passed"], f"{arch} (vs={vs}) non-flush thresholds: {fl['errors']}")
                self.assertLessEqual(fl["max_portal_wall_err_m"], 0.025)
                self.assertLessEqual(fl["max_mated_portal_gap_m"], 0.05)

                # Shell containment & exterior doorway alignment
                self.assertTrue(sc["passed"], f"{arch} (vs={vs}) shell failure: {sc}")
                self.assertEqual(sc["protrusion_count"], 0)
                if sc["has_shell_spec"]:
                    self.assertEqual(sc["doorway_aligned_count"], sc["doorway_count"])
                    self.assertLessEqual(sc["max_doorway_err_m"], 0.05)

    def test_02_meaningful_location_appropriate_interiors_composer_and_places_jsons(self) -> None:
        # A. Military Bases: Hangar wired into corridors + Control Tower wired via canonical elevator to HQ Bridge!
        for sid in ("arden_loc_25", "arden_loc_26", "arden_loc_27", "arden_loc_34", "arden_loc_43", "kharis_loc_07", "kharis_loc_15"):
            doc = _load_site(sid)
            c = _site_part_counts(doc)
            has_hangar_link = (c["oim_hangar_access_airlock_12m"] > 0 or c["oim_hangar_mech_bay_12m"] > 0)
            self.assertTrue(has_hangar_link, f"{sid} missing hangar-to-corridor link module")
            self.assertGreater(c["oim_control_tower_hq_bridge_16m"], 0, f"{sid} missing elevated HQ Bridge")
            elevs = doc.get("elevators", [])
            self.assertGreaterEqual(len(elevs), 2, f"{sid} missing physicalized military elevators")
            tower_elevs = [
                ev for ev in elevs
                if len(ev.get("stops_z_m", [])) >= 2
                and (max(ev["stops_z_m"]) - min(ev["stops_z_m"])) >= 20.0
            ]
            self.assertGreaterEqual(len(tower_elevs), 1, f"{sid} missing high-rise control-tower/citadel elevator")
            for ev in elevs:
                self.assertTrue(ev.get("shaft_id"))
                self.assertTrue(ev.get("cab_ue_static_mesh"))
                self.assertGreaterEqual(len(ev.get("stops", [])), 2)
                self.assertGreaterEqual(len(ev.get("call_panels", [])), 2)
                self.assertGreaterEqual(len(ev.get("walk_links", [])), 1)

        # B. Refineries: Colossal 36x24x16m (864 m^2) High-Bay Smelter Hall + 3-stop foundry elevator + wings!
        for sid in ("arden_loc_40", "arden_loc_41", "arden_loc_42", "arden_loc_49", "arden_loc_50", "kharis_loc_11"):
            doc = _load_site(sid)
            c = _site_part_counts(doc)
            self.assertGreaterEqual(c["oii_monumental_smelter_hall_36m"], 1, f"{sid} missing 36m monumental smelter hall")
            fw, fd, fh = oic.PART_SPECS["oii_monumental_smelter_hall_36m"]["footprint_m"]
            self.assertGreaterEqual(fw * fd, 800.0)
            self.assertGreaterEqual(fh, 16.0)
            smelter_elevs = [
                ev for ev in doc.get("elevators", [])
                if "smelter" in ev.get("shaft_id", "").lower() and len(ev.get("stops_z_m", [])) >= 3
            ]
            self.assertGreaterEqual(len(smelter_elevs), 1, f"{sid} missing 3-stop foundry smelter elevator")

        # C. Cargo Ports: Walkable 24x16x8m Cargo Loading Bay wired to logistics/customs/warehouse + freight lift!
        for sid in ("arden_loc_33", "arden_loc_40", "arden_loc_42", "arden_loc_47", "arden_loc_49", "arden_loc_50"):
            doc = _load_site(sid)
            c = _site_part_counts(doc)
            self.assertGreaterEqual(c["oii_cargo_loading_bay_24m"], 1, f"{sid} missing 24m cargo loading bay")
            cargo_elevs = [
                ev for ev in doc.get("elevators", [])
                if "cargo" in ev.get("shaft_id", "").lower() and len(ev.get("stops_z_m", [])) >= 2
            ]
            self.assertGreaterEqual(len(cargo_elevs), 1, f"{sid} missing cargo port freight elevator")

        # D. Subsurface Mines: Heavy mine elevator cage (0m -> -8m) + deep drill bunker + ore crusher!
        for sid in ("arden_loc_37", "arden_loc_45", "kharis_loc_14"):
            doc = _load_site(sid)
            c = _site_part_counts(doc)
            self.assertGreaterEqual(c["oii_drill_bunker_subsurface_12m"], 1, f"{sid} missing subsurface drill bunker")
            self.assertGreaterEqual(c["oii_heavy_mine_elevator_cage_6m"], 2, f"{sid} missing mine cage lift stations")
            mine_elevs = [
                ev for ev in doc.get("elevators", [])
                if min(ev.get("stops_z_m", [0.0])) <= -7.5
            ]
            self.assertGreaterEqual(len(mine_elevs), 1, f"{sid} missing -8m subsurface mine cage elevator")

        # E. Frontier Settlements: Domed adobe living, cantina, cistern, roof stairs
        homestead = _site_part_counts(_load_site("kharis_loc_01"))
        self.assertGreaterEqual(homestead["oif_domed_homestead_living_8m"], 2)
        self.assertGreaterEqual(homestead["oif_interior_adobe_stairs_6m"], 1)
        waystation = _site_part_counts(_load_site("kharis_loc_06"))
        self.assertGreaterEqual(waystation["oif_cantina_bar_main_12m"], 1)
        self.assertGreaterEqual(waystation["oif_salvage_mechanic_bay_12m"], 1)
        self.assertGreaterEqual(waystation["oif_smuggler_vault_room_10m"], 1)

    def test_03_zero_empty_rooms_zero_prop_or_npc_collisions(self) -> None:
        # 1. Verify every single prop in INTERIOR_PROP_SPECS has an imported UE5 .uasset on disk!
        for prop_pid, (_bmin, _bmax, ue_folder) in oic.INTERIOR_PROP_SPECS.items():
            rel = ue_folder.removeprefix("/Game/Art/Modular/")
            uasset = MODULAR_ART_DIR / rel / f"SM_{prop_pid}.uasset"
            self.assertTrue(uasset.is_file(), f"Missing UE5 uasset for interior prop '{prop_pid}': {uasset}")

        # 2. Verify every >= 25 m^2 furnished room across all 17 x 4 = 68 composer layouts has >= 4 props & 0 collisions
        for arch in oic.ARCHETYPES + oic.SHELL_PROFILES:
            for vs in range(4):
                layout = oic.compose_outpost_interior(arch, variant_seed=vs)
                pa = layout["validation"]["prop_audit"]
                self.assertTrue(pa["passed"], f"{arch} (vs={vs}) prop/NPC audit failed: {pa}")
                self.assertEqual(pa["sparse_room_count"], 0, f"{arch} (vs={vs}) sparse rooms: {pa['sparse_rooms']}")
                self.assertGreaterEqual(pa["min_room_props"], 4, f"{arch} (vs={vs}) min_room_props < 4")
                self.assertEqual(pa["prop_overlap_count"], 0)
                self.assertEqual(pa["baked_overlap_count"], 0)
                self.assertEqual(pa["oob_count"], 0)
                self.assertEqual(pa["doorway_violation_count"], 0)
                self.assertEqual(pa["walkway_violation_count"], 0)
                self.assertEqual(pa["npc_obstacle_violation_count"], 0, f"{arch} (vs={vs}) NPC hits: {pa['npc_violations']}")

        # 3. Verify ALL 27 regenerated enterable site JSONs actually emit dense interior props (ZERO bare sites!)
        enterable_min_props = {
            "arden_loc_25": 80,   # Fort Halcyon
            "arden_loc_26": 80,   # Camp Valiant
            "arden_loc_27": 80,   # Highguard Garrison
            "arden_loc_33": 25,   # Amberfield Port
            "arden_loc_34": 90,   # Aegis Skybase
            "arden_loc_37": 70,   # Obsidian Rift
            "arden_loc_40": 80,   # Tideforge Refinery
            "arden_loc_41": 80,   # Meridian South
            "arden_loc_42": 80,   # Cascade Alloy Refinery (was 1!)
            "arden_loc_43": 250,  # Citadel Vanguard
            "arden_loc_45": 100,  # Deepvein Gorge
            "arden_loc_47": 25,   # Highreach Regional Town
            "arden_loc_49": 120,  # Port Solace (was 0!)
            "arden_loc_50": 120,  # Northsea Sovereign (was 0!)
            "kharis_loc_01": 20,  # Lars-Ridge Homestead
            "kharis_loc_06": 50,  # Sirocco Arch Waystation
            "kharis_loc_07": 90,  # Fort Dust-7
            "kharis_loc_11": 30,  # Red-Slag Smelter Works (was 0!)
            "kharis_loc_14": 100, # Crimson Maw (was 0!)
            "kharis_loc_15": 250, # Citadel Red-Bastion
        }
        for sid, min_mk in enterable_min_props.items():
            c = _site_part_counts(_load_site(sid))
            mk_total = sum(cnt for pid, cnt in c.items() if pid in oic.INTERIOR_PROP_SPECS)
            self.assertGreaterEqual(mk_total, min_mk, f"{sid} has too few interior props ({mk_total} < {min_mk})")

        # 4. Regression test for live UE bug: HQ Bridge Commander NPCs on Fort Halcyon, Citadel Vanguard &
        #    Fort Dust-7 must NOT sit inside the central holographic war-table!
        for sid in ("arden_loc_25", "arden_loc_43", "kharis_loc_07"):
            doc = _load_site(sid)
            pids = doc["block_part_ids"]
            hq_insts = [r for r in doc["instances"] if pids[int(r[0])] == "oim_control_tower_hq_bridge_16m"]
            self.assertGreaterEqual(len(hq_insts), 1, f"{sid} missing HQ Bridge")
            hq_baked = oic.MODULE_BAKED_OBSTACLES["oim_control_tower_hq_bridge_16m"]
            hq_npcs_found = 0
            for hq in hq_insts:
                hx, hy, hz, hyaw = float(hq[2]), float(hq[3]), float(hq[4]), float(hq[5])
                for spot in doc.get("npc_spots", []):
                    pos = spot.get("point") or spot.get("pos") or spot.get("loc")
                    if not pos or abs(float(pos[2]) - hz) > 0.5:
                        continue
                    lx, ly = oic._rot_xy(float(pos[0]) - hx, float(pos[1]) - hy, -hyaw)
                    if -8.0 <= lx <= 8.0 and -7.0 <= ly <= 7.0:
                        hq_npcs_found += 1
                        npc_box = (lx - 0.28, ly - 0.28, 0.0, lx + 0.28, ly + 0.28, 1.8)
                        for ob in hq_baked:
                            self.assertFalse(
                                oic._aabb_overlap_3d(npc_box, ob),
                                f"{sid} HQ Bridge NPC '{spot}' collides with baked obstacle {ob} at local=({lx:.2f},{ly:.2f})!",
                            )
            self.assertGreaterEqual(hq_npcs_found, 1, f"Expected HQ Bridge Commander NPC inside {sid} Control Tower")

    def test_04_no_copy_paste_outposts_composer_and_places_jsons(self) -> None:
        # 1. Composer-level structural diversity: all 15 multi-room profiles have 4/4 pairwise distinct topologies!
        multi_room_profiles = [
            arch for arch in (oic.ARCHETYPES + oic.SHELL_PROFILES)
            if arch not in ("shell_control_tower_32m", "shell_command_monolith_56m")
        ]
        self.assertEqual(len(multi_room_profiles), 15)
        for arch in multi_room_profiles:
            sigs = set()
            for vs in range(4):
                layout = oic.compose_outpost_interior(arch, variant_seed=vs)
                sig = tuple(
                    (m["part_id"], tuple(round(c, 2) for c in m["loc"]), round(m["yaw_deg"], 1))
                    for m in layout["modules"]
                )
                sigs.add(sig)
            self.assertEqual(len(sigs), 4, f"{arch} only produced {len(sigs)}/4 distinct module topologies")

        # Even single-shaft vertical towers must vary their prop dressing across variant_seed 0..3
        for tower_arch in ("shell_control_tower_32m", "shell_command_monolith_56m"):
            prop_sigs = set()
            for vs in range(4):
                layout = oic.compose_outpost_interior(tower_arch, variant_seed=vs)
                psig = tuple((p["part_id"], tuple(round(c, 2) for c in p["local_loc"])) for p in layout["interior_props"])
                prop_sigs.add(psig)
            self.assertEqual(len(prop_sigs), 4, f"{tower_arch} did not vary interior prop dressing across seeds")

        # 2. Live generated site JSONs across sister outposts must NOT be copy-pasted!
        site_groups = {
            "small_military_garrisons": ("arden_loc_25", "arden_loc_26", "arden_loc_27", "kharis_loc_07"),
            "medium_military_citadels": ("arden_loc_34", "arden_loc_35", "arden_loc_36"),
            "medium_open_pit_mines":    ("arden_loc_37", "arden_loc_38", "arden_loc_39"),
            "refineries":               ("arden_loc_40", "arden_loc_41", "arden_loc_42", "kharis_loc_11"),
            "large_grand_citadels":     ("arden_loc_43", "arden_loc_44", "kharis_loc_15"),
            "large_megamines":          ("arden_loc_45", "arden_loc_46", "kharis_loc_14"),
            "large_deepwater_ports":    ("arden_loc_49", "arden_loc_50"),
        }
        for group_name, site_ids in site_groups.items():
            sigs = {_site_interior_room_signature(_load_site(sid)) for sid in site_ids}
            self.assertEqual(
                len(sigs),
                len(site_ids),
                f"Copy-paste outpost interiors detected in {group_name}: only {len(sigs)}/{len(site_ids)} unique room compositions!",
            )

    def test_05_zero_terrace_pad_curb_intrusion_across_all_65_outpost_jsons(self) -> None:
        all_sites = sorted(PLACES_DIR.glob("arden_loc_*.json")) + sorted(PLACES_DIR.glob("kharis_loc_*.json"))
        self.assertEqual(len(all_sites), 65, f"Expected 50 Arden + 15 Kharis sites, found {len(all_sites)}")

        intrusions: list[str] = []
        for path in all_sites:
            doc = json.loads(path.read_text(encoding="utf-8"))
            pids = doc.get("block_part_ids") or []
            insts = doc.get("instances", [])
            ex_aabbs: list[tuple[float, float, float, float, float, float]] = []
            pads: list[tuple[str, float, float, float, float, float]] = []
            for row in insts:
                pid = pids[int(row[0])]
                x, y, z, yaw = float(row[2]), float(row[3]), float(row[4]), float(row[5])
                sc = float(row[8]) if len(row) >= 9 else 1.0
                if pid in oic.PART_SPECS and oic.PART_SPECS[pid].get("walks"):
                    ex_aabbs.append(oic._world_aabb(pid, (x, y, z), yaw))
                elif pid == "m45_garrison_hangar_monolith":
                    rad = math.radians(yaw)
                    ca, sa = math.cos(rad), math.sin(rad)
                    xs = [x + (lx * sc) * ca - (ly * sc) * sa for lx in (2.0, 30.0) for ly in (-20.0, 22.0)]
                    ys = [y + (lx * sc) * sa + (ly * sc) * ca for lx in (2.0, 30.0) for ly in (-20.0, 22.0)]
                    ex_aabbs.append((min(xs), min(ys), z, max(xs), max(ys), z + 4.0 * sc))
                if pid in ("gw_concrete_terrace_pad_24m", "gw_concrete_terrace_pad_12m"):
                    pads.append((pid, x, y, z, yaw, sc))

            if not ex_aabbs:
                continue
            for pid, px, py, pz, pyaw, sc in pads:
                hw = (12.0 if "24m" in pid else 6.0) * sc
                rad = math.radians(pyaw)
                r = hw * (abs(math.cos(rad)) + abs(math.sin(rad)))
                for ea in ex_aabbs:
                    if (
                        min(px + r, ea[3]) - max(px - r, ea[0]) > 0.20
                        and min(py + r, ea[4]) - max(py - r, ea[1]) > 0.20
                        and pz + 0.92 * sc > ea[2] + 0.04
                        and pz <= ea[2] + 0.45
                    ):
                        intrusions.append(f"{path.name}: {pid} at ({px:.1f},{py:.1f},{pz:.2f}) intrudes interior floor Z={ea[2]:.2f}")
                        break

        self.assertEqual(intrusions, [], f"Terrace pad curb/bollard floor intrusions found:\n" + "\n".join(intrusions[:20]))


if __name__ == "__main__":
    unittest.main()
