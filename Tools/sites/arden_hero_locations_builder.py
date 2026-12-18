#!/usr/bin/env python3
"""Arden 50-Location Overhaul V3 — Part 2:
  - 12 Medium Regional Hubs (`arden_loc_31..42`, 380–680 m, 3–4 pads):
      31-33: Medium Regional Starport Towns (`medium_regional_town`: Vaelen Cross, Timberline Cross, Amberfield)
      34-36: Medium Sherman-Scale Military Citadels (`medium_mil_citadel`: high-concept skybase scale!)
      37-39: Medium Re-Engineered Walkable Open-Pit Mines (`medium_open_pit_mine`, using `mine_pit_kit`!)
      40-42: Medium Coastal Refineries & Intermodal Terminals (`medium_coastal_refinery`: Tideforge, etc.)
  - 8 TRUE Large Regional Mega-Complexes (`arden_loc_43..50`, 950 m – 1.6 km!! 5–8 pads):
      43-44: 2 TRUE Large Fleet Military Super-Bases (`large_military_superbase`: Citadel Vanguard, Bastion Ironspire)
      45-46: 2 TRUE Large Multi-Pit Open-Pit Mega-Mines (`large_open_pit_megamine`: Deepvein Gorge, Kestrel Quarry Valley)
      47-48: 2 TRUE Large Regional Mega-Towns (`large_regional_megatown`: Highreach, Cedarfall Timber-Port)
      49-50: 2 TRUE Large Deepwater Industrial Spaceports & Mega-Refineries (`large_deepwater_spaceport_refinery`)
  + Canonical 50-Site Planetary Manifest (`Content/Places/arden_world_manifest.json`).

Enforces ALL V3 Rules:
  - 100% backed by `modular_master_registry.json`, `groundworks_kit_manifest.json`, and `mine_pit_kit_manifest.json`
  - ZERO banned parts, ZERO hardcoded fake trees, ZERO modern painted car roads or zebra crosswalks
  - 100% BFS-connected walk-nets across EVERY pad (including ALL THE WAY DOWN the open-pit mine
    switchback scaffolding from Z = 0 m -> -16 m -> -32 m -> -48 m plasma-bore floor chamber!)
  - Exact per-footprint `clear_boxes` and exact V3 `size_tier` metadata (`Tiny`/`Small`/`Medium`/`Large`)

Usage:
    python3 Tools/sites/arden_hero_locations_builder.py
"""

from __future__ import annotations

import hashlib
import json
import math
import random
import struct
import sys
from collections import deque
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import arden_atlas  # noqa: E402
import outpost_interiors_composer as oic  # noqa: E402

REGISTRY_PATH = REPO_ROOT / "SourceAssets" / "generated" / "modular_master_registry.json"
GW_MANIFEST_PATH = REPO_ROOT / "SourceAssets" / "generated" / "loc_kit" / "groundworks_kit" / "groundworks_kit_manifest.json"
MP_MANIFEST_PATH = REPO_ROOT / "SourceAssets" / "generated" / "loc_kit" / "mine_pit_kit" / "mine_pit_kit_manifest.json"
MIL45_HERO_MANIFEST_PATH = REPO_ROOT / "SourceAssets" / "generated" / "loc_kit" / "military_v4_5" / "military_v4_5_hero_manifest.json"
OIM_MANIFEST_PATH = REPO_ROOT / "SourceAssets" / "generated" / "loc_kit" / "outpost_interior_military_kit" / "outpost_interior_military_kit_manifest.json"
OII_MANIFEST_PATH = REPO_ROOT / "SourceAssets" / "generated" / "loc_kit" / "outpost_interior_industrial_kit" / "outpost_interior_industrial_kit_manifest.json"
PLACES_DIR = REPO_ROOT / "Content" / "Places"
ATLAS_PATH = PLACES_DIR / "arden_atlas_50.json"
MANIFEST_PATH = PLACES_DIR / "arden_world_manifest.json"

BANNED_PARTS: set[str] = {
    "ard_forest_conifer_hero_cluster",
    "hs3_hydro_pier_pod_14m",
    "hs3_tidal_turbine_ring_12m",
    "hs3_aquaculture_dock_16m",
    "hs3_coastal_wavebreak_walkway_12m",
    "hs3_geodesic_agri_dome_14m",
    "hs3_homestead_courtyard_pergola_10m",
    "hs3_frontier_pad_apron_22m",
    "hs3_coastal_lighthouse_beacon_26m",
    "sh3_windcatcher_adobe_tower_16m",
    "sh3_cantina_vault_shell_16m",
    "sh3_cliff_terrace_bazaar_16m",
    "sh3_bazaar_canopy_vault_12m",
}

MICRO_PROP_PREFIXES = ("mk_", "mkf_", "mkl_", "mkh_")

NATIVE_TEMPERATE_PALETTES: dict[str, dict[str, Any]] = {
    "native_temperate_concord_civic": {
        "mode": "preserve_native_pbr",
        "climate": "Temperate",
        "visual_theme": "concord_civic",
        "wealth": "Prosperous",
    },
    "native_temperate_heavy_steel_concrete": {
        "mode": "preserve_native_pbr",
        "climate": "Temperate",
        "visual_theme": "heavy_steel_concrete",
        "wealth": "Working",
    },
    "native_temperate_frontier_timber_concrete": {
        "mode": "preserve_native_pbr",
        "climate": "Temperate",
        "visual_theme": "frontier_timber_concrete",
        "wealth": "Weathered",
    },
    "native_temperate_interior": {
        "mode": "preserve_native_pbr",
        "climate": "Temperate",
        "wealth": "Clean",
    },
}


# ---------------------------------------------------------------------------
# 1. Registry Loader (Master Registry + Groundworks + Mine Pit Kit + Real Bounds)
# ---------------------------------------------------------------------------
def _read_glb_bounds_m(glb_path: Path) -> tuple[list[float], list[float]] | None:
    try:
        data = glb_path.read_bytes()
        if len(data) < 20 or data[:4] != b"glTF":
            return None
        chunk_len = struct.unpack("<I", data[12:16])[0]
        gltf = json.loads(data[20 : 20 + chunk_len].decode("utf-8"))
        mins = [1e9, 1e9, 1e9]
        maxs = [-1e9, -1e9, -1e9]
        found = False
        for mesh in gltf.get("meshes", []):
            for prim in mesh.get("primitives", []):
                pos = prim.get("attributes", {}).get("POSITION")
                if pos is not None:
                    acc = gltf["accessors"][pos]
                    if "min" in acc and "max" in acc:
                        found = True
                        for i in range(3):
                            mins[i] = min(mins[i], float(acc["min"][i]))
                            maxs[i] = max(maxs[i], float(acc["max"][i]))
        if not found:
            return None
        return (
            [round(mins[0], 3), round(-maxs[2], 3), round(mins[1], 3)],
            [round(maxs[0], 3), round(-mins[2], 3), round(maxs[1], 3)],
        )
    except Exception:
        return None


class RegistryIndex:
    """Lookup table of all modular parts + groundworks + mine_pit_kit -> UE paths & real bounds."""

    def __init__(
        self,
        registry_path: Path = REGISTRY_PATH,
        gw_path: Path = GW_MANIFEST_PATH,
        mp_path: Path = MP_MANIFEST_PATH,
    ) -> None:
        self.by_id: dict[str, dict[str, Any]] = {}
        self.by_ue_path: dict[str, dict[str, Any]] = {}

        raw = json.loads(registry_path.read_text(encoding="utf-8"))
        for kit in raw["modular_kits"]:
            self._ingest_kit(kit["culture"], kit["ue_content_folder"], kit["parts"])

        if gw_path.exists():
            gw = json.loads(gw_path.read_text(encoding="utf-8"))
            self._ingest_kit(
                gw.get("culture", "groundworks_kit"),
                gw.get("ue_content_folder", "/Game/Art/Modular/groundworks_kit"),
                gw.get("parts", gw.get("modules", [])),
            )
        else:
            raise FileNotFoundError(f"Missing groundworks manifest: {gw_path}")

        if mp_path.exists():
            mp = json.loads(mp_path.read_text(encoding="utf-8"))
            self._ingest_kit(
                mp.get("culture", "mine_pit_kit"),
                mp.get("ue_content_folder", "/Game/Art/Modular/mine_pit_kit"),
                mp.get("parts", mp.get("modules", [])),
            )
        else:
            raise FileNotFoundError(f"Missing mine_pit_kit manifest: {mp_path}")

        for extra_p, def_c, def_f in (
            (MIL45_HERO_MANIFEST_PATH, "military_v4_5", "/Game/Art/Modular/military_v4_5"),
            (OIM_MANIFEST_PATH, "outpost_interior_military_kit", "/Game/Art/Modular/OutpostInteriorMilitaryKit"),
            (OII_MANIFEST_PATH, "outpost_interior_industrial_kit", "/Game/Art/Modular/OutpostInteriorIndustrialKit"),
        ):
            if extra_p.exists():
                ed = json.loads(extra_p.read_text(encoding="utf-8"))
                self._ingest_kit(
                    ed.get("culture", def_c),
                    ed.get("ue_content_folder", def_f),
                    ed.get("parts", ed.get("modules", [])),
                )

    def _ingest_kit(self, culture: str, folder: str, parts: list[dict[str, Any]]) -> None:
        folder = folder.rstrip("/")
        for part in parts:
            pid = part["id"]
            ue_path = f"{folder}/SM_{pid}.SM_{pid}"
            glb_rel = part["visual_glb"]
            bmin = part.get("bounds_min")
            bmax = part.get("bounds_max")
            if not bmin or not bmax or (bmin == [0, 0, 0] and bmax == [0, 0, 0]):
                parsed = _read_glb_bounds_m(REPO_ROOT / glb_rel)
                if parsed:
                    bmin, bmax = parsed
                else:
                    bmin, bmax = [-1.0, -1.0, 0.0], [1.0, 1.0, 2.0]
            rec = {
                "id": pid,
                "culture": culture,
                "ue_path": ue_path,
                "visual_glb": glb_rel,
                "triangles": int(part.get("triangles", part.get("tris", 0))),
                "bounds_min": [float(v) for v in bmin],
                "bounds_max": [float(v) for v in bmax],
            }
            self.by_id[pid] = rec
            self.by_ue_path[ue_path] = rec

    def ue_path(self, part_id: str) -> str:
        if part_id not in self.by_id:
            raise KeyError(f"Part '{part_id}' not found in registry, groundworks, or mine_pit_kit!")
        return self.by_id[part_id]["ue_path"]

    def part(self, part_id: str) -> dict[str, Any]:
        if part_id not in self.by_id:
            raise KeyError(f"Part '{part_id}' not found in registry, groundworks, or mine_pit_kit!")
        return self.by_id[part_id]


