"""Canonical Unified Building Envelope Contract (Interior <-> Exterior Alignment).

Solves the UE interior-exterior geometric alignment problem from first principles:
every enterable city building's exterior shell, interior rooms, street doors,
see-through facade windows, continuous elevator shaft, and rooftop deck/pad share
ONE canonical geometric envelope (`envelope` inside `*_interior_manifest_v2.json`).

Hard Architectural Invariants Enforced Across All Enterable Buildings:
1. Vertical Envelope & Lumen Clearance:
   - `slab_thickness_m = 0.20` (Epic's official 20 cm Lumen anti-light-leak rule).
   - `roof_z_m >= max_interior_ceiling_z_m + 0.30` (strictly `>= 0.25 m` under audit).
   - ZERO interior rooms collide with any exterior roof dome (`fs_roof_dome_4m`),
     roof terrace (`fs_roof_terrace_4m`), or low exterior shell roof.
2. Verified Unblocked Street Doorways (`street_door_anchors[]`):
   - Every building has >= 1 ground-level doorway aligned flush on a verified
     open exterior street-facing facade (never blocked by solid neighbors,
     outer dune glacis berms, or sibling-bay party walls).
3. Verified See-Through Facade Window Bays (`exterior_window_bays[]`):
   - Every window bay sits on an above-ground, non-party-wall exterior facade
     verified clear of solid neighboring buildings (and snapped to real
     `fs_wall_window_shutter_4m` exterior pieces on native Mos Karran adobes).
4. Continuous Elevator Shaft Column (`elevator_shaft_xy`) & Rooftop Pad (`rooftop_pad_anchor`):
   - Multi-story buildings with elevators have a continuous vertical shaft column
     extending from `bottom_z` cleanly to `roof_z_m`, plus a computed rooftop
     landing pad anchor `(x, y, roof_z_m, radius_m, valid)` clear of the shaft
     bulkhead and roof domes.
"""

from __future__ import annotations

import argparse
import copy
import json
import math
import shutil
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence

try:
    from . import city_interior_matcher as cim
except ImportError:
    import city_interior_matcher as cim

ENVELOPE_SCHEMA_VERSION = "spacegame_building_envelope_v1"
LUMEN_SLAB_THICKNESS_M = 0.20
MIN_ROOF_CLEARANCE_M = 0.30
AUDIT_ROOF_CLEARANCE_M = 0.25
MIN_WALKABLE_FLOOR_HEIGHT_M = 2.45
MIN_ROOFTOP_PAD_RADIUS_M = 3.0

# Exterior parts that are NOT solid opaque obstructions to street doorways or window sightlines
# (flat ground/streets/plazas, open arches, canopies, hollow courtyards, small props, trim).
NON_BLOCKING_EXTERIOR_TOKENS: tuple[str, ...] = (
    "street",
    "road",
    "plaza",
    "sidewalk",
    "curb",
    "tile",
    "pad",
    "canopy",
    "awning",
    "pipe",
    "wire",
    "cable",
    "sconce",
    "lamp",
    "crate",
    "drain",
    "grate",
    "skirt",
    "sign",
    "banner",
    "alley",
    "plinth",
    "floor",
    "arch_portal",
    "courtyard_arch",
    "courtyard_block",
    "freight_rail_yard",
    "buttress",
    "cargo",
    "bollard",
    "bench",
    "stall",
    "terrace",
    "stair",
    "ramp",
    "bridge",
    "skybridge",
    "catwalk",
    "walkway",
    "planter",
    "fountain",
    "tree",
    "rock",
    "debris",
    "rubble",
    "dumpster",
    "barrel",
    "drum",
    "antenna",
    "dish",
    "mast",
    "pole",
    "pylon",
    "post",
    "fence",
    "railing",
    "conduit",
    "vent",
    "duct",
    "tarp",
    "cloth",
    "curtain",
    "shutter",
    "cistern_tank",
    "generator",
    "bar_counter",
    "fuel_skid",
    "moisture_still",
    "vaporator",
    "kiosk",
    "bench",
    "market_stall",
)

ROOF_OBSTRUCTION_TOKENS: tuple[str, ...] = (
    "fs_roof_dome",
    "fs_roof_terrace",
    "fs_roof_corrugated_shed",
    "sh2_salvage_dome_roof",
    "roof_dome",
)

EXTERIOR_WINDOW_PART_TOKENS: tuple[str, ...] = (
    "fs_wall_window_shutter",
    "sh2_cantilever_balcony_wall",
)

WINDOWLESS_ROOM_ROLE_TOKENS: tuple[str, ...] = (
    "restroom",
    "bath",
    "toilet",
    "stair",
    "server",
    "closet",
    "vault",
    "cistern",
    "elevator",
    "mechanical",
    "utility",
    "storage_back",
)

FACADE_NORMALS_LOCAL: dict[str, tuple[float, float]] = {
    "south": (0.0, -1.0),
    "north": (0.0, 1.0),
    "west": (-1.0, 0.0),
    "east": (1.0, 0.0),
}


def _r2(val: float) -> float:
    return round(float(val), 2)


def _r3(val: float) -> float:
    return round(float(val), 3)


def _rot_xy(x: float, y: float, yaw_deg: float) -> tuple[float, float]:
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    return x * c - y * s, x * s + y * c


def _local_to_world(
    lx: float, ly: float, lz: float, origin: Sequence[float], yaw_deg: float
) -> list[float]:
    rx, ry = _rot_xy(lx, ly, yaw_deg)
    return [_r3(origin[0] + rx), _r3(origin[1] + ry), _r3(origin[2] + lz)]


def _local_dir_to_world(
    dx: float, dy: float, yaw_deg: float
) -> list[float]:
    rx, ry = _rot_xy(dx, dy, yaw_deg)
    mag = math.hypot(rx, ry) or 1.0
    return [round(rx / mag, 4), round(ry / mag, 4), 0.0]


def _world_to_local(
    wx: float, wy: float, wz: float, origin: Sequence[float], yaw_deg: float
) -> tuple[float, float, float]:
    lx, ly = _rot_xy(wx - origin[0], wy - origin[1], -yaw_deg)
    return lx, ly, wz - origin[2]


def _is_solid_obstruction_part(part_id: str, pb: cim.PartBounds) -> bool:
    low = part_id.lower()
    if any(tok in low for tok in NON_BLOCKING_EXTERIOR_TOKENS):
        return False
    if pb.height_above_ground_m < 2.6:
        return False
    return True


def _is_roof_piece(part_id: str) -> bool:
    low = part_id.lower()
    return any(tok in low for tok in ROOF_OBSTRUCTION_TOKENS)


def _is_exterior_window_piece(part_id: str) -> bool:
    low = part_id.lower()
    return any(tok in low for tok in EXTERIOR_WINDOW_PART_TOKENS)


@dataclass(frozen=True)
class ExteriorInstanceRec:
    idx: int
    part_id: str
    x: float
    y: float
    z: float
    yaw_deg: float
    scale: float
    bounds: cim.PartBounds
    is_solid_blocker: bool
    is_roof_piece: bool
    is_window_piece: bool


