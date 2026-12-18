#!/usr/bin/env python3
"""Single-Session AWS Blender 5.2.1 Runner for Ergonomic Prop Re-Exports + Wave 4B/5A Showcase Sheets.

`Tools/blender/export_ergonomic_reexports_and_sheets.py`

Accomplishes two Tier-3 goals in one clean Blender session (zero extra Blender startup overhead
and zero clobbering of existing full-kit `*_manifest.json` files):

  1. `--mode reexport`:
     Re-exports ONLY the 8 ergonomically unified props (`scale = 1.00`, zero squashing per
     `Content/Animation/SmartObjects/ergonomic_standards.json`) by importing and calling their
     existing builder functions directly inside a single Blender session, exporting atomically to
     their exact canonical `SourceAssets/generated/...` paths, and validating via `tier3_qa_gate`:
       1. `mkf_padded_booth_table_4m`             (`micro_kit_frontier`, theme=`studio`)
       2. `mkf_crew_bunk_pod_4m`                  (`micro_kit_frontier`, theme=`studio`)
       3. `arch_kharis_low_table_cushions`        (`arch_interior_furniture_kharis`, theme=`frontier_arid`)
       4. `arch_bed_double`                       (`arch_interior_furniture_meridian`, theme=`studio`)
       5. `arch_bunk_metal_tenement`              (`arch_interior_furniture_meridian`, theme=`studio`)
       6. `mkvm_armored_service_door_intercom_3m` (`micro_kit_vertical_and_maritime`, theme=`harbor_vertical`)
       7. `mktr_panoramic_turbolift_car_4m`       (`micro_kit_transit_systems`, theme=`concord_transit`)
       8. `mktr_platform_bench_and_shelter_6m`    (`micro_kit_transit_systems`, theme=`concord_transit`)

  2. `--mode sheets`:
     Uses `tier3_qa_gate.render_contact_sheet(...)` on ALREADY-EXPORTED Wave 4B & Wave 5A GLBs to
     render the 4 missing studio contact sheets for `tier3_asset_showcase.md` (fast Cycles OptiX,
     `< 450 KB` JPEGs in `SourceAssets/generated/tier3_showcase/`):
       - `wave4b_p2_urban_street.jpg`
       - `wave4b_p3_groundworks.jpg`
       - `wave5a_p2_cargo_hub.jpg`
       - `wave5a_p3_refinery_starport.jpg`

  3. `--mode all` (default):
     Runs `reexport` followed by `sheets` inside one single Blender session.

Usage (AWS GPU Blender 5.2.1):
  python3 Tools/cloud_gpu.py blender Tools/blender/export_ergonomic_reexports_and_sheets.py \\
    --sync-in SourceAssets/generated/loc_kit/urban_street_kit \\
    --sync-in SourceAssets/generated/loc_kit/groundworks_kit \\
    --sync-in SourceAssets/generated/loc_kit/cargo_hub_v1 \\
    --sync-in SourceAssets/generated/loc_kit/refinery_v3 \\
    --sync-in SourceAssets/generated/loc_kit/starport_town_v2 \\
    --sync-out SourceAssets/generated/loc_kit/micro_kit_frontier \\
    --sync-out SourceAssets/generated/arch_interior_furniture \\
    --sync-out SourceAssets/generated/loc_kit/micro_kit_vertical_and_maritime \\
    --sync-out SourceAssets/generated/loc_kit/micro_kit_transit_systems \\
    --sync-out SourceAssets/generated/tier3_showcase \\
    -- --mode all

Offline Dry-Run (pure Python, zero Blender required):
  python3 Tools/blender/export_ergonomic_reexports_and_sheets.py --dry-run --mode all
"""

from __future__ import annotations

import argparse
import ast
import importlib
import json
import os
import shutil
import sys
import tempfile
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Callable, Sequence

try:
    import bpy
except ImportError:
    bpy = None  # Allows offline --dry-run and pure-Python unit tests outside Blender

HERE = Path(__file__).resolve().parent
LOC_KIT = HERE / "loc_kit"
PROJECT = HERE.parents[1]
ERGONOMIC_STANDARDS_PATH = PROJECT / "Content" / "Animation" / "SmartObjects" / "ergonomic_standards.json"
DEFAULT_SHEETS_DIR = PROJECT / "SourceAssets" / "generated" / "tier3_showcase"

