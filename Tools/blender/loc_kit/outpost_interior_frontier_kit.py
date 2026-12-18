#!/usr/bin/env python3
"""SpaceGame Walkable Multi-Room Outpost Interior Kit — Kharis & Arden Frontier
(`outpost_interior_frontier_kit.py`).

Builds and exports 12 cohesive, Nanite-tier, dual-scale scanned-PBR modular frontier
outpost interior rooms (domed homestead living room, domed sleeping alcove, vaulted
courtyard passage, sunken stone cistern pump vault, frontier cantina bar, smuggler vault,
salvage mechanic bay, rustic clinic bay, trader storage cellar, curved interior adobe
stairs, waystation lobby & flush doorway connector) into:
    `SourceAssets/generated/loc_kit/outpost_interior_frontier_kit/` (`oif_*`)

Supports seamless planetary re-theming via `build_oif_materials(theme=...)`:
  - `"kharis_adobe"` (default): Sun-baked warm plastered desert adobe, carved sandstone,
    woven terracotta rugs, aged timber vigas & oasis cistern water.
  - `"arden_frontier"`: Damp frontier cedar timber, cast board-formed concrete & mossy stone.

Usage (ALWAYS run on live AWS NVIDIA L4 GPU — NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/outpost_interior_frontier_kit.py \\
      --sync-out SourceAssets/generated/loc_kit/outpost_interior_frontier_kit
"""

from __future__ import annotations

import math
import os
import sys
from typing import Any

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

from loc_kit import micro_kit as mk  # noqa: E402
from loc_kit import micro_kit_frontier as mkf  # noqa: E402
from loc_kit import micro_kit_hangar_armory as mkh  # noqa: E402
from loc_kit import micro_kit_living_civic as mkl  # noqa: E402
from loc_kit import outpost_interior_military_kit as oim  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import tier3_detail_lib as t3  # noqa: E402
from loc_kit.geom import PROJECT  # noqa: E402

OIF_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", "outpost_interior_frontier_kit")
OIF_UE_FOLDER = "/Game/Art/Modular/OutpostInteriorFrontierKit"

FLOOR_H = oim.FLOOR_H
WALL_T = 0.36          # Thick hand-plastered adobe/stone thermal wall (>= 0.28 m Lumen-proof!)
FRONTIER_DOOR_W = 2.40 # >= 2.2 m standard frontier arched doorway
FRONTIER_DOOR_H = 2.75 # >= 2.6 m standard frontier arched doorway

# ---------------------------------------------------------------------------
# Frontier Interior Scanned-PBR Material Slots (Kharis Adobe / Arden Frontier)
# ---------------------------------------------------------------------------
OIF_EXTRA_SLOTS: list[str] = [
    "oif_adobe_plaster",       # Warm sun-baked hand-plastered adobe wall & dome (`adobe_plaster`)
    "oif_adobe_interior",      # Soft lime-washed inner plaster alcove & ceiling (`interior_plaster`)
    "oif_sandstone_floor",     # Worn flagstone / dressed sandstone floor & cistern curb (`sandstone_block`)
    "oif_timber_beam",         # Weathered frontier timber vigas, shelves & benches (`weathered_wood`)
    "oif_rusted_pipe",         # Oxidized iron moisture-condenser pipes & salvage iron (`corrugated_rust`)
    "oif_forged_iron",         # Hammered dark frontier iron brackets, chains & frames (`painted_steel`)
    "oif_terracotta_clay",     # Hand-thrown burnt terracotta amphorae, jars & tiles (`sandstone_block`)
    "oif_woven_rug_red",       # Legacy alias (replaced by oif_woven_cloth_red for 100% UE MI mapping)
    "oif_woven_cloth_red",     # Rich ochre/crimson woven desert rug & seat cushions (`MI_PBR_CanvasTarp`)
    "oif_woven_cloth_sand",    # Bleached desert canvas shade swags & grain sacks (`MI_PBR_CanvasTarp`)
    "oif_brass_lantern",       # Warm burnished frontier brass lanterns, kettles & gauges (`MI_PBR_CopperBrass`)
    "oif_valve_red",           # Chipped red hand-wheel pressure valves (`MI_PBR_AccentRed`)
    "oif_cistern_water",       # Legacy alias (replaced by oif_cistern_accent_teal — ZERO translucent Nanite!)
    "oif_cistern_accent_teal", # Opaque wet oasis-teal cistern surface (`MI_PBR_AccentTeal`)
    "oif_dark_recess",         # Opaque matte shadowed wall/vent/viewport recess (`MI_PBR_DarkRecess`)
    "oif_holo_cyan",           # Opaque emissive smuggler holo-map star-chart (`MI_Emissive_Cyan`)
    # Dedicated Warm Frontier Emissives
    "oif_emi_lantern",         # Cozy 2400K desert oil/LED lantern & hearth glow
    "oif_emi_amber",           # Cantina warm amber bottle-wall & neon highlight
    "oif_emi_cyan",            # Contrasting cyan bottle / clinic monitor / holo accent
    "oif_emi_magenta",         # Frontier cantina glowing beverage / jukebox magenta accent
]

OIF_SLOTS: list[str] = list(dict.fromkeys(oim.OIM_SLOTS + OIF_EXTRA_SLOTS))
OIF_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(OIF_SLOTS)}

# Gritty Frontier Outpost Interior Tier-3 Palette (100% Opaque, 100% Valid UE MI Mapped — ZERO glass!)
OIF_TIER3_PALETTE: dict[str, str] = {
    "hull": "oif_rusted_pipe",
    "gunmetal": "oif_forged_iron",
    "frame": "oif_forged_iron",
    "dark": "oif_dark_recess",
    "chrome": "oif_brass_lantern",
    "brass": "oif_brass_lantern",
    "copper": "oif_rusted_pipe",
    "rubber": "oif_forged_iron",
    "fabric": "oif_woven_cloth_red",
    "wood": "oif_timber_beam",
    "concrete": "oif_sandstone_floor",
    "grate": "mk_grate",
    "ceramic": "oif_adobe_interior",
    "accent": "oif_terracotta_clay",
    "accent_red": "oif_valve_red",
    "accent_blue": "oif_cistern_accent_teal",
    "hazard": "mk_hazard_yellow",
    "emi_cyan": "oif_emi_cyan",
    "emi_amber": "oif_emi_amber",
    "emi_warm": "oif_emi_lantern",
    "emi_red": "oi_emi_red",
    "emi_green": "oif_emi_cyan",
    "ui_screen": "mk_ui_screen",
    "signage": "mk_signage_plate",
}

# Automatic donor-part translucent glass -> opaque Nanite-safe frontier material remap
OIF_DONOR_GLASS_REMAP: dict[str, str] = {
    "mk_glass": "oif_dark_recess",
    "mkv_luxury_glass": "oif_dark_recess",
    "oi_glass_armored": "oif_dark_recess",
    "oi_holo_cyan": "oif_emi_cyan",
    "oi_holo_amber": "oif_emi_amber",
    "mkf_bottle_amber": "oif_emi_amber",
    "mkf_bottle_green": "oif_emi_cyan",
}


def build_oif_materials(*, theme: str = "kharis_adobe") -> dict[str, bpy.types.Material]:
    """Builds all distinct scanned-PBR materials for `outpost_interior_frontier_kit` (`oif_*`)."""
    pfx = f"OIF_{theme}"
    arden = theme == "arden_frontier"
    mats = oim.build_oim_materials(theme="military_fortress" if arden else "desert_fortress")

    plaster_base = "concrete_brutalist" if arden else "adobe_plaster"
    plaster_tint = (0.58, 0.56, 0.52) if arden else (0.86, 0.72, 0.54)
    inner_tint = (0.74, 0.72, 0.66) if arden else (0.90, 0.80, 0.66)
    floor_tint = (0.38, 0.39, 0.36) if arden else (0.62, 0.48, 0.34)
    wood_tint = (0.36, 0.24, 0.14) if arden else (0.48, 0.32, 0.19)

    extra: dict[str, bpy.types.Material] = {
        "oif_adobe_plaster": oim.make_world_pbr(
            f"{pfx}_AdobePlaster", plaster_base,
            tint=plaster_tint, metallic=0.0, rough_lo=0.66, rough_hi=0.92,
            scan_scale=0.45, bump_strength=0.82, panel_scale=0.0 if not arden else 0.22,
            panel_seam_strength=0.0 if not arden else 0.42, grime_amount=0.28,
        ),
        "oif_adobe_interior": oim.make_world_pbr(
            f"{pfx}_AdobeInterior", "interior_plaster",
            tint=inner_tint, metallic=0.0, rough_lo=0.58, rough_hi=0.86,
            scan_scale=0.52, bump_strength=0.64, panel_scale=0.0, panel_seam_strength=0.0,
            grime_amount=0.22,
        ),
        "oif_sandstone_floor": oim.make_world_pbr(
            f"{pfx}_SandstoneFloor", "sandstone_block",
            tint=floor_tint, metallic=0.0, rough_lo=0.56, rough_hi=0.86,
            scan_scale=0.52, bump_strength=0.76, panel_scale=0.48, panel_seam_strength=0.46,
            panel_var=0.065, grime_amount=0.30,
        ),
        "oif_timber_beam": oim.make_world_pbr(
            f"{pfx}_TimberBeam", "weathered_wood",
            tint=wood_tint, metallic=0.0, rough_lo=0.54, rough_hi=0.84,
            scan_scale=0.78, bump_strength=0.82, panel_scale=0.42, panel_seam_strength=0.28,
            panel_var=0.060, grime_amount=0.26,
        ),
        "oif_rusted_pipe": oim.make_world_pbr(
            f"{pfx}_RustedPipe", "corrugated_rust",
            tint=(0.62, 0.34, 0.19), metallic=0.56, rough_lo=0.46, rough_hi=0.82,
            scan_scale=0.64, bump_strength=0.88, panel_scale=0.0, panel_seam_strength=0.0,
            grime_amount=0.38,
        ),
        "oif_forged_iron": oim.make_world_pbr(
            f"{pfx}_ForgedIron", "painted_steel",
            tint=(0.20, 0.21, 0.22), metallic=0.76, rough_lo=0.38, rough_hi=0.68,
            scan_scale=0.68, bump_strength=0.64, panel_scale=0.0, panel_seam_strength=0.0,
            grime_amount=0.32,
        ),
        "oif_terracotta_clay": oim.make_world_pbr(
            f"{pfx}_TerracottaClay", "adobe_plaster",
            tint=(0.72, 0.34, 0.20), metallic=0.0, rough_lo=0.54, rough_hi=0.80,
            scan_scale=0.85, bump_strength=0.60, panel_scale=0.0, panel_seam_strength=0.0,
            grime_amount=0.20,
        ),
        "oif_woven_cloth_red": oim.make_world_pbr(
            f"{pfx}_WovenClothRed", "canvas_tarp",
            tint=(0.64, 0.22, 0.15), metallic=0.0, rough_lo=0.78, rough_hi=0.95,
            scan_scale=1.60, bump_strength=0.78, panel_scale=0.65, panel_seam_strength=0.24,
            panel_var=0.080, grime_amount=0.18,
        ),
        "oif_woven_cloth_sand": oim.make_world_pbr(
            f"{pfx}_WovenClothSand", "canvas_tarp",
            tint=(0.82, 0.72, 0.56), metallic=0.0, rough_lo=0.78, rough_hi=0.95,
            scan_scale=1.50, bump_strength=0.72, panel_scale=0.0, panel_seam_strength=0.0,
            grime_amount=0.20,
        ),
        "oif_brass_lantern": oim.make_world_pbr(
            f"{pfx}_BrassLantern", "brushed_titanium",
            tint=(0.86, 0.62, 0.26), metallic=0.88, rough_lo=0.22, rough_hi=0.42,
            scan_scale=0.80, bump_strength=0.38, panel_scale=0.0, panel_seam_strength=0.0,
            grime_amount=0.18,
        ),
        "oif_valve_red": oim.make_world_pbr(
            f"{pfx}_ValveRed", "painted_steel",
            tint=(0.74, 0.14, 0.10), metallic=0.36, rough_lo=0.36, rough_hi=0.62,
            scan_scale=0.75, bump_strength=0.45, panel_scale=0.0, panel_seam_strength=0.0,
            grime_amount=0.26,
        ),
        # 100% Opaque Nanite-native dark wet oasis-teal cistern surface (ZERO translucent alphaMode=BLEND!)
        "oif_cistern_accent_teal": oim.make_world_pbr(
            f"{pfx}_CisternAccentTeal", "concrete_brutalist",
            tint=(0.10, 0.38, 0.44), metallic=0.12, rough_lo=0.12, rough_hi=0.26,
            scan_scale=0.85, bump_strength=0.22, panel_scale=0.0, panel_seam_strength=0.0,
            grime_amount=0.12,
        ),
        "oif_dark_recess": oim.make_world_pbr(
            f"{pfx}_DarkRecess", "concrete_brutalist",
            tint=(0.055, 0.048, 0.042), metallic=0.08, rough_lo=0.76, rough_hi=0.94,
            scan_scale=0.70, bump_strength=0.48, panel_scale=0.0, panel_seam_strength=0.0,
            grime_amount=0.28,
        ),
        # 100% Opaque emissive holo-map shader (ZERO translucent alphaMode=BLEND!)
        "oif_holo_cyan": pbr.get_emissive_material(f"{pfx}_HoloCyan", (0.14, 0.88, 0.98), strength=6.4),
        "oif_emi_lantern": pbr.get_emissive_material(f"{pfx}_EmiLantern", (1.00, 0.68, 0.26), strength=9.2),
        "oif_emi_amber": pbr.get_emissive_material(f"{pfx}_EmiAmber", (1.00, 0.52, 0.12), strength=8.4),
        "oif_emi_cyan": pbr.get_emissive_material(f"{pfx}_EmiCyan", (0.16, 0.90, 0.96), strength=7.2),
        "oif_emi_magenta": pbr.get_emissive_material(f"{pfx}_EmiMagenta", (0.98, 0.28, 0.54), strength=7.6),
    }
    # Legacy aliases kept opaque for backwards dict lookup safety (never emitted by builders)
    extra["oif_woven_rug_red"] = extra["oif_woven_cloth_red"]
    extra["oif_cistern_water"] = extra["oif_cistern_accent_teal"]
    mats.update(extra)
    return mats