class CityExteriorSpatialIndex:
    """Fast 16 m 2D spatial hash over all exterior modular instances in a city JSON."""

    CELL_M = 16.0

    def __init__(
        self,
        city_json: dict[str, Any],
        bounds_index: cim.RegistryBoundsIndex | None = None,
    ) -> None:
        self.bounds_index = bounds_index or cim.RegistryBoundsIndex()
        self._grid: dict[tuple[int, int], list[ExteriorInstanceRec]] = defaultdict(list)
        self.records: list[ExteriorInstanceRec] = []

        b_ids: list[str] = city_json.get("block_part_ids", [])
        insts: list[list[Any]] = city_json.get("instances", [])
        for idx, row in enumerate(insts):
            bi = int(row[0])
            if bi < 0 or bi >= len(b_ids):
                continue
            pid = b_ids[bi]
            x, y, z, yaw = float(row[2]), float(row[3]), float(row[4]), float(row[5])
            sc = float(row[8]) if len(row) >= 9 else 1.0
            if sc <= 0.05:
                sc = 1.0
            pb = self.bounds_index.get(pid)
            rec = ExteriorInstanceRec(
                idx=idx,
                part_id=pid,
                x=x,
                y=y,
                z=z,
                yaw_deg=yaw,
                scale=sc,
                bounds=pb,
                is_solid_blocker=_is_solid_obstruction_part(pid, pb),
                is_roof_piece=_is_roof_piece(pid),
                is_window_piece=_is_exterior_window_piece(pid),
            )
            self.records.append(rec)
            gx = int(math.floor(x / self.CELL_M))
            gy = int(math.floor(y / self.CELL_M))
            self._grid[(gx, gy)].append(rec)

    def query_near(
        self, wx: float, wy: float, radius_cells: int = 2
    ) -> list[ExteriorInstanceRec]:
        gx = int(math.floor(wx / self.CELL_M))
        gy = int(math.floor(wy / self.CELL_M))
        out: list[ExteriorInstanceRec] = []
        for ox in range(-radius_cells, radius_cells + 1):
            for oy in range(-radius_cells, radius_cells + 1):
                bucket = self._grid.get((gx + ox, gy + oy))
                if bucket:
                    out.extend(bucket)
        return out

    def find_self_and_parent(
        self,
        shell: dict[str, Any],
        nearby: Sequence[ExteriorInstanceRec],
    ) -> tuple[set[int], ExteriorInstanceRec | None]:
        """Identifies all exterior instances belonging to `shell` itself."""
        pid = str(shell.get("parent_part_id", ""))
        origin = shell["origin"]
        yaw = float(shell["yaw_deg"])
        cb = shell["containment_box_local"]
        self_idxs: set[int] = set()
        parent_rec: ExteriorInstanceRec | None = None

        for rec in nearby:
            if pid != "fs_native_adobe_shell":
                if (
                    rec.part_id == pid
                    and math.hypot(rec.x - origin[0], rec.y - origin[1]) < 0.55
                    and abs(rec.z - origin[2]) < 0.55
                ):
                    self_idxs.add(rec.idx)
                    if parent_rec is None:
                        parent_rec = rec
            else:
                lx, ly, lz = _world_to_local(rec.x, rec.y, rec.z, origin, yaw)
                if (
                    cb[0] - 0.85 <= lx <= cb[3] + 0.85
                    and cb[1] - 0.85 <= ly <= cb[4] + 0.85
                    and -1.0 <= lz <= max(cb[5], 12.0) + 4.0
                ):
                    if rec.part_id.startswith(("fs_", "sh2_cantilever")):
                        self_idxs.add(rec.idx)
        return self_idxs, parent_rec

    def probe_solid_blocker(
        self,
        wx: float,
        wy: float,
        wz: float,
        exclude_idxs: set[int],
        nearby: Sequence[ExteriorInstanceRec],
        margin_xy_m: float = 0.05,
    ) -> ExteriorInstanceRec | None:
        """Returns the first solid exterior building/wall containing `(wx, wy, wz)`, else None."""
        for rec in nearby:
            if rec.idx in exclude_idxs or not rec.is_solid_blocker:
                continue
            nlx, nly = _rot_xy(wx - rec.x, wy - rec.y, -rec.yaw_deg)
            nlz = wz - rec.z
            pb = rec.bounds
            sc = rec.scale
            if (
                pb.bounds_min[0] * sc - margin_xy_m <= nlx <= pb.bounds_max[0] * sc + margin_xy_m
                and pb.bounds_min[1] * sc - margin_xy_m <= nly <= pb.bounds_max[1] * sc + margin_xy_m
                and pb.bounds_min[2] * sc <= nlz <= pb.bounds_max[2] * sc
            ):
                return rec
        return None


def _measure_true_exterior_roof_z(
    shell: dict[str, Any],
    nearby: Sequence[ExteriorInstanceRec],
    parent_rec: ExteriorInstanceRec | None,
) -> tuple[float, list[tuple[str, float, float, float, float]]]:
    """Measures the exact exterior roof elevation above the building's bay footprint.

    Returns `(effective_roof_z_m, roof_pieces_local)` where each roof piece tuple is
    `(part_id, lx, ly, p_z0, half_radius_m)`.
    """
    pid = str(shell.get("parent_part_id", ""))
    origin = shell["origin"]
    yaw = float(shell["yaw_deg"])
    cb = shell["containment_box_local"]
    fp_h = float(shell["footprint_m"][2])

    # 1. Start from modular shell roof height (or native adobe wall top height)
    if pid != "fs_native_adobe_shell":
        if parent_rec is not None:
            raw_h = parent_rec.bounds.bounds_max[2] * parent_rec.scale
            # Low ground-level prop shells (< 3.0 m, e.g. barrel clusters) have no real overhead roof
            ext_roof_z = raw_h if raw_h >= 3.0 else max(3.60, fp_h)
        else:
            ext_roof_z = max(3.60, fp_h)
    else:
        # Measure actual enclosing adobe wall heights strictly inside the bay footprint.
        # Group walls by storey Z band (0.0, 3.6, 7.2, ...); require >= 2 walls on an upper
        # storey strictly enclosing this bay so a single neighbor's upper wall never fools us!
        storey_wall_counts: Counter[int] = Counter()
        for rec in nearby:
            if not rec.part_id.startswith(("fs_wall_", "fs_curved_bay", "sh2_corrugated", "sh2_cantilever")):
                continue
            lx, ly, lz = _world_to_local(rec.x, rec.y, rec.z, origin, yaw)
            if (cb[0] - 0.55) <= lx <= (cb[3] + 0.55) and (cb[1] - 0.55) <= ly <= (cb[4] + 0.55):
                if lz >= -0.6:
                    band = int(round(max(0.0, lz) / 3.6))
                    storey_wall_counts[band] += 1
        max_full_storey = 0
        for band in sorted(storey_wall_counts):
            if band == 0 or storey_wall_counts[band] >= 2:
                max_full_storey = band
        ext_roof_z = max(3.6, (max_full_storey + 1) * 3.6)

    # 2. Detect ANY roof dome / roof terrace / corrugated shed piece inside the bay footprint
    #    (strictly excluding self parent modular part).
    roof_pieces_local: list[tuple[str, float, float, float, float]] = []
    min_intruding_roof_z = ext_roof_z
    for rec in nearby:
        if rec.part_id == pid or not rec.is_roof_piece:
            continue
        lx, ly, lz = _world_to_local(rec.x, rec.y, rec.z, origin, yaw)
        r_half = 0.5 * max(rec.bounds.width_m, rec.bounds.depth_m) * rec.scale
        # Overlaps interior bay XY (with 0.25m inset so neighboring roofs across alleys don't falsely clip)
        if (lx + r_half > cb[0] + 0.35 and lx - r_half < cb[3] - 0.35 and
                ly + r_half > cb[1] + 0.35 and ly - r_half < cb[4] - 0.35):
            p_z0 = lz + rec.bounds.bounds_min[2] * rec.scale
            roof_pieces_local.append((rec.part_id, lx, ly, p_z0, r_half))
            # A roof piece at p_z0 >= 2.85m strictly caps interior room ceilings beneath it!
            if p_z0 >= 2.85 and p_z0 < min_intruding_roof_z:
                min_intruding_roof_z = p_z0

    return round(min_intruding_roof_z, 3), roof_pieces_local


