#!/usr/bin/env python3
"""Strict Geometry, Connectivity, Ship Clearance & Differentiation QA Tests for
Modular Component-Based Orbital Stations (`test_orbital_station_variants.py`).

Validates:
  1. Master catalog (`Content/Data/World/orbital_station_variants.json`) & all 12
     standalone station manifests (`Content/Data/World/Stations/*.json`).
  2. 100% real verified Tier-3 mesh IDs (0 invented IDs, 0 Tier-1 `/Game/Blocks/` legacy parts).
  3. 100% exterior structural connectivity (both logical socket tree AND physical 3D AABB contact <= 1.5m).
  4. Zero hull/hangar/pad/approach clearance collisions across all 12 stations.
  5. Valid V7 ship hangar/pad/berth envelopes clearing all 8 V7 ships (incl. wyvern_v7, foundry_v7, bastion_v7).
  6. 100% walkable pressurized interiors (connected room graph, >= 2.4m doors/corridors, >= 2.8m ceilings,
     non-overlapping room footprints, unobstructed doorways & central walkways).
  7. Distinct architectural silhouettes & component sets across all 4 classes + uniqueness of all 12 variants.
"""

from __future__ import annotations

import json
import math
import sys
import unittest
from collections import Counter, deque
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
WORLD_TOOLS_DIR = PROJECT_ROOT / "Tools" / "world"
if str(WORLD_TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(WORLD_TOOLS_DIR))

import generate_orbital_stations as gos  # noqa: E402


EXPECTED_CLASSES = {"trade_transit", "orbital_mining", "orbital_refinery", "orbital_cargo"}
EXPECTED_SOCKETS = {
    "spine_fore",
    "spine_aft",
    "port_arm",
    "starboard_arm",
    "dorsal_tower",
    "ventral_keel",
    "hangar_bay",
    "concourse_node",
    "radiator_wing",
    "industrial_pod",
}
EXPECTED_V7_SHIPS = {
    "shrike_v7",
    "wyvern_v7",
    "kestrel_v7",
    "nightjar_v7",
    "sovereign_v7",
    "halcyon_v7",
    "foundry_v7",
    "bastion_v7",
}
EXPECTED_HERO_IDS = {
    "arden_highport_trade",
    "kharis_belt_mining",
    "cinder_orbit_refinery",
    "vesper_freight_terminal",
}


