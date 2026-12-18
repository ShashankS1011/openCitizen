#!/usr/bin/env python3
"""Strict Geometry, Tier-3 Registry, Biome Coherence, Walkability & Spacing QA for Arden Secondary Towns.

`Tools/tests/test_arden_secondary_cities.py`

Independently audits all 3 generated Arden secondary cities & towns:
  - `Content/Places/arden_town_valehaven.json` (`Arden_RiverMeadows`)
  - `Content/Places/arden_town_ironcreek.json` (`Arden_ConiferHighlands`)
  - `Content/Places/arden_town_saltreach.json` (`Arden_CoastalMarsh`)
  - `Content/Data/World/arden_secondary_cities_manifest.json`

Usage:
    python3 -m unittest Tools/tests/test_arden_secondary_cities.py -v
"""

from __future__ import annotations

import json
import math
import sys
import unittest
from collections import Counter, deque
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
SITES_DIR = REPO_ROOT / "Tools" / "sites"
if str(SITES_DIR) not in sys.path:
    sys.path.insert(0, str(SITES_DIR))

import arden_secondary_cities_builder as ascb  # noqa: E402
from city_gen.street_vibe_dresser import (  # noqa: E402
    STREET_VIBE_PROP_PREFIXES,
    _is_overhead_or_wall,
    _is_surface_only,
)

PLACES_DIR = REPO_ROOT / "Content" / "Places"
MANIFEST_PATH = REPO_ROOT / "Content" / "Data" / "World" / "arden_secondary_cities_manifest.json"
REGISTRY_PATH = REPO_ROOT / "SourceAssets" / "generated" / "modular_master_registry.json"
PLANET_BIOMES_PATH = REPO_ROOT / "Content" / "Data" / "Planets" / "planet_biomes.json"
ARDEN_ATLAS_PATH = PLACES_DIR / "arden_atlas_50.json"

TOWN_IDS: tuple[str, ...] = (
    "arden_town_valehaven",
    "arden_town_ironcreek",
    "arden_town_saltreach",
)

FORBIDDEN_DESERT_AND_LEGACY_TOKENS: tuple[str, ...] = (
    "vaporator",
    "mudbrick",
    "kwg_",
    "kharis_",
    "fs_roof_dome",
    "fs_wall_adobe",
    "sh2_salvage_dome",
    "jv_adobe_",
    "jv_moisture_still",
    "ard_forest_conifer_hero_cluster",
    "hs3_hydro_pier_pod",
    "hs3_geodesic_agri_dome",
)


