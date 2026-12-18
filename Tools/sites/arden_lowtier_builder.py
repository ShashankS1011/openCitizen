#!/usr/bin/env python3
"""Builds & strictly validates all 34 Tiny Outpost (01..18) & Mid-Size Working Settlement (19..34)
Arden Locations (`Content/Places/arden_loc_01.json` .. `Content/Places/arden_loc_34.json`).

Overhaul v2 Architecture:
  - 4 Grounded Arden Themes (Arden Defense, Frontier Temperate, Heavy Industrial, Concord Civic)
    unified across the planet by our 12-module Engineered Groundworks Kit (`groundworks_kit`)
  - ZERO goofy Subnautica hydro pods / bubble villages
  - ZERO hardcoded fake conifer clusters (`ard_forest_conifer_hero_cluster`) — native UE5 biome
    trees, shrubs, rocks & grass flow organically up to and through every site!
  - Exact per-footprint `clear_boxes` (`[[x, y, z, hx, hy, hz, yaw], ...]`) wrapping ONLY physical
    buildings, landing pads, paved roads, concrete terraces, walkways, stairs, ramps & plazas!
  - Dramatic scale separation:
      * 18 Tiny Remote Outposts (01..18): 32–55 m footprint (0.5x old size!)
      * 16 Mid-Size Working Settlements (19..34): 115–205 m footprint

Usage:
    python3 Tools/sites/arden_lowtier_builder.py [--only arden_loc_01,arden_loc_19]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import random
import struct
import sys
from collections import deque
from pathlib import Path
from typing import Any

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(HERE))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import arden_atlas  # noqa: E402
import outpost_interiors_composer as oic  # noqa: E402

REGISTRY_PATH = os.path.join(PROJECT, "SourceAssets", "generated", "modular_master_registry.json")
GW_MANIFEST_PATH = os.path.join(
    PROJECT, "SourceAssets", "generated", "loc_kit", "groundworks_kit", "groundworks_kit_manifest.json"
)
MP_MANIFEST_PATH = os.path.join(
    PROJECT, "SourceAssets", "generated", "loc_kit", "mine_pit_kit", "mine_pit_kit_manifest.json"
)
MIL45_HERO_MANIFEST_PATH = os.path.join(
    PROJECT, "SourceAssets", "generated", "loc_kit", "military_v4_5", "military_v4_5_hero_manifest.json"
)
OIM_MANIFEST_PATH = os.path.join(
    PROJECT, "SourceAssets", "generated", "loc_kit", "outpost_interior_military_kit", "outpost_interior_military_kit_manifest.json"
)
OII_MANIFEST_PATH = os.path.join(
    PROJECT, "SourceAssets", "generated", "loc_kit", "outpost_interior_industrial_kit", "outpost_interior_industrial_kit_manifest.json"
)
OUT_DIR = os.path.join(PROJECT, "Content", "Places")

VALID_ROLES = {
    "dock_master", "trader", "bartender", "mechanic", "guard",
    "traveller", "worker", "farmer", "leader",
}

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

# Small micro-props do NOT punch foliage clear_boxes so natural ground detail flows around yard crates/lamps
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


# ==============================================================================
# 1. Registry Loader (Master Registry + Groundworks Kit Manifest + Real Bounds)
# ==============================================================================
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


class ModularRegistry:
    """Indexes every valid part_id -> UE5 StaticMesh path & real GLB bounds."""

    def __init__(
        self,
        reg_path: str = REGISTRY_PATH,
        gw_path: str = GW_MANIFEST_PATH,
        mp_path: str = MP_MANIFEST_PATH,
    ) -> None:
        self.part_to_ue: dict[str, str] = {}
        self.ue_to_part: dict[str, dict[str, Any]] = {}
        self.by_id: dict[str, dict[str, Any]] = {}

        with open(reg_path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        for kit in data["modular_kits"]:
            self._ingest_kit(kit["culture"], kit["ue_content_folder"], kit["parts"])

        if os.path.exists(gw_path):
            with open(gw_path, "r", encoding="utf-8") as fh:
                gw = json.load(fh)
            self._ingest_kit(
                gw.get("culture", "groundworks_kit"),
                gw.get("ue_content_folder", "/Game/Art/Modular/groundworks_kit"),
                gw.get("parts", gw.get("modules", [])),
            )
        else:
            raise FileNotFoundError(f"Missing groundworks manifest: {gw_path}")

        if os.path.exists(mp_path):
            with open(mp_path, "r", encoding="utf-8") as fh:
                mp = json.load(fh)
            self._ingest_kit(
                mp.get("culture", "mine_pit_kit"),
                mp.get("ue_content_folder", "/Game/Art/Modular/mine_pit_kit"),
                mp.get("parts", mp.get("modules", [])),
            )

        for extra_path, def_cult, def_folder in (
            (MIL45_HERO_MANIFEST_PATH, "military_v4_5", "/Game/Art/Modular/military_v4_5"),
            (OIM_MANIFEST_PATH, "outpost_interior_military_kit", "/Game/Art/Modular/OutpostInteriorMilitaryKit"),
            (OII_MANIFEST_PATH, "outpost_interior_industrial_kit", "/Game/Art/Modular/OutpostInteriorIndustrialKit"),
        ):
            if os.path.exists(extra_path):
                with open(extra_path, "r", encoding="utf-8") as fh:
                    ed = json.load(fh)
                self._ingest_kit(
                    ed.get("culture", def_cult),
                    ed.get("ue_content_folder", def_folder),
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
                parsed = _read_glb_bounds_m(Path(PROJECT) / glb_rel)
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
            self.part_to_ue[pid] = ue_path
            self.by_id[pid] = rec
            self.ue_to_part[ue_path] = rec

    def ue_path(self, part_id: str) -> str:
        if part_id not in self.part_to_ue:
            raise KeyError(f"Part '{part_id}' not found in registry or groundworks_kit_manifest.json")
        return self.part_to_ue[part_id]

    def part(self, part_id: str) -> dict[str, Any]:
        if part_id not in self.by_id:
            raise KeyError(f"Part '{part_id}' not found in registry or groundworks_kit_manifest.json")
        return self.by_id[part_id]


# ==============================================================================
# 2. Site Assembly Context (Zero Mirror Distortion + Exact Per-Footprint Clear Boxes!)
# ==============================================================================
class SiteBuilder:
    """Builds one `spacegame_modular_site_v2` location with exact clear_boxes & groundworks."""

    # Showcase sites keep yaw=0 so camera angles & sculpted terrain match deterministically
    PINNED_ZERO_YAW_SITES = {"arden_loc_01", "arden_loc_15", "arden_loc_25"}

    def __init__(self, spec: dict[str, Any], reg: ModularRegistry) -> None:
        self.spec = spec
        self.reg = reg
        self.rng = random.Random(int(spec["seed"]))
        if spec["site_id"] in self.PINNED_ZERO_YAW_SITES:
            self.site_yaw = 0.0
        else:
            self.site_yaw = self.rng.choice([0.0, 24.0, -20.0, 45.0, -38.0, 90.0, -90.0, 135.0, -140.0, 180.0])

        self.blocks: list[str] = []
        self.block_part_ids: list[str] = []
        self._block_idx: dict[str, int] = {}
        vtheme = spec["visual_theme"]
        theme_pal = f"native_temperate_{vtheme}"
        self.palette_names: list[str] = [theme_pal, "native_temperate_interior"]
        self.instances: list[list[float]] = []
        self.pads: list[dict[str, Any]] = []
        self.spots: list[dict[str, Any]] = []
        self.walks: list[dict[str, Any]] = []
        self.elevators: list[dict[str, Any]] = []
        self.lamps: list[dict[str, Any]] = []
        self.clear_boxes: list[list[float]] = []
        self.player_spots: dict[str, Any] = {}
        self.approach: dict[str, Any] = {}

    def _xform_pt(self, x: float, y: float, z: float) -> tuple[float, float, float]:
        rad = math.radians(self.site_yaw)
        ca, sa = math.cos(rad), math.sin(rad)
        wx = x * ca - y * sa
        wy = x * sa + y * ca
        return (round(wx, 3), round(wy, 3), round(z, 3))

    def _xform_dir(self, dx: float, dy: float, dz: float = 0.0) -> list[float]:
        rad = math.radians(self.site_yaw)
        ca, sa = math.cos(rad), math.sin(rad)
        wx = dx * ca - dy * sa
        wy = dx * sa + dy * ca
        mag = math.sqrt(wx * wx + wy * wy + dz * dz) or 1.0
        return [round(wx / mag, 4), round(wy / mag, 4), round(dz / mag, 4)]

    def _xform_yaw(self, yaw_deg: float) -> float:
        return round((yaw_deg + self.site_yaw) % 360.0, 2)

    def _get_block(self, part_id: str) -> int:
        if part_id in BANNED_PARTS:
            raise ValueError(f"BANNED part '{part_id}' forbidden on Arden v2!")
        ue = self.reg.ue_path(part_id)
        if ue not in self._block_idx:
            self._block_idx[ue] = len(self.blocks)
            self.blocks.append(ue)
            self.block_part_ids.append(part_id)
        return self._block_idx[ue]

    def _add_clear_box_for_part(
        self,
        part_id: str,
        wx: float,
        wy: float,
        wz: float,
        wyaw: float,
        scale: float,
    ) -> None:
        if part_id.startswith(MICRO_PROP_PREFIXES):
            return
        rec = self.reg.part(part_id)
        bmin = rec["bounds_min"]
        bmax = rec["bounds_max"]
        # Clamp deep underground skirts to -2.0 m so clear_box hugs the physical surface footprint cleanly
        z0 = max(bmin[2], -2.0) * scale
        z1 = max(bmax[2] * scale, z0 + 2.0)
        lcx = 0.5 * (bmin[0] + bmax[0]) * scale
        lcy = 0.5 * (bmin[1] + bmax[1]) * scale
        lcz = 0.5 * (z0 + z1)
        # Tight XY margin around buildings/pads/roads/plazas; extra skirt clearance on retaining walls, ramps & stairs
        if part_id in ("gw_retaining_embankment_wall_16m", "gw_access_ramp_12m", "gw_concrete_grand_stairs_8m"):
            pad_xy = 1.65
        elif part_id.startswith("gw_"):
            pad_xy = 0.55
        else:
            pad_xy = 0.70
        hx = max(0.6, 0.5 * (bmax[0] - bmin[0]) * scale + pad_xy)
        hy = max(0.6, 0.5 * (bmax[1] - bmin[1]) * scale + pad_xy)
        hz = max(1.2, 0.5 * (z1 - z0) + 0.5)
        rad = math.radians(wyaw)
        ca, sa = math.cos(rad), math.sin(rad)
        cx = wx + lcx * ca - lcy * sa
        cy = wy + lcx * sa + lcy * ca
        cz = wz + lcz
        self.clear_boxes.append([
            round(cx, 2), round(cy, 2), round(cz, 2),
            round(hx, 2), round(hy, 2), round(hz, 2),
            round(wyaw, 2),
        ])

    def add(
        self,
        part_id: str,
        x: float,
        y: float,
        z: float = 0.0,
        yaw: float = 0.0,
        *,
        pal: int = 0,
        pitch: float = 0.0,
        roll: float = 0.0,
        scale: float = 1.0,
        emit_clear_box: bool = True,
    ) -> None:
        bidx = self._get_block(part_id)
        wx, wy, wz = self._xform_pt(x, y, z)
        wyaw = self._xform_yaw(yaw)
        if abs(pitch) > 1e-4 or abs(roll) > 1e-4 or abs(scale - 1.0) > 1e-4:
            self.instances.append([
                bidx, pal, wx, wy, wz, wyaw,
                round(pitch, 2), round(roll, 2), round(scale, 3),
            ])
        else:
            self.instances.append([bidx, pal, wx, wy, wz, wyaw])
        if emit_clear_box:
            self._add_clear_box_for_part(part_id, wx, wy, wz, wyaw, scale)

    def add_pad(
        self,
        name: str,
        x: float,
        y: float,
        deck_z: float,
        yaw: float,
        radius: float,
    ) -> None:
        wx, wy, wz = self._xform_pt(x, y, deck_z)
        wyaw = self._xform_yaw(yaw)
        rad = math.radians(wyaw)
        nose = [round(math.cos(rad), 4), round(math.sin(rad), 4), 0.0]
        self.pads.append({
            "name": name,
            "x": wx,
            "y": wy,
            "z": wz,
            "yaw": wyaw,
            "radius": round(radius, 2),
            "centre": [wx, wy, wz],
            "nose": nose,
            "size_m": round(radius * 2.0, 2),
            "clear_height_m": 200.0,
        })
        self.clear_boxes.append([
            round(wx, 2), round(wy, 2), round(wz + 2.5, 2),
            round(radius + 1.0, 2), round(radius + 1.0, 2), 4.5,
            round(wyaw, 2),
        ])

    def add_spot(
        self,
        role: str,
        x: float,
        y: float,
        z: float,
        facing_xy: tuple[float, float],
        *,
        pose: str = "stand",
        note: str = "",
    ) -> None:
        assert role in VALID_ROLES, f"Invalid role: {role}"
        wx, wy, wz = self._xform_pt(x, y, z)
        fdir = self._xform_dir(facing_xy[0], facing_xy[1], 0.0)
        fyaw = round(math.degrees(math.atan2(fdir[1], fdir[0])) % 360.0, 2)
        self.spots.append({
            "role": role,
            "pose": pose,
            "x": wx,
            "y": wy,
            "z": wz,
            "yaw": fyaw,
            "point": [wx, wy, wz],
            "facing": fdir,
            "note": note,
        })

    def add_walk(self, name: str, pts: list[tuple[float, float, float]], *, closed: bool = False) -> None:
        wpts = [tuple(float(c) for c in self._xform_pt(px, py, pz)) for (px, py, pz) in pts]
        if not closed and len(wpts) >= 3:
            is_retraced = len(wpts) >= 4 and all(
                math.dist(wpts[i], wpts[-i]) <= 1e-3 for i in range(1, len(wpts) // 2 + 1)
            )
            if not is_retraced:
                wpts = oic._close_open_walk_polyline(wpts)
        self.walks.append({
            "name": name,
            "closed": closed,
            "points": [[round(p[0], 3), round(p[1], 3), round(p[2], 3)] for p in wpts],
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

        Strictly 2-point segments (`Loop.Num() < 3`) are NOT added to NPC patrol loops while STILL
        felling tall trees & solid boulders across ship aprons/hangar approaches and preserving 100% grass!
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
        w_stops = [
            {
                **st,
                "portal_pos": list(self._xform_pt(*st["portal_pos"])),
                "door_facing": self._xform_dir(*st["door_facing"]),
            }
            for st in ev.get("stops", [])
        ]
        w_panels = [
            {
                **cp,
                "pos": list(self._xform_pt(*cp["pos"])),
                "facing": self._xform_dir(*cp["facing"]),
            }
            for cp in ev.get("call_panels", [])
        ]
        w_links = [
            [list(self._xform_pt(*pt)) for pt in seg]
            for seg in ev.get("walk_links", [])
        ]
        self.elevators.append({
            **ev,
            "cab_pos": list(self._xform_pt(*ev["cab_pos"])),
            "cab_yaw_deg": self._xform_yaw(float(ev.get("cab_yaw_deg", 0.0))),
            "stops": w_stops,
            "call_panels": w_panels,
            "walk_links": w_links,
        })

    def add_lamp(
        self,
        x: float,
        y: float,
        z: float,
        *,
        kind: str = "courtyard",
        colour: tuple[float, float, float] = (1.0, 0.88, 0.70),
        lumens: float = 42000.0,
        radius_m: float = 22.0,
    ) -> None:
        wx, wy, wz = self._xform_pt(x, y, z)
        self.lamps.append({
            "kind": kind,
            "x": wx,
            "y": wy,
            "z": wz,
            "point": [wx, wy, wz],
            "colour": [round(c, 3) for c in colour],
            "lumens_suggested": round(lumens, 1),
            "radius_m": round(radius_m, 1),
        })

    def set_player_spots(
        self,
        arrivals: tuple[float, float, float, float],
        bike_parking: tuple[float, float, float, float],
    ) -> None:
        ax, ay, az = self._xform_pt(arrivals[0], arrivals[1], arrivals[2])
        bx, by, bz = self._xform_pt(bike_parking[0], bike_parking[1], bike_parking[2])
        self.player_spots = {
            "arrivals": [ax, ay, az, self._xform_yaw(arrivals[3])],
            "bike_parking": [bx, by, bz, self._xform_yaw(bike_parking[3])],
        }

    def set_approach(self, at: tuple[float, float, float], face: tuple[float, float, float]) -> None:
        wx, wy, wz = self._xform_pt(*at)
        fdir = self._xform_dir(*face)
        self.approach = {
            "at": [wx, wy, wz],
            "face": fdir,
            "point": [wx, wy, wz],
            "facing": fdir,
        }

    def build_report(self) -> dict[str, Any]:
        # Sanitize any terrace pad curbs/bollards intruding into walkable interiors or hangar floors
        oic.sanitize_site_terrace_pads(self)
        # Compute TRUE world bounds using actual rotated part bounding boxes!
        xs: list[float] = []
        ys: list[float] = []
        zs: list[float] = []
        min_z_embed = 0.0
        total_tris = 0
        gw_count = 0
        for row in self.instances:
            pid = self.block_part_ids[int(row[0])]
            if pid.startswith("gw_"):
                gw_count += 1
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
        pal_dict = {p: NATIVE_TEMPERATE_PALETTES[p] for p in self.palette_names if p in NATIVE_TEMPERATE_PALETTES}

        return {
            "schema": "spacegame_modular_site_v2",
            "site_id": self.spec["site_id"],
            "name": self.spec["site_id"],
            "title": self.spec["title"],
            "subtitle": self.spec["lore"],
            "region": self.spec["region"],
            "lore": self.spec["lore"],
            "planet": "Arden",
            "size_tier": self.spec["size_tier"],
            "tier": self.spec["tier"],
            "visual_theme": self.spec["visual_theme"],
            "archetype": self.spec["archetype"],
            "kind": self.spec["archetype"],
            "town_kind": self.spec["town_kind"],
            "biome_target": self.spec["biome_target"],
            "flat_r": self.spec["flat_r"],
            "blend_r": self.spec["blend_r"],
            "flat_radius_m": self.spec["flat_r"],
            "blend_radius_m": self.spec["blend_r"],
            "climate": self.spec["climate"],
            "wealth": self.spec["wealth"],
            "faction": self.spec["faction"],
            "seed": self.spec["seed"],
            "map_color": self.spec["map_color"],
            "in_orbit": False,
            "built_from": "modular_v2",
            "bounds": {
                "x": [round(min(xs), 2), round(max(xs), 2)],
                "y": [round(min(ys), 2), round(max(ys), 2)],
                "z": [round(min(zs), 2), round(max(zs), 2)],
                "span_x_m": span_x,
                "span_y_m": span_y,
                "footprint_span_m": round(max(span_x, span_y), 2),
                "max_r": round(max_r, 2),
            },
            "counts": {
                "instances": len(self.instances),
                "groundworks_instances": gw_count,
                "unique_parts": len(self.blocks),
                "clear_boxes": len(self.clear_boxes),
                "pads": len(self.pads),
                "npc_spots": len(self.spots),
                "walk_paths": len(self.walks),
                "elevators": len(self.elevators),
                "lights": len(self.lamps),
                "foundation_embed_m": round(min_z_embed, 2),
                "estimated_triangles": total_tris,
            },
            "blocks": self.blocks,
            "block_part_ids": self.block_part_ids,
            "palette_names": self.palette_names,
            "palettes": pal_dict,
            "instances": self.instances,
            "clear_boxes": self.clear_boxes,
            "pads": self.pads,
            "spots": self.spots,
            "npc_spots": self.spots,
            "walks": [w["points"] for w in self.walks],
            "walk_paths": self.walks,
            "elevators": self.elevators,
            "player_spots": self.player_spots,
            "lamps": self.lamps,
            "lights": self.lamps,
            "approach": self.approach,
        }


# ==============================================================================
# 3. TIER 1: FIVE TINY REMOTE OUTPOST ARCHETYPES (01..18, 32-55 m footprint!)
# ==============================================================================

def build_tiny_relay_post(sb: SiteBuilder) -> None:
    """Sites 01-04 (Arden Defense): ~38-46 m rocky ridge listening & comms relay outpost.

    Site 01 (Watchtower Six) is featured in Audit Shot 1 (`ard_v2_1_tiny_outpost_35m.jpg`):
    - Lower rocky bench (Z=0.0): compact cliff landing pad (`PAD 01`, scale 0.84 -> ~23.8m)
      + short gravel entry stub + bolted-steel elevated metal walkway leading to ramp foot.
    - Upper carved concrete terrace (Z=+3.6m): `gw_concrete_terrace_pad_12m` x 2 forming a crisp
      12m x 22m stepped hilltop deck backed by `gw_retaining_embankment_wall_16m` & reached via
      `gw_access_ramp_12m` (Z=0.0 -> 3.6m)!
    - Grounded hard-sci-fi structures: hardened `m45_outpost_command_bunker` (scale 0.78 -> 20m)
      or `ard_field_supply_depot_16m` + tall `ard_atmo_sensor_spire_34m` radar mast + tactical props.
    """
    idx = sb.spec["index"]
    # 1. Lower Sculpted Concrete Landing Terrace (Z = 0.0, West side: X = -10.5, Y = -3.5)
    # Use clean heavy armored industrial landing apron seated flush on battered concrete terrace (ZERO dangling road stubs!)
    pad_sc = 0.62 if idx in (1, 3) else 0.66
    sb.add("gw_concrete_terrace_pad_24m", -10.5, -3.5, -0.08, 0.0, scale=0.92)
    sb.add("rf3_cargo_pad_apron_36m", -10.5, -3.5, 0.0, 90.0, scale=pad_sc)
    sb.add_pad("PAD 01", -10.5, -3.5, 0.0, 90.0, 10.4)

    # Elevated bolted-steel grated walkway connecting pad edge straight to ramp approach!
    sb.add("gw_metal_walkway_deck_8m", 2.2, -3.5, 0.0, 0.0, scale=0.88)

    # 2. Heavy Concrete Access Ramp climbing East up to the stepped Z=+3.3m bunker terrace!
    sb.add("gw_access_ramp_12m", 8.8, -3.5, 0.0, 0.0, scale=0.92)
    tz = 3.3

    # 3. Carved Upper Concrete Terrace (Z = +3.3m) with deep -6m battered skirts & rear retaining wall!
    sb.add("gw_concrete_terrace_pad_12m", 10.5, 6.8, tz, 0.0)
    sb.add("gw_concrete_terrace_pad_12m", -1.5, 6.8, tz, 0.0)
    sb.add("gw_concrete_terrace_pad_12m", 15.2, -3.5, tz, 0.0, scale=0.62)
    # Battered retaining embankment wall holding up the rocky ridge behind the bunker!
    sb.add("gw_retaining_embankment_wall_16m", 4.5, 13.0, tz, 0.0)
    # Perimeter security fence guarding the front lip of the upper terrace
    sb.add("gw_perimeter_security_fence_12m", -1.5, 1.4, tz, 0.0, scale=0.72)

    # 4. Command Bunker / Supply Post + Recon Sensor Spire (varied cleanly per site!)
    if idx != 3:
        sb.add("m45_outpost_command_bunker", 4.5, 7.2, tz, 0.0, scale=0.74)
        sb.add("mkh_rooftop_sensor_mast_8m", 8.8, 8.6, tz + 7.7, 0.0)
        sb.add("mk_comms_dish_assembly__military_heavy", 0.2, 8.8, tz + 7.7, 35.0)
    else:
        sb.add("ard_field_supply_depot_16m", 4.5, 7.2, tz, 0.0, scale=0.84)
        sb.add("mk_comms_dish_assembly__military_heavy", 1.8, 7.2, tz + 6.6, 25.0)

    # Tall listening array mast anchored cleanly on the terrace corner
    sb.add("ard_atmo_sensor_spire_34m", -4.8, 9.2, tz, 25.0 * idx, scale=0.76)

    # 5. Practical Military Outpost Equipment (GSE + Cover + Armory)
    sb.add("mkh_cryo_fuel_cart", -0.8, -8.8, 0.0, 120.0)
    sb.add("mkh_mobile_power_apu_cart", 2.4, -8.4, 0.0, 45.0)
    sb.add("mkh_deployable_cover_barricade", 11.6, 1.8, tz, -15.0)
    sb.add("mkh_automated_point_turret", -2.2, 5.4, tz, 215.0)
    sb.add("mkh_field_comms_uplink_case", 12.2, 6.6, tz, 240.0)
    sb.add("mkh_ammo_magazine_crate_bank", 13.8, 3.8, tz, 0.0)
    sb.add("mk_floodlight_bank__military_heavy", 1.8, -1.5, 0.0, 210.0)
    sb.add("mk_floodlight_bank__military_heavy", 12.6, 1.4, tz, 200.0)
    sb.add("mk_deck_strobe_bollard", -2.0, -6.5, 0.0, 0.0)
    sb.add("mk_deck_strobe_bollard", -2.0, -0.5, 0.0, 0.0)

    # Lighting
    sb.add_lamp(-10.5, -3.5, 5.0, kind="pad", colour=(0.88, 0.94, 1.0), lumens=52000.0, radius_m=24.0)
    sb.add_lamp(4.5, 2.8, tz + 3.5, kind="bunker_entry", colour=(1.0, 0.84, 0.58), lumens=34000.0, radius_m=18.0)

    # 6. Crew (6 NPCs) & Connected Walk-Net (Pad -> Metal Walkway -> Ramp -> Bunker Terrace!)
    sb.add_spot("dock_master", -2.2, -4.6, 0.0, (-1.0, 0.0), note="pad controller by walkway head")
    sb.add_spot("guard", 11.2, 1.4, tz, (0.0, -1.0), note="upper terrace barricade sentry")
    sb.add_spot("leader", 4.5, 1.8, tz, (0.0, -1.0), note="outpost commander checking relay feeds")
    sb.add_spot("worker", 11.8, 5.8, tz, (-0.7, 0.7), note="signals analyst at field uplink")
    sb.add_spot("mechanic", 0.6, -7.5, 0.0, (-0.8, 0.6), note="fueling APU generator")
    sb.add_spot("guard", -3.8, 2.8, tz, (-0.5, -0.85), note="turret watch over ridge")

    sb.add_walk("pad_via_walkway_and_ramp_to_bunker", [
        (-10.5, -3.5, 0.0),
        (-1.8, -3.5, 0.0),
        (1.8, -3.5, 0.0),
        (4.2, -3.5, 0.0),
        (8.5, -3.5, 1.65),
        (13.2, -3.5, tz),
        (13.2, 1.8, tz),
        (4.5, 2.2, tz),
    ])
    sb.add_walk("terrace_perimeter_patrol", [
        (4.5, 2.2, tz),
        (-1.2, 2.2, tz),
        (-3.2, 5.2, tz),
        (4.5, 2.2, tz),
    ])
    sb.set_player_spots((-1.6, -3.5, 0.0, 0.0), (-3.0, -8.5, 0.0, 35.0))
    sb.set_approach((-160.0, -240.0, 110.0), (0.50, 0.76, -0.40))


def build_tiny_survey_cabin(sb: SiteBuilder) -> None:
    """Sites 05-08 (Frontier Temperate): ~38-46 m forest/gorge/meadow ranger & survey station."""
    idx = sb.spec["index"]
    is_gorge = sb.spec["biome_target"] == "river_gorge"

    # 1. Single compact landing pad on concrete foundation
    sb.add("ard_cliff_starport_apron_28m", -11.0, -4.0, 0.0, 90.0, scale=0.82)
    sb.add_pad("PAD 01", -11.0, -4.0, 0.0, 90.0, 10.6)

    # 2. Groundworks connector: culvert footbridge on gorge site, weathered cedar boardwalk otherwise (ZERO dangling road stubs!)
    if is_gorge:
        sb.add("gw_culvert_footbridge_12m", 4.5, -4.0, 0.0, 0.0, scale=0.85)
    else:
        sb.add("gw_frontier_boardwalk_12m", 3.6, -4.0, 0.0, 0.0, scale=0.86)

    # 3. Carved concrete terrace for survey cabin & supply bay
    sb.add("gw_concrete_terrace_pad_12m", 13.5, -4.0, 0.0, 0.0)
    sb.add("gw_concrete_terrace_pad_12m", 13.5, 8.0, 0.0, 0.0)
    sb.add("gw_retaining_embankment_wall_16m", 13.5, 14.5, 0.0, 0.0, scale=0.85)

    # 4. Grounded Arden Temperate Concrete-Steel-Cedar Structures
    sb.add("ard_crew_habitat_terrace_18m", 13.5, 8.5, 0.0, 180.0, scale=0.82)
    sb.add("ard_field_supply_depot_16m", 14.5, -4.5, 0.0, 270.0, scale=0.78)
    if idx in (5, 7):
        sb.add("ard_atmo_sensor_spire_34m", 3.5, 10.5, 0.0, 15.0 * idx, scale=0.68)

    # Practical frontier props
    sb.add("mkf_strapped_cargo_cluster", 7.8, -8.0, 0.0, 20.0)
    sb.add("mkf_water_cistern_pod", 7.2, 6.0, 0.0, 0.0)
    sb.add("mkf_tool_workbench_4m", 9.0, 1.5, 0.0, 90.0)
    sb.add("mkf_street_lamp_arch_4m", 6.5, -1.0, 0.0, 0.0)
    sb.add("mkl_holo_directory_kiosk", 8.5, 4.0, 0.0, 270.0)
    sb.add("mkh_mobile_power_apu_cart", -1.5, -9.5, 0.0, 35.0)

    # Poor Frontier Tarp-Homestead Stead (`jakku_village_kit` Arden waxed-olive canvas & timber variants!)
    is_frontier_poor = (sb.spec["visual_theme"] == "frontier_timber_concrete")
    if is_frontier_poor:
        sb.add("jv_arden_tarp_homestead_tent_8m", -6.0, 14.0, 0.0, 0.0)
        sb.add("jv_arden_timber_lean_to_shack_6m", 12.0, -18.5, 0.0, 180.0)
        sb.add("jv_water_drum_barrel_cluster_4m", 2.5, -14.5, 0.0, 20.0)
        sb.add("jv_burlap_sack_cargo_pile_4m", -14.0, 12.5, 0.0, -15.0)
        sb.add("jv_pole_lantern_and_pennant_6m", -1.0, 8.5, 0.0, 0.0)

    sb.add_lamp(-11.0, -4.0, 4.8, kind="pad", colour=(1.0, 0.90, 0.72), lumens=48000.0, radius_m=24.0)
    sb.add_lamp(11.0, 2.0, 4.2, kind="courtyard", colour=(1.0, 0.86, 0.64), lumens=34000.0, radius_m=18.0)
    if is_frontier_poor:
        sb.add_lamp(-6.0, 12.5, 3.4, kind="homestead_lantern", colour=(1.0, 0.78, 0.44), lumens=32000.0, radius_m=18.0)

    sb.add_spot("dock_master", -2.2, -5.2, 0.0, (-1.0, 0.0), note="pad coordinator")
    sb.add_spot("leader", 10.0, 4.0, 0.0, (-1.0, -0.4), note="chief ranger outside habitat")
    sb.add_spot("worker", 9.8, 1.5, 0.0, (-1.0, 0.0), note="logging field samples at workbench")
    sb.add_spot("mechanic", 7.5, -6.5, 0.0, (0.5, 0.85), note="checking supply bay crates")
    sb.add_spot("traveller", 11.5, 1.5, 0.0, (0.0, 1.0), note="visiting surveyor")
    sb.add_spot("guard", 5.5, -1.5, 0.0, (-1.0, 0.0), note="bridgehead patrol")

    sb.add_walk("pad_to_survey_terrace", [
        (-11.0, -4.0, 0.0),
        (-1.8, -4.0, 0.0),
        (3.8, -4.0, 0.0),
        (9.5, -4.0, 0.0),
        (10.0, 2.5, 0.0),
        (12.0, 4.5, 0.0),
    ])
    sb.add_walk("terrace_supply_loop", [
        (9.5, -4.0, 0.0),
        (8.0, -6.8, 0.0),
        (8.2, 1.5, 0.0),
        (10.0, 2.5, 0.0),
    ])
    if is_frontier_poor:
        sb.add_walk("frontier_homestead_spur", [
            (3.8, -4.0, 0.0),
            (3.8, 5.5, 0.0),
            (-4.5, 9.5, 0.0),
        ])
        sb.add_walk("frontier_lean_to_spur", [
            (9.5, -4.0, 0.0),
            (11.5, -12.5, 0.0),
        ])
    sb.set_player_spots((-1.5, -4.0, 0.0, 0.0), (-3.0, -9.0, 0.0, 40.0))
    sb.set_approach((-160.0, -240.0, 110.0), (0.50, 0.76, -0.40))


def build_tiny_fuel_waystation(sb: SiteBuilder) -> None:
    """Sites 09-12 (Heavy Industrial): ~40-48 m remote cryo-fuel pump & freighter refuel stop."""
    idx = sb.spec["index"]

    # 1. Freighter landing pad (compact scaled cargo pad apron)
    sb.add("rf3_cargo_pad_apron_36m", -11.5, -5.0, 0.0, 0.0, scale=0.68)
    sb.add_pad("PAD 01", -11.5, -5.0, 0.0, 0.0, 11.2)

    # 2. Carved concrete fuel terrace + metal catwalk + perimeter security fence (ZERO dangling road stubs!)
    sb.add("gw_concrete_terrace_pad_12m", 11.5, -5.0, 0.0, 0.0)
    sb.add("gw_concrete_terrace_pad_12m", 11.5, 7.5, 0.0, 0.0)
    sb.add("gw_metal_walkway_deck_8m", 2.8, -5.0, 0.0, 0.0)
    sb.add("gw_perimeter_security_fence_12m", 11.5, 14.2, 0.0, 180.0, scale=0.95)
    sb.add("gw_retaining_embankment_wall_16m", 18.2, 1.5, 0.0, 90.0, scale=0.90)

    # 3. Industrial Cryo Fuel Tank Monolith / Supply Bay + Compact Control Bridge
    if idx != 12:
        sb.add("rf3_cryo_tank_monolith_32m", 12.0, 8.0, 0.0, 0.0, scale=0.52)
    else:
        sb.add("ard_field_supply_depot_16m", 12.0, 8.0, 0.0, 180.0, scale=0.82)
    sb.add("rf3_refinery_control_bridge_20m", 11.8, -5.0, 0.0, 270.0, scale=0.66)

    # Pipe manifold & GSE fueling pumps
    for px in (4.5, 7.5):
        sb.add("mk_pipe_bundle_4m__industrial_heavy", px, 3.0, 1.0, 0.0)
    sb.add("mkh_cryo_fuel_cart", 1.8, -9.2, 0.0, 140.0)
    sb.add("mkh_mobile_power_apu_cart", 5.2, -9.8, 0.0, 45.0)
    sb.add("mkf_cable_reel_and_hoses", 2.5, -1.8, 0.0, 90.0)
    sb.add("mkf_strapped_cargo_cluster", 6.5, -1.0, 0.0, 15.0)
    sb.add("mk_floodlight_bank__industrial_heavy", 2.0, 1.2, 0.0, 215.0)

    sb.add_lamp(-11.5, -5.0, 5.2, kind="pad", colour=(1.0, 0.84, 0.56), lumens=56000.0, radius_m=26.0)
    sb.add_lamp(11.5, 0.5, 4.5, kind="rig", colour=(1.0, 0.74, 0.38), lumens=36000.0, radius_m=18.0)

    sb.add_spot("dock_master", 0.5, -6.2, 0.0, (-1.0, 0.0), note="fuel line marshaller")
    sb.add_spot("mechanic", 3.5, -8.5, 0.0, (-0.5, 0.85), note="coupling cryo transfer hose")
    sb.add_spot("leader", 11.0, -5.0, 0.1, (-1.0, 0.0), note="waystation dispatcher inside control hut")
    sb.add_spot("worker", 8.5, 3.5, 0.0, (0.5, 0.85), note="checking sphere pressure valves")
    sb.add_spot("trader", 7.2, -2.5, 0.0, (-0.8, -0.6), note="fuel broker")
    sb.add_spot("guard", 5.0, 1.5, 0.0, (-1.0, -0.2), note="pump yard watch")

    sb.add_walk("pad_to_control_and_tank", [
        (-11.5, -5.0, 0.0),
        (-0.8, -5.0, 0.0),
        (2.8, -5.0, 0.0),
        (7.5, -5.0, 0.0),
        (11.0, -5.0, 0.1),
    ])
    sb.add_walk("control_to_pump_manifold", [
        (7.5, -5.0, 0.0),
        (7.5, 0.5, 0.0),
        (8.5, 4.0, 0.0),
    ])
    sb.set_player_spots((0.0, -5.0, 0.0, 0.0), (1.0, -10.0, 0.0, 45.0))
    sb.set_approach((-170.0, -240.0, 115.0), (0.52, 0.74, -0.40))


def build_tiny_prospect_pad(sb: SiteBuilder) -> None:
    """Sites 13-15 (Heavy Industrial): ~44-48 m single-rig prospect core-drill & assay pad."""
    idx = sb.spec["index"]

    # 1. Single ore-shuttle pad on cliff/ridge piers
    sb.add("ard_cliff_starport_apron_28m", -11.0, -5.0, 0.0, 90.0, scale=0.84)
    sb.add_pad("PAD 01", -11.0, -5.0, 0.0, 90.0, 11.0)

    # 2. Stepped concrete drill bench (Z = +3.3m) with ramp + retaining wall (ZERO dangling gravel stubs!)
    tz = 3.3
    sb.add("gw_access_ramp_12m", 6.5, -5.0, 0.0, 0.0, scale=0.92)
    sb.add("gw_concrete_terrace_pad_12m", 13.5, 4.5, tz, 0.0)
    sb.add("gw_concrete_terrace_pad_12m", 1.5, 7.5, tz, 0.0)
    sb.add("gw_retaining_embankment_wall_16m", 7.5, 14.5, tz, 0.0, scale=0.95)

    # 3. Core Drill Rig + Ore Hopper / Container Stack
    sb.add("rf3_frontier_drill_outpost_core_28m", 13.0, 5.5, tz, 0.0, scale=0.66)
    if idx != 15:
        sb.add("rf3_ore_hopper_silo_24m", 1.5, 8.2, tz, 90.0, scale=0.62)
    else:
        sb.add("rf3_container_stack_block_16m", 1.5, 8.0, tz, 0.0, scale=0.72)

    sb.add("mkf_tool_workbench_4m", 7.5, 2.5, tz, 180.0)
    sb.add("mkf_strapped_cargo_cluster", 11.0, -1.5, tz, 25.0)
    sb.add("mkh_cryo_fuel_cart", -0.5, -10.0, 0.0, 120.0)
    sb.add("mk_floodlight_bank__industrial_heavy", 6.5, 1.0, tz, 210.0)
    sb.add("mk_pipe_bundle_4m__industrial_heavy", 7.2, 7.0, tz + 1.0, 0.0)

    sb.add_lamp(-11.0, -5.0, 5.2, kind="pad", colour=(1.0, 0.85, 0.58), lumens=54000.0, radius_m=26.0)
    sb.add_lamp(10.0, 4.0, tz + 5.5, kind="rig", colour=(1.0, 0.72, 0.36), lumens=42000.0, radius_m=22.0)

    sb.add_spot("dock_master", -1.0, -5.8, 0.0, (-1.0, 0.0), note="ore shuttle marshaller")
    sb.add_spot("leader", 7.5, 1.5, tz, (0.0, -1.0), note="prospecting foreman")
    sb.add_spot("worker", 11.0, 1.0, tz, (0.4, 0.9), note="drill core operator")
    sb.add_spot("mechanic", 7.5, 3.2, tz, (0.0, -1.0), note="sharpening bore bits")
    sb.add_spot("worker", 2.0, 3.5, tz, (0.0, 1.0), note="sampling assay hopper")
    sb.add_spot("guard", 11.8, -3.5, tz, (-1.0, 0.0), note="ramp top lookout")

    sb.add_walk("pad_up_ramp_to_drill_terrace", [
        (-11.0, -5.0, 0.0),
        (-0.5, -5.0, 0.0),
        (6.5, -5.0, 1.65),
        (12.2, -5.0, tz),
        (11.5, 0.5, tz),
        (7.5, 2.0, tz),
        (2.0, 3.5, tz),
    ])
    sb.set_player_spots((-0.8, -5.0, 0.0, 0.0), (-2.0, -10.0, 0.0, 30.0))
    sb.set_approach((-165.0, -245.0, 120.0), (0.50, 0.74, -0.42))


def build_tiny_coastal_wharf(sb: SiteBuilder) -> None:
    """Sites 16-18 (Frontier Temperate): ~44-50 m realistic concrete coastal wharf & radar beacon.

    REPLACES goofy Subnautica bubble hydro pods with grounded poured-concrete sea-wall terrace,
    steel walkway, freight supply bay, and naval radar spire!
    """
    idx = sb.spec["index"]

    # 1. Seaward concrete wharf landing pad (with deep -14m mossy concrete cliff piers into harbor water!)
    sb.add("ard_cliff_starport_apron_28m", -11.5, -4.5, 0.0, 90.0, scale=0.84)
    sb.add_pad("PAD 01", -11.5, -4.5, 0.0, 90.0, 11.0)

    # 2. Poured-concrete coastal breakwater terrace + retaining seawall + timber boardwalk (ZERO dangling stubs!)
    sb.add("gw_concrete_terrace_pad_12m", 10.5, -4.5, 0.0, 0.0)
    sb.add("gw_concrete_terrace_pad_12m", 10.5, 7.2, 0.0, 0.0)
    sb.add("gw_retaining_embankment_wall_16m", 10.5, -10.8, 0.0, 0.0, scale=0.82)
    sb.add("gw_frontier_boardwalk_12m", 2.0, -4.5, 0.0, 0.0, scale=0.72)

    # 3. Practical Concrete Supply Blockhouse + Naval Navigation Radar Spire + Freight Containers
    sb.add("ard_field_supply_depot_16m", 11.0, 7.2, 0.0, 180.0, scale=0.80)
    sb.add("ard_atmo_sensor_spire_34m", 14.5, -6.0, 0.0, 30.0 * idx, scale=0.72)
    sb.add("cg1_iso_freight_pod_cluster_16m", 7.8, -6.5, 0.0, 90.0, scale=0.52)

    # Wharf props (zero Subnautica aesthetics!)
    sb.add("mkf_strapped_cargo_cluster", 7.8, 0.5, 0.0, 20.0)
    sb.add("mkf_cable_reel_and_hoses", 5.5, -2.0, 0.0, 110.0)
    sb.add("mkh_cryo_fuel_cart", -0.8, -9.5, 0.0, 145.0)
    sb.add("mk_floodlight_bank__industrial_heavy", 6.5, -9.2, 0.0, 150.0)
    sb.add("mkf_street_lamp_arch_4m", 6.5, 2.5, 0.0, 0.0)

    sb.add_lamp(-11.5, -4.5, 5.0, kind="pad", colour=(0.86, 0.95, 1.0), lumens=52000.0, radius_m=24.0)
    sb.add_lamp(16.0, -6.5, 22.0, kind="beacon", colour=(1.0, 0.88, 0.62), lumens=75000.0, radius_m=38.0)

    sb.add_spot("dock_master", -1.8, -5.2, 0.0, (-1.0, 0.0), note="sea-wharf berth master")
    sb.add_spot("leader", 11.5, 2.0, 0.0, (0.0, -1.0), note="coastal station warden")
    sb.add_spot("worker", 8.0, -2.5, 0.0, (0.6, -0.8), note="securing freight containers")
    sb.add_spot("mechanic", 6.2, -1.2, 0.0, (-0.5, -0.85), note="servicing breakwater winches")
    sb.add_spot("trader", 10.2, 1.2, 0.0, (-0.8, -0.6), note="coastal manifest clerk")
    sb.add_spot("guard", 14.5, -1.5, 0.0, (-1.0, 0.0), note="beacon pier sentry")

    sb.add_walk("pad_across_walkway_to_wharf", [
        (-11.5, -4.5, 0.0),
        (-1.6, -4.5, 0.0),
        (2.2, -4.5, 0.0),
        (7.0, -4.5, 0.0),
        (10.5, 1.5, 0.0),
        (12.0, 14.0, 0.0),
    ])
    sb.add_walk("wharf_apron_loop", [
        (7.0, -4.5, 0.0),
        (12.5, -2.5, 0.0),
        (10.5, 1.5, 0.0),
    ])
    sb.set_player_spots((-1.2, -4.5, 0.0, 0.0), (8.5, 11.0, 0.0, 180.0))
    sb.set_approach((-180.0, -240.0, 110.0), (0.54, 0.72, -0.40))


# ==============================================================================
# 4. TIER 2: FIVE MID-SIZE WORKING SETTLEMENT ARCHETYPES (19..34, 115-205 m!)
# ==============================================================================

def build_mid_mining_camp(sb: SiteBuilder) -> None:
    """Sites 19-22 (Heavy Industrial): ~145-165 m stepped valley/highland extraction & freight depot.

    Site 19 (Redrock Extraction Depot) is featured in Audit Shot 2 (`ard_v2_2_mid_mining_depot_150m.jpg`)!
    - Central paved haulage road spine (`gw_paved_road_straight_16m` + `gw_paved_road_intersection_16m`)
      transitioning cleanly into `gw_gravel_dirt_track_16m` heading out into the rocky valley!
    - Lower Logistics & Pad Bench (Z=0.0): heavy 36m cargo pad + auxiliary 28m cliff pad, concrete
      staging terraces, straddle gantry crane spanning the loading lane, container stacks, supply bay,
      and perimeter security fences.
    - Upper Carved Extraction Bench (Z=+3.6m): continuous battered retaining embankment walls +
      concrete terraces reached via BOTH `gw_concrete_grand_stairs_8m` and heavy `gw_access_ramp_12m`,
      topped with drill outpost core, twin ore hopper silos, cryo tank monolith, navigable control
      bridge, elevated steel walkways, and industrial pipe runs!
    """
    idx = sb.spec["index"]
    is_gorge = sb.spec["biome_target"] == "river_gorge"
    tz = 3.6

    # 1. Heavy Industrial Grated Deckway Corridor (ONLY connecting PAD 01 apron -> Stairs/Ramp -> PAD 02; ZERO dangling road stubs!)
    sb.add("gw_industrial_deckway_16m", -40.0, -8.0, 0.0, 0.0)
    sb.add("gw_industrial_junction_16m", -24.0, -8.0, 0.0, 0.0)
    sb.add("gw_industrial_deckway_16m", -8.0, -8.0, 0.0, 0.0)
    sb.add("gw_industrial_junction_16m", 8.0, -8.0, 0.0, 0.0)
    sb.add("gw_industrial_deckway_16m", 24.0, -8.0, 0.0, 0.0)
    # Clean industrial deck spurs connecting directly into PAD 01 & PAD 02 aprons (zero modern car lanes!)
    sb.add("gw_industrial_deckway_16m", -24.0, -24.0, 0.0, 90.0)
    sb.add("gw_industrial_deckway_16m", 8.0, -24.0, 0.0, 90.0)

    # 2. Lower Logistics & Landing Pad Bench (Z = 0.0, South of Industrial Deckway: Y = -48..-16)
    sb.add("rf3_cargo_pad_apron_36m", -46.0, -36.0, 0.0, 0.0)
    sb.add_pad("PAD 01", -46.0, -36.0, 0.0, 0.0, 16.5)

    sb.add("rf3_cargo_pad_apron_36m", 32.0, -38.0, 0.0, 180.0, scale=0.78)
    sb.add_pad("PAD 02", 32.0, -38.0, 0.0, 180.0, 13.0)

    # Continuous Poured-Concrete Freight Staging Yard under Gantry + Detached Simpler Supply Shack East!
    sb.add("gw_concrete_terrace_pad_24m", -8.0, -34.0, 0.0, 0.0)
    sb.add("gw_concrete_terrace_pad_24m", -8.0, -52.0, 0.0, 0.0)
    sb.add("gw_concrete_terrace_pad_24m", 12.0, -38.0, 0.0, 0.0)
    sb.add("gw_concrete_terrace_pad_12m", -24.0, -34.0, 0.0, 0.0)
    # Detached simpler worker/supply shed set further East on its own plinth (organic spacing!) w/ timber boardwalk
    sb.add("gw_concrete_terrace_pad_12m", 72.0, -22.0, 0.0, 8.0)
    sb.add("gw_frontier_boardwalk_12m", 48.0, -22.0, 0.0, 4.0)
    sb.add("gw_frontier_boardwalk_12m", 60.0, -22.0, 0.0, 6.0)
    sb.add("rf3_straddle_gantry_crane_42m", -8.0, -34.0, 0.0, 0.0, scale=0.82)
    # Tight gritty container alley tucked beside Straddle Gantry legs
    sb.add("rf3_container_stack_block_16m", -16.0, -52.0, 0.0, 4.0)
    sb.add("rf3_container_stack_block_16m", 5.0, -51.0, 0.0, 86.0)
    sb.add("ard_field_supply_depot_16m", 72.0, -22.0, 0.0, 278.0)
    if is_gorge:
        sb.add("gw_culvert_footbridge_12m", 54.0, -38.0, 0.0, 90.0)

    # Perimeter security fencing along front yard approaches
    for fx in (-56.0, -44.0, 38.0, 50.0):
        sb.add("gw_perimeter_security_fence_12m", fx, -58.0, 0.0, 0.0)

    # 3. Stepped Upper Extraction Terrace (Z = +3.6m, North of Industrial Deckway: Y = +14..+62)
    # Continuous battered concrete retaining embankment wall holding up the hillside terrace!
    for rx in (-54.0, -40.0, -24.0, -14.0, 24.0, 40.0):
        sb.add("gw_retaining_embankment_wall_16m", rx, 10.5, tz, 0.0)
    # Grand Concrete Stairs & Heavy Haulage Access Ramp climbing from Industrial Deckway up to Z=+3.6m!
    sb.add("gw_concrete_grand_stairs_8m", -4.0, 5.5, tz - 4.0, 90.0)
    sb.add("gw_access_ramp_12m", 8.0, 5.5, 0.0, 90.0)

    # Sculpted concrete foundation terraces across the upper extraction bench
    # Front row at Y=26.8 so its South curb sits cleanly at Y=14.8 (NORTH of the Y=11.7..14.7 grated catwalk — ZERO curb clip!)
    for tx in (-36.0, -12.0, 12.0, 36.0):
        sb.add("gw_concrete_terrace_pad_24m", tx, 26.8, tz, 0.0)
    for tx in (-24.0, 0.0, 24.0):
        sb.add("gw_concrete_terrace_pad_24m", tx, 46.0, tz, 0.0)
    # Rear hillside retaining walls at Y=+58
    for rx in (-32.0, -16.0, 0.0, 16.0, 32.0):
        sb.add("gw_retaining_embankment_wall_16m", rx, 58.5, tz + 3.2, 0.0)

    # Elevated bolted-steel grated industrial catwalk running cleanly along upper terrace front (Y=13.2, Z=+3.78)!
    # Elevated 18cm above retaining-wall apron deck so rusty_grate deck sits crisp & flush w/ ZERO curb clip!
    sb.add("gw_metal_walkway_deck_8m", -16.0, 13.2, tz + 0.18, 0.0)
    sb.add("gw_metal_walkway_deck_8m", 4.0, 13.2, tz + 0.18, 0.0)
    sb.add("gw_metal_walkway_deck_8m", 12.0, 13.2, tz + 0.18, 0.0)
    sb.add("gw_metal_walkway_deck_8m", 20.0, 13.2, tz + 0.18, 0.0)
    sb.add("gw_metal_walkway_deck_8m", 0.0, 33.5, tz + 0.18, 90.0)

    # 4. Heavy Industrial Extraction Structures on Upper Terrace (Z = +3.6m)
    sb.add("rf3_frontier_drill_outpost_core_28m", -26.0, 38.0, tz, 0.0)
    sb.add("rf3_ore_hopper_silo_24m", 4.0, 42.0, tz, 0.0)
    sb.add("rf3_ore_hopper_silo_24m", 28.0, 40.0, tz, 90.0)
    sb.add("rf3_cryo_tank_monolith_32m", -44.0, 26.0, tz, 90.0, scale=0.84)
    if idx in (16, 18):
        sb.add("rf3_ore_conveyor_viaduct_48m", 6.0, 26.0, tz, 0.0, scale=0.78)
    # Navigable Control Bridge overlooking the grated catwalk, haulage yard & PAD 01 (front glass bay at Y=15.3!)
    cx, cy = 14.0, 21.8
    sb.add("rf3_refinery_control_bridge_20m", cx, cy, tz, 180.0)
    sb.add("mk_int_tactical_console__industrial_heavy", cx - 3.0, cy - 1.5, tz + 0.1, 180.0, pal=1)
    sb.add("mk_int_tactical_console__industrial_heavy", cx + 3.0, cy - 1.5, tz + 0.1, 180.0, pal=1)
    sb.add("mkl_personal_workstation_desk", cx, cy + 2.5, tz + 0.1, 0.0, pal=1)

    # Industrial Pipe Bundles, Floodlights & Yard GSE (framing the upper grated catwalk & control bay!)
    for px in (-18.0, -14.0, -10.0, 10.0, 14.0):
        sb.add("mk_pipe_bundle_4m__industrial_heavy", px, 30.0, tz + 1.2, 0.0)
    for px in (-10.0, -6.0, -2.0, 2.0):
        sb.add("mk_pipe_bundle_4m__industrial_heavy", px, 16.5, tz + 1.15, 0.0)
    sb.add("mk_floodlight_bank__industrial_heavy", -22.0, -16.0, 0.0, 225.0)
    sb.add("mk_floodlight_bank__industrial_heavy", 16.0, -16.0, 0.0, 135.0)
    sb.add("mk_floodlight_bank__industrial_heavy", -12.0, 17.5, tz, 195.0)
    sb.add("mkh_cryo_fuel_cart", -28.0, -30.0, 0.0, 110.0)
    sb.add("mkh_mobile_power_apu_cart", 16.0, -30.0, 0.0, 55.0)
    sb.add("mkh_welding_bot_arm_pedestal", -12.0, -24.0, 0.0, 270.0)
    sb.add("mkf_tool_workbench_4m", -4.0, -24.0, 0.0, 180.0)
    sb.add("mkf_tool_workbench_4m", 0.5, 19.0, tz, 0.0)
    sb.add("mkf_strapped_cargo_cluster", -18.0, -24.0, 0.0, 15.0)
    sb.add("mkf_strapped_cargo_cluster", -7.5, 19.5, tz, -20.0)

    # Practical industrial lighting
    sb.add_lamp(-46.0, -36.0, 8.0, kind="pad", colour=(1.0, 0.86, 0.60), lumens=95000.0, radius_m=38.0)
    sb.add_lamp(32.0, -38.0, 8.0, kind="pad", colour=(1.0, 0.86, 0.60), lumens=85000.0, radius_m=36.0)
    sb.add_lamp(-8.0, -34.0, 14.0, kind="gantry", colour=(1.0, 0.78, 0.44), lumens=90000.0, radius_m=36.0)
    sb.add_lamp(0.0, -8.0, 8.0, kind="road", colour=(1.0, 0.88, 0.68), lumens=70000.0, radius_m=34.0)
    sb.add_lamp(-26.0, 34.0, tz + 10.0, kind="rig", colour=(1.0, 0.72, 0.36), lumens=88000.0, radius_m=36.0)
    sb.add_lamp(cx, cy, tz + 4.5, kind="control_room", colour=(0.82, 0.94, 1.0), lumens=42000.0, radius_m=20.0)

    # 5. Crew (9 NPCs) & Connected Walk-Net
    sb.add_spot("dock_master", -26.0, -26.0, 0.0, (-0.8, -0.6), note="cargo pad freight marshaller")
    sb.add_spot("dock_master", 14.0, -30.0, 0.0, (0.8, -0.6), note="aux pad flight controller")
    sb.add_spot("mechanic", -4.0, -25.2, 0.0, (0.0, 1.0), note="gantry yard mechanic")
    sb.add_spot("worker", -12.0, -34.0, 0.0, (1.0, 0.0), note="straddle crane rigger")
    sb.add_spot("guard", 0.0, -8.0, 0.0, (0.0, -1.0), note="main haul road gate sentry")
    sb.add_spot("leader", cx - 3.0, cy - 0.5, tz + 0.1, (0.0, -1.0), note="extraction depot foreman")
    sb.add_spot("worker", cx + 3.0, cy - 0.5, tz + 0.1, (0.0, -1.0), note="ore telemetry operator")
    sb.add_spot("worker", -20.0, 26.0, tz, (-0.5, 0.85), note="drill rig supervisor")
    sb.add_spot("trader", 4.0, 18.0, tz, (0.0, -1.0), note="Guild ore assay broker")

    sb.add_walk("pads_along_main_road", [
        (-46.0, -36.0, 0.0), (-24.0, -24.0, 0.0), (-24.0, -8.0, 0.0),
        (-4.0, -8.0, 0.0), (8.0, -8.0, 0.0), (8.0, -24.0, 0.0), (32.0, -38.0, 0.0),
    ])
    sb.add_walk("road_up_stairs_to_upper_terrace", [
        (-4.0, -8.0, 0.0), (-4.0, -0.5, 0.0), (-4.0, 5.5, 1.8),
        (-4.0, 11.5, tz), (-4.0, 18.0, tz), (cx, cy, tz + 0.1),
    ])
    sb.add_walk("ramp_and_drill_loop", [
        (8.0, -8.0, 0.0), (8.0, -0.5, 0.0), (8.0, 5.5, 1.8),
        (8.0, 11.5, tz), (-4.0, 18.0, tz), (-20.0, 24.0, tz),
    ])
    sb.set_player_spots((-24.0, -8.0, 0.0, 0.0), (-14.0, -18.0, 0.0, 90.0))
    sb.set_approach((-320.0, -480.0, 190.0), (0.50, 0.78, -0.36))


def build_mid_freight_depot(sb: SiteBuilder) -> None:
    """Sites 23-25: ~140-165 m Regional Agrarian / Overland Freight Crossroads Depot.

    - Site 23 (Cloverfield Agrarian Hub, visual_theme=frontier_timber_concrete): Grounded
      concrete-steel-timber field halls, storage warehouses & paved freight road!
    - Sites 24-25 (Orchard Logistics & Alder Crossroads, visual_theme=concord_civic): Concord
      civic trade/freight depots with paved crossroads, customs gatehouse, warehouses & arcade shops!
    """
    idx = sb.spec["index"]
    is_agrarian = (sb.spec["visual_theme"] == "frontier_timber_concrete")

    # 1. Theme-Matched Internal Walkway Spine (ZERO dangling highway stubs shooting off into grass!)
    if is_agrarian:
        # Frontier Timber-Concrete: weathered cedar boardwalks & stepping-stone footpaths (NO car roads!)
        for bx in (-24.0, -12.0, 0.0, 12.0, 24.0):
            sb.add("gw_frontier_boardwalk_12m", bx, 0.0, 0.0, 0.0)
        sb.add("gw_frontier_boardwalk_12m", -8.0, -14.0, 0.0, 90.0)
        sb.add("gw_frontier_boardwalk_12m", -8.0, -26.0, 0.0, 90.0)
        sb.add("gw_gravel_dirt_track_16m", 8.0, 8.0, -0.04, 90.0, scale=0.85)
    else:
        # Concord Civic: short honed-stone sci-fi pedestrian concourse terminating cleanly inside depot!
        for rx in (-40.0, -24.0, 24.0):
            sb.add("gw_paved_road_straight_16m", rx, 0.0, 0.0, 0.0)
        sb.add("gw_paved_road_intersection_16m", -8.0, 0.0, 0.0, 0.0)
        sb.add("gw_paved_road_intersection_16m", 8.0, 0.0, 0.0, 0.0)
        sb.add("gw_paved_road_straight_16m", -8.0, -16.0, 0.0, 90.0)
        sb.add("gw_frontier_boardwalk_12m", 38.0, 0.0, 0.0, 0.0)

    # 2. Twin Landing Pads on South Apron (Z = 0.0)
    sb.add("rf3_cargo_pad_apron_36m", -42.0, -34.0, 0.0, 0.0)
    sb.add_pad("PAD 01", -42.0, -34.0, 0.0, 0.0, 16.5)
    sb.add("ard_cliff_starport_apron_28m", 38.0, -34.0, 0.0, 180.0)
    sb.add_pad("PAD 02", 38.0, -34.0, 0.0, 180.0, 13.0)

    # 3. Engineered Concrete Yard Terraces & Central Plaza
    sb.add("gw_plaza_courtyard_tile_16m", 8.0, 18.0, 0.0, 0.0)
    sb.add("gw_concrete_terrace_pad_24m", 36.0, 22.0, 0.0, 0.0)
    sb.add("gw_concrete_terrace_pad_24m", -36.0, 24.0, 0.0, 0.0)
    sb.add("gw_concrete_terrace_pad_24m", 10.0, -28.0, 0.0, 0.0)
    sb.add("gw_metal_walkway_deck_8m", -16.0, -28.0, 0.0, 0.0)
    sb.add("gw_retaining_embankment_wall_16m", 36.0, 35.5, 0.0, 0.0)
    sb.add("gw_retaining_embankment_wall_16m", -36.0, 37.5, 0.0, 0.0)
    # Outlying East field storage & crew terrace woven into meadow/trees (brings Small span cleanly to ~155m)
    sb.add("gw_frontier_boardwalk_12m", 56.0, 18.0, 0.0, 12.0)
    sb.add("gw_concrete_terrace_pad_12m", 72.0, 22.0, 0.0, -8.0)
    sb.add("ard_crew_habitat_terrace_18m", 72.0, 22.0, 0.0, 172.0)

    # 4. Visual-Theme-Cohesive Working Structures (ONE unified look per site!)
    if is_agrarian:
        # Frontier Concrete-Steel-Timber Agrarian Export Hub
        sb.add("ard_cantilever_research_pavilion_32m", -36.0, 24.0, 0.0, 0.0)
        sb.add("ard_field_supply_depot_16m", 32.0, 22.0, 0.0, 180.0)
        sb.add("ard_field_supply_depot_16m", 52.0, 22.0, 0.0, 180.0)
        sb.add("ard_crew_habitat_terrace_18m", 8.0, 34.0, 0.0, 180.0)
        sb.add("ard_atmo_sensor_spire_34m", -56.0, 28.0, 0.0, 0.0)
        sb.add("cg1_iso_freight_pod_cluster_16m", 10.0, -28.0, 0.0, 0.0)
        sb.add("cg1_iso_freight_pod_cluster_16m", 24.0, -14.0, 0.0, 90.0)
        # Poor Frontier Tarp-Homestead Camp flanking the agrarian boardwalk (`jakku_village_kit` Arden frontier!)
        sb.add("jv_arden_tarp_homestead_tent_8m", -44.0, 4.0, 0.0, 0.0)
        sb.add("jv_arden_timber_lean_to_shack_6m", -56.0, -4.0, 0.0, 90.0)
        sb.add("jv_salvage_sorting_bench_4m", -34.5, -5.5, 0.0, 180.0)
        sb.add("jv_water_drum_barrel_cluster_4m", -48.0, -8.0, 0.0, 15.0)
        sb.add("jv_burlap_sack_cargo_pile_4m", -36.5, 5.5, 0.0, -20.0)
        sb.add("jv_pole_lantern_and_pennant_6m", -40.5, -4.0, 0.0, 0.0)
        sb.add("jv_sandbag_berm_fence_6m", -56.5, 6.5, 0.0, 20.0)
        sb.add_lamp(-44.0, 1.0, 3.6, kind="homestead_lantern", colour=(1.0, 0.80, 0.46), lumens=42000.0, radius_m=22.0)
        sb.add_walk("agrarian_homestead_spur", [
            (-8.0, 0.0, 0.0), (-24.0, 0.0, 0.0), (-36.0, 0.0, 0.0), (-44.0, -1.0, 0.0), (-50.5, -4.0, 0.0),
        ])
    else:
        # Concord Civic Regional Trade & Logistics Crossroads
        sb.add("st2_perimeter_gatehouse_24m", -22.0, 0.0, 0.0, 90.0)
        sb.add("st2_cargo_customs_warehouse_28m", 36.0, 22.0, 0.0, 180.0)
        sb.add("st2_customs_trade_hall_interior_32m", -36.0, 24.0, 0.0, 0.0)
        sb.add("st2_arcade_townhouse_wide_20m", 10.0, 36.0, 0.0, 180.0)
        sb.add("st2_arcade_townhouse_narrow_12m", 24.0, -18.0, 0.0, 0.0)
        sb.add("cg1_dispatch_control_interior_20m", 10.0, -28.0, 0.0, 0.0)
        sb.add("cg1_iso_freight_pod_cluster_16m", 46.0, -14.0, 0.0, 90.0)
        if idx == 25:
            sb.add("st2_control_tower_monolith_36m", -56.0, -18.0, 0.0, 0.0)

    # Civic & yard details
    sb.add("mkf_street_kiosk_counter_4m", 14.0, 14.0, 0.0, 225.0)
    sb.add("mkf_civic_planter_bench_4m", 4.0, 16.0, 0.0, 90.0)
    sb.add("mkf_street_lamp_arch_4m", 2.0, 8.0, 0.0, 0.0)
    sb.add("mkf_street_lamp_arch_4m", 14.0, 8.0, 0.0, 180.0)
    sb.add("mkl_holo_directory_kiosk", 8.0, 14.0, 0.0, 180.0)
    sb.add("mkh_cryo_fuel_cart", -24.0, -34.0, 0.0, 45.0)
    sb.add("mkh_mobile_power_apu_cart", 22.0, -34.0, 0.0, 135.0)
    sb.add("mkf_strapped_cargo_cluster", 28.0, 10.0, 0.0, 15.0)

    sb.add_lamp(-42.0, -34.0, 8.0, kind="pad", colour=(1.0, 0.90, 0.72), lumens=90000.0, radius_m=38.0)
    sb.add_lamp(38.0, -34.0, 8.0, kind="pad", colour=(1.0, 0.90, 0.72), lumens=82000.0, radius_m=36.0)
    sb.add_lamp(8.0, 18.0, 7.0, kind="plaza", colour=(1.0, 0.88, 0.70), lumens=68000.0, radius_m=30.0)

    sb.add_spot("dock_master", -22.0, -28.0, 0.0, (-1.0, 0.0), note="pad cargo coordinator")
    sb.add_spot("trader", 13.0, 13.0, 0.0, (-0.7, -0.7), note="plaza market stall")
    sb.add_spot("leader", 8.0, 26.0, 0.0, (0.0, -1.0), note="depot steward")
    sb.add_spot("worker", 30.0, 12.0, 0.0, (0.0, -1.0), note="warehouse loader")
    sb.add_spot("farmer" if is_agrarian else "worker", -24.0, 14.0, 0.0, (0.6, -0.8), note="grain/freight inspector")
    sb.add_spot("mechanic", 18.0, -26.0, 0.0, (1.0, 0.0), note="APU deck mechanic")
    sb.add_spot("guard", -8.0, 6.0, 0.0, (0.0, -1.0), note="crossroads watch")
    sb.add_spot("traveller", 4.8, 16.0, 0.0, (1.0, 0.0), pose="sit", note="hauler crew resting")

    sb.add_walk("pads_to_crossroads", [
        (-42.0, -34.0, 0.0), (-24.0, -30.0, 0.0), (-8.0, -24.0, 0.0),
        (-8.0, 0.0, 0.0), (8.0, 0.0, 0.0), (22.0, -18.0, 0.0), (38.0, -34.0, 0.0),
    ])
    sb.add_walk("crossroads_to_plaza_and_warehouses", [
        (8.0, 0.0, 0.0), (8.0, 18.0, 0.0), (8.0, 28.0, 0.0),
    ])
    sb.add_walk("plaza_to_east_warehouse", [
        (8.0, 18.0, 0.0), (22.0, 18.0, 0.0), (30.0, 12.0, 0.0),
    ])
    sb.set_player_spots((-8.0, -10.0, 0.0, 90.0), (0.0, -18.0, 0.0, 0.0))
    sb.set_approach((-340.0, -480.0, 185.0), (0.52, 0.76, -0.36))


def build_mid_coastal_wharf(sb: SiteBuilder) -> None:
    """Sites 26-28: ~150-175 m Concrete Coastal Logistics Wharf & Sea-Dock (ZERO Subnautica Pods!)."""
    vtheme = sb.spec["visual_theme"]
    is_naval = (sb.spec["index"] == 28)
    tz = 3.6

    # 1. Waterfront Concrete Cargo Quay along South/-X sea edge (X = -46)
    sb.add("cg1_unified_heavy_cargo_deck_76m", -44.0, 0.0, 0.0, 90.0)
    sb.add_pad("BERTH 01", -44.0, -19.0, 0.6, 180.0, 14.5)
    sb.add_pad("BERTH 02", -44.0, 19.0, 0.6, 180.0, 14.5)
    sb.add("cg1_cantilever_port_crane_48m", -18.0, -20.0, 0.0, -90.0)

    # Retaining seawalls extending North & South of the heavy cargo deck
    for wy in (-52.0, 52.0):
        sb.add("gw_retaining_embankment_wall_16m", -36.0, wy, 0.0, 270.0)

    # 2. Theme-Matched Quay Corridor (X = -4) & Inland Stair Link (Y = 0) — ZERO dangling road stubs!
    if vtheme == "frontier_timber_concrete":
        for ry in (-30.0, -18.0, -6.0, 6.0, 18.0, 30.0):
            sb.add("gw_frontier_boardwalk_12m", -4.0, ry, 0.0, 90.0)
        for rx in (8.0, 20.0, 32.0):
            sb.add("gw_frontier_boardwalk_12m", rx, 0.0, 0.0, 0.0)
    else:
        for ry in (-32.0, -16.0, 16.0, 32.0):
            sb.add("gw_industrial_deckway_16m", -4.0, ry, 0.0, 90.0)
        sb.add("gw_industrial_junction_16m", -4.0, 0.0, 0.0, 0.0)
        for rx in (12.0, 28.0):
            sb.add("gw_industrial_deckway_16m", rx, 0.0, 0.0, 0.0)

    # 3. Concrete Yard Terraces + Stepped Inland Terrace (Z=+3.6m)
    sb.add("gw_concrete_terrace_pad_24m", 24.0, -24.0, 0.0, 0.0)
    sb.add("gw_concrete_terrace_pad_24m", 24.0, 24.0, 0.0, 0.0)
    sb.add("gw_concrete_grand_stairs_8m", 46.0, 18.0, tz - 4.0, 0.0)
    sb.add("gw_access_ramp_12m", 46.0, -18.0, 0.0, 0.0)
    sb.add("gw_concrete_terrace_pad_24m", 64.0, 16.0, tz, 0.0)
    sb.add("gw_concrete_terrace_pad_24m", 64.0, -16.0, tz, 0.0)
    for wy in (-24.0, -8.0, 8.0, 24.0):
        sb.add("gw_retaining_embankment_wall_16m", 52.0, wy, tz, 270.0)
    sb.add("gw_metal_walkway_deck_8m", -18.0, 6.0, 0.0, 0.0)

    # 4. Visual-Theme-Cohesive Coastal Dock Buildings
    if is_naval:
        sb.add("m45_outpost_command_bunker", 64.0, 14.0, tz, 270.0)
        sb.add("ard_atmo_sensor_spire_34m", 66.0, -18.0, tz, 0.0)
        sb.add("ard_field_supply_depot_16m", 24.0, 24.0, 0.0, 270.0)
        sb.add("cg1_iso_freight_pod_cluster_16m", 24.0, -24.0, 0.0, 0.0)
        sb.add("gw_perimeter_security_fence_12m", 44.0, 36.0, 0.0, 180.0)
        sb.add("gw_perimeter_security_fence_12m", 44.0, -36.0, 0.0, 0.0)
    elif vtheme == "frontier_timber_concrete":
        sb.add("ard_cantilever_research_pavilion_32m", 26.0, 24.0, 0.0, 270.0)
        sb.add("ard_field_supply_depot_16m", 24.0, -22.0, 0.0, 0.0)
        sb.add("ard_crew_habitat_terrace_18m", 64.0, 16.0, tz, 270.0)
        sb.add("ard_atmo_sensor_spire_34m", 64.0, -16.0, tz, 270.0)
    else:
        sb.add("cg1_sorting_warehouse_interior_44m", 26.0, 28.0, 0.0, 90.0, scale=0.82)
        sb.add("cg1_dispatch_control_interior_20m", 24.0, -22.0, 0.0, 0.0)
        sb.add("rf3_cryo_tank_monolith_32m", 64.0, -16.0, tz, 0.0, scale=0.82)
        sb.add("cg1_iso_freight_pod_cluster_16m", 64.0, 16.0, tz, 90.0)
        sb.add("cg1_freight_dispatch_tower_38m", -16.0, 44.0, 0.0, -90.0, scale=0.85)

    sb.add("mkh_cryo_fuel_cart", -22.0, -28.0, 0.6, 45.0)
    sb.add("mkh_mobile_power_apu_cart", -22.0, 28.0, 0.6, 135.0)
    sb.add("mk_floodlight_bank__industrial_heavy", -14.0, -34.0, 0.0, -45.0)
    sb.add("mk_floodlight_bank__industrial_heavy", -14.0, 34.0, 0.0, -135.0)
    sb.add("mkf_strapped_cargo_cluster", 8.0, -14.0, 0.0, 15.0)

    sb.add_lamp(-44.0, -19.0, 10.0, kind="pad", colour=(1.0, 0.90, 0.72), lumens=120000.0, radius_m=42.0)
    sb.add_lamp(-44.0, 19.0, 10.0, kind="pad", colour=(1.0, 0.90, 0.72), lumens=120000.0, radius_m=42.0)
    sb.add_lamp(-4.0, 0.0, 8.0, kind="road", colour=(0.82, 0.94, 1.0), lumens=75000.0, radius_m=34.0)

    sb.add_spot("dock_master", -22.0, -6.0, 0.6, (-1.0, 0.0), note="quay berth master")
    sb.add_spot("worker", -20.0, 18.0, 0.6, (0.0, -1.0), note="port crane rigger")
    sb.add_spot("guard", -4.0, -8.0, 0.0, (-1.0, 0.0), note="quay road watch")
    sb.add_spot("trader", 18.0, -14.0, 0.0, (-1.0, 0.0), note="sea-dock manifest clerk")
    sb.add_spot("worker", 18.0, 16.0, 0.0, (0.0, -1.0), note="warehouse cargo handler")
    sb.add_spot("leader", 58.0, 12.0, tz, (-1.0, 0.0), note="upper wharf supervisor")
    sb.add_spot("mechanic", 58.0, -14.0, tz, (-1.0, 0.0), note="pump & crane technician")

    sb.add_walk("berths_to_quay_road", [
        (-44.0, -19.0, 0.6), (-24.0, -6.0, 0.5), (-4.0, 0.0, 0.0),
        (-24.0, 10.0, 0.5), (-44.0, 19.0, 0.6),
    ])
    sb.add_walk("quay_road_to_upper_terrace", [
        (-4.0, 0.0, 0.0), (20.0, 0.0, 0.0), (36.0, 0.0, 0.0),
        (40.0, 18.0, 0.0), (46.0, 18.0, 1.8), (52.0, 18.0, tz), (58.0, 12.0, tz),
    ])
    sb.add_walk("ramp_down_loop", [
        (58.0, 12.0, tz), (58.0, -18.0, tz), (46.0, -18.0, 1.8),
        (40.0, -18.0, 0.0), (36.0, 0.0, 0.0),
    ])
    sb.set_player_spots((-14.0, 0.0, 0.2, 0.0), (-4.0, -16.0, 0.0, 90.0))
    sb.set_approach((-480.0, -60.0, 190.0), (0.94, 0.10, -0.32))


def build_mid_mil_checkpoint(sb: SiteBuilder) -> None:
    """Sites 29-31 (Arden Defense): ~145-165 m forward military checkpoint & armored patrol base."""
    tz = 3.6

    # 1. Heavy Industrial Tactical Deckway connecting Pads -> Command Bastion Stairs/Ramp (ZERO dangling road stubs!)
    for rx in (-40.0, -24.0, 8.0, 24.0):
        sb.add("gw_industrial_deckway_16m", rx, 0.0, 0.0, 0.0)
    sb.add("gw_industrial_junction_16m", -8.0, 0.0, 0.0, 0.0)
    sb.add("gw_industrial_deckway_16m", -8.0, -16.0, 0.0, 90.0)
    sb.add("gw_industrial_deckway_16m", -8.0, 12.0, 0.0, 90.0, scale=0.72)

    # 2. Dual Armored Dropship Landing Pads (South Wing, Z=0.0)
    sb.add("mc3_capital_pad_24m", -40.0, -34.0, 0.0, 0.0)
    sb.add_pad("PAD ALPHA", -40.0, -34.0, 0.05, 0.0, 12.2)
    sb.add("mc3_capital_pad_24m", 24.0, -34.0, 0.0, 0.0)
    sb.add_pad("PAD BRAVO", 24.0, -34.0, 0.05, 0.0, 12.2)

    # Motor-Pool Concrete Terrace & Blast Deflectors
    sb.add("gw_concrete_terrace_pad_24m", -8.0, -34.0, 0.0, 0.0)
    sb.add("mc3_blast_deflector_16m", -40.0, -18.0, 0.0, 0.0)
    sb.add("mc3_blast_deflector_16m", 24.0, -18.0, 0.0, 0.0)

    # 3. Stepped Upper Command Bastion Terrace (Z = +3.6m, North of Base Road)
    for rx in (-40.0, -24.0, 24.0, 40.0):
        sb.add("gw_retaining_embankment_wall_16m", rx, 14.0, tz, 0.0)
    sb.add("gw_concrete_grand_stairs_8m", -8.0, 18.0, tz - 4.0, 90.0)
    sb.add("gw_access_ramp_12m", 8.0, 18.0, 0.0, 90.0)
    for tx in (-24.0, 0.0, 24.0):
        sb.add("gw_concrete_terrace_pad_24m", tx, 36.0, tz, 0.0)

    # 4. Hardened Command Bunker, Garrison Barracks Blocks & Radar Spire
    sb.add("m45_outpost_command_bunker", 0.0, 36.0, tz, 0.0)
    sb.add("mc3_garrison_block_16m", -28.0, 38.0, tz, 0.0, scale=0.82)
    sb.add("mc3_garrison_block_16m", 28.0, 38.0, tz, 0.0, scale=0.82)
    sb.add("ard_atmo_sensor_spire_34m", -42.0, 34.0, tz, 20.0)
    sb.add("mc3_fuel_coolant_farm_16m", 44.0, 22.0, 0.0, 0.0)
    sb.add("ard_field_supply_depot_16m", -44.0, 20.0, 0.0, 90.0)

    # Perimeter Security Fencing & Checkpoint Turrets
    for fx in (-54.0, -42.0, 36.0, 48.0):
        sb.add("gw_perimeter_security_fence_12m", fx, -52.0, 0.0, 0.0)
        sb.add("gw_perimeter_security_fence_12m", fx, 54.0, tz, 180.0)
    sb.add("mkh_automated_point_turret", -26.0, -6.5, 0.0, 180.0)
    sb.add("mkh_automated_point_turret", 26.0, -6.5, 0.0, 0.0)
    sb.add("mkh_deployable_cover_barricade", -22.0, 6.0, 0.0, 90.0)
    sb.add("mkh_deployable_cover_barricade", 22.0, 6.0, 0.0, 270.0)
    sb.add("mkh_rifle_weapon_rack_4m", -6.0, 29.0, tz, 0.0, pal=1)
    sb.add("mkh_eva_suit_locker_bay", 6.0, 29.0, tz, 0.0, pal=1)
    sb.add("mkh_cryo_fuel_cart", -22.0, -34.0, 0.0, 180.0)
    sb.add("mkh_ordnance_loader_pallet", 8.0, -34.0, 0.0, 0.0)
    sb.add("mk_floodlight_bank__military_heavy", -16.0, -22.0, 0.0, 210.0)
    sb.add("mk_floodlight_bank__military_heavy", 4.0, -22.0, 0.0, 150.0)

    sb.add_lamp(-40.0, -34.0, 8.0, kind="pad", colour=(0.86, 0.94, 1.0), lumens=95000.0, radius_m=38.0)
    sb.add_lamp(24.0, -34.0, 8.0, kind="pad", colour=(0.86, 0.94, 1.0), lumens=95000.0, radius_m=38.0)
    sb.add_lamp(0.0, 26.0, tz + 6.0, kind="bastion", colour=(1.0, 0.82, 0.56), lumens=75000.0, radius_m=32.0)

    sb.add_spot("guard", -24.0, -4.5, 0.0, (-1.0, 0.0), note="west highway checkpoint guard")
    sb.add_spot("guard", 24.0, -4.5, 0.0, (1.0, 0.0), note="east highway checkpoint guard")
    sb.add_spot("dock_master", -20.0, -28.0, 0.0, (-1.0, -0.3), note="dropship marshal")
    sb.add_spot("mechanic", -6.0, -34.0, 0.0, (1.0, 0.0), note="motor-pool technician")
    sb.add_spot("leader", 0.0, 27.0, tz, (0.0, -1.0), note="checkpoint commander")
    sb.add_spot("guard", -10.0, 26.0, tz, (0.0, -1.0), note="upper bastion sentry")
    sb.add_spot("worker", 10.0, 26.0, tz, (-0.5, -0.85), note="radar comms tech")

    sb.add_walk("pads_to_highway", [
        (-40.0, -34.0, 0.05), (-22.0, -34.0, 0.0), (-8.0, -34.0, 0.0),
        (8.0, -34.0, 0.0), (24.0, -34.0, 0.05),
    ])
    sb.add_walk("motorpool_up_to_command_bastion", [
        (-8.0, -34.0, 0.0), (-8.0, -16.0, 0.0), (-8.0, 0.0, 0.0),
        (-8.0, 12.0, 0.0), (-8.0, 18.0, 1.8), (-8.0, 24.0, tz), (0.0, 27.0, tz),
    ])
    sb.add_walk("highway_patrol", [
        (-40.0, 0.0, 0.0), (-8.0, 0.0, 0.0), (8.0, 0.0, 0.0), (40.0, 0.0, 0.0),
    ])
    sb.set_player_spots((-8.0, -12.0, 0.0, 90.0), (-16.0, -26.0, 0.0, 45.0))
    sb.set_approach((-300.0, -480.0, 195.0), (0.48, 0.78, -0.38))


def build_mid_salvage_engineering(sb: SiteBuilder) -> None:
    """Sites 32-34: ~135-150 m concrete-steel-timber ship-repair & engineering yard (ZERO desert adobe!)."""
    is_kites = (sb.spec["faction"] == "Kites")

    # 1. Organic Theme-Matched Salvage Yard Spine (Timber Boardwalk / Industrial Deckway — ZERO dangling stubs!)
    if sb.spec["visual_theme"] == "frontier_timber_concrete":
        for rx in (-30.0, -18.0, -6.0, 6.0, 18.0, 30.0):
            sb.add("gw_frontier_boardwalk_12m", rx, 0.0, 0.0, 0.0)
        sb.add("gw_frontier_boardwalk_12m", 0.0, 12.0, 0.0, 90.0)
    else:
        for rx in (-32.0, -16.0, 16.0, 32.0):
            sb.add("gw_industrial_deckway_16m", rx, 0.0, 0.0, 0.0)
        sb.add("gw_industrial_junction_16m", 0.0, 0.0, 0.0, 0.0)

    # 2. Dual Armored Concrete Repair Pads + Heavy Straddle Gantry / Crane
    sb.add("ard_cliff_starport_apron_28m", -30.0, -28.0, 0.0, 0.0)
    sb.add_pad("REPAIR PAD 01", -30.0, -28.0, 0.0, 0.0, 13.0)
    sb.add("ard_cliff_starport_apron_28m", 28.0, -28.0, 0.0, 0.0)
    sb.add_pad("REPAIR PAD 02", 28.0, -28.0, 0.0, 0.0, 13.0)
    sb.add("rf3_straddle_gantry_crane_42m", -1.0, -28.0, 0.0, 0.0, scale=0.72)

    # 3. Engineered Concrete Terraces, Culvert Footbridge, Metal Walkways & Retaining Walls
    sb.add("gw_concrete_terrace_pad_24m", -1.0, -26.0, 0.0, 0.0)
    sb.add("gw_concrete_terrace_pad_24m", -26.0, 24.0, 0.0, 0.0)
    sb.add("gw_concrete_terrace_pad_24m", 26.0, 24.0, 0.0, 0.0)
    sb.add("gw_culvert_footbridge_12m", 0.0, 24.0, 0.0, 0.0)
    sb.add("gw_metal_walkway_deck_8m", -14.0, -22.0, 0.0, 0.0)
    sb.add("gw_metal_walkway_deck_8m", 12.0, -22.0, 0.0, 0.0)
    for rx in (-26.0, 26.0):
        sb.add("gw_retaining_embankment_wall_16m", rx, 37.5, 0.0, 0.0)

    # 4. Engineering Supply Depot, Navigable Crew/Repair Hall & Parts Yard (Concrete-Steel-Timber!)
    sb.add("ard_field_supply_depot_16m", -26.0, 24.0, 0.0, 180.0)
    sb.add("ard_crew_habitat_terrace_18m", -48.0, 22.0, 0.0, 180.0)
    cx, cy = 26.0, 24.0
    sb.add("ard_cantilever_biolab_interior_24m", cx, cy, 0.0, 180.0)
    sb.add("mkf_cantina_bar_module_4m", cx - 4.0, cy + 3.0, 0.08, 180.0, pal=1)
    sb.add("mkf_padded_booth_table_4m", cx + 4.0, cy + 2.0, 0.08, 90.0, pal=1)
    sb.add("mkf_padded_booth_table_4m", cx + 4.0, cy - 2.0, 0.08, 90.0, pal=1)
    sb.add("mkf_tool_workbench_4m", cx - 4.5, cy - 3.0, 0.08, 0.0, pal=1)

    sb.add("rf3_container_stack_block_16m", 48.0, 22.0, 0.0, 90.0)
    sb.add("rf3_container_stack_block_16m", -50.0, -24.0, 0.0, 90.0)
    # Outlying East lumber/salvage storage terrace & West timber bunkhouse (clean Small ~152-160m span!)
    sb.add("gw_frontier_boardwalk_12m", 62.0, 20.0, 0.0, 8.0)
    sb.add("gw_concrete_terrace_pad_12m", 76.0, 22.0, 0.0, -10.0)
    sb.add("ard_field_supply_depot_16m", 76.0, 22.0, 0.0, 260.0)
    sb.add("gw_concrete_terrace_pad_12m", -66.0, 20.0, 0.0, 12.0)
    sb.add("ard_crew_habitat_terrace_18m", -66.0, 20.0, 0.0, 192.0)

    if is_kites:
        for fx in (-42.0, -30.0, 30.0, 42.0):
            sb.add("gw_perimeter_security_fence_12m", fx, -44.0, 0.0, 0.0)
        sb.add("mkh_automated_point_turret", -12.0, -8.0, 0.0, 210.0)
        sb.add("mkh_automated_point_turret", 12.0, -8.0, 0.0, 150.0)
    else:
        sb.add("mkf_street_kiosk_counter_4m", 10.0, 12.0, 0.0, 180.0)
        sb.add("mkf_civic_planter_bench_4m", -10.0, 12.0, 0.0, 0.0)

    sb.add("mkf_tool_workbench_4m", -4.0, -18.0, 0.0, 0.0)
    sb.add("mkf_strapped_cargo_cluster", 6.0, -18.0, 0.0, 30.0)
    sb.add("mkh_welding_bot_arm_pedestal", -10.0, -24.0, 0.0, 90.0)
    sb.add("mk_floodlight_bank__industrial_heavy", -12.0, -12.0, 0.0, 215.0)
    sb.add("mk_floodlight_bank__industrial_heavy", 12.0, -12.0, 0.0, 145.0)

    # Poor Arden Timber/Salvage Camp Homestead Steads (`jakku_village_kit` Arden frontier variants!)
    is_frontier_camp = (sb.spec["visual_theme"] == "frontier_timber_concrete")
    if is_frontier_camp:
        sb.add("jv_arden_tarp_homestead_tent_8m", 52.0, -4.0, 0.0, -90.0)
        sb.add("jv_arden_timber_lean_to_shack_6m", -46.0, 2.0, 0.0, 90.0)
        sb.add("jv_salvage_sorting_bench_4m", 42.0, -10.5, 0.0, 180.0)
        sb.add("jv_water_drum_barrel_cluster_4m", 46.0, 4.5, 0.0, 25.0)
        sb.add("jv_burlap_sack_cargo_pile_4m", -39.5, -6.5, 0.0, -15.0)
        sb.add("jv_pole_lantern_and_pennant_6m", 39.5, -2.0, 0.0, 0.0)
        sb.add("jv_pole_lantern_and_pennant_6m", -37.5, 2.0, 0.0, 180.0)
        sb.add("jv_sandbag_berm_fence_6m", 60.5, -12.0, 0.0, 70.0)
        sb.add_lamp(48.0, -4.0, 3.8, kind="homestead_lantern", colour=(1.0, 0.78, 0.44), lumens=44000.0, radius_m=22.0)
        sb.add_lamp(-42.0, 2.0, 3.6, kind="homestead_lantern", colour=(1.0, 0.78, 0.44), lumens=38000.0, radius_m=20.0)

    sb.add_lamp(-30.0, -28.0, 6.5, kind="pad", colour=(1.0, 0.84, 0.56), lumens=78000.0, radius_m=34.0)
    sb.add_lamp(28.0, -28.0, 6.5, kind="pad", colour=(1.0, 0.84, 0.56), lumens=78000.0, radius_m=34.0)
    sb.add_lamp(cx, cy, 4.8, kind="cantina", colour=(1.0, 0.78, 0.46), lumens=44000.0, radius_m=22.0)

    sb.add_spot("dock_master", -14.0, -22.0, 0.0, (-1.0, 0.0), note="repair bay foreman")
    sb.add_spot("mechanic", -4.0, -19.2, 0.0, (0.0, 1.0), note="welding thruster struts")
    sb.add_spot("worker", 8.0, -22.0, 0.0, (1.0, 0.0), note="gantry crane rigger")
    sb.add_spot("bartender", cx - 4.0, cy + 4.2, 0.08, (0.0, -1.0), note="pilot lounge host")
    sb.add_spot("traveller", cx + 3.0, cy + 2.0, 0.08, (1.0, 0.0), pose="sit", note="freighter pilot")
    sb.add_spot("leader", -22.0, 14.0, 0.0, (0.4, -0.9), note="yard chief by supply depot")
    sb.add_spot("guard", 0.0, -6.0, 0.0, (0.0, -1.0), note="yard road sentry")

    sb.add_walk("pads_to_road_and_culvert", [
        (-30.0, -28.0, 0.0), (-14.0, -22.0, 0.0), (0.0, -20.0, 0.0),
        (12.0, -22.0, 0.0), (28.0, -28.0, 0.0),
    ])
    sb.add_walk("yard_to_hall_and_depot", [
        (0.0, -20.0, 0.0), (0.0, 0.0, 0.0), (0.0, 24.0, 0.0),
        (16.0, 24.0, 0.0), (cx, cy, 0.08),
    ])
    sb.add_walk("culvert_to_supply_depot", [
        (0.0, 24.0, 0.0), (-14.0, 24.0, 0.0), (-22.0, 15.0, 0.0),
    ])
    if is_frontier_camp:
        sb.add_walk("timber_camp_east_homestead", [
            (0.0, 0.0, 0.0), (28.0, 0.0, 0.0), (45.0, -4.0, 0.0),
        ])
        sb.add_walk("timber_camp_west_shack", [
            (0.0, 0.0, 0.0), (-28.0, 0.0, 0.0), (-40.0, 2.0, 0.0),
        ])
    sb.set_player_spots((0.0, -10.0, 0.0, 90.0), (-8.0, -14.0, 0.0, 45.0))
    sb.set_approach((-300.0, -440.0, 175.0), (0.50, 0.76, -0.38))


def build_small_mil_garrison(sb: SiteBuilder) -> None:
    """Sites 25-27 (Small Military Garrisons, ~220-255 m, 2 pads — incl. recalibrated Fort Halcyon!).

    Single cantilevered carrier flight arm (2 carrier deck berths) + main garrison hangar monolith
    aligned dead-center to runway + 2 flanking angled fighter bays + stepped upper command terrace
    + perimeter orbital railgun turrets & security fencing. Properly calibrated as `Small`!
    """
    idx = sb.spec["index"]
    tz = 3.6

    # 1. Single Cantilevered Double-Wide Carrier Arm (scale 0.72 -> ~104m prow reaching X=-124m)
    sb.add("m45_double_wide_carrier_arm_144m", -20.0, 0.0, 0.08, -90.0, scale=0.72)
    for px in (-48.0, -78.0, -106.0):
        sb.add("mc3_viaduct_pier_60m", px, -11.5, -1.5, 0.0, scale=0.78)
        sb.add("mc3_viaduct_pier_60m", px, 11.5, -1.5, 0.0, scale=0.78)
    sb.add_pad("DECK ALPHA", -64.5, 7.4, 0.10, 180.0, 11.5)
    sb.add_pad("DECK BRAVO", -86.2, -7.4, 0.10, 180.0, 11.5)

    # 2. Compact Fortified Concrete Apron + Industrial Deckways (ZERO car lanes, ZERO dangling stubs!)
    for tx in (-8.0, 16.0, 40.0, 62.0):
        for ty in (-36.0, -12.0, 12.0, 36.0):
            sb.add("gw_concrete_terrace_pad_24m", tx, ty, 0.0, 0.0)
    for wy in (-28.0, -16.0, 16.0, 28.0):
        sb.add("gw_retaining_embankment_wall_16m", -20.0, wy, 0.0, 90.0)

    sb.add("gw_industrial_junction_16m", -20.0, -56.0, 0.0, 0.0)
    sb.add("gw_industrial_junction_16m", -20.0, 64.0, 0.0, 0.0)
    sb.add("gw_industrial_junction_16m", 76.0, -56.0, 0.0, 0.0)
    sb.add("gw_industrial_junction_16m", 76.0, 64.0, 0.0, 0.0)
    for rx in (-4.0, 12.0, 28.0, 44.0, 60.0):
        sb.add("gw_industrial_deckway_16m", rx, -56.0, 0.0, 0.0)
        sb.add("gw_industrial_deckway_16m", rx, 64.0, 0.0, 0.0)
    for ry in (-40.0, -24.0, 24.0, 40.0, 52.0):
        sb.add("gw_industrial_deckway_16m", -20.0, ry, 0.0, 90.0)
    for ry in (-40.0, -24.0, -8.0, 8.0, 24.0, 40.0, 52.0):
        sb.add("gw_industrial_deckway_16m", 76.0, ry, 0.0, 90.0)

    # 3. Main Garrison Hangar Monolith (true 1:1 scale=1.0 -> maw dead-aligned at Y=0!) + Crowned Control Tower HQ!
    sb.add("m45_garrison_hangar_monolith", 26.0, 16.0, 0.0, -90.0, scale=1.0)
    twr_x, twr_y, twr_z = oic._xform_pt((-17.5, +9.5, +8.0), (26.0, 16.0, 0.0), -90.0)
    sb.add("m45_garrison_control_tower_32m", twr_x, twr_y, twr_z, -90.0, scale=1.0, emit_clear_box=False)
    gar_int = oic.compose_outpost_interior("shell_garrison_hangar_monolith", origin=(26.0, 16.0, 0.0), yaw_deg=-90.0, variant_seed=idx - 25)
    assert gar_int["validation"]["passed"], f"Fort garrison interior failed audit: {gar_int['validation']}"
    oic.emit_site_v2_records(sb, gar_int, pal=1, tag="fort_garrison", emit_clear_box=False)

    sb.add("mc3_angled_hangar_bay_24m", 24.0, -38.0, 0.0, -108.0, scale=0.86)
    sb.add("mc3_angled_hangar_bay_24m", 52.0, -38.0, 0.0, -108.0, scale=0.86)
    # Navigable hangar deck holo-station tucked neatly inside the 28m open capital Hangar Bay
    sb.add("mc3_int_fleet_holo_table", 22.0, -2.0, 0.1, 0.0, pal=1)
    sb.add("mkh_rifle_weapon_rack_4m", 16.0, -9.5, 0.1, 0.0, pal=1)
    sb.add("mkh_eva_suit_locker_bay", 26.0, -9.5, 0.1, 0.0, pal=1)
    sb.add("mkh_tactical_briefing_wall_4m", 36.0, -2.0, 0.1, -90.0, pal=1)

    # 4. Stepped Upper Command & Barracks Terrace (X = +88..+122, Z = +3.6m)
    for wy in (-48.0, -32.0, 0.0, 32.0, 48.0):
        sb.add("gw_retaining_embankment_wall_16m", 90.0, wy, tz, 270.0)
    sb.add("gw_access_ramp_12m", 84.0, -16.0, 0.0, 0.0)
    sb.add("gw_concrete_grand_stairs_8m", 84.0, 16.0, tz - 4.0, 0.0)
    for ty in (-36.0, -12.0, 12.0, 36.0):
        sb.add("gw_concrete_terrace_pad_24m", 108.0, ty, tz, 0.0)

    sb.add("mc3_garrison_block_16m", 108.0, 16.0, tz, -90.0, scale=0.92)
    sb.add("m45_outpost_command_bunker", 108.0, -18.0, tz, -90.0, scale=1.0)
    bnk_int = oic.compose_outpost_interior("shell_outpost_command_bunker", origin=(108.0, -18.0, tz), yaw_deg=-90.0, variant_seed=idx - 25)
    assert bnk_int["validation"]["passed"], f"Fort command bunker interior failed audit: {bnk_int['validation']}"
    oic.emit_site_v2_records(sb, bnk_int, pal=1, tag="fort_bunker", emit_clear_box=False)
    sb.add("mc3_garrison_block_16m", 108.0, -44.0, tz, -90.0, scale=0.85)
    if idx == 25:
        sb.add("ard_atmo_sensor_spire_34m", 108.0, 44.0, tz, 0.0, scale=0.86)
    elif idx == 26:
        sb.add("mc3_fuel_coolant_farm_16m", 108.0, 44.0, tz, 0.0, scale=0.90)
    else:
        sb.add("ard_field_supply_depot_16m", 108.0, 44.0, tz, -90.0)

    # 5. Perimeter Orbital Railgun Bastions & Security Fencing
    for rx, ry, ryaw in ((-16.0, -82.0, -40.0), (-16.0, 84.0, 40.0), (88.0, -82.0, -140.0), (88.0, 84.0, 140.0)):
        sb.add("gw_concrete_terrace_pad_12m", rx, ry, 0.0, ryaw)
        sb.add("mc3_orbital_railgun_turret", rx, ry, 0.0, ryaw, scale=0.85)
    for fx in (-8.0, 4.0, 16.0, 28.0, 40.0, 52.0, 64.0):
        sb.add("gw_perimeter_security_fence_12m", fx, -68.0, 0.0, 0.0)
        sb.add("gw_perimeter_security_fence_12m", fx, 76.0, 0.0, 180.0)

    # Flight-line GSE
    sb.add("mkh_mobile_boarding_gantry", -32.0, -13.0, 0.10, 0.0)
    sb.add("mkh_cryo_fuel_cart", -38.0, 13.0, 0.10, 180.0)
    sb.add("mkh_automated_point_turret", -114.0, -9.5, 0.10, -90.0)
    sb.add("mkh_automated_point_turret", -114.0, 9.5, 0.10, -90.0)

    sb.add_lamp(-86.0, 0.0, 10.0, kind="pad", colour=(1.0, 0.84, 0.56), lumens=140000.0, radius_m=48.0)
    sb.add_lamp(22.0, 0.0, 8.0, kind="hangar", colour=(0.72, 0.90, 1.0), lumens=110000.0, radius_m=38.0)
    sb.add_lamp(106.0, 0.0, tz + 12.0, kind="citadel", colour=(1.0, 0.60, 0.36), lumens=120000.0, radius_m=42.0)

    sb.add_spot("dock_master", -30.0, 10.0, 0.10, (-1.0, 0.0), note="carrier flight deck marshal")
    sb.add_spot("mechanic", -34.0, -10.0, 0.10, (0.0, 1.0), note="ordnance line tech")
    sb.add_spot("guard", -14.0, -18.0, 0.0, (-1.0, 0.0), note="apron watch sentry")
    sb.add_spot("guard", -14.0, 18.0, 0.0, (-1.0, 0.0), note="apron watch sentry")
    sb.add_spot("leader", 22.0, 0.0, 0.10, (-1.0, 0.0), note="garrison commander at holo-table")
    sb.add_spot("leader", 98.0, 14.0, tz, (-1.0, 0.0), note="control tower watch officer")
    sb.add_spot("guard", 76.0, -6.0, 0.0, (1.0, 0.0), note="east perimeter sentry")

    sb.add_walk("carrier_deck_to_armory", [
        (-86.2, -7.4, 0.10), (-74.0, 0.0, 0.10), (-64.5, 7.4, 0.10),
        (-42.0, 0.0, 0.10), (-20.0, 0.0, 0.08), (2.0, 0.0, 0.0), (22.0, 0.0, 0.10), (23.5, 0.0, 0.0),
    ])
    sb.add_walk("garrison_ring_to_upper_terrace", [
        (-20.0, 0.0, 0.08), (-20.0, -56.0, 0.0), (76.0, -56.0, 0.0),
        (76.0, -16.0, 0.0), (84.0, -16.0, 1.8), (96.0, -18.0, tz), tuple(bnk_int["pad_spawn"]), (96.0, -16.0, tz),
        (96.0, 16.0, tz), (84.0, 16.0, 1.8), (76.0, 16.0, 0.0),
        (76.0, 64.0, 0.0), (-20.0, 64.0, 0.0), (-20.0, 41.5, 0.0), tuple(gar_int["pad_spawn"]), (-20.0, 41.5, 0.0), (-20.0, 0.0, 0.08),
    ])

    # Cut down flight-obstruction trees along both carrier shoulders & in front of the south angled fighter bays
    # while preserving 100% living green grass + grounded military apron debris/props!
    sb.add_flight_tree_clearing_zone(
        "garrison_flight_apron_clear",
        -132.0, -20.0, -54.0, 36.0, 0.08,
        sweep_axis="x", spine_coord=0.0, anchor_pt=(-42.0, 0.0, 0.10),
    )
    sb.add("m45_outpost_barricade_16m", -44.0, -34.0, 0.0, 90.0, emit_clear_box=False)
    sb.add("mkh_deployable_cover_barricade", -66.0, -28.0, 0.0, 0.0, emit_clear_box=False)
    sb.add("mkh_ordnance_loader_pallet", -54.0, -26.0, 0.0, 0.0, emit_clear_box=False)
    sb.add("mkh_ammo_magazine_crate_bank", -58.0, -31.0, 0.0, 90.0, emit_clear_box=False)
    sb.add("mkh_mobile_power_apu_cart", -34.0, -26.0, 0.0, 180.0, emit_clear_box=False)
    sb.add("mkf_cable_reel_and_hoses", -40.0, -24.0, 0.0, 0.0, emit_clear_box=False)
    sb.add("mkf_strapped_cargo_cluster", -80.0, -30.0, 0.0, 15.0, emit_clear_box=False)
    sb.add("mku_battered_concrete_bollard_row_4m", -48.0, 24.0, 0.0, 0.0, emit_clear_box=False)
    sb.add("mkf_strapped_cargo_cluster", -68.0, 25.0, 0.0, -18.0, emit_clear_box=False)
    sb.add("mk_deck_strobe_bollard", -110.0, -22.0, 0.0, 0.0, scale=1.0, emit_clear_box=False)
    sb.add("mk_deck_strobe_bollard", -110.0, 22.0, 0.0, 0.0, scale=1.0, emit_clear_box=False)

    sb.set_player_spots((-30.0, 0.0, 0.12, 0.0), (-20.0, -24.0, 0.10, 0.0))
    sb.set_approach((-820.0, -40.0, 230.0), (0.96, 0.04, -0.27))


ARCHETYPE_BUILDERS = {
    # Tier 1: Tiny Outposts (01..14, 35-75m, 1 pad)
    "tiny_relay_post": build_tiny_relay_post,
    "tiny_survey_cabin": build_tiny_survey_cabin,
    "tiny_fuel_waystation": build_tiny_fuel_waystation,
    "tiny_prospect_pad": build_tiny_prospect_pad,
    "tiny_coastal_wharf": build_tiny_coastal_wharf,
    # Tier 2: Small Depots, Fortified Garrisons & Camps (15..30, 130-280m, 1-2 pads)
    "small_mining_depot": build_mid_mining_camp,
    "small_freight_depot": build_mid_freight_depot,
    "small_coastal_wharf": build_mid_coastal_wharf,
    "small_mil_garrison": build_small_mil_garrison,
    "small_timber_salvage_camp": build_mid_salvage_engineering,
}


# ==============================================================================
# 5. Strict Automated Validator (Registry, Zero Banned Parts, Clear Boxes, Scale!)
# ==============================================================================
def validate_site(report: dict[str, Any], spec: dict[str, Any], reg: ModularRegistry) -> list[str]:
    errs: list[str] = []
    sid = report.get("site_id", "?")
    tier = spec["tier"]

    if report.get("schema") != "spacegame_modular_site_v2":
        errs.append(f"{sid}: wrong schema {report.get('schema')}")

    blocks = report.get("blocks", [])
    part_ids = report.get("block_part_ids", [])
    if not blocks or len(blocks) != len(part_ids):
        errs.append(f"{sid}: blocks/block_part_ids mismatch")
    for b, pid in zip(blocks, part_ids):
        if b not in reg.ue_to_part:
            errs.append(f"{sid}: block '{b}' missing from registry/groundworks")
        if pid in BANNED_PARTS:
            errs.append(f"{sid}: BANNED part '{pid}' detected!")

    # Groundworks requirement: every site MUST use engineered groundworks!
    gw_parts = {pid for pid in part_ids if pid.startswith("gw_")}
    if len(gw_parts) < 3:
        errs.append(f"{sid}: too few distinct groundworks modules ({len(gw_parts)} < 3)")

    # Scale tier bounds verification (V3 calibrated 4 non-city tiers)!
    size_tier = spec["size_tier"]
    span = float(report["bounds"]["footprint_span_m"])
    if size_tier == "Tiny" and not (35.0 <= span <= 75.0):
        errs.append(f"{sid}: Tiny footprint span {span:.1f}m outside [35..75]m!")
    elif size_tier == "Small" and not (130.0 <= span <= 280.0):
        errs.append(f"{sid}: Small footprint span {span:.1f}m outside [130..280]m!")

    # Clear boxes verification
    cboxes = report.get("clear_boxes", [])
    min_cb = 4 if size_tier == "Tiny" else 16
    if len(cboxes) < min_cb:
        errs.append(f"{sid}: too few clear_boxes ({len(cboxes)} < {min_cb})")
    for ci, cb in enumerate(cboxes):
        if len(cb) != 7 or not all(math.isfinite(float(v)) for v in cb):
            errs.append(f"{sid}: malformed clear_box {ci}")

    # Instances & NaN/Inf check
    pals = report.get("palette_names", [])
    insts = report.get("instances", [])
    if len(insts) < 12:
        errs.append(f"{sid}: too few instances ({len(insts)})")
    for i, row in enumerate(insts):
        if len(row) not in (6, 9):
            errs.append(f"{sid}: instance {i} bad length {len(row)}")
            continue
        bidx, pidx = int(row[0]), int(row[1])
        if not (0 <= bidx < len(blocks)) or not (0 <= pidx < len(pals)):
            errs.append(f"{sid}: instance {i} bad indices ({bidx}, {pidx})")
        for val in row[2:]:
            if not math.isfinite(float(val)):
                errs.append(f"{sid}: instance {i} NaN/Inf")

    # Pads & pad cylinder clearance
    pads = report.get("pads", [])
    if len(pads) != int(spec["pad_count"]):
        errs.append(f"{sid}: pad count {len(pads)} != atlas pad_count {spec['pad_count']}")
    allowed_pad_tags = (
        "pad_apron", "starport_apron", "salvage_pad", "cargo_deck", "capital_pad",
        "gantry_repair_arch", "strobe_bollard", "gw_concrete_terrace",
        "carrier_arm", "viaduct_pier",
    )
    for p in pads:
        px, py, pr = float(p["x"]), float(p["y"]), float(p["radius"])
        for i, row in enumerate(insts):
            pid = part_ids[int(row[0])]
            if any(tag in pid for tag in allowed_pad_tags):
                continue
            d = math.hypot(float(row[2]) - px, float(row[3]) - py)
            if d < pr - 0.8:
                errs.append(f"{sid}: instance {i} ({pid}) intrudes onto {p['name']} (dist={d:.1f}m < {pr-0.8:.1f}m)")

    # NPC spots
    spots = report.get("spots", [])
    if len(spots) < 6:
        errs.append(f"{sid}: too few NPC spots ({len(spots)} < 6)")
    for s in spots:
        if s.get("role") not in VALID_ROLES:
            errs.append(f"{sid}: invalid role {s.get('role')}")
        fx, fy, fz = s["facing"]
        if abs(math.sqrt(fx * fx + fy * fy + fz * fz) - 1.0) > 0.05:
            errs.append(f"{sid}: spot facing not normalized")

    # Connected Walk-Net BFS check
    walks = report.get("walks", [])
    if not walks:
        errs.append(f"{sid}: missing walk paths")
    else:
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
                if math.dist(all_pts[i], all_pts[j]) <= 3.8:
                    adj[i].append(j)
                    adj[j].append(i)
        vis = {0}
        q: deque[int] = deque([0])
        while q:
            u = q.popleft()
            for v in adj[u]:
                if v not in vis:
                    vis.add(v)
                    q.append(v)
        if len(vis) != len(all_pts):
            errs.append(f"{sid}: disconnected walk-net ({len(vis)}/{len(all_pts)})")
        for p in pads:
            ppt = (float(p["x"]), float(p["y"]), float(p["z"]))
            min_d = min(math.dist(ppt, wp) for wp in all_pts)
            if min_d > 2.2:
                errs.append(f"{sid}: pad {p['name']} disconnected from walk-net (dist={min_d:.2f}m)")

    return errs


def build_all(only: set[str] | None = None) -> dict[str, Any]:
    reg = ModularRegistry()
    os.makedirs(OUT_DIR, exist_ok=True)
    specs = [loc for loc in arden_atlas.ARDEN_ATLAS_50 if loc["owner_agent"] == "AgentA"]
    assert len(specs) == 30, f"Expected 30 AgentA sites (14 Tiny + 16 Small), got {len(specs)}"

    all_errors: list[str] = []
    fingerprints: dict[str, str] = {}
    built: list[dict[str, Any]] = []

    for spec in specs:
        sid = spec["site_id"]
        if only and sid not in only:
            continue
        sb = SiteBuilder(spec, reg)
        ARCHETYPE_BUILDERS[spec["archetype"]](sb)
        report = sb.build_report()
        all_errors.extend(validate_site(report, spec, reg))

        fp = hashlib.sha256(
            json.dumps([report["blocks"], report["instances"]], sort_keys=True).encode("utf-8")
        ).hexdigest()[:16]
        if fp in fingerprints:
            all_errors.append(f"{sid}: duplicate layout matching {fingerprints[fp]}")
        fingerprints[fp] = sid

        out_path = os.path.join(OUT_DIR, f"{sid}.json")
        with open(out_path, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2)
        built.append(report)

    return {"built": built, "errors": all_errors, "unique": len(fingerprints)}


def main() -> None:
    parser = argparse.ArgumentParser(description="Build & validate all 34 Tiny & Mid Arden locations.")
    parser.add_argument("--only", default="", help="Comma-separated site_ids to build")
    args = parser.parse_args()
    only = {x.strip() for x in args.only.split(",") if x.strip()} or None

    res = build_all(only=only)
    tiny = [r for r in res["built"] if r["size_tier"] == "Tiny"]
    small = [r for r in res["built"] if r["size_tier"] == "Small"]
    print(f"[arden_lowtier_builder] Built {len(res['built'])} sites ({len(tiny)} Tiny, {len(small)} Small) -> {OUT_DIR}")
    if tiny:
        ts = [r["bounds"]["footprint_span_m"] for r in tiny]
        print(f"  Tiny spans : {min(ts):.1f}m .. {max(ts):.1f}m (avg {sum(ts)/len(ts):.1f}m)")
    if small:
        ms = [r["bounds"]["footprint_span_m"] for r in small]
        print(f"  Small spans: {min(ms):.1f}m .. {max(ms):.1f}m (avg {sum(ms)/len(ms):.1f}m)")
    for r in res["built"]:
        c = r["counts"]
        print(
            f"  [OK] {r['site_id']} | {r['size_tier']:6s} | {r['visual_theme']:24s} | {r['title']:24s} | "
            f"span={r['bounds']['footprint_span_m']:5.1f}m | inst={c['instances']:3d} gw={c['groundworks_instances']:2d} "
            f"cb={c['clear_boxes']:2d} pads={c['pads']}"
        )
    if res["errors"]:
        print(f"\nVALIDATION FAILED ({len(res['errors'])} errors):", file=sys.stderr)
        for e in res["errors"][:30]:
            print(f"  - {e}", file=sys.stderr)
        sys.exit(1)
    print("  VALIDATION: 100% PASS (0 banned parts, 0 fake trees, 100% groundworks + clear_boxes + connected walks!)")


if __name__ == "__main__":
    main()