class FrontierInteriorBuilder(oim.OutpostInteriorBuilder):
    SLOTS = OIF_SLOTS
    SLOT_IDX = OIF_SLOT_IDX
    BUCKETS = oim.OI_BUCKETS

    def include_part(
        self,
        builder_fn: Any,
        *,
        loc: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
        scale: float | tuple[float, float, float] = (1.0, 1.0, 1.0),
        mat_remap: dict[str, str] | None = None,
        downgrade_buckets: bool | None = None,
    ) -> None:
        """Auto-remaps all donor micro_kit translucent glass/bottle slots to opaque frontier slots."""
        eff_remap = dict(OIF_DONOR_GLASS_REMAP)
        if mat_remap:
            eff_remap.update(mat_remap)
        super().include_part(
            builder_fn,
            loc=loc,
            rot_deg=rot_deg,
            scale=scale,
            mat_remap=eff_remap,
            downgrade_buckets=downgrade_buckets,
        )

    def add_clay_jar(self, center: tuple[float, float, float], scale: float = 1.0, mat: str = "oif_terracotta_clay") -> None:
        """Sculpted hand-thrown terracotta amphora / water jar via lathe revolution."""
        prof = [
            (0.08 * scale, 0.0),
            (0.16 * scale, 0.12 * scale),
            (0.24 * scale, 0.34 * scale),
            (0.21 * scale, 0.52 * scale),
            (0.11 * scale, 0.64 * scale),
            (0.14 * scale, 0.72 * scale),
            (0.10 * scale, 0.72 * scale),
            (0.08 * scale, 0.60 * scale),
        ]
        self.lathe(prof, center=center, segs=16, mat=mat, bucket="smooth", closed=False)

    def add_spice_barrel(self, center: tuple[float, float, float], scale: float = 1.0) -> None:
        """Ribbed frontier trader spice/water cask with forged iron hoops."""
        prof = [
            (0.28 * scale, 0.0),
            (0.36 * scale, 0.28 * scale),
            (0.38 * scale, 0.50 * scale),
            (0.36 * scale, 0.72 * scale),
            (0.28 * scale, 0.98 * scale),
        ]
        self.lathe(prof, center=center, segs=16, mat="oif_timber_beam", bucket="smooth", closed=False)
        for hz, rad in ((0.22, 0.36), (0.76, 0.36)):
            self.ring((center[0], center[1], center[2] + hz * scale), (rad + 0.016) * scale, (rad - 0.01) * scale, 0.055 * scale, "oif_forged_iron", segs=16, bucket="fine")

    def add_hanging_lantern(self, top_pos: tuple[float, float, float], drop_len: float = 0.75) -> None:
        """Warm burnished-brass frontier hanging lantern suspended on iron chain rod."""
        x, y, zt = top_pos
        self.cylinder((x, y, zt - drop_len * 0.5), 0.016, drop_len, "oif_forged_iron", segs=8, bucket="fine")
        zl = zt - drop_len
        self.cylinder((x, y, zl + 0.14), 0.20, 0.08, "oif_brass_lantern", segs=14, bucket="mech", r_top=0.06)
        self.cylinder((x, y, zl - 0.04), 0.12, 0.26, "oif_emi_lantern", segs=14, bucket="raw")
        self.ring((x, y, zl - 0.18), 0.14, 0.06, 0.05, "oif_brass_lantern", segs=14, bucket="mech")

    def add_adobe_dome_vault(
        self,
        w: float,
        d: float,
        *,
        z_spring: float = 2.85,
        z_crown: float = 4.55,
        cutaway_roof: bool = False,
        outer_mat: str = "oif_adobe_plaster",
        inner_mat: str = "oif_adobe_interior",
    ) -> None:
        """Curved plastered desert adobe dome transitioning smoothly from square walls to an oculus vent."""
        r_base = min(w, d) * 0.48
        # Corner pendentive haunch arches transitioning square room corners into circular dome ring!
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                self.chamfer_box(
                    (sx * (w * 0.5 - 0.75), sy * (d * 0.5 - 0.75), z_spring + 0.25),
                    (1.35, 1.35, 0.75), cut=0.35, mat=inner_mat, bucket="monolith",
                )
        if cutaway_roof:
            # Keep sculpted circular plaster dome spring ring cleanly framing cutaway view!
            self.ring((0.0, 0.0, z_spring + 0.18), r_base + 0.18, r_base - 0.22, 0.36, outer_mat, segs=28, bucket="smooth")
            return
        # Full sculpted curved plastered dome shell + louvered crown oculus!
        n_rings = 7
        outer_prof = []
        inner_prof = []
        for i in range(n_rings + 1):
            t = i / n_rings
            ang = t * math.radians(74.0)
            r_o = max(0.55, r_base * math.cos(ang))
            r_i = max(0.42, (r_base - 0.26) * math.cos(ang))
            z_o = z_spring + (z_crown - z_spring) * math.sin(ang)
            z_i = z_spring + (z_crown - z_spring - 0.22) * math.sin(ang)
            outer_prof.append((r_o, z_o))
            inner_prof.append((r_i, z_i))
        self.lathe(outer_prof, segs=28, mat=outer_mat, bucket="smooth", closed=False)
        self.lathe(list(reversed(inner_prof)), segs=28, mat=inner_mat, bucket="smooth", closed=False)
        # Crown louvered oculus skylight ring + timber crossbars
        self.ring((0.0, 0.0, z_crown - 0.02), 0.72, 0.48, 0.28, "oif_adobe_plaster", segs=20, bucket="struct")
        self.cylinder((0.0, 0.0, z_crown - 0.06), 0.48, 0.05, "oif_emi_lantern", segs=18, bucket="raw")

    def add_frontier_wall(
        self,
        origin: tuple[float, float, float],
        length: float,
        height: float,
        *,
        facing: str = "-Y",
        openings: list[dict[str, Any]],
    ) -> None:
        self.add_wall_with_openings(
            origin, length, height, thick=WALL_T, facing=facing, openings=openings,
            wall_mat="oif_adobe_plaster", upper_mat="oif_adobe_interior",
            frame_mat="oif_timber_beam", trim_mat="oif_terracotta_clay",
            glass_mat="oif_dark_recess", emi_mat="oif_emi_lantern",
        )


# ===========================================================================
# 12 FRONTIER WALKABLE INTERIOR MODULES (`oif_*`)
# ===========================================================================