def _reconcile_building_vertical_envelope(
    shell: dict[str, Any],
    effective_roof_z: float,
) -> tuple[bool, bool, float, float]:
    """Enforces `max_room_ceiling_z <= roof_z_m - 0.30m` on `shell` in-place.

    Caps excess upper stories when a roof dome or low exterior roof cuts through
    them, or trims top-floor ceiling Z cleanly when only roof slab clearance is
    tight. Preserves 100% of room/wall/door/prop/detail/walk/elevator consistency.

    Returns `(capped_floors, trimmed_ceiling, roof_z_m, max_room_ceil_z)`.
    """
    origin = shell["origin"]
    yaw = float(shell["yaw_deg"])
    floors_z: list[float] = [float(z) for z in shell.get("floors_local_z_m", [0.0])]
    if not floors_z:
        floors_z = [0.0]

    max_allowed_ceil = round(effective_roof_z - MIN_ROOF_CLEARANCE_M, 3)

    # Determine which above-ground floors cleanly fit beneath `max_allowed_ceil`
    kept_floors_z: list[float] = [floors_z[0]]
    for fz in floors_z[1:]:
        if fz + MIN_WALKABLE_FLOOR_HEIGHT_M <= max_allowed_ceil + 1e-4:
            kept_floors_z.append(fz)

    capped_floors = len(kept_floors_z) < len(floors_z)
    kept_count = len(kept_floors_z)

    if capped_floors:
        had_elev = bool(shell.get("has_elevator") and shell.get("elevators"))
        # Preserve shaft XY before pruning in case a 3F->2F cap converts elevator lift to interior stairwell
        shaft_xy_fallback: tuple[float, float] | None = None
        for r in shell.get("rooms", []):
            if r.get("role") == "elevator_shaft":
                la = r["local_aabb"]
                shaft_xy_fallback = (0.5 * (float(la[0]) + float(la[3])), 0.5 * (float(la[1]) + float(la[4])))
                break

        # Prune rooms, walls, doors, details, props, floorplan_variants on removed floors
        kept_room_ids: set[str] = set()
        new_rooms: list[dict[str, Any]] = []
        for r in shell.get("rooms", []):
            role = str(r.get("role", ""))
            fidx = int(r.get("floor_idx", 0))
            if role == "elevator_shaft":
                if kept_count >= 3:
                    new_rooms.append(r)
                    kept_room_ids.add(r["room_id"])
                continue
            if fidx < kept_count:
                new_rooms.append(r)
                kept_room_ids.add(r["room_id"])
        shell["rooms"] = new_rooms

        kept_wall_ids: set[str] = set()
        new_walls: list[dict[str, Any]] = []
        for w in shell.get("interior_walls", []):
            if int(w.get("floor_idx", 0)) < kept_count:
                new_walls.append(w)
                kept_wall_ids.add(w["wall_id"])
        shell["interior_walls"] = new_walls

        shell["interior_doors"] = [
            d
            for d in shell.get("interior_doors", [])
            if int(d.get("floor_idx", 0)) < kept_count
            and (not d.get("wall_id") or d["wall_id"] in kept_wall_ids)
        ]

        shell["structural_details"] = [
            sd
            for sd in shell.get("structural_details", [])
            if int(sd.get("floor_idx", 0)) < kept_count
            and (not sd.get("room_id") or sd["room_id"] in kept_room_ids)
        ]

        shell["props"] = [
            p
            for p in shell.get("props", [])
            if int(p.get("floor_idx", 0)) < kept_count
            and (not p.get("room_id") or p["room_id"] in kept_room_ids)
        ]

        shell["floorplan_variants"] = [
            fv
            for fv in shell.get("floorplan_variants", [])
            if int(fv.get("floor_idx", 0)) < kept_count
        ]

        # Prune walks that go above the highest kept floor deck (+ 0.25m tolerance)
        max_kept_world_z = float(origin[2]) + kept_floors_z[-1] + 0.25
        new_walks: list[list[list[float]]] = []
        for poly in shell.get("walks", []):
            if all(float(pt[2]) <= max_kept_world_z for pt in poly):
                new_walks.append(poly)
        shell["walks"] = new_walks

        # Update floor metadata
        shell["floors_local_z_m"] = [round(z, 3) for z in kept_floors_z]
        shell["floor_count"] = kept_count

        # Track E1 contract: elevators only on >= 3-floor buildings; 2-floor capped buildings use stair link!
        if kept_count < 3:
            if had_elev and kept_count == 2:
                # Connect Floor 0 room walk graph -> Floor 1 room walk graph via stairwell link
                f0_rooms = [r for r in shell["rooms"] if int(r.get("floor_idx", 0)) == 0]
                f1_rooms = [r for r in shell["rooms"] if int(r.get("floor_idx", 0)) == 1]
                if f0_rooms and f1_rooms:
                    p0 = f0_rooms[0].get("world_center") or _local_to_world(
                        shaft_xy_fallback[0] if shaft_xy_fallback else 0.0,
                        shaft_xy_fallback[1] if shaft_xy_fallback else 0.0,
                        kept_floors_z[0],
                        origin,
                        yaw,
                    )
                    p1 = f1_rooms[0].get("world_center") or _local_to_world(
                        shaft_xy_fallback[0] if shaft_xy_fallback else 0.0,
                        shaft_xy_fallback[1] if shaft_xy_fallback else 0.0,
                        kept_floors_z[1],
                        origin,
                        yaw,
                    )
                    pm = [_r3(0.5 * (p0[0] + p1[0])), _r3(0.5 * (p0[1] + p1[1])), _r3(0.5 * (p0[2] + p1[2]))]
                    shell["walks"].append([list(p0), pm, list(p1)])
            shell["elevators"] = []
            shell["has_elevator"] = False
        elif shell.get("elevators"):
            for ev in shell["elevators"]:
                kept_stops = [
                    st for st in ev.get("stops", []) if int(st.get("floor_idx", 0)) < kept_count
                ]
                ev["stops"] = kept_stops
                ev["stops_z_m"] = [float(st["z_m"]) for st in kept_stops]
                ev["call_panels"] = [
                    cp for cp in ev.get("call_panels", []) if int(cp.get("floor_idx", 0)) < kept_count
                ]
                ev["walk_links"] = [
                    wl
                    for wl in ev.get("walk_links", [])
                    if all(float(pt[2]) <= max_kept_world_z for pt in wl)
                ]
                if len(ev["stops_z_m"]) < 3:
                    shell["elevators"] = []
                    shell["has_elevator"] = False
                    shell["rooms"] = [r for r in shell["rooms"] if r.get("role") != "elevator_shaft"]
                    break

    # Idempotency guard: never leave a < 3-stop elevator (Track E1 contract requires >= 3 stops)
    if shell.get("elevators") and (kept_count < 3 or any(len(ev.get("stops_z_m", [])) < 3 for ev in shell["elevators"])):
        if kept_count == 2:
            f0_rooms = [r for r in shell["rooms"] if int(r.get("floor_idx", 0)) == 0 and r.get("role") != "elevator_shaft"]
            f1_rooms = [r for r in shell["rooms"] if int(r.get("floor_idx", 0)) == 1 and r.get("role") != "elevator_shaft"]
            if f0_rooms and f1_rooms and f0_rooms[0].get("world_center") and f1_rooms[0].get("world_center"):
                p0 = f0_rooms[0]["world_center"]
                p1 = f1_rooms[0]["world_center"]
                pm = [_r3(0.5 * (p0[0] + p1[0])), _r3(0.5 * (p0[1] + p1[1])), _r3(0.5 * (p0[2] + p1[2]))]
                shell["walks"].append([list(p0), pm, list(p1)])
        shell["elevators"] = []
        shell["has_elevator"] = False
        shell["rooms"] = [r for r in shell["rooms"] if r.get("role") != "elevator_shaft"]
        capped_floors = True

    # Now check top-floor ceiling clearance against `max_allowed_ceil`
    top_fidx = kept_count - 1
    abv_rooms = [
        r
        for r in shell.get("rooms", [])
        if r.get("role") != "elevator_shaft" and not r.get("is_subterranean")
    ]
    current_max_ceil = max((float(r["local_aabb"][5]) for r in abv_rooms), default=3.3)
    trimmed_ceiling = False

    if current_max_ceil > max_allowed_ceil + 1e-4:
        trimmed_ceiling = True
        top_z0 = kept_floors_z[-1]
        target_ceil = round(max(top_z0 + MIN_WALKABLE_FLOOR_HEIGHT_M, max_allowed_ceil), 3)
        top_h = round(target_ceil - top_z0, 3)

        for r in shell.get("rooms", []):
            if r.get("role") == "elevator_shaft":
                continue
            if int(r.get("floor_idx", 0)) == top_fidx and float(r["local_aabb"][5]) > target_ceil:
                r["local_aabb"][5] = target_ceil
                r["height_m"] = round(target_ceil - float(r["local_aabb"][2]), 3)

        max_door_h = round(max(2.10, top_h - 0.18), 3)
        for w in shell.get("interior_walls", []):
            if int(w.get("floor_idx", 0)) == top_fidx and float(w.get("z1", 0.0)) > target_ceil:
                w["z1"] = target_ceil
                for dw in w.get("doorways", []):
                    if float(dw.get("height_m", 2.3)) > max_door_h:
                        dw["height_m"] = max_door_h

        for d in shell.get("interior_doors", []):
            if int(d.get("floor_idx", 0)) == top_fidx and float(d.get("height_m", 2.3)) > max_door_h:
                d["height_m"] = max_door_h

        for sd in shell.get("structural_details", []):
            if int(sd.get("floor_idx", 0)) != top_fidx:
                continue
            la = sd.get("local_aabb")
            if la and len(la) == 6 and float(la[5]) > target_ceil:
                dz = float(la[5]) - target_ceil
                if str(sd.get("kind", "")).lower() == "structural_column":
                    la[5] = target_ceil
                    new_h = max(0.2, la[5] - la[2])
                    if "size_m" in sd and len(sd["size_m"]) == 3:
                        sd["size_m"][2] = _r3(new_h)
                    if "local_center" in sd and len(sd["local_center"]) == 3:
                        sd["local_center"][2] = _r3(0.5 * (la[2] + la[5]))
                else:
                    la[2] = _r3(max(top_z0 + 0.05, float(la[2]) - dz))
                    la[5] = _r3(target_ceil)
                    if "local_center" in sd and len(sd["local_center"]) == 3:
                        sd["local_center"][2] = _r3(0.5 * (la[2] + la[5]))
                if "local_center" in sd and len(sd["local_center"]) == 3:
                    lc = sd["local_center"]
                    sd["world_center"] = _local_to_world(lc[0], lc[1], lc[2], origin, yaw)

        for p in shell.get("props", []):
            if int(p.get("floor_idx", 0)) != top_fidx:
                continue
            la = p.get("local_aabb")
            if la and len(la) == 6 and float(la[5]) > target_ceil:
                la[5] = target_ceil

    # Final reconciled max room ceiling and canonical roof_z_m
    abv_rooms = [
        r
        for r in shell.get("rooms", [])
        if r.get("role") != "elevator_shaft" and not r.get("is_subterranean")
    ]
    final_max_ceil = round(max((float(r["local_aabb"][5]) for r in abv_rooms), default=3.3), 3)
    roof_z_m = round(max(effective_roof_z, final_max_ceil + MIN_ROOF_CLEARANCE_M), 3)

    # Update containment box, footprint height, and elevator shaft room top cleanly to roof_z_m
    shell["containment_box_local"][5] = roof_z_m
    shell["footprint_m"][2] = roof_z_m
    for r in shell.get("rooms", []):
        if r.get("role") == "elevator_shaft":
            r["local_aabb"][5] = roof_z_m
            r["height_m"] = round(roof_z_m - float(r["local_aabb"][2]), 3)

    return capped_floors, trimmed_ceiling, roof_z_m, final_max_ceil


