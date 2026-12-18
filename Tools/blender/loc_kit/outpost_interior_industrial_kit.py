#!/usr/bin/env python3
"""SpaceGame Walkable Multi-Room Outpost Interior Kit — Industrial Mine & Refinery
(`outpost_interior_industrial_kit.py`).

Builds and exports 14 cohesive, Nanite-tier, dual-scale scanned-PBR modular mine, quarry &
refinery interior rooms, two-story molten smelter catwalk hall, subsurface drill bunker,
heavy corridors, stairwells, mine shaft elevator lobby, fabrication workshop, high-voltage
substation, decon locker bay, ore assay lab, cargo loading dock & rock-cut steel-arch mine
tunnels into:
    `SourceAssets/generated/loc_kit/outpost_interior_industrial_kit/` (`oii_*`)

Usage (ALWAYS run on live AWS NVIDIA L4 GPU — NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/outpost_interior_industrial_kit.py \\
      --sync-out SourceAssets/generated/loc_kit/outpost_interior_industrial_kit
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

OII_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", "outpost_interior_industrial_kit")
OII_UE_FOLDER = "/Game/Art/Modular/OutpostInteriorIndustrialKit"

FLOOR_H = oim.FLOOR_H
WALL_T = oim.WALL_T
DOOR_W = oim.DOOR_W
DOOR_H = oim.DOOR_H

# ---------------------------------------------------------------------------
# Industrial Mine & Refinery Scanned-PBR Material Slots (ZERO dark_metal!)
# ---------------------------------------------------------------------------
OII_EXTRA_SLOTS: list[str] = [
    "oii_concrete_wall",       # Heavy board-formed industrial concrete bunker wall (`concrete_brutalist`)
    "oii_concrete_floor",      # Oil-stained poured concrete factory/mine floor (`concrete_brutalist`)
    "oii_steel_girder",        # Oxidized heavy structural steel I-beams & arches (`painted_steel`)
    "oii_rusted_cladding",     # Weathered corrugated/plated refinery housing (`corrugated_rust`)
    "oii_hazard_yellow",       # Bold OSHA/industrial safety yellow rails & stripes (`painted_steel`)
    "oii_hazard_black",        # Deep matte industrial carbon-black trim & dampers (`concrete_brutalist`)
    "oii_grate_catwalk",       # Heavy open steel-grate catwalks & stair treads (`rusty_grate` ONLY on grates!)
    "oii_rock_tunnel",         # Raw blasted subsurface basalt/ironstone tunnel rock (`cliff_rock`)
    "oii_red_ore_rock",        # Iron-rich red/ochre subsurface ore vein & cart fill (`red_cliff_rock`)
    "oii_timber_lagging",      # Heavy creosote-soaked mine lagging & cribbing (`weathered_wood`)
    "oii_copper_busbar",       # High-voltage substation copper coils & busbars (`brushed_titanium`)
    "oii_ceramic_insulator",   # Glazed industrial white-grey high-voltage insulators (`interior_plaster`)
    "oii_lab_panel",           # Clean grey-white assay laboratory dado panels (`interior_plaster`)
    "oii_glass_armored",       # Clear armored control-gallery observation glass
    # Dedicated Industrial Practical Emissives
    "oii_emi_molten",          # Blazing incandescent molten slag / furnace vat orange-gold glow!
    "oii_emi_amber",           # Warm caged sodium industrial work-lamp amber glow
    "oii_emi_cyan",            # Crisp drill telemetry / assay spectrometer / decon cyan glow
    "oii_emi_cool",            # Bright overhead workshop / lab work-light white glow
    "oii_emi_red",             # High-voltage / blast warning beacon red glow
    "oii_emi_ore_crystal",     # Glowing mineral assay sample teal-emerald crystal glow
]

OII_SLOTS: list[str] = list(dict.fromkeys(oim.OIM_SLOTS + OII_EXTRA_SLOTS))
OII_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(OII_SLOTS)}

# Wave 6D Grimy Industrial Refinery/Mine Tier-3 Semantic Palette (100% Opaque, Valid UE 5.8 MIs — ZERO glass!)
OII_TIER3_PALETTE: dict[str, str] = {
    "hull": "oii_rusted_cladding",
    "gunmetal": "oii_steel_girder",
    "frame": "oii_steel_girder",
    "dark": "oi_mil_dark_recess",
    "chrome": "mk_chrome",
    "brass": "oii_copper_busbar",
    "copper": "oii_copper_busbar",
    "rubber": "oi_mil_dark_recess",
    "fabric": "oi_mil_bunk_fabric",
    "wood": "oii_timber_lagging",
    "concrete": "oii_concrete_wall",
    "grate": "oii_grate_catwalk",
    "ceramic": "oii_ceramic_insulator",
    "accent": "oii_rusted_cladding",
    "accent_red": "mk_accent_red",
    "accent_blue": "oi_mil_med_teal",
    "hazard": "oii_hazard_yellow",
    "emi_cyan": "oii_emi_cyan",
    "emi_amber": "oii_emi_amber",
    "emi_warm": "oii_emi_amber",
    "emi_red": "oii_emi_red",
    "emi_green": "oii_emi_ore_crystal",
    "ui_screen": "mk_ui_screen",
    "signage": "mk_signage_plate",
}

OII_DONOR_GLASS_REMAP: dict[str, str] = {
    **oim.OIM_DONOR_GLASS_REMAP,
    "mkh_eva_visor_gold": "oii_copper_busbar",
    "mkf_bottle_amber": "oii_emi_amber",
    "mkf_bottle_green": "oii_emi_ore_crystal",
    "oi_holo_cyan": "oii_emi_cyan",
    "oi_holo_amber": "oii_emi_amber",
}


def build_oii_materials(*, theme: str = "foundry_refinery") -> dict[str, bpy.types.Material]:
    """Builds all distinct scanned-PBR materials for `outpost_interior_industrial_kit` (`oii_*`)."""
    pfx = f"OII_{theme}"
    mats = oim.build_oim_materials(theme="desert_fortress" if theme == "kharis_mine" else "military_fortress")
    arid_rock = theme == "kharis_mine"

    extra: dict[str, bpy.types.Material] = {
        "oii_concrete_wall": oim.make_world_pbr(
            f"{pfx}_ConcreteWall", "concrete_brutalist",
            tint=(0.50, 0.48, 0.44) if not arid_rock else (0.56, 0.47, 0.39),
            metallic=0.04, rough_lo=0.54, rough_hi=0.84,
            scan_scale=0.44, bump_strength=0.78, panel_scale=0.22, panel_seam_strength=0.54,
            panel_var=0.070, grime_amount=0.32,
        ),
        "oii_concrete_floor": oim.make_world_pbr(
            f"{pfx}_ConcreteFloor", "concrete_brutalist",
            tint=(0.28, 0.27, 0.26), metallic=0.06, rough_lo=0.44, rough_hi=0.78,
            scan_scale=0.52, bump_strength=0.66, panel_scale=0.40, panel_seam_strength=0.44,
            panel_var=0.055, grime_amount=0.36,
        ),
        "oii_steel_girder": oim.make_world_pbr(
            f"{pfx}_SteelGirder", "painted_steel",
            tint=(0.24, 0.27, 0.31), metallic=0.78, rough_lo=0.32, rough_hi=0.60,
            scan_scale=0.64, bump_strength=0.62, panel_scale=0.28, panel_seam_strength=0.32,
            panel_var=0.050, grime_amount=0.28,
        ),
        "oii_rusted_cladding": oim.make_world_pbr(
            f"{pfx}_RustedCladding", "corrugated_rust",
            tint=(0.56, 0.32, 0.20), metallic=0.52, rough_lo=0.46, rough_hi=0.82,
            scan_scale=0.58, bump_strength=0.90, panel_scale=0.30, panel_seam_strength=0.36,
            panel_var=0.065, grime_amount=0.42,
        ),
        "oii_hazard_yellow": oim.make_world_pbr(
            f"{pfx}_HazardYellow", "painted_steel",
            tint=(0.92, 0.66, 0.08), metallic=0.26, rough_lo=0.38, rough_hi=0.64,
            scan_scale=0.72, bump_strength=0.48, panel_scale=0.55, panel_seam_strength=0.22,
            panel_var=0.045, grime_amount=0.28,
        ),
        "oii_hazard_black": oim.make_world_pbr(
            f"{pfx}_HazardBlack", "concrete_brutalist",
            tint=(0.075, 0.078, 0.082), metallic=0.24, rough_lo=0.52, rough_hi=0.78,
            scan_scale=0.68, bump_strength=0.56, panel_scale=0.0, panel_seam_strength=0.0,
            grime_amount=0.30,
        ),
        "oii_grate_catwalk": oim.make_world_pbr(
            f"{pfx}_GrateCatwalk", "rusty_grate",
            tint=(0.30, 0.29, 0.28), metallic=0.82, rough_lo=0.36, rough_hi=0.70,
            scan_scale=1.50, bump_strength=0.96, panel_scale=0.0, panel_seam_strength=0.0,
            grime_amount=0.40,
        ),
        "oii_rock_tunnel": oim.make_world_pbr(
            f"{pfx}_RockTunnel", "red_cliff_rock" if arid_rock else "cliff_rock",
            tint=(0.52, 0.30, 0.20) if arid_rock else (0.28, 0.27, 0.26),
            metallic=0.0, rough_lo=0.74, rough_hi=0.95,
            scan_scale=0.38, bump_strength=1.10, panel_scale=0.0, panel_seam_strength=0.0,
            grime_amount=0.36,
        ),
        "oii_red_ore_rock": oim.make_world_pbr(
            f"{pfx}_RedOreRock", "red_cliff_rock",
            tint=(0.68, 0.30, 0.16), metallic=0.14, rough_lo=0.62, rough_hi=0.88,
            scan_scale=0.65, bump_strength=0.96, panel_scale=0.0, panel_seam_strength=0.0,
            grime_amount=0.30,
        ),
        "oii_timber_lagging": oim.make_world_pbr(
            f"{pfx}_TimberLagging", "weathered_wood",
            tint=(0.40, 0.28, 0.18), metallic=0.0, rough_lo=0.62, rough_hi=0.88,
            scan_scale=0.80, bump_strength=0.82, panel_scale=0.52, panel_seam_strength=0.36,
            panel_var=0.070, grime_amount=0.36,
        ),
        "oii_copper_busbar": oim.make_world_pbr(
            f"{pfx}_CopperBusbar", "brushed_titanium",
            tint=(0.86, 0.44, 0.18), metallic=0.92, rough_lo=0.18, rough_hi=0.36,
            scan_scale=0.74, bump_strength=0.38, panel_scale=0.0, panel_seam_strength=0.0,
            grime_amount=0.14,
        ),
        "oii_ceramic_insulator": oim.make_world_pbr(
            f"{pfx}_CeramicInsulator", "interior_plaster",
            tint=(0.86, 0.88, 0.90), metallic=0.04, rough_lo=0.18, rough_hi=0.34,
            scan_scale=0.80, bump_strength=0.22, panel_scale=0.0, panel_seam_strength=0.0,
            grime_amount=0.10, coat_weight=0.35, coat_rough=0.16,
        ),
        "oii_lab_panel": oim.make_world_pbr(
            f"{pfx}_LabPanel", "interior_plaster",
            tint=(0.76, 0.80, 0.82), metallic=0.08, rough_lo=0.28, rough_hi=0.48,
            scan_scale=0.60, bump_strength=0.34, panel_scale=0.36, panel_seam_strength=0.38,
            panel_var=0.032, grime_amount=0.12,
        ),
        # Wave 6D: legacy fallback kept 100% opaque — never emitted by Wave 6D builders!
        "oii_glass_armored": oim.make_world_pbr(
            f"{pfx}_ArmoredRecessFallback", "brushed_titanium",
            tint=(0.08, 0.10, 0.12), metallic=0.65, rough_lo=0.22, rough_hi=0.40,
            scan_scale=0.80, bump_strength=0.24, panel_scale=0.0, panel_seam_strength=0.0,
            grime_amount=0.14,
        ),
        "oii_emi_molten": pbr.get_emissive_material(f"{pfx}_EmiMolten", (1.00, 0.34, 0.04), strength=15.0),
        "oii_emi_amber": pbr.get_emissive_material(f"{pfx}_EmiAmber", (1.00, 0.62, 0.16), strength=8.8),
        "oii_emi_cyan": pbr.get_emissive_material(f"{pfx}_EmiCyan", (0.14, 0.88, 0.96), strength=7.8),
        "oii_emi_cool": pbr.get_emissive_material(f"{pfx}_EmiCool", (0.94, 0.96, 0.98), strength=7.4),
        "oii_emi_red": pbr.get_emissive_material(f"{pfx}_EmiRed", (1.00, 0.14, 0.06), strength=9.5),
        "oii_emi_ore_crystal": pbr.get_emissive_material(f"{pfx}_EmiOreCrystal", (0.18, 0.94, 0.68), strength=7.6),
    }
    mats.update(extra)
    return mats


class IndustrialInteriorBuilder(oim.OutpostInteriorBuilder):
    SLOTS = OII_SLOTS
    SLOT_IDX = OII_SLOT_IDX
    BUCKETS = oim.OI_BUCKETS
    TIER3_PALETTE = OII_TIER3_PALETTE
    DONOR_GLASS_REMAP = OII_DONOR_GLASS_REMAP

    def add_hazard_kickstrip(self, p0: tuple[float, float, float], p1: tuple[float, float, float], height: float = 0.24) -> None:
        """Alternating yellow-black industrial hazard stripe bar along floor/wall baseboards."""
        from mathutils import Vector
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        L = d.length
        if L < 0.2:
            return
        ang = math.atan2(d.y, d.x)
        n = max(4, int(round(L / 0.38)))
        seg_l = L / n
        for i in range(n):
            mid = v0.lerp(v1, (i + 0.5) / n)
            mat = "oii_hazard_yellow" if i % 2 == 0 else "oii_hazard_black"
            self.box((mid.x, mid.y, mid.z + height * 0.5), (seg_l + 0.004, 0.06, height), mat, bucket="fine", rot=(0.0, 0.0, ang))

    def add_mine_rail_track(
        self,
        center: tuple[float, float, float],
        length: float,
        *,
        axis: str = "Y",
        gauge: float = 1.05,
    ) -> None:
        """Narrow-gauge recessed steel mine rail track with timber sleepers."""
        from mathutils import Matrix, Vector
        cx, cy, cz = center
        rot_z = 0.0 if axis == "Y" else math.pi * 0.5
        self.push_xform(Matrix.Translation(Vector((cx, cy, cz))) @ Matrix.Rotation(rot_z, 4, "Z"))
        n_ties = max(4, int(round(length / 0.62)))
        for i in range(n_ties):
            ty = -length * 0.5 + length * (i + 0.5) / n_ties
            self.box((0.0, ty, 0.014), (gauge + 0.44, 0.14, 0.028), "oii_timber_lagging", bucket="fine")
        for sx in (-1.0, 1.0):
            self.box((sx * gauge * 0.5, 0.0, 0.042), (0.065, length, 0.055), "oii_steel_girder", bucket="fine")
        self.pop_xform()

    def add_ore_cart(self, center: tuple[float, float, float], *, rot_z_deg: float = 0.0, loaded: bool = True) -> None:
        """Heavy riveted steel mine ore cart filled with glowing-veined red iron ore."""
        from mathutils import Matrix, Vector
        self.push_xform(Matrix.Translation(Vector(center)) @ Matrix.Rotation(math.radians(rot_z_deg), 4, "Z"))
        # Axles & flanged steel wheels resting on rail top (Z=0.07)
        for wy in (-0.52, +0.52):
            self.cylinder((0.0, wy, 0.22), 0.04, 1.18, "oii_steel_girder", segs=10, rot=(0.0, math.pi * 0.5, 0.0), bucket="smooth")
            for wx in (-0.52, +0.52):
                self.cylinder((wx, wy, 0.22), 0.18, 0.08, "oii_hazard_black", segs=16, rot=(0.0, math.pi * 0.5, 0.0), bucket="mech")
        # Chassis frame + trapezoidal steel hopper body
        self.box((0.0, 0.0, 0.34), (1.16, 1.72, 0.12), "oii_steel_girder", bucket="mech")
        r0 = [(-0.52, -0.78, 0.40), (+0.52, -0.78, 0.40), (+0.52, +0.78, 0.40), (-0.52, +0.78, 0.40)]
        r1 = [(-0.68, -0.92, 1.18), (+0.68, -0.92, 1.18), (+0.68, +0.92, 1.18), (-0.68, +0.92, 1.18)]
        self.loft_rings([r0, r1], mat="oii_rusted_cladding", bucket="plate", cap_start=True, cap_end=False)
        self.box((0.0, 0.0, 1.18), (1.42, 1.90, 0.07), "oii_hazard_yellow", bucket="mech")
        if loaded:
            # Craggy heaped ore boulders inside cart
            for ox, oy, oz, rad in ((-0.22, -0.32, 1.16, 0.34), (+0.24, +0.18, 1.22, 0.38), (0.0, -0.05, 1.28, 0.32), (-0.18, +0.42, 1.14, 0.30)):
                self.sphere((ox, oy, oz), rad, "oii_red_ore_rock", u_segs=8, v_segs=6, bucket="mega")
            self.sphere((+0.12, -0.18, 1.38), 0.10, "oii_emi_ore_crystal", u_segs=8, v_segs=6, bucket="raw")
        self.pop_xform()

    def add_horseshoe_tunnel_rib(self, y_pos: float, width: float = 4.6, height: float = 3.55, *, cutaway_roof: bool = False) -> None:
        """Curved bolted steel horseshoe mine support arch rib with lagging plates."""
        hw = width * 0.5
        # Vertical haunch posts (Z = 0..2.1 m)
        for sx in (-1.0, 1.0):
            self.chamfer_box((sx * hw, y_pos, 1.05), (0.24, 0.28, 2.10), cut=0.03, mat="oii_steel_girder", bucket="struct")
            self.box((sx * (hw + 0.14), y_pos, 1.05), (0.08, 0.42, 2.00), "oii_timber_lagging", bucket="plate")
        if cutaway_roof:
            # Stub shoulders curving inward cleanly for cutaway readability
            for sx in (-1.0, 1.0):
                self.chamfer_box((sx * (hw - 0.22), y_pos, 2.38), (0.24, 0.28, 0.72), cut=0.03, mat="oii_steel_girder", bucket="struct", rot=(0.0, sx * math.radians(-26.0), 0.0))
            return
        # Full curved steel horseshoe crown arch (8 segments from angle 0..pi)
        r_arch = hw
        z_spring = 2.05
        n_seg = 10
        for i in range(n_seg):
            a0 = math.pi * i / n_seg
            a1 = math.pi * (i + 1) / n_seg
            p0 = (math.cos(a0) * r_arch, y_pos, z_spring + math.sin(a0) * (height - z_spring))
            p1 = (math.cos(a1) * r_arch, y_pos, z_spring + math.sin(a1) * (height - z_spring))
            self.beam(p0, p1, 0.24, 0.26, "oii_steel_girder", bucket="struct")


# ===========================================================================
# 14 INDUSTRIAL MINE & REFINERY WALKABLE INTERIOR MODULES (`oii_*`)
# ===========================================================================

# ---------------------------------------------------------------------------
# 1. `oii_ore_control_gallery_12m` (12 × 8 × 4.0 m — Elevated Smelter/Drill Control Room!)
# ---------------------------------------------------------------------------
def build_oii_ore_control_gallery_12m(b: IndustrialInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    b.add_floor_slab(12.0, 8.0, mat="oii_concrete_floor", walk_mat=None)
    b.add_grate_trench_strip((0.0, +0.5, 0.0), 1.30, 10.4, axis="X", grate_mat="oii_grate_catwalk", curb_mat="oii_steel_girder", emi_mat="oii_emi_amber")

    # Wide canted open-mullion armored observation frame along -Y looking straight down onto Smelter Pit / Mine (ZERO glass!)
    b.box((0.0, -3.84, 0.48), (12.0, 0.34, 0.96), "oii_concrete_wall", bucket="monolith")
    b.add_hazard_kickstrip((-5.6, -3.65, 0.02), (+5.6, -3.65, 0.02), height=0.22)
    b.chamfer_box((0.0, -4.08, 3.68), (12.0, 0.64, 0.62), cut=0.05, mat="oii_steel_girder", bucket="struct")
    # Armored heat-baffle upper transom fin (replaces translucent oii_glass_armored — 100% open sightline!)
    b.chamfer_box((0.0, -4.12, 3.30), (10.8, 0.22, 0.12), cut=0.02, mat="oii_hazard_yellow", bucket="mech", rot=(math.radians(-8.5), 0.0, 0.0))
    for mx in (-5.55, -2.75, 0.0, +2.75, +5.55):
        b.chamfer_box((mx, -4.00, 2.22), (0.24, 0.34, 2.58), cut=0.03, mat="oii_steel_girder", bucket="struct", rot=(math.radians(-8.5), 0.0, 0.0))

    # Rear (+Y) & Side (-X, +X) open 2.8×2.9 m doorways
    for orig, ln, fac in (((0.0, +4.0 - WALL_T * 0.5, 0.0), 12.0, "+Y"), ((-6.0 + WALL_T * 0.5, 0.0, 0.0), 8.0, "-X"), ((+6.0 - WALL_T * 0.5, 0.0, 0.0), 8.0, "+X")):
        b.add_wall_with_openings(orig, ln, FLOOR_H, facing=fac,
                                 openings=[{"pos": 0.0, "w": DOOR_W, "z0": 0.0, "z1": DOOR_H, "kind": "door"}],
                                 wall_mat="oii_concrete_wall", upper_mat="oii_lab_panel", frame_mat="oii_steel_girder", trim_mat="oii_hazard_yellow", emi_mat="oii_emi_amber")

    # Tiered industrial smelter/drill telemetry consoles & e-stop pedestals facing out the window!
    for cx, tile in ((-3.5, (1, 1)), (0.0, (0, 3)), (+3.5, (2, 1))):
        b.include_part(mk.build_mk_int_tactical_console, loc=(cx, -2.55, 0.0), rot_deg=(0.0, 0.0, 180.0))
        b.include_part(mk.build_mk_int_ergo_chair, loc=(cx, -1.45, 0.0), rot_deg=(0.0, 0.0, 0.0))
        if not cutaway_roof:
            b.add_atlas_screen((cx, -3.42, 3.12), 1.65, 0.54, facing="+Y", tile=tile, atlas_mat="mk_ui_screen", bezel_mat="oii_steel_girder", tilt_deg=-16.0)
    # Emergency slag-cutoff red mushroom pedestal
    b.cylinder((-1.75, -2.55, 0.50), 0.14, 1.00, "oii_hazard_yellow", segs=12, bucket="mech")
    b.sphere((-1.75, -2.55, 1.04), 0.11, "oii_emi_red", u_segs=10, v_segs=8, bucket="raw")
    b.add_atlas_screen((-3.6, +3.60, 2.05), 2.3, 1.2, facing="-Y", tile=(3, 1), atlas_mat="mk_ui_screen", bezel_mat="oii_steel_girder")
    b.add_atlas_screen((+3.6, +3.60, 2.05), 2.3, 1.2, facing="-Y", atlas_mat="mk_signage_plate", bezel_mat="oii_steel_girder", sign_key="deep_core_bore")

    # Wave 6D Tier-3 Ore Control Gallery Hard-Surface Detailing (zero glass!)
    t3.add_grated_trench_frame(b, center=(0.0, +0.5, -0.022), length=7.8, width=1.15, depth=0.056, bar_pitch=0.16, palette=OII_TIER3_PALETTE)
    for sx in (-1.0, 1.0):
        t3.add_angled_louver_vent_grille(b, center=(sx * 2.25, -3.65, 0.56), width=1.60, height=0.36, depth=0.06, rot=(0.0, 0.0, math.pi), palette=OII_TIER3_PALETTE)
        t3.add_fresnel_strobe_beacon(b, center=(sx * 5.20, -3.56, 3.26), radius=0.095, height=0.22, rot=(math.pi, 0.0, 0.0), emitter_mat="emi_amber", palette=OII_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(b, center=(-2.05, +3.63, 1.48), width=0.46, height=0.32, palette=OII_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(+2.05, +3.63, 1.50), width=0.36, height=0.26, depth=0.10, palette=OII_TIER3_PALETTE)
    t3.add_recessed_mfd_bezel_screen(b, center=(-5.15, +3.62, 1.65), width=0.58, height=0.38, tile="reactor_core", palette=OII_TIER3_PALETTE)
    t3.add_flanged_pipe_elbow_manifold(b, center=(+5.25, +3.52, 2.45), pipe_r=0.065, bend_r=0.20, palette=OII_TIER3_PALETTE)

    b.add_ceiling_deck(12.0, 8.0, z_top=FLOOR_H, cutaway_roof=cutaway_roof, roof_mat="oii_concrete_wall", rib_mat="oii_steel_girder", emi_mat="oii_emi_amber")


# ---------------------------------------------------------------------------
# 2. `oii_smelter_catwalk_hall_16m` (16 × 12 × 8.0 m — 2-Story Molten Smelter Furnace Hall!)
# ---------------------------------------------------------------------------
def build_oii_smelter_catwalk_hall_16m(b: IndustrialInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    b.add_floor_slab(16.0, 12.0, z_top=0.0, mat="oii_concrete_floor", walk_mat=None)

    # Perimeter 2-story walls: -Y & +Y open portals at BOTH Z=0.0 AND Z=+4.0 m!
    for sy, fac in ((-1.0, "-Y"), (+1.0, "+Y")):
        for zl in (0.0, FLOOR_H):
            b.add_wall_with_openings((0.0, sy * (6.0 - WALL_T * 0.5), zl), 16.0, FLOOR_H, facing=fac,
                                     openings=[{"pos": 0.0, "w": DOOR_W, "z0": 0.0, "z1": DOOR_H, "kind": "door"}],
                                     wall_mat="oii_concrete_wall", upper_mat="oii_rusted_cladding", frame_mat="oii_steel_girder", trim_mat="oii_hazard_yellow", emi_mat="oii_emi_amber")
    b.add_wall_with_openings((-8.0 + WALL_T * 0.5, 0.0, 0.0), 12.0, 8.0, facing="-X", openings=[],
                             wall_mat="oii_concrete_wall", upper_mat="oii_rusted_cladding", frame_mat="oii_steel_girder", trim_mat="oii_hazard_yellow")
    b.add_wall_with_openings((+8.0 - WALL_T * 0.5, 0.0, 0.0), 12.0, 8.0, facing="+X", openings=[],
                             wall_mat="oii_concrete_wall", upper_mat="oii_rusted_cladding", frame_mat="oii_steel_girder", trim_mat="oii_hazard_yellow")

    # HERO TWIN OPEN GLOWING MOLTEN SLAG TROUGHS & REFRACTORY CRUCIBLE VATS (X = -3.85 & +3.85!)
    for sx in (-1.0, 1.0):
        fx = sx * 3.85
        # Hollow refractory slag trough walls (leaving ENTIRE 2.90 x 5.05 m molten bath OPEN & blazing!)
        b.chamfer_box((fx, 0.0, 0.40), (3.45, 5.60, 0.80), cut=0.10, mat="oii_hazard_black", bucket="struct")
        # 4 separate perimeter rim curbs framing the open recessed molten bath (Z = 0.80..1.04)
        b.chamfer_box((fx - 1.56, 0.0, 0.92), (0.38, 5.76, 0.26), cut=0.04, mat="oii_steel_girder", bucket="struct")
        b.chamfer_box((fx + 1.56, 0.0, 0.92), (0.38, 5.76, 0.26), cut=0.04, mat="oii_steel_girder", bucket="struct")
        b.chamfer_box((fx, -2.68, 0.92), (3.50, 0.40, 0.26), cut=0.04, mat="oii_steel_girder", bucket="struct")
        b.chamfer_box((fx, +2.68, 0.92), (3.50, 0.40, 0.26), cut=0.04, mat="oii_steel_girder", bucket="struct")
        # Blazing UNCOVERED incandescent molten slag surface + bright white-gold hot core veins!
        b.box((fx, 0.0, 0.90), (2.78, 4.98, 0.12), "oii_emi_molten", bucket="raw")
        b.box((fx, 0.0, 0.965), (1.75, 4.35, 0.025), "oii_emi_amber", bucket="raw")
        # Dark cooled slag crust islands / slag-skimmer crossbars for authentic industrial depth
        for iy in (-1.45, +0.15, +1.55):
            b.chamfer_box((fx - sx * 0.25, iy, 0.98), (1.15, 0.28, 0.05), cut=0.02, mat="oii_hazard_black", bucket="mech")
        # Twin pouring spouts & massive vertical cylindrical furnace stacks rising up toward exhaust hoods!
        for cy in (-1.65, +1.65):
            b.cylinder((fx + sx * 1.15, cy, 2.25), 0.72, 2.40, "oii_rusted_cladding", segs=18, bucket="struct")
            b.ring((fx + sx * 1.15, cy, 1.45), 0.84, 0.70, 0.18, "oii_hazard_yellow", segs=18, bucket="mech")
            b.ring((fx + sx * 1.15, cy, 2.45), 0.82, 0.70, 0.14, "oii_steel_girder", segs=18, bucket="mech")
            # Pouring crucible trough lip + thick glowing molten slag stream cascading into open vat!
            b.chamfer_box((fx + sx * 0.58, cy, 1.92), (0.68, 0.36, 0.20), cut=0.03, mat="oii_steel_girder", bucket="mech")
            b.cylinder((fx + sx * 0.32, cy, 1.42), 0.17, 1.02, "oii_emi_molten", segs=12, bucket="raw")
            b.cylinder((fx + sx * 0.32, cy, 1.00), 0.36, 0.06, "oii_emi_amber", segs=12, bucket="raw")
            # Massive overhead corrugated exhaust hood & vertical chimney stack (rising cleanly on flanks)
            b.cylinder((fx + sx * 1.45, cy, 5.45), 0.62, 4.40, "oii_steel_girder", segs=16, bucket="struct")
        b.add_hazard_kickstrip((fx - sx * 1.80, -2.85, 0.02), (fx - sx * 1.80, +2.85, 0.02), height=0.22)

    # Central Ground-Floor Perforated Grate Bridge Walkway between the twin molten troughs (X in [-1.5, +1.5])
    b.add_grate_trench_strip((0.0, 0.0, 0.0), 2.4, 11.2, axis="Y", grate_mat="oii_grate_catwalk", curb_mat="oii_steel_girder", emi_mat="oii_emi_amber")
    b.add_railing_run((-1.55, -2.9, 0.0), (-1.55, +2.9, 0.0), rail_mat="oii_hazard_yellow", post_mat="oii_steel_girder")
    b.add_railing_run((+1.55, -2.9, 0.0), (+1.55, +2.9, 0.0), rail_mat="oii_hazard_yellow", post_mat="oii_steel_girder")

    # Upper 2F Steel-Grate Overhead Catwalk Ring at exact Z=+4.0 m spanning North, South & West + Central Overpass!
    cw = 1.95
    # South catwalk (Y in [-5.68, -3.73], X in [-7.68, +7.68])
    b.box((0.0, -4.70, 4.0 - 0.12), (15.36, cw, 0.24), "oii_grate_catwalk", bucket="plate")
    # North catwalk (Y in [+3.73, +5.68], X in [-7.68, +7.68])
    b.box((0.0, +4.70, 4.0 - 0.12), (15.36, cw, 0.24), "oii_grate_catwalk", bucket="plate")
    # Central 2F Steel-Grate Catwalk Bridge (sleek structural truss stringers + under-deck work lamps!)
    b.box((0.0, 0.0, 4.0 - 0.10), (1.96, 7.46, 0.20), "oii_grate_catwalk", bucket="plate")
    for bsx in (-1.00, +1.00):
        b.chamfer_box((bsx, 0.0, 3.84), (0.14, 7.46, 0.30), cut=0.02, mat="oii_hazard_yellow", bucket="struct")
    for bly in (-2.2, 0.0, +2.2):
        b.box((0.0, bly, 3.74), (1.60, 0.18, 0.08), "oii_steel_girder", bucket="mech")
        b.box((0.0, bly, 3.69), (1.30, 0.10, 0.03), "oii_emi_amber", bucket="raw")
    # West perimeter catwalk (X in [-7.68, -5.73], Y in [-3.73, +3.73])
    b.box((-6.70, 0.0, 4.0 - 0.12), (cw, 7.46, 0.24), "oii_grate_catwalk", bucket="plate")
    # Safety yellow guardrails along ALL 2F catwalks & center bridge!
    for p0, p1 in (
        ((-5.73, -3.73, 4.0), (-1.00, -3.73, 4.0)), ((+1.00, -3.73, 4.0), (+7.55, -3.73, 4.0)),
        ((-5.73, +3.73, 4.0), (-1.00, +3.73, 4.0)), ((+1.00, +3.73, 4.0), (+5.73, +3.73, 4.0)),
        ((-1.00, -3.73, 4.0), (-1.00, +3.73, 4.0)), ((+1.00, -3.73, 4.0), (+1.00, +3.73, 4.0)),
        ((-5.73, -3.73, 4.0), (-5.73, +3.73, 4.0)),
    ):
        b.add_railing_run(p0, p1, rail_mat="oii_hazard_yellow", post_mat="oii_steel_girder")

    # Internal Steel Industrial Stair on East wall climbing NORTH from (+6.72, -1.20, 0.0) -> (+6.72, +3.73, +4.0)!
    b.add_walkable_stair_flight(
        (+6.72, -1.20), 0.0, 4.0, 4.93, 1.70, rot_z_deg=0.0,
        tread_mat="oii_grate_catwalk", stringer_mat="oii_steel_girder", rail_mat="oii_hazard_yellow", emi_mat="oii_emi_amber",
        rail_left=True, rail_right=False, n_steps=16,
    )

    # Massive overhead foundry bridge crane rails & trolley hoist (Z = 6.95 m)
    for gy in (-2.4, +2.4):
        b.chamfer_box((0.0, gy, 7.05), (15.2, 0.36, 0.42), cut=0.04, mat="oii_hazard_yellow", bucket="struct")
    if not cutaway_roof:
        b.include_part(mk.build_mk_gantry_trolley_hoist, loc=(-2.2, 0.0, 6.85), rot_deg=(0.0, 0.0, 90.0), scale=1.05)

    # Wave 6D Tier-3 Molten Smelter Hall Piping, Valve, Gusset & Heat-Shield Detailing
    for sx in (-1.0, 1.0):
        t3.add_flanged_pipe_elbow_manifold(b, center=(sx * 7.45, -2.65, 2.35), pipe_r=0.082, bend_r=0.24, rot=(0.0, 0.0, math.pi if sx > 0 else 0.0), palette=OII_TIER3_PALETTE)
        t3.add_rotary_handwheel_valve(b, center=(sx * 7.45, -2.65, 1.48), radius=0.18, stem_h=0.16, rot=(0.0, -sx * math.pi * 0.5, 0.0), palette=OII_TIER3_PALETTE)
        t3.add_corrugated_ribbed_sheet_panel(b, center=(sx * 7.62, +1.85, 5.65), width=2.40, height=1.50, depth=0.06, ribs=10, rot=(0.0, 0.0, -sx * math.pi * 0.5), palette=OII_TIER3_PALETTE)
        t3.add_gusset_bracket_rib(b, center=(sx * 7.55, -3.73, 3.38), length=0.52, height=0.46, rot=(0.0, 0.0, math.pi if sx > 0 else 0.0), palette=OII_TIER3_PALETTE)
        t3.add_fresnel_strobe_beacon(b, center=(sx * 1.48, -3.68, 4.02), radius=0.095, height=0.24, emitter_mat="emi_amber", palette=OII_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(b, center=(-2.45, -5.62, 5.45), width=0.48, height=0.32, rot=(0.0, 0.0, math.pi), palette=OII_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(+2.45, +5.62, 5.48), width=0.38, height=0.28, depth=0.11, palette=OII_TIER3_PALETTE)

    b.add_ceiling_deck(16.0, 12.0, z_top=8.0, cutaway_roof=cutaway_roof, roof_mat="oii_concrete_wall", rib_mat="oii_steel_girder", emi_mat="oii_emi_amber")


# ---------------------------------------------------------------------------
# 3. `oii_drill_bunker_subsurface_12m` (12 × 12 × 4.0 m — Subsurface Drill Control Bunker!)
# ---------------------------------------------------------------------------
def build_oii_drill_bunker_subsurface_12m(b: IndustrialInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    b.add_floor_slab(12.0, 12.0, mat="oii_concrete_floor", walk_mat=None)
    # Recessed grated seismic isolation deck around bore-shaft collar
    b.ring((0.0, +1.8, 0.03), 2.55, 2.25, 0.08, "oii_hazard_yellow", segs=24, bucket="mech")

    # Blast-door portals on -Y (0,-6,0) and +X (+6,0,0); rock-carved concrete lining on +Y & -X!
    b.add_wall_with_openings((0.0, -6.0 + WALL_T * 0.5, 0.0), 12.0, FLOOR_H, facing="-Y",
                             openings=[{"pos": 0.0, "w": DOOR_W, "z0": 0.0, "z1": DOOR_H, "kind": "door"}],
                             wall_mat="oii_concrete_wall", upper_mat="oii_steel_girder", frame_mat="oii_steel_girder", trim_mat="oii_hazard_yellow", emi_mat="oii_emi_amber")
    b.add_wall_with_openings((+6.0 - WALL_T * 0.5, 0.0, 0.0), 12.0, FLOOR_H, facing="+X",
                             openings=[{"pos": 0.0, "w": DOOR_W, "z0": 0.0, "z1": DOOR_H, "kind": "door"}],
                             wall_mat="oii_concrete_wall", upper_mat="oii_steel_girder", frame_mat="oii_steel_girder", trim_mat="oii_hazard_yellow", emi_mat="oii_emi_amber")
    b.add_wall_with_openings((0.0, +6.0 - WALL_T * 0.5, 0.0), 12.0, FLOOR_H, facing="+Y", openings=[],
                             wall_mat="oii_rock_tunnel", upper_mat=None, frame_mat="oii_steel_girder", trim_mat="oii_hazard_yellow")
    b.add_wall_with_openings((-6.0 + WALL_T * 0.5, 0.0, 0.0), 12.0, FLOOR_H, facing="-X", openings=[],
                             wall_mat="oii_rock_tunnel", upper_mat=None, frame_mat="oii_steel_girder", trim_mat="oii_hazard_yellow")

    # Massive Hydraulic Seismic Vibration Dampers bracing concrete ribs into subsurface rock walls!
    for dx in (-4.4, -2.0, +2.0, +4.4):
        b.chamfer_box((dx, +5.35, 2.0), (0.65, 0.72, 3.8), cut=0.08, mat="oii_concrete_wall", bucket="struct")
        b.cylinder((dx, +4.85, 1.25), 0.16, 1.35, "oii_hazard_yellow", segs=14, rot=(math.radians(38.0), 0.0, 0.0), bucket="smooth")
        b.cylinder((dx, +4.45, 0.78), 0.10, 0.95, "mk_chrome", segs=12, rot=(math.radians(38.0), 0.0, 0.0), bucket="smooth")
    for dy in (-3.6, 0.0, +3.6):
        b.chamfer_box((-5.35, dy, 2.0), (0.72, 0.68, 3.8), cut=0.08, mat="oii_concrete_wall", bucket="struct")
        b.cylinder((-4.82, dy, 1.35), 0.16, 1.35, "oii_hazard_yellow", segs=14, rot=(0.0, math.radians(-38.0), 0.0), bucket="smooth")

    # HERO DEEP-BORE DRILL-HEAD CASING COLLAR & SEISMIC SHAFT CORE at (0.0, +1.8, 0..4 m)!
    b.cylinder((0.0, +1.8, 0.45), 2.15, 0.90, "oii_steel_girder", segs=24, bucket="struct")
    # Open heavy steel grate inspection collar (ZERO translucent oii_glass_armored!)
    b.ring((0.0, +1.8, 0.88), 1.72, 1.18, 0.12, "oii_grate_catwalk", segs=24, bucket="plate")
    b.ring((0.0, +1.8, 0.92), 1.82, 1.66, 0.08, "oii_hazard_yellow", segs=24, bucket="mech")
    # Glowing orange-cyan plasma-bore drill shaft descending through center!
    b.cylinder((0.0, +1.8, 2.0), 0.62, 3.85, "oii_rusted_cladding", segs=18, bucket="struct")
    for rz in (1.25, 2.15, 3.05):
        b.ring((0.0, +1.8, rz), 0.86, 0.60, 0.22, "oii_hazard_yellow", segs=18, bucket="mech")
    b.ring((0.0, +1.8, 0.74), 1.48, 1.28, 0.08, "oii_emi_molten", segs=24, bucket="raw")

    # Arc of Bore Telemetry & Seismic Control Consoles facing the drill shaft!
    for cx, cy, yaw in ((-2.45, -1.95, 22.0), (+2.45, -1.95, -22.0), (-3.55, +1.45, 90.0)):
        b.include_part(mk.build_mk_int_tactical_console, loc=(cx, cy, 0.0), rot_deg=(0.0, 0.0, yaw + 180.0))
        b.include_part(mk.build_mk_int_ergo_chair, loc=(cx * 0.92, cy - 0.95 if abs(yaw) < 40 else cy, 0.0), rot_deg=(0.0, 0.0, yaw))
    b.add_atlas_screen((0.0, +4.95, 2.55), 3.6, 1.55, facing="-Y", tile=(3, 0), atlas_mat="mk_ui_screen", bezel_mat="oii_steel_girder")

    # Wave 6D Tier-3 Subsurface Drill Bunker Hydraulic, Valve & Seismic Hardware (zero glass!)
    for sx in (-1.0, 1.0):
        t3.add_telescoping_hydraulic_piston(b, p0=(sx * 2.10, +1.80, 0.92), p1=(sx * 0.95, +1.80, 2.15), barrel_r=0.075, extend_frac=0.45, palette=OII_TIER3_PALETTE)
        t3.add_fresnel_strobe_beacon(b, center=(sx * 2.05, +0.25, 0.92), radius=0.095, height=0.22, emitter_mat="emi_amber", palette=OII_TIER3_PALETTE)
    t3.add_flanged_pipe_elbow_manifold(b, center=(-4.75, -1.85, 2.15), pipe_r=0.082, bend_r=0.24, palette=OII_TIER3_PALETTE)
    t3.add_rotary_handwheel_valve(b, center=(-4.75, -1.85, 1.38), radius=0.18, stem_h=0.16, rot=(0.0, math.pi * 0.5, 0.0), palette=OII_TIER3_PALETTE)
    t3.add_braided_hose_loom(b, p0=(-4.75, -1.85, 1.95), p1=(-4.35, -1.55, 1.35), p2=(-4.35, -0.85, 0.95), p3=(-4.75, -0.55, 0.65), radius=0.026, strands=2, palette=OII_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(b, center=(+2.65, -5.62, 1.48), width=0.48, height=0.32, rot=(0.0, 0.0, math.pi), palette=OII_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(-2.65, -5.62, 1.52), width=0.36, height=0.26, depth=0.11, rot=(0.0, 0.0, math.pi), palette=OII_TIER3_PALETTE)

    b.add_ceiling_deck(12.0, 12.0, z_top=FLOOR_H, cutaway_roof=cutaway_roof, roof_mat="oii_concrete_wall", rib_mat="oii_steel_girder", emi_mat="oii_emi_amber")


# ---------------------------------------------------------------------------
# 4. `oii_industrial_corridor_8m` (8 × 8 × 4.0 m)
# ---------------------------------------------------------------------------
def build_oii_industrial_corridor_8m(b: IndustrialInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    b.add_floor_slab(8.0, 8.0, mat="oii_concrete_floor", walk_mat=None)
    b.add_grate_trench_strip((0.0, 0.0, 0.0), 1.65, 7.6, axis="Y", grate_mat="oii_grate_catwalk", curb_mat="oii_steel_girder", emi_mat="oii_emi_amber")

    for sy, fac in ((-1.0, "-Y"), (+1.0, "+Y")):
        b.add_wall_with_openings((0.0, sy * (4.0 - WALL_T * 0.5), 0.0), 8.0, FLOOR_H, facing=fac,
                                 openings=[{"pos": 0.0, "w": DOOR_W, "z0": 0.0, "z1": DOOR_H, "kind": "door"}],
                                 wall_mat="oii_concrete_wall", upper_mat="oii_rusted_cladding", frame_mat="oii_steel_girder", trim_mat="oii_hazard_yellow", emi_mat="oii_emi_amber")
    b.add_wall_with_openings((-4.0 + WALL_T * 0.5, 0.0, 0.0), 8.0, FLOOR_H, facing="-X", openings=[],
                             wall_mat="oii_concrete_wall", upper_mat="oii_rusted_cladding", frame_mat="oii_steel_girder", trim_mat="oii_hazard_yellow")
    b.add_wall_with_openings((+4.0 - WALL_T * 0.5, 0.0, 0.0), 8.0, FLOOR_H, facing="+X", openings=[],
                             wall_mat="oii_concrete_wall", upper_mat="oii_rusted_cladding", frame_mat="oii_steel_girder", trim_mat="oii_hazard_yellow")

    # Yellow-black hazard baseboards & heavy structural I-beam ribs
    b.add_hazard_kickstrip((-3.62, -3.5, 0.02), (-3.62, +3.5, 0.02), height=0.28)
    b.add_hazard_kickstrip((+3.62, -3.5, 0.02), (+3.62, +3.5, 0.02), height=0.28)
    for ry in (-2.4, 0.0, +2.4):
        b.add_bulkhead_rib_ring(8.0, ry, FLOOR_H, rib_mat="oii_steel_girder", trim_mat="oii_hazard_yellow", emi_mat="oii_emi_amber", cutaway_roof=cutaway_roof)

    # Heavy industrial overhead & wall pipe bundles + caged work lamps
    b.include_part(mk.build_mk_pipe_bundle_4m, loc=(-3.32, 0.0, 2.55), rot_deg=(0.0, 0.0, 90.0), scale=1.05)
    b.include_part(mk.build_mk_pipe_bundle_4m, loc=(+3.32, 0.0, 2.55), rot_deg=(0.0, 0.0, -90.0), scale=1.05)
    b.include_part(mkl.build_mkl_fire_suppression_cabinet, loc=(-3.42, -1.2, 0.0), rot_deg=(0.0, 0.0, 90.0))
    if not cutaway_roof:
        for ly in (-1.6, +1.6):
            b.include_part(mk.build_mk_pendant_cage_lamp, loc=(0.0, ly, 3.62), rot_deg=(0.0, 0.0, 0.0))

    # Wave 6D Tier-3 Grimy Industrial Corridor Pipe, Valve, Grate & Breaker Detailing
    t3.add_grated_trench_frame(b, center=(0.0, 0.0, -0.022), length=5.6, width=1.42, depth=0.056, bar_pitch=0.14, rot=(0.0, 0.0, math.pi * 0.5), palette=OII_TIER3_PALETTE)
    t3.add_flanged_pipe_elbow_manifold(b, center=(+3.52, -1.35, 1.95), pipe_r=0.072, bend_r=0.20, rot=(0.0, 0.0, math.pi), palette=OII_TIER3_PALETTE)
    t3.add_rotary_handwheel_valve(b, center=(+3.52, -1.35, 1.25), radius=0.17, stem_h=0.15, rot=(0.0, -math.pi * 0.5, 0.0), palette=OII_TIER3_PALETTE)
    t3.add_braided_hose_loom(b, p0=(-3.58, +1.15, 2.35), p1=(-3.35, +1.35, 1.85), p2=(-3.35, +1.75, 1.45), p3=(-3.58, +1.95, 1.15), radius=0.024, strands=2, palette=OII_TIER3_PALETTE)
    t3.add_corrugated_ribbed_sheet_panel(b, center=(+3.63, +1.35, 1.48), width=1.45, height=1.10, depth=0.05, ribs=7, rot=(0.0, 0.0, -math.pi * 0.5), palette=OII_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(b, center=(-3.63, +1.20, 1.48), width=0.44, height=0.30, rot=(0.0, 0.0, math.pi * 0.5), palette=OII_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(+3.63, -2.85, 1.52), width=0.34, height=0.26, depth=0.10, rot=(0.0, 0.0, -math.pi * 0.5), palette=OII_TIER3_PALETTE)
    t3.add_fresnel_strobe_beacon(b, center=(-2.15, -3.56, 3.26), radius=0.09, height=0.22, rot=(math.pi, 0.0, 0.0), emitter_mat="emi_amber", palette=OII_TIER3_PALETTE)

    b.add_ceiling_deck(8.0, 8.0, z_top=FLOOR_H, cutaway_roof=cutaway_roof, roof_mat="oii_concrete_wall", rib_mat="oii_steel_girder", emi_mat="oii_emi_amber")


# ---------------------------------------------------------------------------
# 5. `oii_industrial_junction_8m` (8 × 8 × 4.0 m — `-Y`, `+Y`, `+X` open!)
# ---------------------------------------------------------------------------
def build_oii_industrial_junction_8m(b: IndustrialInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    b.add_floor_slab(8.0, 8.0, mat="oii_concrete_floor", walk_mat=None)
    b.add_grate_trench_strip((0.0, 0.0, 0.0), 1.65, 7.6, axis="Y", grate_mat="oii_grate_catwalk", curb_mat="oii_steel_girder", emi_mat="oii_emi_amber")
    b.add_grate_trench_strip((+2.0, 0.0, 0.0), 1.65, 3.6, axis="X", grate_mat="oii_grate_catwalk", curb_mat="oii_steel_girder", emi_mat="oii_emi_amber")

    for orig, fac in (((0.0, -4.0 + WALL_T * 0.5, 0.0), "-Y"), ((0.0, +4.0 - WALL_T * 0.5, 0.0), "+Y"), ((+4.0 - WALL_T * 0.5, 0.0, 0.0), "+X")):
        b.add_wall_with_openings(orig, 8.0, FLOOR_H, facing=fac,
                                 openings=[{"pos": 0.0, "w": DOOR_W, "z0": 0.0, "z1": DOOR_H, "kind": "door"}],
                                 wall_mat="oii_concrete_wall", upper_mat="oii_rusted_cladding", frame_mat="oii_steel_girder", trim_mat="oii_hazard_yellow", emi_mat="oii_emi_amber")
    b.add_wall_with_openings((-4.0 + WALL_T * 0.5, 0.0, 0.0), 8.0, FLOOR_H, facing="-X", openings=[],
                             wall_mat="oii_concrete_wall", upper_mat="oii_rusted_cladding", frame_mat="oii_steel_girder", trim_mat="oii_hazard_yellow")

    # Heavy pressure valve manifold & sector safety board on -X junction wall
    b.add_hazard_kickstrip((-3.62, -3.5, 0.02), (-3.62, +3.5, 0.02), height=0.28)
    b.include_part(mk.build_mk_pipe_elbow_manifold, loc=(-3.15, -1.65, 1.35), rot_deg=(0.0, 0.0, 90.0), scale=0.95)
    b.include_part(mk.build_mk_switchgear_box, loc=(-3.32, +1.75, 0.30), rot_deg=(0.0, 0.0, 90.0), scale=0.90)
    b.add_atlas_screen((-3.58, 0.0, 2.25), 2.1, 1.05, facing="+X", tile=(1, 3), atlas_mat="mk_signage_plate", bezel_mat="oii_steel_girder")

    # Wave 6D Tier-3 Industrial Junction Manifold & Valve Station Detailing
    t3.add_grated_trench_frame(b, center=(0.0, 0.0, -0.022), length=5.0, width=1.42, depth=0.056, bar_pitch=0.15, rot=(0.0, 0.0, math.pi * 0.5), palette=OII_TIER3_PALETTE)
    t3.add_flanged_pipe_elbow_manifold(b, center=(-3.54, -2.55, 2.25), pipe_r=0.075, bend_r=0.22, palette=OII_TIER3_PALETTE)
    t3.add_rotary_handwheel_valve(b, center=(-3.54, -0.85, 1.32), radius=0.17, stem_h=0.15, rot=(0.0, math.pi * 0.5, 0.0), palette=OII_TIER3_PALETTE)
    t3.add_rotary_handwheel_valve(b, center=(-3.54, +0.85, 1.32), radius=0.17, stem_h=0.15, rot=(0.0, math.pi * 0.5, 0.0), palette=OII_TIER3_PALETTE)
    t3.add_braided_hose_loom(b, p0=(-3.58, +1.75, 2.35), p1=(-3.36, +2.05, 2.75), p2=(-3.36, +2.65, 3.15), p3=(-3.58, +3.05, 3.45), radius=0.024, strands=2, palette=OII_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(b, center=(-3.63, 0.0, 1.25), width=0.46, height=0.30, rot=(0.0, 0.0, math.pi * 0.5), palette=OII_TIER3_PALETTE)
    t3.add_angled_louver_vent_grille(b, center=(-3.63, 0.0, 3.22), width=1.45, height=0.38, depth=0.07, rot=(0.0, 0.0, math.pi * 0.5), palette=OII_TIER3_PALETTE)
    t3.add_fresnel_strobe_beacon(b, center=(-3.25, +3.25, 3.55), radius=0.095, height=0.22, rot=(math.pi, 0.0, 0.0), emitter_mat="emi_amber", palette=OII_TIER3_PALETTE)

    b.add_ceiling_deck(8.0, 8.0, z_top=FLOOR_H, cutaway_roof=cutaway_roof, roof_mat="oii_concrete_wall", rib_mat="oii_steel_girder", emi_mat="oii_emi_amber")


# ---------------------------------------------------------------------------
# 6. `oii_industrial_stairwell_8m` (8 × 8 × 8.0 m — 2-Story Heavy Grated L-Stairwell!)
# ---------------------------------------------------------------------------
def build_oii_industrial_stairwell_8m(b: IndustrialInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    b.add_l_stairwell_core(
        cutaway_roof=cutaway_roof,
        wall_mat="oii_concrete_wall",
        upper_mat="oii_rusted_cladding",
        frame_mat="oii_steel_girder",
        trim_mat="oii_hazard_yellow",
        deck_mat="oii_concrete_floor",
        tread_mat="oii_grate_catwalk",
        rail_mat="oii_hazard_yellow",
        emi_mat="oii_emi_amber",
    )
    # Wave 6D Tier-3 Heavy Industrial Stairwell Piping, Gusset & Breaker Detailing (clear of stairs & portals!)
    t3.add_industrial_toggle_breaker_panel(b, center=(-3.63, -2.60, 1.48), width=0.44, height=0.30, rot=(0.0, 0.0, math.pi * 0.5), palette=OII_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(b, center=(-3.63, -2.60, 5.48), width=0.44, height=0.30, rot=(0.0, 0.0, math.pi * 0.5), palette=OII_TIER3_PALETTE)
    t3.add_flanged_pipe_elbow_manifold(b, center=(-3.42, +3.42, 3.25), pipe_r=0.072, bend_r=0.20, palette=OII_TIER3_PALETTE)
    t3.add_rotary_handwheel_valve(b, center=(-3.42, +3.42, 1.48), radius=0.16, stem_h=0.14, rot=(math.pi * 0.5, 0.0, 0.0), palette=OII_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(+1.75, +3.63, 3.25), width=0.34, height=0.26, depth=0.10, palette=OII_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(+1.75, +3.63, 7.25), width=0.34, height=0.26, depth=0.10, palette=OII_TIER3_PALETTE)
    t3.add_gusset_bracket_rib(b, center=(-1.62, +1.62, 1.42), length=0.38, height=0.38, rot=(0.0, 0.0, math.pi), palette=OII_TIER3_PALETTE)
    t3.add_recessed_hex_bolt_plate(b, center=(-1.62, +1.48, 0.44), width=0.22, height=0.30, rot=(math.pi * 0.5, 0.0, 0.0), palette=OII_TIER3_PALETTE)
    t3.add_fresnel_strobe_beacon(b, center=(-3.38, +3.38, 7.62), radius=0.09, height=0.22, rot=(math.pi, 0.0, 0.0), emitter_mat="emi_amber", palette=OII_TIER3_PALETTE)


# ---------------------------------------------------------------------------
# 7. `oii_mine_shaft_elevator_lobby_10m` (10 × 10 × 4.0 m — Heavy Cage-Lift Staging Bay!)
# ---------------------------------------------------------------------------
def build_oii_mine_shaft_elevator_lobby_10m(b: IndustrialInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    b.add_floor_slab(10.0, 10.0, mat="oii_concrete_floor", walk_mat=None)
    # Narrow-gauge steel ore tracks running straight from South tunnel -> North cage-lift & East branch!
    b.add_mine_rail_track((0.0, -1.6, 0.0), 6.8, axis="Y")
    b.add_mine_rail_track((+2.5, 0.0, 0.0), 5.0, axis="X")

    b.add_wall_with_openings((0.0, -5.0 + WALL_T * 0.5, 0.0), 10.0, FLOOR_H, facing="-Y",
                             openings=[{"pos": 0.0, "w": 3.2, "z0": 0.0, "z1": 3.0, "kind": "door"}],
                             wall_mat="oii_concrete_wall", upper_mat="oii_rusted_cladding", frame_mat="oii_steel_girder", trim_mat="oii_hazard_yellow", emi_mat="oii_emi_amber")
    b.add_wall_with_openings((+5.0 - WALL_T * 0.5, 0.0, 0.0), 10.0, FLOOR_H, facing="+X",
                             openings=[{"pos": 0.0, "w": 3.2, "z0": 0.0, "z1": 3.0, "kind": "door"}],
                             wall_mat="oii_concrete_wall", upper_mat="oii_rusted_cladding", frame_mat="oii_steel_girder", trim_mat="oii_hazard_yellow", emi_mat="oii_emi_amber")
    b.add_wall_with_openings((0.0, +5.0 - WALL_T * 0.5, 0.0), 10.0, FLOOR_H, facing="+Y", openings=[],
                             wall_mat="oii_concrete_wall", upper_mat="oii_rusted_cladding", frame_mat="oii_steel_girder", trim_mat="oii_hazard_yellow")
    b.add_wall_with_openings((-5.0 + WALL_T * 0.5, 0.0, 0.0), 10.0, FLOOR_H, facing="-X", openings=[],
                             wall_mat="oii_concrete_wall", upper_mat="oii_rusted_cladding", frame_mat="oii_steel_girder", trim_mat="oii_hazard_yellow")

    # Heavy Steel Mine-Shaft Cage-Lift Hoist Frame & Safety Gates on North (+Y) bay!
    for sx in (-2.05, +2.05):
        b.chamfer_box((sx, +3.10, 1.90), (0.32, 0.32, 3.80), cut=0.04, mat="oii_hazard_yellow", bucket="struct")
        b.chamfer_box((sx, +1.85, 1.90), (0.28, 0.28, 3.80), cut=0.04, mat="oii_steel_girder", bucket="struct")
    # Open half-retracted safety mesh lift gates + heavy hoist steel drum overhead
    b.box((0.0, +1.85, 3.25), (4.4, 0.36, 0.42), "oii_hazard_yellow", bucket="struct")
    b.box((0.0, +3.15, 0.04), (3.8, 2.3, 0.08), "oii_grate_catwalk", bucket="plate")
    b.cylinder((0.0, +3.15, 3.55), 0.36, 3.6, "oii_rusted_cladding", segs=18, rot=(0.0, math.pi * 0.5, 0.0), bucket="struct")
    # Hoist warning strobes
    for sx in (-2.05, +2.05):
        b.cylinder((sx, +1.65, 2.65), 0.11, 0.24, "oii_emi_amber", segs=12, bucket="raw")

    # Loaded Steel Ore Carts staged cleanly on the West siding (clear of main walk lanes!)
    b.add_ore_cart((-3.25, +1.65, 0.0), rot_z_deg=0.0, loaded=True)
    b.add_ore_cart((-3.25, -1.55, 0.0), rot_z_deg=12.0, loaded=True)
    b.include_part(mk.build_mk_switchgear_box, loc=(+3.45, +3.75, 0.30), rot_deg=(0.0, 0.0, 0.0), scale=0.88)
    b.add_atlas_screen((0.0, +1.62, 3.25), 2.4, 0.52, facing="-Y", tile=(2, 3), atlas_mat="mk_signage_plate", bezel_mat="oii_steel_girder")

    # Wave 6D Tier-3 Mine Hoist Lobby Mechanical, Gate Track & Valve Detailing
    t3.add_sliding_door_track_and_seal(b, center=(0.0, +1.85, 3.04), length=4.10, track_w=0.18, track_h=0.08, is_overhead=True, palette=OII_TIER3_PALETTE)
    for sx in (-2.05, +2.05):
        t3.add_fresnel_strobe_beacon(b, center=(sx, +1.66, 2.92), radius=0.095, height=0.22, emitter_mat="emi_amber", palette=OII_TIER3_PALETTE)
    t3.add_keypad_access_terminal(b, center=(+2.35, +1.82, 1.42), width=0.22, height=0.32, palette=OII_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(b, center=(+2.75, +4.62, 1.52), width=0.46, height=0.32, palette=OII_TIER3_PALETTE)
    t3.add_flanged_pipe_elbow_manifold(b, center=(-4.55, -3.15, 2.25), pipe_r=0.075, bend_r=0.22, palette=OII_TIER3_PALETTE)
    t3.add_rotary_handwheel_valve(b, center=(-4.55, -3.15, 1.45), radius=0.17, stem_h=0.15, rot=(0.0, math.pi * 0.5, 0.0), palette=OII_TIER3_PALETTE)
    t3.add_corrugated_ribbed_sheet_panel(b, center=(-4.63, +3.45, 2.20), width=1.60, height=1.20, depth=0.055, ribs=8, rot=(0.0, 0.0, math.pi * 0.5), palette=OII_TIER3_PALETTE)
    t3.add_tie_down_d_ring_recess(b, center=(+2.85, -2.85, 0.0), size=0.24, depth=0.04, palette=OII_TIER3_PALETTE)

    b.add_ceiling_deck(10.0, 10.0, z_top=FLOOR_H, cutaway_roof=cutaway_roof, roof_mat="oii_concrete_wall", rib_mat="oii_steel_girder", emi_mat="oii_emi_amber")


# ---------------------------------------------------------------------------
# 8. `oii_workshop_and_fabrication_12m` (12 × 8 × 4.0 m — CNC & Welding Fabrication Bay!)
# ---------------------------------------------------------------------------
def build_oii_workshop_and_fabrication_12m(b: IndustrialInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    b.add_floor_slab(12.0, 8.0, mat="oii_concrete_floor", walk_mat=None)
    b.add_grate_trench_strip((0.0, -0.3, 0.0), 1.45, 9.6, axis="X", grate_mat="oii_grate_catwalk", curb_mat="oii_steel_girder", emi_mat="oii_emi_amber")

    b.add_wall_with_openings((0.0, -4.0 + WALL_T * 0.5, 0.0), 12.0, FLOOR_H, facing="-Y",
                             openings=[{"pos": 0.0, "w": DOOR_W, "z0": 0.0, "z1": DOOR_H, "kind": "door"}],
                             wall_mat="oii_concrete_wall", upper_mat="oii_rusted_cladding", frame_mat="oii_steel_girder", trim_mat="oii_hazard_yellow", emi_mat="oii_emi_amber")
    for orig, ln, fac in (((0.0, +4.0 - WALL_T * 0.5, 0.0), 12.0, "+Y"), ((-6.0 + WALL_T * 0.5, 0.0, 0.0), 8.0, "-X"), ((+6.0 - WALL_T * 0.5, 0.0, 0.0), 8.0, "+X")):
        b.add_wall_with_openings(orig, ln, FLOOR_H, facing=fac, openings=[],
                                 wall_mat="oii_concrete_wall", upper_mat="oii_rusted_cladding", frame_mat="oii_steel_girder", trim_mat="oii_hazard_yellow")

    # Twin Heavy Workbenches + Tool Pegboards along North (+Y) wall!
    b.include_part(mkf.build_mkf_tool_workbench_4m, loc=(-2.4, +3.10, 0.0), rot_deg=(0.0, 0.0, 0.0))
    b.include_part(mkf.build_mkf_tool_workbench_4m, loc=(+2.4, +3.10, 0.0), rot_deg=(0.0, 0.0, 0.0))
    # Welding Robot Arm Pedestal + CNC Milling Bed on West side
    b.include_part(mkh.build_mkh_welding_bot_arm_pedestal, loc=(-3.65, -0.55, 0.0), rot_deg=(0.0, 0.0, 45.0))
    b.chamfer_box((-3.8, +1.05, 0.52), (1.85, 1.15, 1.04), cut=0.05, mat="oii_steel_girder", bucket="struct")
    b.box((-3.8, +1.05, 1.06), (1.55, 0.85, 0.06), "oii_grate_catwalk", bucket="fine")
    # Spare Giant Tungsten-Carbide Plasma Drill Bits racked cleanly on East (+X) wall!
    b.chamfer_box((+4.85, +0.25, 0.52), (1.15, 3.80, 0.24), cut=0.04, mat="oii_hazard_yellow", bucket="struct")
    for dy in (-1.15, 0.0, +1.15):
        # Tapered conical drill bit with spiral flute collars
        b.cylinder((+4.85, +0.25 + dy, 1.25), 0.32, 1.25, "oii_steel_girder", segs=14, bucket="struct")
        b.cylinder((+4.85, +0.25 + dy, 2.20), 0.30, 0.68, "oii_copper_busbar", segs=14, bucket="mech", r_top=0.04)
        b.ring((+4.85, +0.25 + dy, 1.45), 0.38, 0.28, 0.12, "oii_hazard_black", segs=14, bucket="mech")

    # Overhead gantry I-beam crane + hoist
    b.chamfer_box((0.0, +0.4, 3.50), (11.2, 0.32, 0.30), cut=0.03, mat="oii_hazard_yellow", bucket="struct")
    if not cutaway_roof:
        b.include_part(mk.build_mk_gantry_trolley_hoist, loc=(+0.6, +0.4, 3.42), rot_deg=(0.0, 0.0, 0.0), scale=0.72)

    # Wave 6D Tier-3 Fabrication Workshop Grate, Hose, Valve & Breaker Detailing
    t3.add_grated_trench_frame(b, center=(0.0, -0.3, -0.022), length=7.4, width=1.28, depth=0.056, bar_pitch=0.16, palette=OII_TIER3_PALETTE)
    t3.add_flanged_pipe_elbow_manifold(b, center=(-5.56, -2.05, 2.25), pipe_r=0.072, bend_r=0.22, palette=OII_TIER3_PALETTE)
    t3.add_rotary_handwheel_valve(b, center=(-5.56, -2.05, 1.45), radius=0.17, stem_h=0.15, rot=(0.0, math.pi * 0.5, 0.0), palette=OII_TIER3_PALETTE)
    t3.add_braided_hose_loom(b, p0=(-5.58, -2.05, 2.05), p1=(-5.15, -1.65, 1.55), p2=(-4.65, -1.15, 1.25), p3=(-4.15, -0.75, 0.95), radius=0.024, strands=2, palette=OII_TIER3_PALETTE)
    t3.add_corrugated_ribbed_sheet_panel(b, center=(+5.63, -2.15, 1.65), width=1.65, height=1.25, depth=0.055, ribs=8, rot=(0.0, 0.0, -math.pi * 0.5), palette=OII_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(b, center=(-2.45, -3.63, 1.48), width=0.46, height=0.32, rot=(0.0, 0.0, math.pi), palette=OII_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(+2.45, -3.63, 1.52), width=0.36, height=0.26, depth=0.10, rot=(0.0, 0.0, math.pi), palette=OII_TIER3_PALETTE)
    t3.add_recessed_drawer_pull_front(b, center=(-3.80, +0.46, 0.62), width=0.82, height=0.24, palette=OII_TIER3_PALETTE)
    t3.add_tie_down_d_ring_recess(b, center=(+2.65, -1.85, 0.0), size=0.24, depth=0.04, palette=OII_TIER3_PALETTE)

    b.add_ceiling_deck(12.0, 8.0, z_top=FLOOR_H, cutaway_roof=cutaway_roof, roof_mat="oii_concrete_wall", rib_mat="oii_steel_girder", emi_mat="oii_emi_cool")


# ---------------------------------------------------------------------------
# 9. `oii_power_substation_10m` (10 × 8 × 4.0 m — High-Voltage Transformer Substation!)
# ---------------------------------------------------------------------------
def build_oii_power_substation_10m(b: IndustrialInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    b.add_floor_slab(10.0, 8.0, mat="oii_concrete_floor", walk_mat=None)
    # High-voltage hazard floor perimeter
    b.add_hazard_kickstrip((-4.2, +0.35, 0.01), (+4.2, +0.35, 0.01), height=0.04)

    b.add_wall_with_openings((0.0, -4.0 + WALL_T * 0.5, 0.0), 10.0, FLOOR_H, facing="-Y",
                             openings=[{"pos": 0.0, "w": DOOR_W, "z0": 0.0, "z1": DOOR_H, "kind": "door"}],
                             wall_mat="oii_concrete_wall", upper_mat="oii_steel_girder", frame_mat="oii_steel_girder", trim_mat="oii_hazard_yellow", emi_mat="oii_emi_red")
    for orig, ln, fac in (((0.0, +4.0 - WALL_T * 0.5, 0.0), 10.0, "+Y"), ((-5.0 + WALL_T * 0.5, 0.0, 0.0), 8.0, "-X"), ((+5.0 - WALL_T * 0.5, 0.0, 0.0), 8.0, "+X")):
        b.add_wall_with_openings(orig, ln, FLOOR_H, facing=fac, openings=[],
                                 wall_mat="oii_concrete_wall", upper_mat="oii_steel_girder", frame_mat="oii_steel_girder", trim_mat="oii_hazard_yellow")

    # Twin High-Voltage Transformer Banks along North (+Y) bay!
    b.include_part(mkl.build_mkl_transformer_substation_4m, loc=(-2.25, +2.35, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=0.92)
    b.include_part(mkl.build_mkl_transformer_substation_4m, loc=(+2.25, +2.35, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=0.92)

    # Overhead Insulated Copper High-Voltage Busbar Rails with Ceramic Disc Insulators!
    for by in (+1.45, +2.05, +2.65):
        b.cylinder((0.0, by, 3.15), 0.055, 8.8, "oii_copper_busbar", segs=12, rot=(0.0, math.pi * 0.5, 0.0), bucket="smooth")
        for bx in (-3.2, 0.0, +3.2):
            b.cylinder((bx, by, 3.15), 0.12, 0.22, "oii_ceramic_insulator", segs=14, rot=(0.0, math.pi * 0.5, 0.0), bucket="mech")

    # Circuit Breaker Switchgear Walls along East & West walls
    for sy in (-1.2, +1.0):
        b.include_part(mk.build_mk_switchgear_box, loc=(-4.25, sy, 0.30), rot_deg=(0.0, 0.0, 90.0), scale=0.88)
        b.include_part(mk.build_mk_switchgear_box, loc=(+4.25, sy, 0.30), rot_deg=(0.0, 0.0, -90.0), scale=0.88)
    b.add_atlas_screen((0.0, +3.60, 2.85), 2.4, 0.72, facing="-Y", atlas_mat="mk_signage_plate", bezel_mat="oii_hazard_yellow", sign_key="danger_high_voltage")

    # Wave 6D Tier-3 High-Voltage Substation Heatsink, Loom & Breaker Detailing
    for sx in (-1.0, 1.0):
        t3.add_cooling_fin_heatsink_block(b, center=(sx * 2.25, +3.56, 2.85), width=0.96, depth=0.16, height=0.58, fin_count=16, palette=OII_TIER3_PALETTE)
        t3.add_braided_hose_loom(b, p0=(sx * 4.25, +1.0, 2.25), p1=(sx * 4.05, +1.35, 2.75), p2=(sx * 3.65, +1.55, 3.05), p3=(sx * 3.20, +1.45, 3.15), radius=0.026, strands=2, palette=OII_TIER3_PALETTE)
        t3.add_fresnel_strobe_beacon(b, center=(sx * 2.15, -3.55, 3.25), radius=0.095, height=0.22, rot=(math.pi, 0.0, 0.0), emitter_mat="emi_red", palette=OII_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(b, center=(-2.35, -3.63, 1.48), width=0.50, height=0.34, rot=(0.0, 0.0, math.pi), palette=OII_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(+2.35, -3.63, 1.50), width=0.38, height=0.28, depth=0.11, rot=(0.0, 0.0, math.pi), palette=OII_TIER3_PALETTE)
    t3.add_angled_louver_vent_grille(b, center=(-4.63, -2.55, 2.55), width=0.96, height=0.44, depth=0.07, rot=(0.0, 0.0, math.pi * 0.5), palette=OII_TIER3_PALETTE)
    t3.add_angled_louver_vent_grille(b, center=(+4.63, -2.55, 2.55), width=0.96, height=0.44, depth=0.07, rot=(0.0, 0.0, -math.pi * 0.5), palette=OII_TIER3_PALETTE)

    b.add_ceiling_deck(10.0, 8.0, z_top=FLOOR_H, cutaway_roof=cutaway_roof, roof_mat="oii_concrete_wall", rib_mat="oii_steel_girder", emi_mat="oii_emi_amber")


# ---------------------------------------------------------------------------
# 10. `oii_miner_locker_and_decon_10m` (10 × 8 × 4.0 m — Pass-Through EVA Decon & Lockers!)
# ---------------------------------------------------------------------------
def build_oii_miner_locker_and_decon_10m(b: IndustrialInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    b.add_floor_slab(10.0, 8.0, mat="oii_concrete_floor", walk_mat=None)
    # Recessed floor boot-wash steel grate drain channel running down center pass-through!
    b.add_grate_trench_strip((0.0, 0.0, 0.0), 2.2, 7.2, axis="Y", grate_mat="oii_grate_catwalk", curb_mat="oii_steel_girder", emi_mat="oii_emi_cyan")

    # Pass-through -Y & +Y doorways (miners walk straight from mine tunnel -> decon arch -> lockers -> base!)
    for sy, fac in ((-1.0, "-Y"), (+1.0, "+Y")):
        b.add_wall_with_openings((0.0, sy * (4.0 - WALL_T * 0.5), 0.0), 10.0, FLOOR_H, facing=fac,
                                 openings=[{"pos": 0.0, "w": DOOR_W, "z0": 0.0, "z1": DOOR_H, "kind": "door"}],
                                 wall_mat="oii_concrete_wall", upper_mat="oii_lab_panel", frame_mat="oii_steel_girder", trim_mat="oii_hazard_yellow", emi_mat="oii_emi_cyan")
    b.add_wall_with_openings((-5.0 + WALL_T * 0.5, 0.0, 0.0), 8.0, FLOOR_H, facing="-X", openings=[],
                             wall_mat="oii_concrete_wall", upper_mat="oii_lab_panel", frame_mat="oii_steel_girder", trim_mat="oii_hazard_yellow")
    b.add_wall_with_openings((+5.0 - WALL_T * 0.5, 0.0, 0.0), 8.0, FLOOR_H, facing="+X", openings=[],
                             wall_mat="oii_concrete_wall", upper_mat="oii_lab_panel", frame_mat="oii_steel_girder", trim_mat="oii_hazard_yellow")

    # 100% FLUSH perimeter decontamination header, overhead spray manifold & side scanner rails (ZERO mid-room arch box!)
    b.chamfer_box((0.0, -3.66, 3.34), (3.40, 0.14, 0.54), cut=0.03, mat="oii_steel_girder", bucket="struct")
    b.add_atlas_screen((0.0, -3.58, 3.34), 2.35, 0.40, facing="+Y", atlas_mat="mk_signage_plate", bezel_mat="oii_steel_girder", sign_key="airlock_pressurized")
    b.chamfer_box((0.0, +3.66, 3.34), (3.40, 0.14, 0.54), cut=0.03, mat="oii_steel_girder", bucket="struct")
    b.add_atlas_screen((0.0, +3.58, 3.34), 2.35, 0.40, facing="-Y", atlas_mat="mk_signage_plate", bezel_mat="oii_steel_girder", sign_key="restricted_access")
    for sx in (-1.0, 1.0):
        # Flush South-wall decon control panel & vertical mist spray nozzle bar flanking the doorway
        b.chamfer_box((sx * 1.72, -3.66, 1.55), (0.28, 0.16, 3.00), cut=0.03, mat="oii_steel_girder", bucket="struct")
        b.box((sx * 1.56, -3.58, 1.55), (0.045, 0.045, 2.40), "oii_emi_cyan", bucket="raw")
        b.add_atlas_screen((sx * 2.55, -3.58, 1.55), 0.65, 0.80, facing="+Y", tile=(1, 2), atlas_mat="mk_ui_screen", bezel_mat="oii_steel_girder")
    # Heavy EVA Suit Locker Banks & Miner Gear Lockers flanking West & East walls!
    b.include_part(mkh.build_mkh_eva_suit_locker_bay, loc=(-4.05, +1.4, 0.0), rot_deg=(0.0, 0.0, 90.0))
    b.include_part(mkh.build_mkh_eva_suit_locker_bay, loc=(-4.05, -1.5, 0.0), rot_deg=(0.0, 0.0, 90.0))
    b.include_part(mkl.build_mkl_crew_locker_bank_4m, loc=(+4.00, 0.0, 0.0), rot_deg=(0.0, 0.0, -90.0), scale=0.95)
    # Bolted steel changing benches beside locker banks (clear of central 2.2 m aisle!)
    for sx in (-2.55, +2.55):
        b.chamfer_box((sx, +1.35, 0.44), (0.55, 2.8, 0.08), cut=0.02, mat="oii_timber_lagging", bucket="plate")
        t3.add_bullnose_slat_bench_deck(b, center=(sx, +1.35, 0.49), length=2.72, depth=0.52, thick=0.044, slat_count=4, rot=(0.0, 0.0, math.pi * 0.5), slat_mat="wood", palette=OII_TIER3_PALETTE)
        for by in (+0.3, +2.4):
            b.box((sx, by, 0.22), (0.44, 0.10, 0.44), "oii_steel_girder", bucket="mech")

    # Wave 6D Tier-3 Miner Decon & Locker Plumbing, Grate & Control Detailing
    t3.add_grated_trench_frame(b, center=(0.0, 0.0, -0.022), length=5.6, width=1.85, depth=0.056, bar_pitch=0.15, rot=(0.0, 0.0, math.pi * 0.5), palette=OII_TIER3_PALETTE)
    for sx in (-1.0, 1.0):
        t3.add_flanged_pipe_elbow_manifold(b, center=(sx * 2.55, -3.52, 2.55), pipe_r=0.065, bend_r=0.18, rot=(0.0, 0.0, math.pi), palette=OII_TIER3_PALETTE)
        t3.add_rotary_handwheel_valve(b, center=(sx * 2.55, +3.52, 1.48), radius=0.16, stem_h=0.14, rot=(math.pi * 0.5, 0.0, 0.0), palette=OII_TIER3_PALETTE)
        t3.add_fresnel_strobe_beacon(b, center=(sx * 2.15, -3.55, 3.28), radius=0.09, height=0.22, rot=(math.pi, 0.0, 0.0), emitter_mat="emi_cyan", palette=OII_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(b, center=(-2.45, +3.63, 2.32), width=0.44, height=0.30, palette=OII_TIER3_PALETTE)
    t3.add_angled_louver_vent_grille(b, center=(+2.45, +3.63, 3.15), width=1.20, height=0.38, depth=0.07, palette=OII_TIER3_PALETTE)

    b.add_ceiling_deck(10.0, 8.0, z_top=FLOOR_H, cutaway_roof=cutaway_roof, roof_mat="oii_concrete_wall", rib_mat="oii_steel_girder", emi_mat="oii_emi_cool")


# ---------------------------------------------------------------------------
# 11. `oii_ore_assay_lab_10m` (10 × 8 × 4.0 m — Geology & Ore Assay Laboratory!)
# ---------------------------------------------------------------------------
def build_oii_ore_assay_lab_10m(b: IndustrialInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    b.add_floor_slab(10.0, 8.0, mat="oii_lab_panel", walk_mat="oii_concrete_floor")

    b.add_wall_with_openings((0.0, -4.0 + WALL_T * 0.5, 0.0), 10.0, FLOOR_H, facing="-Y",
                             openings=[{"pos": 0.0, "w": DOOR_W, "z0": 0.0, "z1": DOOR_H, "kind": "door"}],
                             wall_mat="oii_lab_panel", upper_mat="oii_lab_panel", frame_mat="oii_steel_girder", trim_mat="oii_hazard_yellow", emi_mat="oii_emi_cyan")
    for orig, ln, fac in (((0.0, +4.0 - WALL_T * 0.5, 0.0), 10.0, "+Y"), ((-5.0 + WALL_T * 0.5, 0.0, 0.0), 8.0, "-X"), ((+5.0 - WALL_T * 0.5, 0.0, 0.0), 8.0, "+X")):
        b.add_wall_with_openings(orig, ln, FLOOR_H, facing=fac, openings=[],
                                 wall_mat="oii_lab_panel", upper_mat="oii_lab_panel", frame_mat="oii_steel_girder", trim_mat="oii_hazard_yellow")

    # Illuminated Open-Cage Armored Mineral & Crystal Specimen Display Benches on West/East walls (ZERO glass!)
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 4.05, 0.0, 0.50), (0.95, 4.4, 1.00), cut=0.04, mat="oii_steel_girder", bucket="struct")
        # Open steel specimen cage frame (corner posts + overhead light canopy rail — replaces translucent oii_glass_armored!)
        b.chamfer_box((sx * 4.05, 0.0, 1.76), (0.90, 4.30, 0.10), cut=0.02, mat="oii_steel_girder", bucket="mech")
        for py in (-2.05, -0.70, +0.70, +2.05):
            b.box((sx * 3.64, py, 1.38), (0.06, 0.06, 0.72), "oii_steel_girder", bucket="fine")
            b.box((sx * 4.46, py, 1.38), (0.06, 0.06, 0.72), "oii_steel_girder", bucket="fine")
        for iy, sy in enumerate((-1.45, 0.0, +1.45)):
            b.sphere((sx * 4.05, sy, 1.24), 0.24, "oii_red_ore_rock" if iy != 1 else "oii_emi_ore_crystal", u_segs=8, v_segs=6, bucket="mega" if iy != 1 else "raw")
            b.box((sx * 4.05, sy, 1.02), (0.55, 0.55, 0.03), "oii_emi_cyan", bucket="raw")

    # Glowing Mineral Bio/Assay Specimen Cylinders + Spectrometer Console along North (+Y) wall!
    b.include_part(mkl.build_mkl_bio_specimen_cylinder, loc=(-2.75, +2.75, 0.0), rot_deg=(0.0, 0.0, 0.0))
    b.include_part(mkl.build_mkl_bio_specimen_cylinder, loc=(+2.75, +2.75, 0.0), rot_deg=(0.0, 0.0, 0.0))
    b.include_part(mk.build_mk_int_tactical_console, loc=(0.0, +2.95, 0.0), rot_deg=(0.0, 0.0, 0.0))
    b.add_atlas_screen((0.0, +3.60, 2.25), 2.4, 1.15, facing="-Y", tile=(2, 2), atlas_mat="mk_ui_screen", bezel_mat="oii_steel_girder")

    # Central Stereo Microscope & Core-Sample Assay Bench!
    b.chamfer_box((0.0, +0.25, 0.45), (2.6, 1.25, 0.90), cut=0.04, mat="oii_steel_girder", bucket="struct")
    b.box((0.0, +0.25, 0.92), (2.5, 1.18, 0.05), "oii_lab_panel", bucket="plate")
    # Sculpted assay microscope + glowing ore core sample on bench
    b.cylinder((-0.65, +0.25, 1.16), 0.06, 0.44, "oii_steel_girder", segs=12, bucket="mech")
    b.cylinder((-0.55, +0.25, 1.28), 0.045, 0.28, "oii_hazard_yellow", segs=12, rot=(0.0, math.radians(32.0), 0.0), bucket="fine")
    b.cylinder((+0.48, +0.25, 1.06), 0.14, 0.24, "oii_emi_ore_crystal", segs=12, bucket="raw")

    # Wave 6D Tier-3 Ore Assay Lab Spectrometer, Drawer & Ventilation Hardware (zero glass!)
    for dx in (-0.65, +0.65):
        t3.add_recessed_drawer_pull_front(b, center=(dx, -0.38, 0.58), width=0.88, height=0.24, palette=OII_TIER3_PALETTE)
        t3.add_recessed_drawer_pull_front(b, center=(dx, -0.38, 0.28), width=0.88, height=0.24, palette=OII_TIER3_PALETTE)
    t3.add_recessed_mfd_bezel_screen(b, center=(-2.45, -3.62, 1.68), width=0.56, height=0.38, tile="hull_diag", rot=(0.0, 0.0, math.pi), palette=OII_TIER3_PALETTE)
    t3.add_cooling_fin_heatsink_block(b, center=(+2.45, -3.58, 1.72), width=0.62, depth=0.14, height=0.44, fin_count=14, rot=(0.0, 0.0, math.pi), palette=OII_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(b, center=(-4.63, -2.75, 1.48), width=0.44, height=0.30, rot=(0.0, 0.0, math.pi * 0.5), palette=OII_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(+4.63, -2.75, 1.50), width=0.34, height=0.26, depth=0.10, rot=(0.0, 0.0, -math.pi * 0.5), palette=OII_TIER3_PALETTE)
    t3.add_angled_louver_vent_grille(b, center=(0.0, +3.63, 3.28), width=1.60, height=0.38, depth=0.07, palette=OII_TIER3_PALETTE)

    b.add_ceiling_deck(10.0, 8.0, z_top=FLOOR_H, cutaway_roof=cutaway_roof, roof_mat="oii_concrete_wall", rib_mat="oii_steel_girder", emi_mat="oii_emi_cool")


# ---------------------------------------------------------------------------
# 12. `oii_cargo_loading_dock_12m` (12 × 10 × 4.0 m — Open Freight Bay + Conveyor + Spine Door!)
# ---------------------------------------------------------------------------
def build_oii_cargo_loading_dock_12m(b: IndustrialInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    b.add_floor_slab(12.0, 10.0, mat="oii_concrete_floor", walk_mat=None)
    b.box((0.0, -4.65, 0.012), (6.8, 0.52, 0.022), "oii_hazard_yellow", bucket="fine")

    # Wide 6.4×3.55 m Open Exterior Loading Bay (-Y) + Rear 2.8×2.9 m Interior Door (+Y)
    b.add_wall_with_openings((0.0, -5.0 + WALL_T * 0.5, 0.0), 12.0, FLOOR_H, facing="-Y",
                             openings=[{"pos": 0.0, "w": 6.4, "z0": 0.0, "z1": 3.55, "kind": "door"}],
                             wall_mat="oii_concrete_wall", upper_mat="oii_rusted_cladding", frame_mat="oii_steel_girder", trim_mat="oii_hazard_yellow", emi_mat="oii_emi_amber")
    b.add_wall_with_openings((0.0, +5.0 - WALL_T * 0.5, 0.0), 12.0, FLOOR_H, facing="+Y",
                             openings=[{"pos": 0.0, "w": DOOR_W, "z0": 0.0, "z1": DOOR_H, "kind": "door"}],
                             wall_mat="oii_concrete_wall", upper_mat="oii_rusted_cladding", frame_mat="oii_steel_girder", trim_mat="oii_hazard_yellow", emi_mat="oii_emi_amber")
    b.add_wall_with_openings((-6.0 + WALL_T * 0.5, 0.0, 0.0), 10.0, FLOOR_H, facing="-X", openings=[],
                             wall_mat="oii_concrete_wall", upper_mat="oii_rusted_cladding", frame_mat="oii_steel_girder", trim_mat="oii_hazard_yellow")
    b.add_wall_with_openings((+6.0 - WALL_T * 0.5, 0.0, 0.0), 10.0, FLOOR_H, facing="+X", openings=[],
                             wall_mat="oii_concrete_wall", upper_mat="oii_rusted_cladding", frame_mat="oii_steel_girder", trim_mat="oii_hazard_yellow")

    # Powered Steel Ore & Crate Roller Conveyor Line running along West lane (X = -3.45)!
    b.chamfer_box((-3.45, +0.2, 0.44), (1.55, 7.6, 0.88), cut=0.04, mat="oii_steel_girder", bucket="struct")
    for ry in range(-3, 4):
        b.cylinder((-3.45, +0.2 + ry * 0.95, 0.90), 0.08, 1.38, "mk_chrome", segs=12, rot=(0.0, math.pi * 0.5, 0.0), bucket="smooth")
    b.include_part(mkf.build_mkf_strapped_cargo_cluster, loc=(-3.45, +1.5, 0.94), rot_deg=(0.0, 0.0, 0.0), scale=0.68)

    # Heavy Industrial Cargo Pallet Racks on East (+X) side (leaving wide 4.2 m walk/forklift lane in center!)
    b.include_part(mkf.build_mkf_strapped_cargo_cluster, loc=(+4.25, +2.15, 0.0), rot_deg=(0.0, 0.0, -90.0))
    b.include_part(mkf.build_mkf_strapped_cargo_cluster, loc=(+4.25, -1.65, 0.0), rot_deg=(0.0, 0.0, -90.0))
    b.include_part(mkh.build_mkh_ordnance_loader_pallet, loc=(+2.25, +2.85, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=0.88)
    b.add_atlas_screen((-3.4, +4.60, 2.25), 2.2, 0.95, facing="-Y", tile=(0, 1), atlas_mat="mk_signage_plate", bezel_mat="oii_steel_girder")

    # Wave 6D Tier-3 Cargo Loading Dock Tie-Down, Hydraulic & Cladding Hardware
    for sx in (-1.0, 1.0):
        t3.add_tie_down_d_ring_recess(b, center=(sx * 1.45, -2.25, 0.0), size=0.26, depth=0.042, palette=OII_TIER3_PALETTE)
        t3.add_tie_down_d_ring_recess(b, center=(sx * 1.45, +1.85, 0.0), size=0.26, depth=0.042, palette=OII_TIER3_PALETTE)
        t3.add_fresnel_strobe_beacon(b, center=(sx * 3.65, -4.58, 3.35), radius=0.10, height=0.24, rot=(math.pi, 0.0, 0.0), emitter_mat="emi_amber", palette=OII_TIER3_PALETTE)
    t3.add_corrugated_ribbed_sheet_panel(b, center=(-5.63, -1.25, 2.15), width=2.20, height=1.35, depth=0.055, ribs=9, rot=(0.0, 0.0, math.pi * 0.5), palette=OII_TIER3_PALETTE)
    t3.add_flanged_pipe_elbow_manifold(b, center=(-5.54, +2.45, 2.25), pipe_r=0.072, bend_r=0.20, palette=OII_TIER3_PALETTE)
    t3.add_rotary_handwheel_valve(b, center=(-5.54, +2.45, 1.48), radius=0.16, stem_h=0.15, rot=(0.0, math.pi * 0.5, 0.0), palette=OII_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(b, center=(+2.45, +4.63, 1.48), width=0.46, height=0.32, palette=OII_TIER3_PALETTE)
    t3.add_keypad_access_terminal(b, center=(-2.15, +4.63, 1.42), width=0.22, height=0.32, palette=OII_TIER3_PALETTE)

    b.add_ceiling_deck(12.0, 10.0, z_top=FLOOR_H, cutaway_roof=cutaway_roof, roof_mat="oii_concrete_wall", rib_mat="oii_steel_girder", emi_mat="oii_emi_amber")


# ---------------------------------------------------------------------------
# 13. `oii_subsurface_mine_tunnel_8m` (8 × 8 × 4.0 m — Rock-Cut Steel-Arch Mine Tunnel!)
# ---------------------------------------------------------------------------
def build_oii_subsurface_mine_tunnel_8m(b: IndustrialInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    b.add_floor_slab(8.0, 8.0, mat="oii_rock_tunnel", walk_mat=None)
    b.add_mine_rail_track((0.0, 0.0, 0.0), 8.0, axis="Y")

    # Thick blasted rock side walls (leaving 4.6 m clear rock-cut gallery!) + arched -Y / +Y tunnel portals
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 3.15, 0.0, 2.0), (1.70, 8.0, 4.0), cut=0.22, mat="oii_rock_tunnel", bucket="mega")
        # Irregular organic blasted rock outcrops along tunnel shoulders
        for ry in (-2.6, 0.0, +2.6):
            b.sphere((sx * 2.45, ry, 1.25 + (0.3 if ry == 0 else 0.0)), 0.58, "oii_rock_tunnel", u_segs=8, v_segs=6, bucket="mega")
    # Bolted horseshoe steel support arches every 2.4 m
    for ry in (-3.2, -1.1, +1.1, +3.2):
        b.add_horseshoe_tunnel_rib(ry, width=4.6, height=3.55, cutaway_roof=cutaway_roof)
    # Overhead steel ventilation duct tube & glowing caged amber tunnel work-lamps!
    b.cylinder((-1.75, 0.0, 2.75), 0.24, 7.8, "oii_rusted_cladding", segs=12, rot=(math.pi * 0.5, 0.0, 0.0), bucket="smooth")
    for ly in (-2.0, +2.0):
        b.box((+2.10, ly, 2.30), (0.16, 0.22, 0.34), "oii_steel_girder", bucket="mech")
        b.sphere((+2.00, ly, 2.25), 0.11, "oii_emi_amber", u_segs=10, v_segs=8, bucket="raw")

    # Wave 6D Tier-3 Subsurface Mine Tunnel Dewatering, Lagging & Arch Hardware (clear of 3.4m rail tunnel!)
    for sx in (-1.0, 1.0):
        t3.add_corrugated_ribbed_sheet_panel(b, center=(sx * 2.22, 0.0, 1.15), width=1.80, height=1.35, depth=0.055, ribs=8, rot=(0.0, 0.0, -sx * math.pi * 0.5), palette=OII_TIER3_PALETTE)
        t3.add_gusset_bracket_rib(b, center=(sx * 2.18, -1.1, 1.95), length=0.34, height=0.34, rot=(0.0, 0.0, math.pi if sx > 0 else 0.0), palette=OII_TIER3_PALETTE)
        t3.add_gusset_bracket_rib(b, center=(sx * 2.18, +1.1, 1.95), length=0.34, height=0.34, rot=(0.0, 0.0, math.pi if sx > 0 else 0.0), palette=OII_TIER3_PALETTE)
        t3.add_recessed_hex_bolt_plate(b, center=(sx * 2.18, -3.2, 0.85), width=0.28, height=0.28, rot=(math.pi * 0.5, 0.0, -sx * math.pi * 0.5), palette=OII_TIER3_PALETTE)
    t3.add_flanged_pipe_elbow_manifold(b, center=(-2.12, -2.05, 1.85), pipe_r=0.072, bend_r=0.20, palette=OII_TIER3_PALETTE)
    t3.add_rotary_handwheel_valve(b, center=(-2.12, -2.05, 1.25), radius=0.16, stem_h=0.14, rot=(0.0, math.pi * 0.5, 0.0), palette=OII_TIER3_PALETTE)
    t3.add_braided_hose_loom(b, p0=(-2.14, +1.85, 2.35), p1=(-1.96, +2.05, 1.85), p2=(-1.96, +2.45, 1.45), p3=(-2.14, +2.65, 1.15), radius=0.022, strands=2, palette=OII_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(+2.14, 0.0, 1.65), width=0.32, height=0.24, depth=0.10, rot=(0.0, 0.0, -math.pi * 0.5), palette=OII_TIER3_PALETTE)
    t3.add_fresnel_strobe_beacon(b, center=(+2.05, -2.0, 2.55), radius=0.09, height=0.22, emitter_mat="emi_amber", palette=OII_TIER3_PALETTE)
    t3.add_fresnel_strobe_beacon(b, center=(+2.05, +2.0, 2.55), radius=0.09, height=0.22, emitter_mat="emi_amber", palette=OII_TIER3_PALETTE)

    if not cutaway_roof:
        b.box((0.0, 0.0, 3.78), (8.0, 8.0, 0.44), "oii_rock_tunnel", bucket="mega")


# ---------------------------------------------------------------------------
# 14. `oii_mine_tunnel_junction_8m` (8 × 8 × 4.0 m — 3-Way Rock-Cut Mine Junction!)
# ---------------------------------------------------------------------------
def build_oii_mine_tunnel_junction_8m(b: IndustrialInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    b.add_floor_slab(8.0, 8.0, mat="oii_rock_tunnel", walk_mat=None)
    b.add_mine_rail_track((0.0, 0.0, 0.0), 8.0, axis="Y")
    b.add_mine_rail_track((+2.0, 0.0, 0.0), 4.0, axis="X")

    # Solid rock wall on -X + rock corner buttresses framing -Y, +Y, +X arched mine portals!
    b.chamfer_box((-3.15, 0.0, 2.0), (1.70, 8.0, 4.0), cut=0.22, mat="oii_rock_tunnel", bucket="mega")
    for sy in (-1.0, 1.0):
        b.chamfer_box((+3.15, sy * 3.15, 2.0), (1.70, 1.70, 4.0), cut=0.22, mat="oii_rock_tunnel", bucket="mega")
    # Portal horseshoe arches framing -Y & +Y entries + heavy steel junction header beams
    for ry in (-3.3, +3.3):
        b.add_horseshoe_tunnel_rib(ry, width=4.6, height=3.55, cutaway_roof=cutaway_roof)
    # East branch portal columns & header
    for sy in (-1.0, 1.0):
        b.chamfer_box((+3.35, sy * 2.15, 1.75), (0.30, 0.30, 3.5), cut=0.04, mat="oii_steel_girder", bucket="struct")
    b.chamfer_box((+3.35, 0.0, 3.45), (0.34, 4.5, 0.30), cut=0.04, mat="oii_hazard_yellow", bucket="struct")

    # Ore chute hopper, emergency mine refuge cabinet & caged lamps on -X rock face!
    b.include_part(mkl.build_mkl_fire_suppression_cabinet, loc=(-2.12, -1.5, 0.0), rot_deg=(0.0, 0.0, 90.0))
    b.include_part(mk.build_mk_switchgear_box, loc=(-2.05, +1.5, 0.30), rot_deg=(0.0, 0.0, 90.0), scale=0.84)
    b.sphere((-2.15, 0.0, 2.55), 0.14, "oii_emi_amber", u_segs=10, v_segs=8, bucket="raw")

    # Wave 6D Tier-3 Mine Junction Valve, Gusset, Cladding & Signal Hardware
    t3.add_flanged_pipe_elbow_manifold(b, center=(-2.15, -0.15, 2.05), pipe_r=0.072, bend_r=0.20, palette=OII_TIER3_PALETTE)
    t3.add_rotary_handwheel_valve(b, center=(-2.15, -0.15, 1.35), radius=0.17, stem_h=0.14, rot=(0.0, math.pi * 0.5, 0.0), palette=OII_TIER3_PALETTE)
    t3.add_braided_hose_loom(b, p0=(-2.15, +1.5, 2.15), p1=(-1.95, +1.25, 2.55), p2=(-1.95, +0.55, 2.85), p3=(-2.15, +0.15, 2.95), radius=0.022, strands=2, palette=OII_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(b, center=(-2.22, +0.45, 1.50), width=0.42, height=0.28, rot=(0.0, 0.0, math.pi * 0.5), palette=OII_TIER3_PALETTE)
    t3.add_corrugated_ribbed_sheet_panel(b, center=(-2.24, -2.65, 1.55), width=1.20, height=1.25, depth=0.05, ribs=6, rot=(0.0, 0.0, math.pi * 0.5), palette=OII_TIER3_PALETTE)
    for sy in (-1.0, 1.0):
        t3.add_gusset_bracket_rib(b, center=(+3.35, sy * 2.05, 3.05), length=0.38, height=0.38, rot=(0.0, 0.0, -sy * math.pi * 0.5), palette=OII_TIER3_PALETTE)
    t3.add_fresnel_strobe_beacon(b, center=(-2.10, 0.0, 2.95), radius=0.095, height=0.22, emitter_mat="emi_amber", palette=OII_TIER3_PALETTE)

    if not cutaway_roof:
        b.box((0.0, 0.0, 3.78), (8.0, 8.0, 0.44), "oii_rock_tunnel", bucket="mega")


# ---------------------------------------------------------------------------
# 15. `oii_monumental_smelter_hall_36m` (36 × 24 × 16.0 m — Colossal 3-Story Cavern Smelter!)
#     Truly fills the vastness of `rf3_smelter_bastion_96m` (towering molten crucibles,
#     overhead pouring ladle crane, glowing slag rivers, 2F/3F catwalks & Master Control Bridge!)
# ---------------------------------------------------------------------------
def build_oii_monumental_smelter_hall_36m(b: IndustrialInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    W, D, H = 36.0, 24.0, 16.0
    b.add_floor_slab(W, D, z_top=0.0, thick=0.36, mat="oii_concrete_floor", walk_mat=None)

    # 1. Perimeter 16 m-Tall Heavy Armored Industrial Cavern Walls + 100% FLUSH Blast Portals!
    # South (-Y, Y=-12): Wide 6.4×4.5 m Haulage Entry Mouth at Z=0 + solid upper smelter wall Z=4..16!
    b.add_wall_with_openings(
        (0.0, -12.0 + WALL_T * 0.5, 0.0), W, 6.0, facing="-Y",
        openings=[{"pos": 0.0, "w": 6.4, "z0": 0.0, "z1": 4.5, "kind": "door"}],
        wall_mat="oii_concrete_wall", upper_mat="oii_rusted_cladding", frame_mat="oii_steel_girder",
        trim_mat="oii_hazard_yellow", emi_mat="oii_emi_amber",
    )
    b.add_wall_with_openings(
        (0.0, -12.0 + WALL_T * 0.5, 6.0), W, 10.0, facing="-Y", openings=[],
        wall_mat="oii_concrete_wall", upper_mat="oii_rusted_cladding", frame_mat="oii_steel_girder", trim_mat="oii_hazard_yellow",
    )
    # North (+Y, Y=+12): Flush 1F/2F/3F Heavy Industrial Elevator Portals at X = +6.0 (Z = 0, 4, 8 m)!
    for zl in (0.0, 4.0, 8.0):
        # Facing "+Y" flips local X -> -X, so world X=+6.0 is local pos=-6.0!
        b.add_wall_with_openings(
            (0.0, +12.0 - WALL_T * 0.5, zl), W, FLOOR_H, facing="+Y",
            openings=[{"pos": -6.0, "w": 3.2, "z0": 0.0, "z1": 3.0, "kind": "door"}],
            wall_mat="oii_concrete_wall", upper_mat="oii_rusted_cladding", frame_mat="oii_steel_girder",
            trim_mat="oii_hazard_yellow", emi_mat="oii_emi_amber",
        )
    b.add_wall_with_openings(
        (0.0, +12.0 - WALL_T * 0.5, 12.0), W, 4.0, facing="+Y", openings=[],
        wall_mat="oii_concrete_wall", upper_mat="oii_rusted_cladding", frame_mat="oii_steel_girder", trim_mat="oii_hazard_yellow",
    )
    # West (-X) & East (+X): 1F Flush Blast Doorways at Y=0.0 -> Assay Lab & Fabrication/Substation Wings!
    for sx, fac in ((-1.0, "-X"), (+1.0, "+X")):
        b.add_wall_with_openings(
            (sx * (18.0 - WALL_T * 0.5), 0.0, 0.0), D, FLOOR_H, facing=fac,
            openings=[{"pos": 0.0, "w": DOOR_W, "z0": 0.0, "z1": DOOR_H, "kind": "door"}],
            wall_mat="oii_concrete_wall", upper_mat="oii_rusted_cladding", frame_mat="oii_steel_girder",
            trim_mat="oii_hazard_yellow", emi_mat="oii_emi_amber",
        )
        b.add_wall_with_openings(
            (sx * (18.0 - WALL_T * 0.5), 0.0, FLOOR_H), D, H - FLOOR_H, facing=fac, openings=[],
            wall_mat="oii_concrete_wall", upper_mat="oii_rusted_cladding", frame_mat="oii_steel_girder", trim_mat="oii_hazard_yellow",
        )

    # 2. Five Colossal Cathedral Steel Portal Arch Ribs & Crane Runway Corbels (spanning full 36×16 m!)
    for ry in (-9.6, -4.8, 0.0, +4.8, +9.6):
        for sx in (-1.0, 1.0):
            # Massive vertical wall I-beam buttress pilasters (at ry==0.0, transfer above the 1F flush doorway Z=4.0..15.6!)
            if abs(ry) < 0.01:
                b.chamfer_box((sx * 17.35, ry, 9.8), (0.85, 0.72, 11.6), cut=0.08, mat="oii_steel_girder", bucket="struct")
            else:
                b.chamfer_box((sx * 17.35, ry, 7.8), (0.85, 0.72, 15.6), cut=0.08, mat="oii_steel_girder", bucket="struct")
            # Heavy steel crane runway corbel bracket at Z = 11.4 m
            b.chamfer_box((sx * 16.55, ry, 11.2), (1.45, 0.62, 0.95), cut=0.08, mat="oii_hazard_yellow", bucket="struct")
            # Angled cathedral haunch struts arching into roof vault
            b.beam((sx * 17.1, ry, 12.6), (sx * 13.8, ry, 15.5), 0.52, 0.62, "oii_steel_girder", bucket="struct")
            # Glowing vertical industrial sodium light bar on every main pilaster!
            b.box((sx * 16.88, ry, 6.2), (0.08, 0.16, 2.4), "oii_emi_amber", bucket="raw")
        if not cutaway_roof:
            b.chamfer_box((0.0, ry, 15.45), (34.4, 0.68, 0.72), cut=0.06, mat="oii_steel_girder", bucket="struct")
            b.box((0.0, ry, 15.02), (24.0, 0.24, 0.10), "oii_emi_amber", bucket="raw")

    # 3. TWIN COLOSSAL 11.5 m-TALL TOWERING MOLTEN ORE BLAST CRUCIBLE FURNACES (X = -9.6 & +9.6, Y = +1.8)!
    for sx in (-1.0, 1.0):
        fx = sx * 9.6
        # Deep recessed blazing incandescent molten slag basin & longitudinal slag-river trough (`Y = -6.2..+7.6`)!
        b.chamfer_box((fx, +0.6, 0.42), (6.4, 13.4, 0.84), cut=0.14, mat="oii_hazard_black", bucket="struct")
        # 4 thick refractory curb walls framing the wide-open blazing molten slag sea!
        b.chamfer_box((fx - 2.95, +0.6, 0.96), (0.58, 13.6, 0.34), cut=0.06, mat="oii_steel_girder", bucket="struct")
        b.chamfer_box((fx + 2.95, +0.6, 0.96), (0.58, 13.6, 0.34), cut=0.06, mat="oii_steel_girder", bucket="struct")
        b.chamfer_box((fx, -5.95, 0.96), (6.5, 0.58, 0.34), cut=0.06, mat="oii_steel_girder", bucket="struct")
        b.chamfer_box((fx, +7.15, 0.96), (6.5, 0.58, 0.34), cut=0.06, mat="oii_steel_girder", bucket="struct")
        # Blazing open molten lava-metal bath + incandescent gold-white hot core channels!
        b.box((fx, +0.6, 0.90), (5.35, 12.4, 0.14), "oii_emi_molten", bucket="raw")
        b.box((fx, +0.6, 0.985), (3.45, 11.2, 0.03), "oii_emi_amber", bucket="raw")
        # Cooled dark iron-slag baffle bridges across the channel for industrial scale depth
        for by in (-3.6, +4.4):
            b.chamfer_box((fx, by, 1.02), (4.8, 0.48, 0.08), cut=0.02, mat="oii_hazard_black", bucket="mech")

        # Towering 11.5 m Vertical Blast Crucible Cylinder + Refractory Clamping Rings + Overhead Corrugated Hood!
        b.cylinder((fx, +2.0, 2.40), 2.55, 3.20, "oii_rusted_cladding", segs=24, bucket="struct")
        b.cylinder((fx, +2.0, 5.60), 2.25, 3.40, "oii_steel_girder", segs=24, bucket="struct", r_top=1.95)
        b.cylinder((fx, +2.0, 9.60), 1.95, 4.80, "oii_rusted_cladding", segs=24, bucket="struct", r_top=1.55)
        # Massive overhead exhaust flue hood rising into ceiling (`Z = 12..15.6 m`)
        b.cylinder((fx, +2.0, 13.7), 2.35, 3.40, "oii_steel_girder", segs=20, bucket="struct", r_top=1.65)
        # Heavy structural clamping collars & blazing molten furnace viewing-port rings!
        for rz, rr, rm in (
            (1.65, 2.74, "oii_hazard_yellow"),
            (3.65, 2.66, "oii_steel_girder"),
            (5.40, 2.38, "oii_hazard_yellow"),
            (7.45, 2.16, "oii_steel_girder"),
            (10.20, 2.04, "oii_hazard_yellow"),
        ):
            b.ring((fx, +2.0, rz), rr, rr - 0.28, 0.34, rm, segs=24, bucket="mech")
        # Glowing furnace slit bands revealing white-hot smelting core inside crucible!
        for gz, gr in ((2.65, 2.58), (4.65, 2.30), (6.45, 2.12), (8.65, 1.98)):
            b.ring((fx, +2.0, gz), gr, gr - 0.10, 0.24, "oii_emi_molten", segs=24, bucket="raw")
        # 4 vertical heavy hydraulic tuyere feed pipes clinging to each crucible!
        for pa in (0.4, 2.0, 3.6, 5.1):
            px_p = fx + math.cos(pa) * 2.55
            py_p = +2.0 + math.sin(pa) * 2.55
            b.cylinder((px_p, py_p, 5.2), 0.22, 8.6, "oii_copper_busbar", segs=10, bucket="smooth")
        # Massive cantilevered molten pouring launder spout cascading glowing liquid metal into trough (-Y front)!
        b.chamfer_box((fx, -1.35, 2.65), (1.35, 2.40, 0.52), cut=0.06, mat="oii_steel_girder", bucket="struct")
        b.box((fx, -1.45, 2.94), (0.82, 2.15, 0.08), "oii_emi_molten", bucket="raw")
        # Blazing pouring cascade column + splash halo into open slag channel!
        b.cylinder((fx, -2.45, 1.92), 0.34, 1.95, "oii_emi_molten", segs=14, bucket="raw")
        b.cylinder((fx, -2.45, 1.02), 0.92, 0.08, "oii_emi_amber", segs=16, bucket="raw")
        # Hazard kickstrips lining the safety walkway facing each basin
        b.add_hazard_kickstrip((fx - sx * 3.45, -6.2, 0.02), (fx - sx * 3.45, +7.4, 0.02), height=0.24)

    # 4. CENTRAL INGOT CASTING PIT & OVERHEAD POURING LADLE GANTRY CRANE (Z = 10.2..13.8 m)!
    # Central sunken ingot mold crucible receiver at (0.0, +2.2, 0.0)
    b.chamfer_box((0.0, +2.2, 0.38), (4.6, 4.6, 0.76), cut=0.14, mat="oii_hazard_black", bucket="struct")
    b.ring((0.0, +2.2, 0.86), 2.15, 1.65, 0.26, "oii_steel_girder", segs=20, bucket="struct")
    b.cylinder((0.0, +2.2, 0.82), 1.66, 0.14, "oii_emi_molten", segs=20, bucket="raw")
    b.cylinder((0.0, +2.2, 0.91), 1.05, 0.04, "oii_emi_amber", segs=20, bucket="raw")
    b.add_railing_run((-2.65, -0.35, 0.0), (+2.65, -0.35, 0.0), rail_mat="oii_hazard_yellow", post_mat="oii_steel_girder")
    b.add_railing_run((-2.65, +4.75, 0.0), (+2.65, +4.75, 0.0), rail_mat="oii_hazard_yellow", post_mat="oii_steel_girder")

    # Longitudinal steel crane runway rails running along West & East walls (Z = 11.75 m)
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 16.35, 0.0, 11.85), (0.62, 23.2, 0.72), cut=0.05, mat="oii_steel_girder", bucket="struct")
    # Colossal Twin Yellow Overhead Foundry Bridge Crane Girders spanning 33 m at Y = +0.8 & +3.6, Z = 12.65 m!
    for cy in (+0.65, +3.75):
        b.chamfer_box((0.0, cy, 12.75), (33.0, 0.72, 1.15), cut=0.08, mat="oii_hazard_yellow", bucket="struct")
        b.box((0.0, cy, 12.14), (30.0, 0.20, 0.08), "oii_emi_amber", bucket="raw")
    # Heavy bridge trolley crab centered at (0.0, +2.2, 12.4) + twin forged hook cables suspending colossal pouring ladle!
    b.chamfer_box((0.0, +2.2, 12.95), (4.6, 3.8, 1.10), cut=0.10, mat="oii_steel_girder", bucket="struct")
    for sx in (-1.0, 1.0):
        b.cylinder((sx * 1.65, +2.2, 10.1), 0.11, 5.2, "mk_chrome", segs=10, bucket="smooth")
        b.chamfer_box((sx * 1.65, +2.2, 7.45), (0.36, 0.55, 0.95), cut=0.04, mat="oii_hazard_yellow", bucket="mech")
    # Colossal Tilted Suspended Armored Molten Pouring Ladle (`Z = 6.2..8.6 m`) pouring glowing stream into center pit!
    b.push_xform(Matrix.Translation(Vector((0.0, +2.2, 7.2))) @ Matrix.Rotation(math.radians(18.0), 4, "Y"))
    b.cylinder((0.0, 0.0, 0.0), 1.48, 2.55, "oii_rusted_cladding", segs=20, bucket="struct", r_top=1.72)
    b.ring((0.0, 0.0, 0.65), 1.84, 1.54, 0.26, "oii_hazard_yellow", segs=20, bucket="mech")
    b.ring((0.0, 0.0, -0.55), 1.66, 1.42, 0.24, "oii_steel_girder", segs=20, bucket="mech")
    b.cylinder((0.0, 0.0, 1.16), 1.58, 0.22, "oii_emi_molten", segs=20, bucket="raw")
    b.pop_xform()
    # Blazing vertical molten stream pouring from tilted ladle lip straight down into central ingot pit!
    b.cylinder((+1.18, +2.2, 4.15), 0.26, 6.50, "oii_emi_molten", segs=14, bucket="raw")
    b.cylinder((+1.18, +2.2, 0.95), 0.78, 0.08, "oii_emi_amber", segs=16, bucket="raw")

    # 5. Ground-Floor Grated Walkways & Transverse Bridges (100% clear paths South <-> West/East/North Elevator!)
    b.add_grate_trench_strip((0.0, -6.2, 0.0), 3.2, 11.2, axis="Y", grate_mat="oii_grate_catwalk", curb_mat="oii_steel_girder", emi_mat="oii_emi_amber")
    b.add_grate_trench_strip((0.0, -8.8, 0.0), 2.4, 32.0, axis="X", grate_mat="oii_grate_catwalk", curb_mat="oii_steel_girder", emi_mat="oii_emi_amber")
    b.add_grate_trench_strip((0.0, +9.4, 0.0), 2.4, 32.0, axis="X", grate_mat="oii_grate_catwalk", curb_mat="oii_steel_girder", emi_mat="oii_emi_amber")
    # Safety guardrails lining central walkway flanks
    for sx in (-1.0, 1.0):
        b.add_railing_run((sx * 4.4, -6.2, 0.0), (sx * 4.4, +7.4, 0.0), rail_mat="oii_hazard_yellow", post_mat="oii_steel_girder")

    # 6. MULTI-LEVEL 2F (Z=+4.0 m) & 3F (Z=+8.0 m) GRATED STEEL PERIMETER CATWALK GALLERIES + STAIRS!
    cw = 2.40
    for z_cat in (4.0, 8.0):
        # South catwalk (Y in [-11.68, -9.28])
        b.box((0.0, -10.48, z_cat - 0.12), (35.36, cw, 0.24), "oii_grate_catwalk", bucket="plate")
        b.chamfer_box((0.0, -9.28, z_cat - 0.14), (30.6, 0.16, 0.28), cut=0.02, mat="oii_hazard_yellow", bucket="struct")
        # North catwalk (Y in [+9.28, +11.68])
        b.box((0.0, +10.48, z_cat - 0.12), (35.36, cw, 0.24), "oii_grate_catwalk", bucket="plate")
        b.chamfer_box((0.0, +9.28, z_cat - 0.14), (30.6, 0.16, 0.28), cut=0.02, mat="oii_hazard_yellow", bucket="struct")
        # West & East side catwalks (leaving open stair arrival pockets cleanly!)
        # 2F West leaves stair void Y in [-7.2, -1.6] on Z=4; 3F East leaves stair void Y in [-7.2, -1.6] on Z=8!
        if z_cat == 4.0:
            b.box((-16.48, +3.84, z_cat - 0.12), (cw, 10.88, 0.24), "oii_grate_catwalk", bucket="plate")
            b.box((-16.48, -8.24, z_cat - 0.12), (cw, 2.08, 0.24), "oii_grate_catwalk", bucket="plate")
            b.box((+16.48,  0.00, z_cat - 0.12), (cw, 18.56, 0.24), "oii_grate_catwalk", bucket="plate")
        else:
            b.box((-16.48,  0.00, z_cat - 0.12), (cw, 18.56, 0.24), "oii_grate_catwalk", bucket="plate")
            b.box((+16.48, +3.84, z_cat - 0.12), (cw, 10.88, 0.24), "oii_grate_catwalk", bucket="plate")
            b.box((+16.48, -8.24, z_cat - 0.12), (cw, 2.08, 0.24), "oii_grate_catwalk", bucket="plate")
        # Safety yellow guardrails along ALL open inner catwalk edges!
        b.add_railing_run((-15.28, -9.28, z_cat), (+15.28, -9.28, z_cat), rail_mat="oii_hazard_yellow", post_mat="oii_steel_girder")
        if z_cat == 4.0:
            b.add_railing_run((-15.28, +9.28, z_cat), (+15.28, +9.28, z_cat), rail_mat="oii_hazard_yellow", post_mat="oii_steel_girder")
        else:
            # Leave opening into 3F cantilevered Master Control Bridge (X in [-6.0, +2.0])!
            b.add_railing_run((-15.28, +9.28, z_cat), (-6.0, +9.28, z_cat), rail_mat="oii_hazard_yellow", post_mat="oii_steel_girder")
            b.add_railing_run((+2.0, +9.28, z_cat), (+15.28, +9.28, z_cat), rail_mat="oii_hazard_yellow", post_mat="oii_steel_girder")
        b.add_railing_run((-15.28, -9.28, z_cat), (-15.28, +9.28, z_cat), rail_mat="oii_hazard_yellow", post_mat="oii_steel_girder")
        b.add_railing_run((+15.28, -9.28, z_cat), (+15.28, +9.28, z_cat), rail_mat="oii_hazard_yellow", post_mat="oii_steel_girder")
        # Under-catwalk industrial work strip lamps illuminating the cavern floor
        for lx in (-10.0, 0.0, +10.0):
            b.box((lx, -10.2, z_cat - 0.28), (3.8, 0.16, 0.06), "oii_emi_amber", bucket="raw")
            b.box((lx, +10.2, z_cat - 0.28), (3.8, 0.16, 0.06), "oii_emi_amber", bucket="raw")

    # Walkable Internal Steel Industrial Staircases (1F->2F on West flank, 2F->3F on East flank!)
    b.add_walkable_stair_flight(
        (-16.48, -7.20), 0.0, 4.0, 5.60, 1.85, rot_z_deg=0.0,
        tread_mat="oii_grate_catwalk", stringer_mat="oii_steel_girder", rail_mat="oii_hazard_yellow", emi_mat="oii_emi_amber",
        rail_left=False, rail_right=True, n_steps=16,
    )
    b.add_walkable_stair_flight(
        (+16.48, -7.20), 4.0, 8.0, 5.60, 1.85, rot_z_deg=0.0,
        tread_mat="oii_grate_catwalk", stringer_mat="oii_steel_girder", rail_mat="oii_hazard_yellow", emi_mat="oii_emi_amber",
        rail_left=True, rail_right=False, n_steps=16,
    )

    # 7. 3F CANTILEVERED GLASS FOUNDRY MASTER CONTROL BALCONY (Z = +8.0..11.8 m, X in [-6.2, +2.2], Y in [+5.6, +9.4])!
    # Projects boldly over the blazing furnace floor with canted armored glass looking straight at the pouring ladle & twin crucibles!
    mcx = -2.0
    b.chamfer_box((mcx, +7.50, 8.0 - 0.16), (8.6, 3.9, 0.32), cut=0.06, mat="oii_steel_girder", bucket="struct")
    # Heavy diagonal steel under-brackets anchoring cantilevered control balcony to North cavern wall!
    for bx in (-5.6, -2.0, +1.6):
        b.beam((bx, +11.6, 5.2), (bx, +5.8, 7.85), 0.34, 0.42, "oii_steel_girder", bucket="struct")
    # Low armored knee parapet + canted open-mullion armored control balcony frame (ZERO glass!)
    b.box((mcx, +5.68, 8.48), (8.4, 0.24, 0.96), "oii_concrete_wall", bucket="monolith")
    # Overhead blast-heat baffle visor fin (replaces translucent oii_glass_armored — 100% clear sightline!)
    b.chamfer_box((mcx, +5.54, 11.12), (8.0, 0.22, 0.12), cut=0.02, mat="oii_hazard_yellow", bucket="mech", rot=(math.radians(-8.0), 0.0, 0.0))
    for sx in (-1.0, 1.0):
        b.box((mcx + sx * 4.18, +7.50, 8.48), (0.24, 3.6, 0.96), "oii_concrete_wall", bucket="monolith")
        b.chamfer_box((mcx + sx * 4.18, +7.50, 11.12), (0.22, 3.4, 0.12), cut=0.02, mat="oii_hazard_yellow", bucket="mech")
    for mx in (-6.1, -4.0, -2.0, 0.0, +2.1):
        b.chamfer_box((mx, +5.60, 10.12), (0.18, 0.26, 2.38), cut=0.02, mat="oii_steel_girder", bucket="struct", rot=(math.radians(-8.0), 0.0, 0.0))
    # Armored balcony canopy roof brow
    b.chamfer_box((mcx, +7.55, 11.45), (8.8, 4.2, 0.36), cut=0.06, mat="oii_steel_girder", bucket="struct")
    b.box((mcx, +5.46, 11.32), (8.0, 0.08, 0.08), "oii_emi_cyan", bucket="raw")
    # 3 Tiered Foundry Telemetry Consoles + Chairs + E-Stop Pedestal overlooking the molten crucibles!
    for cx, tile in ((-4.2, (0, 3)), (-2.0, (1, 1)), (+0.2, (2, 1))):
        b.include_part(mk.build_mk_int_tactical_console, loc=(cx, +6.75, 8.0), rot_deg=(0.0, 0.0, 180.0), scale=0.84)
        b.include_part(mk.build_mk_int_ergo_chair, loc=(cx, +7.85, 8.0), rot_deg=(0.0, 0.0, 0.0), scale=0.92)
        b.add_atlas_screen((cx, +6.05, 10.95), 1.55, 0.48, facing="+Y", tile=tile, atlas_mat="mk_ui_screen", bezel_mat="oii_steel_girder", tilt_deg=-15.0)
    # Prominent glowing elevator lobby signage at North (+6.0, +11.6) on ALL 3 levels!
    for zl in (0.0, 4.0, 8.0):
        b.add_atlas_screen((+6.0, +11.60, zl + 3.36), 2.5, 0.44, facing="-Y", atlas_mat="mk_signage_plate", bezel_mat="oii_steel_girder", sign_key="deep_core_bore")

    # Wave 6D Tier-3 Monumental Smelter Hall Heavy Foundry Piping, Gussets, Valves & Cladding (zero glass!)
    for sx in (-1.0, 1.0):
        t3.add_flanged_pipe_elbow_manifold(b, center=(sx * 12.6, +2.0, 2.85), pipe_r=0.11, bend_r=0.32, rot=(0.0, 0.0, math.pi if sx > 0 else 0.0), palette=OII_TIER3_PALETTE)
        t3.add_rotary_handwheel_valve(b, center=(sx * 13.0, -3.5, 1.48), radius=0.22, stem_h=0.18, rot=(0.0, -sx * math.pi * 0.5, 0.0), palette=OII_TIER3_PALETTE)
        t3.add_corrugated_ribbed_sheet_panel(b, center=(sx * 17.55, +4.8, 5.85), width=3.20, height=1.80, depth=0.065, ribs=12, rot=(0.0, 0.0, -sx * math.pi * 0.5), palette=OII_TIER3_PALETTE)
        t3.add_gusset_bracket_rib(b, center=(sx * 15.28, -9.28, 3.35), length=0.62, height=0.56, rot=(0.0, 0.0, math.pi if sx > 0 else 0.0), palette=OII_TIER3_PALETTE)
        t3.add_gusset_bracket_rib(b, center=(sx * 15.28, +9.28, 7.35), length=0.62, height=0.56, rot=(0.0, 0.0, math.pi if sx > 0 else 0.0), palette=OII_TIER3_PALETTE)
        t3.add_fresnel_strobe_beacon(b, center=(sx * 4.45, -6.25, 1.12), radius=0.11, height=0.26, emitter_mat="emi_amber", palette=OII_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(b, center=(-8.5, +11.60, 5.48), width=0.52, height=0.36, palette=OII_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(-8.5, +11.60, 9.48), width=0.40, height=0.30, depth=0.12, palette=OII_TIER3_PALETTE)
    t3.add_angled_louver_vent_grille(b, center=(-2.0, +5.82, 8.48), width=2.20, height=0.42, depth=0.07, rot=(0.0, 0.0, math.pi), palette=OII_TIER3_PALETTE)

    # Vaulted solid cavern roof cap (omitted when cutaway_roof=True!)
    if not cutaway_roof:
        b.box((0.0, 0.0, H - 0.18), (W, D, 0.36), "oii_concrete_wall", bucket="monolith")


# ---------------------------------------------------------------------------
# 16. `oii_cargo_loading_bay_24m` (24 × 16 × 8.0 m — Connected Interior Cargo Loading Dock!)
#     Walkable 2-story Freight Hangar wired directly via FLUSH blast doors & 2F glass overlooks
#     to Customs Check-In, Manifest Control Office, Crew Lounge & Freight Elevator!
# ---------------------------------------------------------------------------
def build_oii_cargo_loading_bay_24m(b: IndustrialInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    W, D, H = 24.0, 16.0, 8.0
    b.add_floor_slab(W, D, z_top=0.0, thick=0.32, mat="oii_concrete_floor", walk_mat=None)
    # Wide central freight concourse safety stripes & recessed tie-down grate lanes!
    b.box((0.0, -7.60, 0.012), (10.4, 0.56, 0.022), "oii_hazard_yellow", bucket="fine")
    b.add_grate_trench_strip((0.0, 0.0, 0.0), 2.40, 14.4, axis="Y", grate_mat="oii_grate_catwalk", curb_mat="oii_steel_girder", emi_mat="oii_emi_amber")
    b.add_grate_trench_strip((0.0, 0.0, 0.0), 2.20, 22.8, axis="X", grate_mat="oii_grate_catwalk", curb_mat="oii_steel_girder", emi_mat="oii_emi_cyan")

    # 1. Perimeter 8 m-Tall Walls with 100% FLUSH Blast Doorways & 2F Office Glass Overlooks!
    # South (-Y, Y=-8): Massive 10.0×4.6 m open Freight Bay Mouth onto Cargo Apron!
    b.add_wall_with_openings(
        (0.0, -8.0 + WALL_T * 0.5, 0.0), W, H, facing="-Y",
        openings=[{"pos": 0.0, "w": 10.0, "z0": 0.0, "z1": 4.6, "kind": "door"}],
        wall_mat="oii_concrete_wall", upper_mat="oii_rusted_cladding", frame_mat="oii_steel_girder",
        trim_mat="oii_hazard_yellow", emi_mat="oii_emi_amber",
    )
    # North (+Y, Y=+8): Flush Freight Elevator Portals at 1F (Z=0) & 2F (Z=+4 m)!
    for zl in (0.0, FLOOR_H):
        b.add_wall_with_openings(
            (0.0, +8.0 - WALL_T * 0.5, zl), W, FLOOR_H, facing="+Y",
            openings=[{"pos": 0.0, "w": 2.4, "z0": 0.0, "z1": 2.8, "kind": "door"}],
            wall_mat="oii_concrete_wall", upper_mat="oii_lab_panel", frame_mat="oii_steel_girder",
            trim_mat="oii_hazard_yellow", emi_mat="oii_emi_cyan",
        )
    # West (-X) & East (+X): 1F Flush Blast Doors to Customs/Dispatch + 2F Flush Doors FLANKED BY CLEAR GLASS OVERLOOK WINDOWS!
    for sx, fac in ((-1.0, "-X"), (+1.0, "+X")):
        b.add_wall_with_openings(
            (sx * (12.0 - WALL_T * 0.5), 0.0, 0.0), D, FLOOR_H, facing=fac,
            openings=[
                {"pos": -4.6, "w": 3.4, "z0": 1.05, "z1": 2.95, "kind": "window", "mullions": 2},
                {"pos":  0.0, "w": DOOR_W, "z0": 0.0, "z1": DOOR_H, "kind": "door"},
                {"pos": +4.6, "w": 3.4, "z0": 1.05, "z1": 2.95, "kind": "window", "mullions": 2},
            ],
            wall_mat="oii_concrete_wall", upper_mat="oii_lab_panel", frame_mat="oii_steel_girder",
            trim_mat="oii_hazard_yellow", emi_mat="oii_emi_cyan",
        )
        b.add_wall_with_openings(
            (sx * (12.0 - WALL_T * 0.5), 0.0, FLOOR_H), D, FLOOR_H, facing=fac,
            openings=[
                {"pos": -4.6, "w": 3.8, "z0": 0.95, "z1": 3.25, "kind": "window", "mullions": 2},
                {"pos":  0.0, "w": DOOR_W, "z0": 0.0, "z1": DOOR_H, "kind": "door"},
                {"pos": +4.6, "w": 3.8, "z0": 0.95, "z1": 3.25, "kind": "window", "mullions": 2},
            ],
            wall_mat="oii_concrete_wall", upper_mat="oii_lab_panel", frame_mat="oii_steel_girder",
            trim_mat="oii_hazard_yellow", emi_mat="oii_emi_amber",
        )

    # Flush signage headers directly above ALL 3 interior flush blast doors (`CUSTOMS`, `DISPATCH`, `FREIGHT LIFT`)!
    b.add_atlas_screen((-11.58, 0.0, 3.34), 2.4, 0.44, facing="+X", atlas_mat="mk_signage_plate", bezel_mat="oii_steel_girder", sign_key="restricted_access")
    b.add_atlas_screen((+11.58, 0.0, 3.34), 2.4, 0.44, facing="-X", atlas_mat="mk_signage_plate", bezel_mat="oii_steel_girder", sign_key="sector_07_transit")
    b.add_atlas_screen((0.0, +7.58, 3.34), 2.4, 0.44, facing="-Y", atlas_mat="mk_signage_plate", bezel_mat="oii_steel_girder", sign_key="hangar_bay_01")
    b.add_atlas_screen((0.0, +7.58, 7.34), 2.4, 0.44, facing="-Y", atlas_mat="mk_signage_plate", bezel_mat="oii_steel_girder", sign_key="sector_07_transit")

    # 2. Staged ISO Shipping Containers, Powered Conveyor Line & Cargo Pallets (leaving wide clear aisles!)
    def _bay_iso_pod(cx: float, cy: float, cz: float, mat_body: str, rot_z: float = 0.0) -> None:
        b.push_xform(Matrix.Translation(Vector((cx, cy, cz))) @ Matrix.Rotation(math.radians(rot_z), 4, "Z"))
        b.chamfer_box((0.0, 0.0, 1.32), (4.8, 2.35, 2.52), cut=0.10, mat=mat_body, bucket="struct")
        for rx in (-2.25, -1.12, 0.0, +1.12, +2.25):
            b.box((rx, 0.0, 1.32), (0.16, 2.44, 2.58), "oii_steel_girder", bucket="mech")
        b.box((0.0, -1.20, 0.24), (4.5, 0.06, 0.16), "oii_hazard_yellow", bucket="fine")
        b.pop_xform()

    # NW & SW Staged Container Bays (clear of Y=-2..+2 West Customs door aisle!)
    _bay_iso_pod(-6.6, +4.4, 0.0, "oii_rusted_cladding", rot_z=0.0)
    _bay_iso_pod(-6.6, -4.6, 0.0, "oii_steel_girder", rot_z=0.0)
    # NE Staged Container Bay & SE Pallet / Loader Zone (clear of Y=-2..+2 East Dispatch door & NE stair!)
    _bay_iso_pod(+6.2, +4.4, 0.0, "oii_hazard_yellow", rot_z=0.0)
    b.include_part(mkf.build_mkf_strapped_cargo_cluster, loc=(+5.6, -4.8, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=0.95)
    b.include_part(mkh.build_mkh_ordnance_loader_pallet, loc=(+7.8, -5.0, 0.0), rot_deg=(0.0, 0.0, -90.0), scale=0.90)
    # Powered Roller Cargo Inspection Conveyor running along West Customs Check-In wall!
    b.chamfer_box((-9.8, +3.6, 0.44), (1.35, 3.8, 0.88), cut=0.04, mat="oii_steel_girder", bucket="struct")
    for ri in range(5):
        b.cylinder((-9.8, +2.0 + ri * 0.78, 0.90), 0.075, 1.22, "mk_chrome", segs=10, rot=(0.0, math.pi * 0.5, 0.0), bucket="smooth")
    # Manifest Check-In Kiosk Console facing central freight aisle at (-4.2, +6.3)
    b.include_part(mk.build_mk_int_tactical_console, loc=(-3.6, +6.4, 0.0), rot_deg=(0.0, 0.0, 180.0), scale=0.86)
    b.include_part(mk.build_mk_int_tactical_console, loc=(+3.6, +6.4, 0.0), rot_deg=(0.0, 0.0, 180.0), scale=0.86)

    # 3. 2F GRATED OVERHEAD CRANE CATWALK GALLERY (Z = +4.0 m) + CANTILEVERED GLASS DISPATCH BOOTH + STAIR!
    cw = 2.20
    # North 2F Catwalk (Y in [+5.48, +7.68], full width X in [-11.68, +11.68])
    b.box((0.0, +6.58, 4.0 - 0.12), (23.36, cw, 0.24), "oii_grate_catwalk", bucket="plate")
    b.chamfer_box((0.0, +5.48, 4.0 - 0.14), (19.0, 0.16, 0.28), cut=0.02, mat="oii_hazard_yellow", bucket="struct")
    # West 2F Catwalk (X in [-11.68, -9.48], Y in [-7.68, +5.48])
    b.box((-10.58, -1.10, 4.0 - 0.12), (cw, 13.16, 0.24), "oii_grate_catwalk", bucket="plate")
    # East 2F Catwalk (X in [+9.48, +11.68], Y in [-1.40, +5.48] — leaves full headroom over SE staircase!)
    b.box((+10.58, +2.04, 4.0 - 0.12), (cw, 6.88, 0.24), "oii_grate_catwalk", bucket="plate")
    # Safety yellow guardrails along ALL 2F crane catwalks
    b.add_railing_run((-9.48, +5.48, 4.0), (+9.48, +5.48, 4.0), rail_mat="oii_hazard_yellow", post_mat="oii_steel_girder")
    b.add_railing_run((-9.48, -7.45, 4.0), (-9.48, +5.48, 4.0), rail_mat="oii_hazard_yellow", post_mat="oii_steel_girder")
    b.add_railing_run((+9.48, -1.40, 4.0), (+9.48, +5.48, 4.0), rail_mat="oii_hazard_yellow", post_mat="oii_steel_girder")

    # Walkable Internal Industrial Steel Stair climbing NORTH along East wall (+10.58, -6.40, 0.0 -> -1.40, +4.0)!
    b.add_walkable_stair_flight(
        (+10.58, -6.40), 0.0, 4.0, 5.00, 1.75, rot_z_deg=0.0,
        tread_mat="oii_grate_catwalk", stringer_mat="oii_steel_girder", rail_mat="oii_hazard_yellow", emi_mat="oii_emi_amber",
        rail_left=True, rail_right=False, n_steps=16,
    )

    # 2F Cantilevered Open-Mullion Cargo-Master Overlook Pod perched on North-West catwalk (ZERO glass!)
    b.chamfer_box((-5.5, +5.2, 4.0 - 0.12), (4.6, 2.6, 0.24), cut=0.04, mat="oii_steel_girder", bucket="struct")
    b.box((-5.5, +3.96, 4.46), (4.5, 0.20, 0.92), "oii_concrete_wall", bucket="monolith")
    # Canted open steel mullions + visor baffle replacing translucent oii_glass_armored
    for mx_p in (-7.4, -5.5, -3.6):
        b.chamfer_box((mx_p, +3.92, 5.88), (0.14, 0.20, 1.94), cut=0.02, mat="oii_steel_girder", bucket="mech", rot=(math.radians(-7.0), 0.0, 0.0))
    b.chamfer_box((-5.5, +3.86, 6.72), (4.3, 0.18, 0.10), cut=0.02, mat="oii_hazard_yellow", bucket="mech", rot=(math.radians(-7.0), 0.0, 0.0))
    b.chamfer_box((-5.5, +5.2, 6.95), (4.8, 2.8, 0.26), cut=0.04, mat="oii_steel_girder", bucket="struct")
    b.include_part(mk.build_mk_int_tactical_console, loc=(-5.5, +4.75, 4.0), rot_deg=(0.0, 0.0, 180.0), scale=0.80)

    # 4. MASSIVE OVERHEAD YELLOW INTERIOR CARGO BRIDGE CRANE + SUSPENDED ISO CONTAINER (Z = 6.5..7.5 m)!
    for gy in (-2.4, +0.4):
        b.chamfer_box((0.0, gy, 6.95), (23.2, 0.48, 0.62), cut=0.05, mat="oii_hazard_yellow", bucket="struct")
    b.chamfer_box((0.0, -1.0, 6.85), (3.4, 3.2, 0.55), cut=0.06, mat="oii_steel_girder", bucket="struct")
    # Suspended spreader beam & lifted amber freight container high above floor (`Z = 3.8..5.6 m` -> 3.8 m clear headroom!)
    for sx in (-1.4, +1.4):
        for sy in (-1.75, -0.25):
            b.cylinder((sx, sy, 5.95), 0.055, 1.55, "mk_chrome", segs=8, bucket="smooth")
    b.chamfer_box((0.0, -1.0, 5.20), (4.2, 2.0, 0.26), cut=0.04, mat="oii_hazard_yellow", bucket="mech")
    b.chamfer_box((0.0, -1.0, 4.42), (3.8, 1.75, 1.32), cut=0.08, mat="oii_rusted_cladding", bucket="struct")

    # Wave 6D Tier-3 Cargo Loading Bay Tie-Downs, Valves, Cladding & Catwalk Gussets (zero glass!)
    for sx in (-1.0, 1.0):
        t3.add_tie_down_d_ring_recess(b, center=(sx * 2.25, -4.25, 0.0), size=0.26, depth=0.042, palette=OII_TIER3_PALETTE)
        t3.add_tie_down_d_ring_recess(b, center=(sx * 2.25, +3.45, 0.0), size=0.26, depth=0.042, palette=OII_TIER3_PALETTE)
        t3.add_gusset_bracket_rib(b, center=(sx * 9.48, +5.48, 3.38), length=0.52, height=0.46, rot=(0.0, 0.0, math.pi if sx > 0 else 0.0), palette=OII_TIER3_PALETTE)
        t3.add_fresnel_strobe_beacon(b, center=(sx * 5.65, -7.56, 4.65), radius=0.10, height=0.24, rot=(math.pi, 0.0, 0.0), emitter_mat="emi_amber", palette=OII_TIER3_PALETTE)
    t3.add_corrugated_ribbed_sheet_panel(b, center=(-6.6, +3.20, 1.35), width=2.80, height=1.60, depth=0.055, ribs=11, palette=OII_TIER3_PALETTE)
    t3.add_flanged_pipe_elbow_manifold(b, center=(+11.45, +5.25, 2.35), pipe_r=0.075, bend_r=0.22, rot=(0.0, 0.0, math.pi), palette=OII_TIER3_PALETTE)
    t3.add_rotary_handwheel_valve(b, center=(+11.45, +5.25, 1.50), radius=0.17, stem_h=0.15, rot=(0.0, -math.pi * 0.5, 0.0), palette=OII_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(b, center=(-5.5, +7.62, 5.48), width=0.48, height=0.32, palette=OII_TIER3_PALETTE)
    t3.add_cable_gland_junction_box(b, center=(+5.5, +7.62, 5.50), width=0.38, height=0.28, depth=0.11, palette=OII_TIER3_PALETTE)

    b.add_ceiling_deck(W, D, z_top=H, cutaway_roof=cutaway_roof, roof_mat="oii_concrete_wall", rib_mat="oii_steel_girder", emi_mat="oii_emi_cool")


# ---------------------------------------------------------------------------
# 17. `oii_heavy_mine_elevator_cage_6m` (6 × 6 × 4.0 m — Stackable Industrial Mine/Foundry Lift!)
# ---------------------------------------------------------------------------
def build_oii_heavy_mine_elevator_cage_6m(b: IndustrialInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    # Flush -Y heavy landing threshold apron ONLY (leaving central 4.4×4.4 m vertical hoistway OPEN!)
    b.box((0.0, -2.65, -0.14), (6.0, 0.70, 0.28), "oii_concrete_floor", bucket="monolith")
    b.box((0.0, -2.36, 0.010), (3.4, 0.16, 0.020), "oii_hazard_yellow", bucket="fine")
    # Structural perimeter shaft collar beams at bottom & top
    for z_ring in (-0.14, FLOOR_H - 0.14):
        b.box((0.0, +2.84, z_ring), (6.0, 0.32, 0.28), "oii_steel_girder", bucket="struct")
        for sx in (-1.0, 1.0):
            b.box((sx * 2.84, 0.0, z_ring), (0.32, 6.0, 0.28), "oii_steel_girder", bucket="struct")

    # Front (-Y) heavy industrial hoist landing wall with wide 3.2×3.0 m open cage portal!
    b.add_wall_with_openings(
        (0.0, -3.0 + WALL_T * 0.5, 0.0), 6.0, FLOOR_H, facing="-Y",
        openings=[{"pos": 0.0, "w": 3.20, "z0": 0.0, "z1": 3.00, "kind": "door"}],
        wall_mat="oii_concrete_wall", upper_mat="oii_rusted_cladding", frame_mat="oii_steel_girder",
        trim_mat="oii_hazard_yellow", emi_mat="oii_emi_amber",
    )
    # Retracted heavy yellow sliding safety mesh gates + flashing amber hoist warning strobes + call panel!
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 1.78, -2.62, 1.50), (0.32, 0.14, 2.95), cut=0.03, mat="oii_hazard_yellow", bucket="struct")
        b.cylinder((sx * 1.92, -3.06, 2.75), 0.10, 0.24, "oii_emi_amber", segs=12, bucket="raw")
    b.chamfer_box((0.0, -2.96, 3.42), (3.55, 0.16, 0.52), cut=0.03, mat="oii_steel_girder", bucket="struct")
    b.add_atlas_screen((0.0, -3.04, 3.42), 2.65, 0.40, facing="-Y", atlas_mat="mk_signage_plate", bezel_mat="oii_steel_girder", sign_key="deep_core_bore")
    # Industrial call-button control box on right (+X) jamb
    b.chamfer_box((+2.15, -2.96, 1.40), (0.42, 0.14, 0.72), cut=0.02, mat="oii_hazard_yellow", bucket="mech")
    b.add_atlas_screen((+2.15, -3.04, 1.40), 0.30, 0.52, facing="-Y", tile=(2, 2), atlas_mat="mk_ui_screen", bezel_mat="oii_steel_girder")

    # Side & Rear armored concrete-and-steel hoist shaft enclosure
    b.add_wall_with_openings((0.0, +3.0 - WALL_T * 0.5, 0.0), 6.0, FLOOR_H, facing="+Y", openings=[],
                             wall_mat="oii_concrete_wall", upper_mat="oii_rusted_cladding", frame_mat="oii_steel_girder", trim_mat="oii_hazard_yellow")
    b.add_wall_with_openings((-3.0 + WALL_T * 0.5, 0.0, 0.0), 6.0, FLOOR_H, facing="-X", openings=[],
                             wall_mat="oii_concrete_wall", upper_mat="oii_rusted_cladding", frame_mat="oii_steel_girder", trim_mat="oii_hazard_yellow")
    b.add_wall_with_openings((+3.0 - WALL_T * 0.5, 0.0, 0.0), 6.0, FLOOR_H, facing="+X", openings=[],
                             wall_mat="oii_concrete_wall", upper_mat="oii_rusted_cladding", frame_mat="oii_steel_girder", trim_mat="oii_hazard_yellow")

    # Heavy corner lattice hoist guides, twin vertical wire hoist cables, counterweights & caged shaft lamps!
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.chamfer_box((sx * 2.28, sy * 2.20, FLOOR_H * 0.5), (0.28, 0.28, FLOOR_H), cut=0.03, mat="oii_hazard_yellow", bucket="struct")
        b.chamfer_box((sx * 2.45, +0.20, FLOOR_H * 0.5), (0.22, 0.36, FLOOR_H), cut=0.02, mat="oii_steel_girder", bucket="struct")
        b.cylinder((sx * 2.15, +0.55, FLOOR_H * 0.5), 0.055, FLOOR_H, "mk_chrome", segs=10, bucket="smooth")
        b.cylinder((sx * 2.15, -0.55, FLOOR_H * 0.5), 0.042, FLOOR_H, "oii_hazard_black", segs=10, bucket="smooth")
        b.box((sx * 2.05, -2.02, FLOOR_H * 0.5), (0.06, 0.06, FLOOR_H - 0.24), "oii_emi_amber", bucket="raw")
        # Wave 6D Tier-3 Heavy Mine Cage Hoist Mechanical & Safety Detailing (100% clear of 4.2m hoistway!)
        t3.add_telescoping_hydraulic_piston(b, p0=(sx * 2.52, -1.25, 0.25), p1=(sx * 2.52, -1.25, 1.95), barrel_r=0.062, extend_frac=0.45, palette=OII_TIER3_PALETTE)
        t3.add_corrugated_ribbed_sheet_panel(b, center=(sx * 2.63, +1.15, 2.00), width=1.65, height=2.20, depth=0.05, ribs=8, rot=(0.0, 0.0, -sx * math.pi * 0.5), palette=OII_TIER3_PALETTE)
        t3.add_gusset_bracket_rib(b, center=(sx * 2.54, +0.20, 3.52), length=0.34, height=0.34, rot=(0.0, 0.0, math.pi if sx > 0 else 0.0), palette=OII_TIER3_PALETTE)
        t3.add_cable_gland_junction_box(b, center=(sx * 2.62, -1.25, 2.75), width=0.32, height=0.24, depth=0.09, rot=(0.0, 0.0, -sx * math.pi * 0.5), palette=OII_TIER3_PALETTE)
        t3.add_recessed_hex_bolt_plate(b, center=(sx * 2.62, +0.20, 0.85), width=0.36, height=0.30, rot=(math.pi * 0.5, 0.0, -sx * math.pi * 0.5), palette=OII_TIER3_PALETTE)
        t3.add_fresnel_strobe_beacon(b, center=(sx * 2.15, -3.02, 3.25), radius=0.095, height=0.22, emitter_mat="emi_amber", palette=OII_TIER3_PALETTE)
    # Heavy cast-iron counterweight slab riding along rear (+Y) rails
    b.chamfer_box((0.0, +2.38, 2.0), (2.4, 0.32, 1.6), cut=0.04, mat="oii_rusted_cladding", bucket="struct")
    t3.add_sliding_door_track_and_seal(b, center=(0.0, -2.72, 3.08), length=3.65, track_w=0.16, track_h=0.08, is_overhead=True, palette=OII_TIER3_PALETTE)
    t3.add_keypad_access_terminal(b, center=(-2.15, -3.00, 1.40), width=0.22, height=0.32, depth=0.05, palette=OII_TIER3_PALETTE)
    t3.add_industrial_toggle_breaker_panel(b, center=(-2.15, -3.00, 2.18), width=0.42, height=0.28, palette=OII_TIER3_PALETTE)
    t3.add_flanged_pipe_elbow_manifold(b, center=(-2.48, +2.48, 2.85), pipe_r=0.072, bend_r=0.20, palette=OII_TIER3_PALETTE)
    t3.add_rotary_handwheel_valve(b, center=(+2.48, +2.48, 1.48), radius=0.16, stem_h=0.14, rot=(math.pi * 0.5, 0.0, 0.0), palette=OII_TIER3_PALETTE)


# ---------------------------------------------------------------------------
# 18. `oii_heavy_mine_elevator_riser_6m` (6 × 6 × 4.0 m — Closed Express Mine Shaft Riser!)
# ---------------------------------------------------------------------------
def build_oii_heavy_mine_elevator_riser_6m(b: IndustrialInteriorBuilder, *, cutaway_roof: bool = False) -> None:
    for z_ring in (-0.14, FLOOR_H - 0.14):
        for sy in (-1.0, 1.0):
            b.box((0.0, sy * 2.84, z_ring), (6.0, 0.32, 0.28), "oii_steel_girder", bucket="struct")
        for sx in (-1.0, 1.0):
            b.box((sx * 2.84, 0.0, z_ring), (0.32, 6.0, 0.28), "oii_steel_girder", bucket="struct")
    for orig, fac in (
        ((0.0, -3.0 + WALL_T * 0.5, 0.0), "-Y"),
        ((0.0, +3.0 - WALL_T * 0.5, 0.0), "+Y"),
        ((-3.0 + WALL_T * 0.5, 0.0, 0.0), "-X"),
        ((+3.0 - WALL_T * 0.5, 0.0, 0.0), "+X"),
    ):
        b.add_wall_with_openings(orig, 6.0, FLOOR_H, facing=fac, openings=[],
                                 wall_mat="oii_rock_tunnel", upper_mat="oii_rusted_cladding", frame_mat="oii_steel_girder", trim_mat="oii_hazard_yellow")
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.chamfer_box((sx * 2.28, sy * 2.20, FLOOR_H * 0.5), (0.28, 0.28, FLOOR_H), cut=0.03, mat="oii_hazard_yellow", bucket="struct")
        b.cylinder((sx * 2.15, +0.55, FLOOR_H * 0.5), 0.055, FLOOR_H, "mk_chrome", segs=10, bucket="smooth")
        b.box((sx * 2.05, -2.02, FLOOR_H * 0.5), (0.06, 0.06, FLOOR_H - 0.16), "oii_emi_amber", bucket="raw")
        # Wave 6D Tier-3 Deep Mine Shaft Riser Lining, Hydraulic Guide & Dewatering Detailing (100% open core!)
        t3.add_corrugated_ribbed_sheet_panel(b, center=(sx * 2.63, 0.0, 2.00), width=2.80, height=2.60, depth=0.055, ribs=12, rot=(0.0, 0.0, -sx * math.pi * 0.5), palette=OII_TIER3_PALETTE)
        t3.add_telescoping_hydraulic_piston(b, p0=(sx * 2.52, -1.15, 0.30), p1=(sx * 2.52, -1.15, 2.05), barrel_r=0.062, extend_frac=0.45, palette=OII_TIER3_PALETTE)
        t3.add_braided_hose_loom(b, p0=(sx * 2.54, +1.15, 0.45), p1=(sx * 2.42, +1.45, 1.45), p2=(sx * 2.42, +1.45, 2.55), p3=(sx * 2.54, +1.15, 3.55), radius=0.024, strands=2, palette=OII_TIER3_PALETTE)
        t3.add_gusset_bracket_rib(b, center=(sx * 2.52, 0.0, 3.52), length=0.34, height=0.34, rot=(0.0, 0.0, math.pi if sx > 0 else 0.0), palette=OII_TIER3_PALETTE)
        t3.add_recessed_hex_bolt_plate(b, center=(sx * 2.62, -1.15, 2.95), width=0.36, height=0.30, rot=(math.pi * 0.5, 0.0, -sx * math.pi * 0.5), palette=OII_TIER3_PALETTE)
        t3.add_cable_gland_junction_box(b, center=(sx * 2.62, +1.15, 2.00), width=0.32, height=0.24, depth=0.09, rot=(0.0, 0.0, -sx * math.pi * 0.5), palette=OII_TIER3_PALETTE)
        t3.add_rivet_seam_strip(b, p0=(sx * 2.64, -1.75, 0.25), p1=(sx * 2.64, -1.75, 3.75), width=0.055, pitch=0.14, up=(-sx, 0.0, 0.0), palette=OII_TIER3_PALETTE)
    for sy in (-1.0, 1.0):
        t3.add_corrugated_ribbed_sheet_panel(b, center=(0.0, sy * 2.63, 2.00), width=2.80, height=2.60, depth=0.055, ribs=12, rot=(0.0, 0.0, 0.0 if sy > 0 else math.pi), palette=OII_TIER3_PALETTE)
        t3.add_angled_louver_vent_grille(b, center=(0.0, sy * 2.62, 3.35), width=1.40, height=0.36, depth=0.06, rot=(0.0, 0.0, 0.0 if sy > 0 else math.pi), palette=OII_TIER3_PALETTE)
    t3.add_flanged_pipe_elbow_manifold(b, center=(-2.48, +2.48, 2.45), pipe_r=0.075, bend_r=0.20, palette=OII_TIER3_PALETTE)
    t3.add_rotary_handwheel_valve(b, center=(+2.48, +2.48, 1.55), radius=0.17, stem_h=0.15, rot=(math.pi * 0.5, 0.0, 0.0), palette=OII_TIER3_PALETTE)


# ===========================================================================
# 14-Part Industrial Interior Catalog
# ===========================================================================
OII_CATALOG: list[dict[str, Any]] = [
    {
        "id": "oii_ore_control_gallery_12m",
        "category": "command",
        "footprint_m": [12.0, 8.0, 4.0],
        "builder": build_oii_ore_control_gallery_12m,
        "floor_z_levels": [0.0],
        "portals": [
            {"id": "north", "pos": [0.0, +4.0, 0.0], "normal": [0.0, +1.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
            {"id": "west",  "pos": [-6.0, 0.0, 0.0], "normal": [-1.0, 0.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
            {"id": "east",  "pos": [+6.0, 0.0, 0.0], "normal": [+1.0, 0.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
        ],
        "internal_walks": [[[-6.0, 0.0, 0.0], [0.0, +0.4, 0.0], [+6.0, 0.0, 0.0]], [[0.0, +0.4, 0.0], [0.0, +4.0, 0.0]]],
        "desc": "12x8x4m Elevated glass-walled Smelter/Drill Control Gallery with angled panoramic window & multi-screen telemetry consoles",
    },
    {
        "id": "oii_smelter_catwalk_hall_16m",
        "category": "engineering",
        "footprint_m": [16.0, 12.0, 8.0],
        "builder": build_oii_smelter_catwalk_hall_16m,
        "floor_z_levels": [0.0, 4.0],
        "portals": [
            {"id": "south_1f", "pos": [0.0, -6.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
            {"id": "north_1f", "pos": [0.0, +6.0, 0.0], "normal": [0.0, +1.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
            {"id": "south_2f", "pos": [0.0, -6.0, 4.0], "normal": [0.0, -1.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
            {"id": "north_2f", "pos": [0.0, +6.0, 4.0], "normal": [0.0, +1.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
        ],
        "stair_links": [{"from": [+6.72, -1.20, 0.0], "to": [+6.72, +3.73, 4.0], "width_m": 1.70}],
        "internal_walks": [
            [[0.0, -6.0, 0.0], [0.0, -4.4, 0.0], [0.0, 0.0, 0.0], [0.0, +6.0, 0.0]],
            [[0.0, -4.4, 0.0], [+6.72, -4.4, 0.0], [+6.72, -1.20, 0.0], [+6.72, +1.25, 2.0], [+6.72, +4.70, 4.0], [0.0, +4.70, 4.0], [0.0, +6.0, 4.0]],
            [[0.0, +4.70, 4.0], [0.0, 0.0, 4.0], [0.0, -4.70, 4.0], [0.0, -6.0, 4.0]],
        ],
        "desc": "16x12x8m Two-story Smelter Furnace & Catwalk Hall with twin glowing molten slag troughs, steel-grate catwalks, crane rails & exhaust stacks",
    },
    {
        "id": "oii_drill_bunker_subsurface_12m",
        "category": "engineering",
        "footprint_m": [12.0, 12.0, 4.0],
        "builder": build_oii_drill_bunker_subsurface_12m,
        "floor_z_levels": [0.0],
        "portals": [
            {"id": "south", "pos": [0.0, -6.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
            {"id": "east",  "pos": [+6.0, 0.0, 0.0], "normal": [+1.0, 0.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
        ],
        "internal_walks": [[[0.0, -6.0, 0.0], [0.0, -3.4, 0.0], [+3.6, -1.8, 0.0], [+6.0, 0.0, 0.0]], [[0.0, -3.4, 0.0], [-2.8, -0.5, 0.0]]],
        "desc": "12x12x4m Subsurface Drill-Head Control Bunker carved into rock/concrete with hydraulic vibration dampers, bore shaft & telemetry screens",
    },
    {
        "id": "oii_industrial_corridor_8m",
        "category": "corridor",
        "footprint_m": [8.0, 8.0, 4.0],
        "builder": build_oii_industrial_corridor_8m,
        "floor_z_levels": [0.0],
        "portals": [
            {"id": "south", "pos": [0.0, -4.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
            {"id": "north", "pos": [0.0, +4.0, 0.0], "normal": [0.0, +1.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
        ],
        "internal_walks": [[[0.0, -4.0, 0.0], [0.0, 0.0, 0.0], [0.0, +4.0, 0.0]]],
        "desc": "8x8x4m Industrial Corridor with yellow-black hazard striping, overhead pipe bundles, steel floor grates & caged work lamps",
    },
    {
        "id": "oii_industrial_junction_8m",
        "category": "corridor",
        "footprint_m": [8.0, 8.0, 4.0],
        "builder": build_oii_industrial_junction_8m,
        "floor_z_levels": [0.0],
        "portals": [
            {"id": "south", "pos": [0.0, -4.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
            {"id": "north", "pos": [0.0, +4.0, 0.0], "normal": [0.0, +1.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
            {"id": "east",  "pos": [+4.0, 0.0, 0.0], "normal": [+1.0, 0.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
        ],
        "internal_walks": [[[0.0, -4.0, 0.0], [0.0, 0.0, 0.0], [0.0, +4.0, 0.0]], [[0.0, 0.0, 0.0], [+4.0, 0.0, 0.0]]],
        "desc": "8x8x4m Heavy Industrial 3-way Corridor Junction with pressure valve manifold, switchgear & grated floor trenches",
    },
    {
        "id": "oii_industrial_stairwell_8m",
        "category": "vertical",
        "footprint_m": [8.0, 8.0, 8.0],
        "builder": build_oii_industrial_stairwell_8m,
        "floor_z_levels": [0.0, 4.0],
        "portals": [
            {"id": "south_1f", "pos": [0.0, -4.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
            {"id": "east_1f",  "pos": [+4.0, 0.0, 0.0], "normal": [+1.0, 0.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
            {"id": "south_2f", "pos": [0.0, -4.0, 4.0], "normal": [0.0, -1.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
            {"id": "east_2f",  "pos": [+4.0, 0.0, 4.0], "normal": [+1.0, 0.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
        ],
        "stair_links": [
            {"from": [-2.62, -1.60, 0.0], "to": [-2.62, +2.62, 2.0], "width_m": 2.0},
            {"from": [-1.62, +2.62, 2.0], "to": [+2.62, +2.62, 4.0], "width_m": 2.0},
        ],
        "internal_walks": [
            [[0.0, -4.0, 0.0], [0.0, -2.0, 0.0], [+4.0, 0.0, 0.0]],
            [[0.0, -2.0, 0.0], [-2.62, -1.60, 0.0], [-2.62, +2.62, 2.0], [+2.62, +2.62, 4.0], [+2.62, 0.0, 4.0], [+4.0, 0.0, 4.0]],
            [[+2.62, 0.0, 4.0], [+2.4, -2.4, 4.0], [0.0, -2.4, 4.0], [0.0, -4.0, 4.0]],
        ],
        "desc": "8x8x8m Two-story Steel-Grate Industrial Stairwell with yellow safety handrails connecting Ground <-> Upper Control Deck",
    },
    {
        "id": "oii_mine_shaft_elevator_lobby_10m",
        "category": "vertical",
        "footprint_m": [10.0, 10.0, 4.0],
        "builder": build_oii_mine_shaft_elevator_lobby_10m,
        "floor_z_levels": [0.0],
        "portals": [
            {"id": "south", "pos": [0.0, -5.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 3.2, "height_m": 3.0},
            {"id": "east",  "pos": [+5.0, 0.0, 0.0], "normal": [+1.0, 0.0, 0.0], "width_m": 3.2, "height_m": 3.0},
        ],
        "internal_walks": [[[0.0, -5.0, 0.0], [0.0, 0.0, 0.0], [+5.0, 0.0, 0.0]], [[0.0, 0.0, 0.0], [0.0, +2.8, 0.0]]],
        "desc": "10x10x4m Heavy Mine-Shaft Cage-Lift Staging Lobby with safety hoist gate, narrow-gauge rails & loaded ore carts",
    },
    {
        "id": "oii_workshop_and_fabrication_12m",
        "category": "engineering",
        "footprint_m": [12.0, 8.0, 4.0],
        "builder": build_oii_workshop_and_fabrication_12m,
        "floor_z_levels": [0.0],
        "portals": [{"id": "south", "pos": [0.0, -4.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H}],
        "internal_walks": [[[0.0, -4.0, 0.0], [0.0, -0.5, 0.0], [-2.0, +1.5, 0.0], [+2.6, +1.5, 0.0], [+2.6, -1.2, 0.0]]],
        "desc": "12x8x4m Heavy CNC & Welding Fabrication Workshop with overhead gantry hoist, welding arm, workbenches & spare drill bits",
    },
    {
        "id": "oii_power_substation_10m",
        "category": "engineering",
        "footprint_m": [10.0, 8.0, 4.0],
        "builder": build_oii_power_substation_10m,
        "floor_z_levels": [0.0],
        "portals": [{"id": "south", "pos": [0.0, -4.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H}],
        "internal_walks": [[[0.0, -4.0, 0.0], [0.0, -1.0, 0.0], [-2.4, -0.6, 0.0]], [[0.0, -1.0, 0.0], [+2.4, -0.6, 0.0]]],
        "desc": "10x8x4m High-Voltage Power Substation with twin transformer banks, overhead copper busbars, ceramic insulators & breaker panels",
    },
    {
        "id": "oii_miner_locker_and_decon_10m",
        "category": "portal",
        "footprint_m": [10.0, 8.0, 4.0],
        "builder": build_oii_miner_locker_and_decon_10m,
        "floor_z_levels": [0.0],
        "portals": [
            {"id": "south", "pos": [0.0, -4.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
            {"id": "north", "pos": [0.0, +4.0, 0.0], "normal": [0.0, +1.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
        ],
        "internal_walks": [[[0.0, -4.0, 0.0], [0.0, 0.0, 0.0], [0.0, +4.0, 0.0]]],
        "desc": "10x8x4m Pass-Through Miner Locker & Decontamination Bay with EVA suit lockers, decon shower arch, benches & boot grates",
    },
    {
        "id": "oii_ore_assay_lab_10m",
        "category": "science",
        "footprint_m": [10.0, 8.0, 4.0],
        "builder": build_oii_ore_assay_lab_10m,
        "floor_z_levels": [0.0],
        "portals": [{"id": "south", "pos": [0.0, -4.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H}],
        "internal_walks": [[[0.0, -4.0, 0.0], [0.0, -1.6, 0.0], [-2.4, -0.4, 0.0], [-2.4, +1.5, 0.0], [+2.4, +1.5, 0.0], [+2.4, -0.4, 0.0]]],
        "desc": "10x8x4m Geology & Ore Assay Lab with illuminated crystal sample cases, spectrometer console, microscope bench & specimen cylinders",
    },
    {
        "id": "oii_cargo_loading_dock_12m",
        "category": "portal",
        "footprint_m": [12.0, 10.0, 4.0],
        "builder": build_oii_cargo_loading_dock_12m,
        "floor_z_levels": [0.0],
        "portals": [
            {"id": "exterior_south", "pos": [0.0, -5.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 6.4, "height_m": 3.55, "exterior": True},
            {"id": "interior_north", "pos": [0.0, +5.0, 0.0], "normal": [0.0, +1.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
        ],
        "internal_walks": [[[0.0, -5.0, 0.0], [0.0, 0.0, 0.0], [0.0, +5.0, 0.0]]],
        "desc": "12x10x4m Open Cargo Loading Dock linking outdoor pad directly to interior roller conveyor line, strapped cargo racks & spine door",
    },
    {
        "id": "oii_subsurface_mine_tunnel_8m",
        "category": "tunnel",
        "footprint_m": [8.0, 8.0, 4.0],
        "builder": build_oii_subsurface_mine_tunnel_8m,
        "floor_z_levels": [0.0],
        "portals": [
            {"id": "south", "pos": [0.0, -4.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 3.4, "height_m": 3.0},
            {"id": "north", "pos": [0.0, +4.0, 0.0], "normal": [0.0, +1.0, 0.0], "width_m": 3.4, "height_m": 3.0},
        ],
        "internal_walks": [[[0.0, -4.0, 0.0], [0.0, 0.0, 0.0], [0.0, +4.0, 0.0]]],
        "desc": "8x8x4m Subsurface Rock-Cut Mine Tunnel braced by bolted steel horseshoe arch ribs, narrow-gauge rails & caged work lamps",
    },
    {
        "id": "oii_mine_tunnel_junction_8m",
        "category": "tunnel",
        "footprint_m": [8.0, 8.0, 4.0],
        "builder": build_oii_mine_tunnel_junction_8m,
        "floor_z_levels": [0.0],
        "portals": [
            {"id": "south", "pos": [0.0, -4.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 3.4, "height_m": 3.0},
            {"id": "north", "pos": [0.0, +4.0, 0.0], "normal": [0.0, +1.0, 0.0], "width_m": 3.4, "height_m": 3.0},
            {"id": "east",  "pos": [+4.0, 0.0, 0.0], "normal": [+1.0, 0.0, 0.0], "width_m": 3.4, "height_m": 3.0},
        ],
        "internal_walks": [[[0.0, -4.0, 0.0], [0.0, 0.0, 0.0], [0.0, +4.0, 0.0]], [[0.0, 0.0, 0.0], [+4.0, 0.0, 0.0]]],
        "desc": "8x8x4m 3-Way Subsurface Rock-Cut Mine Tunnel Junction with rail switch, steel header beams & refuge cabinet",
    },
    {
        "id": "oii_monumental_smelter_hall_36m",
        "category": "engineering",
        "footprint_m": [36.0, 24.0, 16.0],
        "builder": build_oii_monumental_smelter_hall_36m,
        "floor_z_levels": [0.0, 4.0, 8.0],
        "portals": [
            {"id": "south_haulage_1f", "pos": [0.0, -12.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 6.4, "height_m": 4.5, "exterior": True},
            {"id": "west_wing_1f",     "pos": [-18.0, 0.0, 0.0], "normal": [-1.0, 0.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
            {"id": "east_wing_1f",     "pos": [+18.0, 0.0, 0.0], "normal": [+1.0, 0.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
            {"id": "north_elev_1f",    "pos": [+6.0, +12.0, 0.0], "normal": [0.0, +1.0, 0.0], "width_m": 3.2, "height_m": 3.0},
            {"id": "north_elev_2f",    "pos": [+6.0, +12.0, 4.0], "normal": [0.0, +1.0, 0.0], "width_m": 3.2, "height_m": 3.0},
            {"id": "north_elev_3f",    "pos": [+6.0, +12.0, 8.0], "normal": [0.0, +1.0, 0.0], "width_m": 3.2, "height_m": 3.0},
        ],
        "stair_links": [
            {"from": [-16.48, -7.20, 0.0], "to": [-16.48, -1.60, 4.0], "width_m": 1.85},
            {"from": [+16.48, -7.20, 4.0], "to": [+16.48, -1.60, 8.0], "width_m": 1.85},
        ],
        "internal_walks": [
            [[0.0, -12.0, 0.0], [0.0, -8.8, 0.0], [-16.48, -8.8, 0.0], [-16.48, 0.0, 0.0], [-18.0, 0.0, 0.0]],
            [[0.0, -8.8, 0.0], [+16.48, -8.8, 0.0], [+16.48, 0.0, 0.0], [+18.0, 0.0, 0.0]],
            [[+16.48, 0.0, 0.0], [+16.48, +9.4, 0.0], [+6.0, +9.4, 0.0], [+6.0, +12.0, 0.0]],
            [[-16.48, -8.8, 0.0], [-16.48, -7.2, 0.0], [-16.48, -4.4, 2.0], [-16.48, -1.6, 4.0], [-16.48, +10.48, 4.0], [+6.0, +10.48, 4.0], [+6.0, +12.0, 4.0]],
            [[+6.0, +10.48, 4.0], [+16.48, +10.48, 4.0], [+16.48, -7.2, 4.0], [+16.48, -4.4, 6.0], [+16.48, -1.6, 8.0], [+16.48, +10.48, 8.0], [+6.0, +10.48, 8.0], [+6.0, +12.0, 8.0]],
            [[+6.0, +10.48, 8.0], [-2.0, +10.48, 8.0], [-2.0, +7.6, 8.0], [-16.48, +10.48, 8.0]],
        ],
        "desc": "36x24x16m Colossal 3-story Cavern-Scale Monumental Smelter Hall with twin 11.5m molten crucibles, overhead pouring ladle crane, blazing slag rivers, 2F/3F catwalks & Master Control Balcony",
    },
    {
        "id": "oii_cargo_loading_bay_24m",
        "category": "portal",
        "footprint_m": [24.0, 16.0, 8.0],
        "builder": build_oii_cargo_loading_bay_24m,
        "floor_z_levels": [0.0, 4.0],
        "portals": [
            {"id": "exterior_freight_south", "pos": [0.0, -8.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 10.0, "height_m": 4.6, "exterior": True},
            {"id": "west_customs_1f",        "pos": [-12.0, 0.0, 0.0], "normal": [-1.0, 0.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
            {"id": "east_dispatch_1f",       "pos": [+12.0, 0.0, 0.0], "normal": [+1.0, 0.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
            {"id": "north_elevator_1f",      "pos": [0.0, +8.0, 0.0], "normal": [0.0, +1.0, 0.0], "width_m": 2.4, "height_m": 2.8},
            {"id": "west_manifest_2f",       "pos": [-12.0, 0.0, 4.0], "normal": [-1.0, 0.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
            {"id": "east_crew_2f",           "pos": [+12.0, 0.0, 4.0], "normal": [+1.0, 0.0, 0.0], "width_m": DOOR_W, "height_m": DOOR_H},
            {"id": "north_elevator_2f",      "pos": [0.0, +8.0, 4.0], "normal": [0.0, +1.0, 0.0], "width_m": 2.4, "height_m": 2.8},
        ],
        "stair_links": [{"from": [+10.58, -6.40, 0.0], "to": [+10.58, -1.40, 4.0], "width_m": 1.75}],
        "internal_walks": [
            [[0.0, -8.0, 0.0], [0.0, 0.0, 0.0], [0.0, +8.0, 0.0]],
            [[-12.0, 0.0, 0.0], [0.0, 0.0, 0.0], [+12.0, 0.0, 0.0]],
            [[0.0, -6.4, 0.0], [+10.58, -6.4, 0.0], [+10.58, -3.9, 2.0], [+10.58, -1.4, 4.0], [+10.58, 0.0, 4.0], [+12.0, 0.0, 4.0]],
            [[+10.58, 0.0, 4.0], [+10.58, +6.58, 4.0], [0.0, +6.58, 4.0], [0.0, +8.0, 4.0]],
            [[0.0, +6.58, 4.0], [-10.58, +6.58, 4.0], [-10.58, 0.0, 4.0], [-12.0, 0.0, 4.0]],
        ],
        "desc": "24x16x8m Vast 2-story Cargo Port Loading Bay with ISO freight containers, overhead bridge crane, roller conveyor, 2F crane catwalks, glass dispatch booth & flush doors to Customs/Manifest",
    },
    {
        "id": "oii_heavy_mine_elevator_cage_6m",
        "category": "vertical",
        "footprint_m": [6.0, 6.0, 4.0],
        "builder": build_oii_heavy_mine_elevator_cage_6m,
        "floor_z_levels": [0.0],
        "portals": [
            {"id": "south", "pos": [0.0, -3.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 3.2, "height_m": 3.0},
        ],
        "internal_walks": [[[0.0, -3.0, 0.0], [0.0, 0.0, 0.0]]],
        "desc": "6x6x4m Stackable Heavy Industrial Mine & Foundry Cage Elevator Landing with safety-yellow sliding gates, wire hoist cables, counterweights & call station",
    },
    {
        "id": "oii_heavy_mine_elevator_riser_6m",
        "category": "vertical",
        "footprint_m": [6.0, 6.0, 4.0],
        "builder": build_oii_heavy_mine_elevator_riser_6m,
        "floor_z_levels": [],
        "portals": [],
        "internal_walks": [],
        "desc": "6x6x4m Stackable Closed Express Rock-Lined Deep Mine Elevator Shaft Riser with steel lattice hoist guides & cables",
    },
]
OII_BY_ID: dict[str, dict[str, Any]] = {spec["id"]: spec for spec in OII_CATALOG}


def build_oii_kit_cache(
    mats: dict[str, bpy.types.Material] | None = None,
    *,
    part_ids: list[str] | None = None,
    cutaway_roof: bool = False,
    theme: str = "foundry_refinery",
    export_dir: str | None = None,
    verbose: bool = True,
) -> tuple[dict[str, bpy.types.Mesh], dict[str, Any]]:
    theme_mats = mats if mats is not None else build_oii_materials(theme=theme)
    return oim.build_kit_cache_generic(
        kit_id="outpost_interior_industrial_kit",
        ue_folder=OII_UE_FOLDER,
        catalog=OII_CATALOG,
        builder_cls=IndustrialInteriorBuilder,
        theme_mats=theme_mats,
        part_ids=part_ids,
        cutaway_roof=cutaway_roof,
        export_dir=export_dir,
        verbose=verbose,
    )


def export_all_oii_kit(out_dir: str = OII_OUT_DIR) -> dict[str, Any]:
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    _cache, manifest = build_oii_kit_cache(export_dir=out_dir, verbose=True)
    return manifest


if __name__ == "__main__":
    export_all_oii_kit()