# ---------------------------------------------------------------------------
# 2. Hero Site Composer Helper (Exact Clear Boxes + Sci-Fi Concourse Helpers!)
# ---------------------------------------------------------------------------
class HeroSiteBuilder:
    def __init__(self, reg: RegistryIndex, spec: dict[str, Any]) -> None:
        self.reg = reg
        self.spec = spec
        self.site_id = spec["site_id"]
        self.title = spec["title"]
        self.visual_theme = spec["visual_theme"]
        self.primary_pal = f"native_temperate_{self.visual_theme}"
        self.rng = random.Random(int(spec["seed"]))

        self._blocks: list[str] = []
        self._block_idx: dict[str, int] = {}
        self._block_part_ids: list[str] = []
        self._palettes: list[str] = []
        self._pal_idx: dict[str, int] = {}
        self.instances: list[list[Any]] = []
        self.clear_boxes: list[list[float]] = []
        self.pads: list[dict[str, Any]] = []
        self.npc_spots: list[dict[str, Any]] = []
        self.walk_paths: list[dict[str, Any]] = []
        self.elevators: list[dict[str, Any]] = []
        self.player_spots: dict[str, dict[str, Any]] = {}
        self.lights: list[dict[str, Any]] = []
        self.auto_support_pylons: bool | None = None
        self.support_pylons: list[dict[str, Any]] = []
        self.approach: dict[str, Any] = {
            "point": [-980.0, -140.0, 280.0],
            "facing": [0.94, 0.14, -0.28],
            "note": f"Clear visual approach into {self.title}",
        }

    def _get_block(self, part_id: str) -> int:
        if part_id in BANNED_PARTS:
            raise ValueError(f"BANNED part '{part_id}' forbidden in Arden V3!")
        ue = self.reg.ue_path(part_id)
        if ue not in self._block_idx:
            self._block_idx[ue] = len(self._blocks)
            self._blocks.append(ue)
            self._block_part_ids.append(part_id)
        return self._block_idx[ue]

    def _get_pal(self, pal_name: str) -> int:
        if pal_name not in NATIVE_TEMPERATE_PALETTES:
            raise ValueError(f"Unknown palette '{pal_name}'")
        if pal_name not in self._pal_idx:
            self._pal_idx[pal_name] = len(self._palettes)
            self._palettes.append(pal_name)
        return self._pal_idx[pal_name]

    def _add_clear_box_for_part(
        self,
        part_id: str,
        x: float,
        y: float,
        z: float,
        yaw: float,
        scale: float,
    ) -> None:
        if part_id.startswith(MICRO_PROP_PREFIXES):
            return
        rec = self.reg.part(part_id)
        bmin, bmax = rec["bounds_min"], rec["bounds_max"]
        if part_id in ("m45_viaduct_pier_64m", "mc3_viaduct_pier_60m"):
            z0 = bmin[2] * scale
            z1 = max(bmax[2] * scale, z0 + 4.0)
        elif part_id in (
            "m45_double_wide_carrier_arm_144m",
            "m45_single_wide_carrier_arm_144m",
            "m45_single_wide_carrier_arm_84m",
            "m4_carrier_deck_32m",
            "m4_carrier_prow_32m",
        ):
            z0 = bmin[2] * scale
            z1 = max(bmax[2] * scale, 1.5)
        else:
            z0 = max(bmin[2], -2.0) * scale
            z1 = max(bmax[2] * scale, z0 + 2.0)
        lcx = 0.5 * (bmin[0] + bmax[0]) * scale
        lcy = 0.5 * (bmin[1] + bmax[1]) * scale
        lcz = 0.5 * (z0 + z1)
        if part_id in ("gw_retaining_embankment_wall_16m", "gw_access_ramp_12m", "gw_concrete_grand_stairs_8m"):
            pad_xy = 1.65
        elif part_id.startswith(("gw_", "mp_")):
            pad_xy = 0.65
        else:
            pad_xy = 0.70
        hx = max(0.6, 0.5 * (bmax[0] - bmin[0]) * scale + pad_xy)
        hy = max(0.6, 0.5 * (bmax[1] - bmin[1]) * scale + pad_xy)
        hz = max(1.2, 0.5 * (z1 - z0) + 0.5)
        rad = math.radians(yaw)
        ca, sa = math.cos(rad), math.sin(rad)
        cx = x + lcx * ca - lcy * sa
        cy = y + lcx * sa + lcy * ca
        cz = z + lcz
        self.clear_boxes.append([
            round(cx, 2), round(cy, 2), round(cz, 2),
            round(hx, 2), round(hy, 2), round(hz, 2),
            round(yaw % 360.0, 2),
        ])

    def add_explicit_clear_box(
        self, cx: float, cy: float, cz: float, hx: float, hy: float, hz: float, yaw: float = 0.0
    ) -> None:
        self.clear_boxes.append([
            round(cx, 2), round(cy, 2), round(cz, 2),
            round(hx, 2), round(hy, 2), round(hz, 2),
            round(yaw % 360.0, 2),
        ])

    def add(
        self,
        part_id: str,
        x: float,
        y: float,
        z: float = 0.0,
        yaw: float = 0.0,
        *,
        pal: str | None = None,
        pitch: float = 0.0,
        roll: float = 0.0,
        scale: float = 1.0,
        emit_clear_box: bool = True,
    ) -> None:
        b = self._get_block(part_id)
        p = self._get_pal(pal or self.primary_pal)
        if abs(pitch) < 1e-4 and abs(roll) < 1e-4 and abs(scale - 1.0) < 1e-4:
            self.instances.append([b, p, round(x, 3), round(y, 3), round(z, 3), round(yaw % 360.0, 2)])
        else:
            self.instances.append([
                b, p,
                round(x, 3), round(y, 3), round(z, 3),
                round(yaw % 360.0, 2), round(pitch, 2), round(roll, 2), round(scale, 4),
            ])
        if emit_clear_box:
            self._add_clear_box_for_part(part_id, x, y, z, yaw, scale)

    def add_road_strip_x(
        self,
        y: float,
        x_vals: list[float],
        z: float = 0.0,
        gravel: bool = False,
        style: str | None = None,
    ) -> None:
        st = style or ("footpath" if gravel else ("industrial" if self.visual_theme == "heavy_steel_concrete" else "civic"))
        part_map = {
            "civic": "gw_paved_road_straight_16m",
            "industrial": "gw_industrial_deckway_16m",
            "boardwalk": "gw_frontier_boardwalk_12m",
            "footpath": "gw_gravel_dirt_track_16m",
        }
        part = part_map[st]
        dz = -0.05 if st == "footpath" else 0.0
        for xv in x_vals:
            self.add(part, xv, y, z + dz, 0.0)

    def add_road_strip_y(
        self,
        x: float,
        y_vals: list[float],
        z: float = 0.0,
        gravel: bool = False,
        style: str | None = None,
    ) -> None:
        st = style or ("footpath" if gravel else ("industrial" if self.visual_theme == "heavy_steel_concrete" else "civic"))
        part_map = {
            "civic": "gw_paved_road_straight_16m",
            "industrial": "gw_industrial_deckway_16m",
            "boardwalk": "gw_frontier_boardwalk_12m",
            "footpath": "gw_gravel_dirt_track_16m",
        }
        part = part_map[st]
        dz = -0.05 if st == "footpath" else 0.0
        for yv in y_vals:
            self.add(part, x, yv, z + dz, 90.0)

    def add_junction(self, x: float, y: float, z: float = 0.0, style: str | None = None) -> None:
        st = style or ("industrial" if self.visual_theme == "heavy_steel_concrete" else "civic")
        part = "gw_industrial_junction_16m" if st == "industrial" else "gw_paved_road_intersection_16m"
        self.add(part, x, y, z, 0.0)

    def add_pad(
        self,
        name: str,
        centre: tuple[float, float, float],
        nose: tuple[float, float, float],
        size_m: float,
        clear_height_m: float = 220.0,
        note: str = "",
    ) -> None:
        rad = size_m * 0.5
        yaw = round(math.degrees(math.atan2(nose[1], nose[0])) % 360.0, 2)
        self.pads.append({
            "name": name,
            "x": round(centre[0], 3),
            "y": round(centre[1], 3),
            "z": round(centre[2], 3),
            "yaw": yaw,
            "radius": round(rad, 2),
            "centre": [round(centre[0], 3), round(centre[1], 3), round(centre[2], 3)],
            "nose": [round(nose[0], 3), round(nose[1], 3), round(nose[2], 3)],
            "size_m": [round(size_m, 1), round(size_m, 1)],
            "clear_height_m": round(clear_height_m, 1),
            "note": note,
        })
        self.clear_boxes.append([
            round(centre[0], 2), round(centre[1], 2), round(centre[2] + 2.5, 2),
            round(rad + 1.0, 2), round(rad + 1.0, 2), 5.0, yaw,
        ])

    def add_npc(
        self,
        role: str,
        point: tuple[float, float, float],
        facing: tuple[float, float, float] = (1.0, 0.0, 0.0),
        pose: str = "stand",
        note: str = "",
    ) -> None:
        mag = math.sqrt(facing[0] ** 2 + facing[1] ** 2 + facing[2] ** 2) or 1.0
        f = [round(facing[0] / mag, 4), round(facing[1] / mag, 4), round(facing[2] / mag, 4)]
        fyaw = round(math.degrees(math.atan2(f[1], f[0])) % 360.0, 2)
        self.npc_spots.append({
            "role": role,
            "pose": pose,
            "x": round(point[0], 3),
            "y": round(point[1], 3),
            "z": round(point[2], 3),
            "yaw": fyaw,
            "point": [round(point[0], 3), round(point[1], 3), round(point[2], 3)],
            "facing": f,
            "note": note,
        })

    def add_walk(self, name: str, points: list[tuple[float, float, float]], closed: bool = False) -> None:
        pts: list[tuple[float, float, float]] = [tuple(float(c) for c in p) for p in points]
        if not closed and len(pts) >= 3:
            is_retraced = len(pts) >= 4 and all(
                math.dist(pts[i], pts[-i]) <= 1e-3 for i in range(1, len(pts) // 2 + 1)
            )
            if not is_retraced:
                pts = oic._close_open_walk_polyline(pts)
        self.walk_paths.append({
            "name": name,
            "closed": closed,
            "points": [[round(p[0], 3), round(p[1], 3), round(p[2], 3)] for p in pts],
        })

    def add_flight_tree_clearing_zone(
        self,
        name: str,
        x0: float,
        x1: float,
        y0: float,
        y1: float,
        z: float,
        *,
        sweep_axis: str,
        spine_coord: float,
        anchor_pt: tuple[float, float, float],
        step_m: float = 5.0,
    ) -> None:
        """Emit 2-point BFS-connected `bTreesAndRocksOnly` strips (`SpaceSite.cpp` WalkClear ±2.8 m).

        Because each strip has strictly 2 points (`Loop.Num() < 3`), UE 5.8 skips adding it to NPC
        stroll `Paths` while STILL emitting `WalkClear` (`bTreesAndRocksOnly = true`), felling tall
        trees & solid boulders across ship aprons/approaches while preserving 100% living grass!
        """
        def _grid_vals(a: float, b: float) -> list[float]:
            lo, hi = (a, b) if a <= b else (b, a)
            vals: list[float] = []
            cur = lo
            while cur < hi - 0.25:
                vals.append(round(cur, 2))
                cur += step_m
            vals.append(round(hi, 2))
            return vals

        if sweep_axis == "y":
            ys = _grid_vals(y0, y1)
            nearest_y = min(ys, key=lambda v: abs(v - anchor_pt[1]))
            if math.dist(anchor_pt, (spine_coord, nearest_y, z)) > 0.1:
                self.add_walk(f"{name}_anchor", [anchor_pt, (spine_coord, nearest_y, z)])
            for i in range(len(ys) - 1):
                self.add_walk(f"{name}_spine_{i}", [(spine_coord, ys[i], z), (spine_coord, ys[i + 1], z)])
            for i, yv in enumerate(ys):
                if x0 < spine_coord - 0.5:
                    self.add_walk(f"{name}_w_{i}", [(spine_coord, yv, z), (x0, yv, z)])
                if x1 > spine_coord + 0.5:
                    self.add_walk(f"{name}_e_{i}", [(spine_coord, yv, z), (x1, yv, z)])
        else:
            xs = _grid_vals(x0, x1)
            nearest_x = min(xs, key=lambda v: abs(v - anchor_pt[0]))
            if math.dist(anchor_pt, (nearest_x, spine_coord, z)) > 0.1:
                self.add_walk(f"{name}_anchor", [anchor_pt, (nearest_x, spine_coord, z)])
            for i in range(len(xs) - 1):
                self.add_walk(f"{name}_spine_{i}", [(xs[i], spine_coord, z), (xs[i + 1], spine_coord, z)])
            for i, xv in enumerate(xs):
                if y0 < spine_coord - 0.5:
                    self.add_walk(f"{name}_s_{i}", [(xv, spine_coord, z), (xv, y0, z)])
                if y1 > spine_coord + 0.5:
                    self.add_walk(f"{name}_n_{i}", [(xv, spine_coord, z), (xv, y1, z)])

    def add_elevator(self, ev: dict[str, Any]) -> None:
        self.elevators.append(ev)

    def add_player_spot(
        self,
        key: str,
        point: tuple[float, float, float],
        facing: tuple[float, float, float] = (1.0, 0.0, 0.0),
        note: str = "",
    ) -> None:
        self.player_spots[key] = {
            "point": [round(point[0], 3), round(point[1], 3), round(point[2], 3)],
            "facing": [round(facing[0], 3), round(facing[1], 3), round(facing[2], 3)],
            "note": note,
        }

    def add_light(
        self,
        point: tuple[float, float, float],
        colour: tuple[float, float, float] = (1.0, 0.90, 0.74),
        lumens: float = 120000.0,
        radius_m: float = 34.0,
        kind: str = "lamp",
    ) -> None:
        self.lights.append({
            "kind": kind,
            "x": round(point[0], 3),
            "y": round(point[1], 3),
            "z": round(point[2], 3),
            "point": [round(point[0], 3), round(point[1], 3), round(point[2], 3)],
            "colour": [round(colour[0], 3), round(colour[1], 3), round(colour[2], 3)],
            "lumens_suggested": round(lumens, 1),
            "radius_m": round(radius_m, 1),
        })

    def add_support_pylon(
        self,
        x: float,
        y: float,
        deck_z: float = -3.2,
        width_m: float = 10.0,
        yaw_deg: float = 0.0,
    ) -> None:
        self.support_pylons.append({
            "x": round(float(x), 3),
            "y": round(float(y), 3),
            "deck_z": round(float(deck_z), 3),
            "width_m": round(float(width_m), 3),
            "yaw_deg": round(float(yaw_deg), 3),
        })

    def to_dict(self) -> dict[str, Any]:
        oic.sanitize_site_terrace_pads(self)
        xs, ys, zs = [], [], []
        min_z_embed = 0.0
        total_tris = 0
        gw_count = 0
        mp_count = 0
        for row in self.instances:
            pid = self._block_part_ids[int(row[0])]
            if pid.startswith("gw_"):
                gw_count += 1
            elif pid.startswith("mp_"):
                mp_count += 1
            rec = self.reg.part(pid)
            sc = float(row[8]) if len(row) >= 9 else 1.0
            bmin, bmax = rec["bounds_min"], rec["bounds_max"]
            wx, wy, wz, wyaw = float(row[2]), float(row[3]), float(row[4]), float(row[5])
            rad = math.radians(wyaw)
            ca, sa = math.cos(rad), math.sin(rad)
            for cx in (bmin[0] * sc, bmax[0] * sc):
                for cy in (bmin[1] * sc, bmax[1] * sc):
                    xs.append(wx + cx * ca - cy * sa)
                    ys.append(wy + cx * sa + cy * ca)
            zs.extend([wz + bmin[2] * sc, wz + bmax[2] * sc])
            min_z_embed = min(min_z_embed, wz + bmin[2] * sc)
            total_tris += rec["triangles"]

        span_x = round(max(xs) - min(xs), 2) if xs else 0.0
        span_y = round(max(ys) - min(ys), 2) if ys else 0.0
        max_r = max((math.hypot(x, y) for x, y in zip(xs, ys)), default=0.0)
        palettes_out = {name: NATIVE_TEMPERATE_PALETTES[name] for name in self._palettes}

        out: dict[str, Any] = {
            "schema": "spacegame_modular_site_v2",
            "site_id": self.site_id,
            "name": self.site_id,
            "title": self.title,
            "subtitle": self.spec["lore"],
            "region": self.spec["region"],
            "lore": self.spec["lore"],
            "planet": "Arden",
            "size_tier": self.spec["size_tier"],
            "tier": self.spec["tier"],
            "visual_theme": self.visual_theme,
            "kind": self.spec["archetype"],
            "archetype": self.spec["archetype"],
            "town_kind": self.spec["town_kind"],
            "faction": self.spec["faction"],
            "biome_target": self.spec["biome_target"],
            "flat_r": self.spec["flat_r"],
            "blend_r": self.spec["blend_r"],
            "flat_radius_m": self.spec["flat_r"],
            "blend_radius_m": self.spec["blend_r"],
            "climate": "Temperate",
            "wealth": self.spec["wealth"],
            "seed": self.spec["seed"],
            "built_from": "modular_v3",
            "in_orbit": False,
            "map_color": self.spec["map_color"],
            "bounds": {
                "x": [round(min(xs), 2), round(max(xs), 2)],
                "y": [round(min(ys), 2), round(max(ys), 2)],
                "z": [round(min(zs), 2), round(max(zs), 2)],
                "span_x_m": span_x,
                "span_y_m": span_y,
                "footprint_span_m": round(max(span_x, span_y), 2),
                "max_r": round(max_r, 2),
            },
            "blocks": self._blocks,
            "block_part_ids": self._block_part_ids,
            "palette_names": self._palettes,
            "palettes": palettes_out,
            "instances": self.instances,
            "clear_boxes": self.clear_boxes,
            "counts": {
                "instances": len(self.instances),
                "groundworks_instances": gw_count,
                "mine_pit_instances": mp_count,
                "unique_parts": len(self._blocks),
                "clear_boxes": len(self.clear_boxes),
                "estimated_triangles": total_tris,
                "pads": len(self.pads),
                "npc_spots": len(self.npc_spots),
                "walk_paths": len(self.walk_paths),
                "elevators": len(self.elevators),
                "lights": len(self.lights),
                "foundation_embed_m": round(min_z_embed, 2),
            },
            "pads": self.pads,
            "approach": self.approach,
            "lamps": self.lights,
            "lights": self.lights,
            "spots": self.npc_spots,
            "npc_spots": self.npc_spots,
            "walks": [w["points"] for w in self.walk_paths],
            "walk_paths": self.walk_paths,
            "elevators": self.elevators,
            "player_spots": self.player_spots,
        }
        if self.auto_support_pylons is not None:
            out["auto_support_pylons"] = bool(self.auto_support_pylons)
        if self.support_pylons:
            out["support_pylons"] = self.support_pylons
        return out


# ---------------------------------------------------------------------------
# 3. SHARED ENGINEERED STEPPED -48m OPEN-PIT & WALKABLE SCAFFOLDING ENGINE!
# ---------------------------------------------------------------------------
def add_engineered_open_pit(
    sb: HeroSiteBuilder,
    cx: float,
    cy: float,
    *,
    add_north_descent: bool = True,
    add_bore_bridge: bool = True,
    add_twin_conveyors: bool = True,
) -> tuple[float, float, float]:
    """Builds a monumental 3-tier rock-bolted -48m open-pit excavation centered at (cx, cy)!

    Exact snap contract:
      - Tier 0 Rim      (Z =   0 -> -16 m): inner wall face at R = 80m, corners at +-84m (160x160m opening!)
      - Tier 1 Terrace  (Z = -16 -> -32 m): inner wall face at R = 64m, corners at +-68m (128x128m opening!)
      - Tier 2 Terrace  (Z = -32 -> -48 m): inner wall face at R = 48m, corners at +-52m ( 96x 96m opening!)
      - Pit Floor       (Z = -48 m):        `mp_pit_floor_bore_chamber_48m` + surrounding concrete slabs!
      - Walkable Switchback Scaffolding Descent (Z = 0 -> -16 -> -32 -> -48 m) on South Wall (+ North Wall)
        with cantilevered 24m catwalks snapped millimeter-flush to tower side portals!
      - Twin 3-stage Inclined Ore Conveyors climbing straight from the -48m crusher hoppers up to Z = +2m on East Rim!

    Returns the rim entry coordinate (x, y, 0.0) of the South switchback descent tower for BFS walk-net linking!
    """
    # Explicit pit opening clear_box so zero native biome conifers EVER sprout inside the excavation!
    sb.add_explicit_clear_box(cx, cy, -24.0, 92.0, 92.0, 28.0, 0.0)

    # 1. THREE STEPPED TIERS OF ROCK-BOLTED CONCRETE RETAINING BENCHES & CORNER BUTTRESS PIERS!
    tiers = [
        # (z_top, wall_r, corner_r, wall_offsets)
        (0.0,   80.0, 84.0, (-64.0, -32.0, 0.0, 32.0, 64.0)),
        (-16.0, 64.0, 68.0, (-48.0, -16.0, 16.0, 48.0)),
        (-32.0, 48.0, 52.0, (-32.0, 0.0, 32.0)),
    ]
    for zt, wr, cr, offs in tiers:
        # 4 massive octagonal corner buttresses with floodlight masts
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                sb.add("mp_pit_corner_buttress_16m", cx + sx * cr, cy + sy * cr, zt, 0.0, emit_clear_box=False)
        # 4 perimeter walls facing INWARD (+Y local = into pit!)
        for off in offs:
            sb.add("mp_pit_retaining_bench_32m", cx + off, cy - wr, zt, 0.0, emit_clear_box=False)    # South -> faces +Y
            sb.add("mp_pit_retaining_bench_32m", cx + off, cy + wr, zt, 180.0, emit_clear_box=False)  # North -> faces -Y
            sb.add("mp_pit_retaining_bench_32m", cx - wr, cy + off, zt, 270.0, emit_clear_box=False)  # West  -> faces +X
            sb.add("mp_pit_retaining_bench_32m", cx + wr, cy + off, zt, 90.0, emit_clear_box=False)   # East  -> faces -X

    # Concrete terrace floor paving along ALL 4 SIDES of Terrace 1 (Z=-16m) & Terrace 2 (Z=-32m) walkways!
    for off in (-60.0, -48.0, -36.0, -24.0, -12.0, 0.0, 12.0, 24.0, 36.0, 48.0, 60.0):
        sb.add("gw_concrete_terrace_pad_12m", cx + off, cy - 70.5, -16.05, 0.0, emit_clear_box=False)
        sb.add("gw_concrete_terrace_pad_12m", cx + off, cy + 70.5, -16.05, 0.0, emit_clear_box=False)
        sb.add("gw_concrete_terrace_pad_12m", cx - 70.5, cy + off, -16.05, 0.0, emit_clear_box=False)
        sb.add("gw_concrete_terrace_pad_12m", cx + 70.5, cy + off, -16.05, 0.0, emit_clear_box=False)
    for off in (-48.0, -36.0, -24.0, -12.0, 0.0, 12.0, 24.0, 36.0, 48.0):
        sb.add("gw_concrete_terrace_pad_12m", cx + off, cy - 54.5, -32.05, 0.0, emit_clear_box=False)
        sb.add("gw_concrete_terrace_pad_12m", cx + off, cy + 54.5, -32.05, 0.0, emit_clear_box=False)
        sb.add("gw_concrete_terrace_pad_12m", cx - 54.5, cy + off, -32.05, 0.0, emit_clear_box=False)
        sb.add("gw_concrete_terrace_pad_12m", cx + 54.5, cy + off, -32.05, 0.0, emit_clear_box=False)

    # 2. ENGINEERED -48m PIT FLOOR & GLOWING ARMORED PLASMA-BORE CHAMBER!
    sb.add("mp_pit_floor_bore_chamber_48m", cx, cy, -48.0, 0.0, emit_clear_box=False)
    for fx in (-34.0, -12.0, 12.0, 34.0):
        for fy in (-34.0, 34.0):
            sb.add("gw_concrete_terrace_pad_24m", cx + fx, cy + fy, -48.08, 0.0, emit_clear_box=False)
    for fy in (-12.0, 12.0):
        sb.add("gw_concrete_terrace_pad_24m", cx - 34.0, cy + fy, -48.08, 0.0, emit_clear_box=False)
        sb.add("gw_concrete_terrace_pad_24m", cx + 34.0, cy + fy, -48.08, 0.0, emit_clear_box=False)

    # 3. HERO OVERHEAD 84m EXCAVATOR PLASMA-BORE BRIDGE (scaled 1.50 -> piers dead-centered on Terrace 2 at +-55.2m!)
    if add_bore_bridge:
        sb.add("mn3_excavator_bore_bridge_84m", cx, cy, -16.0, 90.0, scale=1.50, emit_clear_box=False)

    # 4. 100% WALKABLE SOUTH-WALL SWITCHBACK SCAFFOLDING DESCENT (Z = 0 -> -16 -> -32 -> -48m!)
    # Placed at tx_s = cx - 34.0 -> 11.5m WIDE CLEAR WEST of the South bridge pier (X in [cx-15.5, cx+15.5])!
    tx_s = cx - 34.0
    sb.add("mp_scaffolding_switchback_descent_16m", tx_s, cy - 80.0, 0.0, 0.0, emit_clear_box=False)
    sb.add("mp_scaffolding_switchback_descent_16m", tx_s, cy - 64.0, -16.0, 0.0, emit_clear_box=False)
    sb.add("mp_scaffolding_switchback_descent_16m", tx_s, cy - 48.0, -32.0, 0.0, emit_clear_box=False)

    # Cantilevered 24m pit-wall catwalks snapped MILLIMETER-FLUSH to Tower West portals (X = tx_s - 19.0 = cx - 53.0)!
    sb.add("mp_scaffolding_catwalk_span_24m", tx_s - 19.0, cy - 80.0, 0.0, 0.0, emit_clear_box=False)
    sb.add("mp_scaffolding_catwalk_span_24m", tx_s - 19.0, cy - 80.0, -8.0, 0.0, emit_clear_box=False)
    sb.add("mp_scaffolding_catwalk_span_24m", tx_s - 19.0, cy - 64.0, -16.0, 0.0, emit_clear_box=False)
    sb.add("mp_scaffolding_catwalk_span_24m", tx_s - 19.0, cy - 64.0, -24.0, 0.0, emit_clear_box=False)
    # East-side Terrace 1 & Terrace 2 inspection catwalks overlooking the inclined ore conveyors (clear East of pier!)
    sb.add("mp_scaffolding_catwalk_span_24m", cx + 32.0, cy - 80.0, 0.0, 0.0, emit_clear_box=False)
    sb.add("mp_scaffolding_catwalk_span_24m", cx + 32.0, cy - 64.0, -16.0, 0.0, emit_clear_box=False)
    sb.add("mp_scaffolding_catwalk_span_24m", cx + 24.0, cy - 48.0, -32.0, 0.0, emit_clear_box=False)

    # West-Wall cantilevered catwalks clinging right beneath the overhanging quarry pads!
    for cy_off in (-24.0, 24.0):
        sb.add("mp_scaffolding_catwalk_span_24m", cx - 80.0, cy + cy_off, -8.0, 270.0, emit_clear_box=False)
        sb.add("mp_scaffolding_catwalk_span_24m", cx - 64.0, cy + cy_off, -24.0, 270.0, emit_clear_box=False)
    sb.add("mp_scaffolding_catwalk_span_24m", cx - 48.0, cy, -32.0, 270.0, emit_clear_box=False)

    # Grated floor walkways bridging Tower 3 bottom exit (cx-39.3, cy-37.2, -48) straight into Bore Chamber South Portal (cx, cy-24, -48)!
    sb.add("gw_metal_walkway_deck_8m", cx - 39.3, cy - 33.0, -48.0, 90.0, emit_clear_box=False)
    for wx in (-35.0, -27.0, -19.0, -11.0, -3.0):
        sb.add("gw_metal_walkway_deck_8m", cx + wx, cy - 29.0, -48.0, 0.0, emit_clear_box=False)

    # Optional Mirror North-Wall Switchback Scaffolding Descent (11.5m clear East of North bridge pier!)
    if add_north_descent:
        tx_n = cx + 34.0
        sb.add("mp_scaffolding_switchback_descent_16m", tx_n, cy + 80.0, 0.0, 180.0, emit_clear_box=False)
        sb.add("mp_scaffolding_switchback_descent_16m", tx_n, cy + 64.0, -16.0, 180.0, emit_clear_box=False)
        sb.add("mp_scaffolding_switchback_descent_16m", tx_n, cy + 48.0, -32.0, 180.0, emit_clear_box=False)
        sb.add("mp_scaffolding_catwalk_span_24m", tx_n + 19.0, cy + 80.0, -8.0, 180.0, emit_clear_box=False)
        sb.add("mp_scaffolding_catwalk_span_24m", cx - 32.0, cy + 64.0, -16.0, 180.0, emit_clear_box=False)
        sb.add("mp_scaffolding_catwalk_span_24m", cx - 24.0, cy + 48.0, -32.0, 180.0, emit_clear_box=False)

    # 5. TWIN 3-STAGE INCLINED ORE CONVEYOR SPINES climbing straight from the -48m crusher hoppers up to East Rim!
    conv_ys = (cy - 15.8, cy + 15.8) if add_twin_conveyors else (cy - 15.8,)
    for cy_c in conv_ys:
        sb.add("mp_ore_conveyor_incline_32m", cx + 18.0, cy_c, -46.0, 0.0, emit_clear_box=False)
        sb.add("mp_ore_conveyor_incline_32m", cx + 39.0, cy_c, -30.0, 0.0, emit_clear_box=False)
        sb.add("mp_ore_conveyor_incline_32m", cx + 60.0, cy_c, -14.0, 0.0, emit_clear_box=False)

    # 6. 100% CONTINUOUS WALKABLE BFS PATH FROM RIM (Z=0) ALL THE WAY DOWN SCAFFOLDING TO -48m BORE FLOOR!
    sx_ent = tx_s - 5.3   # Top/Bottom entry center X of South towers (-23.3 relative to cx)
    sx_east = tx_s + 5.3  # East switchback landing X of South towers (-12.7 relative to cx)
    sb.add_walk("pit_scaffolding_descent_0_to_neg48m", [
        # Rim entry -> Tower 1 (Z = 0 -> -16m)
        (sx_ent, cy - 82.0, 0.0),
        (sx_ent, cy - 72.0, 0.0),
        (sx_east, cy - 72.0, -4.0),
        (sx_ent, cy - 74.8, -8.0),
        (sx_east, cy - 72.0, -12.0),
        (sx_ent, cy - 70.0, -16.0),
        # Terrace 1 concrete bench -> Tower 2 (Z = -16 -> -32m)
        (sx_ent, cy - 66.0, -16.0),
        (sx_ent, cy - 56.0, -16.0),
        (sx_east, cy - 56.0, -20.0),
        (sx_ent, cy - 58.8, -24.0),
        (sx_east, cy - 56.0, -28.0),
        (sx_ent, cy - 54.0, -32.0),
        # Terrace 2 concrete bench -> Tower 3 (Z = -32 -> -48m)
        (sx_ent, cy - 50.0, -32.0),
        (sx_ent, cy - 40.0, -32.0),
        (sx_east, cy - 40.0, -36.0),
        (sx_ent, cy - 42.8, -40.0),
        (sx_east, cy - 40.0, -44.0),
        (sx_ent, cy - 38.0, -48.0),
        # Pit Floor grated walkway -> Inside Glowing -48m Bore Chamber!
        (sx_ent, cy - 29.0, -48.0),
        (cx, cy - 29.0, -48.0),
        (cx, cy - 24.0, -48.0),
        (cx, cy - 12.5, -48.0),
    ])
    # Branching walkable cantilevered catwalk gallery at Z = -16m & Z = -24m
    sb.add_walk("pit_wall_catwalk_galleries", [
        (sx_ent, cy - 66.0, -16.0),
        (tx_s - 7.0, cy - 58.8, -16.0),
        (tx_s - 31.0, cy - 58.8, -16.0),
    ])

    # Deep pit practical illumination (glowing cyan bore shaft + warm work-lamps down the scaffolding!)
    sb.add_light((cx, cy, -44.0), (0.16, 0.88, 1.00), 340000.0, 74.0, kind="plasma_bore")
    sb.add_light((cx, cy, -24.0), (0.20, 0.84, 1.00), 220000.0, 62.0, kind="plasma_bore")
    sb.add_light((sx_ent, cy - 72.0, -6.0), (1.00, 0.72, 0.32), 140000.0, 36.0, kind="scaffolding_lamp")
    sb.add_light((sx_east, cy - 56.0, -21.0), (1.00, 0.72, 0.32), 150000.0, 38.0, kind="scaffolding_lamp")
    sb.add_light((sx_ent, cy - 40.0, -38.0), (1.00, 0.72, 0.32), 160000.0, 40.0, kind="scaffolding_lamp")
    sb.add_light((cx + 15.8, cy - 15.8, -40.0), (1.00, 0.64, 0.24), 140000.0, 38.0, kind="hopper_lamp")
    sb.add_light((cx - 15.8, cy + 15.8, -36.0), (1.00, 0.68, 0.28), 140000.0, 38.0, kind="lift_lamp")
    # Corner pit terrace floodlights illuminating all 4 stepped concrete benches cleanly!
    for flx, fly, flz in (
        (cx - 64.0, cy - 64.0, -10.0), (cx + 64.0, cy - 64.0, -10.0),
        (cx - 64.0, cy + 64.0, -10.0), (cx + 64.0, cy + 64.0, -10.0),
        (cx + 46.0, cy + 46.0, -26.0), (cx - 46.0, cy + 46.0, -26.0),
    ):
        sb.add_light((flx, fly, flz), (1.00, 0.84, 0.62), 180000.0, 62.0, kind="pit_terrace_flood")

    return (sx_ent, cy - 82.0, 0.0)


# ---------------------------------------------------------------------------
# 3B. SUPER-DEEP -144 m (9-TIER!) ABYSSAL OPEN-PIT & WALKABLE SCAFFOLDING ENGINE!
# ---------------------------------------------------------------------------
def add_abyssal_open_pit_144m(
    sb: HeroSiteBuilder,
    cx: float,
    cy: float,
    *,
    mirror_conveyors: bool = False,
) -> tuple[float, float, float]:
    """Builds a JAW-DROPPING SUPER-DEEP -144 m (9-TIER!) tapered rock-bolted open-pit chasm!

    Exact zero-overlap snap contract across ALL 9 descending tiers (`12.0 m` step-in per `16.0 m` drop, 53.1 deg slope!):
      - Tier 0 Rim      (Z =    0 -> -16 m): R = 144 m (288 x 288 m Rim Opening!)
      - Tier 1 Terrace  (Z =  -16 -> -32 m): R = 132 m (264 x 264 m)
      - Tier 2 Terrace  (Z =  -32 -> -48 m): R = 120 m (240 x 240 m)  <- Eye-level Vertigo Catwalk (Z = -30.2m)!
      - Tier 3 Terrace  (Z =  -48 -> -64 m): R = 108 m (216 x 216 m)
      - Tier 4 Terrace  (Z =  -64 -> -80 m): R =  96 m (192 x 192 m)
      - Tier 5 Terrace  (Z =  -80 -> -96 m): R =  84 m (168 x 168 m)  <- Mid-pit Conveyor Switchback Transfer Deck!
      - Tier 6 Terrace  (Z =  -96 -> -112 m): R = 72 m (144 x 144 m)
      - Tier 7 Terrace  (Z = -112 -> -128 m): R = 60 m (120 x 120 m)
      - Tier 8 Terrace  (Z = -128 -> -144 m): R = 48 m ( 96 x  96 m)
      - Abyssal Floor   (Z = -144 m): glowing `mp_pit_floor_bore_chamber_48m` + concrete extraction deck!
      - 9 stacked `mp_scaffolding_switchback_descent_16m` towers on BOTH South & North walls (exact 12m step-in
        connects every bottom exit directly into the next tier's top entry bridge with 0.0m gap!) + wrapping
        `mp_scaffolding_catwalk_span_24m` galleries + Twin 9-stage zig-zag `mp_ore_conveyor_incline_32m` spines
        climbing all 144 vertical meters up to the East Rim crushers!
      - Soaring Rim-Spanning `mn3_excavator_bore_bridge_84m` on 150m concrete super-piers + 160m plasma beam!

    Returns the rim entry coordinate `(x, y, 0.0)` of the South 9-tier scaffolding descent spine.
    """
    # Explicit deep chasm clear_box so ZERO conifers EVER sprout inside the 288x288m -144m pit!
    sb.add_explicit_clear_box(cx, cy, -74.0, 152.0, 152.0, 78.0, 0.0)

    # 1. NINE TAPERED TIERS OF ROCK-BOLTED CONCRETE RETAINING BENCHES & CORNER BUTTRESSES (ZERO bench overlap!)
    tiers = [
        # (z_top, wall_r, corner_r, wall_offsets)
        (   0.0, 144.0, 148.0, (-128.0, -96.0, -64.0, -32.0, 0.0, 32.0, 64.0, 96.0, 128.0)),
        ( -16.0, 132.0, 136.0, (-112.0, -80.0, -48.0, -16.0, 16.0, 48.0, 80.0, 112.0)),
        ( -32.0, 120.0, 120.5, ( -96.0, -64.0, -32.0,   0.0, 32.0, 64.0, 96.0)),
        ( -48.0, 108.0, 112.0, ( -96.0, -64.0, -32.0,   0.0, 32.0, 64.0, 96.0)),
        ( -64.0,  96.0, 100.0, ( -80.0, -48.0, -16.0,  16.0, 48.0, 80.0)),
        ( -80.0,  84.0,  88.0, ( -64.0, -32.0,   0.0,  32.0, 64.0)),
        ( -96.0,  72.0,  72.5, ( -48.0, -16.0,  16.0,  48.0)),
        (-112.0,  60.0,  64.0, ( -48.0, -16.0,  16.0,  48.0)),
        (-128.0,  48.0,  52.0, ( -32.0,   0.0,  32.0)),
    ]
    for zt, wr, cr, offs in tiers:
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                sb.add("mp_pit_corner_buttress_16m", cx + sx * cr, cy + sy * cr, zt, 0.0, emit_clear_box=False)
        for off in offs:
            sb.add("mp_pit_retaining_bench_32m", cx + off, cy - wr, zt, 0.0, emit_clear_box=False)    # South -> faces +Y
            sb.add("mp_pit_retaining_bench_32m", cx + off, cy + wr, zt, 180.0, emit_clear_box=False)  # North -> faces -Y
            sb.add("mp_pit_retaining_bench_32m", cx - wr, cy + off, zt, 270.0, emit_clear_box=False)  # West  -> faces +X
            sb.add("mp_pit_retaining_bench_32m", cx + wr, cy + off, zt, 90.0, emit_clear_box=False)   # East  -> faces -X

    # 2. ABYSSAL -144m PIT FLOOR & GLOWING ARMORED PLASMA-BORE CHAMBER!
    sb.add("mp_pit_floor_bore_chamber_48m", cx, cy, -144.0, 0.0, emit_clear_box=False)
    for fx in (-34.0, -12.0, 12.0, 34.0):
        for fy in (-34.0, 34.0):
            sb.add("gw_concrete_terrace_pad_24m", cx + fx, cy + fy, -144.08, 0.0, emit_clear_box=False)
    for fy in (-12.0, 12.0):
        sb.add("gw_concrete_terrace_pad_24m", cx - 34.0, cy + fy, -144.08, 0.0, emit_clear_box=False)
        sb.add("gw_concrete_terrace_pad_24m", cx + 34.0, cy + fy, -144.08, 0.0, emit_clear_box=False)

    # 3. SOARING RIM-SPANNING PLASMA-BORE EXCAVATOR SKY-BRIDGE + MATCHING MONUMENTAL CAISSON SUPER-PIERS + 160m BEAM!
    # Hero excavator bore bridge spanning center chasm (scale=1.68 -> leg centers Y=+-61.82m, foot Z=-41.04m,
    # foot width 34.3m X x 22.8m Y; deck Z=+18m, derrick crown Z=+74m!)
    sb.add("mn3_excavator_bore_bridge_84m", cx, cy, 6.0, 90.0, scale=1.68, emit_clear_box=False)
    # Twin side-by-side massive battered concrete caisson piers (`m45_viaduct_pier_64m`) directly beneath BOTH bridge
    # leg footprints (X=+-7.8m, Y=+-61.8m) flaring seamlessly from inside the leg foot (-36.8m) past bedrock (-157.4m)!
    for sy in (-1.0, 1.0):
        py_leg = cy + sy * 61.8
        for px_off in (-7.8, 7.8):
            # Upper caisson tucked 4.2m cleanly UP INSIDE the bridge leg foot (-41.04m -> -97.6m)
            sb.add("m45_viaduct_pier_64m", cx + px_off, py_leg, -35.0, 0.0, scale=0.92, emit_clear_box=False)
            # Lower flared bedrock caisson nesting cleanly into Tier 6/7/8 benches down to -157.4m!
            sb.add("m45_viaduct_pier_64m", cx + px_off, py_leg, -86.0, 0.0, scale=1.05, emit_clear_box=False)
        # Heavy rim approach viaducts bridging Y = +-70.6m -> North & South Pit Rims (Y = +-144m) + mid-span pier!
        sb.add("rf3_ore_conveyor_viaduct_48m", cx, cy + sy * 106.0, 4.0, 90.0, scale=1.32, emit_clear_box=False)
        sb.add("m45_viaduct_pier_64m", cx, cy + sy * 112.0, 10.0, 0.0, scale=0.86, emit_clear_box=False)
    # Submerged plasma column emitter inside the -144m bore collar so UE 5.8 ALSO gets a full 160m beam!
    sb.add("mc3_skybeam_emitter_tower", cx, cy, -166.0, 0.0, emit_clear_box=False)

    # 4. 9-TIER CONTINUOUS WALKABLE SCAFFOLDING DESCENT LABYRINTH (Z = 0 -> -144m!) ON SOUTH & NORTH WALLS!
    tx_s = cx - 26.0
    tx_n = cx + 26.0
    for ti, (zt, wr, _cr, _offs) in enumerate(tiers):
        # South-wall primary walkable 9-tier switchback descent spine (Z = 0 -> -16 -> ... -> -144m!)
        sb.add("mp_scaffolding_switchback_descent_16m", tx_s, cy - wr, zt, 0.0, emit_clear_box=False)
        # Mirror North-wall 9-tier switchback descent spine
        sb.add("mp_scaffolding_switchback_descent_16m", tx_n, cy + wr, zt, 180.0, emit_clear_box=False)
        # Concrete bench transfer pad beneath every tower foot
        if ti < 8:
            sb.add("gw_concrete_terrace_pad_12m", tx_s - 2.0, cy - (wr - 6.0), zt - 16.05, 0.0, emit_clear_box=False)

        # Cantilevered 24m pit-wall catwalks snapped MILLIMETER-FLUSH to South Tower West portals (X = tx_s - 19.0)!
        if ti <= 7:
            sb.add("mp_scaffolding_catwalk_span_24m", tx_s - 19.0, cy - wr, zt, 0.0, emit_clear_box=False)
        if ti in (0, 1, 2, 3, 4, 5):
            sb.add("mp_scaffolding_catwalk_span_24m", tx_s - 43.0, cy - wr, zt, 0.0, emit_clear_box=False)
        if ti in (1, 2, 3):
            sb.add("mp_scaffolding_catwalk_span_24m", tx_s - 67.0, cy - wr, zt, 0.0, emit_clear_box=False)
        # East-of-bridge South inspection catwalks + North-wall dramatic gallery ribbons!
        if ti in (0, 2, 4, 6):
            sb.add("mp_scaffolding_catwalk_span_24m", cx + 32.0, cy - wr, zt, 0.0, emit_clear_box=False)
            sb.add("mp_scaffolding_catwalk_span_24m", tx_n + 19.0, cy + wr, zt, 180.0, emit_clear_box=False)
            sb.add("mp_scaffolding_catwalk_span_24m", cx - 32.0, cy + wr, zt, 180.0, emit_clear_box=False)
        # West-Wall cantilevered catwalks clinging directly beneath the 3 overhanging quarry pads!
        if ti in (1, 2, 3, 4, 5, 6):
            for wy_off in (-36.0, 36.0) if wr >= 96.0 else (0.0,):
                sb.add("mp_scaffolding_catwalk_span_24m", cx - wr, cy + wy_off, zt, 270.0, emit_clear_box=False)

    # Grated floor walkways bridging Tier 8 bottom exit (tx_s - 5.3, cy - 37.15, -144) into Bore Chamber South Portal!
    sx_ent = tx_s - 5.3   # Exact top/bottom entry centerline X of all 9 stacked South towers (-31.3)
    sx_east = tx_s + 5.3  # Exact east switchback landing X of all 9 stacked South towers (-20.7)
    sb.add("gw_metal_walkway_deck_8m", sx_ent, cy - 33.0, -144.0, 90.0, emit_clear_box=False)
    for wx in (-28.0, -20.0, -12.0, -4.0):
        sb.add("gw_metal_walkway_deck_8m", cx + wx, cy - 29.0, -144.0, 0.0, emit_clear_box=False)

    # 5. TWIN 9-STAGE ZIG-ZAG INCLINED ORE CONVEYOR SPINES CLIMBING ALL 144 VERTICAL METERS UP EAST WALL!
    #    Each stage climbs +16m Z and +12.0m X (yaw = +-55.15 deg, dy = +-17.23m), landing dead-exact on every bench!
    dy_step = 21.0 * math.sin(math.radians(55.15))  # 17.234m per 16m rise!
    for sign_init in (1.0, -1.0):
        s0 = -sign_init if mirror_conveyors else sign_init
        cur_y = cy + s0 * 16.0
        for k in range(9):
            xk = cx + 36.0 + 12.0 * k
            zk = -144.0 + 16.0 * k
            if k < 4:
                dir_y = s0
            elif k < 8:
                dir_y = -s0
            else:
                dir_y = s0
            yaw_c = 55.15 * dir_y
            sb.add("mp_ore_conveyor_incline_32m", xk, cur_y, zk, yaw_c, emit_clear_box=False)
            next_y = cur_y + dir_y * dy_step
            # Mid-pit switchback conveyor transfer station & hopper on Tier 5 (Z = -80m) & Tier 1 (Z = -16m)!
            if k == 3:
                sb.add("gw_concrete_terrace_pad_12m", xk + 13.0, next_y, zk + 16.0 - 0.05, 0.0, emit_clear_box=False)
                sb.add("rf3_ore_hopper_silo_24m", xk + 15.0, next_y, zk + 16.0, 0.0, scale=0.48, emit_clear_box=False)
            elif k == 7:
                sb.add("gw_concrete_terrace_pad_12m", xk + 13.0, next_y, zk + 16.0 - 0.05, 0.0, emit_clear_box=False)
            cur_y = next_y

    # 6. 100% CONTINUOUS BFS WALK-NET FROM RIM (Z=0) ALL THE WAY DOWN ALL 9 TIERS TO -144m BORE FLOOR!
    descent_pts: list[tuple[float, float, float]] = [(sx_ent, cy - 146.0, 0.0)]
    for zt, wr, _cr, _offs in tiers:
        yr = cy - wr
        descent_pts.extend([
            (sx_ent,  yr - 2.0,  zt),
            (sx_ent,  yr + 8.0,  zt),
            (sx_east, yr + 8.0,  zt - 4.0),
            (sx_ent,  yr + 5.2,  zt - 8.0),
            (sx_east, yr + 8.0,  zt - 12.0),
            (sx_ent,  yr + 10.0, zt - 16.0),
        ])
    descent_pts.extend([
        (sx_ent, cy - 29.0, -144.0),
        (cx,     cy - 29.0, -144.0),
        (cx,     cy - 24.0, -144.0),
        (cx,     cy - 12.5, -144.0),
    ])
    sb.add_walk("pit_abyssal_descent_0_to_neg144m", descent_pts)
    # Walkable Tier-2 Vertigo Observation Catwalk Gallery (Z = -32m, connected flush to Tower 2 West portal!)
    sb.add_walk("pit_tier2_vertigo_catwalk_gallery", [
        (sx_ent, cy - 114.8, -32.0),
        (tx_s - 7.0, cy - 114.8, -32.0),
        (tx_s - 31.0, cy - 114.8, -32.0),
        (tx_s - 55.0, cy - 114.8, -32.0),
        (tx_s - 72.0, cy - 114.8, -32.0),
    ])

    # Deep pit practical illumination (160m plasma shaft + warm work-lamps down all 9 tiers!)
    for pz, lumens in ((-140.0, 520000.0), (-112.0, 360000.0), (-80.0, 300000.0), (-48.0, 260000.0), (-20.0, 220000.0)):
        sb.add_light((cx, cy, pz), (0.14, 0.88, 1.00), lumens, 88.0, kind="plasma_bore")
    for ti in (0, 2, 4, 6, 8):
        zt, wr, _, _ = tiers[ti]
        sb.add_light((sx_ent, cy - wr + 6.0, zt - 6.0), (1.00, 0.72, 0.30), 170000.0, 44.0, kind="scaffolding_lamp")
        sb.add_light((cx + wr - 10.0, cy + (34.0 if ti % 4 == 0 else -34.0), zt - 8.0), (1.00, 0.74, 0.34), 190000.0, 52.0, kind="conveyor_lamp")

    return (sx_ent, cy - 146.0, 0.0)


# ===========================================================================
# TIER 3 — MEDIUM REGIONAL HUBS (arden_loc_31 .. arden_loc_42, 380–680 m!)
# ===========================================================================

# ---------------------------------------------------------------------------
# 3A. MEDIUM REGIONAL TOWNS (31 Vaelen Cross, 32 Timberline Cross, 33 Amberfield)
# ---------------------------------------------------------------------------
def build_medium_regional_town(reg: RegistryIndex, spec: dict[str, Any]) -> HeroSiteBuilder:
    """Sites 31-33: 410-480 m Medium Regional Starport Towns (concord_civic, timber, heavy)."""
    sb = HeroSiteBuilder(reg, spec)
    idx = spec["index"]
    intr = "native_temperate_interior"
    tz = 3.6
    is_timber = (sb.visual_theme == "frontier_timber_concrete")
    is_heavy = (sb.visual_theme == "heavy_steel_concrete")
    core_style = "industrial" if is_heavy else "civic"

    # Main Pedestrian Concourse Spine (Y = 0, X = -112..+80)
    for ix in (-112.0, -80.0, 0.0, 80.0):
        sb.add_junction(ix, 0.0, 0.0, style=core_style)
    sb.add_road_strip_x(0.0, [-96.0, -64.0, -48.0, -32.0, -16.0, 16.0, 32.0, 48.0, 64.0], style=core_style)

    apron_style = "industrial" if (is_heavy or is_timber) else "civic"
    for iy in (-80.0, 80.0):
        sb.add_junction(-112.0, iy, 0.0, style=apron_style)
        sb.add_road_strip_x(iy, [-128.0], style=apron_style)
    sb.add_road_strip_y(-112.0, [-64.0, -48.0, -32.0, -16.0, 16.0, 32.0, 48.0, 64.0], style=apron_style)
    sb.add("gw_concrete_terrace_pad_24m", -126.0, 0.0, 0.0, 0.0)

    if is_timber:
        sb.add_road_strip_y(0.0, [-74.0, -64.0, -54.0, -42.0, -30.0, -18.0, 18.0, 30.0, 42.0, 54.0, 66.0, 77.0], style="boardwalk")
        sb.add_road_strip_y(-80.0, [-74.0, -64.0, -54.0, -42.0, -30.0, -18.0, 18.0, 30.0, 42.0, 54.0, 66.0], style="boardwalk")
        sb.add_road_strip_y(80.0, [-42.0, -30.0, -18.0, 18.0, 30.0, 42.0], style="boardwalk")
        sb.add_road_strip_x(-76.0, [-96.0], style="footpath")
        sb.add_road_strip_x(76.0, [-96.0], style="footpath")
    else:
        sb.add_road_strip_y(0.0, [-64.0, -48.0, -32.0, -16.0, 16.0, 32.0, 48.0, 64.0], style=core_style)
        sb.add_road_strip_y(-80.0, [-64.0, -48.0, -32.0, -16.0, 16.0, 32.0, 48.0, 64.0], style=core_style)
        sb.add_road_strip_y(80.0, [-48.0, -32.0, -16.0, 16.0, 32.0, 48.0], style=core_style)
        sb.add_junction(-80.0, -80.0, 0.0, style=core_style)
        sb.add_junction(-80.0, 80.0, 0.0, style=core_style)
        sb.add_road_strip_x(-80.0, [-96.0], style=core_style)
        sb.add_road_strip_x(80.0, [-96.0], style=core_style)
        if idx != 33:
            sb.add("gw_frontier_boardwalk_12m", 0.0, 77.0, 0.0, 90.0)

    # West Starport (4 pads)
    sb.add("st2_unified_twin_starport_apron_64m", -148.0, 0.0, 0.0, 90.0)
    sb.add_pad("PAD ALPHA", (-148.0, -17.0, 0.45), (-1.0, 0.0, 0.0), 26.0, 220.0, "South twin-apron berth")
    sb.add_pad("PAD BETA", (-148.0, 17.0, 0.45), (-1.0, 0.0, 0.0), 26.0, 220.0, "North twin-apron berth")
    sb.add("rf3_cargo_pad_apron_36m", -144.0, -76.0, 0.0, 90.0)
    sb.add_pad("PAD FREIGHT SOUTH", (-144.0, -76.0, 0.0), (-1.0, 0.0, 0.0), 30.0, 220.0, "South commercial freighter pad")
    sb.add("rf3_cargo_pad_apron_36m", -144.0, 76.0, 0.0, 90.0)
    sb.add_pad("PAD FREIGHT NORTH", (-144.0, 76.0, 0.0), (-1.0, 0.0, 0.0), 30.0, 220.0, "North commercial freighter pad")

    sb.add("gw_concrete_terrace_pad_24m", -134.0, -44.0, 0.0, 0.0)
    sb.add("gw_concrete_terrace_pad_24m", -134.0, 44.0, 0.0, 0.0)
    sb.add("st2_control_tower_monolith_36m", -132.0, 44.0, 0.0, -90.0)
    sb.add("ard_field_supply_depot_16m", -134.0, -44.0, 0.0, 0.0)
    sb.add("cg1_iso_freight_pod_cluster_16m", -124.0, -56.0, 0.0, 90.0)
    sb.add("st2_perimeter_gatehouse_24m", -96.0, 0.0, 0.0, 90.0)
    for gy in (-16.0, 16.0):
        sb.add("gw_plaza_courtyard_tile_16m", -96.0, gy, 0.0, 0.0)
    sb.add("gw_metal_walkway_deck_8m", -124.0, -16.0, 0.0, 0.0)
    sb.add("gw_metal_walkway_deck_8m", -124.0, 16.0, 0.0, 0.0)
    for fy in (-64.0, -52.0, -40.0, -28.0, 28.0, 40.0, 52.0, 64.0):
        sb.add("gw_perimeter_security_fence_12m", -96.0, fy, 0.0, 270.0)

    # Central Official Civic Core & 4 Taller Focal Buildings
    if is_timber:
        for px in (-48.96, -31.04, -13.12):
            for py in (13.12, 31.04):
                sb.add("gw_plaza_courtyard_tile_16m", px, py, 0.0, 0.0, scale=1.12)
        sb.add("gw_concrete_terrace_pad_24m", -24.0, 56.0, 0.0, 0.0)
        sb.add("gw_concrete_terrace_pad_24m", -56.0, 56.0, 0.0, 0.0)
        sb.add("gw_frontier_boardwalk_12m", -62.0, 24.0, 0.0, 90.0)
        sb.add("gw_frontier_boardwalk_12m", -62.0, 36.0, 0.0, 90.0)
    else:
        for px in (-66.88, -48.96, -31.04, -13.12):
            for py in (13.12, 31.04, 48.96, 66.88):
                sb.add("gw_plaza_courtyard_tile_16m", px, py, 0.0, 0.0, scale=1.12)
    sb.add("st2_civic_plaza_monument_16m", -40.0, 31.0, 0.0, 0.0)
    if is_heavy:
        sb.add("mac_crown_foundry_stacks_24m", -24.0, 60.0, 0.0, 180.0, scale=0.96)
    elif is_timber:
        sb.add("st2_trade_guildhall_32m", -24.0, 60.0, 0.0, 180.0, scale=0.80)
    else:
        sb.add("mac_crown_terraced_observatory_20m", -24.0, 60.0, 0.0, 180.0)
    if is_timber:
        sb.add("ard_botanical_conservatory_dome_18m", -56.0, 58.0, 0.0, 180.0)
        sb.add("ard_crew_habitat_terrace_18m", -64.0, 36.0, 0.0, 90.0)
        sb.add("ard_field_supply_depot_16m", -62.0, 16.5, 0.0, 0.0)
        sb.add("st2_arcade_townhouse_narrow_12m", -16.0, 17.0, 0.0, 180.0)
        sb.add("ard_crew_habitat_terrace_18m", -15.5, 38.0, 0.0, 270.0)
    else:
        sb.add("st2_arcade_townhouse_wide_20m", -56.0, 62.0, 0.0, 180.0)
        sb.add("st2_arcade_townhouse_narrow_12m", -16.0, 17.0, 0.0, 180.0)
        sb.add("st2_arcade_townhouse_narrow_12m", -15.5, 38.0, 0.0, 270.0)
        sb.add("st2_arcade_townhouse_narrow_12m", -62.0, 17.0, 0.0, 180.0)
        sb.add("st2_arcade_townhouse_narrow_12m", -64.0, 39.0, 0.0, 90.0)

    # SW Market & Navigable Customs Hall
    for px in (-66.88, -48.96, -31.04, -13.12):
        sb.add("gw_plaza_courtyard_tile_16m", px, -12.8, 0.0, 0.0, scale=1.07)
        sb.add("gw_plaza_courtyard_tile_16m", px, -29.92, 0.0, 0.0, scale=1.07)
    if not is_timber:
        for px in (-68.48, -53.76, -39.04, -24.32, -11.40):
            sb.add("gw_plaza_courtyard_tile_16m", px, -68.4, 0.0, 0.0, scale=0.92)
    sb.add("gw_plaza_courtyard_tile_16m", -66.1, -49.5, 0.0, 0.0, scale=1.18)
    sb.add("gw_plaza_courtyard_tile_16m", -13.9, -49.5, 0.0, 0.0, scale=1.18)
    sb.add("st2_customs_trade_hall_interior_32m", -40.0, -50.0, 0.0, 0.0)
    sb.add("mkl_security_scanner_arch", -40.0, -39.5, 0.1, 0.0, pal=intr)
    sb.add("mkl_curved_reception_counter_4m", -40.0, -47.0, 0.1, 180.0, pal=intr)
    sb.add("mkf_cantina_bar_module_4m", -46.0, -55.5, 0.1, 0.0, pal=intr)
    sb.add("mkl_ring_chandelier_4m", -40.0, -50.0, 7.2, 0.0, pal=intr)

    if is_heavy:
        sb.add("cg1_freight_dispatch_tower_38m", -16.0, -21.0, 0.0, 0.0, scale=0.72)
    elif is_timber:
        sb.add("st2_arcade_townhouse_wide_20m", -19.0, -20.5, 0.0, 0.0, scale=1.08)
    else:
        sb.add("mac_crown_split_monolith_24m", -16.5, -20.5, 0.0, 0.0, scale=0.86)
    sb.add("st2_arcade_townhouse_wide_20m", -58.0, -16.5, 0.0, 0.0)

    # NE Medbay + Sky-Atrium
    for px in (13.12, 31.04, 48.96, 66.88):
        sb.add("gw_plaza_courtyard_tile_16m", px, 13.12, 0.0, 0.0, scale=1.12)
        if not is_timber:
            sb.add("gw_plaza_courtyard_tile_16m", px, 31.04, 0.0, 0.0, scale=1.12)
            sb.add("gw_plaza_courtyard_tile_16m", px, 66.0, 0.0, 0.0, scale=1.18)
    sb.add("gw_concrete_terrace_pad_24m", 40.0, 48.0, 0.0, 0.0)
    sb.add("ard_cantilever_biolab_interior_24m", 40.0, 48.0, 0.0, 180.0)
    sb.add("mkl_medbay_scanner_bed", 35.0, 48.0, 0.1, 0.0, pal=intr)
    sb.add("mkl_medbay_scanner_bed", 45.0, 48.0, 0.1, 0.0, pal=intr)
    if is_heavy:
        sb.add("mac_crown_split_monolith_24m", 17.0, 21.0, 0.0, 180.0, scale=0.90)
    elif is_timber:
        sb.add("ard_cantilever_research_pavilion_32m", 24.0, 19.5, 0.0, 180.0, scale=0.90)
    else:
        sb.add("mac_carved_sky_atrium_20m", 17.5, 21.0, 0.0, 180.0, scale=0.96)
    sb.add("st2_arcade_townhouse_wide_20m", 60.0, 22.0, 0.0, 270.0)

    # SE Commercial & Back-Alley Warehouse Edge
    for px in (13.12, 31.04, 48.96, 66.88):
        sb.add("gw_plaza_courtyard_tile_16m", px, -13.12, 0.0, 0.0, scale=1.12)
        if not is_timber:
            sb.add("gw_plaza_courtyard_tile_16m", px, -31.04, 0.0, 0.0, scale=1.12)
            sb.add("gw_plaza_courtyard_tile_16m", px, -48.96, 0.0, 0.0, scale=1.12)
            sb.add("gw_plaza_courtyard_tile_16m", px, -66.88, 0.0, 0.0, scale=1.12)
    sb.add("st2_cargo_customs_warehouse_28m", 40.0, -58.0, 0.0, 0.0)
    if is_heavy:
        sb.add("mac_crown_foundry_stacks_24m", 58.0, -21.0, 0.0, 270.0, scale=0.92)
    elif is_timber:
        sb.add("st2_trade_guildhall_32m", 56.0, -22.0, 0.0, 270.0, scale=0.76)
    else:
        sb.add("mac_crown_swept_sail_28m", 58.0, -21.0, 0.0, 270.0, scale=0.88)
    sb.add("st2_arcade_townhouse_wide_20m", 21.0, -17.0, 0.0, 0.0)
    sb.add("st2_street_skybridge_arcade_16m", -36.0, 0.0, 0.0, 90.0)
    sb.add("st2_street_skybridge_arcade_16m", 36.0, 0.0, 0.0, 90.0)

    # Seedier South Back-Alley & North Pine-Woven Fringe
    sb.add_road_strip_x(-80.0, [-68.0, -56.0, -44.0, -32.0, -20.0, -8.0, 4.0, 16.0, 28.0, 40.0], style="boardwalk")
    for tx in (-44.0, -20.0, 4.0, 32.0):
        sb.add("gw_concrete_terrace_pad_24m", tx, -108.0, 0.0, 0.0)
    sb.add("st2_cargo_customs_warehouse_28m", -42.0, -106.0, 0.0, 0.0)
    sb.add("ard_field_supply_depot_16m", 42.0, -102.0, 0.0, 278.0)
    sb.add("rf3_container_stack_block_16m", -14.0, -110.0, 0.0, 6.0)
    sb.add("rf3_container_stack_block_16m", 14.0, -112.0, 0.0, 86.0)
    cargo_amb = None
    if idx == 33:
        for tx in (-42.0, 42.0):
            sb.add("gw_concrete_terrace_pad_24m", tx, 114.0, 0.0, 0.0)
        sb.add("cg1_automated_container_vault_44m", -42.0, 116.0, 0.0, 0.0)
        cargo_amb = oic.compose_outpost_interior("shell_cargo_port_hub", origin=(-42.0, 116.0, 0.0), yaw_deg=0.0, variant_seed=idx)
        assert cargo_amb["validation"]["passed"], f"Amberfield cargo port interior failed: {cargo_amb['validation']}"
        oic.emit_site_v2_records(sb, cargo_amb, pal=intr, tag="amberfield_cargo_port", emit_clear_box=False)
        sb.add("cg1_automated_container_vault_44m", 42.0, 116.0, 0.0, 0.0)
        for vx in (-72.0, -24.0, 24.0, 72.0):
            sb.add("cg1_intermodal_magrail_viaduct_48m", vx, 148.0, 0.0, 0.0)
    else:
        sb.add("gw_culvert_footbridge_12m", 0.0, 88.0, 0.0, 90.0)
        sb.add("gw_concrete_terrace_pad_24m", -62.0, 108.0, 0.0, 8.0)
        sb.add("gw_concrete_terrace_pad_24m", 32.0, 114.0, 0.0, 5.0)
        sb.add("ard_crew_habitat_terrace_18m", -62.0, 108.0, 0.0, 188.0)
        sb.add("st2_arcade_townhouse_wide_20m", 32.0, 114.0, 0.0, 185.0)

    # Stepped East Civic Guildhall Terrace (Z = +3.6m)
    for wy in (-80.0, -64.0, -48.0, -16.0, 16.0, 48.0, 64.0, 80.0):
        sb.add("gw_retaining_embankment_wall_16m", 104.0, wy, tz, 270.0)
    sb.add("gw_concrete_grand_stairs_8m", 96.0, -34.0, tz - 4.0, 0.0)
    sb.add("gw_concrete_grand_stairs_8m", 96.0, 34.0, tz - 4.0, 0.0)
    sb.add("gw_access_ramp_12m", 96.0, 0.0, 0.0, 0.0)
    for py in (-24.0, -8.0, 8.0, 24.0):
        sb.add("gw_plaza_courtyard_tile_16m", 118.0, py, tz, 0.0)
    for ty in (-72.0, -48.0, -24.0, 0.0, 24.0, 48.0, 72.0):
        sb.add("gw_concrete_terrace_pad_24m", 144.0, ty, tz, 0.0)
        if abs(ty) <= 48.0:
            sb.add("gw_concrete_terrace_pad_24m", 168.0, ty, tz, 0.0)
    sb.add("st2_trade_guildhall_32m", 152.0, 0.0, tz, -90.0)
    sb.add("st2_arcade_townhouse_wide_20m", 146.0, -44.0, tz, -90.0)
    sb.add("st2_arcade_townhouse_wide_20m", 146.0, 44.0, tz, -90.0)
    sb.add("gw_concrete_terrace_pad_12m", 216.0, 106.0, tz, 14.0)
    sb.add("ard_atmo_sensor_spire_34m", 218.0, 108.0, tz, 0.0)
    sb.add("gw_frontier_boardwalk_12m", 196.0, 96.0, tz, 24.0)

    # Walk-Net, NPCs, Lights
    sb.add_walk("starport_main_boulevard", [
        (-148.0, -17.0, 0.45), (-124.0, -16.0, 0.0), (-112.0, 0.0, 0.0),
        (-96.0, 0.0, 0.0), (-80.0, 0.0, 0.0), (0.0, 0.0, 0.0), (80.0, 0.0, 0.0),
        (96.0, 0.0, 1.8), (118.0, 0.0, tz), (130.0, 0.0, tz),
    ])
    sb.add_walk("pad_beta_link", [(-148.0, 17.0, 0.45), (-124.0, 16.0, 0.0), (-112.0, 0.0, 0.0)])
    sb.add_walk("freight_pads_link", [
        (-144.0, -76.0, 0.0), (-112.0, -76.0, 0.0), (-80.0, -80.0, 0.0),
        (-80.0, 0.0, 0.0), (-80.0, 80.0, 0.0), (-112.0, 76.0, 0.0), (-144.0, 76.0, 0.0),
    ])
    dt_pts: list[tuple[float, float, float]] = [
        (0.0, 0.0, 0.0), (-40.0, 0.0, 0.0), (-40.0, -48.0, 0.1),
        (-40.0, 0.0, 0.0), (40.0, 0.0, 0.0), (40.0, 46.0, 0.1),
    ]
    if cargo_amb is not None:
        dt_pts.extend([(-40.0, 0.0, 0.0), (-42.0, 80.0, 0.0), tuple(cargo_amb["pad_spawn"])])
    sb.add_walk("downtown_interiors", dt_pts)

    for role, pt, fac, note in (
        ("dock_master", (-118.0, -8.0, 0.0), (-1, 0, 0), "Starport apron traffic master"),
        ("mechanic", (-122.0, 24.0, 0.0), (0, 1, 0), "Apron flight line tech"),
        ("guard", (-96.0, -5.0, 0.0), (-1, 0, 0), "Main gatehouse guard"),
        ("guard", (-96.0, 5.0, 0.0), (-1, 0, 0), "Main gatehouse guard"),
        ("trader", (-40.0, -48.2, 0.1), (0, 1, 0), "Customs Hall clerk"),
        ("bartender", (-46.0, -56.8, 0.1), (0, 1, 0), "Trade Hall lounge barkeep"),
        ("worker", (38.0, 46.0, 0.1), (0, -1, 0), "Town clinic medic"),
        ("leader", (130.0, 0.0, tz), (-1, 0, 0), "Town Guild steward"),
        ("trader", (-34.0, 18.0, 0.0), (0, -1, 0), "Civic Plaza vendor"),
        ("worker", (0.0, -104.0, 0.0), (0, 1, 0), "Warehouse freight loader"),
    ):
        sb.add_npc(role, pt, fac, "stand", note)

    sb.add_player_spot("arrivals", (-108.0, 0.0, 0.1), (1.0, 0.0, 0.0), "Approaching town gatehouse")
    sb.add_player_spot("interior_core", (-40.0, -43.0, 0.1), (0.0, -1.0, 0.0), "Inside Customs & Trade Hall")
    for lx, ly, lz in ((-148.0, 0.0, 12.0), (-40.0, 32.0, 12.0), (0.0, 0.0, 12.0), (124.0, 0.0, tz + 12.0)):
        sb.add_light((lx, ly, lz), (1.0, 0.90, 0.74), 190000.0, 52.0)
    return sb


# ---------------------------------------------------------------------------
# 3B. MEDIUM SHERMAN-SCALE MILITARY CITADELS (34 Aegis Skybase, 35 Ironcrest, 36 Northwatch)
# ---------------------------------------------------------------------------
def build_medium_mil_citadel(reg: RegistryIndex, spec: dict[str, Any]) -> HeroSiteBuilder:
    """Sites 34-36: 500-560 m Medium Sherman-Scale Military Skybase Citadels (4 pads).

    Modeled after the high-concept Sherman military skybase: central unified double-wide
    carrier arm + flanking cantilevered tactical wing decks + 4 armored hangars + monumental
    stepped multi-tier concrete bastion wall + central Command Spire & flanking towers + skybeams!
    """
    sb = HeroSiteBuilder(reg, spec)
    idx = spec["index"]
    intr = "native_temperate_interior"
    tz1, tz2 = 3.6, 7.2

    # 1. Central Unified Double-Wide Carrier Arm (X=-32..-180m) + Twin Flanking Dropship Wing Decks!
    sb.add("m45_double_wide_carrier_arm_144m", -32.0, 0.0, 0.08, -90.0, scale=1.02)
    for px in (-72.0, -114.0, -156.0):
        sb.add("mc3_viaduct_pier_60m", px, -15.5, -1.5, 0.0)
        sb.add("mc3_viaduct_pier_60m", px, 15.5, -1.5, 0.0)
    sb.add_pad("SKYBASE CARRIER ALPHA", (-95.0, 10.4, 0.10), (-1.0, 0.0, 0.0), 28.0, 260.0, "Port carrier flight berth")
    sb.add_pad("SKYBASE CARRIER BRAVO", (-126.0, -10.4, 0.10), (-1.0, 0.0, 0.0), 28.0, 260.0, "Starboard carrier flight berth")

    # Flanking Cantilevered Tactical Dropship Wing Piers (Sherman triple-deck silhouette!)
    for sy, pname in ((-108.0, "WING DECK SOUTH"), (108.0, "WING DECK NORTH")):
        for dx in (-52.0, -68.0, -84.0, -100.0):
            sb.add("mc3_cantilever_deck_16m", dx, sy, 0.0, 90.0)
        sb.add("mc3_cantilever_nose_16m", -116.0, sy, 0.0, 90.0)
        for px in (-68.0, -104.0):
            sb.add("mc3_viaduct_pier_60m", px, sy, -1.5, 0.0, scale=0.88)
        sb.add("mc3_capital_pad_24m", -94.0, sy, 0.0, 0.0, scale=1.18)
        sb.add_pad(pname, (-94.0, sy, 0.05), (-1.0, 0.0, 0.0), 28.0, 260.0, f"{pname} tactical flight arm")
        sb.add("mc3_blast_deflector_16m", -56.0, sy, 0.0, -90.0)

    # 2. Continuous Armored Flight-Line Apron + 4 Armored Hangars!
    for tx in (-20.0, 4.0, 28.0, 52.0, 76.0, 100.0):
        for ty in (-112.0, -88.0, -64.0, -40.0, -16.0, 16.0, 40.0, 64.0, 88.0, 112.0):
            sb.add("gw_concrete_terrace_pad_24m", tx, ty, 0.0, 0.0)
    for wy in (-84.0, -68.0, -52.0, -36.0, 36.0, 52.0, 68.0, 84.0):
        sb.add("gw_retaining_embankment_wall_16m", -34.0, wy, 0.0, 90.0)

    # Central Main Garrison Hangar Monolith (true 1:1 scale=1.0 -> maw dead-aligned at Y=0!) + Crowned Control Tower HQ!
    sb.add("m45_garrison_hangar_monolith", 34.0, 16.0, 0.0, -90.0, scale=1.0)
    mt_x, mt_y, mt_z = oic._xform_pt((-17.5, +9.5, +8.0), (34.0, 16.0, 0.0), -90.0)
    sb.add("m45_garrison_control_tower_32m", mt_x, mt_y, mt_z, -90.0, scale=1.0, emit_clear_box=False)
    gar_med = oic.compose_outpost_interior("shell_garrison_hangar_monolith", origin=(34.0, 16.0, 0.0), yaw_deg=-90.0, variant_seed=idx)
    assert gar_med["validation"]["passed"], f"Medium citadel garrison interior failed: {gar_med['validation']}"
    oic.emit_site_v2_records(sb, gar_med, pal=intr, tag="med_citadel_garrison", emit_clear_box=False)

    sb.add("mc3_angled_hangar_bay_24m", 24.0, -72.0, 0.0, -102.0)
    sb.add("mc3_angled_hangar_bay_24m", 24.0, 72.0, 0.0, -78.0)
    sb.add("mc3_angled_hangar_bay_24m", 24.0, -112.0, 0.0, -90.0)
    sb.add("mc3_angled_hangar_bay_24m", 24.0, 112.0, 0.0, -90.0)

    # Navigable Armory & Tactical Operations Bay inside open Hangar Bay
    sb.add("mc3_int_fleet_holo_table", 30.0, -2.0, 0.1, 0.0, pal=intr)
    sb.add("mkh_rifle_weapon_rack_4m", 22.0, -10.5, 0.1, 0.0, pal=intr)
    sb.add("mkh_eva_suit_locker_bay", 34.0, -10.5, 0.1, 0.0, pal=intr)
    sb.add("mkh_tactical_briefing_wall_4m", 46.0, -2.0, 0.1, -90.0, pal=intr)

    # Grated Industrial Deckway Ring
    for ix in (-24.0, 116.0):
        for iy in (-136.0, 136.0):
            sb.add_junction(ix, iy, 0.0, style="industrial")
    sb.add_road_strip_x(-136.0, [-8.0, 8.0, 24.0, 40.0, 56.0, 72.0, 88.0, 100.0], style="industrial")
    sb.add_road_strip_x(136.0, [-8.0, 8.0, 24.0, 40.0, 56.0, 72.0, 88.0, 100.0], style="industrial")
    sb.add_road_strip_y(116.0, [-120.0, -104.0, -88.0, -72.0, -56.0, -40.0, -24.0, -8.0, 8.0, 24.0, 40.0, 56.0, 72.0, 88.0, 104.0, 120.0], style="industrial")

    # 3. Monumental Stepped Two-Tier Sherman Bastion Fortress & Towering Command Spire Cluster (X = +128..+280m, Z = +3.6 -> +7.2m!)
    for wy in (-128.0, -112.0, -96.0, -80.0, -64.0, -16.0, 16.0, 64.0, 80.0, 96.0, 112.0, 128.0):
        sb.add("gw_retaining_embankment_wall_16m", 132.0, wy, tz1, 270.0)
    sb.add("gw_access_ramp_12m", 124.0, -40.0, 0.0, 0.0)
    sb.add("gw_concrete_grand_stairs_8m", 124.0, 40.0, tz1 - 4.0, 0.0)
    for ty in (-112.0, -88.0, -64.0, -40.0, -16.0, 16.0, 40.0, 64.0, 88.0, 112.0):
        sb.add("gw_concrete_terrace_pad_24m", 156.0, ty, tz1, 0.0)
        sb.add("gw_concrete_terrace_pad_24m", 180.0, ty, tz1, 0.0)

    # Upper Command Citadel Tier (Z = +7.2m) armored by battered arcology fortress walls!
    for wy in (-84.0, -68.0, -52.0, -36.0, 36.0, 52.0, 68.0, 84.0):
        sb.add("gw_retaining_embankment_wall_16m", 196.0, wy, tz2, 270.0)
    sb.add("gw_access_ramp_12m", 188.0, -18.0, tz1, 0.0)
    sb.add("gw_concrete_grand_stairs_8m", 188.0, 18.0, tz2 - 4.0, 0.0)
    for tx in (218.0, 242.0, 266.0):
        for ty in (-72.0, -48.0, -24.0, 0.0, 24.0, 48.0, 72.0):
            sb.add("gw_concrete_terrace_pad_24m", tx, ty, tz2, 0.0)
    for by in (-64.0, -32.0, 32.0, 64.0):
        sb.add("mac_battered_arcology_wall_28m", 204.0, by, tz2, 270.0, scale=0.82)

    # Sherman-style Central Command Spire flanked by twin subordinate towers + armored skybridge!
    sb.add("mc3_control_monolith_48m", 244.0, 0.0, tz2, -90.0, scale=1.08)
    sb.add("mc3_control_monolith_48m", 224.0, -34.0, tz2, -90.0, scale=0.72)
    sb.add("mc3_control_monolith_48m", 224.0, 34.0, tz2, -90.0, scale=0.72)
    sb.add("mc3_armored_skybridge_16m", 224.0, -12.0, tz2 + 22.0, 90.0)
    sb.add("mc3_armored_skybridge_16m", 224.0, 12.0, tz2 + 22.0, 90.0)
    sb.add("m45_outpost_command_bunker", 254.0, -56.0, tz2, -90.0)
    bnk_s = oic.compose_outpost_interior("shell_outpost_command_bunker", origin=(254.0, -56.0, tz2), yaw_deg=-90.0, variant_seed=idx)
    assert bnk_s["validation"]["passed"], f"South command bunker interior failed: {bnk_s['validation']}"
    oic.emit_site_v2_records(sb, bnk_s, pal=intr, tag="med_bunker_s", emit_clear_box=False)

    sb.add("m45_outpost_command_bunker", 254.0, 56.0, tz2, -90.0)
    bnk_n = oic.compose_outpost_interior("shell_outpost_command_bunker", origin=(254.0, 56.0, tz2), yaw_deg=-90.0, variant_seed=idx + 1)
    assert bnk_n["validation"]["passed"], f"North command bunker interior failed: {bnk_n['validation']}"
    oic.emit_site_v2_records(sb, bnk_n, pal=intr, tag="med_bunker_n", emit_clear_box=False)
    for gy in (-96.0, -72.0, 72.0, 96.0):
        sb.add("mc3_garrison_block_16m", 168.0, gy, tz1, -90.0)
    sb.add("mc3_fuel_coolant_farm_16m", 274.0, -44.0, tz2, 0.0)
    sb.add("mc3_fuel_coolant_farm_16m", 274.0, 44.0, tz2, 180.0)
    if idx == 34:
        sb.add("mc3_skybeam_emitter_tower", 214.0, -84.0, tz2, 0.0, scale=0.52)
        sb.add("mc3_skybeam_emitter_tower", 214.0, 84.0, tz2, 0.0, scale=0.52)
    elif idx == 35:
        sb.add("ard_atmo_sensor_spire_34m", 282.0, 0.0, tz2, 0.0, scale=1.25)
    else:
        sb.add("mc3_skybeam_emitter_tower", 284.0, 0.0, tz2, 0.0, scale=0.58)

    # 4. Outer Orbital Railgun Bastions & Security Perimeter
    for rx, ry, ryaw in (
        (-36.0, -176.0, -35.0), (-36.0, 176.0, 35.0),
        (164.0, -172.0, -135.0), (164.0, 172.0, 135.0),
        (288.0, -112.0, -155.0), (288.0, 112.0, 155.0),
    ):
        sb.add("gw_concrete_terrace_pad_12m", rx, ry, 0.0 if rx < 120 else tz1, ryaw)
        sb.add("mc3_orbital_railgun_turret", rx, ry, 0.0 if rx < 120 else tz1, ryaw)
    for fx in (-12.0, 0.0, 12.0, 24.0, 36.0, 48.0, 60.0, 72.0, 84.0, 96.0):
        sb.add("gw_perimeter_security_fence_12m", fx, -150.0, 0.0, 0.0)
        sb.add("gw_perimeter_security_fence_12m", fx, 150.0, 0.0, 180.0)

    # Connected Walk-Net across all 4 pads -> Hangars & Embedded Garrison Interior -> Stepped Bastion -> Command Bunkers!
    sb.add_walk("carrier_to_hangar_and_citadel", [
        (-126.0, -10.4, 0.10), (-110.0, 0.0, 0.10), (-95.0, 10.4, 0.10),
        (-56.0, 0.0, 0.10), (-24.0, 0.0, 0.08), tuple(gar_med["pad_spawn"]), (30.0, 0.0, 0.1),
        (116.0, 0.0, 0.0), (116.0, -40.0, 0.0), (124.0, -40.0, 1.8), (156.0, -40.0, tz1),
        (156.0, -18.0, tz1), (188.0, -18.0, 5.4), (218.0, -18.0, tz2), (232.0, 0.0, tz2),
    ])
    sb.add_walk("citadel_upper_command_bunkers", [
        (232.0, 0.0, tz2), (232.0, -56.0, tz2), tuple(bnk_s["pad_spawn"]),
        (232.0, -56.0, tz2), (232.0, 0.0, tz2), (232.0, 56.0, tz2), tuple(bnk_n["pad_spawn"]),
    ])
    sb.add_walk("wing_decks_to_perimeter", [
        (-94.0, -108.0, 0.05), (-24.0, -108.0, 0.0), (-24.0, -136.0, 0.0),
        (116.0, -136.0, 0.0), (116.0, 0.0, 0.0), (116.0, 136.0, 0.0), (-24.0, 136.0, 0.0),
        (-24.0, 108.0, 0.0), (-94.0, 108.0, 0.05),
    ])

    # Cut down tall flight-obstruction trees across inter-arm grass pockets & angled hangar approaches
    # while keeping 100% living meadow grass + low-profile military apron debris/support gear!
    sb.add_flight_tree_clearing_zone(
        "med_citadel_flight_apron",
        -152.0, -24.0, -124.0, 124.0, 0.05,
        sweep_axis="x", spine_coord=0.0, anchor_pt=(-56.0, 0.0, 0.10),
    )
    for sy in (-1.0, 1.0):
        sb.add("m45_outpost_barricade_16m", -52.0, sy * 56.0, 0.0, 90.0, emit_clear_box=False)
        sb.add("mkh_ordnance_loader_pallet", -64.0, sy * 48.0, 0.0, 0.0, emit_clear_box=False)
        sb.add("mkh_ammo_magazine_crate_bank", -64.0, sy * 54.0, 0.0, 90.0, emit_clear_box=False)
        sb.add("mkf_strapped_cargo_cluster", -82.0, sy * 62.0, 0.0, 18.0 * sy, emit_clear_box=False)
        sb.add("mkf_cable_reel_and_hoses", -78.0, sy * 56.0, 0.0, 0.0, emit_clear_box=False)
        sb.add("mkh_mobile_power_apu_cart", -46.0, sy * 72.0, 0.0, 90.0, emit_clear_box=False)
        sb.add("mkh_deployable_cover_barricade", -98.0, sy * 54.0, 0.0, 0.0, emit_clear_box=False)
        sb.add("mk_deck_strobe_bollard", -124.0, sy * 42.0, 0.0, 0.0, scale=1.0, emit_clear_box=False)

    for role, pt, fac, note in (
        ("dock_master", (-44.0, 14.0, 0.12), (-1, 0, 0), "Central flight deck marshal"),
        ("mechanic", (-48.0, -14.0, 0.12), (0, 1, 0), "Ordnance crew chief"),
        ("guard", (-20.0, -24.0, 0.0), (-1, 0, 0), "Flight line watch"),
        ("guard", (-20.0, 24.0, 0.0), (-1, 0, 0), "Flight line watch"),
        ("leader", (30.0, 0.0, 0.1), (-1, 0, 0), "Wing commander at holo-table"),
        ("leader", (228.0, 0.0, tz2), (-1, 0, 0), "Citadel fleet admiral"),
        ("guard", (156.0, -32.0, tz1), (-1, 0, 0), "Bastion tier sentry"),
        ("guard", (156.0, 32.0, tz1), (-1, 0, 0), "Bastion tier sentry"),
        ("trader", (116.0, -88.0, 0.0), (0, -1, 0), "Armory logistics officer"),
        ("mechanic", (-64.0, -108.0, 0.05), (-1, 0, 0), "South wing deck tech"),
    ):
        sb.add_npc(role, pt, fac, "stand", note)

    sb.add_player_spot("arrivals", (-48.0, 0.0, 0.12), (1.0, 0.0, 0.0), "Carrier runway facing Citadel Bastion")
    sb.add_player_spot("interior_core", (24.0, 0.0, 0.1), (1.0, 0.0, 0.0), "Inside Citadel Hangar Bay")
    for lx, ly, lz, col in (
        (-130.0, 0.0, 14.0, (1.0, 0.80, 0.48)),
        (16.0, 0.0, 12.0, (0.68, 0.90, 1.0)),
        (232.0, 0.0, tz2 + 24.0, (0.76, 0.90, 1.0)),
    ):
        sb.add_light((lx, ly, lz), col, 260000.0, 66.0)
    return sb


# ---------------------------------------------------------------------------
# 3C. MEDIUM RE-ENGINEERED WALKABLE OPEN-PIT MINES (37 Obsidian, 38 Ironspine, 39 Coppervault)
# ---------------------------------------------------------------------------
def build_medium_open_pit_mine(reg: RegistryIndex, spec: dict[str, Any]) -> HeroSiteBuilder:
    """Sites 37-39: 460-540 m Engineered Walkable Open-Pit Mines using `mine_pit_kit`!"""
    sb = HeroSiteBuilder(reg, spec)
    idx = spec["index"]
    intr = "native_temperate_interior"
    tz = 3.6
    four_pads = (spec["pad_count"] >= 4)

    # 1. Engineered 3-Tier Rock-Bolted -48m Open-Pit centered at (cx=-28, cy=0) w/ Walkable Scaffolding!
    pcx, pcy = -28.0, 0.0
    pit_entry = add_engineered_open_pit(sb, pcx, pcy, add_north_descent=False, add_bore_bridge=True, add_twin_conveyors=True)

    # 2. West Rim Cantilevered Quarry Pads & Bore Control Overlook (X = -126..-106m)
    sb.add("mn3_quarry_cantilever_pad_32m", pcx - 86.0, -56.0, 0.0, 90.0)
    sb.add("mn3_quarry_cantilever_pad_32m", pcx - 86.0, 56.0, 0.0, 90.0)
    sb.add_pad("QUARRY PAD SOUTH", (pcx - 86.0, -56.0, 0.05), (1.0, 0.0, 0.0), 26.0, 230.0, "South rim hauler pad")
    sb.add_pad("QUARRY PAD NORTH", (pcx - 86.0, 56.0, 0.05), (1.0, 0.0, 0.0), 26.0, 230.0, "North rim hauler pad")
    sb.add("rf3_cargo_pad_apron_36m", pcx - 144.0, -96.0, 0.0, 90.0)
    sb.add_pad("QUARRY HEAVY BERTH", (pcx - 144.0, -96.0, 0.0), (-1.0, 0.0, 0.0), 30.0, 230.0, "West heavy bulk hauler pad")
    if four_pads:
        sb.add("rf3_cargo_pad_apron_36m", pcx - 144.0, 96.0, 0.0, 90.0)
        sb.add_pad("QUARRY NORTH FREIGHT", (pcx - 144.0, 96.0, 0.0), (-1.0, 0.0, 0.0), 30.0, 230.0, "North heavy hauler pad")

    sb.add("gw_concrete_terrace_pad_24m", pcx - 92.0, 0.0, 0.0, 0.0)
    sb.add("mn3_bore_control_overlook_20m", pcx - 88.0, 0.0, 0.0, 90.0)
    sb.add("mk_int_tactical_console__industrial_heavy", pcx - 88.0, -3.0, 0.2, 90.0, pal=intr)
    sb.add("mk_int_tactical_console__industrial_heavy", pcx - 88.0, 3.0, 0.2, 90.0, pal=intr)

    # Rim Haulage Equipment Deckways framing the engineered 160m pit (at X=-104/+72, Y=+-100)
    for ix in (pcx - 104.0, pcx + 96.0):
        for iy in (-100.0, 100.0):
            sb.add_junction(ix, iy, 0.0, style="industrial")
    sb.add_road_strip_y(pcx - 104.0, [-84.0, -68.0, -52.0, -36.0, -20.0, -4.0, 12.0, 28.0, 44.0, 60.0, 76.0, 84.0], style="industrial")
    sb.add_road_strip_x(-100.0, [pcx - 88.0, pcx - 72.0, pcx - 56.0, pcx - 40.0, pcx - 24.0, pcx - 8.0, pcx + 8.0, pcx + 24.0, pcx + 40.0, pcx + 56.0, pcx + 72.0, pcx + 80.0], style="industrial")
    sb.add_road_strip_x(100.0, [pcx - 88.0, pcx - 72.0, pcx - 56.0, pcx - 40.0, pcx - 24.0, pcx - 8.0, pcx + 8.0, pcx + 24.0, pcx + 40.0, pcx + 56.0, pcx + 72.0, pcx + 80.0], style="industrial")
    sb.add_road_strip_y(pcx + 96.0, [-84.0, -68.0, -52.0, -36.0, 36.0, 52.0, 68.0, 84.0], style="industrial")
    # Clean deckway spur connecting South Rim Deckway straight to Scaffolding Tower 1 top entry!
    sb.add("gw_metal_walkway_deck_8m", pit_entry[0], -92.0, 0.0, 90.0)
    sb.add("gw_metal_walkway_deck_8m", pit_entry[0], -86.0, 0.0, 90.0)

    # 3. East Crusher, Ore Processing & Silo Terrace (receiving twin inclined ore conveyors cleanly!)
    for wy in (-80.0, -64.0, -48.0, 48.0, 64.0, 80.0):
        sb.add("gw_retaining_embankment_wall_16m", pcx + 112.0, wy, tz, 270.0)
    sb.add("gw_access_ramp_12m", pcx + 104.0, -36.0, 0.0, 0.0)
    sb.add("gw_concrete_grand_stairs_8m", pcx + 104.0, 36.0, tz - 4.0, 0.0)
    for tx in (pcx + 132.0, pcx + 156.0, pcx + 180.0, pcx + 204.0):
        for ty in (-72.0, -48.0, -24.0, 0.0, 24.0, 48.0, 72.0):
            sb.add("gw_concrete_terrace_pad_24m", tx, ty, tz, 0.0)

    sb.add("mn3_ore_crusher_monolith_52m", pcx + 146.0, -48.0, tz, -90.0)
    crusher_med = oic.compose_outpost_interior("shell_mine_ore_crusher", origin=(pcx + 146.0, -48.0, tz), yaw_deg=-90.0, variant_seed=idx - 37)
    assert crusher_med["validation"]["passed"], f"Medium mine crusher interior failed: {crusher_med['validation']}"
    oic.emit_site_v2_records(sb, crusher_med, pal=intr, tag="med_mine_crusher", emit_clear_box=False)

    sb.add("mn3_ore_crusher_monolith_52m", pcx + 146.0, 48.0, tz, 90.0)
    sb.add("rf3_ore_conveyor_viaduct_48m", pcx + 148.0, 0.0, tz, 0.0)
    sb.add("mn3_mineral_silo_battery_28m", pcx + 194.0, -24.0, tz, -90.0)
    sb.add("mn3_mineral_silo_battery_28m", pcx + 194.0, 24.0, tz, -90.0)
    sb.add("mn3_ventilation_exhaust_stack_40m", pcx + 196.0, 86.0, tz, 0.0)
    if idx == 38:
        sb.add("rf3_plasma_bore_headframe_56m", pcx + 224.0, -76.0, tz, 0.0)
    elif idx == 39:
        sb.add("ard_atmo_sensor_spire_34m", pcx + 220.0, 76.0, tz, 0.0)
    else:
        sb.add("rf3_ore_hopper_silo_24m", pcx + 224.0, 0.0, tz, 0.0)

    # North Subterranean Mining Complex docked 0.000m flush behind open rear blast portal of `mn3_mine_portal_tunnel_mouth_24m`!
    sb.add("gw_industrial_deckway_16m", pcx - 24.0, 116.0, 0.0, 90.0)
    sb.add("mn3_mine_portal_tunnel_mouth_24m", pcx - 24.0, 130.0, 0.0, 0.0)
    mine_portal_med = oic.compose_outpost_interior("shell_mining_portal_complex", origin=(pcx - 24.0, 130.0, 0.0), yaw_deg=0.0, variant_seed=idx - 37)
    assert mine_portal_med["validation"]["passed"], f"Medium mine portal interior failed: {mine_portal_med['validation']}"
    oic.emit_site_v2_records(sb, mine_portal_med, pal=intr, tag="med_mine_portal", emit_clear_box=True)

    # Connected Walk-Net linking ALL pads -> Rim -> Scaffolding Descent to -48m Bore Floor -> Subsurface Mine Complex -> Crusher Interior!
    sb.add_walk("rim_pads_to_pit_entry", [
        (pcx - 144.0, -96.0, 0.0), (pcx - 104.0, -100.0, 0.0),
        (pcx - 104.0, -56.0, 0.0), (pcx - 86.0, -56.0, 0.05), (pcx - 104.0, -56.0, 0.0),
        (pcx - 104.0, 0.0, 0.0), (pcx - 88.0, 0.0, 0.2), (pcx - 104.0, 0.0, 0.0),
        (pcx - 104.0, 56.0, 0.0), (pcx - 86.0, 56.0, 0.05), (pcx - 104.0, 56.0, 0.0),
        (pcx - 104.0, 100.0, 0.0), (pcx - 24.0, 100.0, 0.0), tuple(mine_portal_med["pad_spawn"]),
    ])
    if four_pads:
        sb.add_walk("north_heavy_berth_link", [(pcx - 144.0, 96.0, 0.0), (pcx - 104.0, 100.0, 0.0)])
    sb.add_walk("south_rim_to_scaffolding_and_crushers", [
        (pcx - 104.0, -100.0, 0.0), (pit_entry[0], -100.0, 0.0), (pit_entry[0], pit_entry[1], 0.0),
        (pit_entry[0], -100.0, 0.0), (pcx + 96.0, -100.0, 0.0), (pcx + 96.0, -36.0, 0.0),
        (pcx + 104.0, -36.0, 1.8), (pcx + 124.0, -36.0, tz), (pcx + 124.0, -48.0, tz), tuple(crusher_med["pad_spawn"]),
        (pcx + 124.0, -48.0, tz), (pcx + 124.0, -36.0, tz), (pcx + 124.0, 36.0, tz),
        (pcx + 104.0, 36.0, 1.8), (pcx + 96.0, 36.0, 0.0), (pcx + 96.0, 100.0, 0.0), (pcx - 24.0, 100.0, 0.0),
    ])

    for role, pt, fac, note in (
        ("dock_master", (pcx - 98.0, -56.0, 0.0), (1, 0, 0), "Quarry pad marshal"),
        ("leader", (pcx - 88.0, 0.0, 0.2), (1, 0, 0), "Quarry operations foreman"),
        ("worker", (pit_entry[0], pit_entry[1] + 2.0, 0.0), (0, 1, 0), "Scaffolding descent safety lead"),
        ("worker", (pcx - 14.0, -56.0, -20.0), (0, 1, 0), "Mid-pit scaffolding rig hand"),
        ("mechanic", (pcx, -14.0, -48.0), (0, 1, 0), "Pit-floor plasma bore tech"),
        ("worker", (pcx + 12.0, -16.0, -48.0), (1, 0, 0), "Bottom rock-crusher operator"),
        ("worker", (pcx - 24.0, 148.0, 0.1), (0, 1, 0), "Subterranean bore driller"),
        ("mechanic", (pcx + 126.0, -32.0, tz), (1, 0, 0), "Crusher monolith mechanic"),
        ("guard", (pcx - 104.0, -96.0, 0.0), (0, -1, 0), "West rim haulage guard"),
    ):
        sb.add_npc(role, pt, fac, "stand", note)

    sb.add_player_spot("arrivals", (pcx - 96.0, 0.0, 0.1), (1.0, 0.0, 0.0), "West rim overlooking engineered -48m pit")
    sb.add_player_spot("scaffolding_mid", (pcx - 12.7, -56.0, -19.9), (0.5, 0.85, -0.2), "Mid-pit switchback scaffolding descent")
    sb.add_player_spot("pit_floor", (pcx, -16.0, -47.9), (0.0, 1.0, 0.0), "Standing on -48m bore floor chamber")
    return sb


# ---------------------------------------------------------------------------
# 3D. MEDIUM COASTAL REFINERIES & INTERMODAL TERMINALS (40 Tideforge, 41 Meridian South, 42 Cascade)
# ---------------------------------------------------------------------------
def build_medium_coastal_refinery(reg: RegistryIndex, spec: dict[str, Any]) -> HeroSiteBuilder:
    """Sites 40-42: 460-540 m Medium Coastal Refineries & Intermodal Cargo Terminals (4 pads)."""
    sb = HeroSiteBuilder(reg, spec)
    idx = spec["index"]
    is_coastal = (spec["biome_target"] == "coast")
    intr = "native_temperate_interior"
    tz = 3.6

    if is_coastal:
        sb.add("cg1_unified_heavy_cargo_deck_76m", -156.0, -76.0, 0.0, 90.0)
        sb.add_pad("QUAY TANKER 01", (-156.0, -95.0, 0.6), (-1.0, 0.0, 0.0), 30.0, 240.0, "South coastal tanker berth 1")
        sb.add_pad("QUAY TANKER 02", (-156.0, -57.0, 0.6), (-1.0, 0.0, 0.0), 30.0, 240.0, "South coastal tanker berth 2")
        sb.add("cg1_unified_heavy_cargo_deck_76m", -156.0, 76.0, 0.0, 90.0)
        sb.add_pad("QUAY CARGO 03", (-156.0, 57.0, 0.6), (-1.0, 0.0, 0.0), 30.0, 240.0, "North coastal cargo berth 3")
        sb.add_pad("QUAY CARGO 04", (-156.0, 95.0, 0.6), (-1.0, 0.0, 0.0), 30.0, 240.0, "North coastal cargo berth 4")
        for cy in (-96.0, -56.0, 56.0, 96.0):
            sb.add("cg1_cantilever_port_crane_48m", -124.0, cy, 0.0, -90.0)
        for wy in range(-136, 137, 16):
            sb.add("gw_retaining_embankment_wall_16m", -132.0, float(wy), 0.0, 270.0)
        for ty in range(-120, 121, 24):
            sb.add("gw_concrete_terrace_pad_24m", -114.0, float(ty), 0.0, 0.0)
        for ry in (-80.0, 0.0, 80.0):
            sb.add("gw_industrial_deckway_16m", -96.0, ry, 0.0, 0.0)
    else:
        for py, pname in ((-108.0, "TANKER PAD 01"), (-36.0, "TANKER PAD 02"), (36.0, "TANKER PAD 03"), (108.0, "TANKER PAD 04")):
            sb.add("rf3_cargo_pad_apron_36m", -144.0, py, 0.0, 90.0)
            sb.add_pad(pname, (-144.0, py, 0.5), (-1.0, 0.0, 0.0), 30.0, 240.0, f"{pname} heavy freight berth")

    for ix in (-80.0, 0.0, 80.0):
        for iy in (-80.0, 0.0, 80.0):
            sb.add_junction(ix, iy, 0.0, style="industrial")
    for rx in (-80.0, 0.0, 80.0):
        sb.add_road_strip_y(rx, [-64.0, -48.0, -32.0, -16.0, 16.0, 32.0, 48.0, 64.0], style="industrial")
    for ry in (-80.0, 0.0, 80.0):
        sb.add_road_strip_x(ry, [-64.0, -48.0, -32.0, -16.0, 16.0, 32.0, 48.0, 64.0], style="industrial")

    for tx in (-52.0, -28.0, 28.0, 52.0):
        for ty in (-116.0, -52.0, -28.0, 28.0, 52.0, 116.0):
            sb.add("gw_concrete_terrace_pad_24m", tx, ty, 0.0, 0.0)
    for tx in (28.0, 52.0):
        sb.add("gw_concrete_terrace_pad_24m", tx, 0.0, 0.0, 0.0)

    sb.add("cg1_customs_inspection_arch_28m", -64.0, 0.0, 0.0, 90.0)
    sb.add("cg1_freight_dispatch_tower_38m", -100.0, 0.0, 0.0, -90.0)
    sb.add("cg1_sorting_warehouse_interior_44m", -40.0, 40.0, 0.0, 90.0)
    sb.add("rf3_refinery_control_bridge_20m", -40.0, -40.0, 0.0, 0.0)
    sb.add("mk_int_tactical_console__industrial_heavy", -40.0, -41.5, 0.2, 0.0, pal=intr)
    sb.add("cg1_automated_container_vault_44m", -40.0, -118.0, 0.0, 180.0)
    cargo_ref_s = oic.compose_outpost_interior("shell_cargo_port_hub", origin=(-40.0, -118.0, 0.0), yaw_deg=180.0, variant_seed=idx - 40)
    assert cargo_ref_s["validation"]["passed"], f"Coastal refinery south cargo port failed: {cargo_ref_s['validation']}"
    oic.emit_site_v2_records(sb, cargo_ref_s, pal=intr, tag="med_refinery_cargo_s", emit_clear_box=False)

    sb.add("cg1_automated_container_vault_44m", -40.0, 118.0, 0.0, 0.0)
    cargo_ref_n = oic.compose_outpost_interior("shell_cargo_port_hub", origin=(-40.0, 118.0, 0.0), yaw_deg=0.0, variant_seed=idx - 40 + 1)
    assert cargo_ref_n["validation"]["passed"], f"Coastal refinery north cargo port failed: {cargo_ref_n['validation']}"
    oic.emit_site_v2_records(sb, cargo_ref_n, pal=intr, tag="med_refinery_cargo_n", emit_clear_box=False)
    sb.add("rf3_straddle_gantry_crane_42m", 40.0, 0.0, 0.0, 90.0)
    sb.add("rf3_container_stack_block_16m", 40.0, -18.0, 0.0, 0.0)
    sb.add("rf3_container_stack_block_16m", 40.0, 18.0, 0.0, 90.0)
    # Dress the adjacent concrete yard bays (X=28..52, Y=+-40..54) so refinery aprons read lived-in & working!
    sb.add("cg1_iso_freight_pod_cluster_16m", 38.0, -48.0, 0.0, 0.0)
    sb.add("rf2_fuel_transfer_skid_8m", 54.0, -48.0, 0.0, 90.0)
    sb.add("mk_cryo_sphere_cluster", 32.0, 48.0, 0.0, 0.0, scale=2.2)
    sb.add("cg1_iso_freight_pod_cluster_16m", 50.0, 48.0, 0.0, 90.0)
    sb.add("mkf_cable_reel_and_hoses", 26.0, -34.0, 0.0, 0.0, emit_clear_box=False)
    sb.add("mkf_strapped_cargo_cluster", 26.0, 34.0, 0.0, 22.0, emit_clear_box=False)
    sb.add("mk_pipe_bundle_4m__industrial_heavy", 62.0, -36.0, 0.65, 90.0, scale=1.6, emit_clear_box=False)
    sb.add("mk_pipe_bundle_4m__industrial_heavy", 62.0, 36.0, 0.65, 90.0, scale=1.6, emit_clear_box=False)

    # Upper Refinery Bench (Z = +3.6m)
    for wy in (-112.0, -96.0, -80.0, -64.0, -48.0, -16.0, 16.0, 48.0, 64.0, 80.0, 96.0, 112.0):
        sb.add("gw_retaining_embankment_wall_16m", 104.0, wy, tz, 270.0)
    sb.add("gw_access_ramp_12m", 96.0, -32.0, 0.0, 0.0)
    sb.add("gw_concrete_grand_stairs_8m", 96.0, 32.0, tz - 4.0, 0.0)
    sb.add("gw_access_ramp_12m", 96.0, 0.0, 0.0, 0.0)
    for tx in (128.0, 152.0, 176.0, 200.0):
        for ty in (-120.0, -96.0, -72.0, -48.0, -24.0, 0.0, 24.0, 48.0, 72.0, 96.0):
            sb.add("gw_concrete_terrace_pad_24m", tx, ty, tz, 0.0)

    sb.add("rf3_cracker_monolith_150m", 174.0, -42.0, tz, -90.0)
    sb.add("rf3_cracker_monolith_150m", 174.0, 62.0, tz, -90.0)
    sb.add("rf3_smelter_bastion_96m", 162.0, -124.0, tz, 0.0)
    smelt_med = oic.compose_outpost_interior("shell_refinery_smelter_bastion", origin=(162.0, -124.0, tz), yaw_deg=0.0, variant_seed=idx - 40)
    assert smelt_med["validation"]["passed"], f"Medium coastal refinery smelter interior failed: {smelt_med['validation']}"
    oic.emit_site_v2_records(sb, smelt_med, pal=intr, tag="med_refinery_smelter", emit_clear_box=False)
    sb.add("rf3_smelter_hall_interior_40m", 134.0, 14.0, tz, 90.0)
    for tx, ty in ((130.0, 76.0), (130.0, 114.0), (176.0, 118.0)):
        sb.add("rf3_cryo_tank_monolith_32m", tx, ty, tz, 0.0)
    if is_coastal:
        for vy in (-96.0, -48.0, 0.0, 48.0, 96.0):
            sb.add("cg1_intermodal_magrail_viaduct_48m", 242.0, vy, tz, 90.0)
    elif idx == 41:
        sb.add("st2_cargo_customs_warehouse_28m", 216.0, 0.0, tz, -90.0)
    else:
        sb.add("rf3_ore_conveyor_viaduct_48m", 218.0, -42.0, tz, 0.0)

    if is_coastal:
        sb.add_walk("coastal_berths_to_refinery", [
            (-156.0, -95.0, 0.6), (-156.0, -57.0, 0.6), (-112.0, -76.0, 0.2),
            (-80.0, -80.0, 0.0), (-80.0, 0.0, 0.0), (-80.0, 80.0, 0.0),
            (-112.0, 76.0, 0.2), (-156.0, 57.0, 0.6), (-156.0, 95.0, 0.6),
        ])
    else:
        sb.add_walk("tanker_pads_to_refinery", [
            (-144.0, -108.0, 0.5), (-80.0, -108.0, 0.0), (-80.0, -36.0, 0.0),
            (-144.0, -36.0, 0.5), (-80.0, -36.0, 0.0), (-80.0, 0.0, 0.0),
            (-80.0, 36.0, 0.0), (-144.0, 36.0, 0.5), (-80.0, 36.0, 0.0),
            (-80.0, 108.0, 0.0), (-144.0, 108.0, 0.5),
        ])
    sb.add_walk("arterial_to_smelter", [
        (-80.0, 0.0, 0.0), (-40.0, 0.0, 0.0), (-40.0, -38.0, 0.2),
        (-40.0, -82.0, 0.0), tuple(cargo_ref_s["pad_spawn"]), (-40.0, -82.0, 0.0),
        (-40.0, 0.0, 0.0), (-40.0, 40.0, 0.1), (-40.0, 82.0, 0.0), tuple(cargo_ref_n["pad_spawn"]), (-40.0, 82.0, 0.0), (-40.0, 0.0, 0.0),
        (80.0, 0.0, 0.0), (96.0, 0.0, 1.8), (114.0, 0.0, tz), (134.0, 14.0, tz + 0.1),
        (114.0, 0.0, tz), (114.0, -154.0, tz), tuple(smelt_med["pad_spawn"]),
    ])

    for role, pt, fac, note in (
        ("dock_master", (-112.0, -68.0, 0.4), (-1, 0, 0), "South berth master"),
        ("dock_master", (-112.0, 68.0, 0.4), (-1, 0, 0), "North berth master"),
        ("guard", (-64.0, -6.0, 0.0), (-1, 0, 0), "Customs gate guard"),
        ("leader", (-40.0, -39.0, 0.2), (0, 1, 0), "Refinery operations chief"),
        ("mechanic", (-36.0, -39.5, 0.2), (0, 1, 0), "Cracking telemetry operator"),
        ("worker", (-40.0, 38.0, 0.1), (1, 0, 0), "Sorting warehouse loader"),
        ("worker", (126.0, 14.0, tz + 0.1), (1, 0, 0), "Smelter hall furnace hand"),
        ("mechanic", (118.0, 68.0, tz), (1, 0, 0), "Cryo sphere inspector"),
        ("trader", (0.0, -14.0, 0.0), (-1, 0, 0), "Deuterium fuel factor"),
    ):
        sb.add_npc(role, pt, fac, "stand", note)

    sb.add_player_spot("arrivals", (-84.0, 0.0, 0.1), (1.0, 0.0, 0.0), "Freight spine facing dual Cracker Stacks")
    for lx, ly, lz in ((-156.0, 0.0, 14.0), (0.0, 0.0, 14.0), (174.0, 0.0, tz + 48.0)):
        sb.add_light((lx, ly, lz), (1.0, 0.84, 0.56), 260000.0, 68.0)
    return sb


# ===========================================================================
# TIER 4 — TRUE LARGE REGIONAL MEGA-COMPLEXES (arden_loc_43..50, 950m – 1.6km!!)
# ===========================================================================

# ---------------------------------------------------------------------------
# 4A. CURATED IN-THE-MOUNTAINS SHERMAN FLEET CITADELS (43 Citadel Vanguard ~680m, 44 Bastion Ironspire ~675m)
# ---------------------------------------------------------------------------
def build_large_military_superbase(reg: RegistryIndex, spec: dict[str, Any]) -> HeroSiteBuilder:
    """Sites 43-44: Curated Mountain-Carved Sherman Fleet Citadels built directly on `military_v4_5`!

    Directly reuses our approved curated mountain-carved Sherman Citadel architecture (`military_v4_5_composer.py`):
      - Monumental 320 m stepped battered concrete bastion + 220 m upper citadel plinth + 46 m illuminated
        open-maw hangar trench + 4 armored squadron hangars + iconic triple-tower bridged Command Citadel
        CARVED SOLIDLY INTO A STEEP ARDEN ALPINE MOUNTAINSIDE (ZERO flat lawn sprawl!).
      - ONLY the 3 cantilevered carrier launch arms (central unified 44 m double-wide + twin 22 m wing arms)
        plus the flanking West Logistics Garrison launch arm jut boldly out over the misty pine valley on
        64 m tapered battered concrete piers — with ZERO floating laser rails & ZERO vertical skybeam sticks!
      - Thoughtfully expanded to Large hero scale with flanking cliff-carved terraces:
          * West Cliffside Heavy Logistics & Armor Garrison (`m45_garrison_hangar_monolith` + 84 m launch arm)
          * East Upper Ridge Radar, Orbital Comms & AA Railgun Bastion (`Z = +7.2 m -> +18.0 m`)
    """
    sb = HeroSiteBuilder(reg, spec)
    idx = spec["index"]
    intr = "native_temperate_interior"
    eight_pads = (spec["pad_count"] >= 8)

    # --- A. CORE CURATED SHERMAN MOUNTAIN CITADEL (EXACT `military_v4_5` GEOMETRY, ZERO LASERS/SKYBEAMS!) ---
    # 1. Central Unified 44m-Wide x 144m-Long Double-Wide Carrier Launch Arm (`X=0, Y=+28..-116`)
    #    Plus flush tarmac apron slabs continuing into the central HANGAR BAY 01 maw (`Y=+26..+52 m`)
    #    so ZERO green grass ever pokes through the open Hangar Bay floor!
    sb.add("m45_double_wide_carrier_arm_144m", 0.0, 28.0, 0.0, 0.0)
    sb.add("m4_carrier_deck_32m", 0.0, 26.0, 0.0, 0.0)
    sb.add("m4_carrier_deck_32m", 0.0, 52.0, 0.0, 0.0)
    for py in (-92.0, -32.0, 18.0):
        for px in (-13.5, 13.5):
            sb.add("m45_viaduct_pier_64m", px, py, -1.2, 0.0, scale=0.90)
            for ang in (0.0, 90.0, 180.0, 270.0):
                rad = math.radians(ang)
                sb.add("mk_diag_blast_brace_4m", px + math.sin(rad) * 7.4, py - math.cos(rad) * 7.4, -11.2, ang + 180.0, scale=2.5, emit_clear_box=False)
        sb.add("m45_pier_bent_tie_32m", 0.0, py, 0.0, 0.0, emit_clear_box=False)

    # Concentrated micro_kit under-deck trusses, curbs & military_heavy searchlights on central runway!
    for side in (-1.0, 1.0):
        for ti in range(10):
            ty = -86.0 + ti * 11.5
            sb.add("mk_warren_truss_4m", side * 20.2, ty, -4.25, 90.0, scale=1.90, emit_clear_box=False)
            if ti % 2 == 0:
                sb.add("mk_pipe_bundle_4m", side * 18.2, ty, -5.35, 90.0, scale=1.70, emit_clear_box=False)
                sb.add("mk_deck_curb_edge_4m", side * 21.45, ty, 0.0, 90.0 if side > 0 else -90.0, scale=1.0, emit_clear_box=False)
                sb.add("mk_deck_strobe_bollard", side * 20.4, ty, 0.0, 0.0, scale=1.0, emit_clear_box=False)
        for fy in (4.0, -30.0, -64.0, -88.0):
            sb.add("mk_floodlight_bank__military_heavy", side * 20.6, fy, 0.45, -90.0 if side > 0 else 90.0, scale=1.65, emit_clear_box=False)
    sb.add("mk_maglock_deck_pit", -10.2, -34.0, 0.03, 0.0, scale=1.70, emit_clear_box=False)
    sb.add("mk_maglock_deck_pit",  10.2, -64.0, 0.03, 0.0, scale=1.70, emit_clear_box=False)
    sb.add_pad("CARRIER CENTRAL LAUNCH", (0.0, -48.0, 0.05), (0.0, -1.0, 0.0), 26.0, 280.0, "Central double-wide carrier scramble lane")

    # 1B. FORWARD XL CAPITAL-SHIP FLEET LANDING PAD (`CAPITAL BERTH ALPHA`, 128 x 64 m, Y = -126..-190 m!)
    # Purposefully occupies the grand forward military approach so heavy capital ships (Bastion / Halcyon / Sovereign)
    # have a dedicated reinforced fleet pad, while living Arden forest & wild meadow grass wrap tightly around its flanks!
    sb.add("m4_carrier_deck_32m", 0.0, -118.0, 0.0, 0.0)
    for cap_x in (-48.0, -16.0, 16.0, 48.0):
        for cap_y in (-146.0, -178.0):
            sb.add("m4_carrier_deck_32m", cap_x, cap_y, 0.0, 0.0)
        sb.add("m4_carrier_prow_32m", cap_x, -194.0, 0.0, 0.0)
    for px, py in ((-48.0, -146.0), (48.0, -146.0), (-48.0, -182.0), (48.0, -182.0), (0.0, -182.0)):
        sb.add("m45_viaduct_pier_64m", px, py, -1.0, 0.0, scale=0.85, emit_clear_box=False)
    for mx, my in ((-24.0, -152.0), (24.0, -152.0), (-24.0, -176.0), (24.0, -176.0)):
        sb.add("mk_maglock_deck_pit", mx, my, 0.03, 0.0, scale=2.2, emit_clear_box=False)
    for side in (-1.0, 1.0):
        for by in (-140.0, -162.0, -184.0):
            sb.add("m45_outpost_barricade_16m", side * 66.0, by, 0.0, 90.0 if side > 0 else -90.0, emit_clear_box=False)
            sb.add("mk_floodlight_bank__military_heavy", side * 64.0, by, 0.45, -90.0 if side > 0 else 90.0, scale=1.8, emit_clear_box=False)
            sb.add("mk_deck_strobe_bollard", side * 62.5, by, 0.0, 0.0, scale=1.0, emit_clear_box=False)
        # Flanking Capital-Ship Cryo-Fuel Transfer Yards, Cargo Staging, GSE Gantries & Point-Defense Railguns!
        sb.add("mk_cryo_sphere_cluster", side * 76.0, -146.0, 0.0, 0.0, scale=2.6)
        sb.add("cg1_iso_freight_pod_cluster_16m", side * 80.0, -166.0, 0.0, 0.0)
        sb.add("m4_orbital_railgun_barbette", side * 78.0, -188.0, 0.0, -side * 16.0)
        sb.add("mc3_blast_deflector_16m", side * 46.0, -124.0, 0.0, 0.0)
        sb.add("mc3_deck_gantry_flood_mast", side * 68.0, -134.0, 0.0, -90.0 if side > 0 else 90.0, emit_clear_box=False)
        sb.add("mc3_deck_gantry_flood_mast", side * 68.0, -196.0, 0.0, -90.0 if side > 0 else 90.0, emit_clear_box=False)
        sb.add("mkh_mobile_boarding_gantry", side * 54.0, -140.0, 0.05, 90.0 if side > 0 else -90.0, emit_clear_box=False)
        sb.add("mkh_mobile_boarding_gantry", side * 54.0, -182.0, 0.05, 90.0 if side > 0 else -90.0, emit_clear_box=False)
        sb.add("mkh_cryo_fuel_cart", side * 56.0, -152.0, 0.05, 180.0 if side > 0 else 0.0, emit_clear_box=False)
        sb.add("mkh_mobile_power_apu_cart", side * 56.0, -172.0, 0.05, 180.0 if side > 0 else 0.0, emit_clear_box=False)
        sb.add("mk_pipe_bundle_4m__military_heavy", side * 69.0, -146.0, 0.65, 0.0, scale=1.55, emit_clear_box=False)
        # Forward approach strobe runway corridor & low perimeter blast barricades set directly into wild meadow grass!
        for ay in (-206.0, -218.0, -230.0):
            sb.add("mk_deck_strobe_bollard", side * 34.0, ay, 0.0, 0.0, scale=1.0, emit_clear_box=False)
        sb.add("m45_outpost_barricade_16m", side * 52.0, -206.0, 0.0, -side * 16.0, emit_clear_box=False)
        sb.add("mkh_deployable_cover_barricade", side * 44.0, -216.0, 0.0, -side * 12.0, emit_clear_box=False)
    sb.add_pad("CAPITAL BERTH ALPHA", (0.0, -164.0, 0.05), (0.0, -1.0, 0.0), 64.0, 320.0, "Heavy XL capital-ship & frigate fleet landing deck")

    # 2. Twin 22m-Wide Flanking Cantilevered Wing Launch Arms (`X = -96m & +96m, Y = +28..-116m`)
    for cx_arm, pname, pad_y in ((-96.0, "WING LAUNCH WEST", -64.0), (96.0, "WING LAUNCH EAST", -60.0)):
        sb.add("m45_single_wide_carrier_arm_144m", cx_arm, 28.0, 0.0, 0.0)
        for py in (-96.0, -40.0, 14.0):
            sb.add("m45_viaduct_pier_64m", cx_arm, py, -0.8, 0.0, scale=0.82)
            for ang in (0.0, 90.0, 180.0, 270.0):
                rad = math.radians(ang)
                sb.add("mk_diag_blast_brace_4m", cx_arm + math.sin(rad) * 6.8, py - math.cos(rad) * 6.8, -10.6, ang + 180.0, scale=2.3, emit_clear_box=False)
        for side in (-1.0, 1.0):
            for ti in range(9):
                ty = -86.0 + ti * 12.5
                sb.add("mk_warren_truss_4m", cx_arm + side * 9.8, ty, -3.65, 90.0, scale=1.70, emit_clear_box=False)
                if ti % 2 == 0:
                    sb.add("mk_deck_strobe_bollard", cx_arm + side * 9.9, ty, 0.0, 0.0, scale=1.0, emit_clear_box=False)
            for fy in (-4.0, -48.0, -86.0):
                sb.add("mk_floodlight_bank__military_heavy", cx_arm + side * 10.1, fy, 0.45, -90.0 if side > 0 else 90.0, scale=1.45, emit_clear_box=False)
        sb.add("mk_maglock_deck_pit", cx_arm, pad_y, 0.03, 0.0, scale=1.55, emit_clear_box=False)
        sb.add_pad(pname, (cx_arm, pad_y, 0.05), (0.0, -1.0, 0.0), 21.0, 280.0, f"{pname} cantilevered fighter deck")

    # 3. Broad Apron Causeways & Outer Flank Heavy Bastion Pads (`X = +-168m, Y = -8m`)
    for sx in (-1.0, 1.0):
        for cx_d in (46.0, 78.0, 110.0, 142.0, 172.0):
            sb.add("m4_carrier_deck_32m", sx * cx_d, 24.0, 0.0, 0.0)
            sb.add("m4_carrier_deck_32m", sx * cx_d, 54.0, 0.0, 0.0)
        sb.add("m4_carrier_deck_32m", sx * 168.0, -8.0, 0.0, 0.0)
        sb.add("m4_carrier_prow_32m", sx * 168.0, -24.0, 0.0, 0.0)
        sb.add("m45_viaduct_pier_64m", sx * 168.0, -8.0, -0.6, 0.0)
        sb.add("m45_viaduct_pier_64m", sx * 168.0, 48.0, -0.6, 0.0)
        sb.add("m45_viaduct_pier_64m", sx * 54.0, 22.0, -0.6, 0.0, scale=0.85)
        sb.add("mk_maglock_deck_pit", sx * 168.0, -8.0, 0.03, 0.0, scale=2.1, emit_clear_box=False)
        for tx in (sx * 44.0, sx * 64.0, sx * 136.0):
            sb.add("mk_warren_truss_4m", tx, 8.0, -3.45, 0.0, scale=2.2, emit_clear_box=False)
        for rx in (32.0, 64.0, 96.0, 128.0, 160.0):
            sb.add("m4_carrier_deck_32m", sx * rx, 82.0, 0.0, 0.0)
        # Grounded tactical blast barricade & sensor array on outer prow (ZERO neon skybeam sticks!)
        sb.add("m45_outpost_barricade_16m", sx * 168.0, -28.0, 0.0, 0.0, emit_clear_box=False)
    sb.add("m4_carrier_deck_32m", 0.0, 82.0, 0.0, 0.0)
    sb.add_pad("FLANK BASTION WEST", (-168.0, -8.0, 0.05), (0.0, -1.0, 0.0), 24.0, 260.0, "West flank heavy bastion pad")
    sb.add_pad("FLANK BASTION EAST", ( 168.0, -8.0, 0.05), (0.0, -1.0, 0.0), 24.0, 260.0, "East flank heavy bastion pad")

    # 4. MONUMENTAL 320m STEPPED BATTERED CONCRETE BASTION + 220m UPPER CITADEL PLINTH (Carved into Mountain!)
    sb.add("m45_grand_bastion_monolith_320m", 0.0, 72.0, 0.0, 0.0)
    sb.add("m45_grand_upper_citadel_220m", 0.0, 134.0, 32.0, 0.0)
    citadel_int = oic.compose_outpost_interior("shell_citadel_grand_bastion", origin=(0.0, 72.0, 0.0), yaw_deg=0.0, variant_seed=idx - 43)
    assert citadel_int["validation"]["passed"], f"Grand Citadel interior failed audit: {citadel_int['validation']}"
    oic.emit_site_v2_records(sb, citadel_int, pal=intr, tag="citadel_bastion", emit_clear_box=False)
    # Concentrated `military_heavy` relief clusters bolted flush onto Bastion front flanks!
    for sx in (-1.0, 1.0):
        ang_w = math.degrees(math.atan2(28.0, 145.0)) * sx
        for t in (0.18, 0.36, 0.54, 0.72):
            sb.add("mk_hvac_louver_bay_4m", sx * (24.1 + t * 135.0), 72.0 - 26.2 + t * 26.6, 14.5, ang_w, scale=2.2, emit_clear_box=False)
            sb.add("mk_maint_balcony_4m__military_heavy", sx * (24.5 + t * 131.5), 72.0 - 24.4 + t * 26.0, 20.4, ang_w, scale=1.7, emit_clear_box=False)
            sb.add("mk_floodlight_bank__military_heavy", sx * (23.0 + t * 145.0), 72.0 - 32.6 + t * 28.0, 0.4, ang_w, scale=1.8, emit_clear_box=False)
        for t in (0.28, 0.48, 0.68):
            sb.add("mk_armor_panel_4m__military_heavy", sx * (26.0 + t * 120.0), 72.0 - 18.2 + t * 26.0, 32.6, ang_w, scale=2.0, emit_clear_box=False)

    # 5. 46m ILLUMINATED OPEN-MAW HANGAR TRENCH + NAVIGABLE WAR ROOM + 4 SQUADRON HANGARS!
    sb.add("m4_hangar_trench_cowl_64m", -23.0, 46.0, 0.0, 180.0)
    sb.add("m4_hangar_trench_cowl_64m",  23.0, 46.0, 0.0, 0.0)
    for ty in (18.0, 34.0, 50.0, 66.0):
        for tx in (-16.0, -8.0, 0.0, 8.0, 16.0):
            sb.add("mk_warren_truss_4m", tx, ty, 18.2, 0.0, scale=2.0, emit_clear_box=False)
        if ty in (26.0, 50.0):
            sb.add("mk_gantry_trolley_hoist", 0.0, ty, 16.8, 0.0, scale=2.15, emit_clear_box=False)
    for sx in (-1.0, 1.0):
        for ty in (20.0, 36.0, 52.0, 68.0):
            sb.add("mk_hvac_louver_bay_4m", sx * 22.8, ty, 4.4, -90.0 * sx, scale=2.0, emit_clear_box=False)
            sb.add("mk_pipe_bundle_4m", sx * 22.6, ty, 11.2, 90.0, scale=2.2, emit_clear_box=False)
            sb.add("mk_floodlight_bank__military_heavy", sx * 22.4, ty, 15.4, -90.0 * sx, scale=1.9, emit_clear_box=False)

    # Navigable Fleet Tactical Holo-Table & Armory Station tucked at rear of the illuminated Hangar Trench!
    sb.add("mc3_int_fleet_holo_table", 0.0, 62.0, 0.1, 0.0, pal=intr, emit_clear_box=False)
    sb.add("mkh_rifle_weapon_rack_4m", -14.0, 62.0, 0.1, 90.0, pal=intr, emit_clear_box=False)
    sb.add("mkh_eva_suit_locker_bay",   14.0, 62.0, 0.1, -90.0, pal=intr, emit_clear_box=False)
    sb.add("mkh_tactical_briefing_wall_4m", -14.0, 74.0, 0.1, 90.0, pal=intr, emit_clear_box=False)

    # 4 Curated Angled Armored Squadron Hangar Bays (`m45_squadron_hangar_34m`)!
    for sx in (-1.0, 1.0):
        sb.add("m45_squadron_hangar_34m", sx * 64.0, 38.0, 0.0, -sx * 12.0)
        sb.add("m45_squadron_hangar_34m", sx * 122.0, 54.0, 0.0, -sx * 22.0)

    # 6. ICONIC TRIPLE COMMAND MONOLITH CROWN + ENCLOSED SKYVAULT BRIDGE + RADAR SUITE!
    sb.add("m45_command_monolith_56m", -38.0, 108.0, 32.0, 0.0)
    sb.add("m45_command_monolith_56m",  38.0, 108.0, 32.0, 0.0)
    sb.add("m4_skyvault_bridge_48m", 0.0, 108.0, 68.0, 0.0, scale=1.18)
    for tx in (-18.0, -9.0, 0.0, 9.0, 18.0):
        sb.add("mk_warren_truss_4m", tx, 104.5, 66.8, 0.0, scale=1.85, emit_clear_box=False)
    sb.add("m45_command_monolith_56m", 0.0, 152.0, 56.0, 0.0, scale=1.22)

    for mx, my, mz in ((-38.0, 108.0, 88.0), (38.0, 108.0, 88.0), (0.0, 152.0, 124.3)):
        sb.add("mk_phased_radar_panel", mx - 4.4, my - 3.0, mz, 18.0, scale=2.4, emit_clear_box=False)
        sb.add("mk_comms_dish_assembly__military_heavy", mx + 4.6, my - 2.6, mz, -24.0, scale=2.3, emit_clear_box=False)
        sb.add("mk_sensor_mast_tall", mx, my + 2.6, mz, 0.0, scale=2.8, emit_clear_box=False)
        sb.add("mk_sensor_mast_tall", mx - 5.8, my + 3.4, mz, 0.0, scale=2.0, emit_clear_box=False)

    # 7. SIX STEPPED ORBITAL RAILGUN BARBETTES & CRYO-FUEL YARDS (ZERO vertical light sticks!)
    for rx, ry, rz, ryaw in (
        (-162.0,  38.0,  0.0,  22.0), (162.0,  38.0,  0.0, -22.0),
        (-118.0, 104.0, 32.0,  14.0), (118.0, 104.0, 32.0, -14.0),
        ( -76.0, 146.0, 56.0,   8.0), ( 76.0, 146.0, 56.0,  -8.0),
    ):
        sb.add("m4_orbital_railgun_barbette", rx, ry, rz, ryaw)
        sb.add("mk_radiator_fin_bank", rx - 10.6, ry - 4.0, rz, 0.0, scale=2.0, emit_clear_box=False)
    for fx, fy, fz in (
        (-144.0, 12.0, 0.0), (-144.0, 22.0, 0.0),
        ( 144.0, 12.0, 0.0), ( 144.0, 22.0, 0.0),
        ( -86.0, 106.0, 32.0), ( 86.0, 106.0, 32.0),
    ):
        sb.add("mk_cryo_sphere_cluster", fx, fy, fz, 0.0, scale=2.8, emit_clear_box=False)

    # --- B. WEST CLIFFSIDE HEAVY LOGISTICS & ARMOR GARRISON TERRACE (X = -325..-195, Y = +24..+120, Z = +3.6m!) ---
    wz = 3.6
    # Rock-cut concrete retaining ramp & industrial deckway linking West Flank Bastion -> West Cliff Garrison!
    sb.add("gw_access_ramp_12m", -192.0, 52.0, 0.0, 180.0)
    sb.add("gw_industrial_deckway_16m", -206.0, 52.0, wz, 0.0)
    sb.add("gw_industrial_deckway_16m", -222.0, 52.0, wz, 0.0)
    for tx in (-220.0, -244.0, -268.0, -292.0, -316.0):
        for ty in (44.0, 68.0, 92.0, 112.0):
            sb.add("gw_concrete_terrace_pad_24m", tx, ty, wz, 0.0)
    for wx in (-208.0, -224.0, -292.0, -308.0, -324.0):
        sb.add("gw_retaining_embankment_wall_16m", wx, 32.0, wz, 0.0)
    # Deep battered concrete cliff-anchor foundation piers so West Cliff Garrison NEVER floats on steep alpine ridges!
    for wpx in (-214.0, -296.0, -320.0):
        sb.add("m45_viaduct_pier_64m", wpx, 36.0, wz - 0.8, 0.0, scale=0.68, emit_clear_box=False)

    # Curated `m45_garrison_hangar_monolith` carved into the West ridge + Crowned Control Tower HQ + cantilevered 84m arm!
    gyaw = 14.0 if idx == 43 else 18.0
    sb.add("m45_garrison_hangar_monolith", -276.0, 74.0, wz, gyaw)
    wt_x, wt_y, wt_z = oic._xform_pt((-17.5, +9.5, +8.0), (-276.0, 74.0, wz), gyaw)
    sb.add("m45_garrison_control_tower_32m", wt_x, wt_y, wt_z, gyaw, emit_clear_box=False)
    gar_west = oic.compose_outpost_interior("shell_garrison_hangar_monolith", origin=(-276.0, 74.0, wz), yaw_deg=gyaw, variant_seed=idx + 2)
    assert gar_west["validation"]["passed"], f"Citadel west garrison interior failed: {gar_west['validation']}"
    oic.emit_site_v2_records(sb, gar_west, pal=intr, tag="citadel_west_garrison", emit_clear_box=False)
    grad = math.radians(gyaw)
    # Hangar bay mouth local (+16, -20) -> exact rotated world root of 84m carrier arm!
    arm_rx = -276.0 + 16.0 * math.cos(grad) - (-20.0) * math.sin(grad)
    arm_ry =   74.0 + 16.0 * math.sin(grad) + (-20.0) * math.cos(grad)
    fwd_x, fwd_y = math.sin(grad), -math.cos(grad)  # Local -Y direction
    sb.add("m45_single_wide_carrier_arm_84m", arm_rx, arm_ry, wz, gyaw)
    for dist_p in (24.0, 62.0):
        sb.add("m45_viaduct_pier_64m", arm_rx + fwd_x * dist_p, arm_ry + fwd_y * dist_p, wz - 0.8, gyaw, scale=0.82)
    pad6_x, pad6_y = arm_rx + fwd_x * 50.0, arm_ry + fwd_y * 50.0
    sb.add_pad("WEST LOGISTICS GARRISON ARM", (pad6_x, pad6_y, wz + 0.05), (fwd_x, fwd_y, 0.0), 21.0, 260.0, "West ridge garrison heavy-lift arm")

    # Armor barracks, munitions vault, blast barricades & West Ridge Cliffside AA Railgun!
    sb.add("mc3_garrison_block_16m", -318.0, 88.0, wz, 14.0)
    sb.add("cg1_iso_freight_pod_cluster_16m", -222.0, 96.0, wz, 14.0)
    sb.add("m4_orbital_railgun_barbette", -324.0, 42.0, wz, 28.0)
    sb.add("m45_outpost_barricade_16m", -306.0, 32.0, wz, 14.0)
    sb.add("m45_outpost_barricade_16m", -212.0, 32.0, wz, 0.0)
    sb.add("gw_perimeter_security_fence_12m", -326.0, 64.0, wz, 90.0)

    # --- C. EAST UPPER RIDGE RADAR, ORBITAL COMMS & AA ARTILLERY BASTION (X = +195..+335, Z = +7.2 -> +18.0m!) ---
    ez1, ez2 = 7.2, 18.0
    # Stepped rock-cut access ramps & grated catwalk climbing East Flank Deck (0m) -> +3.6m -> +7.2m!
    sb.add("gw_access_ramp_12m", 190.0, 52.0, 0.0, 0.0)
    sb.add("gw_concrete_terrace_pad_12m", 204.0, 52.0, 3.6, 0.0)
    sb.add("gw_access_ramp_12m", 216.0, 52.0, 3.6, 0.0)
    # Lower East Cliff Terrace (`Z = +7.2m`)
    for tx in (232.0, 256.0, 276.0):
        for ty in (36.0, 60.0, 84.0):
            sb.add("gw_concrete_terrace_pad_24m", tx, ty, ez1, 0.0)
    for ex in (224.0, 240.0, 256.0, 272.0):
        sb.add("gw_retaining_embankment_wall_16m", ex, 22.0, ez1, 0.0)
    # Deep battered concrete cliff-anchor foundation piers grounding East Lower Terrace solidly into mountainside!
    for epx in (228.0, 252.0, 274.0):
        sb.add("m45_viaduct_pier_64m", epx, 26.0, ez1 - 0.8, 0.0, scale=0.68, emit_clear_box=False)
    sb.add("m45_outpost_command_bunker", 260.0, 82.0, ez1, -18.0)
    bnk_east = oic.compose_outpost_interior("shell_outpost_command_bunker", origin=(260.0, 82.0, ez1), yaw_deg=-18.0, variant_seed=idx - 43 + 1)
    assert bnk_east["validation"]["passed"], f"Citadel east bunker interior failed: {bnk_east['validation']}"
    oic.emit_site_v2_records(sb, bnk_east, pal=intr, tag="citadel_east_bunker", emit_clear_box=False)
    if eight_pads:
        sb.add("mc3_capital_pad_24m", 240.0, 36.0, ez1, 0.0, scale=1.08)
        sb.add_pad("EAST RIDGE ARTILLERY PAD", (240.0, 36.0, ez1 + 0.05), (0.0, -1.0, 0.0), 23.0, 260.0, "East cliff artillery & command resupply pad")
    else:
        sb.add("m4_orbital_railgun_barbette", 238.0, 38.0, ez1, -24.0)
    sb.add("mp_scaffolding_catwalk_span_24m", 216.0, 24.0, ez1, 0.0, emit_clear_box=False)

    # Stepped rock-cut grand stairs & ramps climbing +7.2m -> +10.8m -> +14.4m -> +18.0m Summit!
    sb.add("gw_concrete_grand_stairs_8m", 276.0, 74.0, 10.8 - 4.0, 0.0)
    sb.add("gw_concrete_terrace_pad_12m", 286.0, 74.0, 10.8, 0.0)
    sb.add("gw_concrete_grand_stairs_8m", 286.0, 86.0, 14.4 - 4.0, 90.0)
    sb.add("gw_concrete_terrace_pad_12m", 286.0, 96.0, 14.4, 0.0)
    sb.add("gw_concrete_grand_stairs_8m", 296.0, 96.0, ez2 - 4.0, 0.0)

    # Upper East Ridge Radar & AA Railgun Summit (`Z = +18.0m`, X = +290..+338, Y = +58..+138)!
    for tx in (304.0, 326.0):
        for ty in (66.0, 90.0, 114.0, 132.0):
            sb.add("gw_concrete_terrace_pad_24m", tx, ty, ez2, 0.0)
    for ex_u in (298.0, 314.0, 330.0):
        sb.add("gw_retaining_embankment_wall_16m", ex_u, 54.0, ez2, 0.0)
    for epx_u in (298.0, 326.0):
        sb.add("m45_viaduct_pier_64m", epx_u, 58.0, ez2 - 0.8, 0.0, scale=0.72, emit_clear_box=False)
    sb.add("m45_garrison_control_tower_32m", 304.0, 114.0, ez2, -22.0)
    twr_east = oic.compose_outpost_interior("shell_control_tower_32m", origin=(304.0, 114.0, ez2), yaw_deg=-22.0, variant_seed=idx - 43)
    assert twr_east["validation"]["passed"], f"Citadel east control tower interior failed: {twr_east['validation']}"
    oic.emit_site_v2_records(sb, twr_east, pal=intr, tag="citadel_east_tower", emit_clear_box=False)
    sb.add("ard_atmo_sensor_spire_34m", 328.0, 128.0, ez2, 0.0, scale=1.28)
    sb.add("m4_orbital_railgun_barbette", 296.0, 62.0, ez2, -24.0)
    sb.add("m4_orbital_railgun_barbette", 328.0, 92.0, ez2, -38.0)
    sb.add("m45_outpost_barricade_16m", 294.0, 48.0, ez2, -16.0)
    sb.add("gw_metal_walkway_deck_8m", 304.0, 82.0, ez2, 90.0)

    # --- D. 100% BFS-CONNECTED WALK-NET LINKING ALL 8-9 PADS (INCL. FORWARD XL CAPITAL BERTH ALPHA!) -> HANGAR TRENCH -> FULL 5-DECK CITADEL INTERIOR -> WEST GARRISON -> EAST RADAR SUMMIT! ---
    sb.add_walk("central_carrier_to_hangar_trench", [
        (0.0, -164.0, 0.05), (0.0, -138.0, 0.05), (0.0, -110.0, 0.05), (0.0, -82.0, 0.05),
        (10.2, -64.0, 0.05), (0.0, -48.0, 0.05), (-10.2, -34.0, 0.05),
        (0.0, -10.0, 0.05), (0.0, 24.0, 0.05), (0.0, 58.0, 0.10), tuple(citadel_int["pad_spawn"]),
    ])
    sb.add_walk("cross_apron_and_wing_launch_arms", [
        (-168.0, -8.0, 0.05), (-168.0, 24.0, 0.05), (-96.0, 24.0, 0.05), (-96.0, -64.0, 0.05),
        (-96.0, 24.0, 0.05), (0.0, 24.0, 0.05), (96.0, 24.0, 0.05), (96.0, -60.0, 0.05),
        (96.0, 24.0, 0.05), (168.0, 24.0, 0.05), (168.0, -8.0, 0.05),
    ])
    sb.add_walk("west_cliff_garrison_link", [
        (-168.0, 24.0, 0.05), (-172.0, 52.0, 0.05), (-192.0, 52.0, 1.8),
        (-210.0, 52.0, wz), (-248.0, 52.0, wz), (arm_rx, arm_ry, wz), tuple(gar_west["pad_spawn"]),
        (arm_rx, arm_ry, wz), (pad6_x, pad6_y, wz + 0.05),
    ])
    east_pts: list[tuple[float, float, float]] = [
        (168.0, 24.0, 0.05), (172.0, 52.0, 0.05), (190.0, 52.0, 1.8), (204.0, 52.0, 3.6),
        (216.0, 52.0, 5.4), (232.0, 52.0, ez1), (256.0, 74.0, ez1), tuple(bnk_east["pad_spawn"]), (256.0, 74.0, ez1),
        (276.0, 74.0, 9.0), (286.0, 74.0, 10.8), (286.0, 96.0, 14.4), (304.0, 96.0, ez2), tuple(twr_east["pad_spawn"]), (304.0, 110.0, ez2),
    ]
    sb.add_walk("east_cliff_radar_and_artillery_link", east_pts)
    if eight_pads:
        sb.add_walk("east_cliff_pad8_spur", [
            (256.0, 74.0, ez1), (240.0, 52.0, ez1), (240.0, 36.0, ez1 + 0.05),
        ])

    # --- E. CUT-DOWN FLIGHT-SAFETY TREE CLEARINGS (100% GRASS PRESERVED!) + GROUNDED APRON DEBRIS & GSE ---
    # Fells tall obstruction trees across the inter-runway pockets, squadron hangar mouths, and XL Capital Berth
    # approach while preserving lush living Arden meadow grass and pulling dense forest right up to the perimeter!
    sb.add_flight_tree_clearing_zone(
        "vanguard_inter_runway_flight_clear",
        -142.0, 142.0, -124.0, 22.0, 0.05,
        sweep_axis="y", spine_coord=0.0, anchor_pt=(0.0, -110.0, 0.05),
    )
    sb.add_flight_tree_clearing_zone(
        "vanguard_capital_pad_flanks_clear",
        -112.0, 112.0, -226.0, -128.0, 0.05,
        sweep_axis="y", spine_coord=0.0, anchor_pt=(0.0, -164.0, 0.05),
    )
    sb.add_flight_tree_clearing_zone(
        "vanguard_capital_pad_approach_clear",
        -112.0, 88.0, -254.0, -230.0, 0.05,
        sweep_axis="y", spine_coord=0.0, anchor_pt=(0.0, -226.0, 0.05),
    )

    # Low-profile military flight-line debris, fuel conduits, supply skids & tactical barricades sitting directly
    # in the living grass pockets between the 3 carrier arms (`emit_clear_box=False` so grass hugs every prop!).
    apron_shift = 0.0 if idx == 43 else 4.0
    for sx in (-1.0, 1.0):
        sb.add("m45_outpost_barricade_16m", sx * 54.0, -96.0 + apron_shift, 0.0, 0.0, emit_clear_box=False)
        sb.add("mkh_deployable_cover_barricade", sx * 42.0, -84.0, 0.0, sx * 14.0, emit_clear_box=False)
        sb.add("mkh_ordnance_loader_pallet", sx * 48.0, -64.0, 0.0, 90.0, emit_clear_box=False)
        sb.add("mkh_ammo_magazine_crate_bank", sx * 54.0, -60.0, 0.0, 0.0, emit_clear_box=False)
        sb.add("mkf_strapped_cargo_cluster", sx * 64.0, -48.0 - apron_shift, 0.0, sx * 22.0, emit_clear_box=False)
        sb.add("mkf_cable_reel_and_hoses", sx * 58.0, -44.0, 0.0, 0.0, emit_clear_box=False)
        sb.add("mku_salvaged_generator_skid_3m", sx * 68.0, -76.0, 0.0, 90.0, emit_clear_box=False)
        sb.add("mku_battered_concrete_bollard_row_4m", sx * 40.0, -28.0, 0.0, 0.0, emit_clear_box=False)
        sb.add("mkh_mobile_power_apu_cart", sx * 62.0, -20.0, 0.0, -90.0 if sx > 0 else 90.0, emit_clear_box=False)
        sb.add("mkh_cryo_fuel_cart", sx * 46.0, -18.0, 0.0, 0.0, emit_clear_box=False)
        # Low surface cryo-fuel pipe trunk feeding out from the bastion wall across the grassy flight shoulder
        for py_pipe in (-14.0, -22.0, -30.0, -38.0):
            sb.add("mk_pipe_bundle_4m__military_heavy", sx * 32.0, py_pipe, 0.65, 90.0, scale=1.55, emit_clear_box=False)
        sb.add("mk_pipe_elbow_manifold", sx * 32.0, -43.0, 0.65, 0.0 if sx > 0 else 90.0, scale=1.55, emit_clear_box=False)
        # Wing-tip & squadron hangar approach guide strobes set in grass
        sb.add("mk_deck_strobe_bollard", sx * 54.0, -110.0, 0.0, 0.0, scale=1.0, emit_clear_box=False)
        sb.add("mk_deck_strobe_bollard", sx * 124.0, -92.0, 0.0, 0.0, scale=1.0, emit_clear_box=False)
        sb.add("mkf_strapped_cargo_cluster", sx * 122.0, -38.0, 0.0, -sx * 18.0, emit_clear_box=False)
        sb.add("m45_outpost_barricade_16m", sx * 124.0, -18.0, 0.0, 90.0, emit_clear_box=False)

    for role, pt, fac, note in (
        ("dock_master", (-18.0, -18.0, 0.05), (1, 0, 0), "Central carrier deck marshal"),
        ("mechanic", (18.0, -48.0, 0.05), (-1, 0, 0), "Wyvern scramble ordnance chief"),
        ("mechanic", (-96.0, -24.0, 0.05), (0, -1, 0), "West wing arm crew chief"),
        ("mechanic", (96.0, -24.0, 0.05), (0, -1, 0), "East wing arm crew chief"),
        ("leader", (0.0, 58.0, 0.10), (0, -1, 0), "Fleet Citadel wing commander"),
        ("guard", (-16.0, 22.0, 0.05), (0, -1, 0), "Hangar trench security sentry"),
        ("guard", (16.0, 22.0, 0.05), (0, -1, 0), "Hangar trench security sentry"),
        ("worker", (-246.0, 62.0, wz), (0, -1, 0), "West logistics garrison quartermaster"),
        ("guard", (254.0, 68.0, ez1), (0, -1, 0), "East artillery bunker commander"),
        ("leader", (304.0, 104.0, ez2), (0, -1, 0), "Upper ridge orbital radar director"),
    ):
        sb.add_npc(role, pt, fac, "stand", note)

    sb.add_player_spot("arrivals", (0.0, -22.0, 0.10), (0.0, 1.0, 0.0), "Central double-wide runway facing illuminated Hangar Trench & Command Citadel")
    sb.add_player_spot("hangar_warroom", (0.0, 54.0, 0.12), (0.0, 1.0, 0.0), "Inside illuminated 46m Central Hangar Trench War Room")
    for lx, ly, lz, col in (
        (0.0, 32.0, 12.0, (0.52, 0.88, 1.0)),
        (0.0, 58.0, 10.0, (1.0, 0.82, 0.50)),
        (-96.0, -48.0, 10.0, (1.0, 0.80, 0.48)),
        ( 96.0, -48.0, 10.0, (1.0, 0.80, 0.48)),
        (0.0, 108.0, 74.0, (0.72, 0.90, 1.0)),
        (-256.0, 58.0, wz + 12.0, (0.62, 0.88, 1.0)),
        (304.0, 108.0, ez2 + 22.0, (1.0, 0.64, 0.34)),
    ):
        sb.add_light((lx, ly, lz), col, 280000.0, 78.0)

    sb.approach = {
        "point": [-420.0, -560.0, 210.0],
        "facing": [0.54, 0.78, -0.30],
        "note": f"Heroic alpine valley approach toward {sb.title}'s cantilevered carrier arms and mountain-carved Sherman Citadel",
    }
    return sb


# ---------------------------------------------------------------------------
# 4B. SUPER-DEEP -144 m (9-TIER!) ABYSSAL OPEN-PIT MEGA-MINES (45 Deepvein Gorge ~640m, 46 Kestrel Quarry ~650m)
# ---------------------------------------------------------------------------
def build_large_open_pit_megamine(reg: RegistryIndex, spec: dict[str, Any]) -> HeroSiteBuilder:
    """Sites 45-46: Super-Deep -144 m (9-Tier!) Abyssal Open-Pit Mega-Mines w/ Tight V2.5 Clustered Rim (6 pads!).

    Restores the punchy, dramatic V2.5 clustered rim layout around an ACTUALLY SUPER-DEEP 9-tier chasm:
      - Center (X,Y in [-144..+144], Z = 0 -> -144m!): 9 tapered rock-bolted benches (12m step-in / 16m drop),
        9 stacked walkable switchback scaffolding towers on South & North walls (100% BFS walkable to -144m!),
        wrapping cantilevered pit-wall catwalks, Twin 9-stage zig-zag inclined ore conveyors climbing all 144m,
        soaring rim-spanning Excavator Bore Bridge on 150m super-piers firing a 160m cyan plasma beam!
      - West Rim (X = -150..-235m): 3 dramatic overhanging cantilevered quarry pads + Bore Control Overlook
        hugging the chasm edge + 2 heavy bulk hauler pads behind the haulage deckway!
      - East Rim (X = +160..+332m): Tight dramatic skyline of twin 52m Ore Crushers fed directly by the
        9-stage inclined conveyors, overhead conveyor viaducts, mineral silos, and stepped +3.6m bench crowned
        by twin flaming 150m catalytic smelter towers, Smelter Bastion, navigable Smelter Hall & bore headframe!
      - South-East Rim: Straddle Gantry Crane + container yard + SE Smelter Export Berth (6th pad!) + Dispatch Tower!
      - North Rim: Mine Tunnel Portal & Subterranean Bore Cavern cut straight into the dark North cliff!
      - South-West Rim: Tight Worker Barracks & Gritty Miners' Cantina Overlook gazing right over the chasm!
    """
    sb = HeroSiteBuilder(reg, spec)
    idx = spec["index"]
    intr = "native_temperate_interior"
    tz = 3.6
    is_kestrel = (idx == 46)

    # --- 1. SUPER-DEEP -144m (9-TIER!) ABYSSAL OPEN-PIT CHASM CENTERED AT (0.0, 0.0)! ---
    pit_entry = add_abyssal_open_pit_144m(sb, 0.0, 0.0, mirror_conveyors=is_kestrel)

    # --- 2. WEST RIM: 3 OVERHANGING CANTILEVERED QUARRY PADS + BORE CONTROL OVERLOOK + 2 BULK PADS! ---
    sb.add("mn3_quarry_cantilever_pad_32m", -150.0, -78.0, 0.0, 90.0)
    sb.add("mn3_quarry_cantilever_pad_32m", -150.0,   0.0, 0.0, 90.0)
    sb.add("mn3_quarry_cantilever_pad_32m", -150.0,  78.0, 0.0, 90.0)
    for py_q in (-78.0, 0.0, 78.0):
        sb.add_explicit_clear_box(-150.0, py_q, 6.0, 22.0, 22.0, 12.0, 0.0)
    sb.add_pad("QUARRY RIM SOUTH",  (-150.0, -78.0, 0.05), (1.0, 0.0, 0.0), 26.0, 260.0, "South overhanging quarry rim pad")
    sb.add_pad("QUARRY RIM CENTER", (-150.0,   0.0, 0.05), (1.0, 0.0, 0.0), 26.0, 260.0, "Center overhanging quarry rim pad")
    sb.add_pad("QUARRY RIM NORTH",  (-150.0,  78.0, 0.05), (1.0, 0.0, 0.0), 26.0, 260.0, "North overhanging quarry rim pad")

    # Bore Control Overlook perched dramatically right on the West Chasm Edge between South & Center pads!
    sb.add("gw_concrete_terrace_pad_24m", -156.0, -39.0, 0.0, 0.0)
    sb.add("mn3_bore_control_overlook_20m", -152.0, -39.0, 0.0, 90.0)
    sb.add("mk_int_tactical_console__industrial_heavy", -152.0, -42.0, 0.2, 90.0, pal=intr)
    sb.add("mk_int_tactical_console__industrial_heavy", -152.0, -36.0, 0.2, 90.0, pal=intr)
    sb.add("gw_concrete_terrace_pad_24m", -156.0,  39.0, 0.0, 0.0)
    sb.add("ard_field_supply_depot_16m", -154.0, 39.0, 0.0, 90.0)

    # 2 Heavy Bulk Hauler Pads tucked tight immediately behind the West rim haulage deckway!
    sb.add("rf3_cargo_pad_apron_36m", -218.0, -112.0, 0.0, 90.0)
    sb.add_pad("WEST HAULER SOUTH", (-218.0, -112.0, 0.0), (-1.0, 0.0, 0.0), 30.0, 260.0, "West heavy bulk ore hauler pad south")
    sb.add("rf3_cargo_pad_apron_36m", -218.0,  112.0, 0.0, 90.0)
    sb.add_pad("WEST HAULER NORTH", (-218.0,  112.0, 0.0), (-1.0, 0.0, 0.0), 30.0, 260.0, "West heavy bulk ore hauler pad north")

    # Tight Rim Equipment Haulage Deckway Perimeter Loop (X = -172 & +166, Y = -164 & +164)
    for ix in (-172.0, 166.0):
        for iy in (-164.0, 164.0):
            sb.add_junction(ix, iy, 0.0, style="industrial")
    sb.add_road_strip_y(-172.0, [float(y) for y in range(-148, 149, 16)], style="industrial")
    sb.add_road_strip_x(-164.0, [float(x) for x in range(-156, 157, 16)], style="industrial")
    sb.add_road_strip_x( 164.0, [float(x) for x in range(-156, 157, 16)], style="industrial")
    sb.add_road_strip_y( 166.0, [-148.0, -132.0, -116.0, -100.0, -84.0, 84.0, 100.0, 116.0, 132.0, 148.0], style="industrial")
    # Grated walkways bridging South Rim Deckway straight into South 9-Tier Scaffolding Entry (`pit_entry`)!
    sb.add("gw_metal_walkway_deck_8m", pit_entry[0], -155.0, 0.0, 90.0)
    sb.add("gw_metal_walkway_deck_8m", pit_entry[0], -148.0, 0.0, 90.0)

    # --- 3. NORTH RIM: SUBTERRANEAN MINING COMPLEX DOCKED 0.000m FLUSH BEHIND OPEN PORTAL OF `mn3_mine_portal_tunnel_mouth_24m`! ---
    cav_x = 68.0 if is_kestrel else -68.0
    sb.add("gw_concrete_terrace_pad_24m", cav_x, 180.0, 0.0, 0.0)
    sb.add("gw_industrial_deckway_16m", cav_x, 174.0, 0.0, 90.0)
    sb.add("gw_retaining_embankment_wall_16m", cav_x - 20.0, 186.0, 3.6, 0.0)
    sb.add("gw_retaining_embankment_wall_16m", cav_x + 20.0, 186.0, 3.6, 0.0)
    sb.add("mn3_mine_portal_tunnel_mouth_24m", cav_x, 188.0, 0.0, 0.0)
    mine_portal_lg = oic.compose_outpost_interior("shell_mining_portal_complex", origin=(cav_x, 188.0, 0.0), yaw_deg=0.0, variant_seed=idx - 45 + 1)
    assert mine_portal_lg["validation"]["passed"], f"Large megamine portal interior failed: {mine_portal_lg['validation']}"
    oic.emit_site_v2_records(sb, mine_portal_lg, pal=intr, tag="megamine_portal", emit_clear_box=True)

    # --- 4. EAST RIM: TIGHT V2.5 CLUSTERED CRUSHERS + OVERHEAD CONVEYORS + TWIN FLAMING 150m SMELTERS! ---
    # Lower Crusher & Conveyor Receiving Terrace (`X = +172..+228, Z = 0.0m`, immediately hugging East Pit Rim!)
    for tx in (180.0, 204.0, 224.0):
        for ty in (-112.0, -88.0, -64.0, -40.0, -16.0, 16.0, 40.0, 64.0, 88.0, 112.0):
            sb.add("gw_concrete_terrace_pad_24m", tx, ty, 0.0, 0.0)
    sb.add("mn3_ore_crusher_monolith_52m", 190.0, -52.0, 0.0, -90.0)
    crusher_lg = oic.compose_outpost_interior("shell_mine_ore_crusher", origin=(190.0, -52.0, 0.0), yaw_deg=-90.0, variant_seed=idx - 45 + 1)
    assert crusher_lg["validation"]["passed"], f"Large megamine crusher interior failed: {crusher_lg['validation']}"
    oic.emit_site_v2_records(sb, crusher_lg, pal=intr, tag="megamine_crusher", emit_clear_box=False)

    sb.add("mn3_ore_crusher_monolith_52m", 190.0,  52.0, 0.0, 90.0)
    # Overhead Ore Conveyor Viaducts linking twin crushers & feeding directly up onto the Smelter Bench!
    sb.add("rf3_ore_conveyor_viaduct_48m", 194.0,   0.0, 0.0, 90.0)
    sb.add("rf3_ore_conveyor_viaduct_48m", 224.0, -24.0, 0.0, 0.0)
    sb.add("rf3_ore_conveyor_viaduct_48m", 224.0,  24.0, 0.0, 0.0)
    sb.add("mn3_mineral_silo_battery_28m", 216.0, -88.0, 0.0, 0.0)
    sb.add("mn3_mineral_silo_battery_28m", 216.0,  88.0, 0.0, 180.0)
    sb.add("mn3_ventilation_exhaust_stack_40m", 184.0, 120.0, 0.0, 0.0)

    # Stepped Upper Smelter & Flaming Catalytic Tower Bench (`X = +240..+334, Z = +3.6m` — tight skyline backdrop!)
    for wy in (-128.0, -112.0, -96.0, -80.0, -16.0, 16.0, 80.0, 96.0, 112.0, 128.0):
        sb.add("gw_retaining_embankment_wall_16m", 240.0, wy, tz, 270.0)
    sb.add("gw_access_ramp_12m", 232.0, -48.0, 0.0, 0.0)
    sb.add("gw_concrete_grand_stairs_8m", 232.0, 48.0, tz - 4.0, 0.0)
    for tx in (260.0, 284.0, 308.0, 328.0):
        for ty in (-120.0, -96.0, -72.0, -48.0, -24.0, 0.0, 24.0, 48.0, 72.0, 96.0, 120.0):
            sb.add("gw_concrete_terrace_pad_24m", tx, ty, tz, 0.0)

    # Twin Flaming Colossal 150m Catalytic Cracker/Smelter Towers + 1-to-1 Embedded Walkable Smelter Bastion + Headframe!
    sb.add("rf3_cracker_monolith_150m", 286.0, -56.0, tz, -90.0)
    sb.add("rf3_cracker_monolith_150m", 286.0,  56.0, tz, -90.0)
    sb.add("rf3_smelter_bastion_96m",   308.0,   0.0, tz, -90.0)
    smelt_lg = oic.compose_outpost_interior("shell_refinery_smelter_bastion", origin=(308.0, 0.0, tz), yaw_deg=-90.0, variant_seed=idx - 45 + 1)
    assert smelt_lg["validation"]["passed"], f"Large megamine smelter interior failed: {smelt_lg['validation']}"
    oic.emit_site_v2_records(sb, smelt_lg, pal=intr, tag="megamine_smelter", emit_clear_box=False)
    sb.add("rf3_plasma_bore_headframe_56m", 272.0, -118.0, tz, 0.0)
    sb.add("rf3_cryo_tank_monolith_32m", 272.0, 118.0, tz, 0.0)
    if is_kestrel:
        sb.add("ard_atmo_sensor_spire_34m", 328.0, 134.0, tz, 0.0, scale=1.25)

    # --- 5. SOUTH-EAST RIM: STRADDLE GANTRY CRANE, CONTAINER YARD & 6TH FREIGHT EXPORT BERTH (Classic V2.5 Silhouette!) ---
    for tx in (88.0, 112.0, 136.0, 160.0, 184.0, 208.0):
        sb.add("gw_concrete_terrace_pad_24m", tx, -196.0, 0.0, 0.0)
    sb.add("rf3_straddle_gantry_crane_42m", 112.0, -192.0, 0.0, 0.0)
    sb.add("rf3_container_stack_block_16m", 100.0, -192.0, 0.0, 0.0)
    sb.add("rf3_container_stack_block_16m", 124.0, -192.0, 0.0, 90.0)
    sb.add("cg1_freight_dispatch_tower_38m", 146.0, -214.0, 0.0, 0.0)
    sb.add("rf3_cargo_pad_apron_36m", 188.0, -192.0, 0.0, 0.0)
    sb.add_pad("SMELTER EXPORT BERTH", (188.0, -192.0, 0.0), (0.0, -1.0, 0.0), 30.0, 260.0, "SE smelter ore export pad")

    # --- 6. SOUTH-WEST RIM: TIGHT WORKER TERRACE & GRITTY MINERS' CANTINA OVERLOOK! ---
    sb.add_road_strip_x(-180.0, [-144.0, -132.0, -120.0, -108.0, -96.0, -84.0, -72.0], style="boardwalk")
    sb.add("gw_metal_walkway_deck_8m", -138.0, -172.0, 0.0, 90.0)
    sb.add("gw_metal_walkway_deck_8m", -100.0, -172.0, 0.0, 90.0)
    sb.add("gw_metal_walkway_deck_8m",  -72.0, -172.0, 0.0, 90.0)
    for wx, wy, wyaw in ((-138.0, -206.0, 4.0), (-100.0, -206.0, 0.0), (-64.0, -204.0, -6.0)):
        sb.add("gw_concrete_terrace_pad_24m", wx, wy, 0.0, wyaw)
    sb.add("st2_customs_trade_hall_interior_32m", -100.0, -206.0, 0.0, 0.0)
    sb.add("mkf_cantina_bar_module_4m", -104.0, -212.0, 0.1, 0.0, pal=intr)
    sb.add("mkf_padded_booth_table_4m",  -94.0, -204.0, 0.1, 90.0, pal=intr)
    sb.add("ard_crew_habitat_terrace_18m", -138.0, -206.0, 0.0, 4.0)
    sb.add("ard_crew_habitat_terrace_18m",  -64.0, -204.0, 0.0, -6.0)
    sb.add("mkf_street_kiosk_counter_4m", -116.0, -188.0, 0.0, 0.0)
    sb.add("mkf_tool_workbench_4m", -82.0, -188.0, 0.0, 180.0)

    # --- 7. 100% BFS-CONNECTED WALK-NET LINKING ALL 6 PADS -> 9-TIER -144m BORE FLOOR -> SUBSURFACE MINE COMPLEX -> CRUSHER -> SMELTER BASTION -> CANTINA! ---
    sb.add_walk("west_rim_pads_and_cavern", [
        (-218.0, -112.0, 0.0), (-172.0, -112.0, 0.0), (-172.0, -78.0, 0.0), (-150.0, -78.0, 0.05),
        (-172.0, -78.0, 0.0), (-172.0, -39.0, 0.0), (-152.0, -39.0, 0.2), (-172.0, -39.0, 0.0),
        (-172.0, 0.0, 0.0), (-150.0, 0.0, 0.05), (-172.0, 0.0, 0.0),
        (-172.0, 78.0, 0.0), (-150.0, 78.0, 0.05), (-172.0, 78.0, 0.0),
        (-172.0, 112.0, 0.0), (-218.0, 112.0, 0.0), (-172.0, 112.0, 0.0),
        (-172.0, 164.0, 0.0), (cav_x, 164.0, 0.0), tuple(mine_portal_lg["pad_spawn"]),
    ])
    sb.add_walk("south_rim_to_scaffolding_cantina_and_smelters", [
        (-172.0, -112.0, 0.0), (-172.0, -164.0, 0.0), (-100.0, -164.0, 0.0),
        (-100.0, -198.0, 0.1), (-100.0, -164.0, 0.0),
        (pit_entry[0], -164.0, 0.0), (pit_entry[0], pit_entry[1], 0.0),
        (pit_entry[0], -164.0, 0.0), (166.0, -164.0, 0.0), (188.0, -192.0, 0.0),
        (166.0, -164.0, 0.0), tuple(crusher_lg["pad_spawn"]), (166.0, -48.0, 0.0), (232.0, -48.0, 1.8), (260.0, -48.0, tz),
        (260.0, 0.0, tz), tuple(smelt_lg["pad_spawn"]), (260.0, 0.0, tz), (260.0, 48.0, tz),
        (232.0, 48.0, 1.8), (166.0, 84.0, 0.0), (166.0, 164.0, 0.0), (cav_x, 164.0, 0.0),
    ])

    for role, pt, fac, note in (
        ("dock_master", (-162.0, -78.0, 0.0), (1, 0, 0), "Quarry rim pad marshal"),
        ("leader", (-152.0, -39.0, 0.2), (1, 0, 0), "Deepvein operations superintendent"),
        ("worker", (pit_entry[0], pit_entry[1] + 2.0, 0.0), (0, 1, 0), "Abyssal descent scaffolding lead"),
        ("worker", (-31.3, -114.8, -32.0), (0, 1, 0), "Tier-2 vertigo catwalk safety spotter"),
        ("worker", (-20.7, -88.0, -68.0), (0, 1, 0), "Mid-abyss scaffolding rigger"),
        ("mechanic", (0.0, -14.0, -144.0), (0, 1, 0), "-144m plasma-bore floor engineer"),
        ("worker", (14.0, -16.0, -144.0), (1, 0, 0), "Abyssal crusher hopper operator"),
        ("mechanic", (180.0, -38.0, 0.0), (1, 0, 0), "East rim primary crusher mechanic"),
        ("worker", (256.0, 0.0, tz + 0.1), (1, 0, 0), "Smelter hall foundry chief"),
        ("dock_master", (174.0, -178.0, 0.0), (0, -1, 0), "SE export berth controller"),
        ("bartender", (-102.0, -210.0, 0.1), (0, 1, 0), "Rim overlook miners' cantina barkeep"),
        ("guard", (-172.0, -158.0, 0.0), (0, -1, 0), "West rim haulage watch"),
    ):
        sb.add_npc(role, pt, fac, "stand", note)

    sb.add_player_spot("arrivals", (-160.0, 0.0, 0.1), (1.0, 0.0, 0.0), "West rim overlooking 9-tier -144m abyssal chasm")
    sb.add_player_spot("vertigo_catwalk", (-82.0, -114.8, -30.2), (0.58, 0.78, -0.25), "Eye-level on Tier-2 pit scaffolding looking 114m down into the abyss")
    sb.add_player_spot("pit_floor", (0.0, -16.0, -143.9), (0.0, 1.0, 0.0), "Standing at the -144m glowing plasma-bore chamber")
    sb.add_player_spot("cantina", (-100.0, -196.0, 0.1), (0.0, -1.0, 0.0), "Entering SW rim miners' cantina")

    for lx, ly, lz, col in (
        (-152.0, 0.0, 18.0, (1.0, 0.84, 0.56)),
        (190.0, 0.0, 26.0, (1.0, 0.72, 0.36)),
        (286.0, 0.0, tz + 32.0, (1.0, 0.52, 0.20)),
        (146.0, -192.0, 18.0, (1.0, 0.86, 0.62)),
        (-100.0, -200.0, 12.0, (1.0, 0.78, 0.46)),
    ):
        sb.add_light((lx, ly, lz), col, 280000.0, 82.0)

    sb.approach = {
        "point": [-520.0, -480.0, 340.0],
        "facing": [0.68, 0.60, -0.42],
        "note": f"Dramatic canyon approach into {sb.title}'s super-deep -144m 9-tier open pit and tight rim smelter cluster",
    }
    return sb


# ---------------------------------------------------------------------------
# 4C. TRUE LARGE REGIONAL MEGA-TOWNS (47 Highreach ~1.12km, 48 Cedarfall Timber-Port ~1.06km)
# ---------------------------------------------------------------------------
def build_large_regional_megatown(reg: RegistryIndex, spec: dict[str, Any]) -> HeroSiteBuilder:
    """Sites 47-48: TRUE Large 1.05-1.20 km Regional Mega-Towns (6 pads!).

    Bridges the scale gap between Medium regional towns (~430m) and City scale (Port Meridian 8.4km):
      - District 1 (X=-510..-280): 6-Berth Regional Starport & Customs Apron!
      - District 2 (X=-256..+128): Official Civic & Commercial Core w/ varied stone plazas, skybridges & 4-6 storey focal towers!
      - District 3 (X=+156..+328): Stepped Capitol & Guildhall Terrace (Z = +3.6m -> +7.2m) crowned by Capitol Hall!
      - District 4 (X=-240..+240, Y=-340..-190): Seedier South Industrial Warehouse, Rail & Freight Edge!
      - District 5 (North Y=+196..+345 & East X=+350..+480): Organic Pine-Woven Residential Neighborhoods!
      - District 6 (X=+505..+585, Z=+10.8m): Detached Forested Ridge Observatory & Hydro Station!
    """
    sb = HeroSiteBuilder(reg, spec)
    intr = "native_temperate_interior"
    is_timber = (sb.visual_theme == "frontier_timber_concrete")
    core_style = "civic"
    tz1, tz2, tz3 = 3.6, 7.2, 10.8

    # --- DISTRICT 1: WEST 6-BERTH REGIONAL STARPORT & CUSTOMS APRON (X = -510 .. -280m) ---
    sb.add("st2_unified_twin_starport_apron_64m", -454.0, -76.0, 0.0, 90.0)
    sb.add_pad("TERMINAL SOUTH-1", (-454.0, -93.0, 0.45), (-1.0, 0.0, 0.0), 26.0, 260.0, "South twin passenger berth 1")
    sb.add_pad("TERMINAL SOUTH-2", (-454.0, -59.0, 0.45), (-1.0, 0.0, 0.0), 26.0, 260.0, "South twin passenger berth 2")

    sb.add("st2_unified_twin_starport_apron_64m", -454.0, 76.0, 0.0, 90.0)
    sb.add_pad("TERMINAL NORTH-1", (-454.0, 59.0, 0.45), (-1.0, 0.0, 0.0), 26.0, 260.0, "North twin passenger berth 1")
    sb.add_pad("TERMINAL NORTH-2", (-454.0, 93.0, 0.45), (-1.0, 0.0, 0.0), 26.0, 260.0, "North twin passenger berth 2")

    sb.add("rf3_cargo_pad_apron_36m", -444.0, -184.0, 0.0, 90.0)
    sb.add_pad("FREIGHT PAD SOUTH", (-444.0, -184.0, 0.0), (-1.0, 0.0, 0.0), 30.0, 260.0, "South regional freighter pad")
    sb.add("rf3_cargo_pad_apron_36m", -444.0, 184.0, 0.0, 90.0)
    sb.add_pad("FREIGHT PAD NORTH", (-444.0, 184.0, 0.0), (-1.0, 0.0, 0.0), 30.0, 260.0, "North regional freighter pad")

    # Starport Concrete Apron Decks, Arrivals Terminal, Freight Customs & Twin Control Towers!
    for tx in (-428.0, -404.0, -372.0):
        for ty in (-128.0, -76.0, -28.0, 0.0, 28.0, 76.0, 128.0):
            sb.add("gw_concrete_terrace_pad_24m", tx, ty, 0.0, 0.0)
    sb.add("st2_control_tower_monolith_36m", -424.0, -128.0, 0.0, -90.0, scale=1.08)
    sb.add("st2_control_tower_monolith_36m", -424.0,  128.0, 0.0, -90.0, scale=1.08)
    sb.add("st2_customs_trade_hall_interior_32m", -372.0, -68.0, 0.0, 90.0)
    sb.add("st2_cargo_customs_warehouse_28m", -372.0, 72.0, 0.0, 90.0)
    sb.add("ard_field_supply_depot_16m", -428.0, 0.0, 0.0, 0.0)
    sb.add("cg1_iso_freight_pod_cluster_16m", -418.0, -156.0, 0.0, 0.0)
    sb.add("cg1_iso_freight_pod_cluster_16m", -418.0,  156.0, 0.0, 0.0)

    apron_style = "industrial" if is_timber else "civic"
    for iy in (-184.0, -80.0, 0.0, 80.0, 184.0):
        sb.add_junction(-392.0, iy, 0.0, style=apron_style)
    sb.add_road_strip_y(-392.0, [float(y) for y in range(-168, 169, 16) if y not in (-80, 0, 80)], style=apron_style)
    for iy in (-184.0, 184.0):
        sb.add_road_strip_x(iy, [-408.0], style=apron_style)
    for iy in (-76.0, 76.0):
        sb.add("gw_metal_walkway_deck_8m", -424.0, iy, 0.0, 0.0)

    # Customs Entry Esplanade linking Starport (-392) -> Official Civic Core (-256)
    sb.add_road_strip_x(0.0, [-376.0, -360.0, -344.0, -328.0, -312.0, -296.0, -280.0, -264.0], style=core_style)
    sb.add("st2_perimeter_gatehouse_24m", -344.0, 0.0, 0.0, 90.0, scale=1.12)
    sb.add("mac_monumental_arch_portal_20m", -296.0, 0.0, 0.0, 90.0)
    for fy in (-156.0, -144.0, -132.0, -120.0, -108.0, -96.0, -64.0, -52.0, -40.0, -28.0, 28.0, 40.0, 52.0, 64.0, 96.0, 108.0, 120.0, 132.0, 144.0, 156.0):
        sb.add("gw_perimeter_security_fence_12m", -344.0, fy, 0.0, 270.0)

    # --- DISTRICT 2: OFFICIAL CIVIC & COMMERCIAL CORE (X = -256 .. +128m, Y = -160 .. +160m, ZERO car roads!) ---
    # 4 Main North-South Concourses at X = -256, -128, 0, +128; 3 East-West Concourses at Y = -128, 0, +128
    # (Clean varied districts with pine-grove breathing pockets at outer corners — NOT an endless bright grid!)
    for ix in (-256.0, -128.0, 0.0, 128.0):
        for iy in (-128.0, 0.0, 128.0):
            sb.add_junction(ix, iy, 0.0, style="industrial" if (is_timber and iy == -128) else core_style)
    for ry in (-128.0, 0.0, 128.0):
        st_row = "boardwalk" if (is_timber and ry != 0.0) else core_style
        if st_row == "boardwalk":
            sb.add_road_strip_x(ry, [float(x) for x in range(-244, 120, 12) if abs(x) > 10 and abs(x + 128) > 10], style="boardwalk")
        else:
            sb.add_road_strip_x(ry, [float(x) for x in range(-240, 113, 16) if x not in (-128, 0)], style=core_style)
    for rx in (-256.0, -128.0, 0.0, 128.0):
        st_col = "boardwalk" if (is_timber and rx in (-256.0, 128.0)) else core_style
        if st_col == "boardwalk":
            sb.add_road_strip_y(rx, [float(y) for y in range(-116, 117, 12) if abs(y) > 10], style="boardwalk")
        else:
            sb.add_road_strip_y(rx, [float(y) for y in range(-112, 113, 16) if y != 0], style=core_style)

    # Overhead Street Skybridge Arcades along Main Ceremonial Concourse (Y = 0)
    for sx in (-192.0, -64.0, 64.0):
        sb.add("st2_street_skybridge_arcade_16m", sx, 0.0, 0.0, 90.0)

    # BLOCK 1 (West-South: X=-244..-140, Y=-116..-12): Dense Customs & Trade Market Quarter
    for px in (-232.0, -212.0, -192.0, -172.0, -152.0):
        for py in (-24.0, -44.0, -88.0, -108.0):
            sb.add("gw_plaza_courtyard_tile_16m", px, py, 0.0, 0.0, scale=1.14)
    sb.add("gw_concrete_terrace_pad_24m", -192.0, -66.0, 0.0, 0.0)
    sb.add("st2_customs_trade_hall_interior_32m", -192.0, -66.0, 0.0, 0.0)
    sb.add("mkl_security_scanner_arch", -192.0, -55.5, 0.1, 0.0, pal=intr)
    sb.add("mkl_curved_reception_counter_4m", -192.0, -63.0, 0.1, 180.0, pal=intr)
    sb.add("mkf_cantina_bar_module_4m", -198.0, -71.5, 0.1, 0.0, pal=intr)
    sb.add("mkl_ring_chandelier_4m", -192.0, -66.0, 7.2, 0.0, pal=intr)
    sb.add("st2_arcade_townhouse_wide_20m", -228.0, -24.0, 0.0, 0.0)
    sb.add("st2_arcade_townhouse_wide_20m", -192.0, -24.0, 0.0, 0.0)
    sb.add("st2_arcade_townhouse_wide_20m", -156.0, -24.0, 0.0, 0.0)
    sb.add("st2_arcade_townhouse_wide_20m", -232.0, -66.0, 0.0, 90.0)
    sb.add("st2_arcade_townhouse_wide_20m", -152.0, -66.0, 0.0, 270.0)
    sb.add("st2_cargo_customs_warehouse_28m", -192.0, -104.0, 0.0, 0.0)
    sb.add("st2_arcade_townhouse_narrow_12m", -232.0, -104.0, 0.0, 90.0)
    sb.add("st2_arcade_townhouse_narrow_12m", -152.0, -104.0, 0.0, 270.0)

    # BLOCK 2 (West-North: X=-244..-140, Y=+12..+116): Dense Astrolabe Plaza & Observatory Quarter
    for px in (-232.0, -212.0, -192.0, -172.0, -152.0):
        for py in (24.0, 46.0, 68.0, 90.0, 108.0):
            sb.add("gw_plaza_courtyard_tile_16m", px, py, 0.0, 0.0, scale=1.14)
    sb.add("st2_civic_plaza_monument_16m", -192.0, 58.0, 0.0, 0.0)
    if is_timber:
        sb.add("st2_trade_guildhall_32m", -166.0, 96.0, 0.0, 180.0, scale=0.88)
        sb.add("ard_botanical_conservatory_dome_18m", -222.0, 94.0, 0.0, 180.0)
    else:
        sb.add("mac_crown_terraced_observatory_20m", -164.0, 96.0, 0.0, 180.0, scale=1.22)
        sb.add("ard_botanical_conservatory_dome_18m", -222.0, 94.0, 0.0, 180.0)
    sb.add("st2_arcade_townhouse_wide_20m", -224.0, 24.0, 0.0, 180.0)
    sb.add("st2_arcade_townhouse_wide_20m", -192.0, 24.0, 0.0, 180.0)
    sb.add("st2_arcade_townhouse_wide_20m", -160.0, 24.0, 0.0, 180.0)
    sb.add("st2_arcade_townhouse_wide_20m", -232.0, 58.0, 0.0, 90.0)
    sb.add("st2_arcade_townhouse_wide_20m", -152.0, 58.0, 0.0, 270.0)

    # BLOCK 3 (Center-South: X=-114..-14, Y=-116..-12): Dense 5-Storey Commercial Exchange & Guild Square!
    for px in (-104.0, -84.0, -64.0, -44.0, -24.0):
        for py in (-24.0, -44.0, -64.0, -84.0, -104.0):
            if not (is_timber and px < -85 and py < -85):
                sb.add("gw_plaza_courtyard_tile_16m", px, py, 0.0, 0.0, scale=1.14)
    if is_timber:
        sb.add("st2_trade_guildhall_32m", -36.0, -34.0, 0.0, 0.0, scale=0.95)
        sb.add("ard_cantilever_research_pavilion_32m", -88.0, -72.0, 0.0, 90.0)
    else:
        sb.add("mac_crown_split_monolith_24m", -36.0, -36.0, 0.0, 0.0, scale=1.22)
        sb.add("mac_carved_sky_atrium_20m", -88.0, -84.0, 0.0, 90.0, scale=1.16)
        sb.add("st2_trade_guildhall_32m", -40.0, -94.0, 0.0, 180.0, scale=0.92)
    sb.add("st2_arcade_townhouse_wide_20m", -94.0, -24.0, 0.0, 0.0)
    sb.add("st2_arcade_townhouse_wide_20m", -66.0, -24.0, 0.0, 0.0)
    sb.add("st2_arcade_townhouse_wide_20m", -104.0, -54.0, 0.0, 90.0)
    sb.add("st2_arcade_townhouse_wide_20m", -22.0, -66.0, 0.0, 270.0)
    sb.add("st2_arcade_townhouse_wide_20m", -88.0, -106.0, 0.0, 180.0)

    # BLOCK 4 (Center-North: X=-114..-14, Y=+12..+116): Bio-Dome Plaza & Civic Spire Quarter!
    for px in (-104.0, -84.0, -64.0, -44.0, -24.0):
        for py in (24.0, 44.0, 64.0, 84.0, 104.0):
            if not (is_timber and px < -85 and py > 85):
                sb.add("gw_plaza_courtyard_tile_16m", px, py, 0.0, 0.0, scale=1.14)
    if is_timber:
        sb.add("ard_cantilever_research_pavilion_32m", -64.0, 62.0, 0.0, 180.0, scale=1.08)
        sb.add("st2_trade_guildhall_32m", -34.0, 32.0, 0.0, 180.0, scale=0.88)
    else:
        sb.add("mc6_arcology_biodome_96m", -72.0, 68.0, 0.0, 0.0, scale=0.52)
        sb.add("mac_crown_swept_sail_28m", -32.0, 34.0, 0.0, 270.0, scale=1.24)
        sb.add("mac_crown_terraced_observatory_20m", -32.0, 94.0, 0.0, 180.0, scale=1.15)
    sb.add("st2_arcade_townhouse_wide_20m", -94.0, 24.0, 0.0, 180.0)
    sb.add("st2_arcade_townhouse_wide_20m", -64.0, 24.0, 0.0, 180.0)
    sb.add("st2_arcade_townhouse_wide_20m", -104.0, 104.0, 0.0, 90.0)
    sb.add("st2_arcade_townhouse_wide_20m", -22.0, 66.0, 0.0, 270.0)

    # BLOCK 5 & 6 (East-South & East-North: X=+14..+114, Y=-116..+116): Dense Medbay, Guildhall & Civic Spire!
    for px in (24.0, 44.0, 64.0, 84.0, 104.0):
        for py in (-104.0, -84.0, -64.0, -44.0, -24.0, 24.0, 44.0, 64.0, 84.0, 104.0):
            if not (is_timber and abs(py) > 80 and px > 80):
                sb.add("gw_plaza_courtyard_tile_16m", px, py, 0.0, 0.0, scale=1.14)
    # Navigable Regional Hospital / Medbay in Block 6
    sb.add("ard_cantilever_biolab_interior_24m", 64.0, 64.0, 0.0, 180.0)
    sb.add("mkl_medbay_scanner_bed", 59.0, 64.0, 0.1, 0.0, pal=intr)
    sb.add("mkl_medbay_scanner_bed", 69.0, 64.0, 0.1, 0.0, pal=intr)
    if is_timber:
        sb.add("st2_trade_guildhall_32m", 64.0, -64.0, 0.0, 0.0, scale=0.96)
        sb.add("ard_botanical_conservatory_dome_18m", 32.0, 98.0, 0.0, 180.0)
    else:
        sb.add("mac_civic_spire_needle_36m", 34.0, 32.0, 0.0, 0.0, scale=1.18)
        sb.add("mac_crown_swept_sail_28m", 88.0, -36.0, 0.0, 270.0, scale=1.22)
        sb.add("mac_carved_sky_atrium_20m", 38.0, -82.0, 0.0, 0.0, scale=1.18)
        sb.add("mac_crown_split_monolith_24m", 94.0, 96.0, 0.0, 270.0, scale=1.14)
    sb.add("st2_arcade_townhouse_wide_20m", 38.0, -24.0, 0.0, 0.0)
    sb.add("st2_arcade_townhouse_wide_20m", 64.0, -24.0, 0.0, 0.0)
    sb.add("st2_arcade_townhouse_wide_20m", 64.0,  24.0, 0.0, 180.0)
    sb.add("st2_arcade_townhouse_wide_20m", 98.0,  28.0, 0.0, 270.0)
    sb.add("st2_arcade_townhouse_wide_20m", 26.0,  76.0, 0.0, 90.0)
    sb.add("st2_arcade_townhouse_wide_20m", 64.0, 104.0, 0.0, 180.0)
    sb.add("st2_cargo_customs_warehouse_28m", 88.0, -96.0, 0.0, 0.0)

    # Boulevard pedestrian street life (lamps, benches, kiosks, holo-directories!)
    for sx in (-220.0, -168.0, -96.0, -32.0, 32.0, 96.0):
        sb.add("mkf_street_lamp_arch_4m", sx, -6.2, 0.0, 0.0)
        sb.add("mkf_street_lamp_arch_4m", sx,  6.2, 0.0, 180.0)
        sb.add("mkf_civic_planter_bench_4m", sx + 12.0, 9.5, 0.0, 0.0)
        sb.add("mkf_civic_planter_bench_4m", sx + 12.0, -9.5, 0.0, 180.0)
    sb.add("mkl_holo_directory_kiosk", -14.0, 10.0, 0.0, -135.0)
    sb.add("mkl_holo_directory_kiosk", 14.0, -10.0, 0.0, 45.0)

    # --- DISTRICT 3: STEPPED ELEVATED CAPITOL & GUILDHALL TERRACE (X = +156..+332m, Z = +3.6m -> +7.2m!) ---
    for wy in range(-128, 129, 16):
        if abs(wy) not in (48, 0):
            sb.add("gw_retaining_embankment_wall_16m", 156.0, float(wy), tz1, 270.0)
    sb.add("gw_concrete_grand_stairs_8m", 146.0, -48.0, tz1 - 4.0, 0.0)
    sb.add("gw_access_ramp_12m", 146.0, 0.0, 0.0, 0.0)
    sb.add("gw_concrete_grand_stairs_8m", 146.0, 48.0, tz1 - 4.0, 0.0)
    for tx in (176.0, 200.0):
        for ty in (-112.0, -88.0, -64.0, -40.0, -16.0, 16.0, 40.0, 64.0, 88.0, 112.0):
            sb.add("gw_concrete_terrace_pad_24m", tx, ty, tz1, 0.0)
    for py in (-24.0, -8.0, 8.0, 24.0):
        sb.add("gw_plaza_courtyard_tile_16m", 184.0, py, tz1, 0.0)
    sb.add("st2_civic_plaza_monument_16m", 184.0, 0.0, tz1, 0.0)

    # Second Stepped Capitol Terrace (Z = +7.2m, X = +224..+332m!)
    for wy in range(-112, 113, 16):
        if abs(wy) not in (32, 0):
            sb.add("gw_retaining_embankment_wall_16m", 224.0, float(wy), tz2, 270.0)
    sb.add("gw_concrete_grand_stairs_8m", 214.0, -32.0, tz2 - 4.0, 0.0)
    sb.add("gw_access_ramp_12m", 214.0, 0.0, tz1, 0.0)
    sb.add("gw_concrete_grand_stairs_8m", 214.0, 32.0, tz2 - 4.0, 0.0)
    for tx in (248.0, 272.0, 296.0, 320.0):
        for ty in (-96.0, -72.0, -48.0, -24.0, 0.0, 24.0, 48.0, 72.0, 96.0):
            sb.add("gw_concrete_terrace_pad_24m", tx, ty, tz2, 0.0)

    # Commanding Capitol Landmark + Flanking Civic Towers (4-6 Storey Scale, BELOW City Skyscrapers!)
    if is_timber:
        sb.add("st2_trade_guildhall_32m", 282.0, 0.0, tz2, -90.0, scale=1.22)
        sb.add("ard_cantilever_research_pavilion_32m", 274.0, -64.0, tz2, -90.0, scale=1.08)
        sb.add("ard_cantilever_research_pavilion_32m", 274.0,  64.0, tz2, -90.0, scale=1.08)
        sb.add("ard_botanical_conservatory_dome_18m", 298.0, -104.0, tz2, -90.0)
        sb.add("ard_botanical_conservatory_dome_18m", 298.0,  104.0, tz2, -90.0)
    else:
        # Unified Double-Wide Civic Capitol Hall scaled cleanly to ~48m regional capitol height!
        sb.add("mc6_double_wide_civic_plaza_hall_72m", 284.0, 0.0, tz2, -90.0, scale=0.60)
        sb.add("mac_crown_terraced_observatory_20m", 278.0, -76.0, tz2, -90.0, scale=1.28)
        sb.add("mac_crown_terraced_observatory_20m", 278.0,  76.0, tz2, -90.0, scale=1.28)
        sb.add("st2_trade_guildhall_32m", 256.0, -112.0, tz2, -90.0)
        sb.add("st2_trade_guildhall_32m", 256.0,  112.0, tz2, -90.0)

    # --- DISTRICT 4: SEEDIER SOUTH INDUSTRIAL WAREHOUSE, RAIL & FREIGHT EDGE (Y = -168 .. -340m) ---
    sb.add_road_strip_y(-128.0, [-144.0, -160.0, -176.0, -192.0, -208.0], style="industrial")
    sb.add_road_strip_y(0.0, [-144.0, -160.0, -176.0, -192.0, -208.0], style="boardwalk")
    sb.add_road_strip_y(128.0, [-144.0, -160.0, -176.0, -192.0, -208.0], style="industrial")
    sb.add_road_strip_x(-208.0, [float(x) for x in range(-224, 225, 16)], style="industrial")
    for tx in (-208.0, -184.0, -160.0, -112.0, -88.0, -64.0, -16.0, 8.0, 32.0, 80.0, 104.0, 144.0, 168.0, 192.0):
        sb.add("gw_concrete_terrace_pad_24m", tx, -244.0, 0.0, 0.0)
        sb.add("gw_concrete_terrace_pad_24m", tx, -268.0, 0.0, 0.0)
    # Seedier back-alley transition blocks right along Y = -168 (eliminates empty grass moat!)
    for tx, part in ((-200.0, "st2_cargo_customs_warehouse_28m"), (-64.0, "ard_field_supply_depot_16m"), (64.0, "st2_cargo_customs_warehouse_28m"), (188.0, "ard_field_supply_depot_16m")):
        sb.add("gw_concrete_terrace_pad_24m", tx, -168.0, 0.0, 0.0)
        sb.add(part, tx, -168.0, 0.0, 0.0)
    sb.add("rf3_container_stack_block_16m", -36.0, -170.0, 0.0, 12.0)
    sb.add("rf3_container_stack_block_16m", 24.0, -172.0, 0.0, 84.0)
    sb.add("cg1_sorting_warehouse_interior_44m", -184.0, -248.0, 0.0, 90.0)
    sb.add("cg1_automated_container_vault_44m", -76.0, -252.0, 0.0, 180.0)
    cargo_mega = oic.compose_outpost_interior("shell_cargo_port_hub", origin=(-76.0, -252.0, 0.0), yaw_deg=180.0, variant_seed=spec["index"] - 47 + 2)
    assert cargo_mega["validation"]["passed"], f"Megatown cargo port interior failed: {cargo_mega['validation']}"
    oic.emit_site_v2_records(sb, cargo_mega, pal=intr, tag="megatown_cargo_port", emit_clear_box=False)
    sb.add("rf3_straddle_gantry_crane_42m", 24.0, -254.0, 0.0, 0.0)
    sb.add("rf3_container_stack_block_16m", 10.0, -256.0, 0.0, 0.0)
    sb.add("rf3_container_stack_block_16m", 38.0, -256.0, 0.0, 90.0)
    sb.add("st2_cargo_customs_warehouse_28m", 112.0, -252.0, 0.0, 0.0)
    sb.add("cg1_automated_container_vault_44m", 188.0, -252.0, 0.0, 0.0)
    sb.add("cg1_freight_dispatch_tower_38m", -136.0, -218.0, 0.0, 0.0)
    # Intermodal Magrail Freight Viaduct bounding the south industrial edge!
    for vx in (-216.0, -168.0, -120.0, -72.0, -24.0, 24.0, 72.0, 120.0, 168.0, 216.0):
        sb.add("cg1_intermodal_magrail_viaduct_48m", vx, -312.0, 0.0, 0.0)
    # Gritty seedier dock-edge kiosks & workbenches
    for kx, ky in ((-144.0, -184.0), (-36.0, -184.0), (56.0, -188.0), (144.0, -188.0)):
        sb.add("mkf_street_kiosk_counter_4m", kx, ky, 0.0, 180.0)
        sb.add("mkf_tool_workbench_4m", kx + 10.0, ky - 4.0, 0.0, 0.0)

    # --- DISTRICT 5: ORGANIC PINE-WOVEN RESIDENTIAL NEIGHBORHOODS (North Y=+184..+335 & East X=+360..+485!) ---
    # Wide 35-65m pine-forest pockets weave organically between residential terrace clusters!
    sb.add("gw_culvert_footbridge_12m", -128.0, 152.0, 0.0, 90.0)
    sb.add("gw_culvert_footbridge_12m", 0.0, 152.0, 0.0, 90.0)
    sb.add("gw_culvert_footbridge_12m", 128.0, 152.0, 0.0, 90.0)
    north_clusters = [
        (-216.0, 206.0, 10.0, "ard_crew_habitat_terrace_18m"),
        (-168.0, 224.0, -8.0, "st2_arcade_townhouse_wide_20m"),
        (-112.0, 202.0, 6.0, "ard_crew_habitat_terrace_18m"),
        (-52.0,  238.0, -12.0, "st2_arcade_townhouse_wide_20m"),
        (8.0,    204.0, 14.0, "ard_cantilever_research_pavilion_32m"),
        (72.0,   232.0, -6.0, "st2_arcade_townhouse_wide_20m"),
        (134.0,  208.0, 9.0, "ard_crew_habitat_terrace_18m"),
        (196.0,  244.0, -15.0, "ard_field_supply_depot_16m"),
        # Second looser outer pine-ridge residential belt (Y = +288..+330m!)
        (-148.0, 294.0, 16.0, "ard_crew_habitat_terrace_18m"),
        (-36.0,  312.0, -10.0, "st2_arcade_townhouse_narrow_12m"),
        (68.0,   298.0, 12.0, "ard_crew_habitat_terrace_18m"),
        (168.0,  314.0, -8.0, "ard_field_supply_depot_16m"),
    ]
    for rx, ry, ryaw, part in north_clusters:
        sb.add("gw_concrete_terrace_pad_24m" if "wide" in part or "pavilion" in part else "gw_concrete_terrace_pad_12m", rx, ry, 0.0, ryaw)
        sb.add(part, rx, ry, 0.0, 180.0 + ryaw)
    for bx in (-140.0, -104.0, -16.0, 24.0, 112.0, 148.0):
        sb.add("gw_frontier_boardwalk_12m", bx, 184.0, 0.0, 8.0)

    # East Hillside Residential Terrace Enclaves (X = +365 .. +475m, Z = +7.2m)
    sb.add_road_strip_x(0.0, [344.0, 356.0, 368.0, 380.0, 392.0, 404.0, 416.0, 428.0, 440.0, 452.0], z=tz2, style="boardwalk")
    east_clusters = [
        (376.0, -96.0, 12.0, "ard_crew_habitat_terrace_18m"),
        (434.0, -76.0, -10.0, "st2_arcade_townhouse_wide_20m"),
        (382.0, -32.0, -6.0, "st2_arcade_townhouse_narrow_12m"),
        (382.0,  34.0, 8.0, "st2_arcade_townhouse_narrow_12m"),
        (434.0,  78.0, 14.0, "st2_arcade_townhouse_wide_20m"),
        (376.0, 108.0, -12.0, "ard_crew_habitat_terrace_18m"),
        (458.0, -144.0, 18.0, "ard_field_supply_depot_16m"),
        (458.0,  148.0, -16.0, "ard_botanical_conservatory_dome_18m"),
    ]
    for rx, ry, ryaw, part in east_clusters:
        sb.add("gw_concrete_terrace_pad_24m" if "wide" in part else "gw_concrete_terrace_pad_12m", rx, ry, tz2, ryaw)
        sb.add(part, rx, ry, tz2, -90.0 + ryaw)

    # --- DISTRICT 6: DETACHED EAST RIDGE OBSERVATORY & HYDRO STATION (X = +505 .. +585m, Z = +10.8m!) ---
    sb.add("gw_access_ramp_12m", 472.0, 0.0, tz2, 0.0)
    sb.add_road_strip_x(0.0, [492.0, 508.0, 524.0], z=tz3, style="footpath")
    sb.add("gw_concrete_terrace_pad_24m", 548.0, 0.0, tz3, 0.0)
    sb.add("gw_concrete_terrace_pad_12m", 564.0, 68.0, tz3, 14.0)
    sb.add("gw_concrete_terrace_pad_12m", 558.0, -72.0, tz3, -12.0)
    sb.add("ard_atmo_sensor_spire_34m", 556.0, 0.0, tz3, 0.0, scale=1.32)
    sb.add("ard_botanical_conservatory_dome_18m", 564.0, 68.0, tz3, -76.0)
    sb.add("ard_hydro_generator_weir_20m", 558.0, -72.0, tz3, -102.0)
    sb.add("ard_field_supply_depot_16m", 534.0, -16.0, tz3, -90.0)

    # --- 100% BFS-CONNECTED WALK-NET LINKING ALL 6 PADS -> GATE -> CORE -> CAPITOL -> RIDGE -> FREIGHT! ---
    sb.add_walk("starport_all_6_berths", [
        (-444.0, -184.0, 0.0), (-392.0, -184.0, 0.0), (-392.0, -76.0, 0.0),
        (-454.0, -93.0, 0.45), (-454.0, -59.0, 0.45), (-392.0, -76.0, 0.0),
        (-392.0, 0.0, 0.0), (-392.0, 76.0, 0.0),
        (-454.0, 59.0, 0.45), (-454.0, 93.0, 0.45), (-392.0, 76.0, 0.0),
        (-392.0, 184.0, 0.0), (-444.0, 184.0, 0.0),
    ])
    sb.add_walk("grand_promenade_to_capitol_and_ridge", [
        (-392.0, 0.0, 0.0), (-256.0, 0.0, 0.0), (-128.0, 0.0, 0.0), (0.0, 0.0, 0.0), (128.0, 0.0, 0.0),
        (146.0, 0.0, 1.8), (184.0, 0.0, tz1), (214.0, 0.0, 5.4), (252.0, 0.0, tz2),
        (344.0, 0.0, tz2), (452.0, 0.0, tz2), (472.0, 0.0, 9.0), (508.0, 0.0, tz3), (542.0, 0.0, tz3),
    ])
    sb.add_walk("civic_blocks_and_south_freight", [
        (-128.0, 0.0, 0.0), (-192.0, 0.0, 0.0), (-192.0, -64.0, 0.1),
        (-192.0, 0.0, 0.0), (-128.0, 0.0, 0.0), (-128.0, -128.0, 0.0), (-128.0, -208.0, 0.0),
        (-76.0, -208.0, 0.0), tuple(cargo_mega["pad_spawn"]), (-76.0, -208.0, 0.0),
        (0.0, -208.0, 0.0), (0.0, 0.0, 0.0), (64.0, 0.0, 0.0), (64.0, 62.0, 0.1),
    ])

    for role, pt, fac, note in (
        ("dock_master", (-406.0, -68.0, 0.0), (-1, 0, 0), "South terminal apron controller"),
        ("dock_master", (-406.0,  68.0, 0.0), (-1, 0, 0), "North terminal apron controller"),
        ("guard", (-344.0, -6.0, 0.0), (-1, 0, 0), "Ceremonial gatehouse guard"),
        ("guard", (-344.0,  6.0, 0.0), (-1, 0, 0), "Ceremonial gatehouse guard"),
        ("trader", (-192.0, -64.0, 0.1), (0, 1, 0), "Customs & Trade Hall broker"),
        ("bartender", (-198.0, -72.0, 0.1), (0, 1, 0), "Market quarter lounge host"),
        ("worker", (64.0, 62.0, 0.1), (0, -1, 0), "Regional hospital clinician"),
        ("leader", (252.0, 0.0, tz2), (-1, 0, 0), "Highreach regional governor"),
        ("worker", (-128.0, -214.0, 0.0), (0, -1, 0), "South rail-freight yard foreman"),
        ("traveller", (-64.0, 12.0, 0.0), (1, 0, 0), "Resident on Central Promenade"),
        ("traveller", (540.0, 0.0, tz3), (-1, 0, 0), "Ridge observatory researcher"),
    ):
        sb.add_npc(role, pt, fac, "stand", note)

    sb.add_player_spot("arrivals", (-368.0, 0.0, 0.1), (1.0, 0.0, 0.0), "Starport esplanade facing Gatehouse & Capitol skyline")
    sb.add_player_spot("capitol_overlook", (244.0, 0.0, tz2 + 0.1), (-1.0, 0.0, 0.0), "Capitol terrace overlooking entire 1.1km regional town")
    for lx, ly, lz, col in (
        (-454.0, -76.0, 16.0, (1.0, 0.92, 0.80)),
        (-454.0,  76.0, 16.0, (1.0, 0.92, 0.80)),
        (-192.0,   0.0, 14.0, (1.0, 0.90, 0.74)),
        (-48.0,    0.0, 16.0, (0.78, 0.92, 1.0)),
        (184.0,    0.0, tz1 + 14.0, (1.0, 0.90, 0.74)),
        (276.0,    0.0, tz2 + 22.0, (0.82, 0.94, 1.0)),
        (24.0,  -244.0, 18.0, (1.0, 0.80, 0.54)),
    ):
        sb.add_light((lx, ly, lz), col, 290000.0, 84.0)

    sb.approach = {
        "point": [-1580.0, -260.0, 440.0],
        "facing": [0.94, 0.15, -0.28],
        "note": f"Sweeping regional approach over {sb.title}'s 6-pad starport, multi-district civic core, and forested hillsides",
    }
    return sb


# ---------------------------------------------------------------------------
# 4D. TRUE LARGE DEEPWATER INDUSTRIAL SPACEPORTS & MEGA-REFINERIES (49 Port Solace ~1.22km, 50 Northsea ~1.32km)
# ---------------------------------------------------------------------------
def build_large_deepwater_spaceport_refinery(reg: RegistryIndex, spec: dict[str, Any]) -> HeroSiteBuilder:
    """Sites 49-50: TRUE Large 1.15-1.40 km Deepwater Industrial Spaceports & Mega-Refineries (7-8 pads!)."""
    sb = HeroSiteBuilder(reg, spec)
    idx = spec["index"]
    intr = "native_temperate_interior"
    eight_pads = (spec["pad_count"] >= 8)
    is_civic = (sb.visual_theme == "concord_civic")
    tz1, tz2 = 3.6, 7.2

    # 1. Colossal 704 m Unbroken Coastal Seawall Quay + 3-4 Offshore Docking Piers (7-8 Berths!) + 6-8 Port Cranes!
    for qy in range(-320, 321, 64):
        sb.add("mc6_harbor_seawall_quay_64m", -440.0, float(qy), 0.0, 90.0)

    if eight_pads:
        # Site 50 (Northsea Sovereign Refinery): 4 Twin-Pad Offshore Heavy Cargo/Tanker Piers (8 berths!) + 8 Cranes!
        pier_ys = (-228.0, -76.0, 76.0, 228.0)
        for pi, py in enumerate(pier_ys, start=1):
            sb.add("cg1_unified_heavy_cargo_deck_76m", -484.0, py, 0.0, 90.0)
            sb.add_pad(f"DEEPWATER PIER {pi}A", (-484.0, py - 19.0, 0.6), (-1.0, 0.0, 0.0), 30.0, 280.0, f"Offshore tanker pier {pi} south")
            sb.add_pad(f"DEEPWATER PIER {pi}B", (-484.0, py + 19.0, 0.6), (-1.0, 0.0, 0.0), 30.0, 280.0, f"Offshore tanker pier {pi} north")
            sb.add("cg1_cantilever_port_crane_48m", -444.0, py - 20.0, 0.0, -90.0)
            sb.add("cg1_cantilever_port_crane_48m", -444.0, py + 20.0, 0.0, -90.0)
    else:
        # Site 49 (Port Solace Deepwater Spaceport): Central 180m Skyport (3 berths) + Twin Offshore Cargo Piers (4 berths) = 7!
        sb.add("mc6_unified_skyport_apron_180m", -476.0, 0.0, 0.0, 90.0)
        sb.add_pad("SOLACE SKYPORT S", (-476.0, -52.0, 0.8), (-1.0, 0.0, 0.0), 34.0, 280.0, "South skyport berth")
        sb.add_pad("SOLACE SKYPORT C", (-476.0,   0.0, 0.8), (-1.0, 0.0, 0.0), 36.0, 280.0, "Center VIP skyport berth")
        sb.add_pad("SOLACE SKYPORT N", (-476.0,  52.0, 0.8), (-1.0, 0.0, 0.0), 34.0, 280.0, "North skyport berth")
        for pi, py in enumerate((-208.0, 208.0), start=1):
            sb.add("cg1_unified_heavy_cargo_deck_76m", -484.0, py, 0.0, 90.0)
            sb.add_pad(f"QUAY CARGO {pi}A", (-484.0, py - 19.0, 0.6), (-1.0, 0.0, 0.0), 30.0, 280.0, f"Quay pier {pi} south")
            sb.add_pad(f"QUAY CARGO {pi}B", (-484.0, py + 19.0, 0.6), (-1.0, 0.0, 0.0), 30.0, 280.0, f"Quay pier {pi} north")
            for cy in (py - 24.0, py, py + 24.0):
                sb.add("cg1_cantilever_port_crane_48m", -444.0, cy, 0.0, -90.0)

    # 2. Sprawling Intermodal Freight Apron & Container Terminal (X = -384 .. +120m, Y = -280 .. +280m!)
    apron_st = "civic" if is_civic else "industrial"
    for ix in (-384.0, -192.0, 0.0, 128.0):
        for iy in (-192.0, 0.0, 192.0):
            sb.add_junction(ix, iy, 0.0, style=apron_st)
    for ry in (-192.0, 0.0, 192.0):
        sb.add_road_strip_x(ry, [float(x) for x in range(-368, 120, 16) if x not in (-192, 0)], style=apron_st)
    for rx in (-384.0, -192.0, 0.0, 128.0):
        sb.add_road_strip_y(rx, [float(y) for y in range(-176, 177, 16) if y != 0], style=apron_st)

    for tx in (-344.0, -320.0, -264.0, -240.0, -144.0, -120.0, -56.0, -32.0, 48.0, 72.0):
        for ty in (-144.0, -96.0, -48.0, 48.0, 96.0, 144.0):
            sb.add("gw_concrete_terrace_pad_24m", tx, ty, 0.0, 0.0)

    sb.add("cg1_customs_inspection_arch_28m", -352.0, 0.0, 0.0, 90.0)
    sb.add("cg1_customs_inspection_arch_28m", -160.0, 0.0, 0.0, 90.0)
    sb.add("cg1_freight_dispatch_tower_38m", -404.0, -96.0, 0.0, -90.0)
    sb.add("cg1_freight_dispatch_tower_38m", -404.0,  96.0, 0.0, -90.0)
    cargo_dw_s = None
    cargo_dw_n = None
    for vx, vy in ((-296.0, -136.0), (-296.0, 136.0), (-96.0, -136.0), (-96.0, 136.0), (64.0, -136.0), (64.0, 136.0)):
        vyaw = 180.0 if vy < 0.0 else 0.0
        sb.add("cg1_automated_container_vault_44m", vx, vy, 0.0, vyaw)
        if vx == -96.0 and vy == -136.0:
            cargo_dw_s = oic.compose_outpost_interior("shell_cargo_port_hub", origin=(vx, vy, 0.0), yaw_deg=vyaw, variant_seed=idx - 49)
            assert cargo_dw_s["validation"]["passed"], f"Deepwater south cargo port failed: {cargo_dw_s['validation']}"
            oic.emit_site_v2_records(sb, cargo_dw_s, pal=intr, tag="deepwater_cargo_s", emit_clear_box=False)
        elif vx == -96.0 and vy == 136.0:
            cargo_dw_n = oic.compose_outpost_interior("shell_cargo_port_hub", origin=(vx, vy, 0.0), yaw_deg=vyaw, variant_seed=idx - 49 + 2)
            assert cargo_dw_n["validation"]["passed"], f"Deepwater north cargo port failed: {cargo_dw_n['validation']}"
            oic.emit_site_v2_records(sb, cargo_dw_n, pal=intr, tag="deepwater_cargo_n", emit_clear_box=False)
    sb.add("cg1_sorting_warehouse_interior_44m", -280.0, 56.0, 0.0, 90.0)
    sb.add("cg1_sorting_warehouse_interior_44m", -96.0, -56.0, 0.0, 90.0)
    sb.add("rf3_straddle_gantry_crane_42m", -280.0, -56.0, 0.0, 0.0)
    sb.add("rf3_straddle_gantry_crane_42m", -96.0, 56.0, 0.0, 0.0)
    sb.add("rf3_straddle_gantry_crane_42m", 64.0, -56.0, 0.0, 0.0)
    sb.add("rf3_straddle_gantry_crane_42m", 64.0, 56.0, 0.0, 0.0)
    sb.add("st2_customs_trade_hall_interior_32m", -160.0, -240.0, 0.0, 0.0)
    sb.add("rf3_refinery_control_bridge_20m", -160.0, 240.0, 0.0, 180.0)

    # 3. Towering Stepped Multi-Unit Catalytic Refinery & Cryo-Tank Farm Bench (X = +160..+500m, Z = +3.6m!)
    for wy in range(-224, 225, 16):
        if abs(wy) not in (64, 0):
            sb.add("gw_retaining_embankment_wall_16m", 160.0, float(wy), tz1, 270.0)
    sb.add("gw_access_ramp_12m", 150.0, -64.0, 0.0, 0.0)
    sb.add("gw_access_ramp_12m", 150.0, 0.0, 0.0, 0.0)
    sb.add("gw_concrete_grand_stairs_8m", 150.0, 64.0, tz1 - 4.0, 0.0)
    for tx in range(184, 490, 48):
        for ty in range(-216, 217, 48):
            sb.add("gw_concrete_terrace_pad_24m", float(tx), float(ty), tz1, 0.0)

    # 3 Giant 150m Catalytic Cracker Monoliths + Twin 96m 1-to-1 Embedded Walkable Smelter Bastions + 6 Cryo Sphere Tanks!
    sb.add("rf3_cracker_monolith_150m", 320.0, -112.0, tz1, -90.0)
    sb.add("rf3_cracker_monolith_150m", 320.0,    0.0, tz1, -90.0)
    sb.add("rf3_cracker_monolith_150m", 320.0,  112.0, tz1, -90.0)
    sb.add("rf3_smelter_bastion_96m", 240.0, -184.0, tz1, 0.0)
    smelt_ps_s = oic.compose_outpost_interior("shell_refinery_smelter_bastion", origin=(240.0, -184.0, tz1), yaw_deg=0.0, variant_seed=idx - 49 + 1)
    assert smelt_ps_s["validation"]["passed"], f"Deepwater south smelter failed: {smelt_ps_s['validation']}"
    oic.emit_site_v2_records(sb, smelt_ps_s, pal=intr, tag="deepwater_smelter_s", emit_clear_box=False)

    sb.add("rf3_smelter_bastion_96m", 240.0,  184.0, tz1, 180.0)
    smelt_ps_n = oic.compose_outpost_interior("shell_refinery_smelter_bastion", origin=(240.0, 184.0, tz1), yaw_deg=180.0, variant_seed=idx - 49 + 3)
    assert smelt_ps_n["validation"]["passed"], f"Deepwater north smelter failed: {smelt_ps_n['validation']}"
    oic.emit_site_v2_records(sb, smelt_ps_n, pal=intr, tag="deepwater_smelter_n", emit_clear_box=False)

    sb.add("rf3_smelter_hall_interior_40m", 216.0, 0.0, tz1, 90.0)
    for tx, ty in ((416.0, -144.0), (416.0, -88.0), (416.0, -32.0), (416.0, 32.0), (416.0, 88.0), (416.0, 144.0)):
        sb.add("rf3_cryo_tank_monolith_32m", tx, ty, tz1, 0.0)
    sb.add("rf3_plasma_bore_headframe_56m", 464.0, 0.0, tz1, 0.0)
    for vy in range(-240, 241, 48):
        sb.add("cg1_intermodal_magrail_viaduct_48m", 516.0, float(vy), tz1, 90.0)

    # 4. Inland Stepped Worker Housing & Civic Administration Terraces (X = +560..+780m, Z = +7.2m!)
    sb.add("gw_access_ramp_12m", 548.0, 0.0, tz1, 0.0)
    sb.add_road_strip_x(0.0, [568.0, 584.0, 600.0, 616.0, 632.0, 648.0, 664.0, 680.0, 696.0], z=tz2, style="civic" if is_civic else "boardwalk")
    for tx, ty in (
        (600.0, -96.0), (656.0, -96.0), (712.0, -80.0),
        (600.0,  96.0), (656.0,  96.0), (712.0,  80.0),
        (736.0,   0.0),
    ):
        sb.add("gw_concrete_terrace_pad_24m", tx, ty, tz2, 0.0)
    if is_civic:
        sb.add("mc6_double_wide_civic_plaza_hall_72m", 736.0, 0.0, tz2, -90.0, scale=0.62)
    else:
        sb.add("st2_trade_guildhall_32m", 736.0, 0.0, tz2, -90.0, scale=1.18)
        sb.add("ard_atmo_sensor_spire_34m", 772.0, 0.0, tz2, 0.0, scale=1.40)
    for hx, hy in ((600.0, -96.0), (656.0, -96.0), (600.0, 96.0), (656.0, 96.0)):
        sb.add("st2_arcade_townhouse_wide_20m" if is_civic else "ard_crew_habitat_terrace_18m", hx, hy, tz2, -90.0)
    sb.add("ard_cantilever_biolab_interior_24m", 712.0, 80.0, tz2, -90.0)
    sb.add("ard_field_supply_depot_16m", 712.0, -80.0, tz2, -90.0)

    # 5. Connected Walk-Net across ALL 7-8 Coastal Berths -> Container Terminal -> Refinery -> Worker Quarter!
    if eight_pads:
        sb.add_walk("all_8_offshore_piers", [
            (-484.0, -247.0, 0.6), (-484.0, -209.0, 0.6), (-384.0, -192.0, 0.0),
            (-484.0, -95.0, 0.6), (-484.0, -57.0, 0.6), (-384.0, 0.0, 0.0),
            (-484.0, 57.0, 0.6), (-484.0, 95.0, 0.6), (-384.0, 0.0, 0.0),
            (-384.0, 192.0, 0.0), (-484.0, 209.0, 0.6), (-484.0, 247.0, 0.6),
        ])
    else:
        sb.add_walk("all_7_harbor_berths", [
            (-484.0, -227.0, 0.6), (-484.0, -189.0, 0.6), (-384.0, -192.0, 0.0), (-384.0, 0.0, 0.0),
            (-476.0, -52.0, 0.8), (-476.0, 0.0, 0.8), (-476.0, 52.0, 0.8), (-384.0, 0.0, 0.0),
            (-384.0, 192.0, 0.0), (-484.0, 189.0, 0.6), (-484.0, 227.0, 0.6),
        ])
    sb.add_walk("quay_to_refinery_and_worker_terraces", [
        (-384.0, 0.0, 0.0), (-192.0, 0.0, 0.0), (-96.0, 0.0, 0.0),
        (-96.0, -96.0, 0.0), tuple(cargo_dw_s["pad_spawn"]), (-96.0, -96.0, 0.0), (-96.0, 0.0, 0.0),
        (-96.0, 96.0, 0.0), tuple(cargo_dw_n["pad_spawn"]), (-96.0, 96.0, 0.0), (-96.0, 0.0, 0.0),
        (0.0, 0.0, 0.0), (128.0, 0.0, 0.0),
        (150.0, 0.0, 1.8), (216.0, 0.0, tz1 + 0.1), (480.0, 0.0, tz1),
        (548.0, 0.0, 5.4), (600.0, 0.0, tz2), (710.0, 0.0, tz2),
    ])
    sb.add_walk("deepwater_twin_smelter_bastions", [
        (216.0, 0.0, tz1 + 0.1), (190.0, 0.0, tz1), (190.0, -214.0, tz1), tuple(smelt_ps_s["pad_spawn"]),
        (190.0, -214.0, tz1), (190.0, 0.0, tz1), (190.0, 214.0, tz1), tuple(smelt_ps_n["pad_spawn"]),
    ])

    for role, pt, fac, note in (
        ("dock_master", (-404.0, -192.0, 0.4), (-1, 0, 0), "South deepwater pier master"),
        ("dock_master", (-404.0,  192.0, 0.4), (-1, 0, 0), "North deepwater pier master"),
        ("guard", (-352.0, -8.0, 0.0), (-1, 0, 0), "West customs arch guard"),
        ("leader", (-160.0, 232.0, 0.2), (0, -1, 0), "Port refinery superintendent"),
        ("trader", (-160.0, -234.0, 0.1), (0, 1, 0), "Deepwater trade exchange broker"),
        ("worker", (-280.0, 52.0, 0.1), (1, 0, 0), "Sorting terminal crane chief"),
        ("worker", (216.0, 0.0, tz1 + 0.1), (1, 0, 0), "Smelter furnace operator"),
        ("mechanic", (400.0, 0.0, tz1), (1, 0, 0), "Cryo tank farm engineer"),
        ("leader", (704.0, 0.0, tz2), (-1, 0, 0), "Port authority commissioner"),
    ):
        sb.add_npc(role, pt, fac, "stand", note)

    sb.add_player_spot("arrivals", (-372.0, 0.0, 0.1), (1.0, 0.0, 0.0), "Deepwater quay facing 150m Cracker Stacks")
    for lx, ly, lz in ((-476.0, 0.0, 22.0), (-192.0, 0.0, 18.0), (320.0, 0.0, tz1 + 48.0), (700.0, 0.0, tz2 + 20.0)):
        sb.add_light((lx, ly, lz), (1.0, 0.86, 0.62), 340000.0, 96.0)
    return sb


# ---------------------------------------------------------------------------
# 4E. ALPINE CLOUD MOUNTAINSIDE MILITARY CITADEL — CLOUDSPIRE GARRISON
# ---------------------------------------------------------------------------
CLOUDSPIRE_GARRISON_SPEC: dict[str, Any] = {
    "site_id": "cloudspire_garrison",
    "index": 51,
    "title": "Cloudspire Garrison",
    "region": "Ironspine High Cloudwall",
    "lore": (
        "Three-tier Concord alpine mountain fortress carved straight into a 2,550-3,200 m granite ridge "
        "inside Arden's volumetric cloud deck: twin cantilevered 84 m carrier launch arms jutting over "
        "the misty canyon abyss on cliff-anchored steel truss pylons, enterable armored hangar monolith, "
        "stepped mid-slope munitions/barracks/AA terraces linked by an armored grand stairway and live "
        "5-stop alpine cliff funicular (0 -> +48 m), crowned by an enterable Summit Command Citadel, "
        "flanking orbital railgun barbettes, and red-strobe radar spire piercing the cloud sea."
    ),
    "size_tier": "Medium",
    "tier": "medium",
    "visual_theme": "heavy_steel_concrete",
    "archetype": "alpine_cloud_garrison",
    "town_kind": "military",
    "faction": "Concord",
    "biome_target": "alpine_cloud_ridge",
    "flat_r": 185.0,
    "blend_r": 95.0,
    "pad_count": 2,
    "wealth": "Prosperous",
    "seed": 4251,
    "map_color": [0.92, 0.56, 0.30],
}


def build_alpine_cloud_garrison(reg: RegistryIndex, spec: dict[str, Any]) -> HeroSiteBuilder:
    """Cloudspire Garrison: Dramatic 3-tier alpine military citadel clinging to a 2,550-3,200 m mountainside.

    Local coordinate contract (oriented downhill by SpaceGameMode's `alpine_cloud_ridge` selector):
      - `-Y` = DOWNHILL over the open volumetric cloud canyon (sheer granite drop-off -> auto steel truss pylons!)
      - `+Y` = UPHILL climbing a 18-34 deg alpine granite ridge crest (+12 m per stepped fortress tier!)
      - `+-X` = ALONG-RIDGE flanks

    Tiers:
      - Tier 1 (Z =  0.0 m, Y = -88..+46 m): Twin cantilevered 84 m carrier launch arms + enterable Hangar Monolith
      - Tier 2A (Z = +12.0 m, Y = +54..+78 m): Forward Munitions & Logistics Bunker + cover barricades
      - Tier 2B (Z = +24.0 m, Y = +92..+116 m): Alpine Barracks & Medbay Deck + cantilevered observation catwalk
      - Tier 2C (Z = +36.0 m, Y = +132..+156 m): Upper Defensive Curtain Wall & AA Flak Apron
      - Tier 3  (Z = +48.0 m..+106.8 m, Y = +170..+202 m): Summit Command Citadel, Orbital Railgun Barbettes & Radar Spire
    Vertical Circulation:
      - West Armored Grand Alpine Stairway (X = -48 m, 12 flights x 4.0 m rise = +48.0 m, 100% BFS walkable!)
      - East 5-Stop Interactive Mountain Funicular / Cliff Lift Tower (X = +46 m, Y = +52 m, Z = 0 -> 12 -> 24 -> 36 -> 48 m!)
    """
    sb = HeroSiteBuilder(reg, spec)
    intr = "native_temperate_interior"
    sb.approach = {
        "point": [-220.0, -340.0, 145.0],
        "facing": [0.46, 0.80, -0.38],
        "note": "Dramatic low-cloud canyon approach rising toward Cloudspire Garrison's cantilevered launch arms",
    }

    # =========================================================================
    # TIER 1 (Z = 0.0 m): TWIN CANTILEVERED LAUNCH ARMS + LOWER HANGAR MONOLITH
    # =========================================================================
    # Cloudspire Garrison is a manually placed hero mountainside base: disable automatic pylon scatter
    # and author explicit centered steel-truss support pylons strictly along the exact longitudinal
    # centerline of BOTH cantilevered flight ramps (`CLOUDSPIRE ALPHA` at X=-32 m, `CLOUDSPIRE BRAVO`
    # at X=+32 m), strictly inset inside the full-width solid deck belly (Y = -4..-68 m; prow tapers
    # from -68..-88 m) so ZERO pylons ever protrude past tapered deck corners or hold up empty air!
    sb.auto_support_pylons = False
    for ax, pname, pnote in (
        (-32.0, "CLOUDSPIRE ALPHA", "Port cantilevered cloud-canyon launch arm"),
        (32.0, "CLOUDSPIRE BRAVO", "Starboard cantilevered cloud-canyon launch arm"),
    ):
        sb.add("m45_single_wide_carrier_arm_84m", ax, -4.0, 0.0, 0.0)
        for py in (-32.0, -48.0, -64.0):
            sb.add_support_pylon(ax, py, deck_z=-3.2, width_m=10.0, yaw_deg=0.0)
        sb.add_pad(pname, (ax, -56.0, 0.12), (0.0, -1.0, 0.0), 26.0, 260.0, pnote)
        sb.add("mc3_blast_deflector_16m", ax, -20.0, 0.08, 180.0)
        # Edge strobe bollards along the cantilevered arm deck rails
        for sy in (-18.0, -36.0, -56.0, -76.0, -84.0):
            sb.add("mk_deck_strobe_bollard", ax - 11.4, sy, 0.14, 0.0)
            sb.add("mk_deck_strobe_bollard", ax + 11.4, sy, 0.14, 0.0)
        # Flight-deck GSE near the arm root (safely outside the 13 m pad radius)
        sb.add("mkh_cryo_fuel_cart", ax + (9.0 if ax < 0 else -9.0), -12.0, 0.12, 90.0 if ax < 0 else -90.0)
        sb.add("mkh_mobile_boarding_gantry", ax + (-9.0 if ax < 0 else 9.0), -28.0, 0.12, 90.0 if ax < 0 else -90.0)

    # Lower Apron Concourse bridging both launch arms to the Armored Hangar Maw & East/West flanks
    for tx in (-48.0, -24.0, 0.0, 24.0, 48.0):
        sb.add("gw_concrete_terrace_pad_24m", tx, -6.0, 0.0, 0.0)
    # West stair-access apron & East lift-access apron (kept cleanly outside hangar monolith interior!)
    for ty in (18.0, 40.0):
        sb.add("gw_concrete_terrace_pad_24m", -56.0, ty, 0.0, 0.0)
        sb.add("gw_concrete_terrace_pad_24m", 54.0, ty, 0.0, 0.0)
    # Cliff-edge retaining wall between the twin cantilevered arms overlooking the canyon drop-off
    for wx in (-12.0, 0.0, 12.0):
        sb.add("gw_retaining_embankment_wall_16m", wx, -16.0, 0.0, 180.0)
    # Apron defensive barricades & floodlight masts
    sb.add("m45_outpost_barricade_16m", 0.0, -14.5, 0.0, 180.0)
    sb.add("mc3_deck_gantry_flood_mast", -52.0, -12.0, 0.0, 135.0)
    sb.add("mc3_deck_gantry_flood_mast", 52.0, -12.0, 0.0, -135.0)
    sb.add("mc3_fuel_coolant_farm_16m", 56.0, 14.0, 0.0, -90.0)
    sb.add("cg1_iso_freight_pod_cluster_16m", 56.0, 32.0, 0.0, 0.0)

    # Enterable Armored Hangar Monolith tucked solidly into the mountain flank (Y = +24 m, maw faces -Y!)
    hangar_origin = (4.0, 24.0, 0.0)
    sb.add("m45_garrison_hangar_monolith", hangar_origin[0], hangar_origin[1], hangar_origin[2], 0.0, scale=1.0)
    ct_x, ct_y, ct_z = oic._xform_pt((-17.5, 9.5, 8.0), hangar_origin, 0.0)
    sb.add("m45_garrison_control_tower_32m", ct_x, ct_y, ct_z, 0.0, scale=1.0, emit_clear_box=False)
    gar_int = oic.compose_outpost_interior(
        "shell_garrison_hangar_monolith", origin=hangar_origin, yaw_deg=0.0, variant_seed=3
    )
    assert gar_int["validation"]["passed"], f"Cloudspire lower hangar interior failed: {gar_int['validation']}"
    oic.emit_site_v2_records(sb, gar_int, pal=intr, tag="cloudspire_lower_hangar", emit_clear_box=False)

    # =========================================================================
    # TIER 2A (Z = +12.0 m, Y = +54..+78 m): FORWARD MUNITIONS & LOGISTICS BUNKER
    # =========================================================================
    z2a = 12.0
    # Uphill retaining wall holding back Tier 2A from the Tier 1 hangar flank
    for wx in (-32.0, -16.0, 0.0, 16.0, 32.0):
        sb.add("gw_retaining_embankment_wall_16m", wx, 52.0, z2a, 180.0)
    # Concrete terrace pads (leave center bunker interior footprint (-24..+4, +56..+78) free of curbs!)
    for tx in (-42.0, 16.0, 38.0):
        sb.add("gw_concrete_terrace_pad_24m", tx, 66.0, z2a, 0.0)
    sb.add("gw_concrete_terrace_pad_12m", -12.0, 56.0, z2a, 0.0)
    sb.add("gw_concrete_terrace_pad_12m", 0.0, 56.0, z2a, 0.0)

    # Enterable Forward Command & Munitions Bunker (`m45_outpost_command_bunker` + full `oic` interior!)
    bunker_origin = (-12.0, 68.0, z2a)
    sb.add("m45_outpost_command_bunker", bunker_origin[0], bunker_origin[1], bunker_origin[2], 0.0, scale=1.0)
    bunk_int = oic.compose_outpost_interior(
        "shell_outpost_command_bunker", origin=bunker_origin, yaw_deg=0.0, variant_seed=2
    )
    assert bunk_int["validation"]["passed"], f"Cloudspire Tier 2A bunker interior failed: {bunk_int['validation']}"
    oic.emit_site_v2_records(sb, bunk_int, pal=intr, tag="cloudspire_tier2a_bunker", emit_clear_box=False)

    # Munitions & Logistics Staging Yard + Tier-3 Deployable Cover Barricades along the cliff parapet
    sb.add("cg1_iso_freight_pod_cluster_16m", 20.0, 68.0, z2a, 0.0)
    sb.add("mk_cryo_sphere_cluster", 34.0, 66.0, z2a, 90.0)
    sb.add("mk_cryo_sphere_cluster", 34.0, 72.0, z2a, 90.0)
    for bx in (-34.0, -24.0, 8.0, 18.0, 28.0):
        sb.add("mkh_deployable_cover_barricade", bx, 54.0, z2a, 180.0)
    sb.add("m45_outpost_barricade_16m", -36.0, 54.5, z2a, 180.0)
    sb.add("mc3_deck_gantry_flood_mast", 36.0, 56.0, z2a, -145.0)

    # =========================================================================
    # TIER 2B (Z = +24.0 m, Y = +92..+116 m): ALPINE BARRACKS, MEDBAY & CANTILEVER CATWALK
    # =========================================================================
    z2b = 24.0
    for wx in (-32.0, -16.0, 0.0, 16.0, 32.0):
        sb.add("gw_retaining_embankment_wall_16m", wx, 90.0, z2b, 180.0)
    for tx in (-38.0, -14.0, 14.0, 38.0):
        sb.add("gw_concrete_terrace_pad_24m", tx, 104.0, z2b, 0.0)

    # Alpine Barracks & Enterable Medbay Deck
    sb.add("ard_crew_habitat_terrace_18m", -22.0, 106.0, z2b, 180.0)
    sb.add("ard_cantilever_biolab_interior_24m", 16.0, 106.0, z2b, 180.0)
    sb.add("mkl_medbay_scanner_bed", 11.0, 106.0, z2b + 0.10, 0.0, pal=intr)
    sb.add("mkl_medbay_scanner_bed", 21.0, 106.0, z2b + 0.10, 0.0, pal=intr)

    # Cantilevered Steel Observation Catwalk overlooking the twin launch arms & volumetric clouds below!
    for cx in (-32.0, -24.0, -16.0, -8.0, 0.0, 8.0, 16.0, 24.0, 32.0, 40.0):
        sb.add("gw_metal_walkway_deck_8m", cx, 87.5, z2b, 0.0)
    sb.add("gw_metal_walkway_deck_8m", -18.0, 92.0, z2b, 90.0)
    sb.add("gw_metal_walkway_deck_8m", 16.0, 92.0, z2b, 90.0)
    for bx in (-26.0, -4.0, 26.0):
        sb.add("mkh_deployable_cover_barricade", bx, 89.2, z2b, 180.0)

    # =========================================================================
    # TIER 2C (Z = +36.0 m, Y = +132..+156 m): UPPER CURTAIN WALL & AA FLAK APRON
    # =========================================================================
    z2c = 36.0
    for wx in (-32.0, -16.0, 0.0, 16.0, 32.0):
        sb.add("gw_retaining_embankment_wall_16m", wx, 130.0, z2c, 180.0)
    for tx in (-38.0, -14.0, 14.0, 38.0):
        sb.add("gw_concrete_terrace_pad_24m", tx, 144.0, z2c, 0.0)

    # Defensive Curtain Wall Bastions + Twin AA Flak / Railgun Emplacements aiming straight over the clouds!
    sb.add("mc3_garrison_block_16m", -34.0, 148.0, z2c, 0.0)
    sb.add("mc3_garrison_block_16m", 34.0, 148.0, z2c, 0.0)
    sb.add("mc3_orbital_railgun_turret", -18.0, 140.0, z2c, 0.0)
    sb.add("mc3_orbital_railgun_turret", 18.0, 140.0, z2c, 0.0)
    for bx in (-16.0, 0.0, 16.0):
        sb.add("m45_outpost_barricade_16m", bx, 132.0, z2c, 180.0)
    for bx in (-28.0, -6.0, 6.0, 28.0):
        sb.add("mkh_deployable_cover_barricade", bx, 135.5, z2c, 180.0)
    sb.add("mc3_deck_gantry_flood_mast", -38.0, 134.0, z2c, 150.0)
    sb.add("mc3_deck_gantry_flood_mast", 38.0, 134.0, z2c, -150.0)

    # =========================================================================
    # TIER 3 (Z = +48.0 m .. +106.8 m, Y = +170..+202 m): SUMMIT COMMAND CITADEL & RADAR SPIRE
    # =========================================================================
    z3 = 48.0
    for wx in (-36.0, -20.0, -4.0, 12.0, 28.0, 44.0):
        sb.add("gw_retaining_embankment_wall_16m", wx, 168.0, z3, 180.0)
    # Terrace apron pads (keep center monolith interior (-16..+16, +171..+197) clear of curbs!)
    for tx in (-42.0, 42.0):
        sb.add("gw_concrete_terrace_pad_24m", tx, 184.0, z3, 0.0)
    for tx in (-22.0, 0.0, 22.0):
        sb.add("gw_concrete_terrace_pad_12m", tx, 173.0, z3, 0.0)
    sb.add("gw_concrete_terrace_pad_12m", 24.0, 194.0, z3, 0.0)

    # Enterable 56 m Summit Command Citadel Monolith + 360-deg Glass HQ Bridge perched at Z = +92 m!
    summit_origin = (0.0, 186.0, z3)
    sb.add("m45_command_monolith_56m", summit_origin[0], summit_origin[1], summit_origin[2], 0.0, scale=1.0)
    sum_int = oic.compose_outpost_interior(
        "shell_command_monolith_56m", origin=summit_origin, yaw_deg=0.0, variant_seed=1
    )
    assert sum_int["validation"]["passed"], f"Cloudspire Summit Command Monolith interior failed: {sum_int['validation']}"
    oic.emit_site_v2_records(sb, sum_int, pal=intr, tag="cloudspire_summit_citadel", emit_clear_box=False)

    # Flanking Heavy Orbital Railgun Barbettes guarding the ridge crest
    sb.add("m4_orbital_railgun_barbette", -38.0, 182.0, z3, 0.0)
    sb.add("m4_orbital_railgun_barbette", 38.0, 182.0, z3, 0.0)

    # Tall Red-Strobe Alpine Radar / Comms Spire gleaming above the cloud deck (Z = +48 -> +82.5 m)
    sb.add("ard_atmo_sensor_spire_34m", 24.0, 194.0, z3, 0.0)
    sb.add("m45_outpost_barricade_16m", -22.0, 170.5, z3, 180.0)
    sb.add("m45_outpost_barricade_16m", 22.0, 170.5, z3, 180.0)

    # =========================================================================
    # VERTICAL CIRCULATION 1: WEST ARMORED GRAND ALPINE STAIRWAY (X = -48.0 m)
    # 12 flights x 4.0 m rise = 48.0 m continuous climb (100% BFS walkable, slope 0.333!)
    # =========================================================================
    stair_x = -48.0
    stair_runs = [
        (0.0, 18.0),    # Tier 1  (Z= 0 -> 12 m): Y = +18 -> +54 m
        (12.0, 58.0),   # Tier 2A (Z=12 -> 24 m): Y = +58 -> +94 m
        (24.0, 98.0),   # Tier 2B (Z=24 -> 36 m): Y = +98 -> +134 m
        (36.0, 138.0),  # Tier 2C (Z=36 -> 48 m): Y = +138 -> +174 m
    ]
    for z_base, y_start in stair_runs:
        for fl in range(3):
            y_mid = y_start + 6.0 + fl * 12.0
            z_fl = z_base + fl * 4.0
            sb.add("gw_concrete_grand_stairs_8m", stair_x, y_mid, z_fl, 90.0)
        # Concrete landing pad connecting each run top to the next tier
        z_top = z_base + 12.0
        y_top = y_start + 36.0
        sb.add("gw_concrete_terrace_pad_12m", stair_x, y_top + 2.0, z_top, 0.0)

    # =========================================================================
    # VERTICAL CIRCULATION 2: EAST 5-STOP ALPINE CLIFF FUNICULAR / ELEVATOR SHAFT
    # X = +48.0 m, Y = +52.0 m, Z = 0 -> +12 -> +24 -> +36 -> +48 m
    # With stepped armored skybridge viaducts shooting straight back into each mountain tier!
    # =========================================================================
    fun_x, fun_y = 48.0, 52.0
    for z_seg in range(0, 52, 4):
        part_id = "oim_elevator_shaft_modular_4m" if z_seg in (0, 12, 24, 36, 48) else "oim_elevator_shaft_riser_4m"
        sb.add(part_id, fun_x, fun_y, float(z_seg), 180.0, pal=intr)

    # Stepped skybridge decks linking the vertical cliff lift shaft (+Y exit at Y = +54 m) to each tier!
    # Stop 0 (Z=0): Tier 1 East Apron link (Y = +50 -> +40 m via front vestibule, or Y = +54 -> +42 along X=+48)
    sb.add("gw_metal_walkway_deck_8m", fun_x, 46.0, 0.0, 90.0)
    # Stop 1 (Z=12): Tier 2A Bunker Terrace link (Y = +54 -> +64 m)
    sb.add("gw_metal_walkway_deck_8m", fun_x, 58.0, 12.0, 90.0)
    # Stop 2 (Z=24): Tier 2B Barracks Skybridge (Y = +54 -> +94 m = 40 m)
    for sy in (62.0, 78.0):
        sb.add("mc3_armored_skybridge_16m", fun_x, sy, 24.0, 90.0)
    sb.add("gw_metal_walkway_deck_8m", fun_x, 90.0, 24.0, 90.0)
    # Stop 3 (Z=36): Tier 2C AA Curtain Wall Skybridge (Y = +54 -> +134 m = 80 m)
    for sy in (62.0, 78.0, 94.0, 110.0, 126.0):
        sb.add("mc3_armored_skybridge_16m", fun_x, sy, 36.0, 90.0)
    # Stop 4 (Z=48): Tier 3 Summit Command Citadel Skybridge (Y = +54 -> +174 m = 120 m)
    for sy in (62.0, 78.0, 94.0, 110.0, 126.0, 142.0, 158.0):
        sb.add("mc3_armored_skybridge_16m", fun_x, sy, 48.0, 90.0)
    sb.add("gw_metal_walkway_deck_8m", fun_x, 170.0, 48.0, 90.0)

    # Register live interactive 5-stop FElevatorRuntime for the Alpine Mountain Funicular!
    fun_stop_defs = [
        (0, "L1 LAUNCH ARMS & HANGAR", 0.0),
        (1, "L2 MUNITIONS BUNKER (+12m)", 12.0),
        (2, "L3 BARRACKS & CATWALK (+24m)", 24.0),
        (3, "L4 AA FLAK APRON (+36m)", 36.0),
        (4, "L5 SUMMIT CITADEL (+48m)", 48.0),
    ]
    fun_stops = []
    fun_panels = []
    fun_links = []
    for fidx, flabel, fz in fun_stop_defs:
        portal_y = fun_y - 2.0 if fz == 0.0 else fun_y + 2.0
        facing = [0.0, -1.0, 0.0] if fz == 0.0 else [0.0, 1.0, 0.0]
        panel_y = fun_y - 2.04 if fz == 0.0 else fun_y + 2.04
        fun_stops.append({
            "floor_idx": fidx,
            "label": flabel,
            "z_m": fz,
            "door_facing": facing,
            "portal_pos": [fun_x, portal_y, fz],
        })
        fun_panels.append({
            "floor_idx": fidx,
            "label": flabel,
            "pos": [fun_x - 1.48, panel_y, fz + 1.38],
            "facing": facing,
        })
        fun_links.append([[fun_x, portal_y, fz], [fun_x, fun_y, fz]])
    for i in range(len(fun_stop_defs) - 1):
        fun_links.append([
            [fun_x, fun_y, fun_stop_defs[i][2]],
            [fun_x, fun_y, fun_stop_defs[i + 1][2]],
        ])
    sb.add_elevator({
        "shaft_id": "elev_cloudspire_alpine_funicular",
        "domain": "site",
        "style": "military_armored",
        "shaft_part_id": "oim_elevator_shaft_modular_4m",
        "cab_part_id": "oim_elevator_cab_interactive",
        "cab_ue_static_mesh": "/Game/Art/Modular/OutpostInteriorMilitaryKit/SM_oim_elevator_cab_interactive.SM_oim_elevator_cab_interactive",
        "cab_size_m": [2.9, 2.9, 3.1],
        "speed_mps": 6.5,
        "stops_z_m": [s[2] for s in fun_stop_defs],
        "stops": fun_stops,
        "cab_pos": [fun_x, fun_y, 0.0],
        "cab_yaw_deg": 180.0,
        "call_panels": fun_panels,
        "walk_links": fun_links,
    })

    # =========================================================================
    # 100% BFS-CONNECTED WALK-NET (ZERO CLIFF DROPS, ZERO MID-AIR DIAGONALS!)
    # =========================================================================
    # Tier 1: Twin Launch Arms <-> Flight Apron <-> Lower Hangar Interior <-> West Stairs <-> East Funicular
    sb.add_walk("tier1_launch_arms_and_apron", [
        (-32.0, -56.0, 0.12), (-32.0, -28.0, 0.10), (-32.0, -6.0, 0.0),
        (0.0, -6.0, 0.0), tuple(gar_int["pad_spawn"]), (0.0, -6.0, 0.0),
        (32.0, -6.0, 0.0), (32.0, -28.0, 0.10), (32.0, -56.0, 0.12),
    ])
    sb.add_walk("tier1_west_and_east_wings", [
        (-32.0, -6.0, 0.0), (-48.0, -6.0, 0.0), (-48.0, 18.0, 0.0),
    ])
    sb.add_walk("tier1_east_funicular_approach", [
        (32.0, -6.0, 0.0), (48.0, -6.0, 0.0), (48.0, 42.0, 0.0), (fun_x, fun_y - 2.0, 0.0),
    ])

    # West Grand Alpine Stairway (mid-flight subdivided 2.0 m / 6.0 m steps -> 0 cliff/wrap/steep edges!)
    stair_pts: list[tuple[float, float, float]] = [(-48.0, 16.0, 0.0), (-48.0, 18.0, 0.0)]
    for z_base, y_start in stair_runs:
        if math.dist(stair_pts[-1], (stair_x, y_start, z_base)) > 0.1:
            stair_pts.append((stair_x, y_start, z_base))
        for fl in range(3):
            y0 = y_start + fl * 12.0
            z0 = z_base + fl * 4.0
            stair_pts.append((stair_x, y0 + 6.0, z0 + 2.0))
            stair_pts.append((stair_x, y0 + 12.0, z0 + 4.0))
    sb.add_walk("west_grand_alpine_stairway", stair_pts)

    # Tier 2A (Z=+12): West Stair Landing <-> Forward Bunker Interior <-> East Funicular Stop 1
    sb.add_walk("tier2a_bunker_terrace", [
        (-48.0, 54.0, z2a), (-32.0, 56.0, z2a), (-12.0, 56.0, z2a),
        tuple(bunk_int["pad_spawn"]), (-12.0, 56.0, z2a),
        (20.0, 56.0, z2a), (fun_x, 56.0, z2a), (fun_x, fun_y + 2.0, z2a),
    ])
    # Tier 2B (Z=+24): West Stair Landing <-> Observation Catwalk & Barracks/Medbay <-> East Funicular Skybridge
    sb.add_walk("tier2b_barracks_and_catwalk", [
        (-48.0, 94.0, z2b), (-32.0, 87.5, z2b), (-18.0, 87.5, z2b), (-18.0, 96.0, z2b),
        (-18.0, 87.5, z2b), (16.0, 87.5, z2b), (16.0, 104.0, z2b + 0.1),
        (16.0, 87.5, z2b), (fun_x, 90.0, z2b), (fun_x, fun_y + 2.0, z2b),
    ])
    # Tier 2C (Z=+36): West Stair Landing <-> AA Flak Curtain Wall <-> East Funicular Skybridge
    sb.add_walk("tier2c_aa_flak_apron", [
        (-48.0, 134.0, z2c), (-24.0, 136.0, z2c), (0.0, 136.0, z2c),
        (24.0, 136.0, z2c), (fun_x, 134.0, z2c), (fun_x, fun_y + 2.0, z2c),
    ])
    # Tier 3 (Z=+48): West Stair Landing <-> Summit Command Monolith Interior <-> Barbettes <-> East Funicular Skybridge
    sb.add_walk("tier3_summit_citadel_crest", [
        (-48.0, 174.0, z3), (-28.0, 173.0, z3), (0.0, 173.0, z3),
        tuple(sum_int["pad_spawn"]), (0.0, 173.0, z3),
        (24.0, 173.0, z3), (fun_x, 172.0, z3), (fun_x, fun_y + 2.0, z3),
    ])
    # Vertical elevator shaft walk links for the 5-stop Alpine Funicular
    for i in range(len(fun_stop_defs)):
        fz = fun_stop_defs[i][2]
        py = fun_y - 2.0 if fz == 0.0 else fun_y + 2.0
        sb.add_walk(f"funicular_portal_l{i}", [(fun_x, py, fz), (fun_x, fun_y, fz)])
    for i in range(len(fun_stop_defs) - 1):
        sb.add_walk(
            f"funicular_shaft_{i}_{i+1}",
            [(fun_x, fun_y, fun_stop_defs[i][2]), (fun_x, fun_y, fun_stop_defs[i + 1][2])],
        )

    # =========================================================================
    # NPC GARRISON PERSONNEL, PLAYER SPOTS & WARM AMBER / RED STROBE LIGHTING
    # =========================================================================
    for role, pt, fac, note in (
        ("dock_master", (-24.0, -10.0, 0.0), (0, -1, 0), "Port launch arm flight director"),
        ("mechanic", (24.0, -10.0, 0.0), (0, -1, 0), "Starboard launch arm deck chief"),
        ("guard", (-6.0, -12.0, 0.0), (0, -1, 0), "Lower canyon parapet sentinel"),
        ("guard", (44.0, 44.0, 0.0), (0, -1, 0), "Alpine cliff lift operator"),
        ("guard", (-28.0, 56.0, z2a), (0, -1, 0), "Tier 2A munitions bunker guard"),
        ("worker", (18.0, 58.0, z2a), (0, -1, 0), "Tier 2A ordnance quartermaster"),
        ("guard", (-8.0, 87.5, z2b), (0, -1, 0), "Tier 2B observation catwalk lookout"),
        ("worker", (16.0, 102.0, z2b + 0.1), (0, -1, 0), "Tier 2B alpine medbay corpsman"),
        ("guard", (-8.0, 136.0, z2c), (0, -1, 0), "Tier 2C AA flak battery spotter"),
        ("guard", (8.0, 136.0, z2c), (0, -1, 0), "Tier 2C railgun fire-control tech"),
        ("leader", (-6.0, 173.0, z3), (0, -1, 0), "Cloudspire summit garrison XO"),
        ("guard", (20.0, 173.0, z3), (0, -1, 0), "Summit radar & barbette guard"),
    ):
        sb.add_npc(role, pt, fac, "stand", note)

    sb.add_player_spot("arrivals", (-32.0, -34.0, 0.15), (0.0, -1.0, 0.0), "Port cantilevered launch arm overlooking cloud sea")
    sb.add_player_spot("summit_overlook", (0.0, 172.0, z3 + 0.1), (0.0, -1.0, 0.0), "Summit Command Citadel apron above the clouds")
    sb.add_player_spot("catwalk_vista", (0.0, 87.5, z2b + 0.1), (0.0, -1.0, 0.0), "Mid-slope cantilevered observation catwalk")

    # Warm amber/sodium floodlights contrasting cool alpine cloud mist + crimson summit aviation strobes!
    for lx, ly, lz, lum, rad in (
        (-32.0, -48.0, 10.0, 260000.0, 54.0),
        (32.0, -48.0, 10.0, 260000.0, 54.0),
        (0.0, -6.0, 14.0, 320000.0, 62.0),
        (4.0, 8.0, 14.0, 240000.0, 48.0),
        (0.0, 60.0, z2a + 10.0, 240000.0, 50.0),
        (0.0, 92.0, z2b + 10.0, 240000.0, 50.0),
        (0.0, 138.0, z2c + 12.0, 260000.0, 52.0),
        (0.0, 174.0, z3 + 14.0, 340000.0, 64.0),
        (fun_x, fun_y, 20.0, 190000.0, 42.0),
        (fun_x, fun_y, 44.0, 220000.0, 46.0),
    ):
        sb.add_light((lx, ly, lz), (1.0, 0.78, 0.44), lum, rad, kind="lamp")
    # Crimson aviation strobe beacons on summit citadel spire, radar mast & launch arm prows
    for bx, by, bz in (
        (0.0, 186.0, z3 + 59.5),
        (24.0, 194.0, z3 + 35.5),
        (-32.0, -85.0, 2.2),
        (32.0, -85.0, 2.2),
    ):
        sb.add_light((bx, by, bz), (1.0, 0.14, 0.08), 180000.0, 42.0, kind="beacon")

    return sb


def build_cloudspire_garrison_site() -> dict[str, Any]:
    """Generates Content/Places/cloudspire_garrison.json with explicit stepped alpine micro-grade terraces."""
    reg = RegistryIndex()
    sb = build_alpine_cloud_garrison(reg, CLOUDSPIRE_GARRISON_SPEC)
    doc = sb.to_dict()

    # Explicit PerFootprintMicroGrade stepped mountainside terraces (deliberately OMITTING the downhill
    # cantilevered launch arms at Y = -88..-12 m so the sheer granite cliff drops away underneath them
    # and the explicitly authored centered `support_pylons` plunge cleanly into the granite cliff!).
    doc["micro_grade_terraces"] = [
        {"name": "tier1_apron_and_hangar", "cx": 2.0, "cy": 18.0, "hx": 66.0, "hy": 30.0, "z": 0.0, "yaw": 0.0, "blend": 16.0, "cut_guard": True},
        {"name": "tier2a_bunker_terrace", "cx": 0.0, "cy": 66.0, "hx": 58.0, "hy": 16.0, "z": 12.0, "yaw": 0.0, "blend": 14.0, "cut_guard": True},
        {"name": "tier2b_barracks_terrace", "cx": 0.0, "cy": 104.0, "hx": 56.0, "hy": 16.0, "z": 24.0, "yaw": 0.0, "blend": 14.0, "cut_guard": True},
        {"name": "tier2c_aa_curtain_terrace", "cx": 0.0, "cy": 144.0, "hx": 56.0, "hy": 16.0, "z": 36.0, "yaw": 0.0, "blend": 14.0, "cut_guard": True},
        {"name": "tier3_summit_citadel", "cx": 0.0, "cy": 184.0, "hx": 56.0, "hy": 20.0, "z": 48.0, "yaw": 0.0, "blend": 18.0, "cut_guard": True},
    ]

    errs = validate_hero_site(doc, CLOUDSPIRE_GARRISON_SPEC, reg)
    if errs:
        print(f"\nCLOUDSPIRE VALIDATION FAILURES ({len(errs)}):", file=sys.stderr)
        for e in errs[:20]:
            print("  -", e, file=sys.stderr)
        sys.exit(1)

    out_path = PLACES_DIR / f"{doc['name']}.json"
    out_path.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    c = doc["counts"]
    print(
        f"  [OK] {doc['name']:20s} | {doc['size_tier']:6s} | {doc['visual_theme']:24s} | {doc['title']:24s} | "
        f"span={doc['bounds']['footprint_span_m']:6.1f}m | inst={c['instances']:3d} gw={c['groundworks_instances']:3d} "
        f"elev={c['elevators']} cb={c['clear_boxes']:3d} pads={c['pads']} embed={c['foundation_embed_m']:.1f}m"
    )
    return doc


HERO_BUILDERS = {
    # Tier 3: Medium (31..42, 380-680m, 3-4 pads)
    "medium_regional_town": build_medium_regional_town,
    "medium_mil_citadel": build_medium_mil_citadel,
    "medium_open_pit_mine": build_medium_open_pit_mine,
    "medium_coastal_refinery": build_medium_coastal_refinery,
    # Tier 4: TRUE Large (43..50, 950-1600m, 5-8 pads)
    "large_military_superbase": build_large_military_superbase,
    "large_open_pit_megamine": build_large_open_pit_megamine,
    "large_regional_megatown": build_large_regional_megatown,
    "large_deepwater_spaceport_refinery": build_large_deepwater_spaceport_refinery,
    # Alpine Cloud Hero Citadel
    "alpine_cloud_garrison": build_alpine_cloud_garrison,
}


# ===========================================================================
# 5. Strict Automated Validator + Canonical 50-Site Planetary Manifest Writer
# ===========================================================================

def validate_hero_site(doc: dict[str, Any], spec: dict[str, Any], reg: RegistryIndex) -> list[str]:
    errors: list[str] = []
    sid = doc["name"]
    size_tier = spec["size_tier"]
    arch = spec["archetype"]

    if doc.get("schema") != "spacegame_modular_site_v2":
        errors.append(f"{sid}: wrong schema {doc.get('schema')}")
    if doc.get("size_tier") != size_tier:
        errors.append(f"{sid}: missing/mismatched size_tier {doc.get('size_tier')} != {size_tier}")

    for path, pid in zip(doc.get("blocks", []), doc.get("block_part_ids", [])):
        if path not in reg.by_ue_path:
            errors.append(f"{sid}: mesh path missing from registry/groundworks/mine_pit: {path}")
        if pid in BANNED_PARTS:
            errors.append(f"{sid}: BANNED part '{pid}' detected!")
    for pal in doc.get("palette_names", []):
        if not pal.startswith("native_temperate_"):
            errors.append(f"{sid}: non-native palette '{pal}'")

    gw_parts = {pid for pid in doc.get("block_part_ids", []) if pid.startswith("gw_")}
    if len(gw_parts) < 4:
        errors.append(f"{sid}: expected >= 4 distinct groundworks modules, got {len(gw_parts)}")

    # Open-pit mines MUST use all 6 mine_pit_kit modules AND descend all the way to floor (-48m Medium / -144m Large)!
    if arch in ("medium_open_pit_mine", "large_open_pit_megamine"):
        mp_parts = {pid for pid in doc.get("block_part_ids", []) if pid.startswith("mp_")}
        if len(mp_parts) < 6:
            errors.append(f"{sid}: open-pit mine missing mine_pit_kit modules ({len(mp_parts)}/6: {sorted(mp_parts)})")
        min_walk_z = min((float(pt[2]) for path in doc.get("walks", []) for pt in path), default=0.0)
        req_z = -143.5 if arch == "large_open_pit_megamine" else -47.5
        if min_walk_z > req_z:
            errors.append(f"{sid}: open-pit walk-net does NOT descend to {req_z:.0f}m pit floor (min_z={min_walk_z:.1f}m)")

    # Large military citadels MUST use curated mountain Sherman modules & ZERO neon laser/skybeam sticks!
    if arch == "large_military_superbase":
        bpids = set(doc.get("block_part_ids", []))
        for req_part in ("m45_grand_bastion_monolith_320m", "m45_double_wide_carrier_arm_144m", "m45_command_monolith_56m"):
            if req_part not in bpids:
                errors.append(f"{sid}: missing curated Sherman mountain citadel part '{req_part}'")
        for forbidden_stick in ("mc3_skybeam_emitter_tower", "mc3_laser_approach_emitter", "m4_skybeam_monolith", "m4_laser_corridor_96m"):
            if forbidden_stick in bpids:
                errors.append(f"{sid}: forbidden laser/skybeam light stick '{forbidden_stick}' found on military citadel!")

    # Calibrated V3 scale bounds check!
    span = float(doc["bounds"]["footprint_span_m"])
    if arch == "alpine_cloud_garrison":
        lo_s, hi_s = 280.0, 345.0
    else:
        lo_s, hi_s = arden_atlas.SIZE_TIER_SPAN_BOUNDS[size_tier]
    if not (lo_s <= span <= hi_s):
        errors.append(f"{sid}: {size_tier} footprint span {span:.1f}m outside [{lo_s:.0f}..{hi_s:.0f}]m")

    if len(doc.get("clear_boxes", [])) < 40:
        errors.append(f"{sid}: expected >= 40 clear_boxes, got {len(doc.get('clear_boxes', []))}")
    if len(doc.get("pads", [])) != int(spec["pad_count"]):
        errors.append(f"{sid}: pad count {len(doc.get('pads', []))} != atlas {spec['pad_count']}")
    if len(doc.get("npc_spots", [])) < 8:
        errors.append(f"{sid}: expected >= 8 npc_spots, got {len(doc.get('npc_spots', []))}")

    # Pad cylinder obstruction check
    allowed_pad_tags = (
        "pad_apron", "starport_apron", "cargo_deck", "capital_pad", "quarry_cantilever_pad",
        "skyport_apron", "carrier_arm", "carrier_deck", "carrier_prow", "viaduct_pier",
        "pier_bent_tie", "harbor_seawall", "gw_concrete_terrace", "cantilever_deck",
        "cantilever_nose", "mp_pit_retaining_bench", "warren_truss", "maglock_deck_pit",
        "pipe_bundle", "gusset_node", "diag_blast_brace", "deck_curb", "deck_strobe",
        "floodlight_bank", "holo_sign",
    )
    pids = doc["block_part_ids"]
    for p in doc.get("pads", []):
        px, py, pr = float(p["x"]), float(p["y"]), float(p["radius"])
        for i, row in enumerate(doc["instances"]):
            pid = pids[int(row[0])]
            if any(tag in pid for tag in allowed_pad_tags):
                continue
            d = math.hypot(float(row[2]) - px, float(row[3]) - py)
            if d < pr - 1.0:
                errors.append(f"{sid}: instance {i} ({pid}) intrudes onto {p['name']} (dist={d:.1f}m < {pr-1.0:.1f}m)")

    # Connected Walk-Net BFS check (including vertical scaffolding descent into -48m pits!)
    walks = doc.get("walks", [])
    all_pts: list[tuple[float, float, float]] = []
    adj: list[list[int]] = []
    for path in walks:
        prev = None
        for pt in path:
            cur = len(all_pts)
            all_pts.append((float(pt[0]), float(pt[1]), float(pt[2])))
            adj.append([])
            if prev is not None:
                adj[prev].append(cur)
                adj[cur].append(prev)
            prev = cur
    for i in range(len(all_pts)):
        for j in range(i + 1, len(all_pts)):
            if math.dist(all_pts[i], all_pts[j]) <= 4.0:
                adj[i].append(j)
                adj[j].append(i)
    if all_pts:
        vis = {0}
        q: deque[int] = deque([0])
        while q:
            u = q.popleft()
            for v in adj[u]:
                if v not in vis:
                    vis.add(v)
                    q.append(v)
        if len(vis) != len(all_pts):
            errors.append(f"{sid}: disconnected walk-net ({len(vis)}/{len(all_pts)} waypoints reachable)")
        for p in doc.get("pads", []):
            ppt = (float(p["x"]), float(p["y"]), float(p["z"]))
            min_d = min(math.dist(ppt, wp) for wp in all_pts)
            if min_d > 2.5:
                errors.append(f"{sid}: pad {p['name']} disconnected from walk-net (dist={min_d:.1f}m)")

    embed = doc.get("counts", {}).get("foundation_embed_m", 0.0)
    if embed > -2.0:
        errors.append(f"{sid}: insufficient foundation skirt ({embed}m)")
    return errors


def build_all_hero_sites() -> list[dict[str, Any]]:
    reg = RegistryIndex()
    specs = [loc for loc in arden_atlas.ARDEN_ATLAS_50 if loc["owner_agent"] == "AgentB"]
    assert len(specs) == 20, f"Expected 20 AgentB sites (12 Medium + 8 Large), got {len(specs)}"

    PLACES_DIR.mkdir(parents=True, exist_ok=True)
    docs: list[dict[str, Any]] = []
    all_errors: list[str] = []
    fps: dict[str, str] = {}

    for spec in specs:
        sb = HERO_BUILDERS[spec["archetype"]](reg, spec)
        doc = sb.to_dict()
        all_errors.extend(validate_hero_site(doc, spec, reg))

        fp = hashlib.sha256(
            json.dumps([doc["blocks"], doc["instances"]], sort_keys=True).encode("utf-8")
        ).hexdigest()[:16]
        if fp in fps:
            all_errors.append(f"{doc['name']}: DUPLICATE layout identical to {fps[fp]}")
        fps[fp] = doc["name"]

        out_path = PLACES_DIR / f"{doc['name']}.json"
        out_path.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
        docs.append(doc)
        c = doc["counts"]
        print(
            f"  [OK] {doc['name']:12s} | {doc['size_tier']:6s} | {doc['visual_theme']:24s} | {doc['title']:32s} | "
            f"span={doc['bounds']['footprint_span_m']:6.1f}m | inst={c['instances']:3d} gw={c['groundworks_instances']:3d} "
            f"mp={c['mine_pit_instances']:2d} cb={c['clear_boxes']:3d} pads={c['pads']} embed={c['foundation_embed_m']:.1f}m"
        )

    if all_errors:
        print(f"\nVALIDATION FAILURES ({len(all_errors)}):", file=sys.stderr)
        for e in all_errors[:30]:
            print("  -", e, file=sys.stderr)
        sys.exit(1)

    return docs


def build_world_manifest() -> None:
    """Writes Content/Places/arden_world_manifest.json merging ALL 50 validated Arden V3 sites."""
    entries: list[dict[str, Any]] = []
    spans_by_tier: dict[str, list[float]] = {"Tiny": [], "Small": [], "Medium": [], "Large": []}
    for spec in arden_atlas.ARDEN_ATLAS_50:
        sid = spec["site_id"]
        site_file = PLACES_DIR / f"{sid}.json"
        assert site_file.exists(), f"Missing site JSON: {site_file}"
        doc = json.loads(site_file.read_text(encoding="utf-8"))
        span = float(doc["bounds"]["footprint_span_m"])
        stier = spec["size_tier"]
        spans_by_tier[stier].append(span)
        entries.append({
            "id": sid,
            "title": doc["title"],
            "subtitle": doc.get("subtitle") or spec["lore"],
            "kind": doc.get("archetype") or spec["archetype"],
            "archetype": spec["archetype"],
            "size_tier": stier,
            "tier": spec["tier"],
            "visual_theme": spec["visual_theme"],
            "biome_target": spec["biome_target"],
            "flat_radius_m": float(spec["flat_r"]),
            "blend_radius_m": float(spec["blend_r"]),
            "footprint_span_m": span,
            "seed": int(spec["seed"]),
            "map_color": spec["map_color"],
            "pads": len(doc.get("pads", [])),
            "npc_spots": len(doc.get("npc_spots", [])),
            "clear_boxes_count": len(doc.get("clear_boxes", [])),
            "groundworks_instances": int(doc.get("counts", {}).get("groundworks_instances", 0)),
            "mine_pit_instances": int(doc.get("counts", {}).get("mine_pit_instances", 0)),
            "stream_spawn_km": 16.0 if stier == "Large" else 14.0,
            "stream_despawn_km": 20.0 if stier == "Large" else 18.0,
        })

    all_spans = [e["footprint_span_m"] for e in entries]
    tier_summary = {
        k: {
            "count": len(v),
            "min_span_m": round(min(v), 1),
            "max_span_m": round(max(v), 1),
            "avg_span_m": round(sum(v) / len(v), 1),
        }
        for k, v in spans_by_tier.items()
    }
    alpine_hero_sites: list[dict[str, Any]] = []
    cs_path = PLACES_DIR / f"{CLOUDSPIRE_GARRISON_SPEC['site_id']}.json"
    if cs_path.exists():
        cs_doc = json.loads(cs_path.read_text(encoding="utf-8"))
        alpine_hero_sites.append({
            "id": CLOUDSPIRE_GARRISON_SPEC["site_id"],
            "title": cs_doc["title"],
            "subtitle": cs_doc.get("subtitle") or CLOUDSPIRE_GARRISON_SPEC["lore"],
            "kind": cs_doc.get("archetype") or CLOUDSPIRE_GARRISON_SPEC["archetype"],
            "archetype": CLOUDSPIRE_GARRISON_SPEC["archetype"],
            "size_tier": CLOUDSPIRE_GARRISON_SPEC["size_tier"],
            "tier": CLOUDSPIRE_GARRISON_SPEC["tier"],
            "visual_theme": CLOUDSPIRE_GARRISON_SPEC["visual_theme"],
            "biome_target": CLOUDSPIRE_GARRISON_SPEC["biome_target"],
            "flat_radius_m": float(CLOUDSPIRE_GARRISON_SPEC["flat_r"]),
            "blend_radius_m": float(CLOUDSPIRE_GARRISON_SPEC["blend_r"]),
            "footprint_span_m": float(cs_doc["bounds"]["footprint_span_m"]),
            "seed": int(CLOUDSPIRE_GARRISON_SPEC["seed"]),
            "map_color": CLOUDSPIRE_GARRISON_SPEC["map_color"],
            "pads": len(cs_doc.get("pads", [])),
            "npc_spots": len(cs_doc.get("npc_spots", [])),
            "clear_boxes_count": len(cs_doc.get("clear_boxes", [])),
            "groundworks_instances": int(cs_doc.get("counts", {}).get("groundworks_instances", 0)),
            "mine_pit_instances": int(cs_doc.get("counts", {}).get("mine_pit_instances", 0)),
            "elevators": len(cs_doc.get("elevators", [])),
            "stream_spawn_km": 16.0,
            "stream_despawn_km": 20.0,
        })

    manifest = {
        "schema": "arden_world_manifest_v3",
        "planet": "Arden",
        "visual_themes": ["concord_civic", "heavy_steel_concrete", "frontier_timber_concrete"],
        "stream_spawn_km": 14.0,
        "stream_despawn_km": 18.0,
        "min_separation_km": 11.0,
        "site_count": len(entries),
        "scale_stats": {
            "min_span_m": round(min(all_spans), 2),
            "max_span_m": round(max(all_spans), 2),
            "scale_ratio": round(max(all_spans) / min(all_spans), 2),
            "by_size_tier": tier_summary,
            "tiny_count": tier_summary["Tiny"]["count"],
            "small_count": tier_summary["Small"]["count"],
            "medium_count": tier_summary["Medium"]["count"],
            "large_count": tier_summary["Large"]["count"],
        },
        "sites": entries,
        "alpine_hero_sites": alpine_hero_sites,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    ss = manifest["scale_stats"]
    print(
        f"\n[arden_world_manifest] Wrote {MANIFEST_PATH} ({len(entries)} total Arden V3 sites + "
        f"{len(alpine_hero_sites)} alpine hero sites | "
        f"scale spread {ss['min_span_m']}m .. {ss['max_span_m']}m = {ss['scale_ratio']}x!)"
    )
    for k, ts in tier_summary.items():
        print(f"  {k:6s} ({ts['count']:2d} sites): {ts['min_span_m']:6.1f}m .. {ts['max_span_m']:6.1f}m (avg {ts['avg_span_m']:6.1f}m)")


def main() -> None:
    if "--cloudspire-only" in sys.argv:
        print("Building Cloudspire Garrison (alpine_cloud_ridge) + updating arden_world_manifest.json...")
        build_cloudspire_garrison_site()
        build_world_manifest()
        return
    print("Building 20 Arden V3 Medium & TRUE Large Locations (arden_loc_31 .. arden_loc_50) + Cloudspire Garrison...")
    build_all_hero_sites()
    build_cloudspire_garrison_site()
    build_world_manifest()


if __name__ == "__main__":
    main()