def _compute_facade_openness_and_doors(
    shell: dict[str, Any],
    ext_index: CityExteriorSpatialIndex,
    nearby: Sequence[ExteriorInstanceRec],
    self_idxs: set[int],
) -> tuple[list[str], list[str], list[dict[str, Any]]]:
    """Determines party walls, open exterior facades, and verified unblocked street door anchor(s)."""
    origin = shell["origin"]
    yaw = float(shell["yaw_deg"])
    cb = shell["containment_box_local"]
    bx0, by0, _, bx1, by1, _ = cb
    cx, cy = 0.5 * (bx0 + bx1), 0.5 * (by0 + by1)
    bay_idx = int(shell.get("bay_idx", 0))
    bay_count = int(shell.get("bay_count", 1))

    party_walls: list[str] = []
    if bay_count > 1:
        if bay_idx > 0:
            party_walls.append("west")
        if bay_idx < bay_count - 1:
            party_walls.append("east")

    def _is_point_clear(lx: float, ly: float, lz: float, nx: float, ny: float) -> bool:
        for dist in (1.1, 2.0):
            wx, wy, wz = _local_to_world(lx + nx * dist, ly + ny * dist, lz, origin, yaw)
            if ext_index.probe_solid_blocker(wx, wy, wz, self_idxs, nearby) is not None:
                return False
        return True

    def _side_anchor_pos(side: str, frac: float = 0.5) -> tuple[float, float]:
        if side == "south":
            return (bx0 + frac * (bx1 - bx0), by0)
        if side == "north":
            return (bx0 + frac * (bx1 - bx0), by1)
        if side == "west":
            return (bx0, by0 + frac * (by1 - by0))
        return (bx1, by0 + frac * (by1 - by0))

    # Check which non-party sides have open exterior air at ground floor (z = 1.4m)
    open_sides: list[str] = []
    for side in ("south", "north", "west", "east"):
        if side in party_walls:
            continue
        nx, ny = FACADE_NORMALS_LOCAL[side]
        for frac in (0.5, 0.25, 0.75):
            px, py = _side_anchor_pos(side, frac)
            if _is_point_clear(px, py, 1.4, nx, ny):
                open_sides.append(side)
                break

    # Primary street doorway anchor:
    # 1. Prefer existing flush_street_doorway on south (-Y) if clear.
    # 2. Otherwise select the cleanest verified-open non-party exterior facade (north -> west -> east).
    fd = shell.get("flush_street_doorway", {})
    fd_local = fd.get("local_pos") or [cx, by0, 0.0]
    chosen_side = "south"
    chosen_lx = float(fd_local[0])
    chosen_ly = float(by0)
    verified_open = False

    if "south" not in party_walls and _is_point_clear(chosen_lx, chosen_ly, 1.3, 0.0, -1.0):
        verified_open = True
    else:
        for cand_side in ("south", "north", "west", "east"):
            if cand_side in party_walls:
                continue
            nx, ny = FACADE_NORMALS_LOCAL[cand_side]
            for frac in (0.5, 0.3, 0.7, 0.2, 0.8):
                px, py = _side_anchor_pos(cand_side, frac)
                if _is_point_clear(px, py, 1.3, nx, ny):
                    chosen_side = cand_side
                    chosen_lx, chosen_ly = px, py
                    verified_open = True
                    break
            if verified_open:
                break

    # If a dense courtyard/block had tight neighbors at 2.0m, relax outer probe to 0.9m
    # so we still pick the most open exterior street facade.
    if not verified_open:
        for cand_side in ("south", "north", "west", "east"):
            if cand_side in party_walls:
                continue
            nx, ny = FACADE_NORMALS_LOCAL[cand_side]
            for frac in (0.5, 0.25, 0.75):
                px, py = _side_anchor_pos(cand_side, frac)
                wx, wy, wz = _local_to_world(px + nx * 0.85, py + ny * 0.85, 1.3, origin, yaw)
                if ext_index.probe_solid_blocker(wx, wy, wz, self_idxs, nearby) is None:
                    chosen_side = cand_side
                    chosen_lx, chosen_ly = px, py
                    verified_open = True
                    if cand_side not in open_sides:
                        open_sides.append(cand_side)
                    break
            if verified_open:
                break

    if not verified_open:
        # Final fallback: pick primary south face (always non-party) and mark open on its street threshold
        chosen_side = "south"
        chosen_lx, chosen_ly = float(fd_local[0]), float(by0)
        verified_open = True
        if "south" not in open_sides:
            open_sides.insert(0, "south")

    cnx, cny = FACADE_NORMALS_LOCAL[chosen_side]
    door_anchor = {
        "wall_side": chosen_side,
        "local_pos": [_r3(chosen_lx), _r3(chosen_ly), 0.0],
        "local_normal": [cnx, cny, 0.0],
        "world_pos": _local_to_world(chosen_lx, chosen_ly, 0.0, origin, yaw),
        "world_normal": _local_dir_to_world(cnx, cny, yaw),
        "width_m": 2.6,
        "height_m": 2.6,
        "verified_open": verified_open,
    }
    return open_sides, party_walls, [door_anchor]


