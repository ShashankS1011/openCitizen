#!/usr/bin/env python3
"""UE 5.8 Live City PBR Lookdev & Nanite Architectural Glass Polisher (Port Meridian V11 + Mos Karran V4).

Idempotent, < 10 s in-place Unreal Editor Python script (zero texture re-imports) that resolves two
real UE 5.8 Vulkan SM6 city lookdev issues audited across all 376 Port Meridian V11 & Mos Karran V4 meshes:

  1. Zero Translucent-on-Nanite Warnings:
     UE 5.8 logs `Invalid material [MI_PBR_Glass_Tinted] / [MI_Glass_Clear] used on Nanite static mesh`
     because Nanite supports only BLEND_Opaque and BLEND_Masked.
       - Creates `/Game/Materials/PBR/M_SpaceGame_ArchGlass_Opaque` (LWC-safe Fresnel reflective opaque
         architectural glazing with subtle world/local interior depth glow, 100% Nanite-native) plus 3 MIs:
           * `MI_PBR_ArchGlass_CurtainWall` (cool dark slate-blue skyscraper/civic glazing)
           * `MI_PBR_ArchGlass_WarmDesert`  (warm smoked bronze desert glazing for Kharis adobe/shanty)
           * `MI_PBR_WaterBasin_Opaque`     (deep emerald-teal reflective fountain/pool water)
       - Keeps Nanite=True on all ~155 exterior architectural, tower, streetscape, shutter & fountain meshes
         (~94% of translucent-glass instances) and remaps their glass/water slots to the opaque Nanite MIs.
       - Preserves crystal-clear see-through translucent `MI_Glass_Clear` / `MI_PBR_Glass_Tinted` on the ~25
         walkable transparent meshes (enterable `*_interior_*` storefronts, glass balustrades, conservatory
         domes, rain canopies, panoramic glass elevator cab) by setting `nanite_settings.enabled = False` on
         those meshes only.

  2. Grounded Matte Roughness & Warm Kharis Desert Ochre/Terracotta Albedo:
     Updates 15 existing `MI_PBR_*` / culture Material Instances in-place:
       - Eliminates green moss (`MossAmount=0.16..0.22`) and `Wetness=0.05` on Kharis's primary desert adobe
         (`MI_PBR_WarmPlaster`, `MI_PBR_AdobePlaster`) and sandstone (`MI_PBR_WarmSandstone`), shifting albedo
         to unmistakably warm sun-baked desert ochre/terracotta (`R/B >= 1.95`) with matte `RoughMin >= 0.78`.
       - Grounds Port Meridian stone/concrete/limestone/plaster/asphalt/wood (`RoughMin >= 0.72..0.80`,
         `Wetness = 0.0`) so sunlit civic towers never look wet or plastic.
       - Calibrates oxidized rusted corrugated shanty metal (`MI_PBR_CorrugatedRust`, `MI_PBR_RustyGrate`)
         to matte iron-oxide roughness (`RoughMin >= 0.56..0.58`) with damped `MetallicScale`.

Usage (ALWAYS run on AWS NVIDIA L4 UE 5.8 workstation):
    python3 Tools/cloud_ue.py script Tools/unreal/polish_city_pbr_materials.py \
      --pull-content Content/Materials \
      --pull-content Content/Art/Modular \
      --pull-content Content/Art/Cities \
      --pull-content Content/Planet/Cliffs
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

try:
    import unreal  # type: ignore
except ImportError:  # pragma: no cover - allows pure-Python unit testing outside UE Editor
    unreal = None

REPO_ROOT = Path(__file__).resolve().parents[2]
PBR_ROOT = "/Game/Materials/PBR"
MI_ROOT = f"{PBR_ROOT}/Instances"

OPAQUE_ARCH_GLASS_MASTER_NAME = "M_SpaceGame_ArchGlass_Opaque"
OPAQUE_ARCH_GLASS_MASTER_PATH = f"{PBR_ROOT}/{OPAQUE_ARCH_GLASS_MASTER_NAME}"

MI_ARCH_GLASS_CURTAINWALL = f"{MI_ROOT}/MI_PBR_ArchGlass_CurtainWall"
MI_ARCH_GLASS_WARM_DESERT = f"{MI_ROOT}/MI_PBR_ArchGlass_WarmDesert"
MI_WATER_BASIN_OPAQUE = f"{MI_ROOT}/MI_PBR_WaterBasin_Opaque"

TRANSLUCENT_GLASS_MI_NAMES: frozenset[str] = frozenset(
    {
        "MI_PBR_Glass_Tinted",
        "MI_Glass_Clear",
        "MI_Glass_Architectural",
        "MI_PBR_WaterBasin",
    }
)

# True walkable see-through sightline meshes where opaque glazing would block the player's view
# into enterable interiors, through glass railings/elevators, or up through conservatory/rain canopies.
KEEP_TRANSPARENT_NON_NANITE_TOKENS: tuple[str, ...] = (
    "_interior_",
    "glass_elevator",
    "glass_balustrade",
    "conservatory",
    "transit_shelter_glass",
    "rain_shelter",
)

DESERT_WARM_GLASS_PREFIXES: tuple[str, ...] = (
    "fs_",
    "sh2_",
    "sh3_",
    "oif_",
    "kharis_",
)

DESERT_WARM_CULTURES: frozenset[str] = frozenset(
    {
        "shanty_modular",
        "shanty_v2",
        "shanty_v3",
        "kharis_wall_gate_kit",
        "outpost_interior_frontier_kit",
    }
)

# 100% Nanite-native Opaque reflective architectural glazing & reflecting pool Material Instances.
OPAQUE_ARCH_GLASS_INSTANCES: dict[str, dict[str, Any]] = {
    "MI_PBR_ArchGlass_CurtainWall": {
        "asset_path": MI_ARCH_GLASS_CURTAINWALL,
        "parent": OPAQUE_ARCH_GLASS_MASTER_PATH,
        "blend_mode": "BLEND_OPAQUE",
        "used_with_nanite": True,
        "scalars": {
            "Roughness": 0.07,
            "Metallic": 0.16,
            "Specular": 0.92,
            "InteriorGlowStrength": 0.28,
            "CellSizeCm": 380.0,
        },
        "vectors": {
            "GlassTint": (0.022, 0.052, 0.082, 1.0),
            "InteriorGlowTint": (1.0, 0.78, 0.48, 1.0),
        },
    },
    "MI_PBR_ArchGlass_WarmDesert": {
        "asset_path": MI_ARCH_GLASS_WARM_DESERT,
        "parent": OPAQUE_ARCH_GLASS_MASTER_PATH,
        "blend_mode": "BLEND_OPAQUE",
        "used_with_nanite": True,
        "scalars": {
            "Roughness": 0.09,
            "Metallic": 0.14,
            "Specular": 0.88,
            "InteriorGlowStrength": 0.22,
            "CellSizeCm": 320.0,
        },
        "vectors": {
            "GlassTint": (0.055, 0.040, 0.026, 1.0),
            "InteriorGlowTint": (1.0, 0.68, 0.34, 1.0),
        },
    },
    "MI_PBR_WaterBasin_Opaque": {
        "asset_path": MI_WATER_BASIN_OPAQUE,
        "parent": OPAQUE_ARCH_GLASS_MASTER_PATH,
        "blend_mode": "BLEND_OPAQUE",
        "used_with_nanite": True,
        "scalars": {
            "Roughness": 0.04,
            "Metallic": 0.06,
            "Specular": 0.96,
            "InteriorGlowStrength": 0.0,
            "CellSizeCm": 400.0,
        },
        "vectors": {
            "GlassTint": (0.015, 0.085, 0.115, 1.0),
            "InteriorGlowTint": (0.0, 0.0, 0.0, 1.0),
        },
    },
}

# Physically grounded matte roughness & Kharis warm desert ochre/terracotta lookdev polish specs.
# All stone, concrete, limestone, plaster, adobe, sandstone, asphalt & cliff rock enforce RoughMin >= 0.72
# and Wetness = 0.0 so sunlit architecture never exhibits a wet-plastic specular sheen.
CITY_PBR_POLISH_SPECS: dict[str, dict[str, Any]] = {
    # --- Kharis / Mos Karran Sun-Baked Desert Adobe, Plaster & Sandstone (ZERO moss/wetness, warm ochre!) ---
    "MI_PBR_WarmPlaster": {
        "category": "desert_adobe",
        "scalars": {
            "RoughMin": 0.80,
            "RoughMax": 0.96,
            "RoughBias": 0.02,
            "MetallicOverride": 0.0,
            "MossAmount": 0.0,
            "Wetness": 0.0,
            "DustAmount": 0.18,
            "AlbedoCalibration": 0.46,
        },
        "vectors": {
            "PrimaryTint": (0.86, 0.64, 0.42, 1.0),
        },
    },
    "MI_PBR_AdobePlaster": {
        "category": "desert_adobe",
        "scalars": {
            "RoughMin": 0.80,
            "RoughMax": 0.96,
            "RoughBias": 0.02,
            "MetallicOverride": 0.0,
            "MossAmount": 0.0,
            "Wetness": 0.0,
            "DustAmount": 0.16,
            "AlbedoCalibration": 0.46,
        },
        "vectors": {
            "PrimaryTint": (0.88, 0.65, 0.42, 1.0),
        },
    },
    "MI_PBR_WarmSandstone": {
        "category": "desert_sandstone",
        "scalars": {
            "RoughMin": 0.78,
            "RoughMax": 0.96,
            "RoughBias": 0.02,
            "MetallicOverride": 0.0,
            "MossAmount": 0.0,
            "Wetness": 0.0,
            "DustAmount": 0.18,
            "AlbedoCalibration": 0.46,
        },
        "vectors": {
            "PrimaryTint": (0.90, 0.62, 0.34, 1.0),
        },
    },
    "MI_PBR_SandstoneBlock": {
        "category": "desert_sandstone",
        "scalars": {
            "RoughMin": 0.78,
            "RoughMax": 0.96,
            "RoughBias": 0.02,
            "MetallicOverride": 0.0,
            "MossAmount": 0.0,
            "Wetness": 0.0,
            "DustAmount": 0.16,
            "AlbedoCalibration": 0.46,
        },
        "vectors": {
            "PrimaryTint": (0.88, 0.63, 0.36, 1.0),
        },
    },
    "MI_FrontierAdobe_Arid_Frontier": {
        "category": "desert_adobe",
        "scalars": {
            "RoughMin": 0.80,
            "RoughMax": 0.96,
            "RoughBias": 0.02,
            "MetallicOverride": 0.0,
            "MossAmount": 0.0,
            "Wetness": 0.0,
            "DustAmount": 0.35,
            "AlbedoCalibration": 0.46,
        },
        "vectors": {
            "PrimaryTint": (0.88, 0.64, 0.40, 1.0),
        },
    },
    # --- Port Meridian & Shared Architectural Limestone, Concrete, Plaster, Road & Stone ---
    "MI_PBR_LimestoneClad": {
        "category": "architectural_stone",
        "scalars": {
            "RoughMin": 0.76,
            "RoughMax": 0.94,
            "RoughBias": 0.02,
            "MetallicOverride": 0.0,
            "Wetness": 0.0,
            "MossAmount": 0.06,
            "AlbedoCalibration": 0.46,
        },
        "vectors": {
            "PrimaryTint": (0.74, 0.70, 0.63, 1.0),
        },
    },
    "MI_PBR_ConcreteBrutalist": {
        "category": "architectural_stone",
        "scalars": {
            "RoughMin": 0.78,
            "RoughMax": 0.96,
            "RoughBias": 0.02,
            "MetallicOverride": 0.0,
            "Wetness": 0.0,
            "AlbedoCalibration": 0.48,
        },
        "vectors": {
            "PrimaryTint": (0.62, 0.63, 0.64, 1.0),
        },
    },
    "MI_BrutalistConcrete_Temperate_Pristine": {
        "category": "architectural_stone",
        "scalars": {
            "RoughMin": 0.78,
            "RoughMax": 0.96,
            "RoughBias": 0.02,
            "MetallicOverride": 0.0,
            "Wetness": 0.0,
            "MossAmount": 0.16,
        },
        "vectors": {},
    },
    "MI_PBR_InteriorPlaster": {
        "category": "architectural_plaster",
        "scalars": {
            "RoughMin": 0.76,
            "RoughMax": 0.94,
            "RoughBias": 0.02,
            "MetallicOverride": 0.0,
            "Wetness": 0.0,
        },
        "vectors": {},
    },
    "MI_PBR_AsphaltPad": {
        "category": "architectural_stone",
        "scalars": {
            "RoughMin": 0.76,
            "RoughMax": 0.96,
            "RoughBias": 0.02,
            "MetallicOverride": 0.0,
            "Wetness": 0.0,
        },
        "vectors": {},
    },
    "MI_PBR_CliffRock": {
        "category": "architectural_stone",
        "scalars": {
            "RoughMin": 0.76,
            "RoughMax": 0.96,
            "RoughBias": 0.02,
            "MetallicOverride": 0.0,
            "Wetness": 0.0,
        },
        "vectors": {},
    },
    # --- Architectural Timber & Oxidized Shanty Corrugated Metal ---
    "MI_PBR_WarmWood": {
        "category": "timber",
        "scalars": {
            "RoughMin": 0.72,
            "RoughMax": 0.92,
            "MetallicOverride": 0.0,
            "MossAmount": 0.0,
            "Wetness": 0.0,
        },
        "vectors": {},
    },
    "MI_PBR_WeatheredWood": {
        "category": "timber",
        "scalars": {
            "RoughMin": 0.74,
            "RoughMax": 0.94,
            "MetallicOverride": 0.0,
            "MossAmount": 0.0,
            "Wetness": 0.0,
        },
        "vectors": {},
    },
    "MI_PBR_CorrugatedRust": {
        "category": "oxidized_metal",
        "scalars": {
            "RoughMin": 0.58,
            "RoughMax": 0.94,
            "RoughBias": 0.04,
            "MetallicScale": 0.62,
            "Wetness": 0.0,
            "AlbedoCalibration": 0.46,
        },
        "vectors": {
            "PrimaryTint": (0.76, 0.52, 0.36, 1.0),
        },
    },
    "MI_PBR_RustyGrate": {
        "category": "oxidized_metal",
        "scalars": {
            "RoughMin": 0.56,
            "RoughMax": 0.90,
            "RoughBias": 0.03,
            "MetallicScale": 0.72,
            "Wetness": 0.0,
        },
        "vectors": {},
    },
}


def _short_mi_name(mat_path_or_name: str) -> str:
    return str(mat_path_or_name or "").rsplit("/", 1)[-1].split(".")[0]


def is_desert_warm_glass_mesh(part_id: str, culture: str = "") -> bool:
    pid_l = (part_id or "").lower()
    cult_l = (culture or "").lower()
    return pid_l.startswith(DESERT_WARM_GLASS_PREFIXES) or cult_l in DESERT_WARM_CULTURES


def is_walkable_transparent_mesh(part_id: str) -> bool:
    pid_l = (part_id or "").lower()
    return any(tok in pid_l for tok in KEEP_TRANSPARENT_NON_NANITE_TOKENS)


def classify_city_glass_mesh(
    part_id: str,
    slot_to_mi: dict[str, str],
    *,
    culture: str = "",
) -> dict[str, Any]:
    """Deterministically classifies how a city StaticMesh resolves Nanite + glass/water blend modes.

    Returns:
      {
        "policy": "no_translucent" | "keep_transparent_non_nanite" | "remap_opaque_nanite_glass",
        "target_nanite_enabled": bool,
        "translucent_slots": list[tuple[str, str]],
        "slot_remaps": dict[str, str],  # slot_name -> target opaque MI asset path
      }
    """
    translucent_slots: list[tuple[str, str]] = []
    for slot_name, mi_path in (slot_to_mi or {}).items():
        short = _short_mi_name(mi_path)
        if short in TRANSLUCENT_GLASS_MI_NAMES:
            translucent_slots.append((slot_name, short))

    if not translucent_slots:
        return {
            "policy": "no_translucent",
            "target_nanite_enabled": True,
            "translucent_slots": [],
            "slot_remaps": {},
        }

    if is_walkable_transparent_mesh(part_id):
        return {
            "policy": "keep_transparent_non_nanite",
            "target_nanite_enabled": False,
            "translucent_slots": translucent_slots,
            "slot_remaps": {},
        }

    opaque_glass_target = (
        MI_ARCH_GLASS_WARM_DESERT
        if is_desert_warm_glass_mesh(part_id, culture)
        else MI_ARCH_GLASS_CURTAINWALL
    )
    slot_remaps: dict[str, str] = {}
    for slot_name, mi_short in translucent_slots:
        if mi_short == "MI_PBR_WaterBasin":
            slot_remaps[slot_name] = MI_WATER_BASIN_OPAQUE
        else:
            slot_remaps[slot_name] = opaque_glass_target

    return {
        "policy": "remap_opaque_nanite_glass",
        "target_nanite_enabled": True,
        "translucent_slots": translucent_slots,
        "slot_remaps": slot_remaps,
    }


def _city_mesh_key(part_id: str, mesh: str) -> tuple[str, str]:
    # Same legacy aliases as SpaceSite.cpp::ResolveDirectMeshPath. Match the
    # complete package as well as the part name, even across city revisions.
    package = mesh.split(".", 1)[0]
    package = package.replace("/Game/Art/Modular/UrbanStreetKit/", "/Game/Art/Modular/urban_street_kit/")
    package = package.replace("/Game/Art/Modular/KharisWallGate/", "/Game/Art/Modular/kharis_wall_gate_kit/")
    return part_id, package


def collect_city_mesh_inventory(repo_root: Path = REPO_ROOT, *, include_next: bool = False,
                                include_generated: bool = True) -> dict[str, Any]:
    """Resolve city and elevator references against exported or verified source rows.

    Opt in to NEXT separately so a lookdev audit cannot increase the editor's
    set of assets to modify. Exported data always takes precedence.
    """
    kits_dir = repo_root / "Content" / "Data" / "ModularKits"
    places_dir = repo_root / "Content" / "Places"

    rows = {}
    for kit_json in sorted(kits_dir.glob("*.json")):
        if kit_json.name == "hero_ships_manifest.json":
            continue
        data = json.loads(kit_json.read_text(encoding="utf-8"))
        for row in data.get("rows") or []:
            if isinstance(row, dict) and row.get("Name") and row.get("StaticMesh"):
                key = _city_mesh_key(row["Name"], row["StaticMesh"])
                rows[key] = (row, data.get("culture", ""), str(kit_json.relative_to(repo_root)))

    if include_generated:
        if __package__:
            from .generated_city_inventory import generated_city_rows
        else:
            from generated_city_inventory import generated_city_rows
        for source_path, row in generated_city_rows(repo_root, include_next=include_next):
            key = _city_mesh_key(row["Name"], row["StaticMesh"])
            rows.setdefault(key, (row, row["Culture"], source_path))

    city_assets: dict[str, dict[str, Any]] = {}

    def record(city_file: str, pid: str, mesh: str) -> None:
        package = mesh.split(".", 1)[0]
        row, culture, source = rows.get(_city_mesh_key(pid, mesh), ({}, "", ""))
        entry = city_assets.setdefault(package, {
            "part_id": pid,
            "asset_path": package,
            "culture": culture,
            "cities": [],
            "manifest_slots": dict(row.get("MaterialSlotMappings") or {}),
            "manifest_nanite": bool(row.get("NaniteEnabled", True)),
            "manifest_found": bool(row),
            "manifest_source": source,
            "manifest_default": row.get("DefaultMaterial", ""),
        })
        if entry["part_id"] != pid:
            raise ValueError(f"Different part IDs for {package} in {city_file}")
        if city_file not in entry["cities"]:
            entry["cities"].append(city_file)

    cities = ["meridian_v2.json", "mos_karran_v2.json"]
    sidecars = ["meridian_v11_interior_manifest_v2.json", "mos_karran_v4_interior_manifest_v2.json"]
    if include_next:
        cities.append("meridian_next_v2.json")
        sidecars.append("meridian_next_v2_interior_manifest_v2.json")
    for city_file in cities:
        cp = places_dir / city_file
        if not cp.is_file():
            continue
        cdata = json.loads(cp.read_text(encoding="utf-8"))
        for pid, mesh in zip(cdata["block_part_ids"], cdata["blocks"], strict=True):
            if not pid or not mesh:
                raise ValueError(f"Empty part ID or mesh in {city_file}")
            record(city_file, pid, mesh)

    for sidecar_file in sidecars:
        sp = places_dir / "CityInteriors" / sidecar_file
        if not sp.is_file():
            continue
        sdata = json.loads(sp.read_text(encoding="utf-8"))
        for elev in sdata.get("elevators") or []:
            mesh = str(elev.get("cab_ue_static_mesh") or "")
            if mesh:
                short = mesh.split(".", 1)[0].rsplit("/", 1)[-1]
                record(sidecar_file, short.removeprefix("SM_"), mesh)

    for entry in city_assets.values():
        entry["classification"] = classify_city_glass_mesh(
            entry["part_id"],
            entry["manifest_slots"],
            culture=entry["culture"],
        )

    return {"total_kit_rows": len(rows), "city_meshes": city_assets}


# ---------------------------------------------------------------------------
# Unreal Engine 5.8 Editor Execution Helpers
# ---------------------------------------------------------------------------

def _require_unreal() -> None:
    if unreal is None:
        raise RuntimeError("This operation must be executed inside Unreal Engine 5.8 Python.")


def _enable_nanite_and_hism_usages(material) -> None:
    edit = unreal.MaterialEditingLibrary
    for flag_name in ("MATUSAGE_INSTANCED_STATIC_MESHES", "MATUSAGE_NANITE"):
        flag = getattr(unreal.MaterialUsage, flag_name, None)
        if flag is not None:
            try:
                edit.set_base_material_usage(material, flag, True)
            except Exception:
                pass
    try:
        material.set_editor_property("used_with_nanite", True)
    except Exception:
        pass
    try:
        material.set_editor_property("used_with_instanced_static_meshes", True)
    except Exception:
        pass


def build_opaque_arch_glass_master() -> Any:
    """Builds or updates /Game/Materials/PBR/M_SpaceGame_ArchGlass_Opaque (100% Nanite-native Opaque glazing)."""
    _require_unreal()
    assets = unreal.EditorAssetLibrary
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    edit = unreal.MaterialEditingLibrary

    if assets.does_asset_exist(OPAQUE_ARCH_GLASS_MASTER_PATH):
        mat = assets.load_asset(OPAQUE_ARCH_GLASS_MASTER_PATH)
        edit.delete_all_material_expressions(mat)
    else:
        mat = tools.create_asset(
            OPAQUE_ARCH_GLASS_MASTER_NAME,
            PBR_ROOT,
            unreal.Material,
            unreal.MaterialFactoryNew(),
        )
    if mat is None:
        raise RuntimeError(f"Could not create/load {OPAQUE_ARCH_GLASS_MASTER_PATH}")

    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)
    mat.set_editor_property("two_sided", False)
    _enable_nanite_and_hism_usages(mat)

    def _expr(cls, x: int, y: int):
        return edit.create_material_expression(mat, cls, x, y)

    def _scalar(name: str, default: float, x: int, y: int):
        node = _expr(unreal.MaterialExpressionScalarParameter, x, y)
        node.set_editor_property("parameter_name", name)
        node.set_editor_property("default_value", float(default))
        return node

    def _vector(name: str, rgba: tuple[float, float, float, float], x: int, y: int):
        node = _expr(unreal.MaterialExpressionVectorParameter, x, y)
        node.set_editor_property("parameter_name", name)
        node.set_editor_property("default_value", unreal.LinearColor(*rgba))
        return node

    # LWC-safe Local/Instance Position + PerInstanceRandom for deterministic subtle skyscraper interior depth.
    wp = _expr(unreal.MaterialExpressionWorldPosition, -1100, -180)
    lp_xf = _expr(unreal.MaterialExpressionTransformPosition, -860, -180)
    lp_xf.set_editor_property("transform_source_type", unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD)
    lp_xf.set_editor_property("transform_type", unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_LOCAL)
    edit.connect_material_expressions(wp, "", lp_xf, "")

    inst_rand = _expr(unreal.MaterialExpressionPerInstanceRandom, -860, -40)
    fresnel = _expr(unreal.MaterialExpressionFresnel, -860, 80)

    p_tint = _vector("GlassTint", (0.022, 0.052, 0.082, 1.0), -860, 200)
    p_glow_tint = _vector("InteriorGlowTint", (1.0, 0.78, 0.48, 1.0), -860, 340)
    p_rough = _scalar("Roughness", 0.07, -860, 480)
    p_metal = _scalar("Metallic", 0.16, -860, 560)
    p_spec = _scalar("Specular", 0.92, -860, 640)
    p_glow_str = _scalar("InteriorGlowStrength", 0.28, -860, 720)
    p_cell = _scalar("CellSizeCm", 380.0, -860, 800)

    hlsl = r"""
    float cell = max(CellSizeCm, 60.0);
    float3 cIdx = floor(LocalPos / cell);
    float h = frac(sin(dot(cIdx, float3(12.9898, 78.233, 37.719)) + InstRand * 43.17) * 43758.5453);
    float litMask = smoothstep(0.62, 0.92, h);
    float grazing = saturate(FresnelIn);
    // Darken grazing angles slightly so Lumen reflections dominate while facing panes show subtle interior warmth.
    float3 baseCol = lerp(GlassTint.rgb * 1.15, GlassTint.rgb * 0.55, grazing);
    EmissiveOut = InteriorGlowTint.rgb * (litMask * max(InteriorGlowStrength, 0.0) * (1.0 - grazing * 0.72));
    return baseCol;
    """
    custom = _expr(unreal.MaterialExpressionCustom, -320, 120)
    sources = [
        ("LocalPos", lp_xf, ""),
        ("InstRand", inst_rand, ""),
        ("FresnelIn", fresnel, ""),
        ("GlassTint", p_tint, ""),
        ("InteriorGlowTint", p_glow_tint, ""),
        ("InteriorGlowStrength", p_glow_str, ""),
        ("CellSizeCm", p_cell, ""),
    ]
    c_inputs = []
    for in_name, _, _ in sources:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", in_name)
        c_inputs.append(ci)
    custom.set_editor_property("inputs", c_inputs)

    co = unreal.CustomOutput()
    co.set_editor_property("output_name", "EmissiveOut")
    co.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    custom.set_editor_property("additional_outputs", [co])
    custom.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    custom.set_editor_property("code", hlsl)
    for in_name, src, pin in sources:
        edit.connect_material_expressions(src, pin, custom, in_name)

    edit.connect_material_property(custom, "return", unreal.MaterialProperty.MP_BASE_COLOR)
    edit.connect_material_property(custom, "EmissiveOut", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    edit.connect_material_property(p_metal, "", unreal.MaterialProperty.MP_METALLIC)
    edit.connect_material_property(p_spec, "", unreal.MaterialProperty.MP_SPECULAR)
    edit.connect_material_property(p_rough, "", unreal.MaterialProperty.MP_ROUGHNESS)

    edit.recompile_material(mat)
    if not assets.save_asset(OPAQUE_ARCH_GLASS_MASTER_PATH, only_if_is_dirty=False):
        raise RuntimeError(f"Failed saving {OPAQUE_ARCH_GLASS_MASTER_PATH}")
    return mat


def create_or_update_opaque_arch_glass_instances(master_mat) -> dict[str, Any]:
    """Creates or updates the 3 Nanite-native opaque glazing & water pool Material Instances."""
    _require_unreal()
    assets = unreal.EditorAssetLibrary
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    edit = unreal.MaterialEditingLibrary

    loaded_mis: dict[str, Any] = {}
    for mi_name, spec in OPAQUE_ARCH_GLASS_INSTANCES.items():
        path = spec["asset_path"]
        if assets.does_asset_exist(path):
            mi = assets.load_asset(path)
        else:
            mi = tools.create_asset(
                mi_name,
                MI_ROOT,
                unreal.MaterialInstanceConstant,
                unreal.MaterialInstanceConstantFactoryNew(),
            )
        if mi is None:
            raise RuntimeError(f"Could not create/load {path}")

        edit.set_material_instance_parent(mi, master_mat)
        for k, v in spec["scalars"].items():
            edit.set_material_instance_scalar_parameter_value(mi, k, float(v))
        for k, rgba in spec["vectors"].items():
            edit.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(*rgba))
        edit.update_material_instance(mi)
        assets.save_asset(path, only_if_is_dirty=False)
        loaded_mis[path] = mi
    return loaded_mis


def polish_existing_city_pbr_instances() -> list[str]:
    """In-place calibration of stone, concrete, limestone, desert adobe/sandstone & rusted metal MIs."""
    _require_unreal()
    assets = unreal.EditorAssetLibrary
    edit = unreal.MaterialEditingLibrary

    updated: list[str] = []
    for mi_name, spec in CITY_PBR_POLISH_SPECS.items():
        path = f"{MI_ROOT}/{mi_name}"
        if not assets.does_asset_exist(path):
            unreal.log_warning(f"[polish_city_pbr] skipping missing MI: {path}")
            continue
        mi = assets.load_asset(path)
        if mi is None:
            continue
        for k, v in spec.get("scalars", {}).items():
            edit.set_material_instance_scalar_parameter_value(mi, k, float(v))
        for k, rgba in spec.get("vectors", {}).items():
            edit.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(*rgba))
        edit.update_material_instance(mi)
        assets.save_asset(path, only_if_is_dirty=False)
        updated.append(mi_name)
    return updated


def _is_material_translucent_ue(mat_interface) -> bool:
    if mat_interface is None:
        return False
    short = mat_interface.get_name()
    if short in TRANSLUCENT_GLASS_MI_NAMES:
        return True
    try:
        base_mat = mat_interface.get_base_material() if hasattr(mat_interface, "get_base_material") else mat_interface
        if base_mat is not None:
            return base_mat.get_editor_property("blend_mode") == unreal.BlendMode.BLEND_TRANSLUCENT
    except Exception:
        pass
    return False


def fix_city_nanite_translucent_meshes(opaque_mis: dict[str, Any]) -> dict[str, Any]:
    """Eliminates all UE 5.8 translucent-on-Nanite warnings across Port Meridian V11 & Mos Karran V4 meshes."""
    _require_unreal()
    assets = unreal.EditorAssetLibrary
    sm_sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)

    inv = collect_city_mesh_inventory(REPO_ROOT, include_generated=False)
    city_meshes: dict[str, dict[str, Any]] = inv["city_meshes"]

    remapped_opaque: list[dict[str, Any]] = []
    disabled_nanite_transparent: list[str] = []
    already_clean = 0
    missing_assets: list[str] = []

    for sm_pkg, entry in sorted(city_meshes.items()):
        if not assets.does_asset_exist(sm_pkg):
            missing_assets.append(sm_pkg)
            continue
        mesh = assets.load_asset(sm_pkg)
        if not isinstance(mesh, unreal.StaticMesh):
            continue

        static_mats = mesh.get_editor_property("static_materials")
        live_slot_to_mi: dict[str, str] = {}
        live_translucent_indices: list[tuple[int, str, str]] = []
        for idx, sm in enumerate(static_mats):
            slot = str(sm.get_editor_property("material_slot_name"))
            cur = sm.get_editor_property("material_interface")
            cur_name = cur.get_name() if cur is not None else ""
            live_slot_to_mi[slot] = cur_name
            if _is_material_translucent_ue(cur):
                live_translucent_indices.append((idx, slot, cur_name))

        if not live_translucent_indices:
            already_clean += 1
            continue

        policy_info = classify_city_glass_mesh(
            entry["part_id"],
            {slot: (cur_name if cur_name in TRANSLUCENT_GLASS_MI_NAMES else "MI_PBR_Glass_Tinted") for _idx, slot, cur_name in live_translucent_indices},
            culture=entry["culture"],
        )

        dirty = False
        if policy_info["policy"] == "keep_transparent_non_nanite":
            settings = mesh.get_editor_property("nanite_settings")
            if bool(settings.get_editor_property("enabled")):
                settings.set_editor_property("enabled", False)
                sm_sub.set_nanite_settings(mesh, settings, True)
                dirty = True
                disabled_nanite_transparent.append(entry["part_id"])
            else:
                already_clean += 1
        else:
            slot_changes: list[str] = []
            for idx, slot, cur_name in live_translucent_indices:
                target_path = policy_info["slot_remaps"].get(slot, MI_ARCH_GLASS_CURTAINWALL)
                target_mi = opaque_mis.get(target_path) or assets.load_asset(target_path)
                if target_mi is not None:
                    mesh.set_material(idx, target_mi)
                    slot_changes.append(f"{slot}:{cur_name}->{target_mi.get_name()}")
                    dirty = True
            if slot_changes:
                remapped_opaque.append({"part_id": entry["part_id"], "asset": sm_pkg, "changes": slot_changes})

        if dirty:
            assets.save_asset(sm_pkg, only_if_is_dirty=False)

    return {
        "checked_city_meshes": len(city_meshes),
        "already_clean": already_clean,
        "remapped_opaque_nanite_count": len(remapped_opaque),
        "disabled_nanite_transparent_count": len(disabled_nanite_transparent),
        "missing_assets_count": len(missing_assets),
        "disabled_nanite_transparent": disabled_nanite_transparent,
        "remapped_opaque_sample": remapped_opaque[:25],
    }


def _is_material_non_opaque_ue(mat_interface) -> bool:
    """Returns True if material uses BLEND_TRANSLUCENT or BLEND_MASKED (skip Nanite on cliff check)."""
    if mat_interface is None:
        return False
    if _is_material_translucent_ue(mat_interface):
        return True
    try:
        base_mat = mat_interface.get_base_material() if hasattr(mat_interface, "get_base_material") else mat_interface
        if base_mat is not None:
            bm = base_mat.get_editor_property("blend_mode")
            return bm in (unreal.BlendMode.BLEND_TRANSLUCENT, unreal.BlendMode.BLEND_MASKED)
    except Exception:
        pass
    return False


def enable_nanite_on_planet_cliffs(folder: str = "/Game/Planet/Cliffs") -> dict[str, Any]:
    """Phase 4: Enables Nanite on opaque /Game/Planet/Cliffs/SM_* rock meshes to reduce VSM non-Nanite queue load."""
    _require_unreal()
    assets = unreal.EditorAssetLibrary
    sm_sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)

    enabled_meshes: list[str] = []
    already_nanite: list[str] = []
    skipped_non_opaque: list[str] = []
    updated_materials: list[str] = []

    if not assets.does_directory_exist(folder):
        return {
            "folder": folder,
            "enabled_count": 0,
            "already_nanite_count": 0,
            "skipped_non_opaque_count": 0,
            "updated_materials": [],
            "enabled_meshes": [],
        }

    asset_paths = sorted(assets.list_assets(folder, recursive=False, include_folder=False))

    # Ensure opaque cliff master materials (e.g. M_CliffRock) have used_with_nanite=True first.
    for ap_full in asset_paths:
        ap = ap_full.split(".")[0]
        obj = assets.load_asset(ap)
        if not isinstance(obj, unreal.Material):
            continue
        try:
            bm = obj.get_editor_property("blend_mode")
            if bm in (unreal.BlendMode.BLEND_TRANSLUCENT, unreal.BlendMode.BLEND_MASKED):
                continue
            if not obj.get_editor_property("used_with_nanite"):
                obj.set_editor_property("used_with_nanite", True)
                unreal.MaterialEditingLibrary.recompile_material(obj)
                assets.save_asset(ap, only_if_is_dirty=False)
                updated_materials.append(ap)
        except Exception as exc:
            unreal.log_warning(f"[polish_city_pbr] could not set used_with_nanite on {ap}: {exc}")

    # Enable Nanite on all strictly opaque SM_* cliff rock meshes.
    for ap_full in asset_paths:
        ap = ap_full.split(".")[0]
        short = ap.rsplit("/", 1)[-1]
        if not short.startswith("SM_"):
            continue
        mesh = assets.load_asset(ap)
        if not isinstance(mesh, unreal.StaticMesh):
            continue

        static_mats = mesh.get_editor_property("static_materials")
        has_non_opaque = any(
            _is_material_non_opaque_ue(sm.get_editor_property("material_interface"))
            for sm in static_mats
        )
        if has_non_opaque:
            skipped_non_opaque.append(short)
            continue

        settings = mesh.get_editor_property("nanite_settings")
        if bool(settings.get_editor_property("enabled")):
            already_nanite.append(short)
            continue

        settings.set_editor_property("enabled", True)
        sm_sub.set_nanite_settings(mesh, settings, True)
        assets.save_asset(ap, only_if_is_dirty=False)
        enabled_meshes.append(short)

    return {
        "folder": folder,
        "enabled_count": len(enabled_meshes),
        "already_nanite_count": len(already_nanite),
        "skipped_non_opaque_count": len(skipped_non_opaque),
        "updated_materials": updated_materials,
        "enabled_meshes": enabled_meshes,
        "skipped_non_opaque": skipped_non_opaque,
    }


def main() -> int:
    _require_unreal()
    master = build_opaque_arch_glass_master()
    opaque_mis = create_or_update_opaque_arch_glass_instances(master)
    polished_mis = polish_existing_city_pbr_instances()
    mesh_summary = fix_city_nanite_translucent_meshes(opaque_mis)
    cliff_summary = enable_nanite_on_planet_cliffs()

    report = {
        "ok": True,
        "opaque_glass_master": OPAQUE_ARCH_GLASS_MASTER_PATH,
        "opaque_glass_instances": sorted(opaque_mis.keys()),
        "polished_pbr_instances": polished_mis,
        "mesh_fix_summary": mesh_summary,
        "planet_cliffs_nanite": cliff_summary,
    }
    report_path = REPO_ROOT / "Saved" / "Reports" / "city_pbr_polish_report.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    unreal.log(
        f"[script] polish_city_pbr_materials: opaque_mis={len(opaque_mis)}, "
        f"polished_pbr={len(polished_mis)}, "
        f"remapped_nanite_glass={mesh_summary['remapped_opaque_nanite_count']}, "
        f"non_nanite_transparent={mesh_summary['disabled_nanite_transparent_count']}, "
        f"already_clean={mesh_summary['already_clean']}, "
        f"cliffs_nanite_enabled={cliff_summary['enabled_count']}/{cliff_summary['enabled_count'] + cliff_summary['already_nanite_count']}"
    )
    unreal.log("[script] done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
