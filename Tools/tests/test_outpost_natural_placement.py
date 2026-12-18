#!/usr/bin/env python3
"""Independent C++-Parity Verification Suite for Outpost Natural Placement & Large Military Base XL Capital-Ship Aprons.

`Tools/tests/test_outpost_natural_placement.py`

Independently simulates `SpaceSite.cpp` + `PlanetActor.cpp` clearing semantics:
  - `clear_boxes[]` -> Footprint (`bTreesAndRocksOnly = false`, plus `CanopyPad = +4.2 m` for trees)
                       + TrunkMargin (`+1.8 m` XY, `bTreesAndRocksOnly = true`)
  - `pads[]`        -> PadFootprint (`size_m/2 + 0.6 m`, `bTreesAndRocksOnly = false`)
                       + PadFlightSafety (`+5.5 m` XY, `bTreesAndRocksOnly = true`)
  - `npc_spots[]`   -> SpotClear (`±3.2 m` XY, `bTreesAndRocksOnly = true`)
  - `walk_paths[]`  -> WalkClear (`SegLen/2 + 2.6 m` x `±2.8 m`, `bTreesAndRocksOnly = true`);
                       2-point segments (`len == 2`) are NEVER added to NPC patrol `Paths`!

Verifies across ALL 65 outposts (`50` Arden + `15` Kharis):
  1. Zero-Bald-Circle Law & UE 5.8 pad schema parity (`centre`, `nose`, `size_m`, `clear_height_m`),
     0 NaNs, 100% BFS walkability across all pads & waypoints.
  2. All 3 Large Military Bases (`arden_loc_43` Citadel Vanguard, `arden_loc_44` Bastion Ironspire,
     `kharis_loc_15` Citadel Red-Bastion) feature a dedicated Forward XL Capital-Ship Fleet Berth
     (`CAPITAL BERTH ALPHA`, `size_m >= 64 m`) with blast deflectors, cryo-fuel/cargo support,
     boarding gantries, orbital railgun defenses, approach strobes & 100% BFS connectivity.
  3. On Citadel Vanguard & Bastion Ironspire:
       - 100% of inter-runway grassy pockets, squadron hangar approaches, XL Capital Berth flanks,
         and the `vanguard_capital_pad` showcase camera (`(-96, -238)`) are CLEARED of tall trees
         & solid boulders (`bTreesAndRocksOnly = true`).
       - >= 85% of those inter-runway & forward approach pockets PRESERVE living wild meadow grass
         (ZERO barren clear-cut dirt scalp!) while dressing the grass with low-profile military debris/GSE.
       - Dense Arden forest stays 100% UNCLEARED right outside the perimeter flanks & south approach rim.
  4. On Small Military Garrisons (`arden_loc_25` Fort Halcyon, `26` Camp Valiant, `27` Highguard)
     at arbitrary site rotations (`0°`, `-20°`, `+90°`) AND Medium Military Citadels (`arden_loc_34..36`):
       - 100% flight-line & angled-hangar approach tree clearing, >= 85% grass preserved, tight outer treeline!
  5. On Medium Refineries (`arden_loc_40..42`, incl. Cascade Alloy Refinery):
       - Yard concrete bays are actively dressed with containers/fuel skids/cryo spheres/pipes and grass
         hugs tanker pad aprons with zero bald clear-cut circle!

Usage:
    python3 -m unittest Tools/tests/test_outpost_natural_placement.py -v
"""

from __future__ import annotations

import json
import math
import unittest
from collections import deque
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
PLACES_DIR = REPO_ROOT / "Content" / "Places"


def _rot2(dx: float, dy: float, deg: float) -> tuple[float, float]:
    rad = math.radians(deg)
    ca, sa = math.cos(rad), math.sin(rad)
    return dx * ca - dy * sa, dx * sa + dy * ca