for _p in (str(LOC_KIT), str(HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import tier3_qa_gate as qa  # noqa: E402


# ---------------------------------------------------------------------------
# Canonical Specifications: 8 Ergonomically Unified Props (scale = 1.00)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ErgonomicPropSpec:
    part_id: str
    kit_dir: str
    module_name: str
    builder_symbol: str
    builder_class: str
    materials_module: str
    theme: str
    rel_glb: str
    ergonomic_archetype: str
    registry_symbol: str | None = None
    snap_z_min: bool = False
    uniform_scale: float = 1.00

    @property
    def abs_glb(self) -> Path:
        return PROJECT / self.rel_glb

    @property
    def module_file(self) -> Path:
        return LOC_KIT / f"{self.module_name}.py"

    @property
    def batch_key(self) -> tuple[str, str]:
        return (self.materials_module, self.theme)


ERGONOMIC_REEXPORT_SPECS: tuple[ErgonomicPropSpec, ...] = (
    ErgonomicPropSpec(
        part_id="mkf_padded_booth_table_4m",
        kit_dir="micro_kit_frontier",
        module_name="micro_kit_frontier",
        builder_symbol="build_mkf_padded_booth_table_4m",
        builder_class="FrontierMicroBuilder",
        materials_module="micro_kit_frontier",
        theme="studio",
        rel_glb="SourceAssets/generated/loc_kit/micro_kit_frontier/mkf_padded_booth_table_4m.glb",
        ergonomic_archetype="seated_dining_office_booth",
        registry_symbol="MICRO_KIT_FRONTIER_BY_ID",
        snap_z_min=False,
        uniform_scale=1.00,
    ),
    ErgonomicPropSpec(
        part_id="mkf_crew_bunk_pod_4m",
        kit_dir="micro_kit_frontier",
        module_name="micro_kit_frontier",
        builder_symbol="build_mkf_crew_bunk_pod_4m",
        builder_class="FrontierMicroBuilder",
        materials_module="micro_kit_frontier",
        theme="studio",
        rel_glb="SourceAssets/generated/loc_kit/micro_kit_frontier/mkf_crew_bunk_pod_4m.glb",
        ergonomic_archetype="bed_and_crew_bunk",
        registry_symbol="MICRO_KIT_FRONTIER_BY_ID",
        snap_z_min=False,
        uniform_scale=1.00,
    ),
    ErgonomicPropSpec(
        part_id="arch_kharis_low_table_cushions",
        kit_dir="arch_interior_furniture",
        module_name="arch_interior_furniture_kharis",
        builder_symbol="build_arch_kharis_low_table_cushions",
        builder_class="FrontierMicroBuilder",
        materials_module="micro_kit_frontier",
        theme="frontier_arid",
        rel_glb="SourceAssets/generated/arch_interior_furniture/arch_kharis_low_table_cushions.glb",
        ergonomic_archetype="seated_floor_cushion",
        registry_symbol="ARCH_KHARIS_BUILDERS",
        snap_z_min=True,
        uniform_scale=1.00,
    ),
    ErgonomicPropSpec(
        part_id="arch_bed_double",
        kit_dir="arch_interior_furniture",
        module_name="arch_interior_furniture_meridian",
        builder_symbol="build_arch_bed_double",
        builder_class="FrontierMicroBuilder",
        materials_module="micro_kit_frontier",
        theme="studio",
        rel_glb="SourceAssets/generated/arch_interior_furniture/arch_bed_double.glb",
        ergonomic_archetype="bed_and_crew_bunk",
        registry_symbol="ARCH_MERIDIAN_BUILDERS",
        snap_z_min=True,
        uniform_scale=1.00,
    ),
    ErgonomicPropSpec(
        part_id="arch_bunk_metal_tenement",
        kit_dir="arch_interior_furniture",
        module_name="arch_interior_furniture_meridian",
        builder_symbol="build_arch_bunk_metal_tenement",
        builder_class="FrontierMicroBuilder",
        materials_module="micro_kit_frontier",
        theme="studio",
        rel_glb="SourceAssets/generated/arch_interior_furniture/arch_bunk_metal_tenement.glb",
        ergonomic_archetype="bed_and_crew_bunk",
        registry_symbol="ARCH_MERIDIAN_BUILDERS",
        snap_z_min=True,
        uniform_scale=1.00,
    ),
    ErgonomicPropSpec(
        part_id="mkvm_armored_service_door_intercom_3m",
        kit_dir="micro_kit_vertical_and_maritime",
        module_name="micro_kit_vertical_and_maritime",
        builder_symbol="build_mkvm_armored_service_door_intercom_3m",
        builder_class="VertMaritimeMicroBuilder",
        materials_module="micro_kit_vertical_and_maritime",
        theme="harbor_vertical",
        rel_glb="SourceAssets/generated/loc_kit/micro_kit_vertical_and_maritime/mkvm_armored_service_door_intercom_3m.glb",
        ergonomic_archetype="standing_console_intercom_workbench",
        registry_symbol="VERT_MARITIME_BY_ID",
        snap_z_min=False,
        uniform_scale=1.00,
    ),
    ErgonomicPropSpec(
        part_id="mktr_panoramic_turbolift_car_4m",
        kit_dir="micro_kit_transit_systems",
        module_name="micro_kit_transit_systems",
        builder_symbol="build_mktr_panoramic_turbolift_car_4m",
        builder_class="TransitMicroBuilder",
        materials_module="micro_kit_transit_systems",
        theme="concord_transit",
        rel_glb="SourceAssets/generated/loc_kit/micro_kit_transit_systems/mktr_panoramic_turbolift_car_4m.glb",
        ergonomic_archetype="standing_console_intercom_workbench",
        registry_symbol="TRANSIT_BY_ID",
        snap_z_min=False,
        uniform_scale=1.00,
    ),
    ErgonomicPropSpec(
        part_id="mktr_platform_bench_and_shelter_6m",
        kit_dir="micro_kit_transit_systems",
        module_name="micro_kit_transit_systems",
        builder_symbol="build_mktr_platform_bench_and_shelter_6m",
        builder_class="TransitMicroBuilder",
        materials_module="micro_kit_transit_systems",
        theme="concord_transit",
        rel_glb="SourceAssets/generated/loc_kit/micro_kit_transit_systems/mktr_platform_bench_and_shelter_6m.glb",
        ergonomic_archetype="seated_dining_office_booth",
        registry_symbol="TRANSIT_BY_ID",
        snap_z_min=False,
        uniform_scale=1.00,
    ),
)

ERGONOMIC_SPECS_BY_ID: dict[str, ErgonomicPropSpec] = {
    spec.part_id: spec for spec in ERGONOMIC_REEXPORT_SPECS
}
ERGONOMIC_PART_IDS: tuple[str, ...] = tuple(spec.part_id for spec in ERGONOMIC_REEXPORT_SPECS)


# ---------------------------------------------------------------------------
# Canonical Specifications: 4 Missing Wave 4B & Wave 5A Showcase Sheets
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ShowcaseSheetSpec:
    sheet_id: str
    filename: str
    wave: str
    mount_mode: str
    entries: tuple[tuple[str, str], ...]  # (kit_dir, part_id)

    @property
    def part_ids(self) -> tuple[str, ...]:
        return tuple(pid for _, pid in self.entries)

    @property
    def rel_glbs(self) -> tuple[str, ...]:
        return tuple(
            f"SourceAssets/generated/loc_kit/{kit_dir}/{part_id}.glb"
            for kit_dir, part_id in self.entries
        )

    def abs_glbs(self, project_root: Path = PROJECT) -> list[Path]:
        return [project_root / rel for rel in self.rel_glbs]


SHOWCASE_SHEET_SPECS: tuple[ShowcaseSheetSpec, ...] = (
    ShowcaseSheetSpec(
        sheet_id="wave4b_p2_urban_street",
        filename="wave4b_p2_urban_street.jpg",
        wave="wave4b",
        mount_mode="floating",
        entries=(
            ("urban_street_kit", "urb_side_street_24m"),
            ("urban_street_kit", "urb_shopfront_arcade_24m"),
            ("urban_street_kit", "urb_commercial_galleria_48m"),
            ("urban_street_kit", "urb_back_alley_16m"),
        ),
    ),
    ShowcaseSheetSpec(
        sheet_id="wave4b_p3_groundworks",
        filename="wave4b_p3_groundworks.jpg",
        wave="wave4b",
        mount_mode="floating",
        entries=(
            ("groundworks_kit", "gw_retaining_embankment_wall_16m"),
            ("groundworks_kit", "gw_access_ramp_12m"),
            ("groundworks_kit", "gw_industrial_deckway_16m"),
            ("groundworks_kit", "gw_perimeter_security_fence_12m"),
        ),
    ),
    ShowcaseSheetSpec(
        sheet_id="wave5a_p2_cargo_hub",
        filename="wave5a_p2_cargo_hub.jpg",
        wave="wave5a",
        mount_mode="floating",
        entries=(
            ("cargo_hub_v1", "cg1_automated_container_vault_44m"),
            ("cargo_hub_v1", "cg1_cantilever_port_crane_48m"),
            ("cargo_hub_v1", "cg1_freight_dispatch_tower_38m"),
            ("cargo_hub_v1", "cg1_customs_inspection_arch_28m"),
        ),
    ),
    ShowcaseSheetSpec(
        sheet_id="wave5a_p3_refinery_starport",
        filename="wave5a_p3_refinery_starport.jpg",
        wave="wave5a",
        mount_mode="floating",
        entries=(
            ("refinery_v3", "rf3_smelter_bastion_96m"),
            ("refinery_v3", "rf3_cryo_tank_monolith_32m"),
            ("starport_town_v2", "st2_arcade_townhouse_wide_20m"),
            ("starport_town_v2", "st2_street_skybridge_arcade_16m"),
        ),
    ),
)

SHOWCASE_SHEETS_BY_ID: dict[str, ShowcaseSheetSpec] = {
    s.sheet_id: s for s in SHOWCASE_SHEET_SPECS
}
SHOWCASE_SHEETS_BY_FILENAME: dict[str, ShowcaseSheetSpec] = {
    s.filename: s for s in SHOWCASE_SHEET_SPECS
}


# ---------------------------------------------------------------------------
# Argument Parsing (Handles Blender With & Without `--`, Plus Pure Python)
# ---------------------------------------------------------------------------

def _parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    if argv is None:
        if "--" in sys.argv:
            raw = list(sys.argv[sys.argv.index("--") + 1 :])
        elif bpy is not None:
            raw = []
        else:
            raw = list(sys.argv[1:])
    else:
        raw = list(argv)
        if "--" in raw:
            raw = raw[raw.index("--") + 1 :]

    parser = argparse.ArgumentParser(
        description=(
            "Single-session AWS Blender runner for the 8 ergonomically unified Tier-3 prop "
            "re-exports (scale=1.00) and the 4 missing Wave 4B/5A studio showcase sheets."
        )
    )
    parser.add_argument(
        "--mode",
        choices=("reexport", "sheets", "all"),
        default="all",
        help="Execution mode: 'reexport', 'sheets', or 'all' (default: all).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Offline/online verification mode: validate specs, symbols, and paths without writing files or invoking Blender.",
    )
    parser.add_argument(
        "--parts",
        default="",
        help="Optional comma-separated subset of the 8 ergonomic part IDs to re-export.",
    )
    parser.add_argument(
        "--sheets",
        default="",
        help="Optional comma-separated subset of showcase sheet IDs or filenames to render.",
    )
    parser.add_argument(
        "--sheets-dir",
        default=str(DEFAULT_SHEETS_DIR),
        help=f"Output directory for rendered contact sheets (default: {DEFAULT_SHEETS_DIR}).",
    )
    parser.add_argument(
        "--samples",
        type=int,
        default=24,
        help="Cycles OptiX samples per turntable view for contact sheets (default: 24).",
    )
    parser.add_argument(
        "--max-bytes",
        type=int,
        default=440_000,
        help="Maximum JPEG byte size per showcase contact sheet (default: 440000, < 450 KB).",
    )
    parser.add_argument(
        "--skip-qa",
        action="store_true",
        help="Skip post-export tier3_qa_gate.validate_glbs() verification on re-exported props.",
    )
    parser.add_argument(
        "--no-fail-qa",
        action="store_true",
        help="Log QA gate failures without returning a non-zero exit code.",
    )
    parser.add_argument(
        "--no-strict-glass",
        action="store_true",
        help="Disable strict raw *_glass rejection during QA gating.",
    )
    parser.add_argument(
        "--report-json",
        default="",
        help="Optional output path for structured JSON run report.",
    )
    return parser.parse_args(raw)


# ---------------------------------------------------------------------------
# Pure-Python Symbol & Standards Inspection + Live Builder Resolution
# ---------------------------------------------------------------------------

def load_ergonomic_archetypes(standards_path: Path = ERGONOMIC_STANDARDS_PATH) -> set[str]:
    if not standards_path.is_file():
        return set()
    data = json.loads(standards_path.read_text(encoding="utf-8"))
    return set(data.get("archetypes", {}).keys())


def verify_builder_symbol_ast(spec: ErgonomicPropSpec) -> dict[str, Any]:
    """Verifies via AST (zero Blender needed) that `spec.builder_symbol` and registry exist."""
    mod_path = spec.module_file
    if not mod_path.is_file():
        return {
            "ok": False,
            "module_file": str(mod_path),
            "builder_defined": False,
            "registry_defined": False,
            "error": f"Module file missing: {mod_path}",
        }
    tree = ast.parse(mod_path.read_text(encoding="utf-8"), filename=str(mod_path))
    func_names: set[str] = set()
    assign_names: set[str] = set()
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            func_names.add(node.name)
        elif isinstance(node, ast.Assign):
            for tgt in node.targets:
                if isinstance(tgt, ast.Name):
                    assign_names.add(tgt.id)
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            assign_names.add(node.target.id)

    builder_ok = spec.builder_symbol in func_names
    registry_ok = (spec.registry_symbol is None) or (spec.registry_symbol in assign_names)
    err = None
    if not builder_ok:
        err = f"Function '{spec.builder_symbol}' not found in {mod_path.name}"
    elif not registry_ok:
        err = f"Registry '{spec.registry_symbol}' not found in {mod_path.name}"
    return {
        "ok": builder_ok and registry_ok,
        "module_file": str(mod_path.relative_to(PROJECT)) if mod_path.is_relative_to(PROJECT) else str(mod_path),
        "builder_defined": builder_ok,
        "registry_defined": registry_ok,
        "error": err,
    }


def resolve_builder_callable(spec: ErgonomicPropSpec) -> Callable[[Any], None]:
    """Imports `spec.module_name` and resolves the live callable builder function."""
    mod = importlib.import_module(spec.module_name)
    fn = getattr(mod, spec.builder_symbol, None)
    if not callable(fn):
        raise AttributeError(
            f"Builder symbol '{spec.builder_symbol}' missing or not callable in module '{spec.module_name}'"
        )
    # Cross-check against the module's canonical registry if declared
    if spec.registry_symbol:
        reg = getattr(mod, spec.registry_symbol, None)
        if not isinstance(reg, dict) or spec.part_id not in reg:
            raise KeyError(
                f"Part ID '{spec.part_id}' missing from '{spec.module_name}.{spec.registry_symbol}'"
            )
        entry = reg[spec.part_id]
        reg_fn = entry["builder"] if isinstance(entry, dict) else entry
        if reg_fn is not fn:
            raise ValueError(
                f"Registry mismatch for '{spec.part_id}': "
                f"{spec.module_name}.{spec.registry_symbol}[{spec.part_id!r}] != {spec.builder_symbol}"
            )
    return fn


def _snap_mesh_z_min_to_zero(mesh: Any, eps: float = 0.0005) -> float:
    """Shifts mesh vertices vertically so z_min == 0.0000 m if bevel rounding drifted z_min."""
    if not mesh.vertices:
        return 0.0
    z_min = min(v.co.z for v in mesh.vertices)
    if abs(z_min) > eps:
        for v in mesh.vertices:
            v.co.z -= z_min
        mesh.update()
        return -z_min
    return 0.0


# ---------------------------------------------------------------------------
# Selection Helpers
# ---------------------------------------------------------------------------

def select_ergonomic_specs(parts_arg: str) -> list[ErgonomicPropSpec]:
    if not parts_arg.strip():
        return list(ERGONOMIC_REEXPORT_SPECS)
    requested = [p.strip() for p in parts_arg.split(",") if p.strip()]
    unknown = [p for p in requested if p not in ERGONOMIC_SPECS_BY_ID]
    if unknown:
        raise ValueError(
            f"Unknown ergonomic part_id(s): {unknown}. Expected subset of {list(ERGONOMIC_PART_IDS)}"
        )
    return [ERGONOMIC_SPECS_BY_ID[p] for p in requested]


def select_sheet_specs(sheets_arg: str) -> list[ShowcaseSheetSpec]:
    if not sheets_arg.strip():
        return list(SHOWCASE_SHEET_SPECS)
    requested = [s.strip() for s in sheets_arg.split(",") if s.strip()]
    out: list[ShowcaseSheetSpec] = []
    unknown: list[str] = []
    for token in requested:
        spec = SHOWCASE_SHEETS_BY_ID.get(token) or SHOWCASE_SHEETS_BY_FILENAME.get(token)
        if spec is None:
            unknown.append(token)
        elif spec not in out:
            out.append(spec)
    if unknown:
        valid = [s.filename for s in SHOWCASE_SHEET_SPECS]
        raise ValueError(f"Unknown showcase sheet(s): {unknown}. Expected subset of {valid}")
    return out


# ---------------------------------------------------------------------------
# Offline / Dry-Run Planner
# ---------------------------------------------------------------------------

def run_dry_run(
    *,
    mode: str,
    prop_specs: Sequence[ErgonomicPropSpec],
    sheet_specs: Sequence[ShowcaseSheetSpec],
    sheets_dir: Path,
    samples: int,
    max_bytes: int,
) -> dict[str, Any]:
    archetypes = load_ergonomic_archetypes()
    ok = True

    reexport_plan: list[dict[str, Any]] = []
    batches: dict[tuple[str, str], list[str]] = {}
    if mode in ("reexport", "all"):
        for spec in prop_specs:
            ast_check = verify_builder_symbol_ast(spec)
            archetype_valid = (not archetypes) or (spec.ergonomic_archetype in archetypes)
            scale_valid = abs(spec.uniform_scale - 1.00) <= 1e-6
            item_ok = bool(ast_check["ok"] and archetype_valid and scale_valid)
            if not item_ok:
                ok = False
            batches.setdefault(spec.batch_key, []).append(spec.part_id)
            reexport_plan.append(
                {
                    "part_id": spec.part_id,
                    "kit_dir": spec.kit_dir,
                    "module": spec.module_name,
                    "builder_symbol": spec.builder_symbol,
                    "builder_class": spec.builder_class,
                    "materials_module": spec.materials_module,
                    "theme": spec.theme,
                    "uniform_scale": spec.uniform_scale,
                    "snap_z_min": spec.snap_z_min,
                    "ergonomic_archetype": spec.ergonomic_archetype,
                    "archetype_in_standards": archetype_valid,
                    "out_glb": spec.rel_glb,
                    "existing_glb_present": spec.abs_glb.is_file(),
                    "symbol_check": ast_check,
                    "ok": item_ok,
                }
            )

    sheets_plan: list[dict[str, Any]] = []
    if mode in ("sheets", "all"):
        for sheet in sheet_specs:
            glb_paths = sheet.abs_glbs(PROJECT)
            missing = [
                str(p.relative_to(PROJECT)) for p in glb_paths if not p.is_file()
            ]
            total_bytes = sum(p.stat().st_size for p in glb_paths if p.is_file())
            sheet_ok = len(missing) == 0 and max_bytes <= 450_000
            if not sheet_ok:
                ok = False
            out_jpg = sheets_dir / sheet.filename
            out_rel = (
                str(out_jpg.relative_to(PROJECT))
                if out_jpg.is_relative_to(PROJECT)
                else str(out_jpg)
            )
            sheets_plan.append(
                {
                    "sheet_id": sheet.sheet_id,
                    "filename": sheet.filename,
                    "wave": sheet.wave,
                    "mount_mode": sheet.mount_mode,
                    "out_jpg": out_rel,
                    "samples": samples,
                    "max_bytes": max_bytes,
                    "props": list(sheet.part_ids),
                    "glbs": list(sheet.rel_glbs),
                    "existing_glb_count": len(glb_paths) - len(missing),
                    "missing_glbs": missing,
                    "source_glbs_mb": round(total_bytes / (1024.0 * 1024.0), 2),
                    "ok": sheet_ok,
                }
            )

    print(
        f"[ErgonomicRunner][DRY-RUN] mode={mode} | reexport_props={len(reexport_plan)} "
        f"(batches={len(batches)}) | showcase_sheets={len(sheets_plan)} | ok={ok}",
        flush=True,
    )
    for item in reexport_plan:
        status = "OK" if item["ok"] else "ERR"
        print(
            f"  [REEXPORT:{status}] {item['part_id']:38s} | {item['module']}.{item['builder_symbol']} | "
            f"theme={item['theme']:15s} | scale={item['uniform_scale']:.2f} -> {item['out_glb']}",
            flush=True,
        )
    for item in sheets_plan:
        status = "OK" if item["ok"] else "ERR"
        print(
            f"  [SHEETS:{status}]   {item['filename']:32s} | glbs={item['existing_glb_count']}/{len(item['glbs'])} "
            f"({item['source_glbs_mb']:.2f} MB) | samples={item['samples']} | max_bytes={item['max_bytes']} -> {item['out_jpg']}",
            flush=True,
        )

    return {
        "ok": ok,
        "dry_run": True,
        "mode": mode,
        "single_blender_session": True,
        "reexport_batch_count": len(batches),
        "reexport_batches": [
            {"materials_module": k[0], "theme": k[1], "part_ids": v}
            for k, v in batches.items()
        ],
        "reexport_count": len(reexport_plan),
        "reexport_plan": reexport_plan,
        "sheets_count": len(sheets_plan),
        "sheets_plan": sheets_plan,
    }


# ---------------------------------------------------------------------------
# Live Single-Session Blender Execution: Re-Export 8 Ergonomic Props
# ---------------------------------------------------------------------------

def run_reexport(
    prop_specs: Sequence[ErgonomicPropSpec],
    *,
    skip_qa: bool = False,
    no_fail_qa: bool = False,
    strict_glass: bool = True,
) -> dict[str, Any]:
    if bpy is None:
        raise RuntimeError(
            "--mode reexport requires Blender 5.2.1 (`blender --background --python ...`). "
            "Use --dry-run to validate offline."
        )

    from loc_kit import micro_kit as mk
    from loc_kit.geom import export_glb

    # Group by (materials_module, theme) so each material theme is constructed ONCE per session
    grouped: dict[tuple[str, str], list[ErgonomicPropSpec]] = {}
    for spec in prop_specs:
        grouped.setdefault(spec.batch_key, []).append(spec)

    exported_records: list[dict[str, Any]] = []
    exported_glbs: list[Path] = []
    total_tris = 0
    t0 = time.monotonic()

    with tempfile.TemporaryDirectory(prefix="ergonomic_reexport_") as tmp_root:
        for (mat_mod_name, theme_name), batch_specs in grouped.items():
            bpy.ops.wm.read_factory_settings(use_empty=True)
            mat_mod = importlib.import_module(mat_mod_name)
            mats = mat_mod.build_theme_materials(theme_name)

            for spec in batch_specs:
                builder_fn = resolve_builder_callable(spec)
                builder_cls = getattr(mat_mod, spec.builder_class)

                mb = builder_cls(spec.part_id)
                builder_fn(mb)
                mesh = mb.finish(mats)
                z_shift = _snap_mesh_z_min_to_zero(mesh) if spec.snap_z_min else 0.0

                tris = mk._mesh_tri_count(mesh)
                verts = len(mesh.vertices)
                bmin, bmax = mk._mesh_bounds(mesh)
                size_m = [round(bmax[i] - bmin[i], 4) for i in range(3)]
                mat_names = [m.name for m in mesh.materials if m is not None]
                total_tris += tris

                tmp_obj = bpy.data.objects.new(spec.part_id, mesh)
                # Enforce invariant uniform scale 1.00 (zero non-uniform squashing)
                tmp_obj.scale = (spec.uniform_scale, spec.uniform_scale, spec.uniform_scale)
                bpy.context.scene.collection.objects.link(tmp_obj)

                stage_glb = Path(tmp_root) / f"{spec.part_id}.glb"
                export_glb(tmp_obj, str(stage_glb))

                bpy.data.objects.remove(tmp_obj, do_unlink=True)
                bpy.data.meshes.remove(mesh)

                dst_glb = spec.abs_glb
                dst_glb.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(stage_glb, dst_glb)
                exported_glbs.append(dst_glb)

                rec = {
                    "part_id": spec.part_id,
                    "kit_dir": spec.kit_dir,
                    "module": spec.module_name,
                    "builder_symbol": spec.builder_symbol,
                    "theme": spec.theme,
                    "uniform_scale": spec.uniform_scale,
                    "ergonomic_archetype": spec.ergonomic_archetype,
                    "glb": spec.rel_glb,
                    "bytes": dst_glb.stat().st_size,
                    "tris": tris,
                    "verts": verts,
                    "size_m": size_m,
                    "z_min": round(bmin[2], 4),
                    "z_snap_applied_m": round(z_shift, 5),
                    "material_count": len(mat_names),
                }
                exported_records.append(rec)
                print(
                    f"[ErgonomicReexport] {spec.part_id:38s} | {tris:6,d} tris | "
                    f"size={size_m} | z_min={rec['z_min']:+.4f}m | mats={len(mat_names):2d} | "
                    f"scale={spec.uniform_scale:.2f} -> {spec.rel_glb}",
                    flush=True,
                )

    qa_report: dict[str, Any] | None = None
    qa_ok = True
    if not skip_qa and exported_glbs:
        qa_report = qa.validate_glbs(
            exported_glbs,
            tier="auto",
            mount_mode="ground",
            z_tol=0.008,
            bbox_tol=0.05,
            min_materials=3,
            strict_glass=strict_glass,
        )
        qa_ok = bool(qa_report["ok"]) or no_fail_qa
        print(
            f"[ErgonomicReexport] Tier-3 QA Gate: {qa_report['passed']}/{qa_report['total']} PASSED "
            f"(failed={qa_report['failed']})",
            flush=True,
        )
        for r in qa_report["results"]:
            if not r["passed"]:
                print(
                    f"  [QA FAIL] {r['part_id']}: tris={r['triangles']} (req>={r['min_tris_required']}), "
                    f"z_min={r['z_min']}, size={r['size_zup']}, errors={r['errors']}",
                    flush=True,
                )

    return {
        "ok": qa_ok and len(exported_records) == len(prop_specs),
        "elapsed_s": round(time.monotonic() - t0, 2),
        "exported_count": len(exported_records),
        "total_tris": total_tris,
        "exported": exported_records,
        "qa": qa_report,
    }


# ---------------------------------------------------------------------------
# Live Single-Session Blender Execution: Render 4 Wave 4B/5A Showcase Sheets
# ---------------------------------------------------------------------------

def run_sheets(
    sheet_specs: Sequence[ShowcaseSheetSpec],
    *,
    sheets_dir: Path,
    samples: int = 24,
    max_bytes: int = 440_000,
    strict_glass: bool = True,
) -> dict[str, Any]:
    if bpy is None:
        raise RuntimeError(
            "--mode sheets requires Blender 5.2.1 (`blender --background --python ...`). "
            "Use --dry-run to validate offline."
        )

    sheets_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()
    rendered: list[dict[str, Any]] = []
    all_ok = True

    for sheet in sheet_specs:
        glb_paths = sheet.abs_glbs(PROJECT)
        missing = [str(p.relative_to(PROJECT)) for p in glb_paths if not p.is_file()]
        if missing:
            raise FileNotFoundError(
                f"Missing required GLB(s) for showcase sheet '{sheet.filename}': {missing}"
            )
        out_jpg = sheets_dir / sheet.filename
        t_sheet = time.monotonic()
        res = qa.render_contact_sheet(
            glb_paths,
            out_jpg,
            samples=samples,
            max_bytes=max_bytes,
            qa_kwargs={
                "mount_mode": sheet.mount_mode,
                "strict_glass": strict_glass,
            },
        )
        elapsed_sheet = round(time.monotonic() - t_sheet, 2)
        sheet_bytes = int(res["sheet_bytes"])
        under_450kb = sheet_bytes <= 450_000
        sheet_ok = bool(res["ok"]) and under_450kb
        if not sheet_ok:
            all_ok = False
        rec = {
            "sheet_id": sheet.sheet_id,
            "filename": sheet.filename,
            "wave": sheet.wave,
            "out_jpg": (
                str(out_jpg.relative_to(PROJECT))
                if out_jpg.is_relative_to(PROJECT)
                else str(out_jpg)
            ),
            "bytes": sheet_bytes,
            "kb": round(sheet_bytes / 1024.0, 1),
            "under_450kb": under_450kb,
            "samples": samples,
            "elapsed_s": elapsed_sheet,
            "qa_passed": res["qa"]["passed"],
            "qa_total": res["qa"]["total"],
            "ok": sheet_ok,
        }
        rendered.append(rec)
        print(
            f"[ShowcaseSheets] {sheet.filename:32s} | {rec['kb']:5.1f} KB (<450KB={under_450kb}) | "
            f"QA={rec['qa_passed']}/{rec['qa_total']} | {elapsed_sheet:.1f}s -> {rec['out_jpg']}",
            flush=True,
        )

    return {
        "ok": all_ok and len(rendered) == len(sheet_specs),
        "elapsed_s": round(time.monotonic() - t0, 2),
        "sheets_count": len(rendered),
        "sheets": rendered,
    }


# ---------------------------------------------------------------------------
# Entry Point
# ---------------------------------------------------------------------------

def main(argv: Sequence[str] | None = None) -> int:
    args = _parse_args(argv)
    prop_specs = select_ergonomic_specs(args.parts) if args.mode in ("reexport", "all") else []
    sheet_specs = select_sheet_specs(args.sheets) if args.mode in ("sheets", "all") else []

    sheets_dir = Path(args.sheets_dir)
    if not sheets_dir.is_absolute():
        sheets_dir = PROJECT / sheets_dir

    if args.dry_run:
        payload = run_dry_run(
            mode=args.mode,
            prop_specs=prop_specs,
            sheet_specs=sheet_specs,
            sheets_dir=sheets_dir,
            samples=args.samples,
            max_bytes=args.max_bytes,
        )
    else:
        t_start = time.monotonic()
        reexport_res: dict[str, Any] | None = None
        sheets_res: dict[str, Any] | None = None

        if args.mode in ("reexport", "all"):
            reexport_res = run_reexport(
                prop_specs,
                skip_qa=args.skip_qa,
                no_fail_qa=args.no_fail_qa,
                strict_glass=not args.no_strict_glass,
            )
        if args.mode in ("sheets", "all"):
            sheets_res = run_sheets(
                sheet_specs,
                sheets_dir=sheets_dir,
                samples=args.samples,
                max_bytes=args.max_bytes,
                strict_glass=not args.no_strict_glass,
            )

        ok = True
        if reexport_res is not None and not reexport_res["ok"]:
            ok = False
        if sheets_res is not None and not sheets_res["ok"]:
            ok = False

        payload = {
            "ok": ok,
            "dry_run": False,
            "mode": args.mode,
            "single_blender_session": True,
            "total_elapsed_s": round(time.monotonic() - t_start, 2),
            "reexport": reexport_res,
            "sheets": sheets_res,
        }

    text = json.dumps(payload, indent=2)
    if args.report_json:
        rep_path = Path(args.report_json)
        if not rep_path.is_absolute():
            rep_path = PROJECT / rep_path
        rep_path.parent.mkdir(parents=True, exist_ok=True)
        rep_path.write_text(text + "\n", encoding="utf-8")

    print(text, flush=True)
    return 0 if payload["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