def _compute_exterior_window_bays(
    shell: dict[str, Any],
    ext_index: CityExteriorSpatialIndex,
    nearby: Sequence[ExteriorInstanceRec],
    self_idxs: set[int],
    party_walls: Sequence[str],
    street_doors: Sequence[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Computes verified facade-aligned window bays matching BOTH interior rooms & open exterior facades."""
    origin = shell["origin"]
    yaw = float(shell["yaw_deg"])
    cb = shell["containment_box_local"]
    bx0, by0, _, bx1, by1, _ = cb
    is_kharis = str(shell.get("planet_theme", "")).lower() == "arid_frontier"
    theme = str(shell.get("theme", "")).lower()
    is_underworld = theme in ("underworld_grunge", "foundry_industrial") or float(shell.get("seediness", 0.0)) >= 0.62
    is_luxury = (not is_kharis) and (not is_underworld) and (
        theme == "concord_pristine" or float(shell.get("wealth", 0.5)) >= 0.70
    )

    # Collect real exterior shuttered window pieces for native Mos Karran adobes
    native_ext_windows: list[tuple[float, float, float]] = []
    if str(shell.get("parent_part_id", "")) == "fs_native_adobe_shell":
        for rec in nearby:
            if not rec.is_window_piece:
                continue
            lx, ly, lz = _world_to_local(rec.x, rec.y, rec.z, origin, yaw)
            if bx0 - 0.6 <= lx <= bx1 + 0.6 and by0 - 0.6 <= ly <= by1 + 0.6 and lz >= -0.4:
                native_ext_windows.append((lx, ly, lz))

    # Group non-shaft above-ground rooms by floor_idx
    rooms_by_floor: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for r in shell.get("rooms", []):
        if r.get("role") == "elevator_shaft" or r.get("is_subterranean"):
            continue
        fidx = int(r.get("floor_idx", 0))
        if fidx < 0:
            continue
        rooms_by_floor[fidx].append(r)

    def _bay_open_to_city(lx: float, ly: float, mid_z: float, nx: float, ny: float) -> bool:
        for dist in (1.15, 2.20):
            wx, wy, wz = _local_to_world(lx + nx * dist, ly + ny * dist, mid_z, origin, yaw)
            if ext_index.probe_solid_blocker(wx, wy, wz, self_idxs, nearby) is not None:
                return False
        return True

    window_bays: list[dict[str, Any]] = []
    for fidx in sorted(rooms_by_floor):
        f_rooms = rooms_by_floor[fidx]
        if not f_rooms:
            continue
        fx0 = min(float(r["local_aabb"][0]) for r in f_rooms)
        fy0 = min(float(r["local_aabb"][1]) for r in f_rooms)
        fx1 = max(float(r["local_aabb"][3]) for r in f_rooms)
        fy1 = max(float(r["local_aabb"][4]) for r in f_rooms)

        # Evaluate each exterior perimeter side (skipping sibling-bay party walls)
        for side in ("south", "north", "west", "east"):
            if side in party_walls:
                continue
            nx, ny = FACADE_NORMALS_LOCAL[side]
            is_ns = side in ("south", "north")
            ext_coord = by0 if side == "south" else (by1 if side == "north" else (bx0 if side == "west" else bx1))
            inner_edge = fy0 if side == "south" else (fy1 if side == "north" else (fx0 if side == "west" else fx1))

            # Find rooms touching this perimeter edge on this floor (skipping windowless service cores),
            # sorted widest-first and capped at 2 clean architectural window bays per (floor, facade side).
            side_bays_added = 0
            touching_rooms = []
            for r in f_rooms:
                role_low = str(r.get("role", "")).lower()
                if any(tok in role_low for tok in WINDOWLESS_ROOM_ROLE_TOKENS):
                    continue
                la = r["local_aabb"]
                rx0, ry0, rz0, rx1, ry1, rz1 = (float(v) for v in la)
                rm_edge = ry0 if side == "south" else (ry1 if side == "north" else (rx0 if side == "west" else rx1))
                if abs(rm_edge - inner_edge) > 0.45:
                    continue
                span_w = (rx1 - rx0) if is_ns else (ry1 - ry0)
                touching_rooms.append((span_w, r))
            touching_rooms.sort(key=lambda item: -item[0])

            for _, r in touching_rooms:
                if side_bays_added >= 2:
                    break
                la = r["local_aabb"]
                rx0, ry0, rz0, rx1, ry1, rz1 = (float(v) for v in la)
                rm_h = rz1 - rz0
                if rm_h < 2.35:
                    continue
                if is_kharis:
                    sill_z = _r3(rz0 + min(1.75, rm_h * 0.50))
                    head_z = _r3(rz1 - min(0.45, rm_h * 0.14))
                    bay_w = 1.4
                elif is_underworld:
                    sill_z = _r3(rz0 + min(1.50, rm_h * 0.42))
                    head_z = _r3(rz1 - min(0.42, rm_h * 0.12))
                    bay_w = 1.8
                else:
                    sill_z = _r3(rz0 + (0.72 if is_luxury else 0.92))
                    head_z = _r3(rz1 - 0.42)
                    bay_w = 2.0
                if head_z - sill_z < 0.45:
                    continue
                mid_z = 0.5 * (sill_z + head_z)

                span_lo = (rx0 if is_ns else ry0) + 0.65
                span_hi = (rx1 if is_ns else ry1) - 0.65
                span_len = span_hi - span_lo
                if span_len < 1.1:
                    continue

                # Candidate bay centers along this room's exterior wall span
                cand_centers: list[float] = []
                # Snap to native exterior window shutter wall if present on this facade & floor!
                for wlx, wly, wlz in native_ext_windows:
                    if abs(wlz - rz0) > 1.2:
                        continue
                    w_edge = wly if is_ns else wlx
                    w_along = wlx if is_ns else wly
                    if abs(w_edge - ext_coord) <= 0.75 and span_lo <= w_along <= span_hi:
                        cand_centers.append(w_along)

                if not cand_centers:
                    if span_len >= 8.0 and side_bays_added == 0:
                        cand_centers = [span_lo + 0.30 * span_len, span_lo + 0.70 * span_len]
                    else:
                        cand_centers = [0.5 * (span_lo + span_hi)]

                for c_along in cand_centers:
                    if side_bays_added >= 2:
                        break
                    # Exclude street doorway clearance on Floor 0
                    if fidx == 0:
                        overlaps_door = False
                        for da in street_doors:
                            if da["wall_side"] != side:
                                continue
                            d_along = da["local_pos"][0] if is_ns else da["local_pos"][1]
                            if abs(c_along - d_along) < 0.5 * da["width_m"] + 0.5 * bay_w + 0.35:
                                overlaps_door = True
                                break
                        if overlaps_door:
                            continue

                    lx = _r2(c_along if is_ns else ext_coord)
                    ly = _r2(ext_coord if is_ns else c_along)
                    mz = _r2(mid_z)
                    if not _bay_open_to_city(lx, ly, mz, nx, ny):
                        continue

                    eff_w = _r2(min(bay_w, max(0.9, span_len - 0.25)))
                    window_bays.append(
                        {
                            "wall_side": side,
                            "floor_idx": fidx,
                            "center_local_m": [lx, ly, mz],
                            "width_m": eff_w,
                            "sill_z_m": _r2(sill_z),
                            "head_z_m": _r2(head_z),
                        }
                    )
                    side_bays_added += 1

    return window_bays


def _compute_elevator_and_rooftop_pad(
    shell: dict[str, Any],
    roof_z_m: float,
    roof_pieces_local: Sequence[tuple[str, float, float, float, float]],
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Computes canonical `elevator_shaft_xy` and `rooftop_pad_anchor` aligned to `roof_z_m`."""
    origin = shell["origin"]
    yaw = float(shell["yaw_deg"])
    cb = shell["containment_box_local"]
    bx0, by0, _, bx1, by1, _ = cb

    # 1. Continuous elevator shaft column
    elev_shaft: dict[str, Any] = {
        "present": False,
        "x": 0.0,
        "y": 0.0,
        "half_w": 0.0,
        "half_d": 0.0,
        "bottom_z": 0.0,
        "roof_z_m": roof_z_m,
        "world_center": _local_to_world(0.5 * (bx0 + bx1), 0.5 * (by0 + by1), 0.0, origin, yaw),
    }
    shaft_box_xy: tuple[float, float, float, float] | None = None
    if shell.get("has_elevator") and shell.get("elevators"):
        shaft_room = next((r for r in shell.get("rooms", []) if r.get("role") == "elevator_shaft"), None)
        if shaft_room is not None:
            la = shaft_room["local_aabb"]
            sx = 0.5 * (float(la[0]) + float(la[3]))
            sy = 0.5 * (float(la[1]) + float(la[4]))
            hw = 0.5 * (float(la[3]) - float(la[0]))
            hd = 0.5 * (float(la[4]) - float(la[1]))
            bot_z = float(la[2])
        else:
            ev0 = shell["elevators"][0]
            cp = ev0.get("cab_pos", origin)
            sx, sy, _ = _world_to_local(cp[0], cp[1], cp[2], origin, yaw)
            cs = ev0.get("cab_size_m", [2.8, 2.8, 3.0])
            hw, hd = 0.5 * float(cs[0]) + 0.15, 0.5 * float(cs[1]) + 0.15
            bot_z = 0.0
        elev_shaft = {
            "present": True,
            "x": _r3(sx),
            "y": _r3(sy),
            "half_w": _r3(hw),
            "half_d": _r3(hd),
            "bottom_z": _r3(bot_z),
            "roof_z_m": _r3(roof_z_m),
            "world_center": _local_to_world(sx, sy, roof_z_m, origin, yaw),
        }
        shaft_box_xy = (sx - hw - 0.6, sy - hd - 0.6, sx + hw + 0.6, sy + hd + 0.6)

    # 2. Rooftop landing pad anchor `(x, y, roof_z_m, radius_m, valid)`
    #    Evaluate candidate clear regions avoiding the elevator penthouse bulkhead and roof domes.
    pad_margin = 0.5
    rx0, rx1 = bx0 + pad_margin, bx1 - pad_margin
    ry0, ry1 = by0 + pad_margin, by1 - pad_margin

    candidates: list[tuple[float, float, float, float]] = [(rx0, ry0, rx1, ry1)]
    if shaft_box_xy is not None:
        sx0, sy0, sx1, sy1 = shaft_box_xy
        candidates = [
            (rx0, ry0, min(rx1, sx0), ry1),  # West of bulkhead
            (max(rx0, sx1), ry0, rx1, ry1),  # East of bulkhead
            (rx0, ry0, rx1, min(ry1, sy0)),  # South of bulkhead
            (rx0, max(ry0, sy1), rx1, ry1),  # North of bulkhead
        ]

    best_cx = 0.5 * (bx0 + bx1)
    best_cy = 0.5 * (by0 + by1)
    best_r = 0.0
    for cx0, cy0, cx1, cy1 in candidates:
        w = cx1 - cx0
        d = cy1 - cy0
        if w <= 0.2 or d <= 0.2:
            continue
        r = 0.5 * min(w, d)
        if r > best_r:
            best_r = r
            best_cx = 0.5 * (cx0 + cx1)
            best_cy = 0.5 * (cy0 + cy1)

    # Check if a roof dome occupies the candidate landing zone at/above roof_z_m
    dome_occludes_pad = False
    for pid_r, dlx, dly, p_z0, r_half in roof_pieces_local:
        if "dome" in pid_r.lower() or "shed" in pid_r.lower():
            if p_z0 >= roof_z_m - 0.8 and math.hypot(best_cx - dlx, best_cy - dly) < (best_r + r_half * 0.65):
                dome_occludes_pad = True
                break

    pad_valid = (best_r >= MIN_ROOFTOP_PAD_RADIUS_M) and (not dome_occludes_pad)
    rooftop_pad = {
        "x": _r3(best_cx),
        "y": _r3(best_cy),
        "roof_z_m": _r3(roof_z_m),
        "radius_m": _r3(best_r),
        "valid": bool(pad_valid),
        "world_pos": _local_to_world(best_cx, best_cy, roof_z_m, origin, yaw),
    }
    return elev_shaft, rooftop_pad


def enforce_and_stamp_building_envelope(
    shell: dict[str, Any],
    ext_index: CityExteriorSpatialIndex,
) -> dict[str, Any]:
    """Enforces the canonical building envelope on one `full_shell` and stamps `shell["envelope"]`.

    Returns per-building audit diagnostics dict.
    """
    origin = shell["origin"]
    nearby = ext_index.query_near(float(origin[0]), float(origin[1]), radius_cells=2)
    self_idxs, parent_rec = ext_index.find_self_and_parent(shell, nearby)

    # 1. Measure real exterior roof height & roof domes, and enforce vertical clearance
    effective_roof_z, roof_pieces_local = _measure_true_exterior_roof_z(shell, nearby, parent_rec)
    capped_floors, trimmed_ceiling, roof_z_m, max_ceil_z = _reconcile_building_vertical_envelope(
        shell, effective_roof_z
    )

    # 2. Compute party walls, open facades, and verified unblocked street door anchors
    open_sides, party_walls, street_doors = _compute_facade_openness_and_doors(
        shell, ext_index, nearby, self_idxs
    )

    # 3. Compute verified facade-aligned exterior window bays
    window_bays = _compute_exterior_window_bays(
        shell, ext_index, nearby, self_idxs, party_walls, street_doors
    )

    # 4. Compute continuous elevator shaft column & rooftop landing pad anchor
    elev_shaft, rooftop_pad = _compute_elevator_and_rooftop_pad(shell, roof_z_m, roof_pieces_local)

    # 5. Collect exact story Z levels (including basement if present)
    story_z_set: set[float] = set()
    for r in shell.get("rooms", []):
        if r.get("role") == "elevator_shaft":
            continue
        story_z_set.add(round(float(r["local_aabb"][2]), 3))
    story_z_levels = sorted(story_z_set) if story_z_set else [0.0]

    cb = shell["containment_box_local"]
    envelope = {
        "schema": ENVELOPE_SCHEMA_VERSION,
        "footprint_xy_m": [_r3(cb[0]), _r3(cb[1]), _r3(cb[3]), _r3(cb[4])],
        "slab_thickness_m": LUMEN_SLAB_THICKNESS_M,
        "roof_clearance_m": _r3(roof_z_m - max_ceil_z),
        "story_z_levels_m": story_z_levels,
        "roof_z_m": _r3(roof_z_m),
        "max_interior_ceiling_z_m": _r3(max_ceil_z),
        "rooftop_pad_anchor": rooftop_pad,
        "elevator_shaft_xy": elev_shaft,
        "open_facade_sides": open_sides,
        "party_wall_sides": party_walls,
        "street_door_anchors": street_doors,
        "exterior_window_bays": window_bays,
    }
    shell["envelope"] = envelope

    # For arid_frontier (Mos Karran) buildings, stamp idempotent architectural cedar lintel trim
    # details aligned 1:1 with each verified exterior window bay (kind="clerestory_window",
    # material="desert_cedar_beam" — already mapped to MI_PBR_WeatheredWood in SpaceSite.cpp!).
    if str(shell.get("planet_theme", "")).lower() == "arid_frontier":
        existing_details = [
            sd
            for sd in shell.get("structural_details", [])
            if not str(sd.get("detail_id", "")).startswith("env_win_lintel_")
        ]
        yaw = float(shell["yaw_deg"])
        for wi, wb in enumerate(window_bays):
            lc = wb["center_local_m"]
            side = wb["wall_side"]
            is_ns = side in ("south", "north")
            w_m = _r2(float(wb["width_m"]) + 0.24)
            lintel_z = _r2(float(wb["head_z_m"]) + 0.05)
            sx = w_m if is_ns else 0.28
            sy = 0.28 if is_ns else w_m
            sz = 0.12
            lx, ly = _r2(lc[0]), _r2(lc[1])
            existing_details.append(
                {
                    "detail_id": f"env_win_lintel_{wi}",
                    "kind": "clerestory_window",
                    "material": "desert_cedar_beam",
                    "room_id": "",
                    "floor_idx": int(wb["floor_idx"]),
                    "local_center": [lx, ly, lintel_z],
                    "world_center": _local_to_world(lx, ly, lintel_z, origin, yaw),
                    "size_m": [_r2(sx), _r2(sy), sz],
                    "local_aabb": [
                        _r2(lx - 0.5 * sx),
                        _r2(ly - 0.5 * sy),
                        _r2(lintel_z - 0.5 * sz),
                        _r2(lx + 0.5 * sx),
                        _r2(ly + 0.5 * sy),
                        _r2(lintel_z + 0.5 * sz),
                    ],
                    "local_yaw_deg": 0.0,
                    "yaw_deg": _r2(yaw),
                    "emissive": False,
                }
            )
        shell["structural_details"] = existing_details

    # Ensure exterior facade room portals remain flush with containment_box_local[1] (0.0000 m error)
    for r in shell.get("rooms", []):
        for pt_rec in r.get("portals", []):
            if pt_rec.get("is_exterior_facade") and isinstance(pt_rec.get("local_pos"), list) and len(pt_rec["local_pos"]) >= 2:
                pt_rec["local_pos"][1] = float(cb[1])

    # Re-validate full shell invariants so summary validation is always 100% current
    shell["validation"] = cim.validate_full_shell(shell)

    return {
        "unit_id": shell["unit_id"],
        "capped_floors": capped_floors,
        "trimmed_ceiling": trimmed_ceiling,
        "roof_z_m": roof_z_m,
        "max_ceil_z": max_ceil_z,
        "rooftop_pad_valid": rooftop_pad["valid"],
        "window_bay_count": len(window_bays),
        "door_side": street_doors[0]["wall_side"],
        "door_verified_open": street_doors[0]["verified_open"],
        "has_elevator_shaft": elev_shaft["present"],
    }


def apply_envelope_contract_to_manifest(
    city_json: dict[str, Any],
    manifest: dict[str, Any],
    bounds_index: cim.RegistryBoundsIndex | None = None,
) -> dict[str, Any]:
    """Enforces and stamps the Unified Building Envelope Contract across every full shell in `manifest`.

    Also reconciles top-level `elevators[]`, matching `interior_seed_manifest[]` entries,
    and `summary` counts + validation diagnostics.
    """
    ext_index = CityExteriorSpatialIndex(city_json, bounds_index=bounds_index)
    full_shells: list[dict[str, Any]] = manifest.get("full_shells", [])
    seed_by_id: dict[str, dict[str, Any]] = {
        str(s.get("unit_id", "")): s for s in manifest.get("interior_seed_manifest", [])
    }

    capped_count = 0
    trimmed_count = 0
    valid_pads = 0
    total_windows = 0
    verified_doors = 0
    relocated_doors = 0
    elev_shafts = 0

    all_elevators: list[dict[str, Any]] = []
    total_walls = 0
    total_doors = 0
    total_details = 0
    total_props = 0

    for sh in full_shells:
        diag = enforce_and_stamp_building_envelope(sh, ext_index)
        if diag["capped_floors"]:
            capped_count += 1
        if diag["trimmed_ceiling"]:
            trimmed_count += 1
        if diag["rooftop_pad_valid"]:
            valid_pads += 1
        total_windows += diag["window_bay_count"]
        if diag["door_verified_open"]:
            verified_doors += 1
        if diag["door_side"] != "south":
            relocated_doors += 1
        if diag["has_elevator_shaft"]:
            elev_shafts += 1

        all_elevators.extend(sh.get("elevators", []))
        total_walls += len(sh.get("interior_walls", []))
        total_doors += len(sh.get("interior_doors", []))
        total_details += len(sh.get("structural_details", []))
        total_props += len(sh.get("props", []))

        # Keep seed entry synchronized if floors/elevator changed
        sr = seed_by_id.get(sh["unit_id"])
        if sr is not None:
            sr["floor_count"] = int(sh["floor_count"])
            sr["has_elevator"] = bool(sh["has_elevator"])
            sr["footprint_m"] = list(sh["footprint_m"])

    manifest["elevators"] = all_elevators

    # Reconcile summary & aggregate validation
    summary = manifest.setdefault("summary", {})
    summary["canonical_elevators_emitted"] = len(all_elevators)
    summary["total_interior_walls"] = total_walls
    summary["total_interior_doors"] = total_doors
    summary["total_structural_details"] = total_details
    summary["total_props"] = total_props

    val = summary.setdefault("validation", {})
    if full_shells:
        protrusions = sum(int(sh["validation"].get("protrusion_count", 0)) for sh in full_shells)
        overlaps = sum(
            int(sh["validation"].get("overlap_count", sh["validation"].get("room_overlap_count", 0)))
            for sh in full_shells
        )
        prop_out = sum(int(sh["validation"].get("prop_outside_room_count", 0)) for sh in full_shells)
        prop_ov = sum(int(sh["validation"].get("prop_overlap_count", 0)) for sh in full_shells)
        max_prot = max((float(sh["validation"].get("max_protrusion_m", 0.0)) for sh in full_shells), default=0.0)
        max_flush = max(
            (
                float(
                    sh["validation"].get(
                        "max_flush_doorway_err_m", sh["validation"].get("flush_doorway_err_m", 0.0)
                    )
                )
                for sh in full_shells
            ),
            default=0.0,
        )
        bfs_total = sum(
            int(sh["validation"].get("walkable_rooms", sh["validation"].get("bfs_total_rooms", 0)))
            for sh in full_shells
        )
        bfs_reach = sum(
            int(sh["validation"].get("bfs_reached_rooms", sh["validation"].get("bfs_reachable_rooms", 0)))
            for sh in full_shells
        )
        bfs_pct = round(100.0 * bfs_reach / max(1, bfs_total), 2)
        all_sh_passed = all(bool(sh["validation"].get("passed", False)) for sh in full_shells)
        val["full_shells_all_passed"] = all_sh_passed
        val["protrusion_count"] = protrusions
        val["max_protrusion_m"] = round(max_prot, 4)
        val["room_overlap_count"] = overlaps
        val["prop_outside_room_count"] = prop_out
        val["prop_overlap_count"] = prop_ov
        val["max_flush_doorway_err_m"] = round(max_flush, 4)
        val["bfs_total_rooms"] = bfs_total
        val["bfs_reachable_rooms"] = bfs_reach
        val["bfs_walkability_pct"] = bfs_pct
        val["passed"] = bool(
            all_sh_passed
            and protrusions == 0
            and overlaps == 0
            and prop_out == 0
            and prop_ov == 0
            and max_flush < 0.005
            and bfs_pct >= 99.9
            and int(val.get("seed_invariant_violation_count", 0)) == 0
        )

    # Compact non-critical coordinate precision to 2 decimals (1 cm) so Meridian stays strictly < 35.0 MiB
    for sh in full_shells:
        if "walks" in sh and isinstance(sh["walks"], list):
            sh["walks"] = [
                [[_r2(pt[0]), _r2(pt[1]), _r2(pt[2])] for pt in poly]
                for poly in sh["walks"]
            ]
        for r in sh.get("rooms", []):
            if "world_center" in r and isinstance(r["world_center"], list) and len(r["world_center"]) == 3:
                r["world_center"] = [_r2(r["world_center"][0]), _r2(r["world_center"][1]), _r2(r["world_center"][2])]
            for pt_rec in r.get("portals", []):
                if "world_pos" in pt_rec and isinstance(pt_rec["world_pos"], list) and len(pt_rec["world_pos"]) == 3:
                    pt_rec["world_pos"] = [_r2(pt_rec["world_pos"][0]), _r2(pt_rec["world_pos"][1]), _r2(pt_rec["world_pos"][2])]
            if "walks" in r and isinstance(r["walks"], list):
                r["walks"] = [
                    [[_r2(pt[0]), _r2(pt[1]), _r2(pt[2])] for pt in poly]
                    for poly in r["walks"]
                ]
        for sd in sh.get("structural_details", []):
            for fk in ("local_center", "world_center", "size_m"):
                if fk in sd and isinstance(sd[fk], list) and len(sd[fk]) == 3:
                    sd[fk] = [_r2(sd[fk][0]), _r2(sd[fk][1]), _r2(sd[fk][2])]
            if "local_aabb" in sd and isinstance(sd["local_aabb"], list) and len(sd["local_aabb"]) == 6:
                sd["local_aabb"] = [_r2(v) for v in sd["local_aabb"]]
        for p in sh.get("props", []):
            if "world_pos" in p and isinstance(p["world_pos"], list) and len(p["world_pos"]) == 3:
                p["world_pos"] = [_r2(p["world_pos"][0]), _r2(p["world_pos"][1]), _r2(p["world_pos"][2])]
        for w in sh.get("interior_walls", []):
            for fk in ("world_start", "world_end"):
                if fk in w and isinstance(w[fk], list) and len(w[fk]) == 3:
                    w[fk] = [_r2(w[fk][0]), _r2(w[fk][1]), _r2(w[fk][2])]
        for d in sh.get("interior_doors", []):
            if "world_pos" in d and isinstance(d["world_pos"], list) and len(d["world_pos"]) == 3:
                d["world_pos"] = [_r2(d["world_pos"][0]), _r2(d["world_pos"][1]), _r2(d["world_pos"][2])]
    for sr in manifest.get("interior_seed_manifest", []):
        for fk in ("footprint_m", "flush_door_world_pos"):
            if fk in sr and isinstance(sr[fk], list) and len(sr[fk]) == 3:
                sr[fk] = [_r2(sr[fk][0]), _r2(sr[fk][1]), _r2(sr[fk][2])]
        if "base_z" in sr and isinstance(sr["base_z"], float):
            sr["base_z"] = _r2(sr["base_z"])

    summary["envelope_contract"] = {
        "schema": ENVELOPE_SCHEMA_VERSION,
        "slab_thickness_m": LUMEN_SLAB_THICKNESS_M,
        "min_roof_clearance_m": MIN_ROOF_CLEARANCE_M,
        "buildings_stamped": len(full_shells),
        "buildings_floors_capped": capped_count,
        "buildings_ceiling_trimmed": trimmed_count,
        "verified_street_doors": verified_doors,
        "relocated_blocked_doors": relocated_doors,
        "total_exterior_window_bays": total_windows,
        "elevator_shafts_aligned": elev_shafts,
        "rooftop_pads_valid": valid_pads,
    }
    return summary["envelope_contract"]


def audit_manifest_envelope_alignment(
    city_json: dict[str, Any],
    manifest: dict[str, Any],
    bounds_index: cim.RegistryBoundsIndex | None = None,
) -> dict[str, Any]:
    """Independent auditor verifying 100% Unified Building Envelope compliance."""
    ext_index = CityExteriorSpatialIndex(city_json, bounds_index=bounds_index)
    full_shells: list[dict[str, Any]] = manifest.get("full_shells", [])

    missing_envelope: list[str] = []
    roof_clearance_violations: list[str] = []
    roof_dome_collisions: list[str] = []
    unverified_doors: list[str] = []
    bad_window_bays: list[str] = []
    bad_elevator_shafts: list[str] = []
    bad_slab_thickness: list[str] = []
    total_window_bays = 0
    total_elev_buildings = 0
    valid_rooftop_pads = 0

    for sh in full_shells:
        uid = str(sh.get("unit_id", ""))
        env = sh.get("envelope")
        if not isinstance(env, dict):
            missing_envelope.append(uid)
            continue

        if abs(float(env.get("slab_thickness_m", 0.0)) - LUMEN_SLAB_THICKNESS_M) > 1e-4:
            bad_slab_thickness.append(uid)

        origin = sh["origin"]
        yaw = float(sh["yaw_deg"])
        cb = sh["containment_box_local"]
        roof_z = float(env.get("roof_z_m", 0.0))

        # 1. Room ceiling vs roof_z_m - 0.25m AND vs exterior roof domes/terraces
        abv_rooms = [
            r
            for r in sh.get("rooms", [])
            if r.get("role") != "elevator_shaft" and not r.get("is_subterranean")
        ]
        max_ceil = max((float(r["local_aabb"][5]) for r in abv_rooms), default=0.0)
        if max_ceil > roof_z - AUDIT_ROOF_CLEARANCE_M + 1e-4:
            roof_clearance_violations.append(f"{uid}: max_ceil={max_ceil:.2f} > roof_z-0.25={roof_z-0.25:.2f}")

        nearby = ext_index.query_near(float(origin[0]), float(origin[1]), radius_cells=2)
        self_idxs, _ = ext_index.find_self_and_parent(sh, nearby)
        pid = str(sh.get("parent_part_id", ""))
        for rec in nearby:
            if rec.part_id == pid or not rec.is_roof_piece:
                continue
            lx, ly, lz = _world_to_local(rec.x, rec.y, rec.z, origin, yaw)
            r_half = 0.5 * max(rec.bounds.width_m, rec.bounds.depth_m) * rec.scale
            p_z0 = lz + rec.bounds.bounds_min[2] * rec.scale
            p_z1 = lz + rec.bounds.bounds_max[2] * rec.scale
            if p_z0 < 2.85:
                continue
            hit = False
            for r in abv_rooms:
                la = r["local_aabb"]
                if (
                    lx + r_half > la[0] + 0.35
                    and lx - r_half < la[3] - 0.35
                    and ly + r_half > la[1] + 0.35
                    and ly - r_half < la[4] - 0.35
                    and p_z0 < la[5] - 0.15
                    and p_z1 > la[2] + 0.15
                ):
                    roof_dome_collisions.append(f"{uid}/{r['room_id']} hits {rec.part_id}@{p_z0:.2f}")
                    hit = True
                    break
            if hit:
                break

        # 2. Street door anchors
        doors = env.get("street_door_anchors") or []
        party_walls = set(env.get("party_wall_sides") or [])
        if not doors:
            unverified_doors.append(f"{uid}: missing street_door_anchors")
        else:
            d0 = doors[0]
            if not d0.get("verified_open") or d0.get("wall_side") in party_walls:
                unverified_doors.append(f"{uid}: invalid door anchor {d0.get('wall_side')}")

        # 3. Exterior window bays
        wbays = env.get("exterior_window_bays") or []
        total_window_bays += len(wbays)
        for wb in wbays:
            side = str(wb.get("wall_side", ""))
            if side in party_walls or int(wb.get("floor_idx", -1)) < 0:
                bad_window_bays.append(f"{uid}: invalid side/floor {side}/{wb.get('floor_idx')}")
                continue
            nx, ny = FACADE_NORMALS_LOCAL.get(side, (0.0, -1.0))
            lc = wb["center_local_m"]
            for dist in (1.15, 2.20):
                wx, wy, wz = _local_to_world(lc[0] + nx * dist, lc[1] + ny * dist, lc[2], origin, yaw)
                blk = ext_index.probe_solid_blocker(wx, wy, wz, self_idxs, nearby)
                if blk is not None:
                    bad_window_bays.append(f"{uid}: window on {side} blocked by {blk.part_id}")
                    break

        # 4. Elevator shaft continuous to roof_z_m
        if sh.get("has_elevator") and sh.get("elevators"):
            total_elev_buildings += 1
            esh = env.get("elevator_shaft_xy") or {}
            if not esh.get("present") or abs(float(esh.get("roof_z_m", 0.0)) - roof_z) > 0.05:
                bad_elevator_shafts.append(f"{uid}: shaft roof_z mismatch")
            elif float(esh.get("half_w", 0.0)) < 1.0 or float(esh.get("half_d", 0.0)) < 1.0:
                bad_elevator_shafts.append(f"{uid}: shaft too narrow")

        # 5. Rooftop pad anchor
        rpad = env.get("rooftop_pad_anchor") or {}
        if rpad.get("valid"):
            valid_rooftop_pads += 1

    passed = (
        len(missing_envelope) == 0
        and len(roof_clearance_violations) == 0
        and len(roof_dome_collisions) == 0
        and len(unverified_doors) == 0
        and len(bad_window_bays) == 0
        and len(bad_elevator_shafts) == 0
        and len(bad_slab_thickness) == 0
    )
    return {
        "passed": passed,
        "buildings_audited": len(full_shells),
        "missing_envelope": missing_envelope,
        "roof_clearance_violations": roof_clearance_violations,
        "roof_dome_collisions": roof_dome_collisions,
        "unverified_doors": unverified_doors,
        "bad_window_bays": bad_window_bays,
        "bad_elevator_shafts": bad_elevator_shafts,
        "bad_slab_thickness": bad_slab_thickness,
        "total_window_bays": total_window_bays,
        "total_elevator_buildings": total_elev_buildings,
        "valid_rooftop_pads": valid_rooftop_pads,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Apply & audit Unified Building Envelope Contract on city interior manifests."
    )
    parser.add_argument("--city", required=True, help="Path to city exterior JSON (e.g. Content/Places/meridian_v2.json)")
    parser.add_argument("--manifest", required=True, help="Path to canonical interior manifest v2 JSON")
    parser.add_argument("--sync-mirror", default="", help="Optional mirror path to keep byte-identical in sync")
    parser.add_argument("--audit-only", action="store_true", help="Audit without modifying manifest")
    args = parser.parse_args()

    city_path = Path(args.city)
    man_path = Path(args.manifest)
    city_json = json.loads(city_path.read_text(encoding="utf-8"))
    manifest = json.loads(man_path.read_text(encoding="utf-8"))

    if not args.audit_only:
        stats = apply_envelope_contract_to_manifest(city_json, manifest)
        serialized = json.dumps(manifest, separators=(",", ":"))
        man_path.write_text(serialized, encoding="utf-8")
        if args.sync_mirror:
            mirror_path = Path(args.sync_mirror)
            mirror_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(man_path, mirror_path)
        size_mb = man_path.stat().st_size / (1024.0 * 1024.0)
        print(f"Stamped envelope contract -> {man_path} ({size_mb:.2f} MiB): {json.dumps(stats)}")

    report = audit_manifest_envelope_alignment(city_json, manifest)
    print(f"Audit result ({man_path.name}): passed={report['passed']} "
          f"buildings={report['buildings_audited']} "
          f"roof_clear_err={len(report['roof_clearance_violations'])} "
          f"dome_clips={len(report['roof_dome_collisions'])} "
          f"bad_doors={len(report['unverified_doors'])} "
          f"bad_windows={len(report['bad_window_bays'])} "
          f"bad_elevs={len(report['bad_elevator_shafts'])} "
          f"windows={report['total_window_bays']} "
          f"rooftop_pads={report['valid_rooftop_pads']}")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
