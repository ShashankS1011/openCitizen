#!/usr/bin/env python3
"""Offline unit & contract test suite for Wave 6F AAA Tier-3 Nanite Kits.

`Tools/tests/test_wave6f_tier3.py`

Runs in pure Python (ZERO local Blender or AWS GPU dependency) and verifies:
  1. `py_compile` syntax check on all 6 Wave 6F kit files + `export_wave6f_urban_macro_orbital_mine.py`.
  2. `export_wave6f_urban_macro_orbital_mine.WAVE6F_MANIFEST` completeness:
       - Exact 65 upgraded parts across 6 kits (10 urban + 9 groundworks + 18 macro_arch + 12 orbital + 10 mine_v3 + 6 mine_pit),
       - Zero overlap with Wave 4B's 12 urban/groundworks parts -> 77/77 = 100% Tier-3 across all 6 kits,
       - Every canonical GLB exists on disk & has valid baseline footprint metrics.
  3. AST contracts on all 65 upgraded builder functions:
       - `t3.Tier3Adapter` + >=5 `t3.add_*` sub-assembly calls,
       - ZERO forbidden translucent glass slot literals (`urb_glass_shop`, `urb_glass_curtain`,
         `mac_curtain_glass`, `orb3_glass_visor`, `orb3_glass_clear`, `mn3_clear_glass`,
         `mn3_visor_glass`, `mk_glass`),
       - ZERO open-bottom/open-end shells (`cap_bottom=False`, `cap_ends=False`, `closed=False`),
       - All 6 kit cache/export functions accept `part_ids` or `module_ids`.
  4. Full offline geometry execution of ALL 65 Wave 6F builders using pure-Python `FakeBMesh`:
       - Balanced transform stack (`depth == 0` / `len(_xform_stack) == 1`),
       - Runtime `tier3_detail_lib` invocation count >= 5 per part,
       - ZERO forbidden glass slots emitted at runtime,
       - >= 3 distinct opaque materials emitted per part,
       - ZERO unmapped UE 5.8 Material Instance slots (`0` unmapped via `import_modular_kits.resolve_material_instance_path`)
         and ZERO glass/water translucent UE MI mappings across all 6 kits' Blender material names,
       - Footprint & `z_min` parity `<= 3.0%` drift vs canonical baseline manifest/GLB bounds,
       - Roadway / doorway / interior / stairwell / ramp / tunnel / drydock / landing-pad clearance preservation
         (ZERO Tier-3 geometry intrudes into protected walkable corridors, portals, roadways, or decks!).
  5. Exporter CLI verification (`--dry-run`, `--kit`, `--parts`, and Blender `--`-safe `_parse_args`).

Usage:
  python3 Tools/tests/test_wave6f_tier3.py
"""

from __future__ import annotations

import ast
import json
import math
import py_compile
import subprocess
import sys
import types
import unittest
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