def _point_in_obb(px: float, py: float, obb: ascb.OBB2D, pad: float = 0.0) -> bool:
    rad = math.radians(-obb.yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    lx = (px - obb.cx) * c - (py - obb.cy) * s
    ly = (px - obb.cx) * s + (py - obb.cy) * c
    return abs(lx) <= obb.hx + pad and abs(ly) <= obb.hy + pad


class TestArdenSecondaryCities(unittest.TestCase):
    manifest: dict[str, Any]
    towns: dict[str, dict[str, Any]]
    registry_parts: dict[str, dict[str, Any]]
    arden_biome_ids: set[str]

    @classmethod
    def setUpClass(cls) -> None:
        assert MANIFEST_PATH.exists(), f"Missing manifest: {MANIFEST_PATH}"
        cls.manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        cls.towns = {}
        for tid in TOWN_IDS:
            p = PLACES_DIR / f"{tid}.json"
            assert p.exists(), f"Missing town JSON: {p}"
            cls.towns[tid] = json.loads(p.read_text(encoding="utf-8"))

        reg = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        cls.registry_parts = {}
        for kit in reg["modular_kits"]:
            folder = kit["ue_content_folder"].rstrip("/")
            for part in kit["parts"]:
                cls.registry_parts[part["id"]] = {
                    "culture": kit["culture"],
                    "ue_mesh": f"{folder}/SM_{part['id']}.SM_{part['id']}",
                    "visual_glb": part.get("visual_glb", ""),
                    "bounds_min": part.get("bounds_min") or [-1.0, -1.0, 0.0],
                    "bounds_max": part.get("bounds_max") or [1.0, 1.0, 2.0],
                }

        biomes_doc = json.loads(PLANET_BIOMES_PATH.read_text(encoding="utf-8"))
        cls.arden_biome_ids = {b["id"] for b in biomes_doc["planets"]["arden"]["biomes"]}

    # ------------------------------------------------------------------
    # 1. Schema, Manifest & Clean Budgets
    # ------------------------------------------------------------------
    def test_01_manifest_schema_biomes_and_json_budgets(self) -> None:
        self.assertEqual(self.manifest["schema"], "arden_secondary_cities_manifest_v1")
        self.assertEqual(self.manifest["planet"], "Arden")
        self.assertEqual(self.manifest["town_count"], 3)
        self.assertEqual({t["site_id"] for t in self.manifest["towns"]}, set(TOWN_IDS))

        seen_biomes: set[str] = set()
        for tid, doc in self.towns.items():
            self.assertEqual(doc["schema"], "spacegame_modular_site_v2", tid)
            self.assertEqual(doc["planet"], "Arden", tid)
            self.assertEqual(doc["climate"], "Temperate", tid)
            self.assertIn(doc["biome_id"], self.arden_biome_ids, f"{tid} biome_id not in planet_biomes.json")
            seen_biomes.add(doc["biome_id"])

            # Clean UE 5.8 JSON & HISM budgets
            file_bytes = (PLACES_DIR / f"{tid}.json").stat().st_size
            self.assertLessEqual(file_bytes, 2 * 1024 * 1024, f"{tid} JSON exceeds 2 MB budget ({file_bytes} B)")
            self.assertGreaterEqual(len(doc["instances"]), 180, f"{tid} too sparse")
            self.assertLessEqual(len(doc["instances"]), 10000, f"{tid} exceeds secondary town HISM budget")
            self.assertGreaterEqual(len(doc["enterable"]), 5, f"{tid} needs >= 5 enterable buildings")
            self.assertGreaterEqual(len(doc["districts"]), 3, f"{tid} needs >= 3 distinct districts")
            self.assertGreaterEqual(len(doc["clear_boxes"]), 40, f"{tid} needs granular clear_boxes")
        self.assertEqual(len(seen_biomes), 3, "All 3 secondary towns must occupy 3 distinct Arden biomes")

    # ------------------------------------------------------------------
    # 2. 100% Verified Tier-3 Mesh IDs & Existing GLBs (ZERO Tier-1 /Game/Blocks/)
    # ------------------------------------------------------------------
    def test_02_100pct_verified_tier3_registry_meshes_zero_tier1(self) -> None:
        for tid, doc in self.towns.items():
            blocks = doc["blocks"]
            part_ids = doc["block_part_ids"]
            self.assertEqual(len(blocks), len(part_ids), tid)
            self.assertGreaterEqual(len(blocks), 40, f"{tid} should use a rich Tier-3 kit mix")

            for ue_mesh, pid in zip(blocks, part_ids):
                self.assertFalse(ue_mesh.startswith("/Game/Blocks/"), f"{tid} uses forbidden Tier-1 mesh: {ue_mesh}")
                self.assertIn(pid, self.registry_parts, f"{tid} uses unverified/invented part_id: {pid}")
                reg_rec = self.registry_parts[pid]
                self.assertEqual(ue_mesh, reg_rec["ue_mesh"], f"{tid} UE mesh mismatch for {pid}")
                glb_rel = reg_rec["visual_glb"]
                self.assertTrue(glb_rel and (REPO_ROOT / glb_rel).is_file(), f"{tid} missing GLB on disk for {pid}: {glb_rel}")

            for row in doc["instances"]:
                bi, pi = int(row[0]), int(row[1])
                self.assertTrue(0 <= bi < len(blocks), f"{tid} invalid block index {bi}")
                self.assertTrue(0 <= pi < len(doc["palette_names"]), f"{tid} invalid palette index {pi}")

    # ------------------------------------------------------------------
    # 3. Strict Arden Biome Coherence (ZERO Kharis Desert Meshes!)
    # ------------------------------------------------------------------
    def test_03_strict_arden_biome_coherence_zero_desert_meshes(self) -> None:
        for tid, doc in self.towns.items():
            for pid in doc["block_part_ids"]:
                pl = pid.lower()
                for tok in FORBIDDEN_DESERT_AND_LEGACY_TOKENS:
                    self.assertNotIn(tok, pl, f"{tid} contains forbidden desert/legacy mesh '{pid}' (token '{tok}')")
            for pal_name, pal in doc["palettes"].items():
                self.assertNotIn("kharis", pal_name.lower(), f"{tid} uses Kharis palette {pal_name}")
                self.assertEqual(pal.get("climate"), "Temperate", f"{tid} palette {pal_name} not Temperate")
                self.assertEqual(pal.get("mode"), "preserve_native_pbr", f"{tid} palette {pal_name} must preserve PBR")
            for spot in doc["npc_spots"]:
                self.assertIn(spot["role"], ascb.VALID_NPC_ROLES, f"{tid} invalid NPC role {spot['role']}")

    # ------------------------------------------------------------------
    # 4. Distinct Visual, Architectural, Kit & Lighting Profiles Across All 3 Towns
    # ------------------------------------------------------------------
    def test_04_distinct_visual_profiles_and_signature_features(self) -> None:
        # Pairwise Jaccard similarity of used part IDs must stay < 0.50 (genuinely distinct!)
        part_sets = {tid: set(doc["block_part_ids"]) for tid, doc in self.towns.items()}
        for i in range(len(TOWN_IDS)):
            for j in range(i + 1, len(TOWN_IDS)):
                a, b = part_sets[TOWN_IDS[i]], part_sets[TOWN_IDS[j]]
                jacc = len(a & b) / max(1, len(a | b))
                self.assertLess(
                    jacc,
                    0.50,
                    f"Towns {TOWN_IDS[i]} and {TOWN_IDS[j]} too visually similar (Jaccard={jacc:.3f})",
                )

        # Valehaven: Arden_RiverMeadows agrarian market town
        vh = self.towns["arden_town_valehaven"]
        vh_counts = Counter(vh["block_part_ids"][int(r[0])] for r in vh["instances"])
        self.assertEqual(vh["biome_folder"], "Arden_RiverMeadows")
        self.assertEqual(len(vh["pads"]), 2)
        self.assertGreaterEqual(vh_counts["jv_arden_tarp_homestead_tent_8m"], 3, "Valehaven must have waxed-olive farmhand camp")
        vh_ents = {e["archetype"] for e in vh["enterable"].values()}
        self.assertIn("cdi_interior_city_cantina_bar_16m", vh_ents, "Valehaven needs enterable tavern/inn")
        self.assertIn("cdi_interior_medbay_clinic_16m", vh_ents, "Valehaven needs enterable clinic")
        self.assertIn("cdi2_interior_covered_market_bazaar_24m", vh_ents, "Valehaven needs covered market hall")
        vh_warm = sum(1 for lt in vh["lights"] if lt["colour"][0] >= 0.85 and lt["colour"][2] <= 0.72)
        vh_cyan = sum(1 for lt in vh["lights"] if lt["colour"][2] >= 0.85 and lt["colour"][0] <= 0.35)
        self.assertGreaterEqual(vh_warm, 15, "Valehaven needs warm streetlamps & market lights")
        self.assertEqual(vh_cyan, 0, "Valehaven agrarian market should stay warm (zero neon cyan)")

        # Ironcreek: Arden_ConiferHighlands timber, rail & ore town
        ic = self.towns["arden_town_ironcreek"]
        ic_counts = Counter(ic["block_part_ids"][int(r[0])] for r in ic["instances"])
        ic_cultures = {self.registry_parts[pid]["culture"] for pid in ic["block_part_ids"]}
        self.assertEqual(ic["biome_folder"], "Arden_ConiferHighlands")
        self.assertEqual(len(ic["pads"]), 3)
        self.assertTrue({"mine_v3", "refinery_v3", "cargo_hub_v1"}.issubset(ic_cultures), "Ironcreek must use mine_v3/refinery_v3/cargo_hub_v1")
        self.assertGreaterEqual(ic_counts["jv_arden_timber_lean_to_shack_6m"], 4, "Ironcreek must have timberline logger camp")
        self.assertGreaterEqual(ic_counts["mkf_tool_workbench_4m"], 6, "Ironcreek needs industrial workbenches")
        self.assertGreaterEqual(ic_counts["mku_steam_vent_grate_2m"], 6, "Ironcreek needs industrial vents")
        self.assertEqual(ic_counts["mku_noodle_bar_counter_4m"], 0, "Ironcreek should not have waterfront noodle bars")

        # Saltreach: Arden_CoastalMarsh seedy harbor & smuggler port
        sr = self.towns["arden_town_saltreach"]
        sr_counts = Counter(sr["block_part_ids"][int(r[0])] for r in sr["instances"])
        sr_cultures = {self.registry_parts[pid]["culture"] for pid in sr["block_part_ids"]}
        self.assertEqual(sr["biome_folder"], "Arden_CoastalMarsh")
        self.assertEqual(len(sr["pads"]), 2)
        self.assertIn("micro_kit_vertical_and_maritime", sr_cultures)
        self.assertGreaterEqual(sr_counts["mkvm_coastal_hydrofoil_commuter_boat_12m"], 2, "Saltreach needs hydrofoil berths")
        self.assertGreaterEqual(sr_counts["mkvm_quay_mooring_bollard_ropes_2m"], 2)
        self.assertGreaterEqual(sr_counts["mkvm_dockside_davit_cargo_hoist_4m"], 2)
        self.assertGreaterEqual(sr_counts["st2_cargo_customs_warehouse_28m"], 1, "Saltreach needs customs warehouse")
        self.assertGreaterEqual(sr_counts["mku_noodle_bar_counter_4m"], 4, "Saltreach needs seedy waterfront noodle bars")
        self.assertGreaterEqual(sr_counts["mku_vertical_neon_blade_sign_3m"], 4, "Saltreach needs neo-noir neon signs")
        sr_ents = {e["archetype"] for e in sr["enterable"].values()}
        self.assertIn("cdi3_interior_blackmarket_smuggler_den_18m", sr_ents)
        self.assertIn("cdi_interior_city_cantina_bar_16m", sr_ents)
        sr_amber = sum(1 for lt in sr["lights"] if lt["colour"][0] >= 0.90 and lt["colour"][2] <= 0.40)
        sr_cyan = sum(1 for lt in sr["lights"] if lt["colour"][2] >= 0.85 and lt["colour"][0] <= 0.35)
        self.assertGreaterEqual(sr_amber, 10, "Saltreach needs warm amber waterfront light pools")
        self.assertGreaterEqual(sr_cyan, 8, "Saltreach needs contrasting cool cyan neon light pools")

    # ------------------------------------------------------------------
    # 5. Independent 2D OBB Overlap, Doorway Apron & Pad Blast Safety Audit
    # ------------------------------------------------------------------
    def test_05_zero_overlaps_zero_blocked_doors_zero_pad_blast_intrusions(self) -> None:
        cat = ascb.Tier3RegistryCatalog(REGISTRY_PATH)

        for tid, doc in self.towns.items():
            bp = doc["block_part_ids"]

            # Reconstruct enterable shell OBBs so we cleanly separate interior overlays from exterior props
            ent_obbs: list[ascb.OBB2D] = []
            doorways: list[tuple[float, float]] = []
            for erec in doc["enterable"].values():
                cx, cy, cz = (float(v) for v in erec["centre"])
                ent_obbs.append(
                    ascb.make_world_obb(
                        cat, erec["archetype"], cx, cy, cz, float(erec["yaw_deg"]), float(erec.get("scale", 1.0)), shrink=1.02
                    )
                )
                for key in ("portal", "rear_portal"):
                    pt = erec.get(key)
                    if pt and len(pt) >= 2:
                        doorways.append((float(pt[0]), float(pt[1])))

            pads = [
                (float(p["centre"][0]), float(p["centre"][1]), 0.5 * max(float(v) for v in p["size_m"]) + 4.0)
                for p in doc["pads"]
            ]

            buildings: list[ascb.OBB2D] = []
            ext_props: list[ascb.OBB2D] = []
            for row in doc["instances"]:
                pid = bp[int(row[0])]
                if pid in ascb.TOWN_SURFACE_PARTS or _is_surface_only(pid):
                    continue
                if _is_overhead_or_wall(pid):
                    continue
                x, y, z, yaw = float(row[2]), float(row[3]), float(row[4]), float(row[5])
                sc = float(row[8]) if len(row) >= 9 else 1.0
                if z >= 2.8:
                    continue

                all_micro_prefixes = STREET_VIBE_PROP_PREFIXES + ("mktr_", "mkh_", "sh2_bazaar_")
                is_micro = pid.startswith(all_micro_prefixes) and not pid.startswith(
                    ("jv_arden_", "jv_low_hoop", "jv_salvage_shelter", "mkvm_coastal_hydrofoil")
                )
                if is_micro:
                    # Interior overlay inside or flanking its own enterable shell? Skip from exterior collision pool
                    if any(_point_in_obb(x, y, eobb, pad=1.4) for eobb in ent_obbs):
                        continue
                    ext_props.append(ascb.make_world_obb(cat, pid, x, y, z, yaw, sc, category="prop", shrink=0.90))
                else:
                    buildings.append(ascb.make_world_obb(cat, pid, x, y, z, yaw, sc, category="building", shrink=0.94))

            # 1) Zero building-to-building OBB overlaps
            for i in range(len(buildings)):
                for j in range(i + 1, len(buildings)):
                    self.assertFalse(
                        ascb.obb2d_intersects(buildings[i], buildings[j], pad=0.0),
                        f"{tid}: Building overlap between {buildings[i].part_id} and {buildings[j].part_id}",
                    )

            # 2) Zero exterior prop-to-building OBB overlaps
            for p in ext_props:
                for b in buildings:
                    self.assertFalse(
                        ascb.obb2d_intersects(p, b, pad=0.0),
                        f"{tid}: Prop {p.part_id} @ ({p.cx:.1f},{p.cy:.1f}) overlaps building {b.part_id}",
                    )

            # 3) Zero exterior prop-to-prop OBB overlaps
            for i in range(len(ext_props)):
                for j in range(i + 1, len(ext_props)):
                    self.assertFalse(
                        ascb.obb2d_intersects(ext_props[i], ext_props[j], pad=0.0),
                        f"{tid}: Prop overlap between {ext_props[i].part_id} and {ext_props[j].part_id}",
                    )

            # 4) Zero pad blast intrusions
            for obb in (*buildings, *ext_props):
                _, corners = obb.axes_and_corners()
                for px, py, blast_r in pads:
                    for cx, cy in ((obb.cx, obb.cy), *corners):
                        self.assertGreaterEqual(
                            math.hypot(cx - px, cy - py),
                            blast_r,
                            f"{tid}: {obb.part_id} intrudes into landing pad blast zone ({px},{py})",
                        )

            # 5) Zero blocked enterable doorways (`>= 3.2 m` clear apron around every doorway!)
            for dx, dy in doorways:
                for p in ext_props:
                    rad = math.radians(-p.yaw_deg)
                    c, s = math.cos(rad), math.sin(rad)
                    lx = (dx - p.cx) * c - (dy - p.cy) * s
                    ly = (dx - p.cx) * s + (dy - p.cy) * c
                    clx = max(-p.hx, min(p.hx, lx))
                    cly = max(-p.hy, min(p.hy, ly))
                    self.assertGreaterEqual(
                        math.hypot(lx - clx, ly - cly),
                        3.2,
                        f"{tid}: Prop {p.part_id} blocks doorway at ({dx:.1f},{dy:.1f})",
                    )

    # ------------------------------------------------------------------
    # 6. Walk-Net Connectivity, Street Width >= 2.5 m & Street Prop Density >= 10/100m
    # ------------------------------------------------------------------
    def test_06_walk_net_connectivity_width_and_prop_density(self) -> None:
        for tid, doc in self.towns.items():
            wps = doc["walk_paths"]
            self.assertGreaterEqual(len(wps), 10, tid)

            pts_list: list[tuple[float, float, float]] = []
            edges: list[tuple[int, int]] = []
            street_len_m = 0.0
            for wp in wps:
                self.assertGreaterEqual(float(wp.get("width_m", 0.0)), 2.5, f"{tid} street {wp['name']} narrower than 2.5 m")
                wpts = wp["points"]
                idxs: list[int] = []
                for p in wpts:
                    px, py, pz = float(p[0]), float(p[1]), float(p[2])
                    found = -1
                    for ni, (nx, ny, nz) in enumerate(pts_list):
                        if math.hypot(nx - px, ny - py) <= 2.5 and abs(nz - pz) <= 1.8:
                            found = ni
                            break
                    if found < 0:
                        found = len(pts_list)
                        pts_list.append((px, py, pz))
                    idxs.append(found)
                for a, b in zip(idxs, idxs[1:]):
                    self.assertLessEqual(abs(pts_list[a][2] - pts_list[b][2]), 2.2, f"{tid} steep vertical drop in {wp['name']}")
                    if a != b:
                        edges.append((a, b))
                        if wp.get("vertical_kind") != "doorway_approach":
                            street_len_m += math.hypot(pts_list[b][0] - pts_list[a][0], pts_list[b][1] - pts_list[a][1])

            # Stitch T-junctions
            for wp in wps:
                wpts = wp["points"]
                for p0, p1 in zip(wpts, wpts[1:]):
                    ax, ay, az = float(p0[0]), float(p0[1]), float(p0[2])
                    bx, by, bz = float(p1[0]), float(p1[1]), float(p1[2])
                    ia = min(range(len(pts_list)), key=lambda i: math.hypot(pts_list[i][0] - ax, pts_list[i][1] - ay))
                    ib = min(range(len(pts_list)), key=lambda i: math.hypot(pts_list[i][0] - bx, pts_list[i][1] - by))
                    for ni, (nx, ny, nz) in enumerate(pts_list):
                        if ni not in (ia, ib) and ascb.point_to_segment_dist(nx, ny, ax, ay, bx, by) <= 2.8 and abs(nz - 0.5 * (az + bz)) <= 2.0:
                            edges.append((ni, ia))
                            edges.append((ni, ib))

            adj: dict[int, set[int]] = {i: set() for i in range(len(pts_list))}
            for a, b in edges:
                adj[a].add(b)
                adj[b].add(a)
            visited: set[int] = set()
            q = deque([0])
            visited.add(0)
            while q:
                u = q.popleft()
                for v in adj[u]:
                    if v not in visited:
                        visited.add(v)
                        q.append(v)
            self.assertEqual(len(visited), len(pts_list), f"{tid} walk-net is disconnected ({len(visited)}/{len(pts_list)})")

            # Every enterable portal must lie within <= 3.0 m of a walk-net node
            for ekey, erec in doc["enterable"].items():
                px, py = float(erec["portal"][0]), float(erec["portal"][1])
                dmin = min(math.hypot(nx - px, ny - py) for nx, ny, _ in pts_list)
                self.assertLessEqual(dmin, 3.0, f"{tid} enterable {ekey} portal disconnected ({dmin:.1f} m)")

            # Street prop density >= 10 props / 100 m + layered practical lighting
            bp = doc["block_part_ids"]
            vibe_props = sum(
                1 for row in doc["instances"]
                if bp[int(row[0])].startswith(STREET_VIBE_PROP_PREFIXES)
                and not _is_surface_only(bp[int(row[0])])
            )
            props_per_100m = vibe_props / max(0.1, street_len_m / 100.0)
            self.assertGreaterEqual(props_per_100m, 10.0, f"{tid} street prop density too low ({props_per_100m:.1f}/100m)")
            self.assertGreaterEqual(doc["counts"]["street_props_per_100m"], 10.0, tid)
            self.assertGreaterEqual(doc["counts"]["exterior_lights"], 16, f"{tid} needs layered exterior practical lighting")
            self.assertGreaterEqual(doc["counts"]["interior_lights"], 5, f"{tid} needs interior practical lighting")

    # ------------------------------------------------------------------
    # 7. V7 Wyvern Landing Pad Clearance & Flat Radius Containment
    # ------------------------------------------------------------------
    def test_07_v7_wyvern_landing_pad_clearance_and_flat_radius(self) -> None:
        wyv_len, wyv_wid, wyv_h = ascb.WYVERN_V7_ENVELOPE_M
        for tid, doc in self.towns.items():
            flat_r = float(doc["flat_radius_m"])
            blend_r = float(doc["blend_radius_m"])
            self.assertGreaterEqual(blend_r, 40.0, f"{tid} blend_radius_m too steep")
            for p in doc["pads"]:
                sx, sy = float(p["size_m"][0]), float(p["size_m"][1])
                ch = float(p["clear_height_m"])
                self.assertGreaterEqual(sx, wyv_len + 6.0, f"{tid} pad {p['name']} too narrow for wyvern_v7")
                self.assertGreaterEqual(sy, wyv_wid + 10.0, f"{tid} pad {p['name']} too narrow for wyvern_v7")
                self.assertGreaterEqual(ch, wyv_h * 20.0, f"{tid} pad {p['name']} approach clear_height too low")
                pad_edge_r = math.hypot(float(p["centre"][0]), float(p["centre"][1])) + 0.5 * max(sx, sy)
                self.assertLessEqual(pad_edge_r, flat_r, f"{tid} pad {p['name']} overhangs flat_radius_m ({pad_edge_r:.1f} > {flat_r})")

    # ------------------------------------------------------------------
    # 8. Strict Planet Separation (>= 80 km) from Port Meridian, 50 Arden Outposts & Each Other
    # ------------------------------------------------------------------
    def test_08_planet_separation_ge_80km_from_all_existing_and_inter_town(self) -> None:
        atlas = json.loads(ARDEN_ATLAS_PATH.read_text(encoding="utf-8"))
        existing = [("port_meridian_capital_ref", 0.0, 0.0)] + [
            (str(loc["site_id"]), float(loc["lat_deg"]), float(loc["lon_deg"]))
            for loc in atlas["locations"]
        ]
        for tid, doc in self.towns.items():
            lat, lon = float(doc["lat_deg"]), float(doc["lon_deg"])
            for ename, elat, elon in existing:
                dist_km = ascb.great_circle_km(lat, lon, elat, elon)
                min_req = 150.0 if ename == "port_meridian_capital_ref" else 80.0
                self.assertGreaterEqual(
                    dist_km,
                    min_req,
                    f"{tid} ({lat},{lon}) too close to {ename} ({elat},{elon}): {dist_km:.1f} km < {min_req} km",
                )

        tlist = list(self.towns.values())
        for i in range(len(tlist)):
            for j in range(i + 1, len(tlist)):
                d_km = ascb.great_circle_km(
                    float(tlist[i]["lat_deg"]), float(tlist[i]["lon_deg"]),
                    float(tlist[j]["lat_deg"]), float(tlist[j]["lon_deg"]),
                )
                self.assertGreaterEqual(
                    d_km,
                    80.0,
                    f"{tlist[i]['site_id']} <-> {tlist[j]['site_id']} only {d_km:.1f} km apart (< 80 km)",
                )

    # ------------------------------------------------------------------
    # 9. Tier-3 4-Axis Variant Multiplier, 100% scale=1.00 & Town Coherence
    # ------------------------------------------------------------------
    def test_valehaven_roof_props_rest_on_decks_and_sloped_flashing(self) -> None:
        doc = self.towns["arden_town_valehaven"]

        def pieces(pid):
            return [r[2:6] for r in doc["instances"] if doc["block_part_ids"][r[0]] == pid]

        # Deck elevation from the geometry of st2_arcade_townhouse_wide_20m.
        # The cistern, above and to one side, is no support for the access hatch.
        towers = pieces("st2_arcade_townhouse_wide_20m")
        bulkheads = pieces("mkst_rooftop_access_bulkhead_4m")
        trims = pieces("mk_parapet_cap_4m")
        checked = 0
        for x, y, z, yaw in towers:
            for bx, by, bz, _ in bulkheads:
                if math.hypot(x-bx, y-by) > .05:
                    continue
                self.assertAlmostEqual(bz - z, 12.15, places=2)
                for tx, ty, tz, _ in trims:
                    if math.hypot(tx-bx, ty-by) >= 2.:
                        continue
                    angle = math.radians(yaw)
                    local_y = math.cos(angle)*(ty-by) - math.sin(angle)*(tx-bx)
                    flashing = 3.0 - .46 * (local_y + 1.68) / 3.26
                    self.assertLessEqual(abs(tz - bz - flashing), .045)
                    checked += 1
        self.assertGreaterEqual(checked, 2)
        for x, y, _, _ in pieces("ard_field_supply_depot_16m"):
            self.assertFalse(any(math.hypot(x-bx, y-by) < 1. for bx, by, *_ in bulkheads))

    def test_09_tier3_variant_multiplier_and_100pct_unit_scale(self) -> None:
        for tid, doc in self.towns.items():
            # 1) 100% exact scale == 1.00 across every single instance (zero scale squash!)
            for idx, row in enumerate(doc["instances"]):
                if len(row) >= 9:
                    self.assertAlmostEqual(
                        float(row[8]),
                        1.0,
                        places=5,
                        msg=f"{tid} instance #{idx} violates 100% scale=1.00 (got {row[8]})",
                    )

            # 2) Tier-3 Variant Multiplier report & zero-defect audit
            self.assertIn("tier3_variant_multiplier", doc, f"{tid} missing tier3_variant_multiplier report")
            vm = doc["tier3_variant_multiplier"]
            audit = vm["audit"]
            self.assertTrue(audit["passed"], f"{tid} Tier-3 variant multiplier audit failed: {audit}")
            self.assertEqual(audit["missing_mesh_count"], 0, tid)
            self.assertEqual(audit["scale_violation_count"], 0, tid)
            self.assertEqual(audit["doorway_violation_count"], 0, tid)
            self.assertEqual(audit["headroom_violation_count"], 0, tid)
            self.assertEqual(audit["floor_overlap_count"], 0, tid)
            self.assertEqual(audit["prop_overlap_count"], 0, tid)
            self.assertEqual(audit["biome_lock_violation_count"], 0, tid)

            # 3) All 4 orthogonal axes actively engaged
            self.assertGreaterEqual(vm["buildings_total"], 20, f"{tid} too few multiplied buildings")
            self.assertGreaterEqual(vm["added_instances_count"], 50, f"{tid} too few emitted Tier-3 variant instances")
            self.assertGreaterEqual(vm["distinct_wealth_tiers"], 3, f"{tid} needs >= 3 stratified wealth tiers")
            self.assertGreaterEqual(vm["distinct_stacks_used"], 3, f"{tid} needs >= 3 vertical stack profiles")
            self.assertGreaterEqual(vm["distinct_crowns_used"], 4, f"{tid} needs >= 4 rooftop crown archetypes")
            self.assertGreaterEqual(vm["distinct_facades_used"], 3, f"{tid} needs >= 3 facade attachment archetypes")

            # 4) Manifest reflects Tier-3 multiplier stats
            m_entry = next(t for t in self.manifest["towns"] if t["site_id"] == tid)
            self.assertIn("tier3_variant_multiplier", m_entry, tid)
            self.assertTrue(m_entry["tier3_variant_multiplier"]["audit_passed"], tid)
            self.assertTrue(m_entry["qa_zero_defects"], tid)

        # 5) Town-specific coherence locks across variant crowns & facades
        vh_pids = set(self.towns["arden_town_valehaven"]["block_part_ids"])
        ic_pids = set(self.towns["arden_town_ironcreek"]["block_part_ids"])
        sr_pids = set(self.towns["arden_town_saltreach"]["block_part_ids"])
        self.assertNotIn("mku_flicker_noodle_sign_2m", vh_pids, "Valehaven must not have seedy noodle signs")
        self.assertNotIn("mku_vertical_neon_blade_sign_3m", vh_pids, "Valehaven must not have noir neon blade signs")
        self.assertNotIn("mku_flicker_noodle_sign_2m", ic_pids, "Ironcreek must not have waterfront noodle signs")
        self.assertNotIn("mkvm_rooftop_skygarden_pergola_6m", ic_pids, "Ironcreek must not have luxury skygardens")
        self.assertIn("mku_vertical_neon_blade_sign_3m", sr_pids, "Saltreach must have vertical neon blade signage")
        self.assertIn("mku_flicker_noodle_sign_2m", sr_pids, "Saltreach must have flicker noodle signage")


if __name__ == "__main__":
    unittest.main()