class ClearingSimulator:
    """Exact 2D XY mirror of `ASpaceSite::BuildBlocks` + `APlanetActor::HideIn` clearing rules."""

    def __init__(self, doc: dict[str, Any]) -> None:
        self.grass_boxes: list[tuple[float, float, float, float, float]] = []  # (cx, cy, hx, hy, yaw)
        self.tree_boxes: list[tuple[float, float, float, float, float]] = []   # (cx, cy, hx, hy, yaw)

        for cb in doc.get("clear_boxes", []):
            cx, cy, _cz, hx, hy, _hz = [float(v) for v in cb[:6]]
            yaw = float(cb[6]) if len(cb) >= 7 else 0.0
            # Footprint (`bTreesAndRocksOnly = false`) + PlanetActor CanopyPad (+4.2 m on trees)
            self.grass_boxes.append((cx, cy, hx, hy, yaw))
            self.tree_boxes.append((cx, cy, hx + 4.2, hy + 4.2, yaw))
            # TrunkMargin (`+1.8 m`, `bTreesAndRocksOnly = true`)
            self.tree_boxes.append((cx, cy, hx + 1.8, hy + 1.8, yaw))

        for pad in doc.get("pads", []):
            centre = pad.get("centre") or [pad.get("x", 0.0), pad.get("y", 0.0), pad.get("z", 0.0)]
            px, py = float(centre[0]), float(centre[1])
            sz = pad.get("size_m")
            if isinstance(sz, list) and sz:
                pad_size = min(float(v) for v in sz)
            elif sz is not None:
                pad_size = float(sz)
            else:
                pad_size = float(pad.get("radius", 10.0)) * 2.0
            pad_half = max(pad_size * 0.5, 8.0) + 0.6
            self.grass_boxes.append((px, py, pad_half, pad_half, 0.0))
            self.tree_boxes.append((px, py, pad_half + 4.2, pad_half + 4.2, 0.0))
            self.tree_boxes.append((px, py, pad_half + 5.5, pad_half + 5.5, 0.0))

        for spot in doc.get("npc_spots", doc.get("spots", [])):
            pt = spot.get("point") or [spot.get("x", 0.0), spot.get("y", 0.0)]
            self.tree_boxes.append((float(pt[0]), float(pt[1]), 3.2, 3.2, 0.0))

        walks = doc.get("walk_paths")
        if walks is None:
            walks = doc.get("walks", [])
        for entry in walks:
            pts = entry["points"] if isinstance(entry, dict) else entry
            for i in range(len(pts) - 1):
                ax, ay = float(pts[i][0]), float(pts[i][1])
                bx, by = float(pts[i + 1][0]), float(pts[i + 1][1])
                dx, dy = bx - ax, by - ay
                seg_len = math.hypot(dx, dy)
                if seg_len < 0.5:
                    continue
                seg_yaw = math.degrees(math.atan2(dy, dx))
                self.tree_boxes.append(((ax + bx) * 0.5, (ay + by) * 0.5, seg_len * 0.5 + 2.6, 2.8, seg_yaw))

    @staticmethod
    def _hits(boxes: list[tuple[float, float, float, float, float]], x: float, y: float) -> bool:
        for cx, cy, hx, hy, yaw in boxes:
            dx, dy = x - cx, y - cy
            # Quick radial reject
            if dx * dx + dy * dy > (hx + hy) * (hx + hy):
                continue
            if abs(yaw) > 1e-3:
                lx, ly = _rot2(dx, dy, -yaw)
            else:
                lx, ly = dx, dy
            if abs(lx) < hx and abs(ly) < hy:
                return True
        return False

    def clears_trees(self, x: float, y: float) -> bool:
        return self._hits(self.tree_boxes, x, y)

    def clears_grass(self, x: float, y: float) -> bool:
        return self._hits(self.grass_boxes, x, y)


def _load_site(site_id: str) -> dict[str, Any]:
    path = PLACES_DIR / f"{site_id}.json"
    assert path.is_file(), f"Missing site JSON: {path}"
    return json.loads(path.read_text(encoding="utf-8"))