# ---------------------------------------------------------------------------
# 1. `oif_domed_homestead_living_8m` (8 × 8 × 4.6 m — Plastered Domed Living Hall!)
# ---------------------------------------------------------------------------
def build_oif_domed_homestead_living_8m(b: FrontierInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    b.add_floor_slab(8.0, 8.0, mat="oif_sandstone_floor", walk_mat=None)
    # Woven geometric desert floor rug in center of living dome
    b.chamfer_box((0.0, 0.0, 0.012), (3.4, 2.6, 0.022), cut=0.14, mat="oif_woven_cloth_red", bucket="plate")
    b.box((0.0, 0.0, 0.024), (2.7, 1.9, 0.008), "oif_woven_cloth_sand", bucket="raw")

    # Open arched portals on -Y (courtyard), +Y (rear wing), +X (side room); solid hearth alcove on -X!
    b.add_frontier_wall((0.0, -4.0 + WALL_T * 0.5, 0.0), 8.0, 3.3, facing="-Y",
                        openings=[{"pos": 0.0, "w": FRONTIER_DOOR_W, "z0": 0.0, "z1": FRONTIER_DOOR_H, "kind": "arch"}])
    b.add_frontier_wall((0.0, +4.0 - WALL_T * 0.5, 0.0), 8.0, 3.3, facing="+Y",
                        openings=[{"pos": 0.0, "w": FRONTIER_DOOR_W, "z0": 0.0, "z1": FRONTIER_DOOR_H, "kind": "arch"}])
    b.add_frontier_wall((+4.0 - WALL_T * 0.5, 0.0, 0.0), 8.0, 3.3, facing="+X",
                        openings=[{"pos": 0.0, "w": FRONTIER_DOOR_W, "z0": 0.0, "z1": FRONTIER_DOOR_H, "kind": "arch"}])
    b.add_frontier_wall((-4.0 + WALL_T * 0.5, 0.0, 0.0), 8.0, 3.3, facing="-X", openings=[])

    # Built-in Plastered Hearth / Cooking Counter with Copper Kettle & Recessed Chimney Hood on -X wall!
    b.chamfer_box((-3.05, +0.2, 0.46), (1.15, 3.20, 0.92), cut=0.06, mat="oif_adobe_interior", bucket="struct")
    b.box((-3.05, +0.2, 0.94), (1.22, 3.28, 0.06), "oif_sandstone_floor", bucket="plate")
    # Glowing hearth cook-burner & sculpted brass tea kettle
    b.cylinder((-3.00, +0.65, 0.99), 0.24, 0.04, "oif_emi_lantern", segs=14, bucket="raw")
    b.sphere((-3.00, +0.65, 1.15), 0.16, "oif_brass_lantern", u_segs=14, v_segs=10, bucket="smooth")
    b.chamfer_box((-3.15, +0.65, 2.35), (0.95, 1.45, 0.72), cut=0.14, mat="oif_adobe_plaster", bucket="struct")

    # Recessed Curved Plastered Banquette Seating Alcoves in NW & SW corners + Low Timber Coffee Table!
    b.chamfer_box((-2.65, -2.65, 0.26), (1.75, 1.55, 0.52), cut=0.18, mat="oif_adobe_interior", bucket="struct")
    b.chamfer_box((-2.65, -2.65, 0.56), (1.60, 1.40, 0.12), cut=0.04, mat="oif_woven_cloth_red", bucket="smooth")
    b.chamfer_box((-1.35, -1.55, 0.24), (0.95, 0.95, 0.44), cut=0.08, mat="oif_timber_beam", bucket="plate")

    # Recessed Timber Shelves stocked with Hand-Thrown Clay Jars & Amphorae!
    for sz in (1.45, 2.05):
        b.box((-3.32, -1.65, sz), (0.42, 1.65, 0.07), "oif_timber_beam", bucket="mech")
    b.add_clay_jar((-3.28, -1.95, 1.49), scale=0.45)
    b.add_clay_jar((-3.28, -1.38, 1.49), scale=0.52, mat="oif_adobe_interior")
    b.add_clay_jar((-3.28, -1.68, 2.09), scale=0.42)
    # Tall water amphorae tucked beside doorways
    b.add_clay_jar((+2.85, +2.85, 0.0), scale=1.05)
    b.add_clay_jar((+2.35, +3.05, 0.0), scale=0.78, mat="oif_sandstone_floor")

    b.add_adobe_dome_vault(8.0, 8.0, z_spring=2.95, z_crown=4.55, cutaway_roof=cutaway_roof)
    if not cutaway_roof:
        b.add_hanging_lantern((0.0, 0.0, 4.15), drop_len=1.25)

    # Wave 6A Tier-3 Frontier Homestead Interior Detailing (South/North/East portals & center walk lanes 100% clear!)
    pal = OIF_TIER3_PALETTE
    # Hearth cooking counter cabinet drawers, iron hinges, exhaust louver hood & moisture-line valve
    for dy_h in (-0.75, +0.20, +1.15):
        t3.add_recessed_drawer_pull_front(
            b, (-2.46, dy_h, 0.48), width=0.72, height=0.42, thick=0.04, rot=(0.0, 0.0, math.pi * 0.5),
            front_mat="wood", recess_mat="dark", pull_mat="brass", trim_mat="gunmetal", palette=pal,
        )
    t3.add_angled_louver_vent_grille(
        b, (-2.66, +0.65, 2.35), width=1.18, height=0.48, depth=0.10, blade_count=5, angle_deg=26.0,
        rot=(0.0, 0.0, math.pi * 0.5), frame_mat="gunmetal", blade_mat="copper", plenum_mat="dark",
        bolt_mat="brass", palette=pal,
    )
    t3.add_flanged_pipe_elbow_manifold(
        b, (-3.45, +2.35, 1.75), pipe_r=0.08, bend_r=0.18, angle_deg=90.0, bolt_count=6,
        pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
    )
    t3.add_rotary_handwheel_valve(
        b, (-3.32, +2.35, 1.25), radius=0.14, spokes=4, stem_h=0.12, rot=(0.0, math.pi * 0.5, 0.0),
        wheel_mat="accent_red", body_mat="gunmetal", stem_mat="brass", nut_mat="dark", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, (-3.48, +2.35, 1.92), (-3.48, +1.65, 2.45), (-3.48, +0.95, 2.75), (-3.35, +0.65, 2.68),
        radius=0.026, strands=3, segs=14, ring_segs=8, n_clamps=3,
        hose_mat="rubber", braid_mat="copper", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )
    # Banquette woven desert bolster cushions, timber coffee table slats & shelf gusset brackets
    t3.add_tufted_bolster_cushion(
        b, (-2.65, -2.65, 0.65), width=1.48, depth=1.28, thick=0.09, bolster_h=0.03, tufts_x=3, tufts_y=3,
        cushion_mat="fabric", welt_mat="wood", button_mat="brass", palette=pal,
    )
    t3.add_bullnose_slat_bench_deck(
        b, (-1.35, -1.55, 0.48), length=0.92, depth=0.92, thick=0.06, slat_count=5,
        slat_mat="wood", rail_mat="gunmetal", bolt_mat="brass", spacer_mat="dark", palette=pal,
    )
    for sy_s in (-2.25, -1.05):
        t3.add_gusset_bracket_rib(
            b, (-3.42, sy_s, 1.22), length=0.34, height=0.32, thick=0.032, flange_w=0.08,
            mat="gunmetal", flange_mat="hull", bolt_mat="brass", palette=pal,
        )
    # Portal overhead tracks & jamb bolt plates on South (-Y), North (+Y), East (+X) — OUTSIDE clear 2.4x2.75 opening!
    t3.add_sliding_door_track_and_seal(
        b, (0.0, -3.60, FRONTIER_DOOR_H + 0.12), length=2.65, track_w=0.12, track_h=0.10, is_overhead=True,
        track_mat="gunmetal", rail_mat="hull", seal_mat="dark", carriage_mat="brass", palette=pal,
    )
    t3.add_sliding_door_track_and_seal(
        b, (0.0, +3.60, FRONTIER_DOOR_H + 0.12), length=2.65, track_w=0.12, track_h=0.10, is_overhead=True,
        rot=(0.0, 0.0, math.pi), track_mat="gunmetal", rail_mat="hull", seal_mat="dark", carriage_mat="brass", palette=pal,
    )
    t3.add_sliding_door_track_and_seal(
        b, (+3.60, 0.0, FRONTIER_DOOR_H + 0.12), length=2.65, track_w=0.12, track_h=0.10, is_overhead=True,
        rot=(0.0, 0.0, math.pi * 0.5), track_mat="gunmetal", rail_mat="hull", seal_mat="dark", carriage_mat="brass", palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b, (-3.56, +3.05, 1.85), width=0.34, height=0.42, depth=0.12, glands_bottom=3, glands_side=2,
        rot=(0.0, 0.0, math.pi * 0.5), box_mat="gunmetal", lid_mat="hull", gasket_mat="dark",
        gland_mat="brass", led_mat="emi_warm", palette=pal,
    )
    t3.add_recessed_hex_bolt_plate(
        b, (+3.56, -2.35, 1.65), width=0.52, height=0.68, thick=0.032, cols=2, rows=3, bolt_r=0.014,
        rot=(0.0, -math.pi * 0.5, 0.0), plate_mat="gunmetal", bolt_mat="brass", recess_mat="dark", palette=pal,
    )
    t3.add_fresnel_strobe_beacon(
        b, (+3.48, +2.35, 2.35), radius=0.11, height=0.22, guard_posts=4, rot=(math.pi, 0.0, 0.0),
        base_mat="gunmetal", cage_mat="brass", reflector_mat="brass", emitter_mat="emi_warm", palette=pal,
    )
    t3.add_grated_trench_frame(
        b, (-1.85, +0.20, 0.008), length=2.4, width=0.42, depth=0.04, bar_pitch=0.14,
        rot=(0.0, 0.0, math.pi * 0.5), frame_mat="gunmetal", grate_mat="grate", trough_mat="dark",
        bolt_mat="brass", palette=pal,
    )


# ---------------------------------------------------------------------------
# 2. `oif_domed_sleeping_alcove_6m` (6 × 6 × 4.2 m — Cozy Domed Desert Bedroom!)
# ---------------------------------------------------------------------------
def build_oif_domed_sleeping_alcove_6m(b: FrontierInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    b.add_floor_slab(6.0, 6.0, mat="oif_sandstone_floor", walk_mat=None)
    b.chamfer_box((0.0, -0.35, 0.012), (2.4, 1.8, 0.022), cut=0.12, mat="oif_woven_cloth_red", bucket="plate")

    b.add_frontier_wall((0.0, -3.0 + WALL_T * 0.5, 0.0), 6.0, 3.1, facing="-Y",
                        openings=[{"pos": 0.0, "w": FRONTIER_DOOR_W, "z0": 0.0, "z1": FRONTIER_DOOR_H, "kind": "arch"}])
    b.add_frontier_wall((0.0, +3.0 - WALL_T * 0.5, 0.0), 6.0, 3.1, facing="+Y", openings=[])
    b.add_frontier_wall((-3.0 + WALL_T * 0.5, 0.0, 0.0), 6.0, 3.1, facing="-X", openings=[])
    b.add_frontier_wall((+3.0 - WALL_T * 0.5, 0.0, 0.0), 6.0, 3.1, facing="+X", openings=[])

    # Twin Inset Plastered Desert Sleeping Niches along West (-X) and East (+X) walls!
    for sx in (-1.0, 1.0):
        # Built-in adobe plinth + overhead arch hood framing sleeping bed
        b.chamfer_box((sx * 2.02, +0.45, 0.24), (1.18, 2.35, 0.48), cut=0.05, mat="oif_adobe_interior", bucket="struct")
        b.chamfer_box((sx * 2.02, +0.45, 0.54), (1.06, 2.18, 0.16), cut=0.04, mat="oif_woven_cloth_sand", bucket="smooth")
        # Folded woven desert blanket + bolster pillow
        b.chamfer_box((sx * 2.02, +0.05, 0.64), (1.02, 1.15, 0.08), cut=0.03, mat="oif_woven_cloth_red", bucket="smooth")
        b.chamfer_box((sx * 2.02, +1.25, 0.66), (0.76, 0.36, 0.14), cut=0.05, mat="oif_woven_cloth_sand", bucket="smooth")
        # Recessed alcove wall lantern sconce
        b.cylinder((sx * 2.52, +0.45, 1.45), 0.09, 0.24, "oif_emi_lantern", segs=12, bucket="raw")

    # Carved North storage chest & shelf with clay jar + personal frontier trinkets
    b.chamfer_box((0.0, +2.15, 0.34), (1.65, 0.68, 0.68), cut=0.04, mat="oif_timber_beam", bucket="struct")
    b.box((0.0, +1.80, 0.42), (0.32, 0.06, 0.12), "oif_brass_lantern", bucket="fine")
    b.box((0.0, +2.35, 1.55), (2.2, 0.36, 0.07), "oif_timber_beam", bucket="mech")
    b.add_clay_jar((-0.55, +2.35, 1.59), scale=0.46)
    b.cylinder((+0.45, +2.35, 1.72), 0.09, 0.22, "oif_emi_lantern", segs=12, bucket="raw")

    b.add_adobe_dome_vault(6.0, 6.0, z_spring=2.85, z_crown=4.20, cutaway_roof=cutaway_roof)

    # Wave 6A Tier-3 Frontier Sleeping Alcove Detailing (South portal & center walk lane 100% clear!)
    pal = OIF_TIER3_PALETTE
    # Twin sleeping niches: tufted desert quilts, timber headboard slats, under-bunk drawers & caged wall lanterns
    for sx in (-1.0, 1.0):
        t3.add_tufted_bolster_cushion(
            b, (sx * 2.02, +0.45, 0.68), width=0.96, depth=1.95, thick=0.09, bolster_h=0.03, tufts_x=2, tufts_y=4,
            cushion_mat="fabric", welt_mat="wood", button_mat="brass", palette=pal,
        )
        t3.add_recessed_drawer_pull_front(
            b, (sx * 1.42, +0.45, 0.24), width=1.15, height=0.32, thick=0.04,
            rot=(0.0, 0.0, -sx * math.pi * 0.5), front_mat="wood", recess_mat="dark", pull_mat="brass",
            trim_mat="gunmetal", palette=pal,
        )
        t3.add_fresnel_strobe_beacon(
            b, (sx * 2.48, +0.45, 1.45), radius=0.10, height=0.22, guard_posts=4,
            base_mat="gunmetal", cage_mat="brass", reflector_mat="brass", emitter_mat="emi_warm", palette=pal,
        )
        t3.add_gusset_bracket_rib(
            b, (sx * 2.46, -1.65, 2.35), length=0.38, height=0.34, thick=0.032, flange_w=0.08,
            rot=(0.0, 0.0, 0.0 if sx < 0 else math.pi), mat="gunmetal", flange_mat="hull", bolt_mat="brass", palette=pal,
        )
    # Carved North storage chest hardware: iron hinges, compression latch, bolt corners & shelf brackets
    for hx_c in (-0.58, +0.58):
        t3.add_hinge_knuckle_pin(
            b, (hx_c, +1.80, 0.64), length=0.28, leaf_w=0.06, leaf_t=0.015, knuckle_r=0.016, knuckles=4,
            rot=(0.0, math.pi * 0.5, 0.0), mat="gunmetal", pin_mat="brass", dark_mat="dark", palette=pal,
        )
    t3.add_compression_latch_handle(
        b, (0.0, +1.79, 0.42), width=0.16, height=0.22, depth=0.05,
        housing_mat="gunmetal", paddle_mat="brass", pin_mat="dark", palette=pal,
    )
    t3.add_recessed_drawer_pull_front(
        b, (0.0, +1.79, 0.22), width=0.95, height=0.26, thick=0.035,
        front_mat="wood", recess_mat="dark", pull_mat="brass", trim_mat="gunmetal", palette=pal,
    )
    # Desert climate louver grille, moisture condenser pipe elbow, valve, braided hose, junction box & portal track
    t3.add_angled_louver_vent_grille(
        b, (0.0, +2.58, 2.25), width=1.45, height=0.52, depth=0.10, blade_count=5, angle_deg=26.0,
        frame_mat="gunmetal", blade_mat="wood", plenum_mat="dark", bolt_mat="brass", palette=pal,
    )
    t3.add_flanged_pipe_elbow_manifold(
        b, (-2.48, +2.42, 1.95), pipe_r=0.075, bend_r=0.16, angle_deg=90.0, bolt_count=6,
        pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
    )
    t3.add_rotary_handwheel_valve(
        b, (-2.42, +2.42, 1.45), radius=0.13, spokes=4, stem_h=0.10, rot=(0.0, math.pi * 0.5, 0.0),
        wheel_mat="accent_red", body_mat="gunmetal", stem_mat="brass", nut_mat="dark", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, (-2.48, +2.42, 2.15), (-1.85, +2.54, 2.48), (-1.05, +2.54, 2.52), (-0.45, +2.54, 2.32),
        radius=0.024, strands=3, segs=14, ring_segs=8, n_clamps=3,
        hose_mat="rubber", braid_mat="copper", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b, (+2.48, +2.32, 1.85), width=0.32, height=0.40, depth=0.12, glands_bottom=3, glands_side=2,
        rot=(0.0, 0.0, -math.pi * 0.5), box_mat="gunmetal", lid_mat="hull", gasket_mat="dark",
        gland_mat="brass", led_mat="emi_warm", palette=pal,
    )
    t3.add_sliding_door_track_and_seal(
        b, (0.0, -2.60, FRONTIER_DOOR_H + 0.10), length=2.55, track_w=0.12, track_h=0.10, is_overhead=True,
        track_mat="gunmetal", rail_mat="hull", seal_mat="dark", carriage_mat="brass", palette=pal,
    )
    t3.add_keypad_access_terminal(
        b, (+1.48, -2.60, 1.38), width=0.18, height=0.28, depth=0.06, rot=(0.0, 0.0, math.pi),
        housing_mat="gunmetal", recess_mat="dark", key_mat="brass", scan_mat="emi_warm", status_mat="emi_amber", palette=pal,
    )
    t3.add_recessed_hex_bolt_plate(
        b, (-1.65, -2.60, 1.65), width=0.46, height=0.58, thick=0.03, cols=2, rows=3, bolt_r=0.013,
        rot=(-math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="brass", recess_mat="dark", palette=pal,
    )


# ---------------------------------------------------------------------------
# 3. `oif_courtyard_arch_passage_6m` (6 × 6 × 4.0 m — Shaded Vaulted Courtyard Passage!)
# ---------------------------------------------------------------------------
def build_oif_courtyard_arch_passage_6m(b: FrontierInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    b.add_floor_slab(6.0, 6.0, mat="oif_sandstone_floor", walk_mat=None)

    for sy, fac in ((-1.0, "-Y"), (+1.0, "+Y")):
        b.add_frontier_wall((0.0, sy * (3.0 - WALL_T * 0.5), 0.0), 6.0, FLOOR_H, facing=fac,
                            openings=[{"pos": 0.0, "w": 2.80, "z0": 0.0, "z1": 2.90, "kind": "arch"}])
    b.add_frontier_wall((-3.0 + WALL_T * 0.5, 0.0, 0.0), 6.0, FLOOR_H, facing="-X", openings=[])
    b.add_frontier_wall((+3.0 - WALL_T * 0.5, 0.0, 0.0), 6.0, FLOOR_H, facing="+X", openings=[])

    # Exposed weathered timber ceiling vigas (beams) spanning the passage every 1.1 m
    if not cutaway_roof:
        for vy in (-2.2, -1.1, 0.0, +1.1, +2.2):
            b.cylinder((0.0, vy, 3.35), 0.11, 5.4, "oif_timber_beam", segs=10, rot=(0.0, math.pi * 0.5, 0.0), bucket="struct")
    # Recessed shaded bench alcove on West (-X) wall & tall clay water urns on East (+X) wall
    b.chamfer_box((-2.25, 0.0, 0.25), (0.72, 2.8, 0.50), cut=0.05, mat="oif_adobe_interior", bucket="struct")
    b.box((-2.25, 0.0, 0.52), (0.64, 2.5, 0.07), "oif_woven_cloth_red", bucket="plate")
    b.add_clay_jar((+2.18, -1.25, 0.0), scale=1.02)
    b.add_clay_jar((+2.18, +1.15, 0.0), scale=0.86, mat="oif_sandstone_floor")
    # Draped shade cloth valance framing entry arch
    b.chamfer_box((0.0, -2.35, 2.88), (2.9, 0.45, 0.24), cut=0.06, mat="oif_woven_cloth_sand", bucket="smooth")
    b.cylinder((-2.48, 0.0, 2.15), 0.09, 0.26, "oif_emi_lantern", segs=12, bucket="raw")
    b.cylinder((+2.48, 0.0, 2.15), 0.09, 0.26, "oif_emi_lantern", segs=12, bucket="raw")

    b.add_ceiling_deck(6.0, 6.0, z_top=FLOOR_H, cutaway_roof=cutaway_roof, roof_mat="oif_adobe_plaster", rib_mat="oif_timber_beam", emi_mat="oif_emi_lantern")

    # Wave 6A Tier-3 Shaded Courtyard Arch Passage Detailing (2.8m x 2.9m South/North arches & walk lane 100% clear!)
    pal = OIF_TIER3_PALETTE
    # West alcove timber-slat bench deck & tufted desert bolster cushion
    t3.add_bullnose_slat_bench_deck(
        b, (-2.25, 0.0, 0.54), length=2.65, depth=0.68, thick=0.06, slat_count=5,
        rot=(0.0, 0.0, math.pi * 0.5), slat_mat="wood", rail_mat="gunmetal", bolt_mat="brass",
        spacer_mat="dark", palette=pal,
    )
    t3.add_tufted_bolster_cushion(
        b, (-2.25, 0.0, 0.62), width=2.40, depth=0.58, thick=0.08, bolster_h=0.025, tufts_x=4, tufts_y=1,
        rot=(0.0, 0.0, math.pi * 0.5), cushion_mat="fabric", welt_mat="wood", button_mat="brass", palette=pal,
    )
    # Flush central sand-drain floor grate (Z = 0.008m — zero trip hazard!)
    t3.add_grated_trench_frame(
        b, (0.0, 0.0, 0.008), length=3.8, width=0.68, depth=0.04, bar_pitch=0.16,
        rot=(0.0, 0.0, math.pi * 0.5), frame_mat="gunmetal", grate_mat="grate", trough_mat="dark",
        bolt_mat="brass", palette=pal,
    )
    # East wall exposed rusted moisture-pipe chase, cooling fin condenser, handwheel valve, louvers & breaker box
    t3.add_flanged_pipe_elbow_manifold(
        b, (+2.48, 0.0, 2.55), pipe_r=0.09, bend_r=0.20, angle_deg=90.0, bolt_count=6,
        pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
    )
    t3.add_rotary_handwheel_valve(
        b, (+2.42, 0.0, 1.55), radius=0.16, spokes=4, stem_h=0.12, rot=(0.0, -math.pi * 0.5, 0.0),
        wheel_mat="accent_red", body_mat="gunmetal", stem_mat="brass", nut_mat="dark", palette=pal,
    )
    t3.add_cooling_fin_heatsink_block(
        b, (+2.48, -1.85, 2.15), width=0.32, depth=0.82, height=0.68, fin_count=8,
        fin_mat="copper", base_mat="gunmetal", pipe_mat="brass", clamp_mat="frame", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, (+2.50, -1.65, 2.35), (+2.50, -0.85, 2.65), (+2.50, +0.45, 2.65), (+2.50, +1.55, 2.25),
        radius=0.028, strands=3, segs=16, ring_segs=8, n_clamps=4,
        hose_mat="rubber", braid_mat="copper", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b, (+2.50, +1.75, 1.85), width=0.34, height=0.44, depth=0.12, glands_bottom=3, glands_side=2,
        rot=(0.0, 0.0, -math.pi * 0.5), box_mat="gunmetal", lid_mat="hull", gasket_mat="dark",
        gland_mat="brass", led_mat="emi_warm", palette=pal,
    )
    t3.add_angled_louver_vent_grille(
        b, (-2.56, 0.0, 2.45), width=1.65, height=0.56, depth=0.10, blade_count=6, angle_deg=26.0,
        rot=(0.0, 0.0, math.pi * 0.5), frame_mat="gunmetal", blade_mat="wood", plenum_mat="dark",
        bolt_mat="brass", palette=pal,
    )
    # Entry shade valance tension struts + overhead portal blast tracks + caged wall lanterns & viga gussets
    for sx_v in (-1.25, +1.25):
        t3.add_awning_tension_strut_and_grommet(
            b, (sx_v, -2.58, 3.25), (sx_v, -2.18, 2.95), strut_r=0.022, wire_r=0.010,
            mat="wood", hardware_mat="gunmetal", grommet_mat="brass", bracket_mat="dark", palette=pal,
        )
    for sy_p, rot_p in ((-2.60, 0.0), (+2.60, math.pi)):
        t3.add_sliding_door_track_and_seal(
            b, (0.0, sy_p, 3.02), length=2.95, track_w=0.12, track_h=0.10, is_overhead=True,
            rot=(0.0, 0.0, rot_p), track_mat="gunmetal", rail_mat="hull", seal_mat="dark",
            carriage_mat="brass", palette=pal,
        )
    for sx_l in (-1.0, 1.0):
        t3.add_fresnel_strobe_beacon(
            b, (sx_l * 2.44, 0.0, 2.15), radius=0.11, height=0.24, guard_posts=4,
            base_mat="gunmetal", cage_mat="brass", reflector_mat="brass", emitter_mat="emi_warm", palette=pal,
        )
        t3.add_gusset_bracket_rib(
            b, (sx_l * 2.44, -1.65, 3.12), length=0.42, height=0.38, thick=0.036, flange_w=0.09,
            rot=(0.0, 0.0, 0.0 if sx_l < 0 else math.pi), mat="gunmetal", flange_mat="hull",
            bolt_mat="brass", palette=pal,
        )


# ---------------------------------------------------------------------------
# 4. `oif_cistern_pump_vault_8m` (8 × 8 × 4.0 m — Sunken Desert Water Cistern & Pumps!)
# ---------------------------------------------------------------------------
def build_oif_cistern_pump_vault_8m(b: FrontierInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    b.add_floor_slab(8.0, 8.0, mat="oif_sandstone_floor", walk_mat=None)

    b.add_frontier_wall((0.0, -4.0 + WALL_T * 0.5, 0.0), 8.0, FLOOR_H, facing="-Y",
                        openings=[{"pos": 0.0, "w": FRONTIER_DOOR_W, "z0": 0.0, "z1": FRONTIER_DOOR_H, "kind": "arch"}])
    b.add_frontier_wall((0.0, +4.0 - WALL_T * 0.5, 0.0), 8.0, FLOOR_H, facing="+Y", openings=[])
    b.add_frontier_wall((-4.0 + WALL_T * 0.5, 0.0, 0.0), 8.0, FLOOR_H, facing="-X", openings=[])
    b.add_frontier_wall((+4.0 - WALL_T * 0.5, 0.0, 0.0), 8.0, FLOOR_H, facing="+X", openings=[])

    # HERO SUNKEN STONE CIRCULAR WATER CISTERN BASIN at (0.0, +0.4, Z = -0.05..+0.68 m)!
    b.ring((0.0, +0.45, 0.34), 2.15, 1.72, 0.68, "oif_sandstone_floor", segs=24, bucket="struct")
    b.ring((0.0, +0.45, 0.70), 2.22, 1.66, 0.08, "oif_adobe_plaster", segs=24, bucket="plate")
    # Opaque wet oasis-teal cistern water surface + subtle underwater stone glow (ZERO translucent glass on Nanite!)
    b.cylinder((0.0, +0.45, 0.08), 1.68, 0.04, "oif_sandstone_floor", segs=24, bucket="raw")
    b.cylinder((0.0, +0.45, 0.44), 1.68, 0.06, "oif_cistern_accent_teal", segs=24, bucket="smooth")
    b.ring((0.0, +0.45, 0.38), 1.62, 1.50, 0.04, "oif_emi_cyan", segs=24, bucket="raw")

    # Rusted Moisture-Condenser Tank Pod & Heavy Overhead Pump Pipe Manifold!
    b.include_part(mkf.build_mkf_water_cistern_pod, loc=(+2.55, +2.45, 0.0), rot_deg=(0.0, 0.0, -35.0), scale=0.92)
    b.include_part(mkf.build_mkf_atmo_condenser_fin_unit, loc=(-2.65, +2.55, 0.0), rot_deg=(0.0, 0.0, 35.0), scale=0.90)
    # Rusted condenser feed pipes plunging into the cistern with red handwheel valves & brass pressure gauges!
    b.tube((+2.10, +2.10, 1.85), (+0.65, +0.95, 1.85), 0.11, "oif_rusted_pipe", segs=12, bucket="smooth")
    b.tube((+0.65, +0.95, 1.85), (+0.65, +0.95, 0.35), 0.11, "oif_rusted_pipe", segs=12, bucket="smooth")
    b.tube((-2.15, +2.15, 1.55), (-0.75, +0.95, 1.55), 0.095, "oif_rusted_pipe", segs=12, bucket="smooth")
    b.tube((-0.75, +0.95, 1.55), (-0.75, +0.95, 0.35), 0.095, "oif_rusted_pipe", segs=12, bucket="smooth")
    # Tactile red hand-wheel valves & brass dial pressure gauges
    b.handwheel_valve((+1.50, +1.55, 1.85), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.18, mat="oif_valve_red")
    b.handwheel_valve((-1.50, +1.55, 1.55), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.16, mat="oif_valve_red")
    b.pressure_gauge((-3.45, -0.35, 1.65), rot=(0.0, math.pi * 0.5, 0.0), radius=0.18, glow_mat="oif_emi_amber")
    b.pressure_gauge((-3.45, +0.45, 1.65), rot=(0.0, math.pi * 0.5, 0.0), radius=0.18, glow_mat="oif_emi_cyan")

    b.add_ceiling_deck(8.0, 8.0, z_top=FLOOR_H, cutaway_roof=cutaway_roof, roof_mat="oif_adobe_plaster", rib_mat="oif_timber_beam", emi_mat="oif_emi_lantern")

    # Wave 6A Tier-3 Cistern Pump Vault Industrial Mechanical Detailing (South portal & walk lanes 100% clear!)
    pal = OIF_TIER3_PALETTE
    # Cistern rim anchor flanges, tie-down rings, feed-pipe flanged manifolds & rotary handwheel valves
    for sx_c, pz_c in ((+0.65, 1.85), (-0.75, 1.55)):
        t3.add_flanged_pipe_elbow_manifold(
            b, (sx_c, +0.95, pz_c), pipe_r=0.11, bend_r=0.22, angle_deg=90.0, bolt_count=6,
            pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
        )
        t3.add_rotary_handwheel_valve(
            b, (sx_c * 1.45, +1.35, pz_c), radius=0.18, spokes=4, stem_h=0.14, rot=(math.pi * 0.5, 0.0, 0.0),
            wheel_mat="accent_red", body_mat="gunmetal", stem_mat="brass", nut_mat="dark", palette=pal,
        )
    for ang_r in (math.radians(35), math.radians(145), math.radians(215), math.radians(325)):
        t3.add_tie_down_d_ring_recess(
            b, (math.cos(ang_r) * 1.94, +0.45 + math.sin(ang_r) * 1.94, 0.75), size=0.30, depth=0.05, ring_r=0.085,
            pan_mat="dark", bezel_mat="gunmetal", ring_mat="brass", hazard_mat="hazard", palette=pal,
        )
    # Pump control wall breaker panel, junction boxes, condenser heatsink, braided looms, louvers & floor sumps
    t3.add_industrial_toggle_breaker_panel(
        b, (-3.56, -1.65, 1.75), width=0.56, height=0.68, depth=0.14, cols=3, rows=2, rot=(0.0, 0.0, math.pi * 0.5),
        panel_mat="gunmetal", frame_mat="hull", lever_mat="brass", guard_mat="accent", led_mat="emi_cyan", palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b, (+3.56, -1.45, 1.85), width=0.42, height=0.52, depth=0.14, glands_bottom=3, glands_side=2,
        rot=(0.0, 0.0, -math.pi * 0.5), box_mat="gunmetal", lid_mat="hull", gasket_mat="dark",
        gland_mat="brass", led_mat="emi_amber", palette=pal,
    )
    t3.add_cooling_fin_heatsink_block(
        b, (0.0, +3.45, 2.25), width=1.45, depth=0.38, height=0.88, fin_count=10,
        fin_mat="copper", base_mat="gunmetal", pipe_mat="brass", clamp_mat="frame", palette=pal,
    )
    t3.add_angled_louver_vent_grille(
        b, (+3.56, +0.45, 2.35), width=1.55, height=0.68, depth=0.12, blade_count=6, angle_deg=26.0,
        rot=(0.0, 0.0, -math.pi * 0.5), frame_mat="gunmetal", blade_mat="hull", plenum_mat="dark",
        bolt_mat="brass", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, (-3.52, -1.35, 2.15), (-3.45, 0.0, 2.65), (-2.45, +1.85, 2.55), (-0.75, +3.35, 2.35),
        radius=0.032, strands=3, segs=16, ring_segs=8, n_clamps=4,
        hose_mat="rubber", braid_mat="copper", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )
    for gx_s in (-2.55, +2.55):
        t3.add_grated_trench_frame(
            b, (gx_s, -1.25, 0.008), length=1.85, width=0.56, depth=0.04, bar_pitch=0.16,
            frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="brass", palette=pal,
        )
    t3.add_sliding_door_track_and_seal(
        b, (0.0, -3.60, FRONTIER_DOOR_H + 0.12), length=2.65, track_w=0.12, track_h=0.10, is_overhead=True,
        track_mat="gunmetal", rail_mat="hull", seal_mat="dark", carriage_mat="brass", palette=pal,
    )
    t3.add_fresnel_strobe_beacon(
        b, (0.0, +3.48, 3.15), radius=0.12, height=0.24, guard_posts=4,
        base_mat="gunmetal", cage_mat="brass", reflector_mat="brass", emitter_mat="emi_amber", palette=pal,
    )


# ---------------------------------------------------------------------------
# 5. `oif_cantina_bar_main_12m` (12 × 10 × 4.4 m — Iconic Frontier Cantina Bar!)
# ---------------------------------------------------------------------------
def build_oif_cantina_bar_main_12m(b: FrontierInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    b.add_floor_slab(12.0, 10.0, mat="oif_sandstone_floor", walk_mat=None)

    b.add_frontier_wall((0.0, -5.0 + WALL_T * 0.5, 0.0), 12.0, 4.4, facing="-Y",
                        openings=[{"pos": 0.0, "w": 3.2, "z0": 0.0, "z1": 2.9, "kind": "arch"}])
    b.add_frontier_wall((+6.0 - WALL_T * 0.5, 0.0, 0.0), 10.0, 4.4, facing="+X",
                        openings=[{"pos": 0.0, "w": FRONTIER_DOOR_W, "z0": 0.0, "z1": FRONTIER_DOOR_H, "kind": "arch"}])
    b.add_frontier_wall((0.0, +5.0 - WALL_T * 0.5, 0.0), 12.0, 4.4, facing="+Y", openings=[])
    b.add_frontier_wall((-6.0 + WALL_T * 0.5, 0.0, 0.0), 10.0, 4.4, facing="-X", openings=[])

    # HERO FRONTIER BAR COUNTER & SCULPTED BRASS BEVERAGE CONDENSER TOWER!
    # (`mkf_cantina_bar_module_4m` already includes built-in cantina bar stools — zero duplicate stools!)
    b.include_part(mkf.build_mkf_cantina_bar_module_4m, loc=(+1.25, +1.65, 0.0), rot_deg=(0.0, 0.0, 0.0))
    # Sleek tapered lathed burnished-brass frontier distiller / tap tower behind counter (zero sign clash!)
    tap_prof = [
        (0.36, 0.0), (0.38, 0.95), (0.30, 1.25), (0.34, 1.55),
        (0.24, 1.95), (0.16, 2.25), (0.22, 2.40), (0.06, 2.55),
    ]
    b.lathe(tap_prof, center=(+1.25, +2.95, 0.0), segs=18, mat="oif_brass_lantern", bucket="smooth", closed=False)
    for bz, br, bmat in ((1.35, 0.34, "oif_emi_amber"), (1.72, 0.31, "oif_emi_cyan")):
        b.ring((+1.25, +2.95, bz), br + 0.04, br - 0.02, 0.08, bmat, segs=18, bucket="raw")

    # Warm Timber-Framed Frontier Back-Bar Bottle & Amphora Shelf Alcove on North (+Y) wall (ZERO hangar signage!)
    b.chamfer_box((+1.25, +4.48, 2.35), (3.85, 0.28, 1.95), cut=0.04, mat="oif_timber_beam", bucket="struct")
    b.box((+1.25, +4.38, 2.35), (3.55, 0.14, 1.68), "oif_adobe_interior", bucket="plate")
    for sz in (1.75, 2.30, 2.85):
        b.box((+1.25, +4.26, sz), (3.50, 0.36, 0.06), "oif_timber_beam", bucket="mech")
        b.box((+1.25, +4.35, sz + 0.04), (3.30, 0.03, 0.03), "oif_emi_lantern", bucket="raw")
    for jx, js, jmat in ((-0.15, 0.42, "oif_terracotta_clay"), (+0.45, 0.36, "oif_brass_lantern"), (+2.05, 0.40, "oif_terracotta_clay"), (+2.65, 0.38, "oif_adobe_plaster")):
        b.add_clay_jar((jx, +4.24, 1.78), scale=js, mat=jmat)
        b.add_clay_jar((jx + 0.12, +4.24, 2.33), scale=js * 0.88, mat=jmat)

    # 3 Sunken Arched Frontier Booths along West (-X) and North-West walls!
    b.include_part(mkf.build_mkf_padded_booth_table_4m, loc=(-4.35, -1.85, 0.0), rot_deg=(0.0, 0.0, 90.0), scale=0.92)
    b.include_part(mkf.build_mkf_padded_booth_table_4m, loc=(-4.35, +1.65, 0.0), rot_deg=(0.0, 0.0, 90.0), scale=0.92)
    b.include_part(mkf.build_mkf_padded_booth_table_4m, loc=(-2.35, +3.65, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=0.90)

    # Cozy Woven Desert Rug & Rustic Frontier Round Table Seating Nook in SE Quadrant (clear of South->East walk lane!)
    b.chamfer_box((+3.15, -2.65, 0.012), (3.10, 2.35, 0.022), cut=0.14, mat="oif_woven_cloth_red", bucket="plate")
    b.box((+3.15, -2.65, 0.024), (2.45, 1.75, 0.008), "oif_woven_cloth_sand", bucket="raw")
    # Rustic round desert timber table + tabletop glowing brass lantern & clay pitcher
    b.cylinder((+3.15, -2.65, 0.38), 0.14, 0.72, "oif_timber_beam", segs=12, bucket="struct")
    b.cylinder((+3.15, -2.65, 0.04), 0.40, 0.08, "oif_forged_iron", segs=14, bucket="plate")
    b.cylinder((+3.15, -2.65, 0.77), 0.68, 0.08, "oif_timber_beam", segs=18, bucket="plate")
    b.cylinder((+3.15, -2.65, 0.94), 0.08, 0.22, "oif_emi_lantern", segs=12, bucket="raw")
    b.cylinder((+3.15, -2.65, 1.08), 0.12, 0.06, "oif_brass_lantern", segs=12, bucket="mech", r_top=0.04)
    b.add_clay_jar((+2.82, -2.42, 0.81), scale=0.32, mat="oif_terracotta_clay")
    for ang_deg in (-145.0, -35.0, +45.0):
        ar = math.radians(ang_deg)
        sx, sy = +3.15 + math.cos(ar) * 0.98, -2.65 + math.sin(ar) * 0.98
        b.cylinder((sx, sy, 0.24), 0.05, 0.48, "oif_forged_iron", segs=10, bucket="smooth")
        b.cylinder((sx, sy, 0.03), 0.20, 0.06, "oif_forged_iron", segs=12, bucket="plate")
        b.cylinder((sx, sy, 0.50), 0.22, 0.07, "oif_woven_cloth_red", segs=14, bucket="smooth")
    # Spice barrel & terracotta water amphorae tucked warmly into SE corner
    b.add_spice_barrel((+4.92, -3.75, 0.0), scale=0.92)
    b.add_clay_jar((+4.85, -2.55, 0.0), scale=1.04, mat="oif_terracotta_clay")
    b.add_clay_jar((+4.32, -4.05, 0.0), scale=0.76, mat="oif_sandstone_floor")

    # Raised Corner Music / Holo-Jukebox Stage Nook in NE corner!
    b.chamfer_box((+4.35, +3.35, 0.16), (2.4, 2.4, 0.32), cut=0.45, mat="oif_timber_beam", bucket="struct")
    b.include_part(mkf.build_mkf_holo_bounty_jukebox, loc=(+4.65, +3.75, 0.32), rot_deg=(0.0, 0.0, -35.0))

    # Overhead weathered timber vigas, catenary cloth shade swags & hanging lanterns
    if not cutaway_roof:
        for bx in (-3.6, 0.0, +3.6):
            b.cylinder((bx, 0.0, 3.82), 0.13, 9.2, "oif_timber_beam", segs=10, rot=(math.pi * 0.5, 0.0, 0.0), bucket="struct")
        b.add_hanging_lantern((-1.8, -0.5, 3.80), drop_len=1.05)
        b.add_hanging_lantern((+1.25, +0.4, 3.80), drop_len=1.05)
        b.add_hanging_lantern((+3.8, -1.8, 3.80), drop_len=1.05)
    b.add_ceiling_deck(12.0, 10.0, z_top=4.4, cutaway_roof=cutaway_roof, roof_mat="oif_adobe_plaster", rib_mat="oif_timber_beam", emi_mat="oif_emi_lantern")

    # Wave 6A Tier-3 Mos Eisley Frontier Cantina Interior Detailing (South/East portals & walk lanes 100% clear!)
    pal = OIF_TIER3_PALETTE
    # Brass distiller tap-tower flanged manifolds, tap handwheel valves & cooling condenser fins
    t3.add_flanged_pipe_elbow_manifold(
        b, (+1.25, +3.35, 1.95), pipe_r=0.10, bend_r=0.22, angle_deg=90.0, bolt_count=6,
        pipe_mat="brass", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
    )
    t3.add_rotary_handwheel_valve(
        b, (+1.68, +2.95, 1.55), radius=0.15, spokes=4, stem_h=0.12, rot=(0.0, math.pi * 0.5, 0.0),
        wheel_mat="accent_red", body_mat="gunmetal", stem_mat="brass", nut_mat="dark", palette=pal,
    )
    t3.add_cooling_fin_heatsink_block(
        b, (+1.25, +4.42, 0.95), width=1.45, depth=0.32, height=0.68, fin_count=9,
        fin_mat="copper", base_mat="gunmetal", pipe_mat="brass", clamp_mat="frame", palette=pal,
    )
    # Back-bar cupboard recessed drawer pulls, hinges, wall breaker panel & braided beverage/power lines
    for dx_b in (-0.15, +1.25, +2.65):
        t3.add_recessed_drawer_pull_front(
            b, (dx_b, +4.32, 0.65), width=0.88, height=0.38, thick=0.04,
            front_mat="wood", recess_mat="dark", pull_mat="brass", trim_mat="gunmetal", palette=pal,
        )
    t3.add_industrial_toggle_breaker_panel(
        b, (+3.45, +4.56, 2.05), width=0.52, height=0.64, depth=0.14, cols=3, rows=2,
        panel_mat="gunmetal", frame_mat="hull", lever_mat="brass", guard_mat="accent", led_mat="emi_amber", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, (+1.25, +3.35, 2.15), (+1.85, +4.25, 2.35), (+2.65, +4.48, 2.25), (+3.45, +4.56, 2.25),
        radius=0.028, strands=3, segs=14, ring_segs=8, n_clamps=3,
        hose_mat="rubber", braid_mat="copper", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )
    # Flush floor spill-drain grate in front of bar counter + wall vent louvers & junction boxes
    t3.add_grated_trench_frame(
        b, (+1.25, +0.45, 0.008), length=3.6, width=0.52, depth=0.04, bar_pitch=0.16,
        frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="brass", palette=pal,
    )
    for ly_v in (-2.45, +2.45):
        t3.add_angled_louver_vent_grille(
            b, (-5.56, ly_v, 3.15), width=1.65, height=0.58, depth=0.10, blade_count=6, angle_deg=26.0,
            rot=(0.0, 0.0, math.pi * 0.5), frame_mat="gunmetal", blade_mat="hull", plenum_mat="dark",
            bolt_mat="brass", palette=pal,
        )
    t3.add_cable_gland_junction_box(
        b, (+5.56, +2.45, 2.05), width=0.38, height=0.48, depth=0.14, glands_bottom=3, glands_side=2,
        rot=(0.0, 0.0, -math.pi * 0.5), box_mat="gunmetal", lid_mat="hull", gasket_mat="dark",
        gland_mat="brass", led_mat="emi_amber", palette=pal,
    )
    # South & East doorway overhead tracks + caged wall lanterns
    t3.add_sliding_door_track_and_seal(
        b, (0.0, -4.60, 3.02), length=3.45, track_w=0.12, track_h=0.10, is_overhead=True,
        track_mat="gunmetal", rail_mat="hull", seal_mat="dark", carriage_mat="brass", palette=pal,
    )
    t3.add_sliding_door_track_and_seal(
        b, (+5.60, 0.0, FRONTIER_DOOR_H + 0.12), length=2.65, track_w=0.12, track_h=0.10, is_overhead=True,
        rot=(0.0, 0.0, math.pi * 0.5), track_mat="gunmetal", rail_mat="hull", seal_mat="dark",
        carriage_mat="brass", palette=pal,
    )
    for lx_c, ly_c in ((-5.45, -0.10), (+5.45, -2.55)):
        t3.add_fresnel_strobe_beacon(
            b, (lx_c, ly_c, 2.65), radius=0.12, height=0.24, guard_posts=4, rot=(math.pi, 0.0, 0.0),
            base_mat="gunmetal", cage_mat="brass", reflector_mat="brass", emitter_mat="emi_amber", palette=pal,
        )


# ---------------------------------------------------------------------------
# 6. `oif_smuggler_vault_room_10m` (10 × 8 × 4.0 m — Hidden Blast-Door Smuggler Den!)
# ---------------------------------------------------------------------------
def build_oif_smuggler_vault_room_10m(b: FrontierInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    b.add_floor_slab(10.0, 8.0, mat="oif_sandstone_floor", walk_mat=None)

    # Disguised heavy armored blast-door frame recessed inside adobe front wall (-Y)!
    b.add_frontier_wall((0.0, -4.0 + WALL_T * 0.5, 0.0), 10.0, FLOOR_H, facing="-Y",
                        openings=[{"pos": 0.0, "w": 2.6, "z0": 0.0, "z1": FRONTIER_DOOR_H, "kind": "door"}])
    # Retracted armored blast leaf sitting openly in side pocket!
    b.chamfer_box((-1.95, -3.45, 1.40), (1.10, 0.24, 2.75), cut=0.04, mat="oif_forged_iron", bucket="struct")
    b.add_frontier_wall((0.0, +4.0 - WALL_T * 0.5, 0.0), 10.0, FLOOR_H, facing="+Y", openings=[])
    b.add_frontier_wall((-5.0 + WALL_T * 0.5, 0.0, 0.0), 8.0, FLOOR_H, facing="-X", openings=[])
    b.add_frontier_wall((+5.0 - WALL_T * 0.5, 0.0, 0.0), 8.0, FLOOR_H, facing="+X", openings=[])

    # Central Glowing Cyan Smuggler Star-Route Holo-Map Planning Table!
    b.chamfer_box((0.0, +0.25, 0.48), (2.20, 1.45, 0.96), cut=0.08, mat="oif_forged_iron", bucket="struct")
    b.box((0.0, +0.25, 0.98), (1.85, 1.15, 0.04), "oif_emi_cyan", bucket="raw")
    b.sphere((0.0, +0.25, 1.50), 0.34, "oif_holo_cyan", u_segs=16, v_segs=12, bucket="raw")
    b.ring((0.0, +0.25, 1.50), 0.72, 0.66, 0.025, "oif_emi_amber", segs=24, rot=(math.radians(16.0), 0.0, 0.0), bucket="raw")

    # Contraband Crates, Concealed Weapon Stash Rack & Encrypted Comms Console!
    b.include_part(mkf.build_mkf_strapped_cargo_cluster, loc=(-3.45, +2.35, 0.0), rot_deg=(0.0, 0.0, 15.0))
    b.include_part(mkf.build_mkf_strapped_cargo_cluster, loc=(-3.55, -0.55, 0.0), rot_deg=(0.0, 0.0, 82.0))
    b.include_part(mkh.build_mkh_rifle_weapon_rack_4m, loc=(+0.2, +3.18, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=0.82)
    b.include_part(mk.build_mk_int_tactical_console, loc=(+3.65, +1.55, 0.0), rot_deg=(0.0, 0.0, -90.0), scale=0.86)
    b.add_spice_barrel((+3.75, -1.65, 0.0), scale=0.95)
    b.add_spice_barrel((+3.05, -2.15, 0.0), scale=0.88)

    b.add_ceiling_deck(10.0, 8.0, z_top=FLOOR_H, cutaway_roof=cutaway_roof, roof_mat="oif_adobe_plaster", rib_mat="oif_forged_iron", emi_mat="oif_emi_amber")

    # Wave 6A Tier-3 Hidden Smuggler Vault Detailing (South 2.6m blast portal & perimeter walk loop 100% clear!)
    pal = OIF_TIER3_PALETTE
    # Retracted armored blast leaf: overhead slide track, hydraulic actuator, latches, bolt plates & keypad lock
    t3.add_sliding_door_track_and_seal(
        b, (-0.55, -3.55, FRONTIER_DOOR_H + 0.10), length=3.85, track_w=0.14, track_h=0.12, is_overhead=True,
        track_mat="gunmetal", rail_mat="hull", seal_mat="dark", carriage_mat="brass", palette=pal,
    )
    t3.add_telescoping_hydraulic_piston(
        b, (-3.45, -3.45, 1.45), (-2.48, -3.45, 1.45), barrel_r=0.07, extend_frac=0.55, stages=2,
        barrel_mat="gunmetal", collar_mat="hull", rod_mat="brass", seal_mat="dark", palette=pal,
    )
    t3.add_recessed_hex_bolt_plate(
        b, (-1.95, -3.32, 1.40), width=0.82, height=1.25, thick=0.036, cols=2, rows=3, bolt_r=0.016,
        rot=(-math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="brass", recess_mat="dark", palette=pal,
    )
    t3.add_compression_latch_handle(
        b, (-1.45, -3.32, 1.32), width=0.14, height=0.22, depth=0.05, rot=(0.0, 0.0, math.pi),
        housing_mat="gunmetal", paddle_mat="accent", pin_mat="brass", palette=pal,
    )
    t3.add_keypad_access_terminal(
        b, (+1.62, -3.56, 1.42), width=0.20, height=0.32, depth=0.06, rot=(0.0, 0.0, math.pi),
        housing_mat="gunmetal", recess_mat="dark", key_mat="brass", scan_mat="emi_cyan", status_mat="emi_amber", palette=pal,
    )
    # Central smuggler holo-table emitter lens, recessed MFD bezel & floor cargo tie-down rings
    t3.add_holo_projector_emitter_lens(
        b, (0.0, +0.25, 0.99), radius=0.34, height=0.12,
        housing_mat="gunmetal", baffle_mat="dark", ring_mat="brass", emitter_mat="emi_cyan", palette=pal,
    )
    t3.add_recessed_mfd_bezel_screen(
        b, (0.0, -0.49, 0.72), width=0.68, height=0.36, depth=0.08, tile="nav_starchart", hood_depth=0.06,
        bezel_mat="gunmetal", recess_mat="dark", key_mat="brass", led_mat="emi_cyan", palette=pal,
    )
    for tx_d, ty_d in ((-2.4, -2.55), (+2.4, -2.55), (-2.4, +2.75), (+2.4, +2.75)):
        t3.add_tie_down_d_ring_recess(
            b, (tx_d, ty_d, 0.008), size=0.34, depth=0.04, ring_r=0.095,
            pan_mat="dark", bezel_mat="gunmetal", ring_mat="brass", hazard_mat="hazard", palette=pal,
        )
    # Vault air-scrubber louvers, breaker panel, junction box, coolant plumbing, braided hoses & caged beacons
    t3.add_angled_louver_vent_grille(
        b, (-4.56, +0.85, 2.45), width=1.65, height=0.62, depth=0.12, blade_count=6, angle_deg=28.0,
        rot=(0.0, 0.0, math.pi * 0.5), frame_mat="gunmetal", blade_mat="hull", plenum_mat="dark",
        bolt_mat="brass", palette=pal,
    )
    t3.add_industrial_toggle_breaker_panel(
        b, (+4.56, -0.45, 1.85), width=0.54, height=0.66, depth=0.14, cols=3, rows=2,
        rot=(0.0, 0.0, -math.pi * 0.5), panel_mat="gunmetal", frame_mat="hull", lever_mat="brass",
        guard_mat="accent", led_mat="emi_amber", palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b, (+4.56, -2.65, 1.95), width=0.40, height=0.50, depth=0.14, glands_bottom=3, glands_side=2,
        rot=(0.0, 0.0, -math.pi * 0.5), box_mat="gunmetal", lid_mat="hull", gasket_mat="dark",
        gland_mat="brass", led_mat="emi_cyan", palette=pal,
    )
    t3.add_flanged_pipe_elbow_manifold(
        b, (-2.65, +3.52, 2.65), pipe_r=0.10, bend_r=0.22, angle_deg=90.0, bolt_count=6,
        pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, (+4.52, -0.45, 2.25), (+4.52, +0.85, 2.65), (+3.65, +2.85, 2.75), (+1.85, +3.52, 2.45),
        radius=0.032, strands=3, segs=16, ring_segs=8, n_clamps=4,
        hose_mat="rubber", braid_mat="copper", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )
    t3.add_fresnel_strobe_beacon(
        b, (-1.95, -3.45, 2.88), radius=0.12, height=0.24, guard_posts=4,
        base_mat="gunmetal", cage_mat="gunmetal", reflector_mat="brass", emitter_mat="emi_amber", palette=pal,
    )


# ---------------------------------------------------------------------------
# 7. `oif_salvage_mechanic_bay_12m` (12 × 10 × 4.4 m — Open Salvage Garage & Thruster Hoist!)
# ---------------------------------------------------------------------------
def build_oif_salvage_mechanic_bay_12m(b: FrontierInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    b.add_floor_slab(12.0, 10.0, mat="oif_sandstone_floor", walk_mat=None)

    # Open 6.0×3.6 m Arched Salvage Garage Front (-Y) + Rear Interior Door (+Y)
    b.add_frontier_wall((0.0, -5.0 + WALL_T * 0.5, 0.0), 12.0, 4.4, facing="-Y",
                        openings=[{"pos": 0.0, "w": 6.0, "z0": 0.0, "z1": 3.6, "kind": "arch"}])
    b.add_frontier_wall((0.0, +5.0 - WALL_T * 0.5, 0.0), 12.0, 4.4, facing="+Y",
                        openings=[{"pos": 0.0, "w": FRONTIER_DOOR_W, "z0": 0.0, "z1": FRONTIER_DOOR_H, "kind": "arch"}])
    b.add_frontier_wall((-6.0 + WALL_T * 0.5, 0.0, 0.0), 10.0, 4.4, facing="-X", openings=[])
    b.add_frontier_wall((+6.0 - WALL_T * 0.5, 0.0, 0.0), 10.0, 4.4, facing="+X", openings=[])

    # Half-Dismantled Speeder / Thruster Nacelle Shell suspended on Salvaged Steel A-Frame Chain Hoist!
    b.include_part(mkf.build_mkf_salvage_nacelle_shell_4m, loc=(-1.45, +0.45, 0.55), rot_deg=(4.0, -3.0, 18.0), scale=0.88)
    # Steel A-frame chain hoist straddling the salvaged thruster!
    for sx in (-3.65, +0.75):
        b.beam((sx, -1.0, 0.0), (sx, +0.45, 3.65), 0.16, 0.16, "oif_rusted_pipe", bucket="struct")
        b.beam((sx, +1.9, 0.0), (sx, +0.45, 3.65), 0.16, 0.16, "oif_rusted_pipe", bucket="struct")
    b.beam((-3.75, +0.45, 3.65), (+0.85, +0.45, 3.65), 0.22, 0.26, "oif_forged_iron", bucket="struct")
    b.cylinder((-1.45, +0.45, 3.05), 0.04, 1.15, "oif_forged_iron", segs=8, bucket="fine")

    # Messy Salvage Tool Workbenches, Cable Reels & Spare Parts along East & West walls!
    b.include_part(mkf.build_mkf_tool_workbench_4m, loc=(+4.85, +1.45, 0.0), rot_deg=(0.0, 0.0, -90.0))
    b.include_part(mkf.build_mkf_tool_workbench_4m, loc=(+4.85, -2.05, 0.0), rot_deg=(0.0, 0.0, -90.0))
    b.include_part(mkf.build_mkf_cable_reel_and_hoses, loc=(-4.55, -2.55, 0.0), rot_deg=(0.0, 0.0, 35.0))
    b.include_part(mkf.build_mkf_strapped_cargo_cluster, loc=(-4.45, +3.15, 0.0), rot_deg=(0.0, 0.0, 0.0))

    b.add_ceiling_deck(12.0, 10.0, z_top=4.4, cutaway_roof=cutaway_roof, roof_mat="oif_adobe_plaster", rib_mat="oif_timber_beam", emi_mat="oif_emi_lantern")

    # Wave 6A Tier-3 Salvage Mechanic Garage Bay Detailing (6.0m South arch, 2.4m North portal & walk lane 100% clear!)
    pal = OIF_TIER3_PALETTE
    # A-frame chain hoist foot anchor flanges, top crossbeam gussets, stabilizer hydraulics & splice plates
    for sx in (-3.65, +0.75):
        for sy_f in (-1.0, +1.9):
            t3.add_machined_anchor_flange(
                b, (sx, sy_f, 0.02), outer_r=0.28, inner_r=0.10, height=0.14, bolt_count=6, gusset_count=3,
                mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
            )
        t3.add_gusset_bracket_rib(
            b, (sx, +0.45, 3.25), length=0.58, height=0.54, thick=0.045, flange_w=0.12,
            rot=(0.0, 0.0, 0.0 if sx < 0 else math.pi), mat="gunmetal", flange_mat="hull",
            bolt_mat="brass", palette=pal,
        )
    t3.add_telescoping_hydraulic_piston(
        b, (-3.65, +0.45, 3.65), (-2.15, +0.45, 2.65), barrel_r=0.075, extend_frac=0.55, stages=2,
        barrel_mat="gunmetal", collar_mat="hull", rod_mat="brass", seal_mat="dark", palette=pal,
    )
    # 6.0m garage arch overhead blast-door track, caged clearance beacons & flush oil-drain floor grates
    t3.add_sliding_door_track_and_seal(
        b, (0.0, -4.60, 3.72), length=6.25, track_w=0.16, track_h=0.14, is_overhead=True,
        track_mat="gunmetal", rail_mat="hull", seal_mat="dark", carriage_mat="brass", palette=pal,
    )
    t3.add_sliding_door_track_and_seal(
        b, (0.0, +4.60, FRONTIER_DOOR_H + 0.12), length=2.65, track_w=0.12, track_h=0.10, is_overhead=True,
        rot=(0.0, 0.0, math.pi), track_mat="gunmetal", rail_mat="hull", seal_mat="dark", carriage_mat="brass", palette=pal,
    )
    for sx_b in (-3.25, +3.25):
        t3.add_fresnel_strobe_beacon(
            b, (sx_b, -4.52, 3.55), radius=0.14, height=0.28, guard_posts=4,
            base_mat="gunmetal", cage_mat="gunmetal", reflector_mat="brass", emitter_mat="emi_amber", palette=pal,
        )
    t3.add_grated_trench_frame(
        b, (-1.45, +0.45, 0.008), length=3.4, width=0.82, depth=0.04, bar_pitch=0.16,
        frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="brass", palette=pal,
    )
    for tx_g, ty_g in ((-3.2, -3.2), (+2.6, -3.2), (+2.6, +3.4)):
        t3.add_tie_down_d_ring_recess(
            b, (tx_g, ty_g, 0.008), size=0.36, depth=0.04, ring_r=0.10,
            pan_mat="dark", bezel_mat="gunmetal", ring_mat="brass", hazard_mat="hazard", palette=pal,
        )
    # Work-wall breaker panel, air-line manifolds, shutoff valves, welder heatsink, exhaust louvers & hose looms
    t3.add_industrial_toggle_breaker_panel(
        b, (-5.56, +0.45, 1.85), width=0.62, height=0.74, depth=0.16, cols=4, rows=2, rot=(0.0, 0.0, math.pi * 0.5),
        panel_mat="gunmetal", frame_mat="hull", lever_mat="brass", guard_mat="accent", led_mat="emi_amber", palette=pal,
    )
    t3.add_cooling_fin_heatsink_block(
        b, (-5.48, -0.85, 2.25), width=0.38, depth=1.15, height=0.78, fin_count=9,
        fin_mat="copper", base_mat="gunmetal", pipe_mat="brass", clamp_mat="frame", palette=pal,
    )
    t3.add_flanged_pipe_elbow_manifold(
        b, (+5.48, -0.25, 2.45), pipe_r=0.10, bend_r=0.22, angle_deg=90.0, bolt_count=6,
        pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
    )
    t3.add_rotary_handwheel_valve(
        b, (+5.42, -0.25, 1.85), radius=0.16, spokes=4, stem_h=0.12, rot=(0.0, -math.pi * 0.5, 0.0),
        wheel_mat="accent_red", body_mat="gunmetal", stem_mat="brass", nut_mat="dark", palette=pal,
    )
    t3.add_angled_louver_vent_grille(
        b, (+5.56, +3.15, 2.75), width=1.85, height=0.72, depth=0.12, blade_count=6, angle_deg=26.0,
        rot=(0.0, 0.0, -math.pi * 0.5), frame_mat="gunmetal", blade_mat="hull", plenum_mat="dark",
        bolt_mat="brass", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, (-5.50, +0.45, 2.35), (-4.85, +0.45, 3.25), (-4.15, +0.45, 3.55), (-3.65, +0.45, 3.65),
        radius=0.036, strands=3, segs=16, ring_segs=8, n_clamps=3,
        hose_mat="rubber", braid_mat="copper", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b, (+5.56, -3.55, 1.95), width=0.40, height=0.50, depth=0.14, glands_bottom=3, glands_side=2,
        rot=(0.0, 0.0, -math.pi * 0.5), box_mat="gunmetal", lid_mat="hull", gasket_mat="dark",
        gland_mat="brass", led_mat="emi_amber", palette=pal,
    )


# ---------------------------------------------------------------------------
# 8. `oif_frontier_clinic_bay_8m` (8 × 8 × 4.0 m — Rustic Desert Med-Bay!)
# ---------------------------------------------------------------------------
def build_oif_frontier_clinic_bay_8m(b: FrontierInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    b.add_floor_slab(8.0, 8.0, mat="oif_sandstone_floor", walk_mat=None)

    b.add_frontier_wall((0.0, -4.0 + WALL_T * 0.5, 0.0), 8.0, FLOOR_H, facing="-Y",
                        openings=[{"pos": 0.0, "w": FRONTIER_DOOR_W, "z0": 0.0, "z1": FRONTIER_DOOR_H, "kind": "arch"}])
    b.add_frontier_wall((0.0, +4.0 - WALL_T * 0.5, 0.0), 8.0, FLOOR_H, facing="+Y", openings=[])
    b.add_frontier_wall((-4.0 + WALL_T * 0.5, 0.0, 0.0), 8.0, FLOOR_H, facing="-X", openings=[])
    b.add_frontier_wall((+4.0 - WALL_T * 0.5, 0.0, 0.0), 8.0, FLOOR_H, facing="+X", openings=[])

    # Weathered Desert Med-Cot / Scanner Bed + Articulated Overhead Exam Lamp!
    b.include_part(mkl.build_mkl_medbay_scanner_bed, loc=(-0.55, +1.55, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=0.94)
    b.include_part(mkl.build_mkl_surgical_instrument_trolley, loc=(+1.55, +1.20, 0.0), rot_deg=(0.0, 0.0, -25.0))
    # Rustic Timber & Iron Apothecary Supply Shelves packed with glowing med-vials & jars!
    for sz in (0.95, 1.55, 2.15):
        b.box((-3.32, +0.25, sz), (0.48, 3.6, 0.07), "oif_timber_beam", bucket="mech")
        for iy in range(-3, 4):
            vmat = "oif_emi_cyan" if iy % 3 == 0 else ("oif_terracotta_clay" if iy % 2 == 0 else "oif_brass_lantern")
            b.cylinder((-3.28, +0.25 + iy * 0.45, sz + 0.14), 0.065, 0.22, vmat, segs=10, bucket="raw" if vmat == "oif_emi_cyan" else "smooth")
    b.add_atlas_screen((-0.55, +3.55, 2.05), 1.85, 0.95, facing="-Y", tile=(1, 3), atlas_mat="mk_ui_screen", bezel_mat="oif_forged_iron")
    b.include_part(mkl.build_mkl_personal_workstation_desk, loc=(+2.65, -1.65, 0.0), rot_deg=(0.0, 0.0, -90.0), scale=0.88)

    b.add_ceiling_deck(8.0, 8.0, z_top=FLOOR_H, cutaway_roof=cutaway_roof, roof_mat="oif_adobe_plaster", rib_mat="oif_timber_beam", emi_mat="oif_emi_lantern")

    # Wave 6A Tier-3 Rustic Frontier Clinic Bay Detailing (South portal & patient access lanes 100% clear!)
    pal = OIF_TIER3_PALETTE
    # Recessed MFD vitals screen beside exam bed, apothecary shelf gussets & cupboard drawer fronts
    t3.add_recessed_mfd_bezel_screen(
        b, (+1.45, +3.56, 1.95), width=0.82, height=0.52, depth=0.10, tile="hull_diag", hood_depth=0.07,
        bezel_mat="gunmetal", recess_mat="dark", key_mat="brass", led_mat="emi_cyan", palette=pal,
    )
    for sy_a in (-1.05, +0.25, +1.55):
        t3.add_gusset_bracket_rib(
            b, (-3.42, sy_a, 0.72), length=0.38, height=0.34, thick=0.032, flange_w=0.08,
            mat="gunmetal", flange_mat="hull", bolt_mat="brass", palette=pal,
        )
        t3.add_recessed_drawer_pull_front(
            b, (-3.12, sy_a, 0.42), width=0.88, height=0.38, thick=0.04, rot=(0.0, 0.0, math.pi * 0.5),
            front_mat="wood", recess_mat="dark", pull_mat="brass", trim_mat="gunmetal", palette=pal,
        )
    # Medical gas/oxygen wall pipe manifold, valves, sterilizer heatsink, braided hoses, breaker & air-filter louvers
    t3.add_flanged_pipe_elbow_manifold(
        b, (-2.25, +3.50, 2.35), pipe_r=0.085, bend_r=0.18, angle_deg=90.0, bolt_count=6,
        pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
    )
    t3.add_rotary_handwheel_valve(
        b, (-2.25, +3.42, 1.75), radius=0.14, spokes=4, stem_h=0.12, rot=(math.pi * 0.5, 0.0, 0.0),
        wheel_mat="accent_red", body_mat="gunmetal", stem_mat="brass", nut_mat="dark", palette=pal,
    )
    t3.add_cooling_fin_heatsink_block(
        b, (+3.46, +1.65, 2.05), width=0.32, depth=0.95, height=0.72, fin_count=8,
        fin_mat="copper", base_mat="gunmetal", pipe_mat="brass", clamp_mat="frame", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, (-2.25, +3.48, 2.48), (-1.45, +3.52, 2.75), (-0.45, +3.52, 2.72), (+0.65, +3.52, 2.42),
        radius=0.026, strands=3, segs=14, ring_segs=8, n_clamps=3,
        hose_mat="rubber", braid_mat="copper", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )
    t3.add_angled_louver_vent_grille(
        b, (+3.56, +0.15, 2.55), width=1.45, height=0.58, depth=0.10, blade_count=5, angle_deg=26.0,
        rot=(0.0, 0.0, -math.pi * 0.5), frame_mat="gunmetal", blade_mat="hull", plenum_mat="dark",
        bolt_mat="brass", palette=pal,
    )
    t3.add_industrial_toggle_breaker_panel(
        b, (+3.56, +2.85, 1.75), width=0.50, height=0.62, depth=0.14, cols=3, rows=2,
        rot=(0.0, 0.0, -math.pi * 0.5), panel_mat="gunmetal", frame_mat="hull", lever_mat="brass",
        guard_mat="accent", led_mat="emi_cyan", palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b, (-3.56, -2.65, 1.85), width=0.36, height=0.44, depth=0.12, glands_bottom=3, glands_side=2,
        rot=(0.0, 0.0, math.pi * 0.5), box_mat="gunmetal", lid_mat="hull", gasket_mat="dark",
        gland_mat="brass", led_mat="emi_cyan", palette=pal,
    )
    # South doorway overhead track, keypad access lock, flush clinic floor drain grate & caged exam beacon
    t3.add_sliding_door_track_and_seal(
        b, (0.0, -3.60, FRONTIER_DOOR_H + 0.12), length=2.65, track_w=0.12, track_h=0.10, is_overhead=True,
        track_mat="gunmetal", rail_mat="hull", seal_mat="dark", carriage_mat="brass", palette=pal,
    )
    t3.add_keypad_access_terminal(
        b, (+1.52, -3.56, 1.42), width=0.18, height=0.28, depth=0.06, rot=(0.0, 0.0, math.pi),
        housing_mat="gunmetal", recess_mat="dark", key_mat="brass", scan_mat="emi_cyan", status_mat="emi_cyan", palette=pal,
    )
    t3.add_grated_trench_frame(
        b, (-0.55, -0.45, 0.008), length=2.2, width=0.48, depth=0.04, bar_pitch=0.14,
        frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="brass", palette=pal,
    )
    t3.add_fresnel_strobe_beacon(
        b, (-0.55, +3.48, 3.05), radius=0.12, height=0.24, guard_posts=4,
        base_mat="gunmetal", cage_mat="brass", reflector_mat="brass", emitter_mat="emi_cyan", palette=pal,
    )


# ---------------------------------------------------------------------------
# 9. `oif_trader_storage_cellar_8m` (8 × 8 × 4.0 m — Spice Barrels, Sacks & Ledger Desk!)
# ---------------------------------------------------------------------------
def build_oif_trader_storage_cellar_8m(b: FrontierInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    b.add_floor_slab(8.0, 8.0, mat="oif_sandstone_floor", walk_mat=None)

    b.add_frontier_wall((0.0, -4.0 + WALL_T * 0.5, 0.0), 8.0, FLOOR_H, facing="-Y",
                        openings=[{"pos": 0.0, "w": FRONTIER_DOOR_W, "z0": 0.0, "z1": FRONTIER_DOOR_H, "kind": "arch"}])
    b.add_frontier_wall((0.0, +4.0 - WALL_T * 0.5, 0.0), 8.0, FLOOR_H, facing="+Y", openings=[])
    b.add_frontier_wall((-4.0 + WALL_T * 0.5, 0.0, 0.0), 8.0, FLOOR_H, facing="-X", openings=[])
    b.add_frontier_wall((+4.0 - WALL_T * 0.5, 0.0, 0.0), 8.0, FLOOR_H, facing="+X", openings=[])

    # Stacked Ribbed Spice Barrels along West (-X) wall!
    for bx, by, bz, sc in ((-2.85, +2.55, 0.0, 1.0), (-2.05, +2.75, 0.0, 0.96), (-2.85, +1.55, 0.0, 1.0), (-2.55, +2.15, 0.98, 0.90), (-2.85, -1.65, 0.0, 1.0)):
        b.add_spice_barrel((bx, by, bz), scale=sc)
    # Plump Woven Spice & Grain Sacks clustered in NE corner!
    for sx, sy, sz, rad in ((+2.45, +2.65, 0.34, (0.48, 0.38, 0.36)), (+1.65, +2.85, 0.32, (0.44, 0.36, 0.34)), (+2.85, +1.85, 0.34, (0.46, 0.38, 0.36)), (+2.25, +2.35, 0.78, (0.42, 0.34, 0.30))):
        b.sphere((sx, sy, sz), rad, "oif_woven_cloth_sand", u_segs=12, v_segs=8, bucket="smooth")
    b.add_clay_jar((+0.65, +2.95, 0.0), scale=1.08)
    b.add_clay_jar((-0.15, +3.05, 0.0), scale=0.88, mat="oif_sandstone_floor")

    # Heavy Timber Merchant Ledger Desk with Brass Scale & Desk Lantern on East-South side!
    b.chamfer_box((+2.45, -1.15, 0.42), (1.35, 2.25, 0.84), cut=0.04, mat="oif_timber_beam", bucket="struct")
    b.cylinder((+2.35, -0.85, 1.04), 0.035, 0.42, "oif_brass_lantern", segs=10, bucket="fine")
    b.box((+2.35, -0.85, 1.24), (0.04, 0.46, 0.03), "oif_brass_lantern", bucket="fine")
    b.cylinder((+2.35, -1.65, 0.98), 0.09, 0.24, "oif_emi_lantern", segs=12, bucket="raw")

    b.add_ceiling_deck(8.0, 8.0, z_top=FLOOR_H, cutaway_roof=cutaway_roof, roof_mat="oif_adobe_plaster", rib_mat="oif_timber_beam", emi_mat="oif_emi_lantern")

    # Wave 6A Tier-3 Trader Storage Cellar Detailing (South portal & central walk aisle 100% clear!)
    pal = OIF_TIER3_PALETTE
    # Heavy merchant ledger desk: timber slat top, recessed drawer pulls, latches, hinges & cantilever iron legs
    t3.add_bullnose_slat_bench_deck(
        b, (+2.45, -1.15, 0.87), length=2.22, depth=1.32, thick=0.06, slat_count=6,
        rot=(0.0, 0.0, math.pi * 0.5), slat_mat="wood", rail_mat="gunmetal", bolt_mat="brass",
        spacer_mat="dark", palette=pal,
    )
    for dy_d in (-1.65, -0.65):
        t3.add_recessed_drawer_pull_front(
            b, (+1.76, dy_d, 0.52), width=0.78, height=0.38, thick=0.04, rot=(0.0, 0.0, -math.pi * 0.5),
            front_mat="wood", recess_mat="dark", pull_mat="brass", trim_mat="gunmetal", palette=pal,
        )
    t3.add_compression_latch_handle(
        b, (+1.76, -1.15, 0.72), width=0.14, height=0.20, depth=0.05, rot=(0.0, 0.0, -math.pi * 0.5),
        housing_mat="gunmetal", paddle_mat="brass", pin_mat="dark", palette=pal,
    )
    t3.add_cantilever_desk_leg_frame(
        b, (+2.45, -2.18, 0.0), depth=1.18, height=0.82, width=0.08, foot_len=0.72,
        rot=(0.0, 0.0, math.pi * 0.5), leg_mat="gunmetal", gusset_mat="hull", pad_mat="dark",
        bolt_mat="brass", palette=pal,
    )
    # Cellar climate/moisture condenser heatsink, flanged pipe elbows, shutoff valve, braided hoses & cellar louvers
    t3.add_cooling_fin_heatsink_block(
        b, (-3.48, -0.15, 2.25), width=0.34, depth=1.15, height=0.78, fin_count=9,
        fin_mat="copper", base_mat="gunmetal", pipe_mat="brass", clamp_mat="frame", palette=pal,
    )
    t3.add_flanged_pipe_elbow_manifold(
        b, (-3.48, +1.45, 2.45), pipe_r=0.10, bend_r=0.22, angle_deg=90.0, bolt_count=6,
        pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
    )
    t3.add_rotary_handwheel_valve(
        b, (-3.40, +1.45, 1.85), radius=0.16, spokes=4, stem_h=0.12, rot=(0.0, math.pi * 0.5, 0.0),
        wheel_mat="accent_red", body_mat="gunmetal", stem_mat="brass", nut_mat="dark", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, (-3.50, -0.15, 2.65), (-3.50, +0.65, 2.85), (-3.50, +1.45, 2.55), (-3.45, +2.45, 2.25),
        radius=0.030, strands=3, segs=16, ring_segs=8, n_clamps=4,
        hose_mat="rubber", braid_mat="copper", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )
    t3.add_angled_louver_vent_grille(
        b, (0.0, +3.56, 2.65), width=1.85, height=0.62, depth=0.10, blade_count=6, angle_deg=26.0,
        frame_mat="gunmetal", blade_mat="wood", plenum_mat="dark", bolt_mat="brass", palette=pal,
    )
    t3.add_industrial_toggle_breaker_panel(
        b, (+3.56, +0.85, 1.85), width=0.52, height=0.64, depth=0.14, cols=3, rows=2,
        rot=(0.0, 0.0, -math.pi * 0.5), panel_mat="gunmetal", frame_mat="hull", lever_mat="brass",
        guard_mat="accent", led_mat="emi_amber", palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b, (-3.56, -2.85, 1.85), width=0.38, height=0.46, depth=0.12, glands_bottom=3, glands_side=2,
        rot=(0.0, 0.0, math.pi * 0.5), box_mat="gunmetal", lid_mat="hull", gasket_mat="dark",
        gland_mat="brass", led_mat="emi_warm", palette=pal,
    )
    # Cargo tie-down D-rings, flush central cellar drain grate, doorway track & caged lanterns
    for tx_c, ty_c in ((-1.65, +0.45), (+1.45, +1.55)):
        t3.add_tie_down_d_ring_recess(
            b, (tx_c, ty_c, 0.008), size=0.34, depth=0.04, ring_r=0.095,
            pan_mat="dark", bezel_mat="gunmetal", ring_mat="brass", hazard_mat="hazard", palette=pal,
        )
    t3.add_grated_trench_frame(
        b, (0.0, -0.45, 0.008), length=2.8, width=0.58, depth=0.04, bar_pitch=0.16,
        rot=(0.0, 0.0, math.pi * 0.5), frame_mat="gunmetal", grate_mat="grate", trough_mat="dark",
        bolt_mat="brass", palette=pal,
    )
    t3.add_sliding_door_track_and_seal(
        b, (0.0, -3.60, FRONTIER_DOOR_H + 0.12), length=2.65, track_w=0.12, track_h=0.10, is_overhead=True,
        track_mat="gunmetal", rail_mat="hull", seal_mat="dark", carriage_mat="brass", palette=pal,
    )
    t3.add_fresnel_strobe_beacon(
        b, (+3.46, -1.15, 2.55), radius=0.11, height=0.22, guard_posts=4, rot=(math.pi, 0.0, 0.0),
        base_mat="gunmetal", cage_mat="brass", reflector_mat="brass", emitter_mat="emi_warm", palette=pal,
    )


# ---------------------------------------------------------------------------
# 10. `oif_interior_adobe_stairs_6m` (6 × 6 × 4.0 m — Built-In Curved Adobe Steps Z=0 -> +4 m!)
# ---------------------------------------------------------------------------
def build_oif_interior_adobe_stairs_6m(b: FrontierInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    b.add_floor_slab(6.0, 6.0, mat="oif_sandstone_floor", walk_mat=None)

    # -Y ground portal (Z=0) + +Y upper terrace opening (Z=+4.0 m) + curved solid adobe stairwell walls!
    b.add_frontier_wall((0.0, -3.0 + WALL_T * 0.5, 0.0), 6.0, 4.0, facing="-Y",
                        openings=[{"pos": 0.0, "w": FRONTIER_DOOR_W, "z0": 0.0, "z1": FRONTIER_DOOR_H, "kind": "arch"}])
    # Solid lower +Y wall (Z=0..4.0 m) supporting upper roof terrace exit at Z=+4.0 m!
    b.add_frontier_wall((0.0, +3.0 - WALL_T * 0.5, 0.0), 6.0, 4.0, facing="+Y", openings=[])
    b.add_frontier_wall((-3.0 + WALL_T * 0.5, 0.0, 0.0), 6.0, 4.0, facing="-X", openings=[])
    b.add_frontier_wall((+3.0 - WALL_T * 0.5, 0.0, 0.0), 6.0, 4.0, facing="+X", openings=[])

    # Sculpted Built-In Curved Mudbrick/Stone Steps sweeping 180° around a thick central adobe newel drum!
    b.cylinder((0.0, +0.15, 2.0), 0.72, 4.0, "oif_adobe_plaster", segs=20, bucket="struct")
    n_steps = 18
    r_in, r_out = 0.72, 2.55
    r_mid = 0.5 * (r_in + r_out)
    step_w = r_out - r_in
    # Sweep from -140 deg (SW entry) clockwise/CCW around West -> North -> East -> +90 deg (+Y upper terrace!)
    a0 = math.radians(-135.0)
    a1 = math.radians(+90.0)
    da = (a1 - a0) / n_steps
    step_h = FLOOR_H / n_steps
    prev_rail = None
    for i in range(n_steps):
        ang = a0 + (i + 0.5) * da
        tz = (i + 1) * step_h
        sx = math.cos(ang) * r_mid
        sy = +0.15 + math.sin(ang) * r_mid
        arc_d = abs(da) * r_out + 0.08
        # Solid masonry mudbrick tread block supported down by 0.28 m for authentic carved adobe look!
        b.chamfer_box((sx, sy, tz - 0.14), (step_w, arc_d, 0.28), cut=0.03, mat="oif_sandstone_floor" if i % 2 == 0 else "oif_adobe_interior", bucket="struct", rot=(0.0, 0.0, ang))
        # Curved weathered timber handrail spiraling cleanly along the inner adobe drum!
        pr = (math.cos(ang) * (r_in + 0.14), +0.15 + math.sin(ang) * (r_in + 0.14), tz + 0.96)
        if prev_rail is not None:
            b.tube(prev_rail, pr, 0.038, "oif_timber_beam", segs=8, bucket="smooth")
        prev_rail = pr
        if i % 5 == 2:
            # Recessed warm wall step lantern
            lx = math.cos(ang) * (r_out + 0.04)
            ly = +0.15 + math.sin(ang) * (r_out + 0.04)
            b.sphere((lx, ly, tz + 0.55), 0.075, "oif_emi_lantern", u_segs=8, v_segs=6, bucket="raw")

    # Upper roof terrace landing platform at exact Z=+4.0 m facing +Y exit!
    b.box((0.0, +2.25, 4.0 - 0.14), (3.0, 1.50, 0.28), "oif_sandstone_floor", bucket="monolith")
    # Parapet rim around upper terrace opening
    if not cutaway_roof:
        for sx in (-2.82, +2.82):
            b.box((sx, 0.0, 4.48), (0.36, 6.0, 0.96), "oif_adobe_plaster", bucket="monolith")
        b.box((0.0, -2.82, 4.48), (6.0, 0.36, 0.96), "oif_adobe_plaster", bucket="monolith")

    # Wave 6A Tier-3 Curved Adobe Stairwell Detailing (All 18 steps, South 1F & North terrace exits 100% clear!)
    pal = OIF_TIER3_PALETTE
    # Central adobe newel drum base anchor flange, iron tension bands & handrail support gussets
    t3.add_machined_anchor_flange(
        b, (0.0, +0.15, 0.02), outer_r=0.84, inner_r=0.68, height=0.16, bolt_count=8, gusset_count=4,
        mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
    )
    for gi in (2, 7, 12, 16):
        ang_g = a0 + (gi + 0.5) * da
        tz_g = (gi + 1) * step_h
        t3.add_gusset_bracket_rib(
            b, (math.cos(ang_g) * 0.78, +0.15 + math.sin(ang_g) * 0.78, tz_g + 0.65),
            length=0.22, height=0.24, thick=0.028, flange_w=0.07, rot=(0.0, 0.0, ang_g),
            mat="gunmetal", flange_mat="hull", bolt_mat="brass", palette=pal,
        )
        # Caged recessed stairwell step beacons mounted flush on outer stairwell walls (r = 2.58m)
        t3.add_fresnel_strobe_beacon(
            b, (math.cos(ang_g) * 2.52, +0.15 + math.sin(ang_g) * 2.52, tz_g + 0.72),
            radius=0.09, height=0.18, guard_posts=4,
            base_mat="gunmetal", cage_mat="brass", reflector_mat="brass", emitter_mat="emi_warm", palette=pal,
        )
    # High-mounted outer-wall climate louver grilles, moisture standpipe manifold, valve, hoses & junction box
    for sx_w in (-2.56, +2.56):
        t3.add_angled_louver_vent_grille(
            b, (sx_w, -1.65, 3.15), width=1.35, height=0.52, depth=0.10, blade_count=5, angle_deg=26.0,
            rot=(0.0, 0.0, math.pi * 0.5 if sx_w < 0 else -math.pi * 0.5),
            frame_mat="gunmetal", blade_mat="wood", plenum_mat="dark", bolt_mat="brass", palette=pal,
        )
    t3.add_flanged_pipe_elbow_manifold(
        b, (+2.48, -2.35, 2.35), pipe_r=0.085, bend_r=0.18, angle_deg=90.0, bolt_count=6,
        pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
    )
    t3.add_rotary_handwheel_valve(
        b, (+2.42, -2.35, 1.75), radius=0.14, spokes=4, stem_h=0.12, rot=(0.0, -math.pi * 0.5, 0.0),
        wheel_mat="accent_red", body_mat="gunmetal", stem_mat="brass", nut_mat="dark", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, (+2.50, -2.35, 2.55), (+2.50, -1.45, 3.15), (+2.50, -0.15, 3.45), (+2.50, +1.35, 3.55),
        radius=0.026, strands=3, segs=16, ring_segs=8, n_clamps=4,
        hose_mat="rubber", braid_mat="copper", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b, (+2.50, -2.25, 1.05), width=0.34, height=0.42, depth=0.12, glands_bottom=3, glands_side=2,
        rot=(0.0, 0.0, -math.pi * 0.5), box_mat="gunmetal", lid_mat="hull", gasket_mat="dark",
        gland_mat="brass", led_mat="emi_warm", palette=pal,
    )
    t3.add_recessed_hex_bolt_plate(
        b, (-2.56, +2.15, 2.15), width=0.58, height=0.72, thick=0.032, cols=2, rows=3, bolt_r=0.014,
        rot=(0.0, math.pi * 0.5, 0.0), plate_mat="gunmetal", bolt_mat="brass", recess_mat="dark", palette=pal,
    )
    # South ground doorway overhead track, flush threshold sand-trap grate & upper parapet coping drip trim
    t3.add_sliding_door_track_and_seal(
        b, (0.0, -2.60, FRONTIER_DOOR_H + 0.12), length=2.55, track_w=0.12, track_h=0.10, is_overhead=True,
        track_mat="gunmetal", rail_mat="hull", seal_mat="dark", carriage_mat="brass", palette=pal,
    )
    t3.add_grated_trench_frame(
        b, (0.0, -2.15, 0.008), length=2.1, width=0.48, depth=0.04, bar_pitch=0.14,
        frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="brass", palette=pal,
    )
    if not cutaway_roof:
        t3.add_architectural_coping_drip_trim(
            b, (0.0, -2.82, 4.94), length=5.8, width=0.36, height=0.10, joints=3,
            coping_mat="concrete", trim_mat="accent", drip_mat="gunmetal", cleat_mat="brass", palette=pal,
        )


# ---------------------------------------------------------------------------
# 11. `oif_waystation_lobby_10m` (10 × 8 × 4.2 m — Arched Caravan Waystation Reception!)
# ---------------------------------------------------------------------------
def build_oif_waystation_lobby_10m(b: FrontierInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    b.add_floor_slab(10.0, 8.0, mat="oif_sandstone_floor", walk_mat=None)
    b.chamfer_box((0.0, -0.25, 0.012), (4.2, 2.8, 0.022), cut=0.14, mat="oif_woven_cloth_red", bucket="plate")

    b.add_frontier_wall((0.0, -4.0 + WALL_T * 0.5, 0.0), 10.0, 4.2, facing="-Y",
                        openings=[{"pos": 0.0, "w": 3.0, "z0": 0.0, "z1": 2.9, "kind": "arch"}])
    b.add_frontier_wall((0.0, +4.0 - WALL_T * 0.5, 0.0), 10.0, 4.2, facing="+Y",
                        openings=[{"pos": 0.0, "w": FRONTIER_DOOR_W, "z0": 0.0, "z1": FRONTIER_DOOR_H, "kind": "arch"}])
    b.add_frontier_wall((+5.0 - WALL_T * 0.5, 0.0, 0.0), 8.0, 4.2, facing="+X",
                        openings=[{"pos": 0.0, "w": FRONTIER_DOOR_W, "z0": 0.0, "z1": FRONTIER_DOOR_H, "kind": "arch"}])
    b.add_frontier_wall((-5.0 + WALL_T * 0.5, 0.0, 0.0), 8.0, 4.2, facing="-X", openings=[])

    # Arched Caravan Reception & Docking Fee Counter on West (-X) side!
    b.include_part(mkl.build_mkl_curved_reception_counter_4m, loc=(-3.05, +0.25, 0.0), rot_deg=(0.0, 0.0, 90.0), scale=0.88,
                   mat_remap={"mk_interior_wall": "oif_adobe_interior", "mk_armor_hull": "oif_timber_beam", "mk_ceramic_tile": "oif_sandstone_floor"})
    # Illuminated Travel Schedule & Bounty Notice Board behind reception!
    b.add_atlas_screen((-4.52, +0.25, 2.15), 2.8, 1.35, facing="+X", atlas_mat="mk_signage_plate", bezel_mat="oif_timber_beam", sign_key="sector_07_transit")
    b.add_atlas_screen((-4.52, -2.35, 1.95), 1.45, 0.95, facing="+X", tile=(2, 1), atlas_mat="mk_ui_screen", bezel_mat="oif_forged_iron")

    # Cushioned Sandstone Waiting Benches & Caravan Luggage Cubbies in NE & SE corners!
    for by in (-2.55, +2.55):
        b.chamfer_box((+2.75, by, 0.25), (2.4, 0.78, 0.50), cut=0.05, mat="oif_adobe_interior", bucket="struct")
        b.box((+2.75, by, 0.53), (2.25, 0.68, 0.08), "oif_woven_cloth_red", bucket="plate")
    b.add_clay_jar((-3.85, +3.15, 0.0), scale=1.05)

    b.add_ceiling_deck(10.0, 8.0, z_top=4.2, cutaway_roof=cutaway_roof, roof_mat="oif_adobe_plaster", rib_mat="oif_timber_beam", emi_mat="oif_emi_lantern")

    # Wave 6A Tier-3 Caravan Waystation Lobby Detailing (South/North/East portals & center walk lanes 100% clear!)
    pal = OIF_TIER3_PALETTE
    # NE & SE waiting benches: bullnose timber slat decks, tufted desert bolster cushions & under-bench drawers
    for by in (-2.55, +2.55):
        t3.add_bullnose_slat_bench_deck(
            b, (+2.75, by, 0.55), length=2.35, depth=0.72, thick=0.06, slat_count=5,
            slat_mat="wood", rail_mat="gunmetal", bolt_mat="brass", spacer_mat="dark", palette=pal,
        )
        t3.add_tufted_bolster_cushion(
            b, (+2.75, by, 0.62), width=2.15, depth=0.62, thick=0.08, bolster_h=0.028, tufts_x=4, tufts_y=1,
            cushion_mat="fabric", welt_mat="wood", button_mat="brass", palette=pal,
        )
        t3.add_recessed_drawer_pull_front(
            b, (+2.75, by + (0.40 if by < 0 else -0.40), 0.26), width=1.15, height=0.30, thick=0.04,
            rot=(0.0, 0.0, math.pi if by < 0 else 0.0), front_mat="wood", recess_mat="dark",
            pull_mat="brass", trim_mat="gunmetal", palette=pal,
        )
    # Reception wall recessed MFD booking screen, keypad terminal, breaker panel & moisture conduit chase
    t3.add_recessed_mfd_bezel_screen(
        b, (-4.54, +2.45, 1.95), width=0.88, height=0.56, depth=0.10, tile="nav_starchart", hood_depth=0.07,
        rot=(0.0, 0.0, math.pi * 0.5), bezel_mat="gunmetal", recess_mat="dark", key_mat="brass",
        led_mat="emi_amber", palette=pal,
    )
    t3.add_keypad_access_terminal(
        b, (+1.72, -3.56, 1.42), width=0.20, height=0.30, depth=0.06, rot=(0.0, 0.0, math.pi),
        housing_mat="gunmetal", recess_mat="dark", key_mat="brass", scan_mat="emi_amber", status_mat="emi_warm", palette=pal,
    )
    t3.add_industrial_toggle_breaker_panel(
        b, (-4.56, -3.15, 1.85), width=0.50, height=0.62, depth=0.14, cols=3, rows=2, rot=(0.0, 0.0, math.pi * 0.5),
        panel_mat="gunmetal", frame_mat="hull", lever_mat="brass", guard_mat="accent", led_mat="emi_amber", palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b, (+4.56, +2.65, 1.95), width=0.38, height=0.48, depth=0.14, glands_bottom=3, glands_side=2,
        rot=(0.0, 0.0, -math.pi * 0.5), box_mat="gunmetal", lid_mat="hull", gasket_mat="dark",
        gland_mat="brass", led_mat="emi_warm", palette=pal,
    )
    t3.add_angled_louver_vent_grille(
        b, (-4.56, +0.25, 3.25), width=2.25, height=0.56, depth=0.10, blade_count=6, angle_deg=26.0,
        rot=(0.0, 0.0, math.pi * 0.5), frame_mat="gunmetal", blade_mat="wood", plenum_mat="dark",
        bolt_mat="brass", palette=pal,
    )
    t3.add_flanged_pipe_elbow_manifold(
        b, (-4.48, +3.45, 2.65), pipe_r=0.095, bend_r=0.20, angle_deg=90.0, bolt_count=6,
        pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, (-4.52, -3.15, 2.25), (-4.52, -1.65, 2.85), (-4.52, +0.85, 2.95), (-4.52, +3.25, 2.65),
        radius=0.028, strands=3, segs=16, ring_segs=8, n_clamps=4,
        hose_mat="rubber", braid_mat="copper", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )
    # South, North & East portal overhead blast tracks + flush entry sand-trap grate + caged beacons
    t3.add_sliding_door_track_and_seal(
        b, (0.0, -3.60, 3.02), length=3.25, track_w=0.12, track_h=0.10, is_overhead=True,
        track_mat="gunmetal", rail_mat="hull", seal_mat="dark", carriage_mat="brass", palette=pal,
    )
    t3.add_sliding_door_track_and_seal(
        b, (0.0, +3.60, FRONTIER_DOOR_H + 0.12), length=2.65, track_w=0.12, track_h=0.10, is_overhead=True,
        rot=(0.0, 0.0, math.pi), track_mat="gunmetal", rail_mat="hull", seal_mat="dark", carriage_mat="brass", palette=pal,
    )
    t3.add_sliding_door_track_and_seal(
        b, (+4.60, 0.0, FRONTIER_DOOR_H + 0.12), length=2.65, track_w=0.12, track_h=0.10, is_overhead=True,
        rot=(0.0, 0.0, math.pi * 0.5), track_mat="gunmetal", rail_mat="hull", seal_mat="dark", carriage_mat="brass", palette=pal,
    )
    t3.add_grated_trench_frame(
        b, (0.0, -2.95, 0.008), length=2.65, width=0.56, depth=0.04, bar_pitch=0.16,
        frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="brass", palette=pal,
    )
    for ly_l in (-2.55, +2.55):
        t3.add_fresnel_strobe_beacon(
            b, (+4.48, ly_l, 2.55), radius=0.11, height=0.22, guard_posts=4, rot=(math.pi, 0.0, 0.0),
            base_mat="gunmetal", cage_mat="brass", reflector_mat="brass", emitter_mat="emi_warm", palette=pal,
        )


# ---------------------------------------------------------------------------
# 12. `oif_frontier_doorway_connector_4m` (4 × 4 × 4.0 m — Flush Domed-Room Adapter!)
# ---------------------------------------------------------------------------
def build_oif_frontier_doorway_connector_4m(b: FrontierInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    b.add_floor_slab(4.0, 4.0, mat="oif_sandstone_floor", walk_mat=None)
    for sy, fac in ((-1.0, "-Y"), (+1.0, "+Y")):
        b.add_frontier_wall((0.0, sy * (2.0 - WALL_T * 0.5), 0.0), 4.0, FLOOR_H, facing=fac,
                            openings=[{"pos": 0.0, "w": FRONTIER_DOOR_W, "z0": 0.0, "z1": FRONTIER_DOOR_H, "kind": "arch"}])
    b.add_frontier_wall((-2.0 + WALL_T * 0.5, 0.0, 0.0), 4.0, FLOOR_H, facing="-X", openings=[])
    b.add_frontier_wall((+2.0 - WALL_T * 0.5, 0.0, 0.0), 4.0, FLOOR_H, facing="+X", openings=[])

    # Warm recessed wall lantern sconces & overhead timber lintel vigas
    for sx in (-1.0, 1.0):
        b.cylinder((sx * 1.56, 0.0, 2.05), 0.085, 0.22, "oif_emi_lantern", segs=12, bucket="raw")
    b.add_ceiling_deck(4.0, 4.0, z_top=FLOOR_H, cutaway_roof=cutaway_roof, roof_mat="oif_adobe_plaster", rib_mat="oif_timber_beam", emi_mat="oif_emi_lantern")

    # Wave 6A Tier-3 Flush Doorway Connector Detailing (2.4m x 2.75m South->North walk corridor stays 100% clear!)
    # All side-wall details sit flush at |X| >= 1.46m (strictly clear of |X| <= 1.20m doorway opening!).
    pal = OIF_TIER3_PALETTE
    # South & North doorway overhead blast tracks + jamb reinforcement bolt plates
    for sy_c, rot_c in ((-1.60, 0.0), (+1.60, math.pi)):
        t3.add_sliding_door_track_and_seal(
            b, (0.0, sy_c, FRONTIER_DOOR_H + 0.12), length=2.55, track_w=0.12, track_h=0.10, is_overhead=True,
            rot=(0.0, 0.0, rot_c), track_mat="gunmetal", rail_mat="hull", seal_mat="dark",
            carriage_mat="brass", palette=pal,
        )
    # Flush side-wall air-equalizer louver grilles, caged lanterns, gusset brackets & jamb hardware
    for sx in (-1.0, 1.0):
        t3.add_angled_louver_vent_grille(
            b, (sx * 1.56, 0.0, 2.85), width=1.45, height=0.52, depth=0.09, blade_count=5, angle_deg=26.0,
            rot=(0.0, 0.0, math.pi * 0.5 if sx < 0 else -math.pi * 0.5),
            frame_mat="gunmetal", blade_mat="wood", plenum_mat="dark", bolt_mat="brass", palette=pal,
        )
        t3.add_fresnel_strobe_beacon(
            b, (sx * 1.50, 0.0, 2.05), radius=0.095, height=0.22, guard_posts=4,
            base_mat="gunmetal", cage_mat="brass", reflector_mat="brass", emitter_mat="emi_warm", palette=pal,
        )
        for sy_g in (-0.95, +0.95):
            t3.add_gusset_bracket_rib(
                b, (sx * 1.46, sy_g, 3.25), length=0.34, height=0.32, thick=0.030, flange_w=0.08,
                rot=(0.0, 0.0, 0.0 if sx < 0 else math.pi), mat="gunmetal", flange_mat="hull",
                bolt_mat="brass", palette=pal,
            )
            t3.add_recessed_hex_bolt_plate(
                b, (sx * 1.58, sy_g, 1.25), width=0.46, height=0.58, thick=0.03, cols=2, rows=3, bolt_r=0.013,
                rot=(0.0, -sx * math.pi * 0.5, 0.0), plate_mat="gunmetal", bolt_mat="brass",
                recess_mat="dark", palette=pal,
            )
    # Exposed moisture-line riser manifold, handwheel valve, breaker panel, junction box, keypad & braided conduit
    t3.add_flanged_pipe_elbow_manifold(
        b, (-1.52, -0.75, 2.25), pipe_r=0.075, bend_r=0.16, angle_deg=90.0, bolt_count=6,
        pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="brass", palette=pal,
    )
    t3.add_rotary_handwheel_valve(
        b, (-1.48, -0.75, 1.65), radius=0.13, spokes=4, stem_h=0.10, rot=(0.0, math.pi * 0.5, 0.0),
        wheel_mat="accent_red", body_mat="gunmetal", stem_mat="brass", nut_mat="dark", palette=pal,
    )
    t3.add_braided_hose_loom(
        b, (-1.54, -1.15, 2.45), (-1.54, -0.35, 2.55), (-1.54, +0.45, 2.55), (-1.54, +1.15, 2.35),
        radius=0.024, strands=3, segs=14, ring_segs=8, n_clamps=3,
        hose_mat="rubber", braid_mat="copper", clamp_mat="gunmetal", accent_mat="accent", palette=pal,
    )
    t3.add_industrial_toggle_breaker_panel(
        b, (+1.56, +0.85, 1.55), width=0.44, height=0.54, depth=0.12, cols=2, rows=2,
        rot=(0.0, 0.0, -math.pi * 0.5), panel_mat="gunmetal", frame_mat="hull", lever_mat="brass",
        guard_mat="accent", led_mat="emi_amber", palette=pal,
    )
    t3.add_cable_gland_junction_box(
        b, (+1.56, -0.85, 1.55), width=0.34, height=0.42, depth=0.12, glands_bottom=3, glands_side=2,
        rot=(0.0, 0.0, -math.pi * 0.5), box_mat="gunmetal", lid_mat="hull", gasket_mat="dark",
        gland_mat="brass", led_mat="emi_warm", palette=pal,
    )
    t3.add_keypad_access_terminal(
        b, (-1.56, +0.85, 1.42), width=0.18, height=0.28, depth=0.06, rot=(0.0, 0.0, math.pi * 0.5),
        housing_mat="gunmetal", recess_mat="dark", key_mat="brass", scan_mat="emi_warm", status_mat="emi_amber", palette=pal,
    )
    # Flush center sandstone-curbed sand-trap floor grate (Z = 0.008m — zero trip hazard!)
    t3.add_grated_trench_frame(
        b, (0.0, 0.0, 0.008), length=2.6, width=0.68, depth=0.04, bar_pitch=0.14,
        rot=(0.0, 0.0, math.pi * 0.5), frame_mat="gunmetal", grate_mat="grate", trough_mat="dark",
        bolt_mat="brass", palette=pal,
    )


# ===========================================================================
# 12-Part Frontier Interior Catalog
# ===========================================================================
OIF_CATALOG: list[dict[str, Any]] = [
    {
        "id": "oif_domed_homestead_living_8m",
        "category": "quarters",
        "footprint_m": [8.0, 8.0, 4.6],
        "builder": build_oif_domed_homestead_living_8m,
        "floor_z_levels": [0.0],
        "portals": [
            {"id": "south", "pos": [0.0, -4.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": FRONTIER_DOOR_W, "height_m": FRONTIER_DOOR_H},
            {"id": "north", "pos": [0.0, +4.0, 0.0], "normal": [0.0, +1.0, 0.0], "width_m": FRONTIER_DOOR_W, "height_m": FRONTIER_DOOR_H},
            {"id": "east",  "pos": [+4.0, 0.0, 0.0], "normal": [+1.0, 0.0, 0.0], "width_m": FRONTIER_DOOR_W, "height_m": FRONTIER_DOOR_H},
        ],
        "internal_walks": [[[0.0, -4.0, 0.0], [0.0, 0.0, 0.0], [0.0, +4.0, 0.0]], [[0.0, 0.0, 0.0], [+4.0, 0.0, 0.0]]],
        "desc": "8x8x4.6m Plastered Domed Homestead Living Hall with curved oculus vault, recessed banquettes, hearth counter, clay jars & desert rug",
    },
    {
        "id": "oif_domed_sleeping_alcove_6m",
        "category": "quarters",
        "footprint_m": [6.0, 6.0, 4.2],
        "builder": build_oif_domed_sleeping_alcove_6m,
        "floor_z_levels": [0.0],
        "portals": [{"id": "south", "pos": [0.0, -3.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": FRONTIER_DOOR_W, "height_m": FRONTIER_DOOR_H}],
        "internal_walks": [[[0.0, -3.0, 0.0], [0.0, 0.0, 0.0], [0.0, +1.2, 0.0]]],
        "desc": "6x6x4.2m Domed Desert Sleeping Alcove with twin inset bunk niches, woven blankets, lantern sconces & storage chest",
    },
    {
        "id": "oif_courtyard_arch_passage_6m",
        "category": "corridor",
        "footprint_m": [6.0, 6.0, 4.0],
        "builder": build_oif_courtyard_arch_passage_6m,
        "floor_z_levels": [0.0],
        "portals": [
            {"id": "exterior_south", "pos": [0.0, -3.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 2.8, "height_m": 2.9, "exterior": True},
            {"id": "interior_north", "pos": [0.0, +3.0, 0.0], "normal": [0.0, +1.0, 0.0], "width_m": 2.8, "height_m": 2.9},
        ],
        "internal_walks": [[[0.0, -3.0, 0.0], [0.0, 0.0, 0.0], [0.0, +3.0, 0.0]]],
        "desc": "6x6x4m Shaded Vaulted Courtyard Arch Passage with timber vigas, bench nook, clay water urns & cloth shade valance",
    },
    {
        "id": "oif_cistern_pump_vault_8m",
        "category": "engineering",
        "footprint_m": [8.0, 8.0, 4.0],
        "builder": build_oif_cistern_pump_vault_8m,
        "floor_z_levels": [0.0],
        "portals": [{"id": "south", "pos": [0.0, -4.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": FRONTIER_DOOR_W, "height_m": FRONTIER_DOOR_H}],
        "internal_walks": [[[0.0, -4.0, 0.0], [0.0, -2.4, 0.0], [-2.5, -1.4, 0.0]], [[0.0, -2.4, 0.0], [+2.5, -1.4, 0.0]]],
        "desc": "8x8x4m Sunken Circular Stone Water Cistern & Moisture-Condenser Pump Vault with translucent water, rusted pipes, gauges & valves",
    },
    {
        "id": "oif_cantina_bar_main_12m",
        "category": "social",
        "footprint_m": [12.0, 10.0, 4.4],
        "builder": build_oif_cantina_bar_main_12m,
        "floor_z_levels": [0.0],
        "portals": [
            {"id": "south", "pos": [0.0, -5.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 3.2, "height_m": 2.9},
            {"id": "east",  "pos": [+6.0, 0.0, 0.0], "normal": [+1.0, 0.0, 0.0], "width_m": FRONTIER_DOOR_W, "height_m": FRONTIER_DOOR_H},
        ],
        "internal_walks": [[[0.0, -5.0, 0.0], [0.0, -1.5, 0.0], [+3.5, -0.5, 0.0], [+6.0, 0.0, 0.0]], [[0.0, -1.5, 0.0], [-2.2, -1.2, 0.0], [-2.2, +1.8, 0.0]]],
        "desc": "12x10x4.4m Frontier Cantina Bar with curved counter, glowing bottle tower, bar stools, 3 sunken arched booths, timber beams & stage nook",
    },
    {
        "id": "oif_smuggler_vault_room_10m",
        "category": "tactical",
        "footprint_m": [10.0, 8.0, 4.0],
        "builder": build_oif_smuggler_vault_room_10m,
        "floor_z_levels": [0.0],
        "portals": [{"id": "south", "pos": [0.0, -4.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 2.6, "height_m": FRONTIER_DOOR_H}],
        "internal_walks": [[[0.0, -4.0, 0.0], [0.0, -1.6, 0.0], [-1.8, -0.6, 0.0], [-1.8, +1.8, 0.0], [+2.0, +1.8, 0.0], [+2.0, -0.8, 0.0]]],
        "desc": "10x8x4m Hidden Blast-Door Smuggler Vault with contraband crates, glowing cyan holo-map table, weapon stash & encrypted comms",
    },
    {
        "id": "oif_salvage_mechanic_bay_12m",
        "category": "engineering",
        "footprint_m": [12.0, 10.0, 4.4],
        "builder": build_oif_salvage_mechanic_bay_12m,
        "floor_z_levels": [0.0],
        "portals": [
            {"id": "exterior_south", "pos": [0.0, -5.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 6.0, "height_m": 3.6, "exterior": True},
            {"id": "interior_north", "pos": [0.0, +5.0, 0.0], "normal": [0.0, +1.0, 0.0], "width_m": FRONTIER_DOOR_W, "height_m": FRONTIER_DOOR_H},
        ],
        "internal_walks": [[[0.0, -5.0, 0.0], [+2.2, -2.0, 0.0], [+2.2, +2.6, 0.0], [0.0, +5.0, 0.0]]],
        "desc": "12x10x4.4m Open Arched Salvage Mechanic Garage Bay with suspended thruster nacelle on A-frame chain hoist, workbenches & cable reels",
    },
    {
        "id": "oif_frontier_clinic_bay_8m",
        "category": "medical",
        "footprint_m": [8.0, 8.0, 4.0],
        "builder": build_oif_frontier_clinic_bay_8m,
        "floor_z_levels": [0.0],
        "portals": [{"id": "south", "pos": [0.0, -4.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": FRONTIER_DOOR_W, "height_m": FRONTIER_DOOR_H}],
        "internal_walks": [[[0.0, -4.0, 0.0], [0.0, -1.2, 0.0], [-1.8, -0.4, 0.0]], [[0.0, -1.2, 0.0], [+1.5, -0.2, 0.0]]],
        "desc": "8x8x4m Rustic Desert Frontier Clinic Bay with weathered scanner med-cot, apothecary supply shelves & diagnostic monitor",
    },
    {
        "id": "oif_trader_storage_cellar_8m",
        "category": "storage",
        "footprint_m": [8.0, 8.0, 4.0],
        "builder": build_oif_trader_storage_cellar_8m,
        "floor_z_levels": [0.0],
        "portals": [{"id": "south", "pos": [0.0, -4.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": FRONTIER_DOOR_W, "height_m": FRONTIER_DOOR_H}],
        "internal_walks": [[[0.0, -4.0, 0.0], [0.0, -0.5, 0.0], [0.0, +1.5, 0.0]]],
        "desc": "8x8x4m Vaulted Trader Storage Cellar with stacked ribbed spice barrels, plump woven grain sacks, brass scales & ledger desk",
    },
    {
        "id": "oif_interior_adobe_stairs_6m",
        "category": "vertical",
        "footprint_m": [6.0, 6.0, 4.0],
        "builder": build_oif_interior_adobe_stairs_6m,
        "floor_z_levels": [0.0, 4.0],
        "portals": [
            {"id": "south_1f",       "pos": [0.0, -3.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": FRONTIER_DOOR_W, "height_m": FRONTIER_DOOR_H},
            {"id": "terrace_north",  "pos": [0.0, +3.0, 4.0], "normal": [0.0, +1.0, 0.0], "width_m": FRONTIER_DOOR_W, "height_m": FRONTIER_DOOR_H, "exterior": True},
        ],
        "stair_links": [{"from": [-1.15, -1.10, 0.0], "to": [0.0, +2.0, 4.0], "width_m": 1.80}],
        "internal_walks": [[[0.0, -3.0, 0.0], [-1.15, -1.10, 0.0], [-1.60, +0.40, 1.4], [-0.40, +1.75, 2.8], [0.0, +2.25, 4.0], [0.0, +3.0, 4.0]]],
        "desc": "6x6x4m Built-in Curved Plastered Adobe/Stone Spiral Stairs linking Ground Floor (Z=0) up to Upper Roof Terrace (Z=+4m)",
    },
    {
        "id": "oif_waystation_lobby_10m",
        "category": "social",
        "footprint_m": [10.0, 8.0, 4.2],
        "builder": build_oif_waystation_lobby_10m,
        "floor_z_levels": [0.0],
        "portals": [
            {"id": "exterior_south", "pos": [0.0, -4.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 3.0, "height_m": 2.9, "exterior": True},
            {"id": "north",          "pos": [0.0, +4.0, 0.0], "normal": [0.0, +1.0, 0.0], "width_m": FRONTIER_DOOR_W, "height_m": FRONTIER_DOOR_H},
            {"id": "east",           "pos": [+5.0, 0.0, 0.0], "normal": [+1.0, 0.0, 0.0], "width_m": FRONTIER_DOOR_W, "height_m": FRONTIER_DOOR_H},
        ],
        "internal_walks": [[[0.0, -4.0, 0.0], [0.0, 0.0, 0.0], [0.0, +4.0, 0.0]], [[0.0, 0.0, 0.0], [+5.0, 0.0, 0.0]]],
        "desc": "10x8x4.2m Arched Caravan Waystation Reception Lobby with curved booking counter, travel notice board & waiting benches",
    },
    {
        "id": "oif_frontier_doorway_connector_4m",
        "category": "corridor",
        "footprint_m": [4.0, 4.0, 4.0],
        "builder": build_oif_frontier_doorway_connector_4m,
        "floor_z_levels": [0.0],
        "portals": [
            {"id": "south", "pos": [0.0, -2.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": FRONTIER_DOOR_W, "height_m": FRONTIER_DOOR_H},
            {"id": "north", "pos": [0.0, +2.0, 0.0], "normal": [0.0, +1.0, 0.0], "width_m": FRONTIER_DOOR_W, "height_m": FRONTIER_DOOR_H},
        ],
        "internal_walks": [[[0.0, -2.0, 0.0], [0.0, 0.0, 0.0], [0.0, +2.0, 0.0]]],
        "desc": "4x4x4m Clean Flush Vaulted Frontier Doorway Connector Adapter linking adjacent domed rooms with zero void gaps",
    },
]
OIF_BY_ID: dict[str, dict[str, Any]] = {spec["id"]: spec for spec in OIF_CATALOG}


def build_oif_kit_cache(
    mats: dict[str, bpy.types.Material] | None = None,
    *,
    part_ids: list[str] | None = None,
    cutaway_roof: bool = False,
    theme: str = "kharis_adobe",
    export_dir: str | None = None,
    verbose: bool = True,
) -> tuple[dict[str, bpy.types.Mesh], dict[str, Any]]:
    theme_mats = mats if mats is not None else build_oif_materials(theme=theme)
    return oim.build_kit_cache_generic(
        kit_id="outpost_interior_frontier_kit",
        ue_folder=OIF_UE_FOLDER,
        catalog=OIF_CATALOG,
        builder_cls=FrontierInteriorBuilder,
        theme_mats=theme_mats,
        part_ids=part_ids,
        cutaway_roof=cutaway_roof,
        export_dir=export_dir,
        verbose=verbose,
    )


def export_all_oif_kit(out_dir: str = OIF_OUT_DIR) -> dict[str, Any]:
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    _cache, manifest = build_oif_kit_cache(export_dir=out_dir, verbose=True)
    return manifest


if __name__ == "__main__":
    export_all_oif_kit()
