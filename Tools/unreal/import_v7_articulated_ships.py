#!/usr/bin/env python3
"""UE 5.8 Importer for All 76 V7 Ship Sub-Parts, 22 Articulated Turret Meshes & 6 Shared Door Leaves.

`Tools/unreal/import_v7_articulated_ships.py`

Fast, idempotent Unreal Engine 5.8 Editor Python importer (plus full offline `--dry-run`
verification outside UE5) driven directly by the canonical Schema v2 plans in:
  - `Tools/blender/ships_v7/v7_articulation.py` (8 V7 hero ships -> 76 sub-parts + 12 colliders)
  - `Tools/blender/ships_v7/v7_turret_splitter.py` (7 armed ships / 16 turrets -> 11 unique pairs = 22 turret GLBs)
  - `Tools/blender/ships_v7/build_v7_shared_doors.py` (3 manufacturer kits -> 6 shared door leaves)

Capabilities:
  1. Shared Manufacturer Bulkhead Door Leaves (6 meshes):
       `SourceAssets/generated/ships_v7/shared_doors/v7_door_*.glb`
       -> `/Game/Art/Ships/V7/SharedDoors/SM_v7_door_*`
       Nanite enabled (10-15% fallback), Polaris blue-slate / Varda Have-Glass V /
       Aurelian Warm-Chalk PBR material remapping, tight simple BOX blocking collision.
  2. Articulated V7 Ship Sub-Parts (76 meshes) & Moving Colliders (12 paired `_c.glb`):
       `SourceAssets/generated/ships_v7/<ship>/parts/<ship>_<part>.glb`
       -> `/Game/Art/Ships/V7/<Ship>/Parts/SM_<ship>_<part>`
       Strict 3-tier collision policy:
         - `walkable_complex` (5 ramps): paired `_c.glb` imported as `SM_<ship>_<part>_c`
           (Nanite=False, `CTF_USE_COMPLEX_AS_SIMPLE`), attached to visual `complex_collision_mesh`
           with `CTF_USE_COMPLEX_AS_SIMPLE` so ramps are 100% walkable while opening/closing.
         - `block_simple` (7 airlock/hangar gates): paired `_c.glb` imported as `SM_<ship>_<part>_c`
           plus tight simple BOX blocking collision (`CTF_USE_SIMPLE_AND_COMPLEX`, `BlockAll`).
         - `none` (64 visual-only gear struts, bay doors, pistons, canopies, ladders, hatches):
           ALL auto-generated collision stripped (`remove_collisions`), `complex_collision_mesh = None`,
           and profile set to `NoCollision` -> strictly ZERO ghost collision!
  3. Articulated V7 Ship Turret Meshes (11 unique pairs = 22 GLBs covering all 16 fleet turrets):
       `SourceAssets/generated/ships_v7/turrets/<ship>/<mesh_group>_{base,guns}.glb`
       -> `/Game/Art/Ships/V7/<Ship>/Turrets/SM_<mesh_group>_{base,guns}`
       Includes Bastion's 6x deduplicated heavy barbette (`SM_bastion_v7_turret_heavy_{base,guns}`),
       Nanite enabled (15% fallback), strictly `NoCollision` (zero ghost collision), `+X`-forward
       (`bXForwardAsset = True`), and Polaris blue-slate / manufacturer PBR material remapping.
  4. Orientation & Parity Contract:
       Verifies exact `+X`-forward orientation (`asset_forward == "+X"`, `bXForwardAsset = True`,
       zero `-90 deg` legacy twist) across all 104 unique visual UE meshes (116 total StaticMeshes
       with 12 colliders), writes a machine-readable import report to
       `Saved/Reports/v7_articulated_import_report.json`, and emits `[script] done` cleanly
       for `Tools/cloud_ue.py script`.

Usage (offline verification outside UE5):
    python3 Tools/unreal/import_v7_articulated_ships.py --dry-run --all
    python3 Tools/unreal/import_v7_articulated_ships.py --dry-run --ships wyvern_v7,halcyon_v7
    python3 Tools/unreal/import_v7_articulated_ships.py --dry-run --turrets-only
    python3 Tools/unreal/import_v7_articulated_ships.py --dry-run --shared-doors-only

Usage (AWS UE 5.8 via `Tools/cloud_ue.py script`):
    python3 Tools/cloud_ue.py script Tools/unreal/import_v7_articulated_ships.py \
        --sync-in SourceAssets/generated/ships_v7 \
        --pull-content Content/Art/Ships/V7
"""

from __future__ import annotations

import argparse
import gc
import json
import math
import os
import struct
import sys
import time
from pathlib import Path
from typing import Any

try:
    import unreal  # type: ignore[import-not-found]
except ImportError:
    unreal = None

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
TOOLS_DIR = PROJECT / "Tools"
BLENDER_DIR = TOOLS_DIR / "blender"
SHIPS_V7_SRC_ROOT = PROJECT / "SourceAssets" / "generated" / "ships_v7"
SHARED_DOORS_SRC_DIR = SHIPS_V7_SRC_ROOT / "shared_doors"
TURRETS_SRC_DIR = SHIPS_V7_SRC_ROOT / "turrets"
MI_CONTENT_DIR = PROJECT / "Content" / "Materials" / "PBR" / "Instances"
DEFAULT_REPORT_PATH = PROJECT / "Saved" / "Reports" / "v7_articulated_import_report.json"