class TestOutpostNaturalPlacement(unittest.TestCase):
    """Comprehensive CPU verification of outpost natural placement & Large Military Base aprons."""

    def test_01_all_65_outposts_schema_ue_pads_zero_nans_and_bfs_connected(self) -> None:
        site_ids = [f"arden_loc_{i:02d}" for i in range(1, 51)] + [f"kharis_loc_{i:02d}" for i in range(1, 16)]
        self.assertEqual(len(site_ids), 65)

        for sid in site_ids:
            doc = _load_site(sid)
            self.assertEqual(doc.get("schema"), "spacegame_modular_site_v2", sid)
            pads = doc.get("pads", [])
            self.assertGreaterEqual(len(pads), 1, f"{sid}: no landing pads")
            for p in pads:
                self.assertIn("centre", p, f"{sid}: pad missing UE5 'centre'")
                self.assertIn("nose", p, f"{sid}: pad missing UE5 'nose'")
                self.assertIn("size_m", p, f"{sid}: pad missing UE5 'size_m'")
                self.assertIn("clear_height_m", p, f"{sid}: pad missing UE5 'clear_height_m'")
                for v in p["centre"] + p["nose"]:
                    self.assertTrue(math.isfinite(float(v)), f"{sid}: NaN in pad")

            # Verify 100% BFS walk connectivity across all walk_paths and every landing pad
            walk_paths = doc.get("walk_paths", [])
            self.assertGreaterEqual(len(walk_paths), 1, f"{sid}: missing walk_paths")
            pts: list[tuple[float, float, float]] = []
            adj: list[list[int]] = []
            for wp in walk_paths:
                wpts = wp["points"] if isinstance(wp, dict) else wp
                prev = None
                for pt in wpts:
                    vals = (float(pt[0]), float(pt[1]), float(pt[2]))
                    self.assertTrue(all(math.isfinite(v) for v in vals), f"{sid}: NaN in walk_paths")
                    cur = len(pts)
                    pts.append(vals)
                    adj.append([])
                    if prev is not None:
                        adj[prev].append(cur)
                        adj[cur].append(prev)
                    prev = cur
            # Spatial hash for O(N) neighbor links within 3.8 m
            cell = 4.0
            grid: dict[tuple[int, int, int], list[int]] = {}
            for idx, (x, y, z) in enumerate(pts):
                key = (int(math.floor(x / cell)), int(math.floor(y / cell)), int(math.floor(z / cell)))
                grid.setdefault(key, []).append(idx)
            for idx, (x, y, z) in enumerate(pts):
                gx, gy, gz = int(math.floor(x / cell)), int(math.floor(y / cell)), int(math.floor(z / cell))
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        for dz in (-1, 0, 1):
                            for j in grid.get((gx + dx, gy + dy, gz + dz), ()):
                                if j > idx and math.dist(pts[idx], pts[j]) <= 3.8:
                                    adj[idx].append(j)
                                    adj[j].append(idx)
            vis = {0}
            q: deque[int] = deque([0])
            while q:
                u = q.popleft()
                for v in adj[u]:
                    if v not in vis:
                        vis.add(v)
                        q.append(v)
            self.assertEqual(len(vis), len(pts), f"{sid}: disconnected walk-net ({len(vis)}/{len(pts)})")

            for p in pads:
                pc = tuple(float(v) for v in p["centre"])
                min_d = min(math.dist(pc, wp) for wp in pts)
                self.assertLessEqual(min_d, 2.5, f"{sid}: pad {p['name']} disconnected ({min_d:.2f} m)")

            # Zero giant clear-cut bald circle (`flat_r` stays tightly bound to actual site radius)
            max_r = float(doc.get("bounds", {}).get("max_r", 100.0))
            flat_r = float(doc.get("flat_radius_m", doc.get("flat_r", 0.0)))
            self.assertLessEqual(flat_r / max(max_r, 1.0), 1.45, f"{sid}: oversized flat_r={flat_r} vs max_r={max_r}")

    def test_02_all_large_military_bases_have_xl_capital_ship_berth_and_support_infrastructure(self) -> None:
        for sid in ("arden_loc_43", "arden_loc_44", "kharis_loc_15"):
            doc = _load_site(sid)
            pads = doc["pads"]
            cap_pads = [p for p in pads if "CAPITAL BERTH" in p["name"].upper()]
            self.assertEqual(len(cap_pads), 1, f"{sid}: expected 1 XL Capital-Ship Pad")
            cp = cap_pads[0]
            sz = cp["size_m"]
            min_sz = min(sz) if isinstance(sz, list) else float(sz)
            self.assertGreaterEqual(min_sz, 64.0, f"{sid}: CAPITAL BERTH ALPHA size {min_sz}m < 64m")
            self.assertLessEqual(float(cp["centre"][1]), -150.0, f"{sid}: CAPITAL BERTH ALPHA must occupy forward apron")

            pids = set(doc["block_part_ids"])
            for req in (
                "mc3_blast_deflector_16m",
                "mk_cryo_sphere_cluster",
                "cg1_iso_freight_pod_cluster_16m",
                "m4_orbital_railgun_barbette",
                "mkh_mobile_boarding_gantry",
                "mkh_cryo_fuel_cart",
                "mk_deck_strobe_bollard",
                "m45_outpost_barricade_16m",
            ):
                self.assertIn(req, pids, f"{sid}: missing capital-pad/apron part '{req}'")

            # Verify every flight-clearing strip is strictly 2-point so UE 5.8 skips NPC patrol loops!
            clearing_paths = [wp for wp in doc["walk_paths"] if "_clear_" in wp["name"]]
            self.assertGreaterEqual(len(clearing_paths), 40, f"{sid}: missing flight-safety tree/rock clearing strips")
            for wp in clearing_paths:
                self.assertEqual(len(wp["points"]), 2, f"{sid}: clearing strip '{wp['name']}' must be 2-point")

    def test_03_large_military_bases_tree_clearing_grass_preservation_and_tight_treeline(self) -> None:
        for sid in ("arden_loc_43", "arden_loc_44"):
            doc = _load_site(sid)
            sim = ClearingSimulator(doc)

            # A. Inter-runway grassy pockets between Central Arm (X=0) & Wing Arms (X=+-96):
            #    100% cleared of tall trees/boulders, >= 85% preserve living meadow grass!
            pocket_pts = [
                (float(x), float(y))
                for x in range(-78, -28, 4)
                for y in range(-112, 12, 4)
            ] + [
                (float(x), float(y))
                for x in range(30, 80, 4)
                for y in range(-112, 12, 4)
            ]
            tree_cleared = sum(1 for x, y in pocket_pts if sim.clears_trees(x, y))
            grass_kept = sum(1 for x, y in pocket_pts if not sim.clears_grass(x, y))
            self.assertEqual(
                tree_cleared, len(pocket_pts),
                f"{sid}: {len(pocket_pts) - tree_cleared} inter-runway pocket points still allow tall trees!",
            )
            self.assertGreaterEqual(
                grass_kept / len(pocket_pts), 0.85,
                f"{sid}: inter-runway pockets scalped too much grass ({grass_kept}/{len(pocket_pts)} kept)!",
            )

            # B. Forward XL Capital Berth south approach + `vanguard_capital_pad` camera (-96, -238) sightline:
            #    100% cleared of tall trees/boulders, >= 90% keep living grass!
            approach_pts = [
                (float(x), float(y))
                for x in range(-106, 84, 4)
                for y in range(-248, -210, 4)
            ]
            app_tree_cleared = sum(1 for x, y in approach_pts if sim.clears_trees(x, y))
            app_grass_kept = sum(1 for x, y in approach_pts if not sim.clears_grass(x, y))
            self.assertEqual(
                app_tree_cleared, len(approach_pts),
                f"{sid}: {len(approach_pts) - app_tree_cleared} capital-pad approach points allow tall trees!",
            )
            self.assertGreaterEqual(
                app_grass_kept / len(approach_pts), 0.90,
                f"{sid}: capital-pad south approach scalped grass ({app_grass_kept}/{len(approach_pts)} kept)!",
            )

            # Explicitly check 10 m radius around the UE5 `vanguard_capital_pad` camera (-96, -238)
            for dx in (-10, -5, 0, 5, 10):
                for dy in (-10, -5, 0, 5, 10):
                    self.assertTrue(
                        sim.clears_trees(-96.0 + dx, -238.0 + dy),
                        f"{sid}: tree can block capital_pad camera at ({-96 + dx}, {-238 + dy})!",
                    )

            # C. Tight Arden forest treeline right outside the perimeter flanks & south rim (100% UNCLEARED!)
            outer_forest_pts = [
                (-172.0, -170.0), (172.0, -170.0), (-165.0, -215.0), (165.0, -215.0),
                (0.0, -275.0), (-60.0, -275.0), (60.0, -275.0),
                (-180.0, -70.0), (180.0, -70.0),
            ]
            for ox, oy in outer_forest_pts:
                self.assertFalse(
                    sim.clears_trees(ox, oy),
                    f"{sid}: outer forest point ({ox}, {oy}) unexpectedly cleared — treeline pushed too far back!",
                )

            # D. Grounded low-profile military apron debris/props present inside grassy inter-runway pockets!
            pids = doc["block_part_ids"]
            debris_in_grass = [
                (pids[int(r[0])], float(r[2]), float(r[3]))
                for r in doc["instances"]
                if 28.0 <= abs(float(r[2])) <= 76.0 and -112.0 <= float(r[3]) <= -10.0
            ]
            self.assertGreaterEqual(
                len(debris_in_grass), 20,
                f"{sid}: expected >= 20 grounded military apron debris/GSE props in grassy inter-runway pockets",
            )

    def test_04_small_garrisons_rotated_flight_line_tree_clear_and_grass_preserved(self) -> None:
        # Tests Fort Halcyon (0 deg), Camp Valiant (-20 deg), Highguard Garrison (+90 deg)!
        for sid in ("arden_loc_25", "arden_loc_26", "arden_loc_27"):
            doc = _load_site(sid)
            sim = ClearingSimulator(doc)
            site_yaw = (float(doc["pads"][0]["yaw"]) - 180.0) % 360.0

            # Flight-line shoulders & angled fighter hangar mouth approaches in local coordinates
            local_pts = [
                (float(x), float(y))
                for x in range(-124, -24, 4)
                for y in list(range(-48, -20, 4)) + list(range(20, 34, 4))
            ]
            world_pts = [_rot2(lx, ly, site_yaw) for lx, ly in local_pts]
            tree_cleared = sum(1 for wx, wy in world_pts if sim.clears_trees(wx, wy))
            grass_kept = sum(1 for wx, wy in world_pts if not sim.clears_grass(wx, wy))
            self.assertEqual(
                tree_cleared, len(world_pts),
                f"{sid} (yaw={site_yaw}): {len(world_pts) - tree_cleared} flight-shoulder points allow tall trees!",
            )
            self.assertGreaterEqual(
                grass_kept / len(world_pts), 0.90,
                f"{sid} (yaw={site_yaw}): flight shoulders scalped grass ({grass_kept}/{len(world_pts)} kept)!",
            )

            # Tight surrounding forest beyond the flight shoulders stays 100% intact!
            for lx, ly in ((-80.0, -72.0), (-80.0, 56.0), (-150.0, 0.0)):
                wx, wy = _rot2(lx, ly, site_yaw)
                self.assertFalse(
                    sim.clears_trees(wx, wy),
                    f"{sid}: outer forest point local ({lx}, {ly}) unexpectedly cleared!",
                )

    def test_05_medium_military_citadels_inter_arm_tree_clear_and_tight_forest(self) -> None:
        for sid in ("arden_loc_34", "arden_loc_35", "arden_loc_36"):
            doc = _load_site(sid)
            sim = ClearingSimulator(doc)

            pocket_pts = [
                (float(x), float(y))
                for x in range(-140, -34, 4)
                for y in list(range(-86, -28, 4)) + list(range(30, 88, 4))
            ]
            tree_cleared = sum(1 for x, y in pocket_pts if sim.clears_trees(x, y))
            grass_kept = sum(1 for x, y in pocket_pts if not sim.clears_grass(x, y))
            self.assertEqual(
                tree_cleared, len(pocket_pts),
                f"{sid}: {len(pocket_pts) - tree_cleared} inter-arm points allow tall trees!",
            )
            self.assertGreaterEqual(
                grass_kept / len(pocket_pts), 0.90,
                f"{sid}: inter-arm pockets scalped grass ({grass_kept}/{len(pocket_pts)} kept)!",
            )
            for ox, oy in ((-90.0, -150.0), (-90.0, 150.0), (-175.0, -60.0)):
                self.assertFalse(sim.clears_trees(ox, oy), f"{sid}: outer forest ({ox},{oy}) cleared!")

    def test_06_refinery_yards_dressed_and_pads_hug_meadow_grass(self) -> None:
        for sid in ("arden_loc_40", "arden_loc_41", "arden_loc_42"):
            doc = _load_site(sid)
            pids = doc["block_part_ids"]
            yard_props = [
                pids[int(r[0])]
                for r in doc["instances"]
                if 24.0 <= float(r[2]) <= 64.0
                and 28.0 <= abs(float(r[3])) <= 58.0
                and not pids[int(r[0])].startswith("gw_")
            ]
            self.assertGreaterEqual(len(yard_props), 6, f"{sid}: refinery concrete yard bays should be actively dressed!")
            # Verify meadow grass hugs outside the tanker pad apron (`arden_loc_42` Cascade!)
            if sid == "arden_loc_42":
                sim = ClearingSimulator(doc)
                self.assertFalse(sim.clears_grass(-144.0, -72.0), "Cascade grass between tanker pads should be preserved!")


if __name__ == "__main__":
    unittest.main()