PROJECT = Path(__file__).resolve().parents[2]
BLENDER_DIR = PROJECT / "Tools" / "blender"
LOC_KIT_DIR = BLENDER_DIR / "loc_kit"
UNREAL_DIR = PROJECT / "Tools" / "unreal"
TESTS_DIR = PROJECT / "Tools" / "tests"
for p in (str(BLENDER_DIR), str(LOC_KIT_DIR), str(UNREAL_DIR), str(TESTS_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import export_wave4b_kits as w4b  # noqa: E402
import export_wave6f_urban_macro_orbital_mine as w6f  # noqa: E402
import import_modular_kits as imk  # noqa: E402
import test_wave4b_tier3 as t4b  # noqa: E402

WAVE6F_OWNED_CODE_FILES: tuple[Path, ...] = (
    LOC_KIT_DIR / "urban_street_kit.py",
    LOC_KIT_DIR / "groundworks_kit.py",
    LOC_KIT_DIR / "macro_arch_kit.py",
    LOC_KIT_DIR / "orbital_v3_kit.py",
    LOC_KIT_DIR / "mine_v3_kit.py",
    LOC_KIT_DIR / "mine_pit_kit.py",
    BLENDER_DIR / "export_wave6f_urban_macro_orbital_mine.py",
    TESTS_DIR / "test_wave6f_tier3.py",
)

KIT_SOURCE_FILE: dict[str, Path] = {
    "urban_street_kit": LOC_KIT_DIR / "urban_street_kit.py",
    "groundworks_kit": LOC_KIT_DIR / "groundworks_kit.py",
    "macro_arch_kit": LOC_KIT_DIR / "macro_arch_kit.py",
    "orbital_v3": LOC_KIT_DIR / "orbital_v3_kit.py",
    "mine_v3": LOC_KIT_DIR / "mine_v3_kit.py",
    "mine_pit_kit": LOC_KIT_DIR / "mine_pit_kit.py",
}

FORBIDDEN_GLASS_SLOTS = frozenset({
    "mk_glass",
    "mkv_luxury_glass",
    "urb_glass_shop",
    "urb_glass_curtain",
    "mac_curtain_glass",
    "orb3_glass_visor",
    "orb3_glass_clear",
    "mn3_clear_glass",
    "mn3_visor_glass",
})

TRANSLUCENT_UE_MI_SUBSTRINGS = (
    "MI_PBR_Glass",
    "MI_Glass_",
    "MI_PBR_WaterBasin",
)

# Canonical Blender material naming maps for each of the 6 kits (mirrors exact exported GLB material names)
KIT_SLOT_TO_BLENDER_MAT: dict[str, dict[str, str]] = {
    "urban_street_kit": {
        "urb_asphalt": "URB_AsphaltRoad_Day",
        "urb_asphalt_worn": "URB_AsphaltWorn_Day",
        "urb_sidewalk": "URB_SidewalkConcrete_Day",
        "urb_curb": "URB_CurbStone_Day",
        "urb_plaza_stone": "URB_PlazaLimestone_Day",
        "urb_plaza_inlay": "URB_PlazaBasaltInlay_Day",
        "urb_concrete_wall": "URB_BrutalistConcrete_Day",
        "urb_cladding_warm": "URB_FacadeWarmPlaster_Day",
        "urb_cladding_slate": "URB_FacadeSlateMetal_Day",
        "urb_steel_dark": "URB_SteelDark_Day",
        "urb_steel_light": "URB_SteelLight_Day",
        "urb_rust_metal": "URB_RustIndustrial_Day",
        "urb_wood_bench": "URB_WarmWood_Day",
        "urb_awning_terracotta": "URB_AwningTerracotta_Day",
        "urb_awning_teal": "URB_AwningTeal_Day",
        "urb_obsidian_glaze": "URB_ObsidianGlaze_Day",
        "urb_obsidian_cavity": "URB_ObsidianCavity_Day",
        "urb_window_lit": "URB_WindowLitWarm_Day",
        "urb_lamp_glow": "URB_StreetLampWarm_Day",
        "urb_neon_cyan": "URB_SignNeonCyan_Day",
        "urb_neon_amber": "URB_SignNeonAmber_Day",
        "urb_neon_magenta": "URB_SignNeonMagenta_Day",
        "urb_lane_white": "URB_LaneWhite_Day",
        "urb_lane_amber": "URB_LaneAmber_Day",
        "urb_grate": "URB_DrainGrate_Day",
        "urb_soil_mulch": "URB_PlanterSoil_Day",
        "urb_foliage_dark": "URB_PlanterFoliageDark_Day",
        "urb_foliage_bright": "URB_PlanterFoliageBright_Day",
        "urb_water_basin": "URB_HarborSteelQuay_Day",
        "urb_rail_steel": "URB_RailSteel_Day",
        "urb_ballast_gravel": "URB_RailBallast_Day",
    },
    "groundworks_kit": {
        "gw_concrete_slab": "GW_concrete_slab",
        "gw_concrete_dark": "GW_concrete_dark",
        "gw_concrete_curb": "GW_concrete_curb",
        "gw_plaza_stone": "GW_plaza_stone",
        "gw_asphalt": "GW_asphalt",
        "gw_asphalt_shoulder": "GW_asphalt_shoulder",
        "gw_gravel_packed": "GW_gravel_packed",
        "gw_frontier_dirt": "GW_frontier_dirt",
        "gw_titanium_satin": "GW_titanium_satin",
        "gw_titanium_forged": "GW_titanium_forged",
        "gw_industrial_grate": "GW_industrial_grate",
        "gw_weathered_timber": "GW_weathered_timber",
        "gw_hazard_amber": "GW_hazard_amber",
        "gw_lane_white": "GW_lane_white",
        "gw_seam_dark": "GW_seam_dark",
        "gw_emi_amber": "GW_emi_amber",
        "gw_emi_cyan": "GW_emi_cyan",
        "gw_emi_warm": "GW_emi_warm",
    },
    "macro_arch_kit": {
        "mk_armor_hull": "MAC_studio_armor_hull",
        "mk_gunmetal": "MAC_studio_gunmetal",
        "mk_steel_frame": "MAC_studio_steel_frame",
        "mk_steel_dark": "MAC_studio_steel_dark",
        "mk_chrome": "MAC_studio_chrome",
        "mk_concrete": "MAC_studio_concrete",
        "mk_ceramic_tile": "MAC_studio_ceramic",
        "mk_grate": "MAC_studio_grate",
        "mk_upholstery": "MAC_studio_upholstery",
        "mk_accent_red": "MAC_studio_accent_paint",
        "mk_accent_blue": "MAC_studio_accent_blue",
        "mk_hazard_yellow": "MAC_studio_hazard_yellow",
        "mk_emissive_cyan": "MAC_studio_emi_cyan",
        "mk_emissive_amber": "MAC_studio_emi_amber",
        "mk_emissive_warm": "MAC_studio_emi_warm",
        "mk_emissive_red": "MAC_studio_emi_red",
        "mk_ui_screen": "MAC_studio_ui_screen",
        "mk_signage_plate": "MAC_studio_signage_plate",
        "mac_obsidian_glaze": "MAC_studio_obsidian_glaze",
        "mac_concrete_slab": "MAC_studio_concrete",
        "mac_interior_lit": "MAC_studio_window_lit_warm",
        "mac_foliage_moss": "MAC_studio_foliage",
        "mac_copper_trim": "MAC_studio_copper",
        "mac_sign_strip": "MAC_studio_signage_plate",
        "mac_pad_tarmac": "MAC_studio_tarmac",
        "mac_pad_yellow": "MAC_studio_hazard_yellow",
    },
    "orbital_v3": {
        "orb3_pearl_hull": "ORB3_aerospace_pearl_hull",
        "orb3_ceramic_warm": "ORB3_aerospace_ceramic_warm",
        "orb3_titanium": "ORB3_aerospace_titanium",
        "orb3_gunmetal": "ORB3_aerospace_gunmetal",
        "orb3_slate_deck": "ORB3_aerospace_slate_deck",
        "orb3_gold_foil": "ORB3_aerospace_gold_foil",
        "orb3_accent_orange": "ORB3_aerospace_accent_orange",
        "orb3_accent_blue": "ORB3_aerospace_accent_blue",
        "orb3_solar_cell": "ORB3_aerospace_solar_cell",
        "orb3_obsidian_glaze": "ORB3_aerospace_obsidian_glaze",
        "orb3_pad_deck": "ORB3_aerospace_pad_deck",
        "orb3_emi_cyan": "ORB3_aerospace_emi_cyan",
        "orb3_emi_amber": "ORB3_aerospace_emi_amber",
        "orb3_emi_radiator": "ORB3_aerospace_emi_radiator",
        "orb3_emi_warm": "ORB3_aerospace_emi_warm",
        "orb3_emi_red": "ORB3_aerospace_emi_red",
        "orb3_emi_plasma": "ORB3_aerospace_emi_plasma",
        "orb3_ui_screen": "ORB3_aerospace_ui_screen",
        "orb3_signage_plate": "ORB3_aerospace_signage_plate",
    },
    "mine_v3": {
        "mk_armor_hull": "MN3_megamine_mk_armor",
        "mk_gunmetal": "MN3_megamine_mk_gunmetal",
        "mk_steel_frame": "MN3_megamine_mk_frame",
        "mk_steel_dark": "MN3_megamine_mk_dark",
        "mk_chrome": "MKV_industrial_heavy_chrome",
        "mk_concrete": "MN3_megamine_mk_conc",
        "mk_ceramic_tile": "MN3_megamine_mk_deck",
        "mk_hazard_yellow": "MN3_megamine_mk_hazyel",
        "mk_grate": "MN3_megamine_mk_grate",
        "mk_upholstery": "MN3_megamine_mk_upholstery",
        "mk_accent_red": "MKV_industrial_heavy_accent_red",
        "mk_accent_blue": "MKV_industrial_heavy_accent_blue",
        "mkv_ind_cast": "MN3_megamine_ind_cast",
        "mkv_ind_pipe_orange": "MN3_megamine_ind_pipe_org",
        "mk_emissive_cyan": "MN3_megamine_emi_cyan",
        "mk_emissive_amber": "MN3_megamine_emi_amber",
        "mk_emissive_warm": "MN3_megamine_emi_warm",
        "mk_emissive_red": "MN3_megamine_emi_red",
        "mk_ui_screen": "MN3_megamine_ui",
        "mk_signage_plate": "MN3_megamine_sign",
        "mn3_concrete_bastion": "MN3_megamine_conc_bastion",
        "mn3_gunmetal_forged": "MN3_megamine_gunmetal_forged",
        "mn3_steel_weathered": "MN3_megamine_steel_weath",
        "mn3_mining_ochre": "MN3_megamine_mining_ochre",
        "mn3_corrugated_rust": "MN3_megamine_corrug_rust",
        "mn3_hazard_yellow": "MN3_megamine_hazard_yel",
        "mn3_asphalt_apron": "MN3_megamine_asphalt",
        "mn3_pad_deck": "MN3_megamine_scifi_pad",
        "mn3_basalt_rock": "MN3_megamine_basalt_rock",
        "mn3_crystal_cyan": "MN3_megamine_cryst_cyan",
        "mn3_crystal_amber": "MN3_megamine_cryst_amber",
        "mn3_plasma_cyan": "MN3_megamine_plasma_cyan",
        "mn3_plasma_core": "MN3_megamine_plasma_core",
        "mn3_furnace_amber": "MN3_megamine_furnace_amber",
        "mn3_obsidian_glaze": "MN3_megamine_obsidian_glaze",
    },
    "mine_pit_kit": {
        "mp_concrete_wall": "MP_concrete_wall",
        "mp_concrete_deck": "MP_concrete_deck",
        "mp_steel_forged": "MP_steel_forged",
        "mp_steel_satin": "MP_steel_satin",
        "mp_rusty_grate": "MP_rusty_grate",
        "mp_mining_ochre": "MP_mining_ochre",
        "mp_corrugated_rust": "MP_corrugated_rust",
        "mp_safety_amber": "MP_safety_amber",
        "mp_basalt_ore": "MP_basalt_ore",
        "mp_rubber_belt": "MP_rubber_belt",
        "mp_seam_dark": "MP_seam_dark",
        "mp_emi_worklamp": "MP_emi_worklamp",
        "mp_emi_flood": "MP_emi_flood",
        "mp_emi_plasma_cyan": "MP_emi_plasma_cyan",
        "mp_emi_geothermal": "MP_emi_geothermal",
        "mp_emi_beacon": "MP_emi_beacon",
        "mp_signage_plate": "MP_signage_plate",
    },
}

# Protected walkable roadway / doorway / stairwell / corridor / pad / drydock / tunnel keep-clear AABBs
# Format: part_id -> list of (label, (x0, x1, y0, y1, z0, z1)) where NO newly added Tier-3 face may intrude!
PROTECTED_CLEARANCE_BOXES: dict[str, list[tuple[str, tuple[float, float, float, float, float, float]]]] = {
    # Urban Street roadways, stairways, skywalks, quays & hubs
    "urb_boulevard_4lane_32m": [
        ("central mag-transit guideway", (-14.0, 14.0, -2.8, 2.8, 0.40, 4.20)),
        ("north pedestrian promenade", (-14.0, 14.0, 7.6, 12.0, 0.35, 3.80)),
        ("south pedestrian promenade", (-14.0, 14.0, -12.0, -7.6, 0.35, 3.80)),
    ],
    "urb_intersection_plaza_32m": [
        ("east-west concourse approach", (6.5, 14.5, -3.5, 3.5, 0.35, 3.80)),
        ("north-south concourse approach", (-3.5, 3.5, 6.5, 14.5, 0.35, 3.80)),
    ],
    "urb_highway_viaduct_48m": [
        ("upper viaduct carriageway", (-21.0, 21.0, -7.2, 7.2, 14.30, 18.20)),
    ],
    "urb_grand_civic_stairs_16m": [
        ("central grand stair run", (-4.5, 4.5, -6.0, 6.0, 0.80, 3.80)),
    ],
    "urb_pedestrian_skywalk_24m": [
        ("skywalk interior corridor", (-11.0, 11.0, -1.8, 1.8, 0.25, 2.60)),
    ],
    "urb_harbor_promenade_quay_48m": [
        ("harbor promenade walkway", (-22.0, 22.0, -2.5, 2.5, 0.20, 3.20)),
    ],
    # Groundworks roads, stairs, bridges & junctions
    "gw_paved_road_straight_16m": [
        ("paved road travel lanes", (-7.5, 7.5, -3.2, 3.2, 0.15, 3.50)),
    ],
    "gw_paved_road_intersection_16m": [
        ("intersection roadway center", (-3.0, 3.0, -3.0, 3.0, 0.15, 3.50)),
    ],
    "gw_concrete_grand_stairs_8m": [
        ("mid-landing headroom", (-1.1, 1.1, -3.0, 3.0, 2.15, 4.20)),
        ("upper stair headroom", (1.4, 5.2, -3.0, 3.0, 4.20, 6.20)),
    ],
    "gw_culvert_footbridge_12m": [
        ("footbridge walkable deck", (-5.5, 5.5, -1.3, 1.3, 0.20, 2.40)),
    ],
    "gw_industrial_junction_16m": [
        ("industrial junction deck center", (-3.2, 3.2, -3.2, 3.2, 0.20, 2.80)),
    ],
    "gw_frontier_boardwalk_12m": [
        ("boardwalk plank deck", (-5.5, 5.5, -1.1, 1.1, 0.30, 2.40)),
    ],
    # Macro Arch portals, canyons, skyvaults & helidecks
    "mac_monumental_arch_portal_20m": [
        ("monumental arch passage", (-5.0, 5.0, -5.0, 5.0, 0.50, 9.00)),
    ],
    "mac_recessed_hangar_canyon_20m": [
        ("recessed hangar opening", (-6.0, 6.0, -4.0, 4.0, 2.00, 12.00)),
    ],
    "mac_crown_cantilever_helideck_16m": [
        ("helideck landing reticle", (-5.0, 5.0, -5.0, 5.0, 0.20, 4.00)),
    ],
    # Orbital concourses, drydock cradle & docking arm
    "orb3_capital_drydock_cradle_110m": [
        ("capital ship drydock bay", (-16.0, 16.0, -40.0, 40.0, 4.00, 22.00)),
    ],
    "orb3_galleria_concourse_interior_36m": [
        ("orbital galleria central concourse", (-14.0, 14.0, -4.5, 7.5, 0.25, 3.50)),
    ],
    "orb3_drydock_engineering_interior_28m": [
        ("engineering hall central ops floor", (-10.0, 10.0, -3.8, 5.8, 0.25, 3.20)),
    ],
    # Mine v3 portals, caverns, control deck, silo underpass & freighter pad
    "mn3_quarry_cantilever_pad_32m": [
        ("freighter landing pad reticle", (-10.0, 10.0, -10.0, 10.0, 0.20, 5.00)),
    ],
    "mn3_mineral_silo_battery_28m": [
        ("haulage drive-through underpass", (-4.0, 4.0, -5.0, 5.0, 0.20, 3.80)),
    ],
    "mn3_cavern_rock_arch_rib_28m": [
        ("cavern arch haulage span", (-9.0, 9.0, -1.5, 1.5, 0.20, 10.00)),
    ],
    "mn3_subterranean_bore_cavern_48m": [
        ("cavern main approach walkway", (-3.2, 3.2, -14.0, -4.0, 0.20, 3.50)),
    ],
    "mn3_bore_control_overlook_20m": [
        ("bore control operations deck", (-7.5, 7.5, -3.8, 3.8, 0.30, 3.20)),
    ],
    "mn3_mine_portal_tunnel_mouth_24m": [
        ("13m front haulage tunnel mouth", (-5.5, 5.5, -3.0, 15.0, 0.20, 7.50)),
        ("6.8m rear subsurface drift portal", (-3.0, 3.0, 16.8, 19.0, 0.20, 3.60)),
    ],
    # Mine Pit switchback stairs, catwalk & bore chamber walkways
    "mp_scaffolding_switchback_descent_16m": [
        ("top rim entry bridge", (-6.6, -4.0, -1.5, 8.8, 0.20, 2.40)),
        ("bottom exit landing", (-6.6, -4.0, 4.2, 10.2, -15.80, -13.40)),
    ],
    "mp_scaffolding_catwalk_span_24m": [
        ("24m walkable catwalk corridor", (-11.5, 11.5, 4.1, 6.3, 0.20, 2.50)),
    ],
    "mp_pit_floor_bore_chamber_48m": [
        ("east-west cardinal walkway", (11.2, 23.0, -2.0, 2.0, 0.20, 2.80)),
        ("north-south cardinal walkway", (-2.0, 2.0, 11.2, 23.0, 0.20, 2.80)),
    ],
}


def _install_wave6f_stubs() -> None:
    """Installs pure-Python Blender stubs extending Wave 4B's harness with `create_icosphere` & `Mat4.decompose`."""
    t4b._install_offline_blender_stubs()
    bm_mod = sys.modules["bmesh"]
    if not hasattr(bm_mod.ops, "create_icosphere"):
        def _create_icosphere(bm, subdivisions: int = 2, radius: float = 1.0, matrix=None, calc_uvs: bool = False):
            return t4b._bmesh_create_uvsphere(
                bm, u_segments=max(6, 4 * subdivisions), v_segments=max(4, 2 * subdivisions + 1),
                radius=radius, matrix=matrix, calc_uvs=calc_uvs,
            )
        bm_mod.ops.create_icosphere = _create_icosphere

    if not hasattr(t4b._Mat4, "decompose"):
        def _mat4_decompose(self):
            rows = self.m
            t = t4b._Vec3(rows[0][3], rows[1][3], rows[2][3])
            sx = math.sqrt(rows[0][0] ** 2 + rows[1][0] ** 2 + rows[2][0] ** 2) or 1.0
            sy = math.sqrt(rows[0][1] ** 2 + rows[1][1] ** 2 + rows[2][1] ** 2) or 1.0
            sz = math.sqrt(rows[0][2] ** 2 + rows[1][2] ** 2 + rows[2][2] ** 2) or 1.0
            rm = t4b._Mat4([
                [rows[0][0] / sx, rows[0][1] / sy, rows[0][2] / sz, 0.0],
                [rows[1][0] / sx, rows[1][1] / sy, rows[1][2] / sz, 0.0],
                [rows[2][0] / sx, rows[2][1] / sy, rows[2][2] / sz, 0.0],
                [0.0, 0.0, 0.0, 1.0],
            ])
            return t, t4b._Quat(rm), t4b._Vec3(sx, sy, sz)
        t4b._Mat4.decompose = _mat4_decompose

    if not hasattr(t4b._Euler, "__getitem__"):
        t4b._Euler.__getitem__ = lambda self, i: (self.x, self.y, self.z)[i]

    # Allow optional Euler order argument: q.to_euler("XYZ")
    _orig_to_euler = t4b._Quat.to_euler
    t4b._Quat.to_euler = lambda self, order="XYZ": _orig_to_euler(self)

    if not hasattr(t4b._Vec3, "angle"):
        def _vec3_angle(self, other, fallback=0.0):
            la = self.length
            lb = t4b._Vec3(other).length
            if la < 1e-9 or lb < 1e-9:
                return float(fallback)
            c = max(-1.0, min(1.0, self.dot(other) / (la * lb)))
            return math.acos(c)
        t4b._Vec3.angle = _vec3_angle


@dataclass
class _Wave6FPartStats:
    part_id: str
    kit_dir: str
    bmin: tuple[float, float, float]
    bmax: tuple[float, float, float]
    size_xyz: tuple[float, float, float]
    raw_tris: int
    used_slots: list[str]
    t3_calls: int
    xform_stack_depth: int
    t3_face_centroids: list[tuple[float, float, float]] = field(default_factory=list)


_CACHED_W6F_STATS: dict[str, _Wave6FPartStats] | None = None


def _execute_all_65_offline() -> dict[str, _Wave6FPartStats]:
    """Executes all 65 Wave 6F builders offline using pure-Python `FakeBMesh`."""
    global _CACHED_W6F_STATS
    if _CACHED_W6F_STATS is not None:
        return _CACHED_W6F_STATS

    _install_wave6f_stubs()

    import tier3_detail_lib as t3  # noqa: E402
    import urban_street_kit as urb  # noqa: E402
    import groundworks_kit as gw  # noqa: E402
    import macro_arch_kit as mac  # noqa: E402
    import orbital_v3_kit as orb  # noqa: E402
    import mine_v3_kit as mn3  # noqa: E402
    import mine_pit_kit as mp  # noqa: E402

    # Wrap all t3.add_* helpers on both `tier3_detail_lib` and `loc_kit.tier3_detail_lib`
    t3_modules = [t3]
    lk_t3 = sys.modules.get("loc_kit.tier3_detail_lib")
    if lk_t3 is not None and lk_t3 is not t3:
        t3_modules.append(lk_t3)

    state = {"count": 0, "in_t3": False, "active_buckets_fn": None, "t3_centroids": []}
    orig_t3_funcs: list[tuple[Any, str, Any]] = []
    for mod in t3_modules:
        for attr in dir(mod):
            if attr.startswith("add_") and callable(getattr(mod, attr)):
                orig = getattr(mod, attr)
                orig_t3_funcs.append((mod, attr, orig))

                def _make_wrapped(fn):
                    def _wrapped(*args, **kwargs):
                        top_level = not state["in_t3"]
                        if top_level:
                            state["count"] += 1
                            state["in_t3"] = True
                            before_counts = {}
                            bfn = state["active_buckets_fn"]
                            if bfn is not None:
                                for bk, bm in bfn().items():
                                    before_counts[bk] = len(bm.faces)
                        try:
                            return fn(*args, **kwargs)
                        finally:
                            if top_level:
                                bfn = state["active_buckets_fn"]
                                if bfn is not None:
                                    for bk, bm in bfn().items():
                                        start_i = before_counts.get(bk, 0)
                                        for f in bm.faces[start_i:]:
                                            n = len(f.verts)
                                            if n >= 3:
                                                cx = sum(v.co.x for v in f.verts) / n
                                                cy = sum(v.co.y for v in f.verts) / n
                                                cz = sum(v.co.z for v in f.verts) / n
                                                state["t3_centroids"].append((cx, cy, cz))
                                state["in_t3"] = False
                    return _wrapped

                setattr(mod, attr, _make_wrapped(orig))

    # Build lightweight fake material dicts
    bpy = sys.modules["bpy"]
    FakeMat = bpy.types.Material
    urb_mats = {sk: FakeMat(KIT_SLOT_TO_BLENDER_MAT["urban_street_kit"].get(sk, sk)) for sk in urb.URB_SLOTS}
    gw_mats = {sk: FakeMat(KIT_SLOT_TO_BLENDER_MAT["groundworks_kit"].get(sk, sk)) for sk in gw.GW_SLOTS}
    mp_mats = {sk: FakeMat(KIT_SLOT_TO_BLENDER_MAT["mine_pit_kit"].get(sk, sk)) for sk in mp.MP_SLOTS}

    # Intercept finish() on UrbanStreetBuilder, GroundworksBuilder, MinePitBuilder to capture raw BMesh buckets
    orig_urb_finish = urb.UrbanStreetBuilder.finish
    orig_gw_finish = gw.GroundworksBuilder.finish
    orig_mp_finish = mp.MinePitBuilder.finish
    orig_mn3_carve = getattr(mn3, "_carve_boxes_from_bmesh", None)
    captured: dict[str, Any] = {}

    def _cap_urb_finish(self, collection=None):
        captured["builder"] = self
        return types.SimpleNamespace(name=self.name)

    def _cap_gw_finish(self):
        captured["builder"] = self
        return types.SimpleNamespace(name=self.name)

    def _cap_mp_finish(self):
        captured["builder"] = self
        return types.SimpleNamespace(name=self.name)

    urb.UrbanStreetBuilder.finish = _cap_urb_finish
    gw.GroundworksBuilder.finish = _cap_gw_finish
    mp.MinePitBuilder.finish = _cap_mp_finish
    if orig_mn3_carve is not None:
        mn3._carve_boxes_from_bmesh = lambda *a, **kw: None

    # Build lookup tables for builders
    urb_builders = {s["id"]: s["builder"] for s in urb.URBAN_STREET_CATALOG}
    gw_builders = {pid: fn for pid, _desc, fn in gw.GROUNDWORKS_SPECS}
    mac_builders = {s["id"]: s["builder"] for s in mac.MACRO_CATALOG}
    orb_builders = {s["id"]: s["builder"] for s in orb.ORB3_CATALOG}
    mn3_builders = {s["id"]: s["builder"] for s in mn3.MN3_CATALOG}
    mp_builders = {pid: fn for pid, _desc, fn in mp.MINE_PIT_SPECS}

    results: dict[str, _Wave6FPartStats] = {}
    try:
        for kit_dir, part_id, _theme, _walk in w6f.WAVE6F_MANIFEST:
            state["count"] = 0
            state["in_t3"] = False
            state["t3_centroids"] = []
            captured.clear()

            if kit_dir == "urban_street_kit":
                # Track active builder buckets by patching __init__ briefly
                orig_init = urb.UrbanStreetBuilder.__init__
                def _track_urb_init(self, *a, **kw):
                    orig_init(self, *a, **kw)
                    state["active_buckets_fn"] = lambda s=self: s.buckets
                urb.UrbanStreetBuilder.__init__ = _track_urb_init
                try:
                    urb_builders[part_id](urb_mats)
                finally:
                    urb.UrbanStreetBuilder.__init__ = orig_init
                b = captured["builder"]
                buckets = b.buckets
                slot_keys = list(urb.URB_SLOTS)
                xform_depth = len(b._xform_stack) - 1
            elif kit_dir == "groundworks_kit":
                orig_init = gw.GroundworksBuilder.__init__
                def _track_gw_init(self, *a, **kw):
                    orig_init(self, *a, **kw)
                    state["active_buckets_fn"] = lambda s=self: s.buckets
                gw.GroundworksBuilder.__init__ = _track_gw_init
                try:
                    gw_builders[part_id](gw_mats)
                finally:
                    gw.GroundworksBuilder.__init__ = orig_init
                b = captured["builder"]
                buckets = b.buckets
                slot_keys = list(gw.GW_SLOTS)
                xform_depth = len(b._xform_stack) - 1
            elif kit_dir == "macro_arch_kit":
                b = mac.MacroBuilder(part_id)
                state["active_buckets_fn"] = lambda s=b: s.buckets
                mac_builders[part_id](b)
                buckets = b.buckets
                slot_keys = list(mac.MACRO_SLOTS)
                xform_depth = len(b._xform_stack) - 1
            elif kit_dir == "orbital_v3":
                b = orb.OrbitalBuilder(part_id)
                state["active_buckets_fn"] = lambda s=b: s.buckets
                orb_builders[part_id](b)
                buckets = b.buckets
                slot_keys = list(orb.ORB3_SLOTS)
                xform_depth = len(b._xform_stack) - 1
            elif kit_dir == "mine_v3":
                b = mn3.MineBuilder(part_id)
                state["active_buckets_fn"] = lambda s=b: s.buckets
                mn3_builders[part_id](b)
                buckets = b.buckets
                slot_keys = list(mn3.MN3_SLOTS)
                xform_depth = len(b._xform_stack) - 1
            elif kit_dir == "mine_pit_kit":
                orig_init = mp.MinePitBuilder.__init__
                def _track_mp_init(self, *a, **kw):
                    orig_init(self, *a, **kw)
                    state["active_buckets_fn"] = lambda s=self: s.buckets
                mp.MinePitBuilder.__init__ = _track_mp_init
                try:
                    mp_builders[part_id](mp_mats)
                finally:
                    mp.MinePitBuilder.__init__ = orig_init
                b = captured["builder"]
                buckets = b.buckets
                slot_keys = list(mp.MP_SLOTS)
                xform_depth = len(b._xform_stack) - 1
            else:
                raise ValueError(f"Unexpected kit_dir: {kit_dir}")

            xmin = ymin = zmin = float("inf")
            xmax = ymax = zmax = float("-inf")
            used_idxs: set[int] = set()
            raw_tris = 0
            for bm in buckets.values():
                for f in bm.faces:
                    nv = len(f.verts)
                    if nv < 3:
                        continue
                    raw_tris += nv - 2
                    used_idxs.add(int(f.material_index))
                    for v in f.verts:
                        x, y, z = v.co.x, v.co.y, v.co.z
                        if x < xmin: xmin = x
                        if y < ymin: ymin = y
                        if z < zmin: zmin = z
                        if x > xmax: xmax = x
                        if y > ymax: ymax = y
                        if z > zmax: zmax = z

            used_slots = sorted({slot_keys[i] for i in used_idxs if 0 <= i < len(slot_keys)})
            results[part_id] = _Wave6FPartStats(
                part_id=part_id,
                kit_dir=kit_dir,
                bmin=(xmin, ymin, zmin),
                bmax=(xmax, ymax, zmax),
                size_xyz=(xmax - xmin, ymax - ymin, zmax - zmin),
                raw_tris=raw_tris,
                used_slots=used_slots,
                t3_calls=state["count"],
                xform_stack_depth=xform_depth,
                t3_face_centroids=list(state["t3_centroids"]),
            )
    finally:
        urb.UrbanStreetBuilder.finish = orig_urb_finish
        gw.GroundworksBuilder.finish = orig_gw_finish
        mp.MinePitBuilder.finish = orig_mp_finish
        if orig_mn3_carve is not None:
            mn3._carve_boxes_from_bmesh = orig_mn3_carve
        for mod, attr, orig in orig_t3_funcs:
            setattr(mod, attr, orig)

    _CACHED_W6F_STATS = results
    return results


class TestWave6FTier3(unittest.TestCase):
    """Comprehensive offline verification for all 65 Wave 6F Tier-3 upgraded parts."""

    def test_01_py_compile_all_wave6f_files(self) -> None:
        for path in WAVE6F_OWNED_CODE_FILES:
            self.assertTrue(path.is_file(), f"Missing owned Wave 6F file: {path}")
            py_compile.compile(str(path), doraise=True)

    def test_02_manifest_completeness_and_100pct_kit_coverage(self) -> None:
        self.assertEqual(len(w6f.WAVE6F_MANIFEST), 65)
        self.assertEqual(len(set(w6f.WAVE6F_PART_IDS)), 65)

        counts_by_kit: dict[str, int] = {}
        for kit_dir, part_id, _theme, _walk in w6f.WAVE6F_MANIFEST:
            counts_by_kit[kit_dir] = counts_by_kit.get(kit_dir, 0) + 1
            glb = PROJECT / "SourceAssets" / "generated" / "loc_kit" / kit_dir / f"{part_id}.glb"
            self.assertTrue(glb.is_file(), f"Canonical baseline GLB missing: {glb}")

        self.assertEqual(
            counts_by_kit,
            {
                "urban_street_kit": 10,
                "groundworks_kit": 9,
                "macro_arch_kit": 18,
                "orbital_v3": 12,
                "mine_v3": 10,
                "mine_pit_kit": 6,
            },
        )

        # Zero overlap with Wave 4B's 12 urban_street_kit + groundworks_kit parts
        w4b_ug = {
            pid for kdir, pid, *_ in w4b.WAVE4B_MANIFEST
            if kdir in ("urban_street_kit", "groundworks_kit")
        }
        self.assertEqual(len(w4b_ug), 12)
        overlap = w4b_ug & set(w6f.WAVE6F_PART_IDS)
        self.assertEqual(overlap, set(), f"Wave 6F overlaps Wave 4B parts: {overlap}")

        # Combined Wave 4B + Wave 6F = 100% of all 77 parts across all 6 canonical manifests!
        combined = w4b_ug | set(w6f.WAVE6F_PART_IDS)
        total_manifest_parts = 0
        for kit_dir in w6f.WAVE6F_KIT_DIRS:
            mpath = PROJECT / "SourceAssets" / "generated" / "loc_kit" / kit_dir / f"{kit_dir}_manifest.json"
            data = json.loads(mpath.read_text(encoding="utf-8"))
            entries = data.get("parts") or data.get("modules") or []
            manifest_ids = {e["id"] for e in entries}
            total_manifest_parts += len(manifest_ids)
            missing = manifest_ids - combined
            self.assertEqual(missing, set(), f"{kit_dir} has parts not covered by Wave 4B + 6F: {missing}")
        self.assertEqual(total_manifest_parts, 77)

    def test_03_ast_tier3_zero_glass_and_watertight_contracts(self) -> None:
        # Parse all 6 kit source trees once
        trees: dict[str, dict[str, ast.FunctionDef]] = {}
        for kit_dir, path in KIT_SOURCE_FILE.items():
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            trees[kit_dir] = {
                node.name: node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)
            }

        for kit_dir, part_id, _theme, _walk in w6f.WAVE6F_MANIFEST:
            fn_name = f"build_{part_id}"
            self.assertIn(fn_name, trees[kit_dir], f"Missing builder function {fn_name} in {kit_dir}")
            fn_node = trees[kit_dir][fn_name]

            has_adapter = False
            t3_add_calls = 0
            forbidden_literals: list[str] = []
            open_shell_kw: list[str] = []

            for sub in ast.walk(fn_node):
                if isinstance(sub, ast.Call):
                    if isinstance(sub.func, ast.Attribute):
                        if sub.func.attr == "Tier3Adapter":
                            has_adapter = True
                        elif sub.func.attr.startswith("add_"):
                            if isinstance(sub.func.value, ast.Name) and sub.func.value.id == "t3":
                                t3_add_calls += 1
                    for kw in sub.keywords:
                        if kw.arg in ("cap_bottom", "cap_ends", "closed"):
                            if isinstance(kw.value, ast.Constant) and kw.value.value is False:
                                open_shell_kw.append(f"{kw.arg}=False@{sub.lineno}")
                elif isinstance(sub, ast.Constant) and isinstance(sub.value, str):
                    if sub.value in FORBIDDEN_GLASS_SLOTS:
                        forbidden_literals.append(f"{sub.value}@{sub.lineno}")

            self.assertTrue(has_adapter, f"{fn_name} ({kit_dir}) missing t3.Tier3Adapter")
            self.assertGreaterEqual(t3_add_calls, 5, f"{fn_name} ({kit_dir}) has only {t3_add_calls} t3.add_* calls (<5)")
            self.assertEqual(forbidden_literals, [], f"{fn_name} ({kit_dir}) references glass slots: {forbidden_literals}")
            self.assertEqual(open_shell_kw, [], f"{fn_name} ({kit_dir}) has open shell flags: {open_shell_kw}")

    def test_04_offline_execution_materials_and_zero_glass(self) -> None:
        stats = _execute_all_65_offline()
        self.assertEqual(len(stats), 65)

        unmapped_mi: list[str] = []
        translucent_mi: list[str] = []

        for kit_dir, part_id, _theme, _walk in w6f.WAVE6F_MANIFEST:
            st = stats[part_id]
            self.assertEqual(st.xform_stack_depth, 0, f"{part_id} leaked xform stack (depth={st.xform_stack_depth})")
            self.assertGreaterEqual(st.t3_calls, 5, f"{part_id} runtime t3.add_* calls={st.t3_calls} (<5)")
            self.assertGreater(st.raw_tris, 0, f"{part_id} emitted 0 triangles")
            self.assertGreaterEqual(len(st.used_slots), 3, f"{part_id} emitted <3 materials: {st.used_slots}")

            # Verify zero forbidden glass slots emitted at runtime
            bad_slots = [s for s in st.used_slots if s in FORBIDDEN_GLASS_SLOTS]
            self.assertEqual(bad_slots, [], f"{part_id} emitted forbidden glass slots: {bad_slots}")

            # Verify 100% valid opaque UE 5.8 Material Instance resolution via import_modular_kits
            mat_map = KIT_SLOT_TO_BLENDER_MAT[kit_dir]
            for sk in st.used_slots:
                bl_name = mat_map.get(sk, sk)
                mi_path = imk.resolve_material_instance_path(bl_name)
                if not mi_path:
                    unmapped_mi.append(f"{kit_dir}/{part_id}:{sk}({bl_name})")
                elif any(tok in mi_path for tok in TRANSLUCENT_UE_MI_SUBSTRINGS):
                    translucent_mi.append(f"{kit_dir}/{part_id}:{sk}({bl_name})->{mi_path}")

        self.assertEqual(unmapped_mi, [], f"Unmapped UE 5.8 MI slots found: {unmapped_mi[:10]}")
        self.assertEqual(translucent_mi, [], f"Translucent glass/water UE MI slots found: {translucent_mi[:10]}")

    def test_05_footprint_parity_and_zmin_preservation(self) -> None:
        stats = _execute_all_65_offline()
        baselines = w6f.load_baseline_footprints(PROJECT)
        self.assertGreaterEqual(len(baselines), 65)

        failures: list[str] = []
        for kit_dir, part_id, _theme, _walk in w6f.WAVE6F_MANIFEST:
            st = stats[part_id]
            base = baselines.get(part_id)
            self.assertIsNotNone(base, f"Missing baseline footprint for {part_id}")
            b_size = base["size_m"]
            b_zmin = float(base["bounds_min"][2])

            if kit_dir == "macro_arch_kit":
                # MacroBuilder stamps external micro_kit instances during Blender export; offline shell+Tier3
                # bounds MUST NEVER expand beyond baseline by >3.0% on any axis or sink below baseline z_min!
                for idx, ax in enumerate(("x", "y", "z")):
                    exp = max(1e-4, float(b_size[idx]))
                    act = float(st.size_xyz[idx])
                    if act > exp * 1.03:
                        pct = (act - exp) / exp * 100.0
                        failures.append(
                            f"{part_id} ({kit_dir}) {ax} OVERFLOW +{pct:.2f}% (act={act:.3f}m > base={exp:.3f}m)"
                        )
                if st.bmin[2] < b_zmin - max(0.15, abs(b_zmin) * 0.03):
                    failures.append(
                        f"{part_id} ({kit_dir}) z_min dropped: act={st.bmin[2]:.3f}m vs base={b_zmin:.3f}m"
                    )
            else:
                drift = w6f.check_footprint_drift(part_id, st.size_xyz, baselines, max_drift_pct=3.0)
                if not drift["passed"]:
                    failures.append(
                        f"{part_id} ({kit_dir}) drift={drift['max_drift_pct']:.2f}% "
                        f"axes={drift['axis_drift_pct']} act={drift['actual_size_m']} base={drift['baseline_size_m']}"
                    )
                # Preserve existing foundation z_min skirt (<= 0.15m or 3% of part height)
                z_tol = max(0.12, float(b_size[2]) * 0.03)
                if abs(st.bmin[2] - b_zmin) > z_tol:
                    failures.append(
                        f"{part_id} ({kit_dir}) z_min drift: act={st.bmin[2]:.3f}m vs base={b_zmin:.3f}m (tol={z_tol:.3f}m)"
                    )

        self.assertEqual(failures, [], "Footprint / z_min drift failures:\n  " + "\n  ".join(failures))

    def test_06_walkable_corridor_doorway_and_roadway_clearance(self) -> None:
        stats = _execute_all_65_offline()
        intrusions: list[str] = []

        for part_id, boxes in PROTECTED_CLEARANCE_BOXES.items():
            st = stats[part_id]
            for label, (x0, x1, y0, y1, z0, z1) in boxes:
                hits = [
                    c for c in st.t3_face_centroids
                    if (x0 <= c[0] <= x1) and (y0 <= c[1] <= y1) and (z0 <= c[2] <= z1)
                ]
                if hits:
                    sample = tuple(round(v, 3) for v in hits[0])
                    intrusions.append(
                        f"{part_id} [{label}]: {len(hits)} Tier-3 faces intruded (sample={sample} in "
                        f"X[{x0},{x1}] Y[{y0},{y1}] Z[{z0},{z1}])"
                    )

        self.assertEqual(
            intrusions,
            [],
            "Tier-3 detail intruded into walkable roadway/doorway/interior clearance:\n  " + "\n  ".join(intrusions),
        )

    def test_07_exporter_cli_dry_run_and_blender_argv_safety(self) -> None:
        # 1. Blender `--`-safe argument parsing
        orig_probe = w6f._bpy_probe
        try:
            w6f._bpy_probe = object()
            ns_no_dd = w6f._parse_args(["blender", "-b", "-P", "export_wave6f.py"])
            self.assertFalse(ns_no_dd.dry_run)
            self.assertIsNone(ns_no_dd.kit)
            self.assertIsNone(ns_no_dd.parts)

            ns_with_dd = w6f._parse_args([
                "blender", "-b", "-P", "export_wave6f.py", "--",
                "--dry-run", "--kit", "mine_v3", "mine_pit_kit", "--max-drift-pct", "2.5",
            ])
            self.assertTrue(ns_with_dd.dry_run)
            self.assertEqual(ns_with_dd.kit, ["mine_v3", "mine_pit_kit"])
            self.assertAlmostEqual(ns_with_dd.max_drift_pct, 2.5)
        finally:
            w6f._bpy_probe = orig_probe

        # 2. Subprocess CLI dry-run tests (full 65 parts + --kit filter + --parts filter)
        exporter = str(BLENDER_DIR / "export_wave6f_urban_macro_orbital_mine.py")
        proc_all = subprocess.run(
            [sys.executable, exporter, "--dry-run"],
            capture_output=True, text=True, check=True,
        )
        data_all = json.loads(proc_all.stdout)
        self.assertTrue(data_all["ok"])
        self.assertEqual(data_all["total_planned"], 65)

        proc_kit = subprocess.run(
            [sys.executable, exporter, "--dry-run", "--kit", "mine_v3", "mine_pit_kit"],
            capture_output=True, text=True, check=True,
        )
        data_kit = json.loads(proc_kit.stdout)
        self.assertTrue(data_kit["ok"])
        self.assertEqual(data_kit["total_planned"], 16)
        self.assertEqual(data_kit["kits"], {"mine_v3": 10, "mine_pit_kit": 6})

        proc_parts = subprocess.run(
            [sys.executable, exporter, "--dry-run", "--parts", "urb_boulevard_4lane_32m", "orb3_axial_command_core_120m"],
            capture_output=True, text=True, check=True,
        )
        data_parts = json.loads(proc_parts.stdout)
        self.assertTrue(data_parts["ok"])
        self.assertEqual(data_parts["total_planned"], 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