class TestOrbitalStationVariants(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tier3_catalog = gos.load_tier3_catalog()
        cls.ships_v7 = gos.load_v7_ship_envelopes()
        cls.assert_catalog_exists()
        cls.master = json.loads(gos.CATALOG_OUT_PATH.read_text(encoding="utf-8"))
        cls.stations: dict[str, dict] = {}
        for entry in cls.master["stations"]:
            sid = entry["station_id"]
            mpath = PROJECT_ROOT / entry["manifest_path"]
            assert mpath.exists(), f"Missing station manifest: {mpath}"
            cls.stations[sid] = json.loads(mpath.read_text(encoding="utf-8"))

    @classmethod
    def assert_catalog_exists(cls) -> None:
        assert gos.CATALOG_OUT_PATH.exists(), f"Missing master catalog: {gos.CATALOG_OUT_PATH}"

    # ------------------------------------------------------------------
    # 1. Master Catalog, Sockets, Classes & Wave 2 Specialty List
    # ------------------------------------------------------------------
    def test_01_catalog_structure_classes_sockets_and_counts(self) -> None:
        self.assertEqual(set(self.master["station_classes"].keys()), EXPECTED_CLASSES)
        self.assertEqual(set(self.master["connector_sockets"].keys()), EXPECTED_SOCKETS)
        self.assertEqual(self.master["station_count"], 12)
        self.assertEqual(self.master["hero_station_count"], 4)
        self.assertEqual(self.master["procedural_variant_count"], 8)
        self.assertEqual(len(self.stations), 12)

        hero_ids = {s["station_id"] for s in self.master["stations"] if s["is_hero_variant"]}
        self.assertEqual(hero_ids, EXPECTED_HERO_IDS)

        # Each of the 4 classes must have exactly 1 hero + 2 procedural variants (3 total)
        by_class = Counter(s["station_class"] for s in self.master["stations"])
        for cls_id in EXPECTED_CLASSES:
            self.assertEqual(by_class[cls_id], 3, f"Expected 3 variants for class {cls_id}")

        # Wave 2 optional specialty Blender components (4-8 crisp entries)
        w2 = self.master.get("wave2_specialty_blender_components", [])
        self.assertGreaterEqual(len(w2), 4)
        self.assertLessEqual(len(w2), 8)
        for comp in w2:
            self.assertIn(comp["socket_type"], EXPECTED_SOCKETS)
            self.assertTrue(comp["id"].startswith("orb3_"))
            self.assertTrue(len(comp["target_classes"]) >= 1)

    # ------------------------------------------------------------------
    # 2. 100% Real Verified Tier-3 Mesh IDs (0 Invented / 0 Legacy)
    # ------------------------------------------------------------------
    def test_02_every_mesh_id_exists_in_real_tier3_manifests(self) -> None:
        self.assertGreater(len(self.tier3_catalog), 400, "Tier-3 catalog failed to load")

        # Verify class signature mesh IDs in master catalog
        for cls_id, cls_spec in self.master["station_classes"].items():
            for key in ("signature_exterior_ids", "signature_interior_ids"):
                for mid in cls_spec[key]:
                    self.assertIn(mid, self.tier3_catalog, f"Invented ID '{mid}' in class {cls_id}.{key}")

        # Verify every mesh ID & UE static mesh path in all 12 station manifests
        for sid, st in self.stations.items():
            self.assertEqual(st["schema"], "spacegame_modular_site_v2", sid)
            self.assertTrue(st["in_orbit"], sid)
            self.assertEqual(st["kind"], "station", sid)
            self.assertFalse(st["auto_support_pylons"], sid)
            self.assertEqual(len(st["blocks"]), len(st["block_part_ids"]), sid)

            for ue_path, part_id in zip(st["blocks"], st["block_part_ids"]):
                self.assertIn(part_id, self.tier3_catalog, f"[{sid}] Unknown mesh_id '{part_id}'")
                self.assertTrue(ue_path.startswith("/Game/Art/Modular/"), f"[{sid}] Non-modular path: {ue_path}")
                self.assertNotIn("/Game/Blocks/", ue_path, f"[{sid}] Legacy Tier-1 block forbidden!")
                self.assertFalse(part_id.startswith("sc_"), f"[{sid}] Legacy sc_* part forbidden: {part_id}")
                self.assertEqual(ue_path, self.tier3_catalog[part_id]["static_mesh"], f"[{sid}] Path mismatch for {part_id}")

            # Verify every instance row references valid block & palette indices
            n_blocks = len(st["blocks"])
            n_pals = len(st["palette_names"])
            for row in st["instances"]:
                self.assertEqual(len(row), 9, f"[{sid}] Expected 9-element modular_v2 instance tuple")
                self.assertGreaterEqual(row[0], 0)
                self.assertLess(row[0], n_blocks)
                self.assertGreaterEqual(row[1], 0)
                self.assertLess(row[1], n_pals)

            # Verify every node in structural_graph exists in Tier-3 catalog
            for node in st["structural_graph"]["nodes"]:
                self.assertIn(node["mesh_id"], self.tier3_catalog, f"[{sid}] Node mesh_id not in catalog: {node['mesh_id']}")

    # ------------------------------------------------------------------
    # 3. 100% Exterior Structural Connectivity (ZERO Floating Pieces!)
    # ------------------------------------------------------------------
    def test_03_exterior_structural_graph_100_percent_connected_no_floating(self) -> None:
        for sid, st in self.stations.items():
            ext_nodes = [
                n for n in st["structural_graph"]["nodes"]
                if n["layer"] in ("exterior_structural", "pad_equipment")
            ]
            self.assertGreaterEqual(len(ext_nodes), 12, f"[{sid}] Too few exterior structural modules")
            by_id = {n["node_id"]: n for n in ext_nodes}
            root_id = st["structural_graph"]["root_node_id"]
            self.assertIn(root_id, by_id, f"[{sid}] Missing root node {root_id}")

            # 3A. Logical socket tree connectivity from root_id
            children: dict[str, list[str]] = {nid: [] for nid in by_id}
            for n in ext_nodes:
                pid = n["parent_node_id"]
                if n["node_id"] == root_id:
                    self.assertIsNone(pid)
                else:
                    self.assertIn(pid, by_id, f"[{sid}] Orphan exterior node {n['node_id']} -> missing parent {pid}")
                    self.assertIn(n["attached_socket"], EXPECTED_SOCKETS, f"[{sid}] Invalid socket on {n['node_id']}")
                    children[pid].append(n["node_id"])

            visited = set()
            q = deque([root_id])
            while q:
                cur = q.popleft()
                if cur in visited:
                    continue
                visited.add(cur)
                for nxt in children[cur]:
                    q.append(nxt)
            self.assertEqual(len(visited), len(ext_nodes), f"[{sid}] Disconnected logical exterior tree!")

            # 3B. Physical 3D AABB contact across EVERY structural parent-child edge (dist <= 1.5m)
            for n in ext_nodes:
                pid = n["parent_node_id"]
                if pid is None:
                    continue
                parent = by_id[pid]
                dist = gos.aabb_distance(parent["world_min"], parent["world_max"], n["world_min"], n["world_max"])
                self.assertLessEqual(
                    dist, 1.5,
                    f"[{sid}] FLOATING EXTERIOR COMPONENT: '{n['node_id']}' ({n['mesh_id']}) is {dist:.2f}m from parent '{pid}' ({parent['mesh_id']})!",
                )

            # 3C. Physical 3D AABB adjacency graph forms ONE single connected component
            phys_adj: dict[str, list[str]] = {nid: [] for nid in by_id}
            ext_list = list(ext_nodes)
            for i in range(len(ext_list)):
                for j in range(i + 1, len(ext_list)):
                    a, b = ext_list[i], ext_list[j]
                    if gos.aabb_distance(a["world_min"], a["world_max"], b["world_min"], b["world_max"]) <= 1.5:
                        phys_adj[a["node_id"]].append(b["node_id"])
                        phys_adj[b["node_id"]].append(a["node_id"])
            p_vis = set()
            pq = deque([root_id])
            while pq:
                cur = pq.popleft()
                if cur in p_vis:
                    continue
                p_vis.add(cur)
                for nxt in phys_adj[cur]:
                    pq.append(nxt)
            self.assertEqual(
                len(p_vis), len(ext_nodes),
                f"[{sid}] Physical AABB graph has detached floating components: {set(by_id) - p_vis}",
            )

    # ------------------------------------------------------------------
    # 4. Zero Hull / Hangar Clearance Collisions + Full 8-Ship V7 Envelopes
    # ------------------------------------------------------------------
    def test_04_zero_hangar_pad_clearance_collisions_and_v7_ship_fit(self) -> None:
        self.assertEqual(set(self.ships_v7.keys()), EXPECTED_V7_SHIPS, "Expected all 8 V7 ship reports")

        for sid, st in self.stations.items():
            # Every station must clear ALL 8 V7 ships (including wyvern_v7, foundry_v7, bastion_v7)
            self.assertEqual(
                set(st["v7_ships_supported"]), EXPECTED_V7_SHIPS,
                f"[{sid}] Missing V7 ship support: {EXPECTED_V7_SHIPS - set(st['v7_ships_supported'])}",
            )

            # Re-verify every V7 ship physically fits inside at least one station envelope with >= 2.0m margin
            envelopes = st["hangar_envelopes"]
            self.assertGreaterEqual(len(envelopes), 3, f"[{sid}] Expected >= 3 pads/hangars/berths")
            for ship_id, sinfo in self.ships_v7.items():
                sl, sw, sh = sinfo["length_m"], sinfo["width_m"], sinfo["height_m"]
                fits = any(
                    ((e["envelope_lwh_m"][0] >= sl + 2.0 and e["envelope_lwh_m"][1] >= sw + 2.0)
                     or (e["envelope_lwh_m"][0] >= sw + 2.0 and e["envelope_lwh_m"][1] >= sl + 2.0))
                    and e["envelope_lwh_m"][2] >= sh + 2.0
                    for e in envelopes
                )
                self.assertTrue(fits, f"[{sid}] No hangar/pad envelope fits {ship_id} ({sl}x{sw}x{sh}m)")

            # Strict 3D AABB collision test: ZERO non-support exterior structural meshes inside any
            # landing pad clearance box OR its 90m outward ship approach corridor!
            ext_nodes = [
                n for n in st["structural_graph"]["nodes"]
                if n["layer"] in ("exterior_structural", "pad_equipment")
            ]
            for env in envelopes:
                support_set = set(env["support_node_ids"])
                cmin, cmax = env["clearance_min"], env["clearance_max"]
                amin, amax = env["approach_min"], env["approach_max"]
                for node in ext_nodes:
                    if node["node_id"] in support_set:
                        continue
                    self.assertFalse(
                        gos.aabb_intersects_strict(cmin, cmax, node["world_min"], node["world_max"], eps=0.25),
                        f"[{sid}] CLEARANCE COLLISION: exterior '{node['node_id']}' ({node['mesh_id']}) "
                        f"world={node['world_min']}..{node['world_max']} collides with {env['pad_name']} "
                        f"clearance={cmin}..{cmax}!",
                    )
                    self.assertFalse(
                        gos.aabb_intersects_strict(amin, amax, node["world_min"], node["world_max"], eps=0.25),
                        f"[{sid}] APPROACH COLLISION: exterior '{node['node_id']}' ({node['mesh_id']}) "
                        f"world={node['world_min']}..{node['world_max']} blocks approach of {env['pad_name']} "
                        f"approach={amin}..{amax}!",
                    )

    # ------------------------------------------------------------------
    # 5. 100% Walkable Pressurized Interior Concourse & Unobstructed Doors
    # ------------------------------------------------------------------
    def test_05_walkable_pressurized_interior_connectivity_and_clearance(self) -> None:
        for sid, st in self.stations.items():
            ig = st["interior_graph"]
            rooms = ig["rooms"]
            doors = ig["doors"]
            room_by_id = {r["room_id"]: r for r in rooms}
            self.assertIn("int_concourse_main", room_by_id, f"[{sid}] Missing main concourse")
            self.assertIn("int_hangar_airlock", room_by_id, f"[{sid}] Missing hangar airlock")
            self.assertIn("int_control_room", room_by_id, f"[{sid}] Missing control room")
            self.assertIn("int_crew_bunks", room_by_id, f"[{sid}] Missing crew bunks")

            # 5A. Minimum architectural clearances: >= 2.4m wide doors/corridors, >= 2.8m ceiling
            for r in rooms:
                self.assertGreaterEqual(r["walkable_width_m"], 2.4, f"[{sid}] Room too narrow: {r['room_id']}")
                self.assertGreaterEqual(r["walkable_depth_m"], 2.4, f"[{sid}] Room too shallow: {r['room_id']}")
                self.assertGreaterEqual(r["ceiling_height_m"], 2.8, f"[{sid}] Ceiling too low: {r['room_id']}")
            for d in doors:
                self.assertGreaterEqual(d["width_m"], 2.4, f"[{sid}] Door too narrow: {d}")
                self.assertGreaterEqual(d["height_m"], 2.8, f"[{sid}] Door too short: {d}")

            # 5B. Room graph 100% connected via doors from int_concourse_main
            adj: dict[str, list[str]] = {rid: [] for rid in room_by_id}
            for d in doors:
                self.assertIn(d["from_room"], room_by_id)
                self.assertIn(d["to_room"], room_by_id)
                adj[d["from_room"]].append(d["to_room"])
                adj[d["to_room"]].append(d["from_room"])
            vis = set()
            q = deque(["int_concourse_main"])
            while q:
                cur = q.popleft()
                if cur in vis:
                    continue
                vis.add(cur)
                for nxt in adj[cur]:
                    q.append(nxt)
            self.assertEqual(len(vis), len(rooms), f"[{sid}] Unreachable interior rooms: {set(room_by_id) - vis}")

            # 5C. Zero overlapping walkable footprints between distinct interior rooms
            for i in range(len(rooms)):
                for j in range(i + 1, len(rooms)):
                    ax0, ay0, ax1, ay1 = rooms[i]["walkable_bounds_xy"]
                    bx0, by0, bx1, by1 = rooms[j]["walkable_bounds_xy"]
                    overlap_x = min(ax1, bx1) - max(ax0, bx0)
                    overlap_y = min(ay1, by1) - max(ay0, by0)
                    self.assertFalse(
                        overlap_x > 0.25 and overlap_y > 0.25,
                        f"[{sid}] Interior rooms '{rooms[i]['room_id']}' and '{rooms[j]['room_id']}' overlap by ({overlap_x:.2f}, {overlap_y:.2f})m!",
                    )

            # 5D. Unobstructed doorways & central >= 2.4m walkable spine (zero MicroKit props blocking doors or lanes!)
            int_props = [n for n in st["structural_graph"]["nodes"] if n["layer"] == "interior_prop"]
            self.assertGreaterEqual(len(int_props), 24, f"[{sid}] Expected dense >= 24 MicroKit interior props")
            for prop in int_props:
                px0, py0 = prop["world_min"][0], prop["world_min"][1]
                px1, py1 = prop["world_max"][0], prop["world_max"][1]
                # Check against every doorway's 2.4m x 2.4m clearance box
                for d in doors:
                    dcx, dcy = d["center"][0], d["center"][1]
                    dx0, dy0, dx1, dy1 = dcx - 1.2, dcy - 1.2, dcx + 1.2, dcy + 1.2
                    self.assertFalse(
                        min(px1, dx1) > max(px0, dx0) + 0.05 and min(py1, dy1) > max(py0, dy0) + 0.05,
                        f"[{sid}] Prop '{prop['node_id']}' blocks doorway {d['from_room']}->{d['to_room']}!",
                    )
                # Check prop stays outside the central 2.4m spine of its owner room
                owner = room_by_id[prop["parent_node_id"]]
                rcx, rcy = owner["center"][0], owner["center"][1]
                blocks_x_lane = (px0 < rcx + 1.2 and px1 > rcx - 1.2)
                blocks_y_lane = (py0 < rcy + 1.2 and py1 > rcy - 1.2)
                self.assertFalse(
                    blocks_x_lane and blocks_y_lane,
                    f"[{sid}] Prop '{prop['node_id']}' obstructs center junction of {owner['room_id']}!",
                )

            # 5E. Player spots & walk paths sit inside valid walkable interior rooms
            def _in_any_room(x: float, y: float) -> bool:
                for r in rooms:
                    x0, y0, x1, y1 = r["walkable_bounds_xy"]
                    if x0 - 0.5 <= x <= x1 + 0.5 and y0 - 0.5 <= y <= y1 + 0.5:
                        return True
                return False

            for ps_name, ps in st["player_spots"].items():
                px, py, pz = ps["point"]
                self.assertAlmostEqual(pz, 0.0, places=2)
                self.assertTrue(_in_any_room(px, py), f"[{sid}] player_spot '{ps_name}' outside walkable rooms!")
            for wp in st["walk_paths"]:
                for pt in wp["points"]:
                    self.assertTrue(_in_any_room(pt[0], pt[1]), f"[{sid}] walk_path point {pt} outside walkable rooms!")

    # ------------------------------------------------------------------
    # 6. Layered Lighting, Silhouette Differentiation & Determinism
    # ------------------------------------------------------------------
    def test_06_distinct_silhouettes_classes_lighting_and_determinism(self) -> None:
        # Verify distinct exterior component sets across the 4 hero classes (Jaccard similarity < 0.55)
        hero_ext_sets: dict[str, set[str]] = {}
        hero_int_sets: dict[str, set[str]] = {}
        for hid in EXPECTED_HERO_IDS:
            st = self.stations[hid]
            scls = st["station_class"]
            hero_ext_sets[scls] = {
                n["mesh_id"] for n in st["structural_graph"]["nodes"] if n["layer"] == "exterior_structural"
            }
            hero_int_sets[scls] = {
                n["mesh_id"] for n in st["structural_graph"]["nodes"] if n["layer"] == "interior_room"
            }

        cls_list = sorted(EXPECTED_CLASSES)
        for i in range(len(cls_list)):
            for j in range(i + 1, len(cls_list)):
                a, b = cls_list[i], cls_list[j]
                ext_jaccard = len(hero_ext_sets[a] & hero_ext_sets[b]) / len(hero_ext_sets[a] | hero_ext_sets[b])
                self.assertLess(
                    ext_jaccard, 0.55,
                    f"Classes '{a}' and '{b}' exterior silhouettes are too similar (Jaccard={ext_jaccard:.2f})!",
                )
                int_jaccard = len(hero_int_sets[a] & hero_int_sets[b]) / len(hero_int_sets[a] | hero_int_sets[b])
                self.assertLess(
                    int_jaccard, 0.65,
                    f"Classes '{a}' and '{b}' interior rooms are too similar (Jaccard={int_jaccard:.2f})!",
                )

        # Verify all 12 stations have distinct architectural fingerprints & layered lighting
        fingerprints = set()
        for sid, st in self.stations.items():
            light_kinds = {l["kind"] for l in st["lights"]}
            self.assertTrue(any("strobe" in k or "beacon" in k for k in light_kinds), f"[{sid}] Missing exterior nav strobes")
            self.assertTrue(any("hangar" in k or "flood" in k or "mooring" in k for k in light_kinds), f"[{sid}] Missing hangar/pad guide lights")
            self.assertTrue(any(k.startswith("interior_") for k in light_kinds), f"[{sid}] Missing interior lighting pools")

            fp = (
                st["station_class"],
                tuple(sorted(Counter(n["mesh_id"] for n in st["structural_graph"]["nodes"]).items())),
                st["lighting_profile"]["interior_color_temp_k"],
                tuple(st["bounds"]["span_x_m" if False else "x"]),
            )
            self.assertNotIn(fp, fingerprints, f"[{sid}] Duplicate variant fingerprint detected!")
            fingerprints.add(fp)

        # Deterministic regeneration parity: re-running compose_orbital_station reproduces exact JSON
        spec0 = gos.STATION_MANIFEST_SPECS[0]
        regen = gos.compose_orbital_station(spec0, self.tier3_catalog, self.ships_v7)
        self.assertEqual(
            json.dumps(regen, sort_keys=True),
            json.dumps(self.stations[spec0["station_id"]], sort_keys=True),
            "Non-deterministic station generation detected!",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