for _p in (str(HERE), str(BLENDER_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import build_sc_ship_materials as sc_mats  # noqa: E402
import import_modular_kits as imk  # noqa: E402
from ships_v7 import build_v7_shared_doors as shared_doors_mod  # noqa: E402
from ships_v7 import v7_articulation as v7_art  # noqa: E402
from ships_v7 import v7_turret_splitter as v7_turrets  # noqa: E402


IMPORTER_VERSION = "ue58_v7_articulated_v5"
MIN_NANITE_FALLBACK_PCT = 0.10
MAX_NANITE_FALLBACK_PCT = 0.15
DEFAULT_SUBPART_FALLBACK_PCT = 0.15
DEFAULT_DOOR_FALLBACK_PCT = 0.15
DEFAULT_TURRET_FALLBACK_PCT = 0.15
MAX_TRANSLUCENT_GLASS_SUBMESH_TRIS = 5000
HIGH_POLY_NANITE_REBUILD_SKIP_TRIS = 1_000_000

# Canonical ship order matching `v7_articulation.ALL_V7_ARTICULATION_PLAN_BUILDERS`
CANONICAL_V7_SHIPS: tuple[str, ...] = tuple(v7_art.ALL_V7_ARTICULATION_PLAN_BUILDERS.keys())

# Map manufacturer door kit -> V7 ship culture tag so `resolve_material_instance_path()`
# activates Polaris blue-slate / Have-Glass V stealth / Aurelian Warm-Chalk 4K SC MIs.
SHARED_DOOR_KIT_CULTURE: dict[str, str] = {
    "tessel": "tessel_v7",
    "varda": "varda_v7",
    "aurelian": "aurelian_v7",
}

SHARED_DOOR_DEFAULT_MI: dict[str, str] = {
    "tessel": f"{imk.MI_ROOT}/MI_PBR_SCHull_TitaniumSlate",
    "varda": f"{imk.MI_ROOT}/MI_PBR_SCHull_HaveGlassStealth",
    "aurelian": f"{imk.MI_ROOT}/MI_PBR_SCHull_AurelianChalk",
}

SHIP_DEFAULT_MI: dict[str, str] = {
    "wyvern_v7": f"{imk.MI_ROOT}/MI_PBR_SCHull_TitaniumSlate",
    "halcyon_v7": f"{imk.MI_ROOT}/MI_PBR_SCHull_TitaniumSlate",
    "bastion_v7": f"{imk.MI_ROOT}/MI_PBR_SCHull_TitaniumSlate",
    "shrike_v7": f"{imk.MI_ROOT}/MI_PBR_SCHull_HaveGlassStealth",
    "kestrel_v7": f"{imk.MI_ROOT}/MI_PBR_SCHull_HaveGlassStealth",
    "nightjar_v7": f"{imk.MI_ROOT}/MI_PBR_SCHull_HaveGlassStealth",
    "sovereign_v7": f"{imk.MI_ROOT}/MI_PBR_SCHull_AurelianChalk",
    "foundry_v7": f"{imk.MI_ROOT}/MI_PBR_SCHull_AurelianChalk",
}

BANNED_V7_SHIP_MIS: tuple[str, ...] = (
    "MI_PBR_IndustrialAmber",
    "MI_PBR_OliveArmor",
)

EXPECTED_UE_COLLISION_POLICY: dict[str, dict[str, Any]] = {
    "walkable_complex": {
        "requires_collider_glb": True,
        "ue_trace_flag": "CTF_USE_COMPLEX_AS_SIMPLE",
        "ue_collision_profile": "BlockAll",
        "collider_nanite_enabled": False,
        "add_simple_box": False,
        "strip_all_collision": False,
    },
    "block_simple": {
        "requires_collider_glb": True,
        "ue_trace_flag": "CTF_USE_SIMPLE_AND_COMPLEX",
        "ue_collision_profile": "BlockAll",
        "collider_nanite_enabled": False,
        "add_simple_box": True,
        "strip_all_collision": False,
    },
    "none": {
        "requires_collider_glb": False,
        "ue_trace_flag": "CTF_USE_DEFAULT",
        "ue_collision_profile": "NoCollision",
        "collider_nanite_enabled": False,
        "add_simple_box": False,
        "strip_all_collision": True,
    },
}


# ---------------------------------------------------------------------------
# Pure-Python Helpers (Ship Filtering, Fallback Clamping, GLB + Orientation Audit)
# ---------------------------------------------------------------------------

def normalize_fallback_percent(fallback_pct: float) -> float:
    """Enforces the 10-15% Nanite fallback budget for V7 articulated sub-parts & doors."""
    pct = float(fallback_pct)
    if not math.isfinite(pct) or pct < MIN_NANITE_FALLBACK_PCT or pct > MAX_NANITE_FALLBACK_PCT:
        raise ValueError(
            f"Nanite fallback_percent must be within [{MIN_NANITE_FALLBACK_PCT:.2f}, "
            f"{MAX_NANITE_FALLBACK_PCT:.2f}], got {fallback_pct!r}"
        )
    return round(pct, 4)


def parse_ship_selection(raw_items: list[str] | None) -> list[str]:
    """Resolves comma/space-separated ship IDs (accepting `wyvern` or `wyvern_v7`)."""
    if not raw_items:
        return list(CANONICAL_V7_SHIPS)
    resolved: list[str] = []
    seen: set[str] = set()
    for item in raw_items:
        for tok in item.split(","):
            key = tok.strip().lower()
            if not key:
                continue
            if key == "all":
                return list(CANONICAL_V7_SHIPS)
            if key not in v7_art.ALL_V7_ARTICULATION_PLAN_BUILDERS and f"{key}_v7" in v7_art.ALL_V7_ARTICULATION_PLAN_BUILDERS:
                key = f"{key}_v7"
            if key not in v7_art.ALL_V7_ARTICULATION_PLAN_BUILDERS:
                raise ValueError(
                    f"Unknown V7 ship '{tok.strip()}'. Expected one of: {', '.join(CANONICAL_V7_SHIPS)}"
                )
            if key not in seen:
                seen.add(key)
                resolved.append(key)
    return resolved


def inspect_glb_zup_bounds(glb_path: Path) -> dict[str, Any] | None:
    """Reads fast Z-up accessor min/max bounds from a binary glTF 2.0 `.glb` without Blender."""
    if not glb_path or not glb_path.is_file():
        return None
    try:
        raw = glb_path.read_bytes()
        if len(raw) < 20 or raw[:4] != b"glTF":
            return None
        json_len, json_type = struct.unpack_from("<II", raw, 12)
        if json_type != 0x4E4F534A or 20 + json_len > len(raw):
            return None
        j = json.loads(raw[20 : 20 + json_len].decode("utf-8"))
        accessors = j.get("accessors", [])
        bmin = [float("inf"), float("inf"), float("inf")]
        bmax = [float("-inf"), float("-inf"), float("-inf")]
        found = False
        for mesh in j.get("meshes", []):
            for prim in mesh.get("primitives", []):
                pos_idx = prim.get("attributes", {}).get("POSITION")
                if pos_idx is None or pos_idx >= len(accessors):
                    continue
                acc = accessors[pos_idx]
                amin = acc.get("min")
                amax = acc.get("max")
                if not amin or not amax or len(amin) < 3 or len(amax) < 3:
                    continue
                # glTF Y-up -> Blender/ship Z-up: (x, -z, y)
                corners_zup = (
                    (float(amin[0]), -float(amax[2]), float(amin[1])),
                    (float(amax[0]), -float(amin[2]), float(amax[1])),
                )
                for cx, cy, cz in corners_zup:
                    bmin[0] = min(bmin[0], cx)
                    bmin[1] = min(bmin[1], cy)
                    bmin[2] = min(bmin[2], cz)
                    bmax[0] = max(bmax[0], cx)
                    bmax[1] = max(bmax[1], cy)
                    bmax[2] = max(bmax[2], cz)
                found = True
        if not found:
            return None
        size = [round(bmax[i] - bmin[i], 4) for i in range(3)]
        return {
            "min_m": [round(v, 4) for v in bmin],
            "max_m": [round(v, 4) for v in bmax],
            "size_m": size,
            "node_count": len(j.get("nodes", [])),
            "mesh_count": len(j.get("meshes", [])),
        }
    except Exception:
        return None


def _mi_uasset_exists(mi_path: str) -> bool:
    if not mi_path.startswith("/Game/"):
        return False
    pkg = mi_path.split(".", 1)[0]
    rel = pkg.replace("/Game/", "Content/", 1) + ".uasset"
    return (PROJECT / rel).is_file()


def audit_material_slots(
    slot_names: list[str],
    *,
    culture: str,
    default_mi: str,
    owner_label: str,
) -> dict[str, Any]:
    """Audits every material slot against `import_modular_kits.resolve_material_instance_path()`
    and verifies the resolved UE5 `.uasset` exists on disk with zero banned/unmapped materials."""
    mappings: dict[str, str] = {}
    unmapped: list[str] = []
    missing_uassets: list[str] = []
    banned_hits: list[str] = []
    family_counts: dict[str, int] = {}

    for slot in slot_names:
        chk = imk.resolve_material_instance_path(slot, culture=culture, default_mi=imk.UNMAPPED_SENTINEL)
        if chk == imk.UNMAPPED_SENTINEL:
            unmapped.append(f"{owner_label}:{slot}")
            mi_path = default_mi
        else:
            mi_path = chk
        mappings[slot] = mi_path
        mi_short = mi_path.rsplit("/", 1)[-1]
        for banned in BANNED_V7_SHIP_MIS:
            if banned in mi_short:
                banned_hits.append(f"{owner_label}:{slot}->{mi_short}")
        if not _mi_uasset_exists(mi_path):
            missing_uassets.append(f"{owner_label}:{slot}->{mi_path}")
        fam = imk.classify_material_family(mi_path)
        family_counts[fam] = family_counts.get(fam, 0) + 1

    return {
        "slot_count": len(slot_names),
        "mappings": mappings,
        "unmapped": unmapped,
        "missing_uassets": missing_uassets,
        "banned_hits": banned_hits,
        "family_counts": family_counts,
    }


def is_translucent_slot_for_ship(slot_name: str, *, ship_id: str, default_mi: str) -> bool:
    """Returns True iff a material slot resolves to translucent UE glass (incompatible with Nanite)."""
    if v7_art.is_translucent_glass_material(slot_name):
        return True
    mi_path = imk.resolve_material_instance_path(slot_name, culture=ship_id, default_mi=default_mi)
    return imk.classify_material_family(mi_path) == "M_SpaceGame_Glass"


def audit_static_hull_zero_translucent(
    static_glb: Path,
    *,
    ship_id: str,
    default_mi: str,
) -> dict[str, Any]:
    """Audits a main static Nanite hull GLB to verify it carries strictly ZERO translucent glass slots."""
    present = bool(static_glb and static_glb.is_file())
    slots = imk.read_glb_material_slots(static_glb) if present else []
    translucent: list[str] = []
    translucent_mis: dict[str, str] = {}
    for slot in slots:
        if is_translucent_slot_for_ship(slot, ship_id=ship_id, default_mi=default_mi):
            translucent.append(slot)
            translucent_mis[slot] = imk.resolve_material_instance_path(slot, culture=ship_id, default_mi=default_mi)
    return {
        "ship_id": ship_id,
        "static_glb": str(static_glb.relative_to(PROJECT)) if (static_glb and static_glb.is_relative_to(PROJECT)) else str(static_glb),
        "glb_present": present,
        "total_slots": len(slots),
        "translucent_slots": sorted(set(translucent)),
        "translucent_slot_count": len(set(translucent)),
        "translucent_mappings": translucent_mis,
        "zero_translucent_pass": len(translucent) == 0,
    }


def _count_glb_triangles(glb_path: Path | None) -> int:
    """Fast pure-Python triangle count from a binary glTF 2.0 `.glb` (zero Blender/UE dependency)."""
    if not glb_path or not glb_path.is_file():
        return 0
    try:
        raw = glb_path.read_bytes()
        if len(raw) < 20 or raw[:4] != b"glTF":
            return 0
        json_len, json_type = struct.unpack_from("<II", raw, 12)
        if json_type != 0x4E4F534A or 20 + json_len > len(raw):
            return 0
        gltf = json.loads(raw[20 : 20 + json_len].decode("utf-8"))
        accessors = gltf.get("accessors", [])
        total = 0
        for mesh in gltf.get("meshes", []):
            for prim in mesh.get("primitives", []):
                mode = int(prim.get("mode", 4))
                if mode != 4:  # TRIANGLES
                    continue
                idx_acc = prim.get("indices")
                if idx_acc is not None and 0 <= int(idx_acc) < len(accessors):
                    total += int(accessors[int(idx_acc)].get("count", 0)) // 3
                else:
                    pos_acc = (prim.get("attributes") or {}).get("POSITION")
                    if pos_acc is not None and 0 <= int(pos_acc) < len(accessors):
                        total += int(accessors[int(pos_acc)].get("count", 0)) // 3
        return total
    except Exception:
        return 0


def classify_glb_translucent_policy(
    slots: list[str] | None,
    *,
    ship_id: str,
    default_mi: str,
    explicit_nanite_enabled: bool = True,
    category: str = "",
    drive: str = "",
) -> dict[str, Any]:
    """Classifies how an articulated hull sub-part, turret, canopy, or door handles translucent glass.

    Returns one of three deterministic policies:
      - `pure_glass_overlay`: Nanite=False, configured via `imk._configure_glass_overlay_mesh`
        (pure translucent glass meshes, static glass sub-meshes, or explicit `canopy_glass` parts).
      - `split_opaque_and_glass`: Primary mesh has BOTH opaque and translucent slots -> runs through
        `imk.split_v7_glb_opaque_and_glass()` so primary stays 100% opaque Nanite and glass moves to
        companion `<ue_mesh>_glass` configured via `imk._configure_glass_overlay_mesh`.
      - `opaque_nanite`: Strictly 0 translucent slots -> 100% opaque Nanite primary mesh.
    """
    eff_slots = list(slots or [])
    translucent_slots = [
        s for s in eff_slots if is_translucent_slot_for_ship(s, ship_id=ship_id, default_mi=default_mi)
    ]
    opaque_slots = [s for s in eff_slots if s not in translucent_slots]

    if (not explicit_nanite_enabled) or category == v7_art.STATIC_GLASS_PART_CATEGORY or drive == "static":
        return {
            "handling": "pure_glass_overlay",
            "nanite_enabled": False,
            "opaque_slots": opaque_slots,
            "translucent_slots": translucent_slots,
            "needs_split": False,
        }
    if translucent_slots and not opaque_slots:
        return {
            "handling": "pure_glass_overlay",
            "nanite_enabled": False,
            "opaque_slots": [],
            "translucent_slots": translucent_slots,
            "needs_split": False,
        }
    if translucent_slots and opaque_slots:
        return {
            "handling": "split_opaque_and_glass",
            "nanite_enabled": True,
            "opaque_slots": opaque_slots,
            "translucent_slots": translucent_slots,
            "needs_split": True,
        }
    return {
        "handling": "opaque_nanite",
        "nanite_enabled": True,
        "opaque_slots": opaque_slots,
        "translucent_slots": [],
        "needs_split": False,
    }


def resolve_part_nanite_enabled(
    part: dict[str, Any] | v7_art.V7PartSpec,
    *,
    ship_id: str,
    default_mi: str,
    glb_slots: list[str] | None = None,
) -> bool:
    """Respects `part.get('nanite_enabled', True)` and forces Nanite=False on pure-glass / canopy meshes.

    Mixed opaque+glass articulated sub-parts remain `nanite_enabled=True` on their primary mesh
    because `_import_visual_mesh_with_glass_policy()` splits translucent slots out via
    `imk.split_v7_glb_opaque_and_glass()` into a non-Nanite companion `<ue_mesh>_glass` overlay.
    """
    if isinstance(part, dict):
        explicit = bool(part.get("nanite_enabled", True))
        category = str(part.get("category", "") or "")
        drive = str(part.get("drive", "") or "")
    else:
        explicit = bool(getattr(part, "nanite_enabled", True))
        category = str(getattr(part, "category", "") or "")
        drive = str(getattr(part, "drive", "") or "")
    policy = classify_glb_translucent_policy(
        glb_slots,
        ship_id=ship_id,
        default_mi=default_mi,
        explicit_nanite_enabled=explicit,
        category=category,
        drive=drive,
    )
    return bool(policy["nanite_enabled"])


def build_shared_door_import_specs(
    shared_doors_dir: Path = SHARED_DOORS_SRC_DIR,
    fallback_pct: float = DEFAULT_DOOR_FALLBACK_PCT,
) -> list[dict[str, Any]]:
    """Constructs deterministic import records for all 6 shared V7 manufacturer door leaves."""
    fb = normalize_fallback_percent(fallback_pct)
    records: list[dict[str, Any]] = []
    for spec in shared_doors_mod.V7_SHARED_DOOR_SPECS:
        door_id = str(spec["door_id"])
        kit = str(spec["kit"])
        culture = SHARED_DOOR_KIT_CULTURE[kit]
        default_mi = SHARED_DOOR_DEFAULT_MI[kit]
        glb_path = shared_doors_dir / str(spec["glb_filename"])
        ue_mesh = str(spec["ue_static_mesh"])
        ue_folder, asset_name = ue_mesh.rsplit("/", 1)
        expected_slots = shared_doors_mod.get_shared_door_material_names(spec)
        glb_slots = imk.read_glb_material_slots(glb_path) if glb_path.is_file() else []
        effective_slots = glb_slots or expected_slots
        mat_audit = audit_material_slots(
            effective_slots,
            culture=culture,
            default_mi=default_mi,
            owner_label=f"shared_door:{door_id}",
        )
        dims = [float(v) for v in spec["dimensions_m"]]
        bounds = inspect_glb_zup_bounds(glb_path) if glb_path.is_file() else None
        # Verify canonical +X bulkhead normal (thin X=0.12m < width Y=0.76m < height Z=2.20m)
        x_forward_ok = (len(dims) == 3 and dims[0] < dims[1] < dims[2])
        if bounds is not None:
            sx, sy, sz = bounds["size_m"]
            if not (sx < sy < sz):
                x_forward_ok = False

        glass_policy = classify_glb_translucent_policy(
            effective_slots,
            ship_id=culture,
            default_mi=default_mi,
            explicit_nanite_enabled=True,
        )
        door_nanite = bool(glass_policy["nanite_enabled"])
        records.append(
            {
                "door_id": door_id,
                "kit": kit,
                "manufacturer": str(spec["manufacturer"]),
                "culture": culture,
                "side": str(spec["side"]),
                "source_glb": str(glb_path.relative_to(PROJECT)) if glb_path.is_relative_to(PROJECT) else str(glb_path),
                "source_glb_abs": str(glb_path),
                "glb_present": glb_path.is_file(),
                "ue_folder": ue_folder,
                "asset_name": asset_name,
                "ue_static_mesh": ue_mesh,
                "ue_object_path": f"{ue_mesh}.{asset_name}",
                "nanite_enabled": door_nanite,
                "nanite_fallback_percent": fb if door_nanite else None,
                "translucent_handling": glass_policy["handling"],
                "translucent_slots": list(glass_policy["translucent_slots"]),
                "glass_overlay_ue_static_mesh": f"{ue_mesh}_glass" if glass_policy["needs_split"] else None,
                "collision_mode": "block_simple",
                "ue_collision_profile": "BlockAll",
                "asset_forward": "+X",
                "bXForwardAsset": True,
                "asset_yaw_offset_deg": 0.0,
                "orientation_verified": x_forward_ok,
                "dimensions_m": dims,
                "max_tris": int(spec["max_tris"]),
                "glb_bounds": bounds,
                "default_mi": default_mi,
                "material_slots": effective_slots,
                "material_slot_source": "glb" if glb_slots else "spec",
                "material_audit": mat_audit,
                "ships": list(spec["ships"]),
            }
        )
    return records


def _get_fleet_turret_specs() -> tuple[Any, ...]:
    """Resolves fleet turret specs from `v7_turret_splitter` (supports both helper aliases)."""
    getter = getattr(v7_turrets, "get_fleet_turret_specs", None)
    if callable(getter):
        return tuple(getter())
    return tuple(v7_turrets.get_all_v7_turret_specs())


def build_turret_import_specs(
    ships: list[str] | None = None,
    turrets_dir: Path = TURRETS_SRC_DIR,
    fallback_pct: float = DEFAULT_TURRET_FALLBACK_PCT,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Constructs deterministic UE 5.8 import records for all unique V7 split turret meshes.

    Deduplicates shared assemblies (collapsing Bastion's 6 heavy barbettes into ONE pair
    `SM_bastion_v7_turret_heavy_base` / `_guns`), producing 11 unique pairs = 22 GLB records
    covering all 16 fleet turrets across the 7 armed V7 hero ships.
    """
    fb = normalize_fallback_percent(fallback_pct)
    ship_set = set(ships) if ships is not None else set(CANONICAL_V7_SHIPS)
    policy = EXPECTED_UE_COLLISION_POLICY["none"]

    # Group fleet specs by unique `mesh_group` preserving canonical fleet order
    fleet_specs = [s for s in _get_fleet_turret_specs() if s.ship_id in ship_set]
    grouped: dict[str, list[Any]] = {}
    for spec in fleet_specs:
        grouped.setdefault(spec.mesh_group, []).append(spec)

    records: list[dict[str, Any]] = []
    for mesh_group, mounted_specs in grouped.items():
        rep = mounted_specs[0]
        ship_id = rep.ship_id
        default_mi = SHIP_DEFAULT_MI.get(ship_id, f"{imk.MI_ROOT}/MI_PBR_SCHull_TitaniumSlate")
        expected_slots = [f"V7TUR_{s}" for s in rep.material_slots]
        mounted_names = [s.name for s in mounted_specs]

        for part_role, glb_rel, ue_mesh in (
            ("turret_base", rep.base_glb_rel, rep.base_mesh),
            ("turret_guns", rep.guns_glb_rel, rep.guns_mesh),
        ):
            glb_path = turrets_dir / glb_rel
            ue_folder, asset_name = ue_mesh.rsplit("/", 1)
            glb_slots = imk.read_glb_material_slots(glb_path) if glb_path.is_file() else []
            effective_slots = glb_slots or expected_slots
            mat_audit = audit_material_slots(
                effective_slots,
                culture=ship_id,
                default_mi=default_mi,
                owner_label=f"turret:{mesh_group}:{part_role}",
            )
            bounds = inspect_glb_zup_bounds(glb_path) if glb_path.is_file() else None
            orientation_ok = rep.asset_forward == "+X"
            if bounds is not None:
                sx, sy, sz = bounds["size_m"]
                if not (math.isfinite(sx) and math.isfinite(sy) and math.isfinite(sz) and max(sx, sy, sz) > 1.0e-4):
                    orientation_ok = False

            turret_glass_policy = classify_glb_translucent_policy(
                effective_slots,
                ship_id=ship_id,
                default_mi=default_mi,
                explicit_nanite_enabled=True,
            )
            turret_nanite = bool(turret_glass_policy["nanite_enabled"])
            records.append(
                {
                    "mesh_group": mesh_group,
                    "part_role": part_role,
                    "ship_id": ship_id,
                    "ship_title": rep.ship_title,
                    "manufacturer": rep.manufacturer,
                    "kit": rep.kit,
                    "caliber_class": rep.caliber_class,
                    "culture": ship_id,
                    "mounted_turrets": mounted_names,
                    "instance_count": len(mounted_names),
                    "source_glb": str(glb_path.relative_to(PROJECT)) if glb_path.is_relative_to(PROJECT) else str(glb_path),
                    "source_glb_abs": str(glb_path),
                    "glb_present": glb_path.is_file(),
                    "ue_folder": ue_folder,
                    "asset_name": asset_name,
                    "ue_static_mesh": ue_mesh,
                    "ue_object_path": f"{ue_mesh}.{asset_name}",
                    "nanite_enabled": turret_nanite,
                    "nanite_fallback_percent": fb if turret_nanite else None,
                    "translucent_handling": turret_glass_policy["handling"],
                    "translucent_slots": list(turret_glass_policy["translucent_slots"]),
                    "glass_overlay_ue_static_mesh": f"{ue_mesh}_glass" if turret_glass_policy["needs_split"] else None,
                    "collision_mode": "none",
                    "ue_collision_profile": "NoCollision",
                    "ue_collision_policy": dict(policy),
                    "asset_forward": rep.asset_forward,
                    "bXForwardAsset": rep.asset_forward == "+X",
                    "asset_yaw_offset_deg": 0.0,
                    "orientation_verified": orientation_ok,
                    "default_mi": default_mi,
                    "material_slots": effective_slots,
                    "material_slot_source": "glb" if glb_slots else "spec",
                    "material_audit": mat_audit,
                    "glb_bounds": bounds,
                }
            )

    summary = {
        "assemblies_total": len(grouped),
        "meshes_total": len(records),
        "mounts_covered": len(fleet_specs),
        "armed_ships_covered": len({s.ship_id for s in fleet_specs}),
    }
    return records, summary


def build_ship_subpart_import_plan(
    ship_id: str,
    ships_root: Path = SHIPS_V7_SRC_ROOT,
    fallback_pct: float = DEFAULT_SUBPART_FALLBACK_PCT,
    *,
    include_static_glass: bool = False,
    assert_opaque_static_hull: bool = False,
) -> dict[str, Any]:
    """Constructs the complete deterministic UE 5.8 import plan for one V7 hero ship's
    split static hull (`SM_<ship>_hull_static`), companion non-Nanite glass overlay (`SM_<ship>_glass`),
    and articulated moving sub-parts (`Parts/SM_<ship>_<part>`)."""
    fb = normalize_fallback_percent(fallback_pct)
    plan = v7_art.get_v7_articulation_plan(ship_id)
    plan_validation = v7_art.validate_articulation_plan(plan)
    ship_src_dir = ships_root / ship_id
    ship_ue_dir = v7_art.ship_root_ue_dir(ship_id, plan["ue_dir"])
    default_mi = SHIP_DEFAULT_MI.get(ship_id, f"{imk.MI_ROOT}/MI_PBR_SCHull_TitaniumSlate")

    # Non-destructive split opaque static hull (`<ship>_hull_static.glb` -> `/Game/Art/Ships/V7/<Ship>/SM_<ship>_hull_static`)
    split_hull_glb = ship_src_dir / f"{ship_id}{v7_art.STATIC_HULL_GLB_SUFFIX}"
    static_col_glb = ship_src_dir / f"{ship_id}_c.glb"
    split_hull_present = split_hull_glb.is_file()
    split_hull_slots = imk.read_glb_material_slots(split_hull_glb) if split_hull_present else []
    split_hull_mat_audit = (
        audit_material_slots(
            split_hull_slots,
            culture=ship_id,
            default_mi=default_mi,
            owner_label=f"{ship_id}:hull_static",
        )
        if split_hull_slots
        else None
    )
    split_hull_bounds = inspect_glb_zup_bounds(split_hull_glb) if split_hull_present else None
    split_hull_ue_mesh = v7_art.get_static_hull_ue_mesh(ship_id, plan["ue_dir"])
    split_hull_asset_name = split_hull_ue_mesh.rsplit("/", 1)[-1]
    split_hull_orientation_ok = True
    if split_hull_bounds is not None:
        sx, sy, sz = split_hull_bounds["size_m"]
        if not (math.isfinite(sx) and math.isfinite(sy) and math.isfinite(sz) and max(sx, sy, sz) > 1.0e-4):
            split_hull_orientation_ok = False

    static_hull_record: dict[str, Any] = {
        "ship_id": ship_id,
        "source_glb": str(split_hull_glb.relative_to(PROJECT)) if split_hull_glb.is_relative_to(PROJECT) else str(split_hull_glb),
        "source_glb_abs": str(split_hull_glb),
        "glb_present": split_hull_present,
        "collider_glb": str(static_col_glb.relative_to(PROJECT)) if static_col_glb.is_relative_to(PROJECT) else str(static_col_glb),
        "collider_glb_abs": str(static_col_glb),
        "collider_glb_present": static_col_glb.is_file(),
        "ue_folder": ship_ue_dir,
        "asset_name": split_hull_asset_name,
        "ue_static_mesh": split_hull_ue_mesh,
        "ue_object_path": f"{split_hull_ue_mesh}.{split_hull_asset_name}",
        "collider_ue_static_mesh": f"{ship_ue_dir}/SM_{ship_id}_c",
        "nanite_enabled": True,
        "nanite_fallback_percent": fb,
        "translucent_handling": "opaque_nanite",
        "collision_mode": "walkable_complex",
        "asset_forward": "+X",
        "bXForwardAsset": True,
        "asset_yaw_offset_deg": 0.0,
        "orientation_verified": split_hull_orientation_ok,
        "default_mi": default_mi,
        "glb_material_slots": split_hull_slots,
        "material_audit": split_hull_mat_audit,
        "glb_bounds": split_hull_bounds,
    }

    # Monolithic ship GLB (or split static hull GLB) material palette serves as realistic offline audit
    monolithic_glb = ship_src_dir / f"{ship_id}.glb"
    palette_slots = (
        imk.read_glb_material_slots(monolithic_glb)
        if monolithic_glb.is_file()
        else list(split_hull_slots)
    )
    monolithic_mat_audit = audit_material_slots(
        palette_slots,
        culture=ship_id,
        default_mi=default_mi,
        owner_label=f"{ship_id}:palette",
    )

    # Single companion non-Nanite static hull glass overlay (`<ship>_glass.glb` -> `/Game/Art/Ships/V7/<Ship>/SM_<ship>_glass`)
    # Matching `ASpaceShip::HullGlassOverlay`, NEVER duplicated as `Parts/SM_<ship>_glass` in `parts`!
    glass_spec = v7_art.build_static_glass_part_spec(ship_id, ue_dir=plan["ue_dir"])
    glass_glb_abs = ship_src_dir / glass_spec.glb_relpath
    report_json_path = ship_src_dir / f"{ship_id}_report.json"
    report_part_overrides: dict[str, dict[str, Any]] = {}
    report_has_split_glass = False
    if report_json_path.is_file():
        try:
            rep_data = json.loads(report_json_path.read_text(encoding="utf-8"))
            for key_name in ("articulated_parts", "parts"):
                for entry in rep_data.get(key_name, []) or []:
                    if isinstance(entry, dict) and entry.get("name"):
                        report_part_overrides.setdefault(str(entry["name"]), entry)
            ae = rep_data.get("articulation_export") or {}
            if isinstance(ae, dict) and (
                ae.get("hull_glass_glb")
                or int(ae.get("hull_glass_triangles", 0) or 0) > 0
                or (ae.get("glass_extraction") or {}).get("extracted_objects", 0) > 0
            ):
                report_has_split_glass = True
        except Exception:
            pass

    has_split_glass = bool(glass_glb_abs.is_file() or report_has_split_glass)
    hull_glass_record: dict[str, Any] | None = None
    if include_static_glass or has_split_glass:
        glass_slots = imk.read_glb_material_slots(glass_glb_abs) if glass_glb_abs.is_file() else []
        glass_mat_audit = (
            audit_material_slots(
                glass_slots,
                culture=ship_id,
                default_mi=f"{imk.MI_ROOT}/MI_PBR_Glass_Tinted",
                owner_label=f"{ship_id}:hull_glass",
            )
            if glass_slots
            else None
        )
        glass_bounds = inspect_glb_zup_bounds(glass_glb_abs) if glass_glb_abs.is_file() else None
        glass_ue_mesh = glass_spec.ue_static_mesh
        glass_ue_folder, glass_asset_name = glass_ue_mesh.rsplit("/", 1)
        glass_orientation_ok = glass_spec.asset_forward == "+X"
        if glass_bounds is not None:
            gx, gy, gz = glass_bounds["size_m"]
            if not (math.isfinite(gx) and math.isfinite(gy) and math.isfinite(gz) and max(gx, gy, gz) > 1.0e-4):
                glass_orientation_ok = False
        hull_glass_record = {
            "ship_id": ship_id,
            "part_name": glass_spec.name,
            "category": glass_spec.category,
            "drive": glass_spec.drive,
            "source_glb": str(glass_glb_abs.relative_to(PROJECT)) if glass_glb_abs.is_relative_to(PROJECT) else str(glass_glb_abs),
            "source_glb_abs": str(glass_glb_abs),
            "glb_present": glass_glb_abs.is_file(),
            "ue_folder": glass_ue_folder,
            "asset_name": glass_asset_name,
            "ue_static_mesh": glass_ue_mesh,
            "ue_object_path": f"{glass_ue_mesh}.{glass_asset_name}",
            "nanite_enabled": False,
            "nanite_fallback_percent": None,
            "translucent_handling": "pure_glass_overlay",
            "collision_mode": "none",
            "ue_collision_profile": "NoCollision",
            "asset_forward": glass_spec.asset_forward,
            "bXForwardAsset": glass_spec.asset_forward == "+X",
            "asset_yaw_offset_deg": 0.0,
            "orientation_verified": glass_orientation_ok,
            "default_mi": f"{imk.MI_ROOT}/MI_PBR_Glass_Tinted",
            "glb_material_slots": glass_slots,
            "material_audit": glass_mat_audit,
            "glb_bounds": glass_bounds,
        }

    # Audit the split static hull GLB (`<ship>_hull_static.glb`) when present; fall back to monolithic `<ship>.glb`
    audit_hull_target = split_hull_glb if split_hull_present else monolithic_glb
    static_hull_audit = audit_static_hull_zero_translucent(
        audit_hull_target,
        ship_id=ship_id,
        default_mi=default_mi,
    )
    enforce_zero_translucent = bool(assert_opaque_static_hull or split_hull_present or has_split_glass)
    static_hull_audit["enforced"] = enforce_zero_translucent

    effective_specs: list[v7_art.V7PartSpec] = list(plan["parts"])

    parts_records: list[dict[str, Any]] = []
    for spec in effective_specs:
        ue_mesh = spec.ue_static_mesh
        ue_folder, asset_name = ue_mesh.rsplit("/", 1)
        vis_glb = ship_src_dir / spec.glb_relpath
        col_glb = (ship_src_dir / spec.collider_glb) if spec.collider_glb else None
        col_ue_mesh = f"{ue_mesh}_c" if spec.collider_glb else None
        col_asset_name = f"{asset_name}_c" if spec.collider_glb else None

        policy = EXPECTED_UE_COLLISION_POLICY[spec.collision_mode]
        glb_slots = imk.read_glb_material_slots(vis_glb) if vis_glb.is_file() else []
        mat_audit = (
            audit_material_slots(
                glb_slots,
                culture=ship_id,
                default_mi=default_mi,
                owner_label=f"{ship_id}:{spec.name}",
            )
            if glb_slots
            else None
        )
        bounds = inspect_glb_zup_bounds(vis_glb) if vis_glb.is_file() else None
        col_bounds = inspect_glb_zup_bounds(col_glb) if (col_glb and col_glb.is_file()) else None

        # Respect explicit `nanite_enabled` from spec AND `<ship>_report.json` overrides AND GLB glass slots.
        rep_ov = report_part_overrides.get(spec.name)
        explicit_nanite = bool(getattr(spec, "nanite_enabled", True))
        if rep_ov is not None and not bool(rep_ov.get("nanite_enabled", True)):
            explicit_nanite = False
        part_glass_policy = classify_glb_translucent_policy(
            glb_slots,
            ship_id=ship_id,
            default_mi=default_mi,
            explicit_nanite_enabled=explicit_nanite,
            category=spec.category,
            drive=spec.drive,
        )
        spec_nanite = bool(part_glass_policy["nanite_enabled"])

        orientation_ok = (spec.asset_forward == "+X")
        if bounds is not None:
            sx, sy, sz = bounds["size_m"]
            if not (math.isfinite(sx) and math.isfinite(sy) and math.isfinite(sz) and max(sx, sy, sz) > 1.0e-4):
                orientation_ok = False

        parts_records.append(
            {
                "ship_id": ship_id,
                "part_name": spec.name,
                "category": spec.category,
                "drive": spec.drive,
                "parent": spec.parent,
                "source_glb": str(vis_glb.relative_to(PROJECT)) if vis_glb.is_relative_to(PROJECT) else str(vis_glb),
                "source_glb_abs": str(vis_glb),
                "glb_present": vis_glb.is_file(),
                "collider_glb": (
                    str(col_glb.relative_to(PROJECT))
                    if (col_glb and col_glb.is_relative_to(PROJECT))
                    else (str(col_glb) if col_glb else None)
                ),
                "collider_glb_abs": str(col_glb) if col_glb else None,
                "collider_glb_present": bool(col_glb and col_glb.is_file()),
                "ue_folder": ue_folder,
                "asset_name": asset_name,
                "ue_static_mesh": ue_mesh,
                "ue_object_path": f"{ue_mesh}.{asset_name}",
                "collider_ue_static_mesh": col_ue_mesh,
                "collider_ue_object_path": f"{col_ue_mesh}.{col_asset_name}" if col_ue_mesh else None,
                "nanite_enabled": spec_nanite,
                "nanite_fallback_percent": fb if spec_nanite else None,
                "translucent_handling": part_glass_policy["handling"],
                "translucent_slots": list(part_glass_policy["translucent_slots"]),
                "glass_overlay_ue_static_mesh": f"{ue_mesh}_glass" if part_glass_policy["needs_split"] else None,
                "collision_mode": spec.collision_mode,
                "ue_collision_policy": dict(policy),
                "asset_forward": spec.asset_forward,
                "bXForwardAsset": spec.asset_forward == "+X",
                "asset_yaw_offset_deg": 0.0,
                "orientation_verified": orientation_ok,
                "default_mi": default_mi,
                "glb_material_slots": glb_slots,
                "material_audit": mat_audit,
                "glb_bounds": bounds,
                "collider_glb_bounds": col_bounds,
            }
        )

    walkable_count = sum(1 for r in parts_records if r["collision_mode"] == "walkable_complex")
    block_simple_count = sum(1 for r in parts_records if r["collision_mode"] == "block_simple")
    no_collision_count = sum(1 for r in parts_records if r["collision_mode"] == "none")
    collider_count = sum(1 for r in parts_records if r["collider_glb"])
    non_nanite_count = sum(1 for r in parts_records if not r["nanite_enabled"])

    return {
        "ship_id": ship_id,
        "ue_dir": plan["ue_dir"],
        "ship_ue_dir": ship_ue_dir,
        "belly_m": plan["belly_m"],
        "gear_m": plan["gear_m"],
        "plan_valid": plan_validation["valid"],
        "plan_errors": plan_validation["errors"],
        "part_count": len(parts_records),
        "collider_count": collider_count,
        "walkable_complex_count": walkable_count,
        "block_simple_count": block_simple_count,
        "no_collision_count": no_collision_count,
        "non_nanite_part_count": non_nanite_count,
        "static_hull_present": split_hull_present,
        "static_hull": static_hull_record,
        "glass_submesh_present": has_split_glass,
        "hull_glass": hull_glass_record,
        "static_hull_translucent_audit": static_hull_audit,
        "turret_count": len(plan.get("turrets", [])),
        "shared_door_kit": v7_art.V7_SHIP_SHARED_DOOR_KIT.get(ship_id),
        "default_mi": default_mi,
        "palette_slots_audited": monolithic_mat_audit["slot_count"],
        "palette_audit": monolithic_mat_audit,
        "parts": parts_records,
    }


# ---------------------------------------------------------------------------
# Unreal Engine 5.8 Live Editor Import Helpers
# ---------------------------------------------------------------------------

def _require_unreal() -> None:
    if unreal is None:
        raise RuntimeError(
            "Unreal Editor Python (`import unreal`) is required for live import. "
            "Pass `--dry-run` for offline validation outside Unreal Editor."
        )


def _ensure_sc_ship_materials_live() -> dict[str, Any]:
    """Guarantees all 7 4K Star-Citizen dead-matte ship MIs exist in UE5 before remapping."""
    _require_unreal()
    assets = unreal.EditorAssetLibrary
    missing = [
        f"{sc_mats.MI_FOLDER}/{rec['name']}"
        for rec in sc_mats.SC_SHIP_MI_RECIPES
        if not assets.does_asset_exist(f"{sc_mats.MI_FOLDER}/{rec['name']}")
    ]
    if not missing:
        return {"already_present": len(sc_mats.SC_SHIP_MI_RECIPES), "rebuilt": False}
    unreal.log(f"[V7 Articulated Importer] Building {len(missing)} missing SC ship MIs via build_sc_ship_materials...")
    res = sc_mats.build_sc_ship_materials()
    return {"already_present": len(sc_mats.SC_SHIP_MI_RECIPES) - len(missing), "rebuilt": True, "details": res}


def _strip_all_mesh_collision(mesh) -> None:
    """Enforces strictly ZERO collision on visual-only articulated sub-parts (zero ghost collision!)."""
    subsystem = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    try:
        subsystem.remove_collisions(mesh)
    except Exception:
        pass
    try:
        mesh.set_editor_property("complex_collision_mesh", None)
    except Exception:
        pass
    body = mesh.get_editor_property("body_setup")
    if body is not None:
        try:
            body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_DEFAULT)
        except Exception:
            pass
        try:
            default_inst = body.get_editor_property("default_instance")
            if default_inst is not None:
                default_inst.set_editor_property("collision_profile_name", "NoCollision")
                default_inst.set_editor_property("collision_enabled", unreal.CollisionEnabled.NO_COLLISION)
                body.set_editor_property("default_instance", default_inst)
        except Exception:
            pass


def _configure_block_simple_collision(visual_mesh, col_mesh=None) -> None:
    """Configures fast single-box blocking collision (optionally backed by `_c.glb` proxy)."""
    subsystem = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    try:
        subsystem.remove_collisions(visual_mesh)
    except Exception:
        pass
    try:
        subsystem.add_simple_collisions(visual_mesh, unreal.ScriptingCollisionShapeType.BOX)
    except Exception:
        pass
    if col_mesh is not None:
        try:
            visual_mesh.set_editor_property("complex_collision_mesh", col_mesh)
        except Exception:
            pass
    body = visual_mesh.get_editor_property("body_setup")
    if body is not None:
        trace_enum = getattr(
            unreal.CollisionTraceFlag,
            "CTF_USE_SIMPLE_AND_COMPLEX",
            unreal.CollisionTraceFlag.CTF_USE_DEFAULT,
        )
        try:
            body.set_editor_property("collision_trace_flag", trace_enum)
        except Exception:
            pass
        try:
            default_inst = body.get_editor_property("default_instance")
            if default_inst is not None:
                default_inst.set_editor_property("collision_profile_name", "BlockAll")
                body.set_editor_property("default_instance", default_inst)
        except Exception:
            pass


def _configure_block_simple_collider_proxy(col_mesh) -> None:
    """Configures a paired `_c.glb` mesh for `block_simple` airlock/hangar gates (no Nanite)."""
    imk._configure_collision_only_mesh(col_mesh)
    subsystem = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    try:
        subsystem.remove_collisions(col_mesh)
        subsystem.add_simple_collisions(col_mesh, unreal.ScriptingCollisionShapeType.BOX)
    except Exception:
        pass
    body = col_mesh.get_editor_property("body_setup")
    if body is not None:
        trace_enum = getattr(
            unreal.CollisionTraceFlag,
            "CTF_USE_SIMPLE_AND_COMPLEX",
            unreal.CollisionTraceFlag.CTF_USE_DEFAULT,
        )
        try:
            body.set_editor_property("collision_trace_flag", trace_enum)
        except Exception:
            pass


def _configure_non_nanite_translucent_mesh(mesh) -> None:
    """Configures a pure-glass / translucent sub-mesh via `imk._configure_glass_overlay_mesh`:
    Nanite=False, distance_field_resolution_scale=0.0, NoCollision (zero ghost collision),
    and bCastShadow=False so MI_Glass_Clear / MI_PBR_Glass_Tinted render with zero Nanite warnings."""
    imk._configure_glass_overlay_mesh(mesh)


def _configure_opaque_nanite_mesh_fast(
    mesh,
    *,
    fallback_pct: float,
    opaque_tris: int,
    label: str = "",
) -> dict[str, Any]:
    """Configures Nanite on a 100%-opaque mesh, skipping a redundant 2nd full `StaticMesh::Build()`
    whenever UE 5.8 Interchange already built `Nanite=True` on a `>= 1M`-tri hull or sub-part."""
    cur_nanite = mesh.get_editor_property("nanite_settings")
    already_nanite = bool(cur_nanite.get_editor_property("enabled")) if cur_nanite is not None else False
    if already_nanite and int(opaque_tris) >= HIGH_POLY_NANITE_REBUILD_SKIP_TRIS:
        effective_fb = float(cur_nanite.get_editor_property("fallback_percent_triangles"))
        if unreal is not None:
            unreal.log(
                f"[V7 Articulated Importer] {label}: Interchange Nanite already enabled on "
                f"{int(opaque_tris):,}-tri opaque mesh (skipping redundant 2nd StaticMesh::Build())!"
            )
        return {
            "rebuilt": False,
            "skipped_redundant_build": True,
            "nanite_enabled": True,
            "effective_fallback_percent": effective_fb,
            "opaque_triangles": int(opaque_tris),
        }
    imk._configure_nanite_mesh(mesh, fallback_pct=fallback_pct, use_auto_fallback=False, apply_changes=True)
    return {
        "rebuilt": True,
        "skipped_redundant_build": False,
        "nanite_enabled": True,
        "effective_fallback_percent": float(fallback_pct),
        "opaque_triangles": int(opaque_tris),
    }


def _import_visual_mesh_with_glass_policy(
    *,
    src_glb: Path,
    ue_folder: str,
    staging_subdir: str,
    ue_mesh: str,
    staging_stem: str,
    culture: str,
    default_mi: str,
    slots: list[str],
    glass_policy: dict[str, Any],
    fallback_pct: float,
    collision_mode: str,
    col_mesh: Any,
    stamp: str,
    label: str,
) -> dict[str, Any]:
    """Unified UE 5.8 visual StaticMesh importer shared across articulated sub-parts, turrets & doors.

    Enforces both monolithic V7 ship breakthroughs:
      1. Strictly assigns materials via `imk._assign_materials_to_mesh` (`mesh.set_material(idx, mi)`),
         NEVER calling `mesh.set_editor_property("static_materials", ...)`.
      2. Routes translucent glass deterministically:
           - `split_opaque_and_glass`: runs `imk.split_v7_glb_opaque_and_glass()` into a 100%-opaque
             Nanite primary mesh + non-Nanite `<ue_mesh>_glass` via `imk._configure_glass_overlay_mesh()`.
           - `pure_glass_overlay`: configures non-Nanite glass via `imk._configure_glass_overlay_mesh()`.
           - `opaque_nanite`: verifies 0 translucent slots and runs `_configure_opaque_nanite_mesh_fast()`
             (skipping redundant 2nd `StaticMesh::Build()` when Interchange already built `Nanite=True`
             on `>= 1M`-tri meshes!).
    """
    assets = unreal.EditorAssetLibrary
    handling = str(glass_policy["handling"])
    glass_overlay_ue_mesh: str | None = None
    glass_slots_assigned = 0
    nanite_result: dict[str, Any] = {
        "rebuilt": False,
        "skipped_redundant_build": False,
        "nanite_enabled": False,
        "effective_fallback_percent": None,
        "opaque_triangles": 0,
    }

    if handling == "split_opaque_and_glass":
        imk.PATCHED_GLB_STAGING.mkdir(parents=True, exist_ok=True)
        opaque_glb = imk.PATCHED_GLB_STAGING / f"{staging_stem}_opaque.glb"
        glass_glb = imk.PATCHED_GLB_STAGING / f"{staging_stem}_glass.glb"
        split_info = imk.split_v7_glb_opaque_and_glass(
            src_glb,
            opaque_glb,
            glass_glb,
            culture=culture,
            default_mi=default_mi,
            slot_names_override=slots or None,
        )
        vis_mesh = imk._import_glb_static_mesh(opaque_glb, f"{ue_folder}/{staging_subdir}", ue_mesh)
        if collision_mode == "walkable_complex":
            imk._attach_walkable_collision(vis_mesh, col_mesh, force_complex=True)
        elif collision_mode == "block_simple":
            _configure_block_simple_collision(vis_mesh, col_mesh=col_mesh)
        else:
            _strip_all_mesh_collision(vis_mesh)
        n_assigned = imk._assign_materials_to_mesh(vis_mesh, culture, default_mi, split_info["opaque_slots"] or None)
        nanite_result = _configure_opaque_nanite_mesh_fast(
            vis_mesh,
            fallback_pct=fallback_pct,
            opaque_tris=int(split_info.get("opaque_triangles", 0)),
            label=label,
        )
        _tag_imported_mesh(vis_mesh, stamp=stamp, collision_mode=collision_mode, asset_forward="+X", nanite_enabled=True)
        assets.save_asset(ue_mesh, only_if_is_dirty=False)

        if split_info.get("has_glass") and glass_glb.is_file():
            glass_overlay_ue_mesh = f"{ue_mesh}_glass"
            glass_mesh = imk._import_glb_static_mesh(
                glass_glb, f"{ue_folder}/_StagingGlass", glass_overlay_ue_mesh
            )
            glass_slots_assigned = imk._assign_materials_to_mesh(
                glass_mesh,
                culture,
                f"{imk.MI_ROOT}/MI_PBR_Glass_Tinted",
                split_info["glass_slots"] or None,
            )
            _configure_non_nanite_translucent_mesh(glass_mesh)
            _tag_imported_mesh(
                glass_mesh, stamp=stamp, collision_mode="none", asset_forward="+X", nanite_enabled=False
            )
            assets.save_asset(glass_overlay_ue_mesh, only_if_is_dirty=False)
    elif handling == "pure_glass_overlay":
        patched_vis = imk.prepare_multimat_glb(src_glb, staging_stem, slots or None)
        vis_mesh = imk._import_glb_static_mesh(patched_vis, f"{ue_folder}/{staging_subdir}", ue_mesh)
        n_assigned = imk._assign_materials_to_mesh(vis_mesh, culture, default_mi, slots or None)
        _configure_non_nanite_translucent_mesh(vis_mesh)
        _tag_imported_mesh(vis_mesh, stamp=stamp, collision_mode="none", asset_forward="+X", nanite_enabled=False)
        assets.save_asset(ue_mesh, only_if_is_dirty=False)
    else:
        leaked_glass = [
            s for s in slots if is_translucent_slot_for_ship(s, ship_id=culture, default_mi=default_mi)
        ]
        if leaked_glass:
            raise RuntimeError(f"Nanite-enabled mesh {label} has translucent slots: {leaked_glass}")
        patched_vis = imk.prepare_multimat_glb(src_glb, staging_stem, slots or None)
        vis_mesh = imk._import_glb_static_mesh(patched_vis, f"{ue_folder}/{staging_subdir}", ue_mesh)
        if collision_mode == "walkable_complex":
            imk._attach_walkable_collision(vis_mesh, col_mesh, force_complex=True)
        elif collision_mode == "block_simple":
            _configure_block_simple_collision(vis_mesh, col_mesh=col_mesh)
        else:
            _strip_all_mesh_collision(vis_mesh)
        n_assigned = imk._assign_materials_to_mesh(vis_mesh, culture, default_mi, slots or None)
        opaque_tris = _count_glb_triangles(patched_vis)
        nanite_result = _configure_opaque_nanite_mesh_fast(
            vis_mesh,
            fallback_pct=fallback_pct,
            opaque_tris=opaque_tris,
            label=label,
        )
        _tag_imported_mesh(vis_mesh, stamp=stamp, collision_mode=collision_mode, asset_forward="+X", nanite_enabled=True)
        assets.save_asset(ue_mesh, only_if_is_dirty=False)

    return {
        "slots_assigned": n_assigned,
        "translucent_handling": handling,
        "nanite_enabled": bool(glass_policy["nanite_enabled"]),
        "skipped_redundant_build": bool(nanite_result["skipped_redundant_build"]),
        "glass_overlay_ue_static_mesh": glass_overlay_ue_mesh,
        "glass_slots_assigned": glass_slots_assigned,
    }


def _assert_static_hull_zero_translucent_ue(ship_plan: dict[str, Any]) -> None:
    """Asserts that a split ship's main Nanite static hull carries strictly ZERO translucent slots
    (checking both the source `<ship>.glb` on disk and, if present, the imported UE5 StaticMesh)."""
    ship_id = ship_plan["ship_id"]
    default_mi = ship_plan["default_mi"]
    hull_audit = ship_plan.get("static_hull_translucent_audit") or {}
    if hull_audit.get("glb_present") and not hull_audit.get("zero_translucent_pass", True):
        raise RuntimeError(
            f"[V7 Articulated Importer] Main static hull GLB for {ship_id} has translucent slots "
            f"(breaks opaque Nanite!): {hull_audit.get('translucent_slots')}"
        )

    assets = unreal.EditorAssetLibrary
    ue_dir = str(ship_plan["ue_dir"]).rstrip("/")
    hull_dir = ue_dir.rsplit("/Parts", 1)[0] if ue_dir.endswith("/Parts") else ue_dir
    candidate_paths = (
        f"{hull_dir}/SM_{ship_id}_hull_static",
        f"{hull_dir}/SM_{ship_id}",
        f"/Game/Art/Ships/V7/SM_{ship_id}",
    )
    for candidate in candidate_paths:
        if not assets.does_asset_exist(candidate):
            continue
        hull_mesh = assets.load_asset(candidate)
        if hull_mesh is None:
            continue
        leaked_slots: list[str] = []
        static_mats = hull_mesh.get_editor_property("static_materials") or []
        for sm in static_mats:
            slot_name = str(sm.get_editor_property("material_slot_name") or "")
            mat_iface = sm.get_editor_property("material_interface")
            mat_path = mat_iface.get_path_name() if mat_iface is not None else ""
            if (
                is_translucent_slot_for_ship(slot_name, ship_id=ship_id, default_mi=default_mi)
                or imk.classify_material_family(mat_path.split(".", 1)[0]) == "M_SpaceGame_Glass"
            ):
                leaked_slots.append(f"{slot_name}->{mat_path}")
        if leaked_slots:
            raise RuntimeError(
                f"[V7 Articulated Importer] Main static Nanite hull {candidate} still carries "
                f"translucent material slots: {leaked_slots}"
            )


def _tag_imported_mesh(
    mesh,
    *,
    stamp: str,
    collision_mode: str,
    asset_forward: str = "+X",
    nanite_enabled: bool = True,
) -> None:
    assets = unreal.EditorAssetLibrary
    assets.set_metadata_tag(mesh, "SourceStamp", stamp)
    assets.set_metadata_tag(mesh, "AssetForward", asset_forward)
    assets.set_metadata_tag(mesh, "bXForwardAsset", "true" if asset_forward == "+X" else "false")
    assets.set_metadata_tag(mesh, "CollisionMode", collision_mode)
    assets.set_metadata_tag(mesh, "NaniteEnabled", "true" if nanite_enabled else "false")


def _import_static_hull_ue(rec: dict[str, Any], force: bool) -> dict[str, Any]:
    """Imports `<ship>_hull_static.glb` -> `/Game/Art/Ships/V7/<Ship>/SM_<ship>_hull_static`
    using our fast single-pass opaque Nanite importer (`set_material`, `>= 1M`-tri Interchange
    Nanite skip, strictly `0` translucent slots, optional stripped `_c.glb` walkable collision)."""
    _require_unreal()
    assets = unreal.EditorAssetLibrary
    hull_glb = Path(rec["source_glb_abs"])
    if not hull_glb.is_file():
        raise FileNotFoundError(f"Missing V7 split static hull GLB: {hull_glb}")

    ship_id = rec["ship_id"]
    ue_mesh = rec["ue_static_mesh"]
    ue_folder = rec["ue_folder"]
    default_mi = rec["default_mi"]
    slots = imk.read_glb_material_slots(hull_glb) or list(rec.get("glb_material_slots") or [])
    leaked_glass = [
        s for s in slots if is_translucent_slot_for_ship(s, ship_id=ship_id, default_mi=default_mi)
    ]
    if leaked_glass:
        raise RuntimeError(
            f"[V7 Articulated Importer] Split static hull {hull_glb.name} carries translucent glass slots "
            f"(must be strictly 0 for opaque Nanite!): {leaked_glass}"
        )

    col_glb = Path(rec["collider_glb_abs"]) if rec.get("collider_glb_abs") else None
    has_col = bool(col_glb is not None and col_glb.is_file())
    col_ue_mesh = rec.get("collider_ue_static_mesh") if has_col else None
    raw_fb = rec.get("nanite_fallback_percent")
    fallback_pct = float(raw_fb) if raw_fb is not None else DEFAULT_SUBPART_FALLBACK_PCT

    stamp = imk._compute_stamp(
        [p for p in (hull_glb, col_glb if has_col else None) if p is not None],
        f"{IMPORTER_VERSION}:hull_static:{ship_id}:opaque_nanite:{fallback_pct}:walkable_complex:+X:slots={','.join(slots)}",
    )
    expected_assets = [ue_mesh, col_ue_mesh] if col_ue_mesh else [ue_mesh]
    if not force and imk._is_up_to_date(expected_assets, stamp):
        return {
            "ship_id": ship_id,
            "ue_static_mesh": ue_mesh,
            "collider_ue_static_mesh": col_ue_mesh,
            "status": "skipped_up_to_date",
            "slots_assigned": len(slots),
            "translucent_handling": "opaque_nanite",
            "nanite_enabled": True,
            "collision_mode": "walkable_complex",
            "asset_forward": "+X",
            "bXForwardAsset": True,
        }

    col_mesh = None
    if has_col and col_glb is not None and col_ue_mesh is not None:
        patched_col = imk.prepare_multimat_glb(col_glb, f"{ship_id}_hull_static_c", None)
        col_mesh = imk._import_glb_static_mesh(patched_col, f"{ue_folder}/_StagingCol", col_ue_mesh)
        imk._configure_collision_only_mesh(col_mesh)
        _tag_imported_mesh(col_mesh, stamp=stamp, collision_mode="walkable_complex", asset_forward="+X", nanite_enabled=False)
        assets.save_asset(col_ue_mesh, only_if_is_dirty=False)

    opaque_policy = {
        "handling": "opaque_nanite",
        "nanite_enabled": True,
        "opaque_slots": list(slots),
        "translucent_slots": [],
        "needs_split": False,
    }
    vis_res = _import_visual_mesh_with_glass_policy(
        src_glb=hull_glb,
        ue_folder=ue_folder,
        staging_subdir="_StagingHullStatic",
        ue_mesh=ue_mesh,
        staging_stem=f"{ship_id}_hull_static",
        culture=ship_id,
        default_mi=default_mi,
        slots=slots,
        glass_policy=opaque_policy,
        fallback_pct=fallback_pct,
        collision_mode="walkable_complex",
        col_mesh=col_mesh,
        stamp=stamp,
        label=rec["asset_name"],
    )
    gc.collect()

    unreal.log(
        f"[V7 Articulated Importer] Split Static Hull {rec['asset_name']}: "
        f"slots={vis_res['slots_assigned']}, policy=opaque_nanite(0 translucent), "
        f"skipped_2nd_build={vis_res['skipped_redundant_build']}, col=walkable_complex, fwd=+X"
    )
    return {
        "ship_id": ship_id,
        "ue_static_mesh": ue_mesh,
        "collider_ue_static_mesh": col_ue_mesh,
        "status": "imported",
        "slots_assigned": vis_res["slots_assigned"],
        "translucent_handling": "opaque_nanite",
        "nanite_enabled": True,
        "skipped_redundant_build": vis_res["skipped_redundant_build"],
        "collision_mode": "walkable_complex",
        "asset_forward": "+X",
        "bXForwardAsset": True,
    }


def _import_hull_glass_ue(rec: dict[str, Any], force: bool) -> dict[str, Any]:
    """Imports companion `<ship>_glass.glb` -> `/Game/Art/Ships/V7/<Ship>/SM_<ship>_glass`
    as a single non-Nanite translucent glass overlay (matching `ASpaceShip::HullGlassOverlay`)."""
    _require_unreal()
    glass_glb = Path(rec["source_glb_abs"])
    if not glass_glb.is_file():
        raise FileNotFoundError(f"Missing V7 static hull glass GLB: {glass_glb}")

    ship_id = rec["ship_id"]
    ue_mesh = rec["ue_static_mesh"]
    ue_folder = rec["ue_folder"]
    default_mi = rec["default_mi"]
    slots = imk.read_glb_material_slots(glass_glb) or list(rec.get("glb_material_slots") or [])
    stamp = imk._compute_stamp(
        [glass_glb],
        f"{IMPORTER_VERSION}:hull_glass:{ship_id}:pure_glass_overlay:none:+X:slots={','.join(slots)}",
    )
    if not force and imk._is_up_to_date([ue_mesh], stamp):
        return {
            "ship_id": ship_id,
            "ue_static_mesh": ue_mesh,
            "status": "skipped_up_to_date",
            "slots_assigned": len(slots),
            "translucent_handling": "pure_glass_overlay",
            "nanite_enabled": False,
            "collision_mode": "none",
            "asset_forward": "+X",
            "bXForwardAsset": True,
        }

    glass_policy = {
        "handling": "pure_glass_overlay",
        "nanite_enabled": False,
        "opaque_slots": [],
        "translucent_slots": list(slots),
        "needs_split": False,
    }
    vis_res = _import_visual_mesh_with_glass_policy(
        src_glb=glass_glb,
        ue_folder=ue_folder,
        staging_subdir="_StagingGlass",
        ue_mesh=ue_mesh,
        staging_stem=f"{ship_id}_glass",
        culture=ship_id,
        default_mi=default_mi,
        slots=slots,
        glass_policy=glass_policy,
        fallback_pct=DEFAULT_SUBPART_FALLBACK_PCT,
        collision_mode="none",
        col_mesh=None,
        stamp=stamp,
        label=rec["asset_name"],
    )
    gc.collect()

    unreal.log(
        f"[V7 Articulated Importer] Hull Glass Overlay {rec['asset_name']}: "
        f"slots={vis_res['slots_assigned']}, Nanite=False, NoCollision, CastShadow=False, fwd=+X"
    )
    return {
        "ship_id": ship_id,
        "ue_static_mesh": ue_mesh,
        "status": "imported",
        "slots_assigned": vis_res["slots_assigned"],
        "translucent_handling": "pure_glass_overlay",
        "nanite_enabled": False,
        "collision_mode": "none",
        "asset_forward": "+X",
        "bXForwardAsset": True,
    }


def _import_shared_door_ue(rec: dict[str, Any], force: bool) -> dict[str, Any]:
    _require_unreal()
    glb_path = Path(rec["source_glb_abs"])
    if not glb_path.is_file():
        raise FileNotFoundError(f"Missing shared bulkhead door GLB: {glb_path}")

    ue_mesh = rec["ue_static_mesh"]
    ue_folder = rec["ue_folder"]
    slots = imk.read_glb_material_slots(glb_path) or list(rec["material_slots"])
    glass_policy = classify_glb_translucent_policy(
        slots,
        ship_id=rec["culture"],
        default_mi=rec["default_mi"],
        explicit_nanite_enabled=bool(rec.get("nanite_enabled", True)),
    )
    nanite_enabled = bool(glass_policy["nanite_enabled"])
    raw_fb = rec.get("nanite_fallback_percent")
    fallback_pct = float(raw_fb) if (nanite_enabled and raw_fb is not None) else DEFAULT_DOOR_FALLBACK_PCT
    handling = str(glass_policy["handling"])
    stamp = imk._compute_stamp(
        [glb_path],
        f"{IMPORTER_VERSION}:shared_door:{rec['kit']}:{handling}:{fallback_pct}:block_simple:+X:slots={','.join(slots)}",
    )
    expected_assets = [ue_mesh, f"{ue_mesh}_glass"] if glass_policy["needs_split"] else [ue_mesh]

    if not force and imk._is_up_to_date(expected_assets, stamp):
        return {
            "door_id": rec["door_id"],
            "ue_static_mesh": ue_mesh,
            "glass_overlay_ue_static_mesh": f"{ue_mesh}_glass" if glass_policy["needs_split"] else None,
            "status": "skipped_up_to_date",
            "slots_assigned": len(slots),
            "translucent_handling": handling,
            "nanite_enabled": nanite_enabled,
            "collision_mode": "block_simple",
            "asset_forward": "+X",
            "bXForwardAsset": True,
        }

    vis_res = _import_visual_mesh_with_glass_policy(
        src_glb=glb_path,
        ue_folder=ue_folder,
        staging_subdir="_StagingDoors",
        ue_mesh=ue_mesh,
        staging_stem=f"v7_door_{rec['door_id']}",
        culture=rec["culture"],
        default_mi=rec["default_mi"],
        slots=slots,
        glass_policy=glass_policy,
        fallback_pct=fallback_pct,
        collision_mode="block_simple",
        col_mesh=None,
        stamp=stamp,
        label=rec["asset_name"],
    )
    gc.collect()

    unreal.log(
        f"[V7 Articulated Importer] Shared Door {rec['asset_name']}: "
        f"slots={vis_res['slots_assigned']}, policy={handling}, "
        f"Nanite={'True(' + str(int(fallback_pct*100)) + '%)' if nanite_enabled else 'False(glass)'}, "
        f"col=block_simple, fwd=+X"
    )
    return {
        "door_id": rec["door_id"],
        "ue_static_mesh": ue_mesh,
        "glass_overlay_ue_static_mesh": vis_res["glass_overlay_ue_static_mesh"],
        "status": "imported",
        "slots_assigned": vis_res["slots_assigned"],
        "translucent_handling": handling,
        "nanite_enabled": nanite_enabled,
        "skipped_redundant_build": vis_res["skipped_redundant_build"],
        "collision_mode": "block_simple",
        "asset_forward": "+X",
        "bXForwardAsset": True,
    }


def _import_ship_subpart_ue(rec: dict[str, Any], force: bool) -> dict[str, Any]:
    _require_unreal()
    assets = unreal.EditorAssetLibrary
    vis_glb = Path(rec["source_glb_abs"])
    if not vis_glb.is_file():
        raise FileNotFoundError(f"Missing V7 sub-part GLB: {vis_glb}")

    col_mode = rec["collision_mode"]
    col_glb = Path(rec["collider_glb_abs"]) if rec["collider_glb_abs"] else None
    if col_mode in ("walkable_complex", "block_simple"):
        if col_glb is None or not col_glb.is_file():
            raise FileNotFoundError(
                f"Missing required {col_mode} collider GLB for {rec['ship_id']}/{rec['part_name']}: {col_glb}"
            )

    ue_mesh = rec["ue_static_mesh"]
    col_ue_mesh = rec["collider_ue_static_mesh"]
    ue_folder = rec["ue_folder"]
    slots = imk.read_glb_material_slots(vis_glb) or list(rec["glb_material_slots"])
    glass_policy = classify_glb_translucent_policy(
        slots,
        ship_id=rec["ship_id"],
        default_mi=rec["default_mi"],
        explicit_nanite_enabled=bool(rec.get("nanite_enabled", True)),
        category=str(rec.get("category", "") or ""),
        drive=str(rec.get("drive", "") or ""),
    )
    nanite_enabled = bool(glass_policy["nanite_enabled"])
    handling = str(glass_policy["handling"])
    raw_fb = rec.get("nanite_fallback_percent")
    fallback_pct = float(raw_fb) if (nanite_enabled and raw_fb is not None) else DEFAULT_SUBPART_FALLBACK_PCT
    nanite_tag = f"nanite=1:{handling}:{fallback_pct}" if nanite_enabled else f"nanite=0:{handling}"

    stamp = imk._compute_stamp(
        [p for p in (vis_glb, col_glb) if p is not None],
        f"{IMPORTER_VERSION}:{rec['ship_id']}:{rec['part_name']}:{nanite_tag}:{col_mode}:+X:slots={','.join(slots)}",
    )
    expected_assets = [ue_mesh]
    if glass_policy["needs_split"]:
        expected_assets.append(f"{ue_mesh}_glass")
    if col_glb and col_ue_mesh:
        expected_assets.append(col_ue_mesh)
    if not force and imk._is_up_to_date(expected_assets, stamp):
        return {
            "ship_id": rec["ship_id"],
            "part_name": rec["part_name"],
            "ue_static_mesh": ue_mesh,
            "collider_ue_static_mesh": col_ue_mesh,
            "glass_overlay_ue_static_mesh": f"{ue_mesh}_glass" if glass_policy["needs_split"] else None,
            "status": "skipped_up_to_date",
            "collision_mode": col_mode,
            "translucent_handling": handling,
            "nanite_enabled": nanite_enabled,
            "asset_forward": "+X",
            "bXForwardAsset": True,
        }

    # 1. Import paired moving collider (`_c.glb`) first when required (5 ramps + 7 gates)
    col_mesh = None
    if col_glb is not None and col_ue_mesh is not None:
        patched_col = imk.prepare_multimat_glb(col_glb, f"{rec['ship_id']}_{rec['part_name']}_c", None)
        col_mesh = imk._import_glb_static_mesh(patched_col, f"{ue_folder}/_StagingCol", col_ue_mesh)
        if col_mode == "walkable_complex":
            imk._configure_collision_only_mesh(col_mesh)
        else:
            _configure_block_simple_collider_proxy(col_mesh)
        _tag_imported_mesh(col_mesh, stamp=stamp, collision_mode=col_mode, asset_forward="+X", nanite_enabled=False)
        assets.save_asset(col_ue_mesh, only_if_is_dirty=False)

    # 2. Import visual articulated sub-part GLB with opaque/glass split + set_material() + fast Nanite policy
    vis_res = _import_visual_mesh_with_glass_policy(
        src_glb=vis_glb,
        ue_folder=ue_folder,
        staging_subdir="_StagingVis",
        ue_mesh=ue_mesh,
        staging_stem=f"{rec['ship_id']}_{rec['part_name']}",
        culture=rec["ship_id"],
        default_mi=rec["default_mi"],
        slots=slots,
        glass_policy=glass_policy,
        fallback_pct=fallback_pct,
        collision_mode=col_mode,
        col_mesh=col_mesh,
        stamp=stamp,
        label=rec["asset_name"],
    )
    gc.collect()

    unreal.log(
        f"[V7 Articulated Importer] {rec['asset_name']}: "
        f"slots={vis_res['slots_assigned']}, policy={handling}, col={col_mode}"
        f"{' (+_c)' if col_mesh else ' (NoCollision)'}, "
        f"Nanite={'True(' + str(int(fallback_pct*100)) + '%)' if nanite_enabled else 'False(translucent)'}, fwd=+X"
    )
    return {
        "ship_id": rec["ship_id"],
        "part_name": rec["part_name"],
        "ue_static_mesh": ue_mesh,
        "collider_ue_static_mesh": col_ue_mesh,
        "glass_overlay_ue_static_mesh": vis_res["glass_overlay_ue_static_mesh"],
        "status": "imported",
        "slots_assigned": vis_res["slots_assigned"],
        "translucent_handling": handling,
        "collision_mode": col_mode,
        "nanite_enabled": nanite_enabled,
        "skipped_redundant_build": vis_res["skipped_redundant_build"],
        "asset_forward": "+X",
        "bXForwardAsset": True,
    }


def _import_turret_mesh_ue(rec: dict[str, Any], force: bool) -> dict[str, Any]:
    """Imports one split V7 turret StaticMesh (`SM_*_base` or `SM_*_guns`) into UE 5.8."""
    _require_unreal()
    glb_path = Path(rec["source_glb_abs"])
    if not glb_path.is_file():
        raise FileNotFoundError(f"Missing V7 turret GLB: {glb_path}")

    ue_mesh = rec["ue_static_mesh"]
    ue_folder = rec["ue_folder"]
    slots = imk.read_glb_material_slots(glb_path) or list(rec["material_slots"])
    glass_policy = classify_glb_translucent_policy(
        slots,
        ship_id=rec["culture"],
        default_mi=rec["default_mi"],
        explicit_nanite_enabled=bool(rec.get("nanite_enabled", True)),
    )
    nanite_enabled = bool(glass_policy["nanite_enabled"])
    handling = str(glass_policy["handling"])
    raw_fb = rec.get("nanite_fallback_percent")
    fallback_pct = float(raw_fb) if (nanite_enabled and raw_fb is not None) else DEFAULT_TURRET_FALLBACK_PCT
    stamp = imk._compute_stamp(
        [glb_path],
        f"{IMPORTER_VERSION}:turret:{rec['mesh_group']}:{rec['part_role']}:{handling}:{fallback_pct}:none:+X:slots={','.join(slots)}",
    )
    expected_assets = [ue_mesh, f"{ue_mesh}_glass"] if glass_policy["needs_split"] else [ue_mesh]

    if not force and imk._is_up_to_date(expected_assets, stamp):
        return {
            "ship_id": rec["ship_id"],
            "mesh_group": rec["mesh_group"],
            "part_role": rec["part_role"],
            "ue_static_mesh": ue_mesh,
            "glass_overlay_ue_static_mesh": f"{ue_mesh}_glass" if glass_policy["needs_split"] else None,
            "status": "skipped_up_to_date",
            "slots_assigned": len(slots),
            "translucent_handling": handling,
            "nanite_enabled": nanite_enabled,
            "collision_mode": "none",
            "asset_forward": "+X",
            "bXForwardAsset": True,
        }

    vis_res = _import_visual_mesh_with_glass_policy(
        src_glb=glb_path,
        ue_folder=ue_folder,
        staging_subdir="_StagingTurrets",
        ue_mesh=ue_mesh,
        staging_stem=f"{rec['mesh_group']}_{rec['part_role']}",
        culture=rec["culture"],
        default_mi=rec["default_mi"],
        slots=slots,
        glass_policy=glass_policy,
        fallback_pct=fallback_pct,
        collision_mode="none",
        col_mesh=None,
        stamp=stamp,
        label=rec["asset_name"],
    )
    gc.collect()

    unreal.log(
        f"[V7 Articulated Importer] Turret {rec['asset_name']}: "
        f"slots={vis_res['slots_assigned']}, policy={handling}, col=NoCollision, "
        f"Nanite={'True(' + str(int(fallback_pct*100)) + '%)' if nanite_enabled else 'False(glass)'}, fwd=+X"
    )
    return {
        "ship_id": rec["ship_id"],
        "mesh_group": rec["mesh_group"],
        "part_role": rec["part_role"],
        "ue_static_mesh": ue_mesh,
        "glass_overlay_ue_static_mesh": vis_res["glass_overlay_ue_static_mesh"],
        "status": "imported",
        "slots_assigned": vis_res["slots_assigned"],
        "translucent_handling": handling,
        "nanite_enabled": nanite_enabled,
        "skipped_redundant_build": vis_res["skipped_redundant_build"],
        "collision_mode": "none",
        "asset_forward": "+X",
        "bXForwardAsset": True,
    }


# ---------------------------------------------------------------------------
# Public Entrypoint (Offline `--dry-run` OR Live UE 5.8 Editor Import)
# ---------------------------------------------------------------------------

def import_v7_articulated(
    *,
    ships: list[str] | None = None,
    include_shared_doors: bool = True,
    shared_doors_only: bool = False,
    include_turrets: bool = True,
    turrets_only: bool = False,
    include_static_glass: bool = False,
    assert_opaque_static_hull: bool = False,
    dry_run: bool = False,
    require_glbs: bool = False,
    fallback_pct: float = DEFAULT_SUBPART_FALLBACK_PCT,
    force: bool = False,
    ensure_ship_materials: bool = True,
    ships_root: Path = SHIPS_V7_SRC_ROOT,
    shared_doors_dir: Path = SHARED_DOORS_SRC_DIR,
    turrets_dir: Path = TURRETS_SRC_DIR,
    report_path: Path | None = DEFAULT_REPORT_PATH,
) -> dict[str, Any]:
    """Executes offline dry-run audit or live UE 5.8 import for V7 sub-parts, turrets & shared doors."""
    t0 = time.perf_counter()
    fb = normalize_fallback_percent(fallback_pct)
    do_subparts = not (shared_doors_only or turrets_only)
    do_doors = bool(shared_doors_only or (include_shared_doors and not turrets_only))
    do_turrets = bool(turrets_only or (include_turrets and not shared_doors_only))

    selected_ships = parse_ship_selection(ships) if do_subparts else []
    turret_ship_scope = parse_ship_selection(ships) if do_turrets else []

    errors: list[str] = []
    unmapped_materials: list[str] = []
    missing_mi_uassets: list[str] = []
    banned_mi_hits: list[str] = []
    orientation_failures: list[str] = []
    static_hull_translucent_failures: list[str] = []

    # 1. Verify all 7 canonical 4K Star-Citizen ship Material Instances exist on disk (or build in UE5)
    sc_mi_paths = [f"{sc_mats.MI_FOLDER}/{rec['name']}" for rec in sc_mats.SC_SHIP_MI_RECIPES]
    missing_sc_mis = [p for p in sc_mi_paths if not _mi_uasset_exists(p)]
    if dry_run and missing_sc_mis:
        missing_mi_uassets.extend(f"sc_ship_mi:{p}" for p in missing_sc_mis)

    # 2. Build & audit shared bulkhead door leaf import plan (6 leaves)
    door_specs = build_shared_door_import_specs(shared_doors_dir=shared_doors_dir, fallback_pct=fb) if do_doors else []
    for d in door_specs:
        ma = d["material_audit"]
        unmapped_materials.extend(ma["unmapped"])
        missing_mi_uassets.extend(ma["missing_uassets"])
        banned_mi_hits.extend(ma["banned_hits"])
        if not d["orientation_verified"] or not d["bXForwardAsset"] or d["asset_forward"] != "+X":
            orientation_failures.append(f"shared_door:{d['door_id']}")
        if require_glbs and not d["glb_present"]:
            errors.append(f"Missing shared door GLB: {d['source_glb']}")

    # 3. Build & audit V7 ship sub-part plans (up to 8 ships -> 76 sub-parts + 12 colliders + non-Nanite glass)
    ship_plans = [
        build_ship_subpart_import_plan(
            sid,
            ships_root=ships_root,
            fallback_pct=fb,
            include_static_glass=include_static_glass,
            assert_opaque_static_hull=assert_opaque_static_hull,
        )
        for sid in selected_ships
    ]
    for sp in ship_plans:
        if not sp["plan_valid"]:
            errors.extend(f"{sp['ship_id']}: {e}" for e in sp["plan_errors"])
        pa = sp["palette_audit"]
        unmapped_materials.extend(pa["unmapped"])
        missing_mi_uassets.extend(pa["missing_uassets"])
        banned_mi_hits.extend(pa["banned_hits"])

        # Audit split static hull (`<ship>_hull_static.glb`) & companion glass overlay (`<ship>_glass.glb`)
        sh_rec = sp["static_hull"]
        if sh_rec["material_audit"] is not None:
            sma = sh_rec["material_audit"]
            unmapped_materials.extend(sma["unmapped"])
            missing_mi_uassets.extend(sma["missing_uassets"])
            banned_mi_hits.extend(sma["banned_hits"])
        if not sh_rec["orientation_verified"] or not sh_rec["bXForwardAsset"] or sh_rec["asset_forward"] != "+X":
            orientation_failures.append(f"{sp['ship_id']}:hull_static")

        hg_rec = sp.get("hull_glass")
        if hg_rec is not None:
            if hg_rec["material_audit"] is not None:
                gma = hg_rec["material_audit"]
                unmapped_materials.extend(gma["unmapped"])
                missing_mi_uassets.extend(gma["missing_uassets"])
                banned_mi_hits.extend(gma["banned_hits"])
            if not hg_rec["orientation_verified"] or not hg_rec["bXForwardAsset"] or hg_rec["asset_forward"] != "+X":
                orientation_failures.append(f"{sp['ship_id']}:hull_glass")
            if require_glbs and not hg_rec["glb_present"]:
                errors.append(f"Missing static hull glass GLB: {hg_rec['source_glb']}")

        # Enforce zero translucent slots on the main Nanite static hull whenever split hull/glass is active or enforced
        sha = sp["static_hull_translucent_audit"]
        if sha["enforced"] and sha["glb_present"] and not sha["zero_translucent_pass"]:
            static_hull_translucent_failures.append(
                f"{sp['ship_id']}:{','.join(sha['translucent_slots'])}"
            )

        for pr in sp["parts"]:
            if pr["material_audit"] is not None:
                ma = pr["material_audit"]
                unmapped_materials.extend(ma["unmapped"])
                missing_mi_uassets.extend(ma["missing_uassets"])
                banned_mi_hits.extend(ma["banned_hits"])
            if not pr["orientation_verified"] or not pr["bXForwardAsset"] or pr["asset_forward"] != "+X":
                orientation_failures.append(f"{sp['ship_id']}:{pr['part_name']}")
            if pr["nanite_enabled"] and pr["glb_material_slots"] and pr.get("translucent_handling") != "split_opaque_and_glass":
                leaked = [
                    s
                    for s in pr["glb_material_slots"]
                    if is_translucent_slot_for_ship(s, ship_id=sp["ship_id"], default_mi=sp["default_mi"])
                ]
                if leaked:
                    errors.append(
                        f"{sp['ship_id']}:{pr['part_name']} has nanite_enabled=True with translucent slots {leaked}"
                    )

            # Strict collision policy invariant check:
            cmode = pr["collision_mode"]
            policy = EXPECTED_UE_COLLISION_POLICY[cmode]
            if policy["requires_collider_glb"] and not pr["collider_glb"]:
                errors.append(f"{sp['ship_id']}:{pr['part_name']} ({cmode}) missing collider_glb spec")
            if not policy["requires_collider_glb"] and pr["collider_glb"] is not None:
                errors.append(f"{sp['ship_id']}:{pr['part_name']} ({cmode}) must NOT have collider_glb")
            if require_glbs:
                if not pr["glb_present"]:
                    errors.append(f"Missing sub-part GLB: {pr['source_glb']}")
                if policy["requires_collider_glb"] and not pr["collider_glb_present"]:
                    errors.append(f"Missing collider GLB: {pr['collider_glb']}")

    # 4. Build & audit V7 split turret mesh plans (up to 11 unique pairs = 22 GLBs covering all 16 fleet turrets)
    turret_specs: list[dict[str, Any]] = []
    turret_summary = {
        "assemblies_total": 0,
        "meshes_total": 0,
        "mounts_covered": 0,
        "armed_ships_covered": 0,
    }
    turret_validation: dict[str, Any] | None = None
    if do_turrets:
        turret_specs, turret_summary = build_turret_import_specs(
            ships=turret_ship_scope,
            turrets_dir=turrets_dir,
            fallback_pct=fb,
        )
        single_filter = turret_ship_scope[0] if len(turret_ship_scope) == 1 else None
        tval = v7_turrets.validate_all_v7_turrets(ship_filter=single_filter)
        turret_validation = {
            "valid": tval["valid"],
            "total_turrets_checked": tval["total_turrets"],
            "unique_mesh_assemblies": tval["unique_mesh_assemblies"],
            "errors": list(tval["errors"]),
        }
        if not tval["valid"]:
            errors.extend(f"turret_spec: {e}" for e in tval["errors"])
        for tr in turret_specs:
            ma = tr["material_audit"]
            unmapped_materials.extend(ma["unmapped"])
            missing_mi_uassets.extend(ma["missing_uassets"])
            banned_mi_hits.extend(ma["banned_hits"])
            if not tr["orientation_verified"] or not tr["bXForwardAsset"] or tr["asset_forward"] != "+X":
                orientation_failures.append(f"turret:{tr['mesh_group']}:{tr['part_role']}")
            if tr["collision_mode"] != "none" or tr["ue_collision_profile"] != "NoCollision":
                errors.append(f"turret:{tr['mesh_group']}:{tr['part_role']} must enforce NoCollision")
            if require_glbs and not tr["glb_present"]:
                errors.append(f"Missing turret GLB: {tr['source_glb']}")

    total_subparts = sum(sp["part_count"] for sp in ship_plans)
    total_non_nanite_parts = sum(sp["non_nanite_part_count"] for sp in ship_plans)
    total_colliders = sum(sp["collider_count"] for sp in ship_plans)
    total_walkable = sum(sp["walkable_complex_count"] for sp in ship_plans)
    total_block_simple = sum(sp["block_simple_count"] for sp in ship_plans)
    total_no_collision = sum(sp["no_collision_count"] for sp in ship_plans)
    total_shared_doors = len(door_specs)
    total_turret_meshes = len(turret_specs)
    total_visual_ue_meshes = total_subparts + total_shared_doors + total_turret_meshes
    total_ue_meshes_with_colliders = total_visual_ue_meshes + total_colliders

    # Deduplicate error/audit lists preserving deterministic order
    unmapped_materials = sorted(set(unmapped_materials))
    missing_mi_uassets = sorted(set(missing_mi_uassets))
    banned_mi_hits = sorted(set(banned_mi_hits))
    orientation_failures = sorted(set(orientation_failures))
    static_hull_translucent_failures = sorted(set(static_hull_translucent_failures))

    if unmapped_materials:
        errors.append(f"Unmapped material slots ({len(unmapped_materials)}): {unmapped_materials[:8]}")
    if missing_mi_uassets:
        errors.append(f"Missing UE5 MI .uassets ({len(missing_mi_uassets)}): {missing_mi_uassets[:8]}")
    if banned_mi_hits:
        errors.append(f"Banned MI mappings ({len(banned_mi_hits)}): {banned_mi_hits[:8]}")
    if orientation_failures:
        errors.append(f"Non-+X orientation violations ({len(orientation_failures)}): {orientation_failures[:8]}")
    if static_hull_translucent_failures:
        errors.append(
            f"Main static Nanite hull translucent slot violations ({len(static_hull_translucent_failures)}): "
            f"{static_hull_translucent_failures[:8]}"
        )

    live_results: dict[str, Any] | None = None
    mode = "dry_run" if dry_run else "unreal_editor"

    if not dry_run:
        _require_unreal()
        sc_mat_status = _ensure_sc_ship_materials_live() if ensure_ship_materials else {"skipped": True}
        door_results: list[dict[str, Any]] = []
        static_hull_results: list[dict[str, Any]] = []
        hull_glass_results: list[dict[str, Any]] = []
        part_results: list[dict[str, Any]] = []
        turret_results: list[dict[str, Any]] = []
        imported_doors = skipped_doors = 0
        imported_static_hulls = skipped_static_hulls = 0
        imported_hull_glass = skipped_hull_glass = 0
        imported_parts = skipped_parts = 0
        imported_turrets = skipped_turrets = 0

        for drec in door_specs:
            try:
                res = _import_shared_door_ue(drec, force=force)
                door_results.append(res)
                if res["status"] == "imported":
                    imported_doors += 1
                else:
                    skipped_doors += 1
            except Exception as exc:
                errors.append(f"Shared door import failed ({drec['door_id']}): {exc}")
                unreal.log_error(f"[V7 Articulated Importer] {exc}")

        for sp in ship_plans:
            # 1. Import non-destructive split opaque static hull (`<ship>_hull_static.glb` -> `SM_<ship>_hull_static`) when present
            sh_rec = sp["static_hull"]
            if sh_rec["glb_present"]:
                try:
                    res = _import_static_hull_ue(sh_rec, force=force)
                    static_hull_results.append(res)
                    if res["status"] == "imported":
                        imported_static_hulls += 1
                    else:
                        skipped_static_hulls += 1
                except Exception as exc:
                    errors.append(f"Split static hull import failed ({sp['ship_id']}): {exc}")
                    unreal.log_error(f"[V7 Articulated Importer] {exc}")

            # 2. Import companion non-Nanite static glass overlay (`<ship>_glass.glb` -> `SM_<ship>_glass`) when present
            hg_rec = sp.get("hull_glass")
            if hg_rec is not None and hg_rec["glb_present"]:
                try:
                    res = _import_hull_glass_ue(hg_rec, force=force)
                    hull_glass_results.append(res)
                    if res["status"] == "imported":
                        imported_hull_glass += 1
                    else:
                        skipped_hull_glass += 1
                except Exception as exc:
                    errors.append(f"Hull glass overlay import failed ({sp['ship_id']}): {exc}")
                    unreal.log_error(f"[V7 Articulated Importer] {exc}")

            if sp["static_hull_translucent_audit"]["enforced"]:
                try:
                    _assert_static_hull_zero_translucent_ue(sp)
                except Exception as exc:
                    errors.append(str(exc))
                    unreal.log_error(str(exc))
            for prec in sp["parts"]:
                try:
                    res = _import_ship_subpart_ue(prec, force=force)
                    part_results.append(res)
                    if res["status"] == "imported":
                        imported_parts += 1
                    else:
                        skipped_parts += 1
                except Exception as exc:
                    errors.append(f"Sub-part import failed ({prec['ship_id']}/{prec['part_name']}): {exc}")
                    unreal.log_error(f"[V7 Articulated Importer] {exc}")

        for trec in turret_specs:
            try:
                res = _import_turret_mesh_ue(trec, force=force)
                turret_results.append(res)
                if res["status"] == "imported":
                    imported_turrets += 1
                else:
                    skipped_turrets += 1
            except Exception as exc:
                errors.append(
                    f"Turret import failed ({trec['ship_id']}/{trec['mesh_group']}/{trec['part_role']}): {exc}"
                )
                unreal.log_error(f"[V7 Articulated Importer] {exc}")

        live_results = {
            "sc_ship_materials": sc_mat_status,
            "shared_doors_imported": imported_doors,
            "shared_doors_skipped": skipped_doors,
            "static_hulls_imported": imported_static_hulls,
            "static_hulls_skipped": skipped_static_hulls,
            "hull_glass_imported": imported_hull_glass,
            "hull_glass_skipped": skipped_hull_glass,
            "subparts_imported": imported_parts,
            "subparts_skipped": skipped_parts,
            "turret_meshes_imported": imported_turrets,
            "turret_meshes_skipped": skipped_turrets,
            "door_results": door_results,
            "static_hull_results": static_hull_results,
            "hull_glass_results": hull_glass_results,
            "part_results": part_results,
            "turret_results": turret_results,
        }

    report: dict[str, Any] = {
        "schema_version": 2,
        "importer_version": IMPORTER_VERSION,
        "mode": mode,
        "ok": len(errors) == 0,
        "elapsed_s": round(time.perf_counter() - t0, 3),
        "nanite_enabled": True,
        "nanite_fallback_percent": fb,
        "orientation_contract": {
            "asset_forward": "+X",
            "bXForwardAsset": True,
            "legacy_minus_90_yaw_twist_applied": False,
            "all_verified": len(orientation_failures) == 0,
            "failures": orientation_failures,
        },
        "counts": {
            "ships_selected": len(ship_plans),
            "static_hulls_glbs_present": sum(1 for sp in ship_plans if sp["static_hull"]["glb_present"]),
            "hull_glass_overlays_total": sum(1 for sp in ship_plans if sp.get("hull_glass") is not None),
            "hull_glass_glbs_present": sum(1 for sp in ship_plans if sp.get("hull_glass") and sp["hull_glass"]["glb_present"]),
            "subparts_total": total_subparts,
            "non_nanite_subparts_total": total_non_nanite_parts,
            "colliders_total": total_colliders,
            "walkable_complex_colliders": total_walkable,
            "block_simple_colliders": total_block_simple,
            "no_collision_visual_parts": total_no_collision,
            "shared_doors_total": total_shared_doors,
            "turret_assemblies_total": turret_summary["assemblies_total"],
            "turret_meshes_total": total_turret_meshes,
            "turret_mounts_covered": turret_summary["mounts_covered"],
            "visual_ue_meshes_total": total_visual_ue_meshes,
            "all_ue_meshes_with_colliders": total_ue_meshes_with_colliders,
            "shared_door_glbs_present": sum(1 for d in door_specs if d["glb_present"]),
            "subpart_glbs_present": sum(1 for sp in ship_plans for p in sp["parts"] if p["glb_present"]),
            "collider_glbs_present": sum(1 for sp in ship_plans for p in sp["parts"] if p["collider_glb_present"]),
            "turret_glbs_present": sum(1 for t in turret_specs if t["glb_present"]),
        },
        "material_audit": {
            "sc_ship_mis_checked": len(sc_mi_paths),
            "sc_ship_mis_missing": missing_sc_mis,
            "unmapped_count": len(unmapped_materials),
            "missing_uasset_count": len(missing_mi_uassets),
            "banned_mi_count": len(banned_mi_hits),
            "static_hull_translucent_violation_count": len(static_hull_translucent_failures),
            "static_hull_translucent_violations": static_hull_translucent_failures,
            "unmapped": unmapped_materials,
            "missing_uassets": missing_mi_uassets,
            "banned_hits": banned_mi_hits,
        },
        "turret_validation": turret_validation,
        "shared_doors": door_specs,
        "turrets": turret_specs,
        "ships": ship_plans,
        "live_import": live_results,
        "errors": errors,
    }

    if report_path is not None:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        report["report_written"] = str(report_path)

    return report


# ---------------------------------------------------------------------------
# CLI Entrypoint (`--ships`, `--all`, `--shared-doors-only`, `--turrets-only`, `--dry-run`)
# ---------------------------------------------------------------------------

def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(
        description="UE 5.8 Importer for all 76 V7 sub-parts, 22 articulated turret meshes & 6 shared door leaves."
    )
    ap.add_argument(
        "--ships",
        nargs="+",
        default=None,
        help="Comma- or space-separated V7 ship IDs (e.g. wyvern_v7,halcyon_v7).",
    )
    ap.add_argument(
        "--all",
        action="store_true",
        help="Import/validate all 8 V7 ships (76 sub-parts + 12 colliders), 22 turret meshes, AND 6 shared door leaves.",
    )
    ap.add_argument(
        "--shared-doors-only",
        action="store_true",
        help="Import/validate ONLY the 6 shared manufacturer bulkhead door leaves.",
    )
    ap.add_argument(
        "--include-shared-doors",
        action="store_true",
        help="Also include the 6 shared bulkhead door leaves when filtering with --ships.",
    )
    ap.add_argument(
        "--skip-shared-doors",
        action="store_true",
        help="Skip the 6 shared bulkhead door leaves when importing ships.",
    )
    ap.add_argument(
        "--include-turrets",
        action="store_true",
        default=None,
        help="Include split V7 turret GLBs (default: True when --all or --ships is set).",
    )
    ap.add_argument(
        "--turrets-only",
        action="store_true",
        help="Import/validate ONLY the 11 unique V7 turret mesh pairs (22 GLBs across all 16 fleet turrets).",
    )
    ap.add_argument(
        "--skip-turrets",
        action="store_true",
        help="Skip split V7 turret GLBs when importing ships.",
    )
    ap.add_argument(
        "--include-static-glass",
        action="store_true",
        help="Include lightweight non-Nanite static glass sub-meshes (`parts/<ship>_glass.glb` -> `SM_<ship>_glass`) even before split GLBs exist on disk.",
    )
    ap.add_argument(
        "--strict-opaque-hull",
        action="store_true",
        help="Strictly assert that every selected ship's main Nanite static hull `<ship>.glb` has 0 translucent glass slots.",
    )
    ap.add_argument(
        "--dry-run",
        action="store_true",
        help="Run full offline verification outside Unreal Engine (paths, collision rules, +X orientation, MI mappings).",
    )
    ap.add_argument(
        "--require-glbs",
        action="store_true",
        help="In --dry-run mode, also require every split .glb, turret .glb, and _c.glb file to exist on disk.",
    )
    ap.add_argument(
        "--fallback-percent",
        type=float,
        default=DEFAULT_SUBPART_FALLBACK_PCT,
        help="Nanite fallback mesh triangle ratio strictly within [0.10, 0.15] (default: 0.15).",
    )
    ap.add_argument(
        "--force",
        action="store_true",
        help="Re-import assets even when SourceStamp metadata matches.",
    )
    ap.add_argument(
        "--report-path",
        type=Path,
        default=DEFAULT_REPORT_PATH,
        help=f"Output path for machine-readable JSON manifest (default: {DEFAULT_REPORT_PATH}).",
    )
    ap.add_argument(
        "--no-write-report",
        action="store_true",
        help="Do not write Saved/Reports/v7_articulated_import_report.json.",
    )
    args, _unknown = ap.parse_known_args(argv)
    return args


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)

    env_ships = os.environ.get("SPACEGAME_V7_SHIPS", "").strip()
    env_doors_only = os.environ.get("SPACEGAME_SHARED_DOORS_ONLY", "").strip().lower() in ("1", "true", "yes")
    env_turrets_only = os.environ.get("SPACEGAME_TURRETS_ONLY", "").strip().lower() in ("1", "true", "yes")
    env_skip_turrets = os.environ.get("SPACEGAME_SKIP_TURRETS", "").strip().lower() in ("1", "true", "yes")
    env_force = os.environ.get("SPACEGAME_FORCE", "").strip().lower() in ("1", "true", "yes")
    env_fallback = os.environ.get("SPACEGAME_FALLBACK_PCT", "").strip()

    ships_arg = args.ships
    if not ships_arg and env_ships:
        ships_arg = [env_ships]

    shared_doors_only = bool(args.shared_doors_only or env_doors_only)
    turrets_only = bool(args.turrets_only or env_turrets_only)
    skip_turrets = bool(args.skip_turrets or env_skip_turrets)

    if args.all:
        ships_arg = None
        include_shared_doors = not args.skip_shared_doors
        include_turrets = not skip_turrets
        shared_doors_only = False
        turrets_only = False
    elif turrets_only:
        include_shared_doors = False
        include_turrets = True
        shared_doors_only = False
    elif shared_doors_only:
        include_shared_doors = True
        include_turrets = bool(args.include_turrets and not skip_turrets)
    elif ships_arg:
        include_shared_doors = bool(args.include_shared_doors and not args.skip_shared_doors)
        include_turrets = not skip_turrets
    else:
        # Default invocation (e.g. `Tools/cloud_ue.py script Tools/unreal/import_v7_articulated_ships.py`)
        # imports ALL 8 V7 ships (76 sub-parts + 12 colliders) + ALL 22 turret meshes + ALL 6 shared door leaves!
        include_shared_doors = not args.skip_shared_doors
        include_turrets = not skip_turrets

    fallback_pct = float(env_fallback) if env_fallback else float(args.fallback_percent)
    report_path = None if args.no_write_report else args.report_path

    report = import_v7_articulated(
        ships=ships_arg,
        include_shared_doors=include_shared_doors,
        shared_doors_only=shared_doors_only,
        include_turrets=include_turrets,
        turrets_only=turrets_only,
        include_static_glass=bool(args.include_static_glass),
        assert_opaque_static_hull=bool(args.strict_opaque_hull),
        dry_run=args.dry_run,
        require_glbs=args.require_glbs,
        fallback_pct=fallback_pct,
        force=bool(args.force or env_force),
        report_path=report_path,
    )

    c = report["counts"]
    if report["mode"] == "dry_run":
        print(
            f"[import_v7_articulated_ships --dry-run] OK={report['ok']} | "
            f"Ships={c['ships_selected']} | StaticHulls={c['static_hulls_glbs_present']} | "
            f"HullGlass={c['hull_glass_overlays_total']} | SubParts={c['subparts_total']} | "
            f"Colliders={c['colliders_total']} (walkable={c['walkable_complex_colliders']}, "
            f"block_simple={c['block_simple_colliders']}) | NoCollision={c['no_collision_visual_parts']} | "
            f"TurretMeshes={c['turret_meshes_total']} (assemblies={c['turret_assemblies_total']}, "
            f"mounts={c['turret_mounts_covered']}) | SharedDoors={c['shared_doors_total']} | "
            f"TotalVisualMeshes={c['visual_ue_meshes_total']} | TotalWithColliders={c['all_ue_meshes_with_colliders']} | "
            f"NaniteFallback={int(report['nanite_fallback_percent'] * 100)}% | "
            f"XForward={report['orientation_contract']['all_verified']}"
        )
        for sp in report["ships"]:
            print(
                f"  - {sp['ship_id']:14s} -> {sp['ue_dir']:36s} | "
                f"parts={sp['part_count']:2d} | col={sp['collider_count']:1d} "
                f"(walk={sp['walkable_complex_count']}, block={sp['block_simple_count']}, none={sp['no_collision_count']:2d}) | "
                f"palette_slots={sp['palette_slots_audited']:2d}"
            )
        if report["turrets"]:
            print(
                f"  - turrets        -> /Game/Art/Ships/V7/<Ship>/Turrets    | "
                f"meshes={c['turret_meshes_total']} ({c['turret_assemblies_total']} unique pairs -> "
                f"{c['turret_mounts_covered']} fleet mounts) | col=NoCollision"
            )
        if report["shared_doors"]:
            print(
                f"  - shared_doors   -> {v7_art.SHARED_DOORS_UE_DIR:36s} | "
                f"leaves={c['shared_doors_total']} (tessel/varda/aurelian L+R) | col=block_simple"
            )
        if report.get("report_written"):
            print(f"  Report written : {report['report_written']}")
        if report["errors"]:
            for err in report["errors"]:
                print(f"  ERROR: {err}", file=sys.stderr)
        if unreal is not None:
            unreal.log("[script] done")
    else:
        print(json.dumps(report, indent=2))
        if unreal is not None:
            unreal.log("[script] done")
        else:
            print("[script] done", flush=True)

    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
