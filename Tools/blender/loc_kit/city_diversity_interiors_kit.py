#!/usr/bin/env python3
"""SpaceGame City Architectural Diversity & Walkable Multi-Floor Interior Kit
(`city_diversity_interiors_kit.py`).

Builds and exports 12 cohesive, Nanite-tier, dual-scale scanned-PBR urban architecture
& true walkable multi-floor interior modules into
`SourceAssets/generated/loc_kit/city_diversity_interiors_kit/`:

  Group A — 6 Brand-New Diverse Urban Building Silhouettes (Breaking City Repetition!):
    1. `cdi_stepped_terrace_apartments_32m.glb`  — 32×26×42m Concord Civic Wealthy terraced tower w/ open ground lobby
    2. `cdi_cylindrical_atrium_tower_32m.glb`    — 32×32×56m Cylindrical pearl-titanium drum w/ spiral ribs & 2F rotunda
    3. `cdi_brutalist_concrete_tenement_32m.glb` — 32×22×34m Gritty working-class tenement w/ fire-escapes & 3 shop alcoves
    4. `cdi_diagrid_corporate_midrise_32m.glb`   — 32×28×48m X-braced dark gunmetal diagrid tower over 2F street colonnade
    5. `cdi_sawtooth_workshop_lofts_32m.glb`     — 32×24×20m North-light sawtooth glazed artisan lofts w/ open walk-in bays
    6. `cdi_civic_library_pavilion_32m.glb`      — 32×28×22m Cantilevered stone-and-glass cultural pavilion over grand steps

  Group B — 6 TRUE WALKABLE MULTI-FLOOR STREET-LEVEL INTERIORS (Open, Furnished & Navigable!):
    7.  `cdi_interior_city_cantina_bar_16m.glb`       — 16×16×8.4m 2-level sci-fi cantina bar w/ curved counter & VIP mezzanine
    8.  `cdi_interior_tech_market_shop_16m.glb`       — 16×14×5.2m Glazed avionics/gear boutique w/ display cases & stockroom
    9.  `cdi_interior_medbay_clinic_16m.glb`          — 16×16×5.2m White-and-cyan neighborhood clinic w/ 3 open med-bed bays
    10. `cdi_interior_apartment_lobby_stairs_16m.glb` — 16×14×12.4m 3-floor lobby, parcel lockers, glass lift & switchback stairs
    11. `cdi_interior_industrial_dive_diner_16m.glb`  — 16×14×5.2m Gritty pass-through diner (front street <-> rear back-alley!)
    12. `cdi_interior_transit_skybridge_hall_24m.glb` — 24×14×10.4m 2-level transit transfer hall (Z=0 -> Z=+6m skywalk portals!)

All 6 Permanent Manmade Design Laws (`Docs/MODULAR_GRAMMAR.md`) enforced 100%:
  - 100% world-aligned dual-scale CC0 scanned PBR (`SourceAssets/pbr_library/`) + panel seams (ZERO bare slabs!)
  - ZERO `dark_metal` (diamond-plate tread) bleed anywhere
  - Preserved exact 2K `scifi_signage_atlas.png` & `ui_screens_atlas.png` UVs (varied tiles, zero clipping!)
  - `WALL_T = 0.34 m >= 0.28 m` opaque shells (zero Lumen light leaks) + `-4.0 m` foundation skirts
  - Real open doorways (`>= 2.2 m wide × 2.8 m tall`) & walkable stairs (`>= 2.0 m wide`, rise/run compliant)
  - Direct cross-kitbashing with `micro_kit_living_civic`, `micro_kit_frontier`, `micro_kit_variants_wave2`, & `micro_kit`!

Usage (ALWAYS run on live AWS NVIDIA L4 GPU — NEVER local Mac Blender!):
    python3 Tools/cloud_gpu.py blender Tools/blender/loc_kit/city_diversity_interiors_kit.py \\
      --sync-out SourceAssets/generated/loc_kit/city_diversity_interiors_kit
"""

from __future__ import annotations

import json
import math
import os
import sys
import time
from typing import Any, Callable

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import micro_kit as mk  # noqa: E402
from loc_kit import micro_kit_frontier as mkf  # noqa: E402
from loc_kit import micro_kit_living_civic as mkl  # noqa: E402
from loc_kit import micro_kit_variants as mkv  # noqa: E402
from loc_kit import micro_kit_variants_wave2 as mkv2  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import tier3_detail_lib as t3  # noqa: E402
from loc_kit.geom import PROJECT, export_glb  # noqa: E402

CDI_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", "city_diversity_interiors_kit")
CDI_UE_FOLDER = "/Game/Art/Modular/CityDiversityInteriorsKit"

WALL_T = 0.34          # >= 0.28 m Lumen light-leak-proof architectural wall thickness
FOUNDATION_DEPTH = -4.0  # Terrain-embedding skirt below Z = 0.0 m

# ---------------------------------------------------------------------------
# Unified Bevel & SubD Buckets + Superset Distinct Material Slots
# ---------------------------------------------------------------------------
# (bevel_width_m, bevel_segments, sharp_angle_deg, subd_levels)
CDI_BUCKETS: dict[str, tuple[float, int, float, int]] = {
    **mkl.LIVING_CIVIC_BUCKETS,
    **mkf.FRONTIER_BUCKETS,
    "mega":     (0.14,  2, 26.0, 0),  # Foundation plinths, cantilevered shells, tower cores
    "monolith": (0.075, 2, 26.0, 0),  # Multi-storey walls, slabs, parapets, thick canopies
    "struct":   (0.036, 2, 26.0, 0),  # Colonnade columns, diagrid beams, mullions, stringers
}

CDI_EXTRA_SLOTS: list[str] = [
    # Concord Civic Wealthy & Cultural Materials
    "cdi_pearl_limestone",     # Warm luminous Concord pearl-limestone facade (`concrete_brutalist`)
    "cdi_ivory_trim",          # Crisp satin ivory architectural cornice, steps & coping (`adobe_plaster`)
    "cdi_pearl_titanium",      # Satin pearl-silver cylindrical aerospace cladding (`brushed_titanium`)
    "cdi_bronze_louver",       # Brushed architectural champagne-bronze fins & trim (`brushed_titanium`)
    "cdi_slate_titanium",      # Cool brushed slate-titanium mullions, ribs & canopies (`brushed_titanium`)
    "cdi_gunmetal_diagrid",    # Deep forged gunmetal diagrid exoskeleton & frames (`brushed_titanium`)
    "cdi_cedar_soffit",        # Warm architectural cedar/walnut timber soffits & paneling (`weathered_wood`)
    "cdi_terrazzo_light",      # Honed pale civic terrazzo / granite concourse deck (`sandstone_block`)
    "cdi_terrazzo_dark",       # Honed charcoal-emerald basalt lobby & bar floor (`concrete_brutalist`)
    # Working-Class, Brutalist & Industrial Materials
    "cdi_brutalist_concrete",  # Weathered cold board-formed brutalist tenement concrete (`concrete_brutalist`)
    "cdi_tenement_steel",      # Dark weathered painted structural iron / fire escapes (`painted_steel`)
    "cdi_corrugated_steel",    # Gritty dark blue-grey corrugated industrial cladding (`corrugated_rust`)
    "cdi_corrugated_rust",     # Oxidized iron-oxide weathered corrugated accents (`corrugated_rust`)
    "cdi_worn_concrete_floor", # Scuffed poured-concrete workshop & dive-diner floor (`concrete_brutalist`)
    "cdi_diner_dado_teal",     # Retro-gritty muted weathered diner painted steel (`painted_steel`)
    "cdi_brick_terracotta",    # Warm burnt-terracotta urban accent masonry (`sandstone_block`)
    # Interior Architectural Wall, Tile & Soft Finishes
    "cdi_cantina_plaster",     # Moody warm ochre-taupe cantina plaster walls (`interior_plaster`)
    "cdi_clinic_ceramic",      # Bright hygienic pearl-white clinical interior panels (`interior_plaster`)
    "cdi_clinic_floor",        # Pale cyan-grey satin clinical tile flooring (`interior_plaster`)
    "cdi_clinic_teal",         # Clean neighborhood medbay teal accent dado (`painted_steel`)
    "cdi_steel_grate",         # Cast-iron / fire-escape open industrial grating (`rusty_grate` ONLY on grates!)
    "cdi_dark_recess",         # Deep matte shadowed recess backing behind seams/louvers
    "cdi_planter_foliage",     # Lush manicured urban terrace greenery (`canvas_tarp` + moss)
    # Glass & Glazing
    "cdi_glass_clear",         # Crystal-clear shadow-transparent storefront & atrium glass
    "cdi_glass_sapphire",      # Curved sapphire-blue architectural commercial curtain glass
    "cdi_glass_emerald",       # Deep emerald-charcoal corporate diagrid curtain glass
    "cdi_glass_smoked",        # Warm smoked residential balcony & skylight glass
    "cdi_glass_tenement",      # Recessed weathered warm/cool inhabited tenement glass
    # Dedicated Interior & Exterior Practical Emissives
    "cdi_emi_warm",            # Warm 3000K architectural cove, chandelier & step nosing glow
    "cdi_emi_amber",           # Rich amber cantina / diner / industrial sodium accent glow
    "cdi_emi_cyan",            # Crisp transit / clinic / tech-boutique cyan LED accent
    "cdi_emi_emerald",         # Mint-emerald tech display / boutique accent
    "cdi_emi_magenta",         # Warm neon-rose cantina / dive-diner signage accent
]

# Deduplicated ordered union of ALL material slots across all 4 micro_kit libraries + CDI extras
_ALL_RAW_SLOTS: list[str] = (
    list(mk.MICRO_SLOTS)
    + list(mkl.EXTRA_LIVING_CIVIC_SLOTS)
    + list(mkf.EXTRA_FRONTIER_SLOTS)
    + list(mkv.EXTRA_VARIANT_SLOTS)
    + CDI_EXTRA_SLOTS
)
CDI_SLOTS: list[str] = list(dict.fromkeys(_ALL_RAW_SLOTS))
CDI_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(CDI_SLOTS)}

# Opaque Nanite-safe glass-slot detection tokens (matches tier3_qa_gate.RAW_GLASS_SLOT_TOKENS)
CDI_GLASS_TOKENS: tuple[str, ...] = (
    "_glass",
    "glass_clear",
    "glass_smoked",
    "glass_sapphire",
    "glass_emerald",
    "glass_tenement",
    "glass_conservatory",
    "glass_tinted",
    "glass_energy",
    "canopy_glass",
    "water_basin",
    "water_pool",
)

# Wave 5B Canonical Opaque Nanite-Safe Tier-3 Material Palette for City Diversity Interiors (ZERO glass!)
CDI_T3_PALETTE: dict[str, str] = {
    "hull": "cdi_pearl_titanium",
    "gunmetal": "cdi_gunmetal_diagrid",
    "frame": "cdi_slate_titanium",
    "dark": "cdi_dark_recess",
    "chrome": "mk_chrome",
    "brass": "cdi_bronze_louver",
    "copper": "cdi_bronze_louver",
    "rubber": "mk_upholstery",
    "fabric": "mk_upholstery",
    "wood": "cdi_cedar_soffit",
    "concrete": "cdi_brutalist_concrete",
    "grate": "cdi_steel_grate",
    "ceramic": "cdi_clinic_ceramic",
    "accent": "cdi_bronze_louver",
    "accent_red": "mk_accent_red",
    "accent_blue": "cdi_clinic_teal",
    "hazard": "mk_hazard_yellow",
    "emi_cyan": "cdi_emi_cyan",
    "emi_amber": "cdi_emi_amber",
    "emi_warm": "cdi_emi_warm",
    "emi_red": "mk_emissive_red",
    "emi_green": "cdi_emi_emerald",
    "ui_screen": "mk_ui_screen",
    "signage": "mk_signage_plate",
}


def make_cdi_t3_adapter(
    b: Any,
    palette_overrides: dict[str, str] | None = None,
) -> t3.Tier3Adapter:
    """Wraps any CityDiversityBuilder (W1/W2/W3) in a Tier3Adapter with 100% opaque CDI slots."""
    pal = dict(CDI_T3_PALETTE)
    if palette_overrides:
        pal.update(palette_overrides)
    return t3.Tier3Adapter(b, palette=pal)


def add_tier3_interior_shell_dress(
    b: Any,
    *,
    W: float,
    D: float,
    H: float,
    Z2: float | None = None,
    cutaway_roof: bool = False,
    palette_overrides: dict[str, str] | None = None,
    baseboard_mat: str = "cdi_gunmetal_diagrid",
    wainscot_mat: str = "cdi_bronze_louver",
    duct_mat: str = "cdi_slate_titanium",
    emi_key: str = "emi_warm",
    emi_slot: str = "cdi_emi_warm",
    front_door: tuple[float, float, float] | None = (0.0, 3.4, 3.2),
    rear_door: tuple[float, float, float] | None = None,
    column_bases: list[tuple[float, float, float]] | None = None,
    holo_emitters: list[tuple[float, float, float, float]] | None = None,
    industrial_beacons: bool = False,
    mfd_tile: str = "hull_diag",
) -> None:
    """Wave 5B Tier-3 AAA architectural richness pass for walkable city interior shells.

    Strictly attaches architectural detail ON walls (<= 0.14 m projection), ceilings (Z >= H - 0.90 m),
    and portal frames (outside clear doorway bounds) — NEVER shrinks walkable floor space, NEVER
    blocks doorways/stairs, NEVER moves floor Z=0, and maintains 0% outer footprint drift.
    """
    ad = make_cdi_t3_adapter(b, palette_overrides=palette_overrides)
    hw, hd = W * 0.5, D * 0.5
    in_x = hw - WALL_T - 0.01
    in_y = hd - WALL_T - 0.01

    # 1. Architectural Baseboards, Structural Dado Chair-Rails & Recessed Conduit Channels (East/West/North)
    for sx in (-1.0, 1.0):
        wx = sx * (in_x - 0.035)
        # Flush chamfered kick-baseboard (Z=0.0..0.18m, only 0.07m deep into room — zero nav shrinkage!)
        b.chamfer_box((wx, 0.0, 0.09), (0.07, D - WALL_T * 2.2, 0.18), cut=0.016, mat=baseboard_mat, bucket="mech")
        # Mid-height dado chair rail & recessed wall conduit trim strip (Z=1.22m & Z=2.78m)
        b.chamfer_box((wx, 0.0, 1.24), (0.065, D - WALL_T * 2.2, 0.085), cut=0.014, mat=wainscot_mat, bucket="mech")
        b.box((wx - sx * 0.036, 0.0, 1.24), (0.014, D - WALL_T * 2.6, 0.022), emi_slot, bucket="raw")
        b.chamfer_box((wx, 0.0, 2.86), (0.075, D - WALL_T * 2.2, 0.11), cut=0.016, mat=baseboard_mat, bucket="mech")

        # High-wall riveted architectural panel splice strips + bolted inspection plates (Z = 2.95..3.55 m)
        rot_wall = (0.0, 0.0, math.pi * 0.5 if sx < 0 else -math.pi * 0.5)
        up_in = (-sx, 0.0, 0.0)
        z_hi = min(H - 1.10, 3.25 if Z2 is None else 3.35)
        t3.add_rivet_seam_strip(
            ad,
            p0=(sx * (in_x - 0.01), -hd + 1.4, z_hi),
            p1=(sx * (in_x - 0.01), +hd - 1.4, z_hi),
            width=0.072, thick=0.012, pitch=0.38, rivet_r=0.006, up=up_in,
            strip_mat="frame", groove_mat="dark", rivet_mat="chrome",
        )
        # Overhead HVAC return louver grilles & cooling heatsink fins flush on upper side walls
        for ly in (-D * 0.24, +D * 0.24):
            t3.add_angled_louver_vent_grille(
                ad, center=(sx * (in_x - 0.04), ly, z_hi + 0.30),
                width=0.92, height=0.38, depth=0.068, blade_count=7, angle_deg=28.0,
                rot=rot_wall, frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark", bolt_mat="chrome",
            )
            t3.add_recessed_hex_bolt_plate(
                ad, center=(sx * (in_x - 0.015), ly, z_hi - 0.28),
                width=0.38, height=0.22, thick=0.016, cols=3, rows=2, bolt_r=0.008,
                rot=(0.0, sx * math.pi * 0.5, 0.0), plate_mat="frame", bolt_mat="chrome",
            )

    # Rear (+Y) wall baseboard & dado rail (cleanly split if rear_door exists!)
    if rear_door is None:
        b.chamfer_box((0.0, +in_y - 0.035, 0.09), (W - WALL_T * 2.2, 0.07, 0.18), cut=0.016, mat=baseboard_mat, bucket="mech")
        b.chamfer_box((0.0, +in_y - 0.035, 2.86), (W - WALL_T * 2.2, 0.075, 0.11), cut=0.016, mat=baseboard_mat, bucket="mech")
        t3.add_rivet_seam_strip(
            ad,
            p0=(-hw + 1.4, +in_y - 0.01, min(H - 1.15, 3.25)),
            p1=(+hw - 1.4, +in_y - 0.01, min(H - 1.15, 3.25)),
            width=0.072, thick=0.012, pitch=0.40, rivet_r=0.006, up=(0.0, -1.0, 0.0),
            strip_mat="frame", groove_mat="dark", rivet_mat="chrome",
        )
    else:
        rdx, rdw, rdh = rear_door
        # Overhead sliding door track strictly above rear portal header (zero doorway obstruction!)
        t3.add_sliding_door_track_and_seal(
            ad, center=(rdx, +in_y - 0.06, rdh + 0.09),
            length=min(rdw + 1.10, W - 2.0), track_w=0.14, track_h=0.085, is_overhead=True,
            track_mat="gunmetal", rail_mat="chrome", seal_mat="rubber", carriage_mat="frame",
        )
        # Security keypad mounted cleanly beside rear portal jamb
        kp_rx = rdx + rdw * 0.5 + 0.34
        if abs(kp_rx) < hw - 0.85:
            t3.add_keypad_access_terminal(
                ad, center=(kp_rx, +in_y - 0.03, 1.38),
                width=0.18, height=0.28, depth=0.052, rot=(0.0, 0.0, 0.0),
                housing_mat="gunmetal", recess_mat="dark", key_mat="ceramic", scan_mat=emi_key, status_mat="emi_green",
            )

    # 2. Front Entrance Portal Tier-3 Hardware (STRICTLY outside open doorway bounds!)
    if front_door is not None:
        fdx, fdw, fdh = front_door
        # Overhead sliding bulkhead rail track mounted strictly ABOVE clear portal height (z = fdh + 0.10)
        t3.add_sliding_door_track_and_seal(
            ad, center=(fdx, -in_y + 0.06, fdh + 0.10),
            length=min(fdw + 1.15, W - 2.0), track_w=0.15, track_h=0.088, is_overhead=True,
            track_mat="gunmetal", rail_mat="chrome", seal_mat="rubber", carriage_mat="frame",
        )
        # Eye-level access keypad & manual compression latch on solid piers flanking doorway (never inside opening!)
        kp_x = fdx + fdw * 0.5 + 0.34
        if abs(kp_x) < hw - 0.80:
            t3.add_keypad_access_terminal(
                ad, center=(kp_x, -in_y + 0.03, 1.38),
                width=0.18, height=0.28, depth=0.052, rot=(0.0, 0.0, math.pi),
                housing_mat="gunmetal", recess_mat="dark", key_mat="ceramic", scan_mat=emi_key, status_mat="emi_green",
            )
            t3.add_keypad_access_terminal(
                ad, center=(kp_x, -hd - 0.03, 1.38),
                width=0.18, height=0.28, depth=0.052, rot=(0.0, 0.0, 0.0),
                housing_mat="gunmetal", recess_mat="dark", key_mat="ceramic", scan_mat=emi_key, status_mat="emi_green",
            )
        lat_x = fdx - fdw * 0.5 - 0.34
        if abs(lat_x) < hw - 0.80:
            t3.add_compression_latch_handle(
                ad, center=(lat_x, -in_y + 0.025, 1.28),
                width=0.16, height=0.24, depth=0.042, rot=(0.0, 0.0, math.pi),
                housing_mat="dark", paddle_mat="accent", pin_mat="chrome",
            )
            t3.add_cable_gland_junction_box(
                ad, center=(lat_x, -in_y + 0.055, 2.25),
                width=0.26, height=0.20, depth=0.095, glands_bottom=3, glands_side=1,
                rot=(0.0, 0.0, math.pi), box_mat="frame", lid_mat="gunmetal", led_mat=emi_key,
            )
        if industrial_beacons:
            for bsx in (-1.0, 1.0):
                bx = fdx + bsx * (fdw * 0.5 + 0.34)
                if abs(bx) < hw - 0.70:
                    t3.add_fresnel_strobe_beacon(
                        ad, center=(bx, -in_y + 0.10, fdh + 0.16),
                        radius=0.085, height=0.22, guard_posts=4,
                        base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat=emi_key,
                    )

    # 3. Eye-Level & High-Wall Diegetic Engineering & Environmental Control Panels (flush on inner walls)
    t3.add_industrial_toggle_breaker_panel(
        ad, center=(-in_x + 0.03, -hd + 1.15, 1.56),
        width=0.38, height=0.28, depth=0.048, cols=5, rows=2, rot=(0.0, 0.0, math.pi * 0.5),
        panel_mat="ceramic", frame_mat="gunmetal", lever_mat="chrome", guard_mat="accent_red", led_mat=emi_key,
    )
    t3.add_recessed_mfd_bezel_screen(
        ad, center=(+in_x - 0.04, -hd + 1.20, 1.58),
        width=0.46, height=0.32, depth=0.068, tile=mfd_tile, hood_depth=0.045,
        rot=(0.0, 0.0, -math.pi * 0.5), bezel_mat="gunmetal", recess_mat="dark", key_mat="ceramic", led_mat=emi_key,
    )
    t3.add_cooling_fin_heatsink_block(
        ad, center=(-in_x + 0.06, +hd - 1.35, 2.48),
        width=0.52, depth=0.11, height=0.32, fin_count=12, rot=(0.0, 0.0, math.pi * 0.5),
        fin_mat="gunmetal", base_mat="dark", pipe_mat="copper", clamp_mat="chrome",
    )
    t3.add_flanged_pipe_elbow_manifold(
        ad, center=(+in_x - 0.12, +hd - 1.25, 2.55),
        pipe_r=0.048, bend_r=0.14, angle_deg=90.0, bolt_count=6, rot=(0.0, 0.0, math.pi),
        pipe_mat="frame", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    t3.add_rotary_handwheel_valve(
        ad, center=(+in_x - 0.08, +hd - 1.65, 1.62),
        radius=0.12, spokes=5, stem_h=0.13, rot=(0.0, -math.pi * 0.5, 0.0),
        wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome", nut_mat="brass",
    )
    t3.add_braided_hose_loom(
        ad,
        p0=(-in_x + 0.06, -hd + 1.05, 1.80),
        p1=(-in_x + 0.09, -hd + 1.05, 2.25),
        p2=(-in_x + 0.09, -hd + 1.55, 2.65),
        p3=(-in_x + 0.06, -hd + 1.95, 2.86),
        radius=0.018, strands=2, segs=14, ring_segs=8, n_clamps=2,
        hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
    )

    # 4. Structural Column Anchor Collars & Holo-Projector Emitter Lenses (optional per-building mounts)
    if column_bases:
        for cx, cy, cz in column_bases:
            t3.add_machined_anchor_flange(
                ad, center=(cx, cy, cz), outer_r=0.32, inner_r=0.18, height=0.075,
                bolt_count=8, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
            )
    if holo_emitters:
        for hx, hy, hz, hr in holo_emitters:
            t3.add_holo_projector_emitter_lens(
                ad, center=(hx, hy, hz), radius=hr, height=hr * 0.65,
                housing_mat="gunmetal", baffle_mat="dark", ring_mat="chrome", emitter_mat=emi_key,
            )

    # 5. Overhead Ceiling Coffers, Twin HVAC Trunk Ducts, Beam Knee-Gussets & Lit Trim Coves
    if not cutaway_roof and H >= 4.6:
        z_ceil = H - 0.44
        duct_span = D - 2.2
        for sx in (-1.0, 1.0):
            dx = sx * (hw - 1.35)
            # Chamfered overhead HVAC trunk duct running along side ceiling cornice (zero headroom loss!)
            b.chamfer_box((dx, 0.0, z_ceil - 0.16), (0.58, duct_span, 0.30), cut=0.04, mat=duct_mat, bucket="mech")
            # Continuous recessed architectural warm/cyan ceiling cove strip
            b.box((sx * (in_x - 0.14), 0.0, z_ceil - 0.08), (0.06, duct_span, 0.045), emi_slot, bucket="raw")
            # Downward-facing HVAC louver diffusers + structural beam knee-gussets along duct run
            for gy in (-D * 0.28, 0.0, +D * 0.28):
                t3.add_angled_louver_vent_grille(
                    ad, center=(dx, gy, z_ceil - 0.31),
                    width=0.76, height=0.36, depth=0.055, blade_count=6, angle_deg=24.0,
                    rot=(-math.pi * 0.5, 0.0, math.pi * 0.5),
                    frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark", bolt_mat="chrome",
                )
                t3.add_gusset_bracket_rib(
                    ad, center=(sx * (in_x - 0.02), gy, z_ceil - 0.36),
                    length=0.34, height=0.30, thick=0.026, flange_w=0.075, lightening_holes=2,
                    rot=(0.0, 0.0, math.pi if sx > 0 else 0.0),
                    mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
                )
            # Flanged overhead service elbow at North end of HVAC duct
            t3.add_flanged_pipe_elbow_manifold(
                ad, center=(dx, +hd - 1.45, z_ceil - 0.24),
                pipe_r=0.062, bend_r=0.16, angle_deg=90.0, bolt_count=6,
                rot=(math.pi * 0.5, 0.0, 0.0),
                pipe_mat="frame", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
            )
    # 6. 2F Mezzanine Ceiling/Fascia Splice Rivet Strips when Z2 is provided
    if Z2 is not None and H >= Z2 + 3.2:
        for sx in (-1.0, 1.0):
            t3.add_rivet_seam_strip(
                ad,
                p0=(sx * (in_x - 0.01), -hd + 1.4, Z2 + 2.65),
                p1=(sx * (in_x - 0.01), +hd - 1.4, Z2 + 2.65),
                width=0.068, thick=0.012, pitch=0.42, rivet_r=0.006, up=(-sx, 0.0, 0.0),
                strip_mat="frame", groove_mat="dark", rivet_mat="chrome",
            )
            t3.add_cooling_fin_heatsink_block(
                ad, center=(sx * (in_x - 0.05), +hd - 2.2, Z2 + 2.15),
                width=0.48, depth=0.10, height=0.28, fin_count=10,
                rot=(0.0, 0.0, math.pi * 0.5 if sx < 0 else -math.pi * 0.5),
                fin_mat="gunmetal", base_mat="dark", pipe_mat="copper", clamp_mat="chrome",
            )


# Stratified Socioeconomic / Wealth-Tier Palettes (100% Opaque UE 5.8 MI-Mapped — ZERO Glass!)
CDI_T3_WEALTH_PALETTES: dict[str, dict[str, str]] = {
    "working_class": {
        "hull": "cdi_corrugated_steel",
        "gunmetal": "cdi_tenement_steel",
        "frame": "cdi_tenement_steel",
        "dark": "cdi_dark_recess",
        "chrome": "mk_chrome",
        "brass": "cdi_corrugated_rust",
        "copper": "cdi_corrugated_rust",
        "rubber": "mk_upholstery",
        "fabric": "mk_upholstery",
        "wood": "cdi_cedar_soffit",
        "concrete": "cdi_brutalist_concrete",
        "grate": "cdi_steel_grate",
        "ceramic": "cdi_worn_concrete_floor",
        "accent": "cdi_corrugated_rust",
        "accent_red": "mk_accent_red",
        "accent_blue": "cdi_diner_dado_teal",
        "hazard": "mk_hazard_yellow",
        "emi_cyan": "cdi_emi_cyan",
        "emi_amber": "cdi_emi_amber",
        "emi_warm": "cdi_emi_amber",
        "emi_red": "mk_emissive_red",
        "emi_green": "cdi_emi_emerald",
        "ui_screen": "mk_ui_screen",
        "signage": "mk_signage_plate",
    },
    "mid_tier": {
        **CDI_T3_PALETTE,
        "hull": "cdi_pearl_titanium",
        "frame": "cdi_slate_titanium",
        "accent": "cdi_slate_titanium",
        "emi_warm": "cdi_emi_cyan",
    },
    "upscale": {
        **CDI_T3_PALETTE,
        "hull": "cdi_ivory_trim",
        "frame": "cdi_bronze_louver",
        "accent": "cdi_bronze_louver",
        "emi_warm": "cdi_emi_warm",
    },
}


def add_tier3_stratified_building_dress(
    b: Any,
    *,
    W: float,
    D: float,
    H: float,
    wealth_tier: str = "mid_tier",
    portals: list[tuple[float, float, float, float, float]] | None = None,
    column_bases: list[tuple[float, float, float]] | None = None,
    holo_emitters: list[tuple[float, float, float, float]] | None = None,
    palette_overrides: dict[str, str] | None = None,
    corner_relief: bool = True,
    corner_wall_x: float | None = None,
    corner_wall_y: float | None = None,
    corner_height: float | None = None,
    rear_service_door: bool = True,
    mfd_tile: str = "nav_starchart",
    z_floor: float = 0.0,
) -> None:
    """Wave 6C Stratified-Wealth Tier-3 AAA Architectural & Street-Corner Relief Pass.

    Matches every building's socioeconomic tier:
      - `working_class`: weathered utilitarian craft — patched corrugated awnings, exposed exterior
        conduit/pipes, rusted shutter tracks, mismatched AC condenser units, rotary valves, breaker
        banks, strobe beacons, and utilitarian steel corner pilasters & service doors.
      - `mid_tier`: practical urban civic/transit — clean sliding portal tracks, access keypads,
        recessed MFD directory bezels, tidy HVAC louvers, gusset ribs, and neat corner pilasters.
      - `upscale`: refined high-society/civic — brushed bronze/gold portal trim, biometric keypads,
        machined anchor flanges, holo-projector collars, fluted pilasters & cornice ledges.

    Strict Invariants:
      - NEVER intrudes into any portal opening `(px, py, pz, pw, ph)` or walkable interior floor.
      - Strictly stays within `<= 0.14 m` of outer footprint (`<= 1%` drift vs `3%` budget) and `Z >= z_floor`.
      - Emits ZERO translucent glass shaders (100% opaque Nanite-safe slots).
    """
    if wealth_tier not in CDI_T3_WEALTH_PALETTES:
        raise ValueError(f"Unknown wealth_tier {wealth_tier!r}; expected one of {tuple(CDI_T3_WEALTH_PALETTES)}")

    pal = dict(CDI_T3_WEALTH_PALETTES[wealth_tier])
    if palette_overrides:
        pal.update(palette_overrides)
    ad = t3.Tier3Adapter(b, palette=pal)

    hw, hd = W * 0.5, D * 0.5
    wx_ext = (corner_wall_x if corner_wall_x is not None else hw)
    wy_ext = (corner_wall_y if corner_wall_y is not None else hd)
    h_rel = min(H - 0.6, corner_height if corner_height is not None else min(H - 0.6, 12.0))
    emi_key = "emi_amber" if wealth_tier == "working_class" else ("emi_cyan" if wealth_tier == "mid_tier" else "emi_warm")

    # 1. Portal-Safe Entrance Hardware (STRICTLY above header z = pz + ph + 0.08 or outside jambs |dx| >= pw*0.5 + 0.34!)
    if portals:
        for pi, (px, py, pz, pw, ph) in enumerate(portals):
            track_z = min(H - 0.35, pz + ph + 0.10)
            track_len = min(pw + 0.90, max(2.0, W - 1.6))
            if track_z > pz + ph + 0.04:
                t3.add_sliding_door_track_and_seal(
                    ad, center=(px, py - 0.06, track_z),
                    length=track_len, track_w=0.14, track_h=0.085, is_overhead=True,
                    track_mat="gunmetal", rail_mat="chrome", seal_mat="rubber", carriage_mat="frame",
                )
            # Flanking solid-pier hardware strictly outside clear doorway opening!
            jamb_r = px + pw * 0.5 + 0.36
            jamb_l = px - pw * 0.5 - 0.36
            if abs(jamb_r) <= hw - 0.55:
                t3.add_keypad_access_terminal(
                    ad, center=(jamb_r, py - 0.04, pz + 1.38),
                    width=0.18, height=0.28, depth=0.052, rot=(0.0, 0.0, 0.0),
                    housing_mat="gunmetal", recess_mat="dark", key_mat="ceramic",
                    scan_mat=emi_key, status_mat="emi_green",
                )
            if abs(jamb_l) <= hw - 0.55:
                if wealth_tier == "working_class":
                    t3.add_cable_gland_junction_box(
                        ad, center=(jamb_l, py - 0.05, pz + 1.85),
                        width=0.28, height=0.22, depth=0.095, glands_bottom=3, glands_side=1,
                        rot=(0.0, 0.0, 0.0), box_mat="frame", lid_mat="gunmetal", led_mat="emi_amber",
                    )
                else:
                    t3.add_compression_latch_handle(
                        ad, center=(jamb_l, py - 0.03, pz + 1.30),
                        width=0.16, height=0.24, depth=0.042, rot=(0.0, 0.0, 0.0),
                        housing_mat="dark", paddle_mat="accent", pin_mat="chrome",
                    )
            # Working-class: patched corrugated rain hood + amber warning strobe strictly ABOVE portal lintel!
            if wealth_tier == "working_class":
                hood_z = min(H - 0.40, pz + ph + 0.28)
                if hood_z > pz + ph + 0.14:
                    ad.chamfer_box(
                        (px, py - 0.22, hood_z), (min(pw + 0.60, W - 1.2), 0.38, 0.09),
                        cut=0.02, mat="accent" if pi % 2 == 0 else "hull", bucket="plate",
                        rot=(math.radians(-14.0), 0.0, 0.0),
                    )
                    for bsx in (-1.0, 1.0):
                        bx = px + bsx * (pw * 0.5 + 0.34)
                        if abs(bx) <= hw - 0.55:
                            t3.add_fresnel_strobe_beacon(
                                ad, center=(bx, py - 0.08, hood_z + 0.06),
                                radius=0.075, height=0.20, guard_posts=4,
                                base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
                            )
            elif pi == 0 and abs(jamb_l) <= hw - 0.90:
                # Mid-tier / Upscale: crisp recessed directory MFD bezel cleanly beside primary entrance pier
                t3.add_recessed_mfd_bezel_screen(
                    ad, center=(jamb_l - 0.18, py - 0.05, pz + 1.62),
                    width=0.44, height=0.30, depth=0.062, tile=mfd_tile, hood_depth=0.042,
                    rot=(0.0, 0.0, 0.0), bezel_mat="gunmetal", recess_mat="dark", key_mat="ceramic", led_mat=emi_key,
                )

    # 2. Structural Column Anchor Collars & Holo-Projector Emitter Bases
    if column_bases:
        for cx, cy, cz in column_bases:
            t3.add_machined_anchor_flange(
                ad, center=(cx, cy, cz), outer_r=0.36, inner_r=0.20, height=0.085,
                bolt_count=8, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
            )
    if holo_emitters:
        for hx, hy, hz, hr in holo_emitters:
            t3.add_holo_projector_emitter_lens(
                ad, center=(hx, hy, hz), radius=hr, height=hr * 0.65,
                housing_mat="gunmetal", baffle_mat="dark", ring_mat="chrome", emitter_mat=emi_key,
            )

    # 3. Exposed Side & Rear Street-Corner Architectural Relief (Pilasters, Conduits, Service Door, Cornice!)
    #    Strictly projects <= 0.12 m outside wall face -> < 1% footprint drift on 16–36 m buildings!
    if corner_relief and h_rel >= 3.8:
        z_base = max(0.0, z_floor)
        z_mid = min(z_base + 3.4, z_base + h_rel * 0.55)
        z_corn = z_base + h_rel - 0.22

        # Side walls (-X and +X): architectural pilasters + cornice drip-ledge + wealth-stratified wall hardware
        for sx in (-1.0, 1.0):
            fx = sx * (wx_ext - 0.02)
            out_x = sx * (wx_ext + 0.05)
            rot_side = (0.0, 0.0, -math.pi * 0.5 if sx < 0 else math.pi * 0.5)
            rot_plate = (0.0, -sx * math.pi * 0.5, 0.0)

            # Vertical corner pilasters & horizontal cornice ledge
            for py_p in (-wy_ext * 0.68, 0.0, +wy_ext * 0.68):
                ad.chamfer_box(
                    (out_x, py_p, z_base + h_rel * 0.5),
                    (0.10, 0.36, h_rel - 0.16), cut=0.02,
                    mat="concrete" if wealth_tier == "working_class" else "frame", bucket="struct",
                )
            ad.chamfer_box(
                (out_x, 0.0, z_corn), (0.12, max(2.0, wy_ext * 1.75), 0.20),
                cut=0.025, mat="gunmetal" if wealth_tier == "working_class" else "accent", bucket="mech",
            )
            t3.add_rivet_seam_strip(
                ad,
                p0=(sx * (wx_ext + 0.02), -wy_ext * 0.72, z_mid),
                p1=(sx * (wx_ext + 0.02), +wy_ext * 0.72, z_mid),
                width=0.075, thick=0.012, pitch=0.45, rivet_r=0.006, up=(sx, 0.0, 0.0),
                strip_mat="frame", groove_mat="dark", rivet_mat="chrome",
            )

            if wealth_tier == "working_class":
                # Mismatched exterior AC condenser heatsink packs, grimy vents, exposed pipe elbows & shutoff valves!
                ac_y = -wy_ext * 0.34 if sx < 0 else +wy_ext * 0.28
                t3.add_cooling_fin_heatsink_block(
                    ad, center=(sx * (wx_ext + 0.05), ac_y, z_base + 2.65),
                    width=0.68, depth=0.11, height=0.42, fin_count=12, rot=rot_side,
                    fin_mat="gunmetal", base_mat="dark", pipe_mat="copper", clamp_mat="chrome",
                )
                t3.add_angled_louver_vent_grille(
                    ad, center=(sx * (wx_ext + 0.04), -ac_y, z_base + 3.15),
                    width=0.96, height=0.44, depth=0.072, blade_count=7, angle_deg=30.0,
                    rot=rot_side, frame_mat="gunmetal", blade_mat="accent", plenum_mat="dark", bolt_mat="chrome",
                )
                t3.add_flanged_pipe_elbow_manifold(
                    ad, center=(sx * (wx_ext + 0.025), +wy_ext * 0.44, z_base + 1.85),
                    pipe_r=0.044, bend_r=0.10, angle_deg=90.0, bolt_count=6, rot=rot_side,
                    pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
                )
                t3.add_rotary_handwheel_valve(
                    ad, center=(sx * (wx_ext + 0.015), +wy_ext * 0.44, z_base + 1.25),
                    radius=0.12, spokes=5, stem_h=0.085, rot=(0.0, sx * math.pi * 0.5, 0.0),
                    wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome", nut_mat="brass",
                )
                t3.add_industrial_toggle_breaker_panel(
                    ad, center=(sx * (wx_ext + 0.03), -wy_ext * 0.48, z_base + 1.55),
                    width=0.40, height=0.30, depth=0.050, cols=5, rows=2, rot=rot_side,
                    panel_mat="concrete", frame_mat="gunmetal", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_amber",
                )
                t3.add_braided_hose_loom(
                    ad,
                    p0=(sx * (wx_ext + 0.05), ac_y + 0.32, z_base + 2.45),
                    p1=(sx * (wx_ext + 0.09), ac_y + 0.42, z_base + 1.90),
                    p2=(sx * (wx_ext + 0.09), ac_y + 0.48, z_base + 1.10),
                    p3=(sx * (wx_ext + 0.05), ac_y + 0.42, z_base + 0.42),
                    radius=0.020, strands=2, segs=12, ring_segs=8, n_clamps=2,
                    hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
                )
            elif wealth_tier == "mid_tier":
                # Practical urban recessed louver vents, bolted access panels & clean cable-gland junction boxes
                for ly in (-wy_ext * 0.34, +wy_ext * 0.34):
                    t3.add_angled_louver_vent_grille(
                        ad, center=(sx * (wx_ext + 0.04), ly, z_mid + 0.32),
                        width=0.88, height=0.38, depth=0.064, blade_count=6, angle_deg=26.0,
                        rot=rot_side, frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark", bolt_mat="chrome",
                    )
                    t3.add_recessed_hex_bolt_plate(
                        ad, center=(sx * (wx_ext + 0.02), ly, z_base + 1.45),
                        width=0.44, height=0.30, thick=0.018, cols=3, rows=2, bolt_r=0.009,
                        rot=rot_plate, plate_mat="frame", bolt_mat="chrome",
                    )
                t3.add_cable_gland_junction_box(
                    ad, center=(sx * (wx_ext + 0.05), +wy_ext * 0.52, z_base + 1.65),
                    width=0.26, height=0.22, depth=0.088, glands_bottom=3, glands_side=1,
                    rot=rot_side, box_mat="frame", lid_mat="gunmetal", led_mat="emi_cyan",
                )
            else:
                # Upscale: refined bronze architectural louver grilles, precision hex-bolt medallions & cornice gussets
                for ly in (-wy_ext * 0.34, +wy_ext * 0.34):
                    t3.add_angled_louver_vent_grille(
                        ad, center=(sx * (wx_ext + 0.04), ly, z_mid + 0.36),
                        width=0.92, height=0.36, depth=0.060, blade_count=7, angle_deg=22.0,
                        rot=rot_side, frame_mat="accent", blade_mat="gunmetal", plenum_mat="dark", bolt_mat="chrome",
                    )
                    t3.add_recessed_hex_bolt_plate(
                        ad, center=(sx * (wx_ext + 0.02), ly, z_base + 1.48),
                        width=0.40, height=0.26, thick=0.016, cols=2, rows=2, bolt_r=0.008,
                        rot=rot_plate, plate_mat="accent", bolt_mat="chrome",
                    )
                    t3.add_gusset_bracket_rib(
                        ad, center=(fx, ly, z_corn - 0.16),
                        length=0.14, height=0.22, thick=0.024, flange_w=0.055, lightening_holes=1,
                        rot=(0.0, 0.0, 0.0 if sx > 0 else math.pi),
                        mat="accent", flange_mat="gunmetal", bolt_mat="chrome",
                    )

        # Rear (+Y) Street-Corner Relief: architectural cornice + pilasters + recessed utility service door!
        out_y = wy_ext + 0.05
        ad.chamfer_box(
            (0.0, out_y, z_corn), (max(2.0, wx_ext * 1.75), 0.12, 0.22),
            cut=0.025, mat="gunmetal" if wealth_tier == "working_class" else "accent", bucket="mech",
        )
        for px_p in (-wx_ext * 0.65, +wx_ext * 0.65):
            ad.chamfer_box(
                (px_p, out_y, z_base + h_rel * 0.5),
                (0.38, 0.10, h_rel - 0.16), cut=0.02,
                mat="concrete" if wealth_tier == "working_class" else "frame", bucket="struct",
            )
        if rear_service_door:
            # Flush recessed utility/staff service door relief on rear facade (never cuts into rear interior rooms!)
            sd_x = wx_ext * 0.34
            ad.chamfer_box((sd_x, wy_ext + 0.03, z_base + 1.18), (1.36, 0.10, 2.36), cut=0.02, mat="gunmetal", bucket="mech")
            ad.chamfer_box((sd_x, wy_ext + 0.04, z_base + 1.16), (1.10, 0.06, 2.18), cut=0.015, mat="frame", bucket="plate")
            t3.add_compression_latch_handle(
                ad, center=(sd_x - 0.36, wy_ext + 0.07, z_base + 1.12),
                width=0.14, height=0.22, depth=0.038, rot=(0.0, 0.0, math.pi),
                housing_mat="dark", paddle_mat="accent", pin_mat="chrome",
            )
            t3.add_keypad_access_terminal(
                ad, center=(sd_x + 0.86, wy_ext + 0.04, z_base + 1.36),
                width=0.16, height=0.26, depth=0.048, rot=(0.0, 0.0, math.pi),
                housing_mat="gunmetal", recess_mat="dark", key_mat="ceramic",
                scan_mat=emi_key, status_mat="emi_green",
            )
            if wealth_tier == "working_class":
                # Weathered corrugated steel drip awning + industrial cage vent above rear service door!
                ad.chamfer_box(
                    (sd_x, wy_ext + 0.06, z_base + 2.48), (1.72, 0.18, 0.07),
                    cut=0.015, mat="accent", bucket="plate", rot=(math.radians(16.0), 0.0, 0.0),
                )
                t3.add_angled_louver_vent_grille(
                    ad, center=(-sd_x, wy_ext + 0.04, z_base + 2.55),
                    width=1.05, height=0.46, depth=0.068, blade_count=7, angle_deg=28.0,
                    rot=(0.0, 0.0, math.pi), frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark", bolt_mat="chrome",
                )
            else:
                t3.add_recessed_hex_bolt_plate(
                    ad, center=(-sd_x, wy_ext + 0.02, z_base + 1.50),
                    width=0.52, height=0.34, thick=0.018, cols=3, rows=2, bolt_r=0.009,
                    rot=(-math.pi * 0.5, 0.0, 0.0), plate_mat="frame", bolt_mat="chrome",
                )


# ---------------------------------------------------------------------------
# Dual-Scale World-Aligned Scanned PBR Shader Builders (ZERO `dark_metal`!)
# ---------------------------------------------------------------------------
def _make_cdi_world_pbr(
    name: str,
    base_id: str,
    *,
    tint: tuple[float, float, float],
    metallic: float = 0.0,
    rough_lo: float = 0.34,
    rough_hi: float = 0.76,
    scan_scale: float = 0.48,
    bump_strength: float = 0.72,
    panel_scale: float = 0.22,
    panel_seam_strength: float = 0.46,
    panel_var: float = 0.055,
    moss_amount: float = 0.04,
    grime_amount: float = 0.22,
    coat_weight: float = 0.0,
    coat_rough: float = 0.28,
) -> bpy.types.Material:
    """World-space dual-scale scanned PBR shader with triplanar architectural expansion seams.
    Strictly forbids `dark_metal` (diamond-plate tread) bleed."""
    assert base_id != "dark_metal", "Law violation: dark_metal diamond plate is banned!"
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing

    mats = pbr.list_available_materials()
    spec = mats[base_id]
    maps = spec.get("maps", {})
    phys_m = float(spec.get("physical_size_m", 2.0))

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.diffuse_color = (*tint, 1.0)
    mat.metallic = metallic
    mat.roughness = 0.5 * (rough_lo + rough_hi)

    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (1820, 120)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (1500, 120)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    pbr._set_input_if_exists(bsdf, "Specular IOR Level", 0.46)
    if coat_weight > 1e-3:
        pbr._set_input_if_exists(bsdf, "Coat Weight", coat_weight)
        pbr._set_input_if_exists(bsdf, "Coat Roughness", coat_rough)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1620, -240)

    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.location = (-1320, 120)
    s_world = float(scan_scale) / max(phys_m, 0.25)
    mapping.inputs["Scale"].default_value = (s_world, s_world, s_world)
    nt.links.new(geom.outputs["Position"], mapping.inputs["Vector"])

    def _scan_tex(slot_key: str, cs: str, loc: tuple[int, int]):
        rel = maps.get(slot_key)
        if not rel:
            return None
        path = pbr.PBR_LIB_DIR / rel
        if not path.exists():
            return None
        n = nt.nodes.new("ShaderNodeTexImage")
        n.location = loc
        n.image = pbr._load_image_cached(path, colorspace=cs)
        n.projection = "BOX"
        n.projection_blend = 0.24
        nt.links.new(mapping.outputs["Vector"], n.inputs["Vector"])
        return n

    n_col = _scan_tex("col", "sRGB", (-1020, 520))
    n_ao = _scan_tex("ao", "Non-Color", (-1020, 220))
    n_rough = _scan_tex("rough", "Non-Color", (-1020, -80))
    n_nor = _scan_tex("nor_gl", "Non-Color", (-1020, -380))
    n_disp = _scan_tex("disp", "Non-Color", (-1020, -680))

    if n_col is not None:
        col_sock = n_col.outputs["Color"]
        if base_id == "brushed_titanium":
            hsv = nt.nodes.new("ShaderNodeHueSaturation")
            hsv.location = (-760, 540)
            hsv.inputs["Saturation"].default_value = 0.18
            hsv.inputs["Value"].default_value = 2.40
            nt.links.new(col_sock, hsv.inputs["Color"])
            col_sock = pbr._mix_rgba(nt, "MIX", 0.34, hsv.outputs["Color"], (0.76, 0.78, 0.80), loc=(-600, 540))
        elif base_id == "painted_steel":
            hsv = nt.nodes.new("ShaderNodeHueSaturation")
            hsv.location = (-760, 540)
            hsv.inputs["Saturation"].default_value = 0.20
            hsv.inputs["Value"].default_value = 1.65
            nt.links.new(col_sock, hsv.inputs["Color"])
            col_sock = pbr._mix_rgba(nt, "MIX", 0.65, col_sock, hsv.outputs["Color"], loc=(-600, 540))
        elif base_id == "corrugated_rust":
            hsv = nt.nodes.new("ShaderNodeHueSaturation")
            hsv.location = (-760, 540)
            hsv.inputs["Saturation"].default_value = 0.55
            hsv.inputs["Value"].default_value = 1.45
            nt.links.new(col_sock, hsv.inputs["Color"])
            col_sock = hsv.outputs["Color"]
        col_sock = pbr._mix_rgba(nt, "MULTIPLY", 1.0, col_sock, tint, loc=(-440, 520))
    else:
        col_sock = tint

    if n_ao is not None:
        col_sock = pbr._mix_rgba(nt, "MULTIPLY", 0.50, col_sock, n_ao.outputs["Color"], loc=(-280, 520))

    # Dual-scale macro breakup (eliminates tiling on 40–56 m facades while preserving crisp close-up grain)
    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.location = (-800, 820)
    n_macro.inputs["Scale"].default_value = 0.055
    n_macro.inputs["Detail"].default_value = 6.0
    n_macro.inputs["Roughness"].default_value = 0.64
    nt.links.new(geom.outputs["Position"], n_macro.inputs["Vector"])

    n_mid = nt.nodes.new("ShaderNodeTexNoise")
    n_mid.location = (-800, 1020)
    n_mid.inputs["Scale"].default_value = 0.30
    n_mid.inputs["Detail"].default_value = 6.0
    n_mid.inputs["Roughness"].default_value = 0.66
    nt.links.new(geom.outputs["Position"], n_mid.inputs["Vector"])

    macro_f = pbr._mix_float(nt, 0.45, n_macro.outputs["Fac"], n_mid.outputs["Fac"], loc=(-580, 880))
    macro_tint = pbr._mix_rgba(
        nt, "MIX", macro_f,
        (0.84, 0.85, 0.84),
        (1.09, 1.08, 1.06),
        loc=(-380, 860), clamp_result=False,
    )
    col_sock = pbr._mix_rgba(nt, "MULTIPLY", 0.76, col_sock, macro_tint, loc=(-120, 540))

    # Triplanar architectural panel / formwork / paver expansion seam grid
    sep_p = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_p.location = (-1320, -1040)
    nt.links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_n.location = (-1320, -1260)
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    panel_seam = None
    if panel_seam_strength > 1e-3 and panel_scale > 1e-4:
        comb_xz = nt.nodes.new("ShaderNodeCombineXYZ")
        comb_xz.location = (-1080, -960)
        nt.links.new(sep_p.outputs["X"], comb_xz.inputs["X"])
        nt.links.new(sep_p.outputs["Z"], comb_xz.inputs["Y"])

        comb_yz = nt.nodes.new("ShaderNodeCombineXYZ")
        comb_yz.location = (-1080, -1120)
        nt.links.new(sep_p.outputs["Y"], comb_yz.inputs["X"])
        nt.links.new(sep_p.outputs["Z"], comb_yz.inputs["Y"])

        comb_xy = nt.nodes.new("ShaderNodeCombineXYZ")
        comb_xy.location = (-1080, -1280)
        nt.links.new(sep_p.outputs["X"], comb_xy.inputs["X"])
        nt.links.new(sep_p.outputs["Y"], comb_xy.inputs["Y"])

        def _brick(vec_sock, loc):
            br = nt.nodes.new("ShaderNodeTexBrick")
            br.location = loc
            br.offset = 0.5
            br.offset_frequency = 2
            br.squash = 1.0
            br.inputs["Scale"].default_value = panel_scale
            br.inputs["Brick Width"].default_value = 1.55
            br.inputs["Row Height"].default_value = 0.85
            br.inputs["Mortar Size"].default_value = 0.012
            br.inputs["Mortar Smooth"].default_value = 0.14
            br.inputs["Color1"].default_value = (1.0 - panel_var, 1.0 - panel_var * 0.9, 1.0 - panel_var * 0.8, 1.0)
            br.inputs["Color2"].default_value = (1.0 + panel_var * 0.65, 1.0 + panel_var * 0.62, 1.0 + panel_var * 0.55, 1.0)
            br.inputs["Mortar"].default_value = (0.30, 0.32, 0.34, 1.0)
            nt.links.new(vec_sock, br.inputs["Vector"])
            return br

        br_xz = _brick(comb_xz.outputs["Vector"], (-840, -960))
        br_yz = _brick(comb_yz.outputs["Vector"], (-840, -1180))
        br_xy = _brick(comb_xy.outputs["Vector"], (-840, -1400))

        abs_nx = pbr._math(nt, "ABSOLUTE", sep_n.outputs["X"], loc=(-1060, -1460))
        abs_ny = pbr._math(nt, "ABSOLUTE", sep_n.outputs["Y"], loc=(-1060, -1580))
        abs_nz = pbr._math(nt, "ABSOLUTE", sep_n.outputs["Z"], loc=(-1060, -1700))

        w_xy = pbr._map_range(nt, pbr._math(nt, "SUBTRACT", abs_nx, abs_ny, loc=(-880, -1520)), -0.18, 0.18, 0.0, 1.0, loc=(-700, -1520), interp="SMOOTHSTEP")
        w_top = pbr._map_range(nt, abs_nz, 0.52, 0.78, 0.0, 1.0, loc=(-700, -1680), interp="SMOOTHSTEP")

        w_col = pbr._mix_rgba(nt, "MIX", w_xy, br_xz.outputs["Color"], br_yz.outputs["Color"], loc=(-500, -1040), clamp_result=False)
        p_col = pbr._mix_rgba(nt, "MIX", w_top, w_col, br_xy.outputs["Color"], loc=(-320, -1140), clamp_result=False)
        w_seam = pbr._mix_float(nt, w_xy, br_xz.outputs["Fac"], br_yz.outputs["Fac"], loc=(-500, -1260))
        panel_seam = pbr._mix_float(nt, w_top, w_seam, br_xy.outputs["Fac"], loc=(-320, -1340))
        col_sock = pbr._mix_rgba(nt, "MULTIPLY", min(1.0, panel_seam_strength * 1.12), col_sock, p_col, loc=(80, 520))

    r_base = n_rough.outputs["Color"] if n_rough is not None else 0.5 * (rough_lo + rough_hi)
    r_var = pbr._math(nt, "MULTIPLY", pbr._math(nt, "SUBTRACT", macro_f, 0.5, loc=(-420, -200)), 0.22, loc=(-260, -200))
    r_comb = pbr._math(nt, "ADD", r_base, r_var, loc=(-120, -120))
    if panel_seam is not None:
        r_comb = pbr._mix_float(nt, pbr._math(nt, "MULTIPLY", panel_seam, panel_seam_strength, loc=(20, -240), use_clamp=True), r_comb, 0.90, loc=(160, -120))
    rough_sock = pbr._map_range(nt, r_comb, 0.10, 0.95, rough_lo, rough_hi, loc=(320, -120), clamp=True)
    metal_sock = pbr._math(nt, "ADD", float(metallic), 0.0, loc=(320, -340), use_clamp=True)

    normal_sock = None
    if n_nor is not None and bump_strength > 1e-4:
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.location = (-520, -440)
        nmap.inputs["Strength"].default_value = bump_strength * 0.78
        nt.links.new(n_nor.outputs["Color"], nmap.inputs["Color"])
        normal_sock = nmap.outputs["Normal"]
    if n_disp is not None and bump_strength > 1e-4:
        b1 = nt.nodes.new("ShaderNodeBump")
        b1.location = (-280, -560)
        b1.inputs["Strength"].default_value = bump_strength * 0.56
        b1.inputs["Distance"].default_value = 0.026
        nt.links.new(n_disp.outputs["Color"], b1.inputs["Height"])
        if normal_sock is not None:
            nt.links.new(normal_sock, b1.inputs["Normal"])
        normal_sock = b1.outputs["Normal"]
    if panel_seam is not None:
        b2 = nt.nodes.new("ShaderNodeBump")
        b2.location = (60, -560)
        b2.invert = True
        b2.inputs["Strength"].default_value = min(0.85, panel_seam_strength * 0.86)
        b2.inputs["Distance"].default_value = 0.030
        nt.links.new(panel_seam, b2.inputs["Height"])
        if normal_sock is not None:
            nt.links.new(normal_sock, b2.inputs["Normal"])
        normal_sock = b2.outputs["Normal"]

    # Local AO crevice grime + subtle temperate moss on horizontal ledges
    ao_node = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao_node.samples = 8
    ao_node.only_local = True
    ao_node.location = (440, 260)
    ao_node.inputs["Distance"].default_value = 2.0
    ao_cav = pbr._map_range(nt, pbr._math(nt, "SUBTRACT", 1.0, ao_node.outputs["AO"], loc=(580, 260)), 0.08, 0.72, 0.0, 1.0, loc=(720, 260))

    if grime_amount > 1e-3:
        g_fac = pbr._math(nt, "MULTIPLY", ao_cav, grime_amount, loc=(880, 260), use_clamp=True)
        col_sock = pbr._mix_rgba(nt, "MIX", g_fac, col_sock, (0.09, 0.10, 0.095), loc=(1040, 480))
        rough_sock = pbr._mix_float(nt, g_fac, rough_sock, 0.88, loc=(1040, -120))

    if moss_amount > 1e-3:
        up_m = pbr._map_range(nt, sep_n.outputs["Z"], 0.65, 0.92, 0.0, 1.0, loc=(580, 40), interp="SMOOTHSTEP")
        m_n = pbr._map_range(nt, macro_f, 0.42, 0.76, 0.0, 1.0, loc=(580, -80), interp="SMOOTHSTEP")
        mf = pbr._math(nt, "MULTIPLY", pbr._math(nt, "MULTIPLY", up_m, m_n, loc=(760, 0), use_clamp=True), moss_amount, loc=(920, 0), use_clamp=True)
        col_sock = pbr._mix_rgba(nt, "MIX", mf, col_sock, (0.10, 0.19, 0.08), loc=(1240, 460))
        rough_sock = pbr._mix_float(nt, mf, rough_sock, 0.92, loc=(1240, -120))

    nt.links.new(col_sock, bsdf.inputs["Base Color"])
    nt.links.new(rough_sock, bsdf.inputs["Roughness"])
    nt.links.new(metal_sock, bsdf.inputs["Metallic"])
    if normal_sock is not None:
        nt.links.new(normal_sock, bsdf.inputs["Normal"])

    mat.use_fake_user = True
    return mat


def _make_clear_glass(name: str, tint=(0.94, 0.98, 1.00), fresnel_lo=0.04, fresnel_hi=0.34) -> bpy.types.Material:
    """Crystal-clear shadow-transparent storefront, lobby, skylight & railing glass (zero milky haze!)."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    mix_fres = nt.nodes.new("ShaderNodeMixShader")
    lp = nt.nodes.new("ShaderNodeLightPath")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (*tint, 1.0)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.14
    fres_fac = pbr._map_range(nt, lw.outputs["Fresnel"], 0.0, 1.0, fresnel_lo, fresnel_hi, clamp=True)
    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.inputs["Color"].default_value = (0.86, 0.95, 1.00, 1.0)
    glossy.inputs["Roughness"].default_value = 0.025
    nt.links.new(fres_fac, mix_fres.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_fres.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix_fres.inputs[2])
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix_fres.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    mat.use_fake_user = True
    return mat


def _make_architectural_curtain_glass(
    name: str,
    *,
    base_rgb: tuple[float, float, float],
    metallic: float = 0.65,
    warm_rgb: tuple[float, float, float] = (1.00, 0.74, 0.36),
    cool_rgb: tuple[float, float, float] = (0.64, 0.88, 0.96),
    emit_gain: float = 0.65,
    occ_thresh: float = 0.62,
    brick_scale: float = 0.34,
) -> bpy.types.Material:
    """Reflective architectural curtain glass with per-room inhabited interior sparkle (never flat white!)."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.diffuse_color = (*base_rgb, 1.0)
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Base Color"].default_value = (*base_rgb, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = 0.055
    pbr._set_input_if_exists(bsdf, "Coat Weight", 0.68)
    pbr._set_input_if_exists(bsdf, "Coat Roughness", 0.03)
    pbr._set_input_if_exists(bsdf, "IOR", 1.52)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    xy_sum = pbr._math(nt, "ADD", sep.outputs["X"], sep.outputs["Y"])
    nt.links.new(xy_sum, comb.inputs["X"])
    nt.links.new(sep.outputs["Z"], comb.inputs["Y"])

    br = nt.nodes.new("ShaderNodeTexBrick")
    br.offset = 0.0
    br.inputs["Scale"].default_value = brick_scale
    br.inputs["Brick Width"].default_value = 0.92
    br.inputs["Row Height"].default_value = 1.10
    br.inputs["Mortar Size"].default_value = 0.22
    br.inputs["Mortar Smooth"].default_value = 0.04
    br.inputs["Color1"].default_value = (*warm_rgb, 1.0)
    br.inputs["Color2"].default_value = (*cool_rgb, 1.0)
    br.inputs["Mortar"].default_value = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(comb.outputs["Vector"], br.inputs["Vector"])

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "F1"
    vor.inputs["Scale"].default_value = 0.24
    vor.inputs["Randomness"].default_value = 0.28
    nt.links.new(geom.outputs["Position"], vor.inputs["Vector"])
    sep_c = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(vor.outputs["Color"], sep_c.inputs["Color"])

    occ = pbr._map_range(nt, sep_c.outputs["Red"], occ_thresh, occ_thresh + 0.10, 0.0, 1.0, interp="SMOOTHSTEP")
    not_mullion = pbr._math(nt, "SUBTRACT", 1.0, br.outputs["Fac"], use_clamp=True)
    room_dim = pbr._map_range(nt, sep_c.outputs["Green"], 0.0, 1.0, 0.35, 1.0)
    lit_mask = pbr._math(nt, "MULTIPLY", pbr._math(nt, "MULTIPLY", occ, not_mullion, use_clamp=True), room_dim, use_clamp=True)
    emi_str = pbr._math(nt, "MULTIPLY", lit_mask, emit_gain)

    if bsdf.inputs.get("Emission Color") is not None:
        nt.links.new(br.outputs["Color"], bsdf.inputs["Emission Color"])
    if bsdf.inputs.get("Emission Strength") is not None:
        nt.links.new(emi_str, bsdf.inputs["Emission Strength"])

    mat.use_fake_user = True
    return mat


def _clone_distinct_mat(src: bpy.types.Material, unique_name: str) -> bpy.types.Material:
    existing = bpy.data.materials.get(unique_name)
    if existing is not None:
        return existing
    dup = src.copy()
    dup.name = unique_name
    dup.use_fake_user = True
    return dup


def build_cdi_materials(*, twilight: bool = False) -> dict[str, bpy.types.Material]:
    """Builds all ~96 strictly distinct scanned-PBR materials across CDI + all 4 micro_kit libraries.
    ZERO `dark_metal` bleed anywhere; every slot has a unique bpy.types.Material datablock."""
    suf = "_Tw" if twilight else "_Day"
    emi_m = 1.65 if twilight else 1.0
    pfx = f"CDI{suf}"

    mats: dict[str, bpy.types.Material] = {}

    # 1. Gather distinct clones of all 4 micro_kit library slots so every included micro part renders richly
    src_mkl = mkl.build_theme_materials("studio")
    src_mkf = mkf.build_theme_materials("studio")
    src_mkv = mkv.build_variant_materials("core_luxury")

    for k in mk.MICRO_SLOTS:
        mats[k] = _clone_distinct_mat(src_mkl[k], f"{pfx}_base_{k}")
    for k in mkl.EXTRA_LIVING_CIVIC_SLOTS:
        mats[k] = _clone_distinct_mat(src_mkl[k], f"{pfx}_mkl_{k}")
    for k in mkf.EXTRA_FRONTIER_SLOTS:
        if k not in mats:
            mats[k] = _clone_distinct_mat(src_mkf[k], f"{pfx}_mkf_{k}")
    for k in mkv.EXTRA_VARIANT_SLOTS:
        if k not in mats:
            mats[k] = _clone_distinct_mat(src_mkv[k], f"{pfx}_mkv_{k}")

    # Refine key shared base slots with crisp urban PBR (ZERO dark_metal!) & bright readable UI/Signage atlases
    mats["mk_glass"] = _make_clear_glass(f"{pfx}_mk_glass", tint=(0.92, 0.96, 0.99), fresnel_lo=0.04, fresnel_hi=0.30)
    mats["mk_ui_screen"] = mk._make_atlas_material(
        f"{pfx}_UIScreen", mk.UI_ATLAS_PATH,
        emission_strength=3.6 * emi_m, roughness=0.14, base_mult=0.22,
    )
    mats["mk_signage_plate"] = mk._make_atlas_material(
        f"{pfx}_SignagePlate", mk.SIGNAGE_ATLAS_PATH,
        emission_strength=2.2 * emi_m, roughness=0.26, base_mult=0.52,
    )
    mats["mk_emissive_warm"] = pbr.get_emissive_material(f"{pfx}_mk_emi_warm", (1.00, 0.85, 0.56), strength=7.5 * emi_m)
    mats["mk_emissive_amber"] = pbr.get_emissive_material(f"{pfx}_mk_emi_amber", (1.00, 0.56, 0.14), strength=8.0 * emi_m)
    mats["mk_emissive_cyan"] = pbr.get_emissive_material(f"{pfx}_mk_emi_cyan", (0.14, 0.90, 0.96), strength=7.2 * emi_m)
    mats["mk_emissive_red"] = pbr.get_emissive_material(f"{pfx}_mk_emi_red", (1.00, 0.16, 0.08), strength=9.0 * emi_m)

    # 2. Dedicated CDI World-Aligned Dual-Scale Scanned PBR Materials (Wealthy -> Working-Class Spectrum!)
    cdi_extra: dict[str, bpy.types.Material] = {
        "cdi_pearl_limestone": _make_cdi_world_pbr(
            f"{pfx}_PearlLimestone", "adobe_plaster",
            tint=(0.95, 0.91, 0.84), metallic=0.04, rough_lo=0.34, rough_hi=0.62,
            scan_scale=0.42, bump_strength=0.60, panel_scale=0.16, panel_seam_strength=0.46,
            panel_var=0.048, moss_amount=0.03, grime_amount=0.12,
        ),
        "cdi_ivory_trim": _make_cdi_world_pbr(
            f"{pfx}_IvoryTrim", "interior_plaster",
            tint=(0.97, 0.94, 0.88), metallic=0.06, rough_lo=0.26, rough_hi=0.50,
            scan_scale=0.48, bump_strength=0.46, panel_scale=0.22, panel_seam_strength=0.38,
            panel_var=0.038, moss_amount=0.02, grime_amount=0.10,
        ),
        "cdi_pearl_titanium": _make_cdi_world_pbr(
            f"{pfx}_PearlTitanium", "brushed_titanium",
            tint=(0.82, 0.86, 0.90), metallic=0.72, rough_lo=0.20, rough_hi=0.40,
            scan_scale=0.52, bump_strength=0.44, panel_scale=0.20, panel_seam_strength=0.48,
            panel_var=0.045, moss_amount=0.0, grime_amount=0.14, coat_weight=0.18, coat_rough=0.18,
        ),
        "cdi_bronze_louver": _make_cdi_world_pbr(
            f"{pfx}_BronzeLouver", "brushed_titanium",
            tint=(0.76, 0.56, 0.32), metallic=0.86, rough_lo=0.20, rough_hi=0.40,
            scan_scale=0.66, bump_strength=0.42, panel_scale=0.26, panel_seam_strength=0.28,
            panel_var=0.035, moss_amount=0.0, grime_amount=0.16,
        ),
        "cdi_slate_titanium": _make_cdi_world_pbr(
            f"{pfx}_SlateTitanium", "brushed_titanium",
            tint=(0.24, 0.30, 0.35), metallic=0.78, rough_lo=0.24, rough_hi=0.48,
            scan_scale=0.56, bump_strength=0.52, panel_scale=0.20, panel_seam_strength=0.44,
            panel_var=0.050, moss_amount=0.0, grime_amount=0.20,
        ),
        "cdi_gunmetal_diagrid": _make_cdi_world_pbr(
            f"{pfx}_GunmetalDiagrid", "brushed_titanium",
            tint=(0.11, 0.135, 0.165), metallic=0.86, rough_lo=0.24, rough_hi=0.46,
            scan_scale=0.62, bump_strength=0.56, panel_scale=0.24, panel_seam_strength=0.40,
            panel_var=0.040, moss_amount=0.0, grime_amount=0.24, coat_weight=0.10, coat_rough=0.24,
        ),
        "cdi_cedar_soffit": _make_cdi_world_pbr(
            f"{pfx}_CedarSoffit", "weathered_wood",
            tint=(0.54, 0.34, 0.19), metallic=0.0, rough_lo=0.42, rough_hi=0.68,
            scan_scale=0.85, bump_strength=0.66, panel_scale=0.55, panel_seam_strength=0.38,
            panel_var=0.055, moss_amount=0.0, grime_amount=0.14, coat_weight=0.12, coat_rough=0.34,
        ),
        "cdi_terrazzo_light": _make_cdi_world_pbr(
            f"{pfx}_TerrazzoLight", "sandstone_block",
            tint=(0.74, 0.72, 0.67), metallic=0.02, rough_lo=0.34, rough_hi=0.58,
            scan_scale=0.54, bump_strength=0.50, panel_scale=0.45, panel_seam_strength=0.46,
            panel_var=0.045, moss_amount=0.0, grime_amount=0.16, coat_weight=0.10, coat_rough=0.30,
        ),
        "cdi_terrazzo_dark": _make_cdi_world_pbr(
            f"{pfx}_TerrazzoDark", "concrete_brutalist",
            tint=(0.20, 0.22, 0.24), metallic=0.06, rough_lo=0.28, rough_hi=0.48,
            scan_scale=0.60, bump_strength=0.42, panel_scale=0.38, panel_seam_strength=0.44,
            panel_var=0.042, moss_amount=0.0, grime_amount=0.18, coat_weight=0.14, coat_rough=0.26,
        ),
        "cdi_brutalist_concrete": _make_cdi_world_pbr(
            f"{pfx}_BrutalistConcrete", "concrete_brutalist",
            tint=(0.60, 0.58, 0.54), metallic=0.0, rough_lo=0.62, rough_hi=0.88,
            scan_scale=0.34, bump_strength=0.94, panel_scale=0.18, panel_seam_strength=0.68,
            panel_var=0.085, moss_amount=0.16, grime_amount=0.42,
        ),
        "cdi_tenement_steel": _make_cdi_world_pbr(
            f"{pfx}_TenementSteel", "painted_steel",
            tint=(0.24, 0.27, 0.30), metallic=0.70, rough_lo=0.40, rough_hi=0.70,
            scan_scale=0.68, bump_strength=0.76, panel_scale=0.32, panel_seam_strength=0.34,
            panel_var=0.060, moss_amount=0.02, grime_amount=0.38,
        ),
        "cdi_corrugated_steel": _make_cdi_world_pbr(
            f"{pfx}_CorrugatedSteel", "corrugated_rust",
            tint=(0.48, 0.54, 0.60), metallic=0.62, rough_lo=0.38, rough_hi=0.68,
            scan_scale=0.55, bump_strength=0.92, panel_scale=0.26, panel_seam_strength=0.40,
            panel_var=0.065, moss_amount=0.04, grime_amount=0.32,
        ),
        "cdi_corrugated_rust": _make_cdi_world_pbr(
            f"{pfx}_CorrugatedRust", "corrugated_rust",
            tint=(0.66, 0.34, 0.20), metallic=0.48, rough_lo=0.50, rough_hi=0.82,
            scan_scale=0.58, bump_strength=0.96, panel_scale=0.30, panel_seam_strength=0.36,
            panel_var=0.070, moss_amount=0.04, grime_amount=0.42,
        ),
        "cdi_worn_concrete_floor": _make_cdi_world_pbr(
            f"{pfx}_WornConcreteFloor", "concrete_brutalist",
            tint=(0.31, 0.31, 0.29), metallic=0.02, rough_lo=0.52, rough_hi=0.84,
            scan_scale=0.52, bump_strength=0.76, panel_scale=0.42, panel_seam_strength=0.48,
            panel_var=0.065, moss_amount=0.0, grime_amount=0.42,
        ),
        "cdi_diner_dado_teal": _make_cdi_world_pbr(
            f"{pfx}_DinerDadoTeal", "painted_steel",
            tint=(0.18, 0.36, 0.36), metallic=0.34, rough_lo=0.44, rough_hi=0.72,
            scan_scale=0.68, bump_strength=0.64, panel_scale=0.40, panel_seam_strength=0.38,
            panel_var=0.055, moss_amount=0.0, grime_amount=0.36,
        ),
        "cdi_brick_terracotta": _make_cdi_world_pbr(
            f"{pfx}_BrickTerracotta", "sandstone_block",
            tint=(0.58, 0.30, 0.20), metallic=0.0, rough_lo=0.62, rough_hi=0.88,
            scan_scale=0.60, bump_strength=0.84, panel_scale=0.48, panel_seam_strength=0.54,
            panel_var=0.075, moss_amount=0.06, grime_amount=0.34,
        ),
        "cdi_cantina_plaster": _make_cdi_world_pbr(
            f"{pfx}_CantinaPlaster", "interior_plaster",
            tint=(0.54, 0.44, 0.34), metallic=0.0, rough_lo=0.56, rough_hi=0.82,
            scan_scale=0.55, bump_strength=0.68, panel_scale=0.36, panel_seam_strength=0.34,
            panel_var=0.050, moss_amount=0.0, grime_amount=0.28,
        ),
        "cdi_clinic_ceramic": _make_cdi_world_pbr(
            f"{pfx}_ClinicCeramic", "interior_plaster",
            tint=(0.91, 0.94, 0.96), metallic=0.04, rough_lo=0.24, rough_hi=0.42,
            scan_scale=0.62, bump_strength=0.28, panel_scale=0.34, panel_seam_strength=0.38,
            panel_var=0.025, moss_amount=0.0, grime_amount=0.06, coat_weight=0.16, coat_rough=0.22,
        ),
        "cdi_clinic_floor": _make_cdi_world_pbr(
            f"{pfx}_ClinicFloor", "interior_plaster",
            tint=(0.76, 0.82, 0.84), metallic=0.04, rough_lo=0.26, rough_hi=0.46,
            scan_scale=0.60, bump_strength=0.30, panel_scale=0.55, panel_seam_strength=0.36,
            panel_var=0.028, moss_amount=0.0, grime_amount=0.08, coat_weight=0.18, coat_rough=0.24,
        ),
        "cdi_clinic_teal": _make_cdi_world_pbr(
            f"{pfx}_ClinicTeal", "painted_steel",
            tint=(0.14, 0.56, 0.62), metallic=0.16, rough_lo=0.26, rough_hi=0.46,
            scan_scale=0.68, bump_strength=0.30, panel_scale=0.35, panel_seam_strength=0.30,
            panel_var=0.025, moss_amount=0.0, grime_amount=0.08,
        ),
        "cdi_steel_grate": _make_cdi_world_pbr(
            f"{pfx}_SteelGrate", "rusty_grate",
            tint=(0.30, 0.32, 0.34), metallic=0.80, rough_lo=0.38, rough_hi=0.70,
            scan_scale=1.40, bump_strength=0.96, panel_scale=0.0, panel_seam_strength=0.0,
            moss_amount=0.0, grime_amount=0.40,
        ),
        "cdi_dark_recess": _make_cdi_world_pbr(
            f"{pfx}_DarkRecess", "concrete_brutalist",
            tint=(0.06, 0.065, 0.07), metallic=0.08, rough_lo=0.70, rough_hi=0.92,
            scan_scale=0.70, bump_strength=0.55, panel_scale=0.0, panel_seam_strength=0.0,
            moss_amount=0.0, grime_amount=0.30,
        ),
        "cdi_planter_foliage": _make_cdi_world_pbr(
            f"{pfx}_PlanterFoliage", "canvas_tarp",
            tint=(0.08, 0.28, 0.09), metallic=0.0, rough_lo=0.68, rough_hi=0.90,
            scan_scale=2.20, bump_strength=0.72, panel_scale=0.0, panel_seam_strength=0.0,
            moss_amount=0.45, grime_amount=0.14,
        ),
        "cdi_glass_clear": _make_clear_glass(f"{pfx}_GlassClear", tint=(0.95, 0.98, 1.00), fresnel_lo=0.035, fresnel_hi=0.32),
        "cdi_glass_sapphire": _make_architectural_curtain_glass(
            f"{pfx}_GlassSapphire",
            base_rgb=(0.04, 0.12, 0.22), metallic=0.72,
            warm_rgb=(1.00, 0.80, 0.48), cool_rgb=(0.56, 0.86, 1.00),
            emit_gain=0.65 * emi_m, occ_thresh=0.60, brick_scale=0.32,
        ),
        "cdi_glass_emerald": _make_architectural_curtain_glass(
            f"{pfx}_GlassEmerald",
            base_rgb=(0.022, 0.068, 0.072), metallic=0.74,
            warm_rgb=(1.00, 0.74, 0.36), cool_rgb=(0.50, 0.92, 0.86),
            emit_gain=0.62 * emi_m, occ_thresh=0.62, brick_scale=0.30,
        ),
        "cdi_glass_smoked": _make_architectural_curtain_glass(
            f"{pfx}_GlassSmoked",
            base_rgb=(0.055, 0.058, 0.062), metallic=0.58,
            warm_rgb=(1.00, 0.76, 0.42), cool_rgb=(0.82, 0.88, 0.92),
            emit_gain=0.72 * emi_m, occ_thresh=0.56, brick_scale=0.36,
        ),
        "cdi_glass_tenement": _make_architectural_curtain_glass(
            f"{pfx}_GlassTenement",
            base_rgb=(0.032, 0.038, 0.040), metallic=0.46,
            warm_rgb=(1.00, 0.62, 0.24), cool_rgb=(0.68, 0.82, 0.88),
            emit_gain=0.85 * emi_m, occ_thresh=0.52, brick_scale=0.48,
        ),
        "cdi_emi_warm": pbr.get_emissive_material(f"{pfx}_EmiWarm", (1.00, 0.84, 0.56), strength=7.2 * emi_m),
        "cdi_emi_amber": pbr.get_emissive_material(f"{pfx}_EmiAmber", (1.00, 0.54, 0.14), strength=8.2 * emi_m),
        "cdi_emi_cyan": pbr.get_emissive_material(f"{pfx}_EmiCyan", (0.14, 0.92, 0.96), strength=7.0 * emi_m),
        "cdi_emi_emerald": pbr.get_emissive_material(f"{pfx}_EmiEmerald", (0.14, 0.92, 0.56), strength=6.6 * emi_m),
        "cdi_emi_magenta": pbr.get_emissive_material(f"{pfx}_EmiMagenta", (1.00, 0.24, 0.56), strength=7.8 * emi_m),
    }
    mats.update(cdi_extra)
    return mats


# ---------------------------------------------------------------------------
# `CityDiversityBuilder` — Unified CAD Engine Across All 4 Micro-Kit Libraries
# ---------------------------------------------------------------------------
class CityDiversityBuilder(mkl.LivingCivicMicroBuilder, mkf.FrontierMicroBuilder, mkv2.VariantBuilderW2):
    """High-craft architectural + navigable interior CAD builder supporting all 4 Tier-1
    `micro_kit` libraries natively via BMVert-safe `include_part()` + architectural primitives."""

    def _tag(self, faces, mat: str) -> None:
        idx = CDI_SLOT_IDX[mat]
        for f in faces:
            f.material_index = idx

    def corrugated_sheet(self, *args, **kwargs) -> None:
        if args and isinstance(args[0], (tuple, list)):
            mkv.VariantBuilder.corrugated_sheet(self, *args, **kwargs)
        elif "amp" in kwargs or "ridges" in kwargs or "warp" in kwargs:
            mkv.VariantBuilder.corrugated_sheet(self, *args, **kwargs)
        else:
            mkf.FrontierMicroBuilder.corrugated_sheet(self, *args, **kwargs)

    def include_part(
        self,
        builder_fn: Callable[[Any], None],
        *,
        loc: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
        scale: float | tuple[float, float, float] = (1.0, 1.0, 1.0),
        keep_box: tuple[tuple[float, float, float], tuple[float, float, float]] | None = None,
        strip_boxes: list[tuple[tuple[float, float, float], tuple[float, float, float], set[str] | None]] | None = None,
        dent_boxes: list[tuple[tuple[float, float, float], tuple[float, float, float], float, int]] | None = None,
        mat_remap: dict[str, str] | None = None,
        downgrade_buckets: bool | None = None,
    ) -> None:
        """Safe BMVert-keyed cross-kitbashing from mkl, mkf, mkv2, mkv, and mk."""
        tmp = CityDiversityBuilder(f"{self.name}_inc")
        builder_fn(tmp)

        if keep_box is not None:
            kmin, kmax = keep_box
            for _bname, bm in list(tmp.buckets.items()):
                del_faces = [f for f in bm.faces if not mkv._in_box(f.calc_center_median(), kmin, kmax)]
                if del_faces:
                    bmesh.ops.delete(bm, geom=del_faces, context="FACES")
                    orphan_v = [v for v in bm.verts if not v.link_faces]
                    if orphan_v:
                        bmesh.ops.delete(bm, geom=orphan_v, context="VERTS")
            tmp.atlas_quads = [
                q for q in tmp.atlas_quads
                if mkv._in_box(sum((Vector(p) for p in q[0]), Vector((0, 0, 0))) / len(q[0]), kmin, kmax)
            ]

        if strip_boxes:
            for smin, smax, allowed_mats in strip_boxes:
                allowed_idx = {CDI_SLOT_IDX[m] for m in allowed_mats if m in CDI_SLOT_IDX} if allowed_mats else None
                for _bname, bm in list(tmp.buckets.items()):
                    del_faces = []
                    for f in bm.faces:
                        if allowed_idx is not None and f.material_index not in allowed_idx:
                            continue
                        if mkv._in_box(f.calc_center_median(), smin, smax):
                            del_faces.append(f)
                    if del_faces:
                        bmesh.ops.delete(bm, geom=del_faces, context="FACES")
                        orphan_v = [v for v in bm.verts if not v.link_faces]
                        if orphan_v:
                            bmesh.ops.delete(bm, geom=orphan_v, context="VERTS")
                if allowed_mats is None or ("mk_ui_screen" in allowed_mats or "mk_signage_plate" in allowed_mats):
                    tmp.atlas_quads = [
                        q for q in tmp.atlas_quads
                        if not mkv._in_box(sum((Vector(p) for p in q[0]), Vector((0, 0, 0))) / len(q[0]), smin, smax)
                    ]

        if dent_boxes:
            for dmin, dmax, amp, seed in dent_boxes:
                for bm in tmp.buckets.values():
                    for v in bm.verts:
                        if mkv._in_box(v.co, dmin, dmax):
                            p = v.co
                            w = math.sin(p.x * 3.7 + seed) * math.cos(p.z * 4.3 + seed * 1.7)
                            w2 = math.sin((p.x + p.z) * 6.1 + seed * 0.5)
                            v.co.y += (w * 0.7 + w2 * 0.3) * amp
                            v.co.x += math.sin(p.z * 5.2 + seed) * amp * 0.28
                            v.co.z += math.cos(p.x * 4.8 + seed) * amp * 0.25

        idx_remap: dict[int, int] = {}
        if mat_remap:
            for k, v in mat_remap.items():
                if k in CDI_SLOT_IDX and v in CDI_SLOT_IDX:
                    idx_remap[CDI_SLOT_IDX[k]] = CDI_SLOT_IDX[v]

        m_local = mkv._trs_matrix(loc, rot_deg, scale)
        m_full = self.xform @ m_local
        min_scale = min(scale) if isinstance(scale, tuple) else float(scale)
        do_downgrade = (min_scale < 0.72) if downgrade_buckets is None else downgrade_buckets

        for bname, bm_src in tmp.buckets.items():
            if len(bm_src.verts) == 0:
                bm_src.free()
                continue
            dst_bucket = mkv._BUCKET_DOWNGRADE.get(bname, bname) if do_downgrade else bname
            bm_dst = self._bm(dst_bucket)
            vmap: dict[bmesh.types.BMVert, bmesh.types.BMVert] = {}
            for v in bm_src.verts:
                vmap[v] = bm_dst.verts.new(m_full @ v.co)
            for f in bm_src.faces:
                try:
                    nf = bm_dst.faces.new([vmap[v] for v in f.verts])
                    nf.material_index = idx_remap.get(f.material_index, f.material_index)
                except ValueError:
                    pass
            bm_src.free()
        tmp.buckets.clear()

        for pts, mat, uv_rect in tmp.atlas_quads:
            new_pts = [tuple(m_full @ Vector(p)) for p in pts]
            new_mat = mat_remap.get(mat, mat) if mat_remap else mat
            self.atlas_quads.append((new_pts, new_mat, uv_rect))
        tmp.atlas_quads.clear()

    # -----------------------------------------------------------------------
    # Reusable Architectural & Walkable Interior Primitives
    # -----------------------------------------------------------------------
    def add_foundation_skirt(
        self,
        width: float,
        depth: float,
        *,
        skirt_z: float = FOUNDATION_DEPTH,
        mat: str = "cdi_brutalist_concrete",
        cut: float = 0.28,
        batter: float = 0.45,
    ) -> None:
        """Watertight -4.0 m battered foundation skirt embedding cleanly into sloped terrain."""
        hw0, hd0 = width * 0.5 + batter, depth * 0.5 + batter
        hw1, hd1 = width * 0.5 + 0.06, depth * 0.5 + 0.06
        r0 = [(-hw0 + cut, -hd0, skirt_z), (hw0 - cut, -hd0, skirt_z), (hw0, -hd0 + cut, skirt_z), (hw0, hd0 - cut, skirt_z),
              (hw0 - cut, hd0, skirt_z), (-hw0 + cut, hd0, skirt_z), (-hw0, hd0 - cut, skirt_z), (-hw0, -hd0 + cut, skirt_z)]
        r1 = [(-hw1 + cut, -hd1, -0.02), (hw1 - cut, -hd1, -0.02), (hw1, -hd1 + cut, -0.02), (hw1, hd1 - cut, -0.02),
              (hw1 - cut, hd1, -0.02), (-hw1 + cut, hd1, -0.02), (-hw1, hd1 - cut, -0.02), (-hw1, -hd1 + cut, -0.02)]
        self.loft_rings([r0, r1], mat=mat, bucket="mega", cap_start=True, cap_end=True)

    def add_paneled_facade(
        self,
        center: tuple[float, float, float],
        length: float,
        height: float,
        *,
        thick: float = 0.24,
        n_cols: int = 4,
        n_rows: int = 2,
        gap: float = 0.08,
        facing: str = "-Y",
        mat: str = "cdi_pearl_limestone",
        seam_mat: str = "cdi_dark_recess",
        bucket: str = "struct",
    ) -> None:
        """Breaks macro walls into crisp beveled 3D architectural cladding panels (ZERO bare slabs!)."""
        ox, oy, oz = center
        n_cols = max(1, n_cols)
        n_rows = max(1, n_rows)
        pw = (length - gap * (n_cols + 1)) / n_cols
        ph = (height - gap * (n_rows + 1)) / n_rows
        if facing in ("-Y", "+Y"):
            sgn = -1.0 if facing == "-Y" else 1.0
            self.box((ox, oy - sgn * thick * 0.30, oz), (length, thick * 0.60, height), seam_mat, bucket="raw")
            for ic in range(n_cols):
                px = ox - length * 0.5 + gap + pw * 0.5 + ic * (pw + gap)
                for ir in range(n_rows):
                    pz = oz - height * 0.5 + gap + ph * 0.5 + ir * (ph + gap)
                    self.chamfer_box((px, oy + sgn * thick * 0.14, pz), (pw, thick * 0.52, ph), cut=0.03, mat=mat, bucket=bucket, axis="Y")
        else:
            sgn = -1.0 if facing == "-X" else 1.0
            self.box((ox - sgn * thick * 0.30, oy, oz), (thick * 0.60, length, height), seam_mat, bucket="raw")
            for ic in range(n_cols):
                py = oy - length * 0.5 + gap + pw * 0.5 + ic * (pw + gap)
                for ir in range(n_rows):
                    pz = oz - height * 0.5 + gap + ph * 0.5 + ir * (ph + gap)
                    self.chamfer_box((ox + sgn * thick * 0.14, py, pz), (thick * 0.52, pw, ph), cut=0.03, mat=mat, bucket=bucket, axis="X")

    def add_wall_with_openings(
        self,
        origin: tuple[float, float, float],
        length: float,
        height: float,
        *,
        thick: float = WALL_T,
        facing: str = "-Y",
        openings: list[dict[str, Any]],
        wall_mat: str = "cdi_pearl_limestone",
        frame_mat: str = "cdi_slate_titanium",
        glass_mat: str | None = "cdi_glass_clear",
        emi_mat: str | None = "cdi_emi_warm",
        bucket: str = "monolith",
    ) -> None:
        """Builds an opaque thick architectural wall (`thick >= 0.28 m`) cleanly pierced by
        REAL open doorways (`kind='door'`) and framed windows (`kind='window'`).

        When `glass_mat=None` (Wave 5B Tier-3 Nanite-safe mode), windows remain 100% open with
        chamfered sills, mullions, transoms & upper architectural sun-louvers (ZERO glass shaders).

        Each opening dict: `{'pos': offset_along_wall, 'w': width, 'z0': bottom_z, 'z1': top_z, 'kind': 'door'|'window', 'mullions': 1}`
        """
        cx, cy, cz_base = origin
        rot_z = {"-Y": 0.0, "+Y": math.pi, "+X": math.pi * 0.5, "-X": -math.pi * 0.5}[facing]
        self.push_xform(Matrix.Translation(Vector((cx, cy, cz_base))) @ Matrix.Rotation(rot_z, 4, "Z"))

        half_l = length * 0.5
        ops = sorted(openings, key=lambda o: o["pos"] - o["w"] * 0.5)
        cursor = -half_l

        for op in ops:
            x0 = max(-half_l, op["pos"] - op["w"] * 0.5)
            x1 = min(half_l, op["pos"] + op["w"] * 0.5)
            z0 = max(0.0, op.get("z0", 0.0))
            z1 = min(height, op.get("z1", 3.0))
            kind = op.get("kind", "door")

            # Solid wall pier to the left of opening
            if x0 - cursor > 0.08:
                pw = x0 - cursor
                self.box((cursor + pw * 0.5, 0.0, height * 0.5), (pw, thick, height), wall_mat, bucket=bucket)

            ow = x1 - x0
            omid = 0.5 * (x0 + x1)
            # Spandrel wall below opening (windows)
            if z0 > 0.04:
                self.box((omid, 0.0, z0 * 0.5), (ow + 0.04, thick, z0), wall_mat, bucket=bucket)
                self.chamfer_box((omid, -0.02, z0 + 0.03), (ow + 0.16, thick + 0.12, 0.08), cut=0.015, mat=frame_mat, bucket="mech")
            # Header lintel above opening
            if height - z1 > 0.04:
                hh = height - z1
                self.box((omid, 0.0, z1 + hh * 0.5), (ow + 0.04, thick, hh), wall_mat, bucket=bucket)

            # Deep chamfered architectural surround jambs & header (NEVER blocks opening!)
            jamb_w = 0.11
            self.chamfer_box((x0 + jamb_w * 0.4, 0.0, 0.5 * (z0 + z1)), (jamb_w, thick + 0.10, z1 - z0), cut=0.02, mat=frame_mat, bucket="mech")
            self.chamfer_box((x1 - jamb_w * 0.4, 0.0, 0.5 * (z0 + z1)), (jamb_w, thick + 0.10, z1 - z0), cut=0.02, mat=frame_mat, bucket="mech")
            self.chamfer_box((omid, 0.0, z1 - 0.06), (ow + 0.08, thick + 0.12, 0.14), cut=0.02, mat=frame_mat, bucket="mech")

            if kind == "door":
                # Flush metallic threshold plate (walkable, zero trip!) + warm overhead portal cove light
                self.box((omid, 0.0, 0.012), (ow - 0.10, thick + 0.08, 0.024), frame_mat, bucket="fine")
                if emi_mat:
                    self.box((omid, -thick * 0.48, z1 + 0.04), (ow - 0.16, 0.05, 0.055), emi_mat, bucket="raw")
                    self.box((omid, +thick * 0.48, z1 - 0.14), (ow - 0.24, 0.05, 0.045), emi_mat, bucket="raw")
            elif kind == "window":
                # Optional architectural pane (omitted when glass_mat is None for 100% opaque Nanite safety!)
                if glass_mat:
                    self.box((omid, 0.0, 0.5 * (z0 + z1)), (ow - 0.16, 0.045, z1 - z0 - 0.14), glass_mat, bucket="raw")
                else:
                    # Open Nanite-safe architectural top sun-louver transom slats + recessed sill reveal
                    win_h = z1 - z0
                    if win_h >= 1.4:
                        for li in range(3):
                            lz = z1 - 0.18 - li * 0.11
                            self.box((omid, -0.02, lz), (ow - 0.18, thick * 0.46, 0.024), frame_mat, bucket="fine", rot=(math.radians(24.0), 0.0, 0.0))
                n_mul = int(op.get("mullions", 1))
                for mi in range(1, n_mul + 1):
                    mx = x0 + ow * mi / (n_mul + 1)
                    self.box((mx, 0.0, 0.5 * (z0 + z1)), (0.065, thick * 0.55, z1 - z0 - 0.10), frame_mat, bucket="mech")
                if op.get("transom_z"):
                    tz = float(op["transom_z"])
                    if z0 + 0.2 < tz < z1 - 0.2:
                        self.box((omid, 0.0, tz), (ow - 0.12, thick * 0.52, 0.065), frame_mat, bucket="mech")

            cursor = x1

        # Solid wall pier to the right of last opening
        if half_l - cursor > 0.08:
            pw = half_l - cursor
            self.box((cursor + pw * 0.5, 0.0, height * 0.5), (pw, thick, height), wall_mat, bucket=bucket)

        self.pop_xform()

    def add_walkable_stair_flight(
        self,
        start_xy: tuple[float, float],
        z0: float,
        z1: float,
        run_len: float,
        width: float,
        *,
        rot_z_deg: float = 0.0,
        tread_mat: str = "cdi_terrazzo_light",
        stringer_mat: str = "cdi_slate_titanium",
        rail_mat: str = "cdi_bronze_louver",
        glass_rail: bool = True,
        emi_mat: str = "cdi_emi_warm",
        rail_left: bool = True,
        rail_right: bool = True,
        n_steps: int | None = None,
    ) -> None:
        """Builds a compliant, ultra-crisp walkable staircase (`width >= 2.0 m`, rise/run compliant)
        climbing along local `+Y` from `(0, 0, z0)` to `(0, run_len, z1)`."""
        rise = z1 - z0
        if n_steps is None:
            n_steps = max(4, int(round(abs(rise) / 0.20)))
        step_h = rise / n_steps
        step_d = run_len / n_steps

        self.push_xform(
            Matrix.Translation(Vector((start_xy[0], start_xy[1], z0)))
            @ Matrix.Rotation(math.radians(rot_z_deg), 4, "Z")
        )

        # Twin chamfered structural side stringer beams
        for sgn in (-1.0, 1.0):
            sx = sgn * (width * 0.5 + 0.07)
            self.beam((sx, 0.0, -0.08), (sx, run_len, rise - 0.08), 0.14, 0.34, stringer_mat, bucket="struct")
        # Central underside spine beam for wide architectural flights
        if width >= 2.0:
            self.beam((0.0, 0.10, -0.14), (0.0, run_len - 0.08, rise - 0.14), 0.22, 0.26, stringer_mat, bucket="struct")

        # Individual solid beveled treads + closed risers + recessed LED step nosing strips
        for i in range(n_steps):
            ty = (i + 0.5) * step_d
            tz_top = (i + 1) * step_h
            self.chamfer_box((0.0, ty, tz_top - 0.045), (width, step_d + 0.04, 0.09), cut=0.012, mat=tread_mat, bucket="plate")
            # Riser plate preventing see-through gaps
            self.box((0.0, i * step_d + 0.02, tz_top - step_h * 0.5 - 0.02), (width - 0.02, 0.04, step_h), stringer_mat, bucket="mech")
            if emi_mat:
                self.box((0.0, i * step_d - 0.008, tz_top - 0.032), (width - 0.18, 0.022, 0.020), emi_mat, bucket="raw")

        # Sleek architectural handrails + optional frameless glass balustrade panels
        rail_h = 1.04
        for sgn, enabled in ((-1.0, rail_left), (+1.0, rail_right)):
            if not enabled:
                continue
            rx = sgn * (width * 0.5 + 0.07)
            self.tube((rx, 0.04, rail_h), (rx, run_len - 0.02, rise + rail_h), 0.032, rail_mat, segs=10, bucket="smooth")
            self.tube((rx, 0.04, rail_h - 0.18), (rx, run_len - 0.02, rise + rail_h - 0.18), 0.016, stringer_mat, segs=8, bucket="smooth")
            n_posts = max(3, int(round(run_len / 1.35)) + 1)
            for pi in range(n_posts):
                t = pi / max(1, n_posts - 1)
                py = t * run_len
                pz = t * rise
                self.box((rx, py, pz + rail_h * 0.5), (0.048, 0.048, rail_h), stringer_mat, bucket="mech")
            if glass_rail:
                # Sloped glass panel ribbon along stringer
                p0 = Vector((rx - sgn * 0.02, 0.08, 0.14))
                p1 = Vector((rx - sgn * 0.02, run_len - 0.06, rise + 0.14))
                p2 = Vector((rx - sgn * 0.02, run_len - 0.06, rise + rail_h - 0.10))
                p3 = Vector((rx - sgn * 0.02, 0.08, rail_h - 0.10))
                bm_r = self._bm("raw")
                m = self.xform
                vs_a = [bm_r.verts.new(m @ (p + Vector((0.015, 0, 0)))) for p in (p0, p1, p2, p3)]
                vs_b = [bm_r.verts.new(m @ (p - Vector((0.015, 0, 0)))) for p in (p0, p1, p2, p3)]
                faces = []
                for quad in (vs_a, list(reversed(vs_b))):
                    try:
                        faces.append(bm_r.faces.new(quad))
                    except ValueError:
                        pass
                self._tag(faces, "cdi_glass_clear")
            else:
                # Open Nanite-safe horizontal stainless tension-cable guard rails (ZERO glass!)
                for h_cable in (0.34, 0.58):
                    self.tube((rx, 0.04, h_cable), (rx, run_len - 0.02, rise + h_cable), 0.011, "mk_chrome", segs=8, bucket="smooth")

        self.pop_xform()

    def add_curved_stair_flight(
        self,
        center_xy: tuple[float, float],
        r_inner: float,
        r_outer: float,
        ang_start_deg: float,
        ang_end_deg: float,
        z0: float,
        z1: float,
        *,
        n_steps: int = 20,
        tread_mat: str = "cdi_ivory_trim",
        stringer_mat: str = "cdi_pearl_titanium",
        rail_mat: str = "cdi_bronze_louver",
        emi_mat: str = "cdi_emi_warm",
    ) -> None:
        """Sculptural sweeping curved staircase (`r_outer - r_inner >= 2.2 m`) for cylindrical rotunda lobbies!"""
        cx, cy = center_xy
        rise = z1 - z0
        step_h = rise / n_steps
        a0 = math.radians(ang_start_deg)
        a1 = math.radians(ang_end_deg)
        da = (a1 - a0) / n_steps
        r_mid = 0.5 * (r_inner + r_outer)
        step_w = r_outer - r_inner

        prev_in = None
        prev_out = None
        for i in range(n_steps):
            ang = a0 + (i + 0.5) * da
            tz = z0 + (i + 1) * step_h
            arc_d = abs(da) * r_outer + 0.05
            sx = cx + math.cos(ang) * r_mid
            sy = cy + math.sin(ang) * r_mid
            self.chamfer_box(
                (sx, sy, tz - 0.055),
                (step_w, arc_d, 0.11),
                cut=0.015, mat=tread_mat, bucket="plate",
                rot=(0.0, 0.0, ang),
            )
            if emi_mat:
                self.box(
                    (sx, sy, tz - 0.11),
                    (step_w - 0.25, 0.05, 0.03),
                    emi_mat, bucket="raw", rot=(0.0, 0.0, ang),
                )
            p_in = (cx + math.cos(ang) * r_inner, cy + math.sin(ang) * r_inner, tz + 1.02)
            p_out = (cx + math.cos(ang) * r_outer, cy + math.sin(ang) * r_outer, tz + 1.02)
            if i % 3 == 0 or i == n_steps - 1:
                self.box((p_in[0], p_in[1], tz + 0.50), (0.05, 0.05, 1.04), stringer_mat, bucket="mech")
                self.box((p_out[0], p_out[1], tz + 0.50), (0.05, 0.05, 1.04), stringer_mat, bucket="mech")
            if prev_in is not None:
                self.tube(prev_in, p_in, 0.032, rail_mat, segs=8, bucket="smooth")
                self.tube(prev_out, p_out, 0.032, rail_mat, segs=8, bucket="smooth")
                # Curved lower stringer chord
                self.beam((prev_in[0], prev_in[1], prev_in[2] - 1.15), (p_in[0], p_in[1], p_in[2] - 1.15), 0.14, 0.30, stringer_mat, bucket="struct")
                self.beam((prev_out[0], prev_out[1], prev_out[2] - 1.15), (p_out[0], p_out[1], p_out[2] - 1.15), 0.14, 0.30, stringer_mat, bucket="struct")
            prev_in, prev_out = p_in, p_out

    def add_escalator_flight(
        self,
        start_xy: tuple[float, float],
        z0: float,
        z1: float,
        run_len: float,
        width: float = 2.0,
        *,
        rot_z_deg: float = 0.0,
        emi_mat: str = "cdi_emi_cyan",
        glass_balustrade: bool = True,
    ) -> None:
        """Hyper-detailed sci-fi transit escalator flight with brushed steel comb plates,
        ribbed steps, illuminated cyan skirt rails, smoked glass or opaque tension balustrades & black handrails."""
        rise = z1 - z0
        n_steps = max(14, int(round(abs(rise) / 0.20)))
        step_h = rise / n_steps
        step_d = run_len / n_steps

        self.push_xform(
            Matrix.Translation(Vector((start_xy[0], start_xy[1], z0)))
            @ Matrix.Rotation(math.radians(rot_z_deg), 4, "Z")
        )

        # Bottom & top brushed-steel mechanical comb-plate landing decks
        self.chamfer_box((0.0, -0.45, 0.025), (width + 0.44, 0.90, 0.06), cut=0.015, mat="cdi_slate_titanium", bucket="plate")
        self.chamfer_box((0.0, run_len + 0.45, rise - 0.025), (width + 0.44, 0.90, 0.06), cut=0.015, mat="cdi_slate_titanium", bucket="plate")

        # Heavy enclosed underside structural escalator truss body
        self.beam((0.0, -0.15, -0.42), (0.0, run_len + 0.15, rise - 0.42), width + 0.36, 0.72, "cdi_gunmetal_diagrid", bucket="struct")

        # Individual metallic escalator treads with high-contrast amber safety edge bands
        for i in range(n_steps):
            ty = (i + 0.5) * step_d
            tz = (i + 1) * step_h
            self.box((0.0, ty, tz - 0.04), (width - 0.08, step_d + 0.02, 0.08), "cdi_slate_titanium", bucket="mech")
            self.box((0.0, i * step_d + 0.02, tz - 0.005), (width - 0.12, 0.032, 0.018), "mk_hazard_yellow", bucket="fine")

        # Side brushed-steel skirt panels, cyan LED strips, balustrades & black handrails
        for sgn in (-1.0, 1.0):
            sx = sgn * (width * 0.5 + 0.12)
            self.beam((sx, -0.50, 0.12), (sx, run_len + 0.50, rise + 0.12), 0.22, 0.48, "cdi_pearl_titanium", bucket="struct")
            self.beam((sx - sgn * 0.11, -0.35, 0.28), (sx - sgn * 0.11, run_len + 0.35, rise + 0.28), 0.028, 0.045, emi_mat, bucket="raw")
            # Moving black rubber oval handrail capping balustrade
            self.beam((sx, -0.55, 1.06), (sx, run_len + 0.55, rise + 1.06), 0.11, 0.065, "cdi_dark_recess", bucket="plate")
            if glass_balustrade:
                # Clear glass balustrade ribbon
                bm_r = self._bm("raw")
                m = self.xform
                pts = [
                    Vector((sx, -0.42, 0.32)),
                    Vector((sx, run_len + 0.42, rise + 0.32)),
                    Vector((sx, run_len + 0.42, rise + 1.02)),
                    Vector((sx, -0.42, 1.02)),
                ]
                va = [bm_r.verts.new(m @ (p + Vector((0.016, 0, 0)))) for p in pts]
                vb = [bm_r.verts.new(m @ (p - Vector((0.016, 0, 0)))) for p in pts]
                faces = []
                for q in (va, list(reversed(vb))):
                    try:
                        faces.append(bm_r.faces.new(q))
                    except ValueError:
                        pass
                self._tag(faces, "cdi_glass_clear")
            else:
                # 100% Opaque Nanite-safe stainless tension rails + machined intermediate stanchions (ZERO glass!)
                for h_cable in (0.50, 0.72, 0.90):
                    self.tube((sx, -0.42, h_cable), (sx, run_len + 0.42, rise + h_cable), 0.012, "mk_chrome", segs=8, bucket="smooth")
                n_stanch = max(4, int(round(run_len / 1.4)) + 1)
                for si in range(n_stanch):
                    t = si / max(1, n_stanch - 1)
                    sy_p = -0.35 + t * (run_len + 0.70)
                    sz_p = t * rise
                    self.chamfer_box((sx, sy_p, sz_p + 0.68), (0.048, 0.062, 0.72), cut=0.008, mat="cdi_slate_titanium", bucket="mech")

        self.pop_xform()

    def add_bar_stool(
        self,
        pos: tuple[float, float, float],
        *,
        industrial: bool = False,
    ) -> None:
        """Sculpted swivel sci-fi bar/diner stool with foot ring, pedestal & plush contoured seat."""
        x, y, z = pos
        base_mat = "cdi_tenement_steel" if industrial else "cdi_gunmetal_diagrid"
        trim_mat = "mk_chrome" if industrial else "cdi_bronze_louver"
        seat_mat = "mk_accent_red" if industrial else "mk_upholstery"
        self.cylinder((x, y, z + 0.025), 0.22, 0.05, base_mat, segs=14, bucket="plate")
        self.cylinder((x, y, z + 0.38), 0.042, 0.70, trim_mat, segs=12, bucket="smooth")
        self.ring((x, y, z + 0.24), 0.19, 0.168, 0.024, trim_mat, segs=16, bucket="fine")
        self.cylinder((x, y, z + 0.74), 0.195, 0.075, trim_mat, segs=16, bucket="plate")
        self.cylinder((x, y, z + 0.79), 0.185, 0.065, seat_mat, segs=16, bucket="smooth")

    def add_display_case(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float] = (2.6, 1.1, 1.35),
        *,
        rot_z_deg: float = 0.0,
        emi_mat: str = "cdi_emi_cyan",
        artifact_kind: str = "stasis",
        open_hood: bool = False,
    ) -> None:
        """Illuminated tech-boutique showcase plinth displaying sci-fi hardware inside.
        When `open_hood=True` (Wave 5B Tier-3 Nanite mode), replaces glass panes with an open
        cantilevered titanium & chrome display frame + downlight canopy bar (ZERO glass!)."""
        w, d, h = size
        self.push_xform(Matrix.Translation(Vector(center)) @ Matrix.Rotation(math.radians(rot_z_deg), 4, "Z"))
        plinth_h = h * 0.56
        # Sleek brushed pearl-titanium plinth base with glowing base cove
        self.chamfer_box((0.0, 0.0, 0.06), (w - 0.12, d - 0.12, 0.12), cut=0.04, mat="cdi_gunmetal_diagrid", bucket="heavy")
        self.box((0.0, 0.0, 0.125), (w - 0.18, d - 0.18, 0.026), emi_mat, bucket="raw")
        self.chamfer_box((0.0, 0.0, plinth_h * 0.5 + 0.06), (w, d, plinth_h - 0.12), cut=0.04, mat="cdi_clinic_ceramic", bucket="plate")
        self.box((0.0, 0.0, plinth_h + 0.02), (w - 0.08, d - 0.08, 0.03), "cdi_terrazzo_dark", bucket="mech")
        self.box((0.0, 0.0, plinth_h + 0.042), (w - 0.24, d - 0.24, 0.014), emi_mat, bucket="raw")

        # Displayed merchandise inside showcase frame!
        if artifact_kind == "stasis":
            self.diplomatic_stasis_case((-w * 0.22, 0.0, plinth_h + 0.05), size=(0.72, 0.44, 0.34), rot=(0.0, 0.0, 0.25))
            self.diplomatic_stasis_case((+w * 0.24, 0.0, plinth_h + 0.05), size=(0.56, 0.38, 0.28), rot=(0.0, 0.0, -0.35))
        else:
            for ix, ox in enumerate((-w * 0.26, 0.0, +w * 0.26)):
                self.cylinder((ox, 0.0, plinth_h + 0.16), 0.15, 0.20, "cdi_slate_titanium", segs=14, bucket="mech")
                self.ring((ox, 0.0, plinth_h + 0.26), 0.16, 0.12, 0.035, "cdi_bronze_louver", segs=14, bucket="fine")
                self.sphere((ox, 0.0, plinth_h + 0.34), 0.075, emi_mat if ix == 1 else "cdi_pearl_titanium", u_segs=12, v_segs=10, bucket="smooth")

        gh = h - plinth_h
        gc = plinth_h + gh * 0.5
        if open_hood:
            # Open Nanite-safe titanium perimeter gallery frame + top micro-beam light canopy (ZERO glass!)
            for sx in (-1.0, 1.0):
                for sy in (-1.0, 1.0):
                    self.box((sx * (w * 0.48), sy * (d * 0.48), gc), (0.040, 0.040, gh + 0.02), "cdi_slate_titanium", bucket="mech")
                self.tube((sx * (w * 0.48), -d * 0.48, h), (sx * (w * 0.48), +d * 0.48, h), 0.018, "mk_chrome", segs=10, bucket="smooth")
                self.tube((sx * (w * 0.48), -d * 0.48, plinth_h + gh * 0.32), (sx * (w * 0.48), +d * 0.48, plinth_h + gh * 0.32), 0.008, "mk_chrome", segs=8, bucket="smooth")
            for sy in (-1.0, 1.0):
                self.tube((-w * 0.48, sy * (d * 0.48), h), (+w * 0.48, sy * (d * 0.48), h), 0.020, "cdi_slate_titanium", segs=10, bucket="smooth")
                self.tube((-w * 0.48, sy * (d * 0.48), plinth_h + gh * 0.32), (+w * 0.48, sy * (d * 0.48), plinth_h + gh * 0.32), 0.008, "mk_chrome", segs=8, bucket="smooth")
            self.chamfer_box((0.0, 0.0, h + 0.015), (w - 0.14, 0.14, 0.036), cut=0.008, mat="cdi_gunmetal_diagrid", bucket="fine")
            self.box((0.0, 0.0, h - 0.004), (w - 0.24, 0.06, 0.014), emi_mat, bucket="raw")
        else:
            # Crystal-clear frameless glass hood with slim corner titanium posts
            self.box((0.0, -d * 0.48, gc), (w - 0.06, 0.022, gh), "cdi_glass_clear", bucket="raw")
            self.box((0.0, +d * 0.48, gc), (w - 0.06, 0.022, gh), "cdi_glass_clear", bucket="raw")
            self.box((-w * 0.48, 0.0, gc), (0.022, d - 0.06, gh), "cdi_glass_clear", bucket="raw")
            self.box((+w * 0.48, 0.0, gc), (0.022, d - 0.06, gh), "cdi_glass_clear", bucket="raw")
            self.box((0.0, 0.0, h), (w - 0.04, d - 0.04, 0.022), "cdi_glass_clear", bucket="raw")
            for sx in (-1.0, 1.0):
                for sy in (-1.0, 1.0):
                    self.box((sx * (w * 0.48), sy * (d * 0.48), gc), (0.035, 0.035, gh + 0.02), "cdi_slate_titanium", bucket="fine")
        self.pop_xform()

    def add_planter_hedge(
        self,
        center: tuple[float, float, float],
        sx: float,
        sy: float,
        *,
        box_mat: str = "cdi_ivory_trim",
        trim_mat: str = "cdi_bronze_louver",
        emi_mat: str | None = "cdi_emi_warm",
    ) -> None:
        """Sleek architectural stone planter box with sculpted organic hedge foliage & uplight strip."""
        x, y, z = center
        self.chamfer_box((x, y, z + 0.30), (sx, sy, 0.60), cut=0.05, mat=box_mat, bucket="struct")
        self.box((x, y, z + 0.61), (sx + 0.06, sy + 0.06, 0.045), trim_mat, bucket="mech")
        self.box((x, y, z + 0.56), (sx - 0.28, sy - 0.28, 0.10), "mkl_soil_mulch", bucket="raw")
        self.chamfer_box((x, y, z + 0.80), (sx - 0.36, sy - 0.36, 0.42), cut=0.12, mat="cdi_planter_foliage", bucket="subd1")
        if emi_mat:
            self.box((x, y - sy * 0.505, z + 0.52), (sx * 0.76, 0.03, 0.04), emi_mat, bucket="raw")

    def add_window_bay(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        *,
        depth: float = 0.52,
        facing: str = "-Y",
        n_mullions: int = 2,
        visor_overhang: float = 0.48,
        glass_mat: str | None = "cdi_glass_smoked",
        frame_mat: str = "cdi_slate_titanium",
        visor_mat: str = "cdi_bronze_louver",
        add_louvers: bool = False,
    ) -> None:
        """Deep recessed exterior window bay with chamfered surround, mullions & cantilevered sun-brow.
        When `glass_mat=None`, uses 100% opaque Nanite-safe recessed dark shadow bay + architectural sun-louvers."""
        cx, cy, cz = center
        rot_z = {"-Y": 0.0, "+Y": math.pi, "+X": math.pi * 0.5, "-X": -math.pi * 0.5}[facing]
        self.push_xform(Matrix.Translation(Vector((cx, cy, cz))) @ Matrix.Rotation(rot_z, 4, "Z"))
        hw, hh = width * 0.5, height * 0.5
        self.box((0.0, -depth * 0.14, hh + 0.08), (width + 0.26, depth + 0.14, 0.16), frame_mat, bucket="struct")
        self.box((0.0, -depth * 0.20, -hh - 0.08), (width + 0.30, depth + 0.20, 0.16), visor_mat, bucket="struct")
        for sx in (-1.0, 1.0):
            self.box((sx * (hw + 0.08), -depth * 0.14, 0.0), (0.16, depth + 0.12, height + 0.16), frame_mat, bucket="struct")
        if glass_mat:
            self.box((0.0, depth * 0.22, 0.0), (width - 0.06, 0.06, height - 0.06), glass_mat, bucket="raw")
        else:
            # Opaque recessed shadow cavity + warm interior header reveal + louver slats (ZERO glass!)
            self.box((0.0, depth * 0.24, 0.0), (width - 0.08, 0.06, height - 0.08), "cdi_dark_recess", bucket="plate")
            self.box((0.0, depth * 0.16, hh - 0.12), (width - 0.24, 0.04, 0.055), "cdi_emi_warm", bucket="raw")
            n_slats = max(3, int(round(height / 0.42)))
            self.louver_slats((0.0, 0.02, 0.0), width=width - 0.14, height=height - 0.22, depth=0.14, count=n_slats, angle_deg=26.0, mat=visor_mat)
        for mi in range(1, n_mullions + 1):
            mx = -hw + width * mi / (n_mullions + 1)
            self.box((mx, depth * 0.06, 0.0), (0.085, 0.22, height), frame_mat, bucket="mech")
        if visor_overhang > 0.05:
            self.chamfer_box(
                (0.0, -visor_overhang * 0.48, hh + 0.20),
                (width + 0.42, visor_overhang, 0.14),
                cut=0.04, mat=visor_mat, bucket="struct",
                rot=(math.radians(-10.0), 0.0, 0.0),
            )
        if add_louvers and height >= 1.5 and glass_mat:
            self.louver_slats((0.0, -0.04, hh * 0.62), width=width - 0.14, height=height * 0.26, depth=0.16, count=3, angle_deg=24.0, mat=visor_mat)
        self.pop_xform()

    def add_opaque_tension_balustrade(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        *,
        height: float = 1.04,
        post_mat: str = "cdi_slate_titanium",
        rail_mat: str = "cdi_bronze_louver",
        cable_mat: str = "mk_chrome",
        emi_mat: str | None = None,
    ) -> None:
        """100% Opaque Nanite-safe architectural balcony balustrade w/ base curb, machined posts,
        3 horizontal tensioned stainless cables & profiled handrail (ZERO glass shaders!)."""
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        L = d.length
        if L < 0.18:
            return
        mid = (v0 + v1) * 0.5
        ang = math.atan2(d.y, d.x)
        self.push_xform(Matrix.Translation(mid) @ Matrix.Rotation(ang, 4, "Z"))
        self.chamfer_box((0.0, 0.0, 0.055), (L, 0.11, 0.11), cut=0.014, mat=post_mat, bucket="mech")
        self.tube((-L * 0.5, 0.0, height), (+L * 0.5, 0.0, height), 0.032, rail_mat, segs=12, bucket="smooth")
        for hc in (0.28, 0.52, 0.76):
            self.tube((-L * 0.5, 0.0, hc), (+L * 0.5, 0.0, hc), 0.010, cable_mat, segs=8, bucket="smooth")
        n_posts = max(2, int(round(L / 1.45)) + 1)
        for i in range(n_posts):
            px = -L * 0.5 + L * i / max(1, n_posts - 1)
            self.chamfer_box((px, 0.0, height * 0.5), (0.052, 0.068, height), cut=0.008, mat=post_mat, bucket="mech")
            self.cylinder((px, 0.0, height - 0.02), 0.022, 0.05, rail_mat, segs=10, bucket="fine")
        if emi_mat:
            self.box((0.0, 0.0, 0.115), (L - 0.10, 0.048, 0.024), emi_mat, bucket="raw")
        self.pop_xform()

    def sanitize_opaque_nanite_slots(
        self,
        *,
        slot_list: list[str] | None = None,
        slot_idx_map: dict[str, int] | None = None,
        remap: dict[str, str] | None = None,
        default_opaque: str = "cdi_slate_titanium",
    ) -> int:
        """Remaps any residual glass/translucent slot from kitbashed sub-parts onto 100% opaque
        Nanite-safe materials so exported Tier-3 GLBs pass `tier3_qa_gate --strict-glass` with 0 glass."""
        slots = slot_list if slot_list is not None else CDI_SLOTS
        sidx = slot_idx_map if slot_idx_map is not None else CDI_SLOT_IDX
        default_i = sidx[default_opaque]
        custom = remap or {}
        glass_idx_remap: dict[int, int] = {}
        for i, name in enumerate(slots):
            low = name.lower()
            is_glass = any(tok in low for tok in CDI_GLASS_TOKENS) or any(
                tok in low for tok in t3.FORBIDDEN_TRANSLUCENT_TOKENS
            )
            if not is_glass:
                continue
            if name in custom and custom[name] in sidx:
                glass_idx_remap[i] = sidx[custom[name]]
            elif "bio" in low:
                glass_idx_remap[i] = sidx.get("cdi_emi_cyan", default_i)
            elif "energy_amber" in low:
                glass_idx_remap[i] = sidx.get("cdi3_emi_cell_amber", sidx.get("cdi_emi_amber", default_i))
            elif "water" in low:
                glass_idx_remap[i] = sidx.get("cdi_emi_cyan", default_i)
            elif "smoked" in low or "dark_glass" in low or "dirty" in low:
                glass_idx_remap[i] = sidx.get("cdi_dark_recess", default_i)
            else:
                glass_idx_remap[i] = default_i
        replaced = 0
        if glass_idx_remap:
            for bm in self.buckets.values():
                for f in bm.faces:
                    new_i = glass_idx_remap.get(f.material_index)
                    if new_i is not None:
                        f.material_index = new_i
                        replaced += 1
        return replaced

    def _build_bucket_obj(self, bucket: str, bm: bmesh.types.BMesh, theme_mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(f"{self.name}_{bucket}")
        bm.to_mesh(mesh)
        bm.free()

        for slot_name in CDI_SLOTS:
            mesh.materials.append(theme_mats[slot_name])

        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)

        b_width, b_segs, angle_deg, subd_lvl = CDI_BUCKETS[bucket]
        if subd_lvl > 0:
            sub = obj.modifiers.new("Subsurf", "SUBSURF")
            sub.levels = subd_lvl
            sub.render_levels = subd_lvl
            sub.uv_smooth = "PRESERVE_CORNERS"
        if b_width > 0.0 and b_segs > 0:
            bev = obj.modifiers.new("Bevel", "BEVEL")
            bev.width = b_width
            bev.segments = b_segs
            bev.limit_method = "ANGLE"
            bev.angle_limit = math.radians(angle_deg)
            bev.harden_normals = False
            bev.use_clamp_overlap = True

        dg = bpy.context.evaluated_depsgraph_get()
        eval_obj = obj.evaluated_get(dg)
        eval_mesh = bpy.data.meshes.new_from_object(eval_obj)
        bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.meshes.remove(mesh)

        # World-scale box UV projection (1 m = 0.25 UV) for clean UE5 + glTF parity
        bm_uv = bmesh.new()
        bm_uv.from_mesh(eval_mesh)
        uv_layer = bm_uv.loops.layers.uv.verify()
        for f in bm_uv.faces:
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            for lp in f.loops:
                co = lp.vert.co
                if az >= ax and az >= ay:
                    lp[uv_layer].uv = (co.x * 0.25, co.y * 0.25)
                elif ax >= ay:
                    lp[uv_layer].uv = (co.y * 0.25, co.z * 0.25)
                else:
                    lp[uv_layer].uv = (co.x * 0.25, co.z * 0.25)
        bm_uv.to_mesh(eval_mesh)
        bm_uv.free()

        eval_mesh.polygons.foreach_set("use_smooth", [True] * len(eval_mesh.polygons))
        sharp_deg = angle_deg if b_width == 0.0 else max(angle_deg, 42.0)
        if hasattr(eval_mesh, "set_sharp_from_angle"):
            eval_mesh.set_sharp_from_angle(angle=math.radians(sharp_deg))

        out_obj = bpy.data.objects.new(f"{self.name}_{bucket}", eval_mesh)
        bpy.context.scene.collection.objects.link(out_obj)

        if bucket not in ("raw", "smooth", "subd1", "subd2"):
            try:
                wn = out_obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
                wn.keep_sharp = True
                wn.weight = 65
                wn.mode = "FACE_AREA"
                bpy.ops.object.select_all(action="DESELECT")
                out_obj.select_set(True)
                bpy.context.view_layer.objects.active = out_obj
                bpy.ops.object.modifier_apply(modifier=wn.name)
            except Exception:
                pass
        return out_obj

    def _build_atlas_obj(self, theme_mats: dict[str, bpy.types.Material]) -> bpy.types.Object | None:
        if not self.atlas_quads:
            return None
        bm = bmesh.new()
        uv_layer = bm.loops.layers.uv.verify()
        for pts, mat, (u0, v0, u1, v1) in self.atlas_quads:
            vs = [bm.verts.new(Vector(p)) for p in pts]
            try:
                f = bm.faces.new(vs)
                f.material_index = CDI_SLOT_IDX[mat]
                uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                for lp, uv in zip(f.loops, uvs):
                    lp[uv_layer].uv = uv
            except ValueError:
                pass
        mesh = bpy.data.meshes.new(f"{self.name}_atlas")
        bm.to_mesh(mesh)
        bm.free()
        for slot_name in CDI_SLOTS:
            mesh.materials.append(theme_mats[slot_name])
        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj

    def finish(self, theme_mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
        bucket_objs: list[bpy.types.Object] = []
        for bucket in sorted(self.buckets.keys()):
            bm = self.buckets[bucket]
            if len(bm.verts) == 0:
                bm.free()
                continue
            bucket_objs.append(self._build_bucket_obj(bucket, bm, theme_mats))
        self.buckets.clear()

        atlas_obj = self._build_atlas_obj(theme_mats)
        if atlas_obj is not None:
            bucket_objs.append(atlas_obj)

        if not bucket_objs:
            raise RuntimeError(f"CityDiversityBuilder '{self.name}' produced zero geometry")

        bpy.ops.object.select_all(action="DESELECT")
        for o in bucket_objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = bucket_objs[0]
        if len(bucket_objs) > 1:
            bpy.ops.object.join()

        joined = bpy.context.view_layer.objects.active
        mesh = joined.data

        # Blender 5.2.1-safe material slot compaction (read indices BEFORE materials.clear()!)
        orig_mat_indices = [0] * len(mesh.polygons)
        mesh.polygons.foreach_get("material_index", orig_mat_indices)
        used_indices = sorted(set(orig_mat_indices))
        remap = {old_i: new_i for new_i, old_i in enumerate(used_indices)}
        slot_keys = [CDI_SLOTS[i] for i in used_indices]

        mesh.materials.clear()
        for sk in slot_keys:
            mesh.materials.append(theme_mats[sk])
        mesh.polygons.foreach_set("material_index", [remap[i] for i in orig_mat_indices])
        mesh["mk_slot_keys"] = json.dumps(slot_keys)

        old_same = bpy.data.meshes.get(self.name)
        if old_same is not None and old_same != mesh:
            old_same.name = f"{self.name}_old"
        mesh.name = self.name
        mesh.use_fake_user = True
        mesh.calc_loop_triangles()

        bpy.data.objects.remove(joined, do_unlink=True)
        return mesh


# ===========================================================================
# GROUP A — 6 BRAND-NEW DIVERSE URBAN BUILDING SILHOUETTES
# ===========================================================================

# ---------------------------------------------------------------------------
# 1. `cdi_stepped_terrace_apartments_32m` (32×26×42m, Concord Civic Wealthy)
# ---------------------------------------------------------------------------
def build_cdi_stepped_terrace_apartments_32m(b: CityDiversityBuilder) -> None:
    """Asymmetric cantilevered luxury residential tower with deep private balconies, planted
    loggia ledges, bronze/titanium louver fins, smoked glass & open recessed ground lobby."""
    b.add_foundation_skirt(32.0, 26.0, mat="cdi_terrazzo_dark")

    # Ground podium floor deck (Z = 0.0) + warm inlaid lobby forecourt
    b.box((0.0, 0.0, -0.16), (32.0, 26.0, 0.32), "cdi_terrazzo_light", bucket="monolith")
    b.box((0.0, -9.2, 0.01), (12.4, 7.6, 0.02), "cdi_terrazzo_dark", bucket="raw")
    b.box((0.0, -12.6, 0.015), (6.0, 0.24, 0.02), "cdi_bronze_louver", bucket="fine")

    # Ground-floor enclosed rear podium core (Y in [-5.4 .. +13.0], Z = 0..4.2m) + open recessed lobby!
    b.box((0.0, +3.8, 2.1), (31.6, 18.2, 4.2), "cdi_pearl_limestone", bucket="monolith")
    # Flanking ground-floor side bays enclosing the recessed open lobby (X < -6.2 and X > +6.2)
    for sx in (-1.0, 1.0):
        b.box((sx * 11.1, -9.1, 2.1), (9.6, 7.4, 4.2), "cdi_pearl_limestone", bucket="monolith")
        b.add_paneled_facade((sx * 11.1, -12.92, 2.1), 9.0, 3.8, facing="-Y", n_cols=3, n_rows=1, mat="cdi_ivory_trim")
        b.add_window_bay((sx * 11.1, -12.88, 2.15), 5.6, 2.7, facing="-Y", n_mullions=2, visor_overhang=0.45,
                         glass_mat=None, frame_mat="cdi_bronze_louver", visor_mat="cdi_ivory_trim")
        # Side colonnade planter boxes flanking the lobby entrance
        b.add_planter_hedge((sx * 6.8, -11.4, 0.0), 1.6, 2.6, box_mat="cdi_ivory_trim", trim_mat="cdi_bronze_louver")

    # Open recessed ground-floor entrance lobby wall at Y = -11.8 m (4.8m wide × 3.8m tall OPEN portal!)
    b.add_wall_with_openings(
        (0.0, -11.8, 0.0), 12.6, 4.2, thick=WALL_T, facing="-Y",
        openings=[
            {"pos": -4.4, "w": 3.0, "z0": 0.45, "z1": 3.6, "kind": "window", "mullions": 1},
            {"pos":  0.0, "w": 4.8, "z0": 0.0,  "z1": 3.8, "kind": "door"},
            {"pos": +4.4, "w": 3.0, "z0": 0.45, "z1": 3.6, "kind": "window", "mullions": 1},
        ],
        wall_mat="cdi_ivory_trim", frame_mat="cdi_bronze_louver", glass_mat=None, emi_mat="cdi_emi_warm",
    )
    # Recessed lobby warm cedar ceiling soffit + furnished lobby visible straight off the street!
    b.box((0.0, -8.8, 4.08), (12.4, 6.8, 0.24), "cdi_cedar_soffit", bucket="struct")
    b.box((0.0, -13.2, 4.45), (14.4, 3.0, 0.42), "cdi_ivory_trim", bucket="monolith")
    b.box((0.0, -13.2, 4.22), (13.6, 2.6, 0.08), "cdi_cedar_soffit", bucket="plate")
    b.box((0.0, -14.66, 4.35), (12.8, 0.08, 0.09), "cdi_emi_warm", bucket="raw")
    b.atlas_quad((0.0, -14.72, 4.52), 4.2, 0.66, atlas="signage", region="hydro_dome_a", facing="-Y")
    # Furnished real walkable interior inside the open entrance lobby!
    b.include_part(mkl.build_mkl_curved_reception_counter_4m, loc=(0.0, -6.8, 0.0), scale=0.92)
    b.include_part(mkl.build_mkl_lounge_sofa_curved, loc=(-4.0, -8.8, 0.0), rot_deg=(0.0, 0.0, 36.0), scale=0.88)
    b.include_part(mkl.build_mkl_potted_palm_planter, loc=(+4.4, -9.2, 0.0), scale=0.95)
    b.include_part(mkl.build_mkl_ring_chandelier_4m, loc=(0.0, -9.0, 3.96), scale=0.72)

    # Podium Upper Band (Floors 2-3: Z = 4.2..12.0m, full 31.6×25.2m with cantilevered bronze balcony ribbons)
    b.box((0.0, 0.0, 8.1), (30.8, 24.4, 7.8), "cdi_pearl_limestone", bucket="mega")
    for fz in (4.35, 8.20, 12.05):
        # Sweeping wrap-around ivory architectural balcony slabs with warm cedar underside soffits
        b.chamfer_box((0.0, -0.4, fz), (32.4, 26.2, 0.48), cut=0.45, mat="cdi_ivory_trim", bucket="monolith")
        b.box((0.0, -0.4, fz - 0.25), (31.6, 25.4, 0.06), "cdi_cedar_soffit", bucket="raw")
        if fz < 12.0:
            # 100% Opaque Nanite-safe bronze & chrome tension-cable balcony balustrades + deep recessed window shadow bay
            b.add_opaque_tension_balustrade((-15.6, -13.35, fz + 0.24), (+15.6, -13.35, fz + 0.24), height=1.04, post_mat="cdi_slate_titanium", rail_mat="cdi_bronze_louver", emi_mat="cdi_emi_warm")
            b.box((0.0, -12.18, fz + 2.05), (28.8, 0.14, 3.15), "cdi_dark_recess", bucket="plate")
            b.box((0.0, -12.24, fz + 3.45), (27.6, 0.04, 0.06), "cdi_emi_warm", bucket="raw")
            # Rhythmic vertical bronze privacy louver screens
            for lx in (-13.0, -7.8, -2.6, +2.6, +7.8, +13.0):
                for fi in range(4):
                    b.box((lx + fi * 0.24, -12.95, fz + 2.05), (0.07, 0.52, 3.35), "cdi_bronze_louver", bucket="mech")

    # Asymmetric Stepped Cantilevered Residential Wings (Z = 12.0 .. 42.0m — dramatic silhouette!)
    # Tier specs: (cx, cy, w, d, z0, z1, has_garden_ledge, cantilever_dir_x)
    tiers = [
        # Lower-East Garden Terrace Wing (Z = 12..24m)
        (+6.2, +0.4, 18.2, 22.8, 12.2, 24.2, True, +1),
        # Lower-West Cantilevered Tower Core (Z = 12..26m, jutting 1.6m West!)
        (-7.4, -0.8, 17.6, 23.6, 12.2, 26.2, False, -1),
        # Mid-Stepped Cantilever Shift East (Z = 24..34m, bold dramatic architectural shift!)
        (-2.2, +0.6, 20.4, 21.0, 26.2, 34.4, True, 0),
        # Upper Penthouse Crown Loft (Z = 34.4..41.2m, recessed panoramic loggia!)
        (-5.6, +1.0, 13.8, 17.4, 34.4, 41.2, True, -1),
    ]
    for cx, cy, tw, td, z0, z1, has_garden, cdir in tiers:
        th = z1 - z0
        n_fl = max(1, int(round(th / 4.0)))
        fl_h = th / n_fl
        # Solid inner architectural residential core (slightly inset to create deep 1.8m balconies!)
        b.box((cx, cy, z0 + th * 0.5), (tw - 2.6, td - 2.6, th - 0.12), "cdi_pearl_limestone", bucket="mega")
        # Full-height opaque recessed dark-slate architectural aperture bands on all 4 facades (ZERO translucent glass!)
        b.box((cx, cy - td * 0.5 + 1.26, z0 + th * 0.5), (tw - 3.6, 0.14, th - 0.8), "cdi_dark_recess", bucket="plate")
        b.box((cx, cy + td * 0.5 - 1.26, z0 + th * 0.5), (tw - 3.6, 0.14, th - 0.8), "cdi_dark_recess", bucket="plate")
        b.box((cx - tw * 0.5 + 1.26, cy, z0 + th * 0.5), (0.14, td - 3.6, th - 0.8), "cdi_dark_recess", bucket="plate")
        b.box((cx + tw * 0.5 - 1.26, cy, z0 + th * 0.5), (0.14, td - 3.6, th - 0.8), "cdi_dark_recess", bucket="plate")

        # Vertical sculptural limestone corner shear fins + warm bronze louver mullions
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                b.chamfer_box(
                    (cx + sx * (tw * 0.5 - 0.55), cy + sy * (td * 0.5 - 0.55), z0 + th * 0.5),
                    (1.15, 1.15, th), cut=0.14, mat="cdi_ivory_trim", bucket="monolith",
                )
        # Floor balcony slabs, opaque tension railings, bronze sun-louver clusters & warm soffit lights
        for fi in range(n_fl + 1):
            fz = z0 + fi * fl_h
            b.chamfer_box((cx, cy, fz), (tw + 0.5, td + 0.5, 0.42), cut=0.38, mat="cdi_ivory_trim", bucket="monolith")
            b.box((cx, cy, fz - 0.22), (tw - 0.2, td - 0.2, 0.05), "cdi_cedar_soffit", bucket="raw")
            if fi < n_fl:
                # 100% Opaque tension-cable balcony guards + bronze rail
                b.add_opaque_tension_balustrade(
                    (cx - tw * 0.5 + 0.6, cy - td * 0.5 - 0.15, fz + 0.22),
                    (cx + tw * 0.5 - 0.6, cy - td * 0.5 - 0.15, fz + 0.22),
                    height=1.02, post_mat="cdi_slate_titanium", rail_mat="cdi_bronze_louver",
                )
                b.box((cx, cy - td * 0.5 + 0.15, fz + fl_h - 0.26), (tw - 3.2, 0.06, 0.05), "cdi_emi_warm", bucket="raw")
                # Vertical architectural bronze sun-breaker fins on alternating bays
                n_fins = max(3, int(tw / 4.2))
                for k in range(n_fins):
                    fx = cx - tw * 0.38 + k * (tw * 0.76 / max(1, n_fins - 1))
                    for sub in range(3):
                        b.box((fx + sub * 0.22, cy - td * 0.5 + 0.12, fz + fl_h * 0.5), (0.06, 0.48, fl_h - 0.45), "cdi_bronze_louver", bucket="mech")

        if has_garden:
            # Planted sky-terrace architectural loggia ledges + sculpted bonsai/terrace trees!
            b.add_planter_hedge((cx + (2.6 if cdir >= 0 else -1.8), cy - td * 0.5 + 1.1, z1 + 0.22), tw * 0.58, 1.75, box_mat="cdi_ivory_trim")
            b.include_part(mkf.build_mkf_sculpted_planter_tree, loc=(cx + tw * 0.28, cy - td * 0.25, z1 + 0.22), scale=0.92)

    # Planted East Roof Terrace Garden (Z = 24.4m on the stepped East shoulder!)
    b.add_planter_hedge((+10.4, -4.0, 24.42), 5.6, 8.8, box_mat="cdi_ivory_trim")
    b.include_part(mkf.build_mkf_sculpted_planter_tree, loc=(+11.2, +4.2, 24.42), scale=1.08)
    b.include_part(mkl.build_mkl_atrium_planter_bench_4m, loc=(+10.2, -9.2, 24.42), scale=0.90)

    # Crown Architectural Pergola Canopy & Rooftop Solar Louver Array (Z = 41.2..42.4m)
    b.chamfer_box((-5.6, +1.0, 41.6), (14.6, 18.2, 0.36), cut=0.30, mat="cdi_bronze_louver", bucket="struct")
    for px in (-11.6, -8.6, -5.6, -2.6, +0.4):
        b.box((px, +1.0, 42.05), (0.24, 17.4, 0.42), "cdi_slate_titanium", bucket="mech")
    b.include_part(mkl.build_mkl_rooftop_hvac_chiller_4m, loc=(-5.6, +5.4, 41.4), scale=0.82)

    # Wave 6C Tier-3 Upscale Civic Residential Detail Pass + Street-Corner Relief (ZERO glass!)
    add_tier3_stratified_building_dress(
        b, W=32.0, D=26.0, H=42.0, wealth_tier="upscale",
        portals=[(0.0, -11.8, 0.0, 4.8, 3.8)],
        column_bases=[(-6.2, -11.8, 0.0), (+6.2, -11.8, 0.0)],
        corner_wall_x=15.8, corner_wall_y=12.9, corner_height=12.0,
        mfd_tile="nav_starchart",
    )
    b.sanitize_opaque_nanite_slots(default_opaque="cdi_bronze_louver")


# ---------------------------------------------------------------------------
# 2. `cdi_cylindrical_atrium_tower_32m` (32×32×56m, Concord Civic Commercial)
# ---------------------------------------------------------------------------
def build_cdi_cylindrical_atrium_tower_32m(b: CityDiversityBuilder) -> None:
    """Sculpted cylindrical pearl-titanium & curved sapphire-glass office drum with spiral
    exterior ribs, rooftop orbital comms ring & soaring 2-floor open rotunda atrium lobby!"""
    # Deep circular foundation skirt (-4.0 .. 0.0m, R = 15.8 -> 15.2m)
    r_bot = [(math.cos(i * 2 * math.pi / 28) * 15.8, math.sin(i * 2 * math.pi / 28) * 15.8, FOUNDATION_DEPTH) for i in range(28)]
    r_top = [(math.cos(i * 2 * math.pi / 28) * 15.2, math.sin(i * 2 * math.pi / 28) * 15.2, -0.02) for i in range(28)]
    b.loft_rings([r_bot, r_top], mat="cdi_terrazzo_dark", bucket="mega", cap_start=True, cap_end=True)

    # Ground Rotunda Concourse Deck (Z = 0.0m) with concentric bronze & terrazzo inlays!
    b.cylinder((0.0, 0.0, -0.10), 15.2, 0.22, "cdi_terrazzo_light", segs=32, bucket="monolith")
    b.ring((0.0, 0.0, 0.014), 10.6, 9.4, 0.022, "cdi_terrazzo_dark", segs=32, bucket="raw")
    b.ring((0.0, 0.0, 0.018), 5.2, 4.9, 0.020, "cdi_bronze_louver", segs=32, bucket="fine")
    b.ring((0.0, 0.0, 0.016), 4.9, 0.2, 0.020, "cdi_terrazzo_dark", segs=24, bucket="raw")

    # SOARING DOUBLE-HEIGHT OPEN ROTUNDA ATRIUM LOBBY (Z = 0.0 .. 8.0m)!
    # 12 Monumental Perimeter Pearl-Titanium Colonnade Piers around R = 14.2m (leaving wide 6.2m portal open at -Y!)
    n_cols = 14
    for ci in range(n_cols):
        ang_deg = -90.0 + (ci + 0.5) * (360.0 / n_cols)
        # Keep the grand front -Y entrance portal wide open (ang near -90 deg -> +-22 deg!)
        if abs((ang_deg + 90.0 + 180.0) % 360.0 - 180.0) < 22.0:
            continue
        ang = math.radians(ang_deg)
        px, py = math.cos(ang) * 14.1, math.sin(ang) * 14.1
        b.chamfer_box((px, py, 4.0), (1.15, 0.85, 8.0), cut=0.14, mat="cdi_pearl_titanium", bucket="struct", rot=(0.0, 0.0, ang))
        # Recessed vertical bronze accent rib on exterior face of each pier
        b.box((math.cos(ang) * 14.72, math.sin(ang) * 14.72, 4.0), (0.14, 0.20, 7.6), "cdi_bronze_louver", bucket="mech", rot=(0.0, 0.0, ang))

    # Curved perimeter clear glass & solid rear core segments enclosing rotunda (leaving wide -Y portal OPEN!)
    for si in range(24):
        a0 = -90.0 + si * 15.0
        a_mid = a0 + 7.5
        diff_front = abs((a_mid + 90.0 + 180.0) % 360.0 - 180.0)
        if diff_front < 18.0:
            # OPEN 6.4m wide × 6.4m tall street entrance portal! Just add glowing overhead portal brow!
            continue
        is_rear = diff_front > 130.0
        ang = math.radians(a_mid)
        seg_w = 2.0 * 13.6 * math.sin(math.radians(7.5)) + 0.08
        if is_rear:
            b.box((math.cos(ang) * 13.5, math.sin(ang) * 13.5, 4.0), (0.42, seg_w, 8.0), "cdi_pearl_limestone", bucket="monolith", rot=(0.0, 0.0, ang))
        else:
            # Open Nanite-safe titanium colonnade mullions + upper architectural louver transoms (ZERO glass!)
            b.box((math.cos(ang) * 13.7, math.sin(ang) * 13.7, 7.35), (0.14, seg_w, 0.55), "cdi_slate_titanium", bucket="mech", rot=(0.0, 0.0, ang))
            b.box((math.cos(ang) * 13.7, math.sin(ang) * 13.7, 4.0), (0.10, 0.14, 7.6), "cdi_slate_titanium", bucket="mech", rot=(0.0, 0.0, ang))

    # Grand cantilevered front entrance canopy & signage framing the open rotunda portal (-Y)
    b.chamfer_box((0.0, -15.2, 6.45), (10.2, 3.8, 0.48), cut=0.45, mat="cdi_pearl_titanium", bucket="monolith")
    b.box((0.0, -17.08, 6.32), (8.6, 0.08, 0.09), "cdi_emi_cyan", bucket="raw")
    b.atlas_quad((0.0, -17.14, 6.56), 4.6, 0.72, atlas="signage", region="sector_07_transit", facing="-Y")

    # Circular Open Mezzanine Ring Gallery inside the Rotunda (Z = +4.0 m, R_in = 8.4m .. R_out = 13.4m)
    b.ring((0.0, 0.0, 3.84), 13.4, 8.4, 0.36, "cdi_ivory_trim", segs=32, bucket="monolith")
    # 100% Opaque Nanite-safe concentric stainless tension-cable rings + bronze top rail (ZERO glass!)
    for hr in (4.30, 4.58, 4.84):
        b.ring((0.0, 0.0, hr), 8.50, 8.45, 0.025, "mk_chrome", segs=32, bucket="fine")
    b.ring((0.0, 0.0, 5.08), 8.55, 8.40, 0.06, "cdi_bronze_louver", segs=32, bucket="mech")
    b.ring((0.0, 0.0, 3.68), 8.50, 8.38, 0.06, "cdi_emi_warm", segs=32, bucket="raw")

    # Sweeping Walkable Curved Grand Staircase (`2.6m` wide, Z = 0.0 -> +4.0m!) curving up East rotunda rim
    b.add_curved_stair_flight(
        (0.0, 0.0), r_inner=8.2, r_outer=10.8,
        ang_start_deg=-42.0, ang_end_deg=+52.0, z0=0.0, z1=4.0, n_steps=20,
        tread_mat="cdi_ivory_trim", stringer_mat="cdi_pearl_titanium", rail_mat="cdi_bronze_louver",
    )
    # Furnished Rotunda Atrium (visible right through the grand open portal & colonnade!)
    b.include_part(mkl.build_mkl_curved_reception_counter_4m, loc=(0.0, +4.2, 0.0), scale=1.05)
    b.include_part(mkl.build_mkl_holo_directory_kiosk, loc=(-4.6, -4.4, 0.0), rot_deg=(0.0, 0.0, 26.0), scale=1.0)
    b.include_part(mkl.build_mkl_potted_palm_planter, loc=(-6.4, +2.0, 0.0), scale=1.08)
    b.include_part(mkl.build_mkl_potted_palm_planter, loc=(+6.4, +5.2, 0.0), scale=1.02)
    b.include_part(mkl.build_mkl_ring_chandelier_4m, loc=(0.0, 0.0, 7.65), scale=1.45)

    # Rotunda Ceiling Ring Cap & Transition Collar (Z = 8.0 .. 9.2m)
    b.cylinder((0.0, 0.0, 8.45), 14.9, 1.0, "cdi_pearl_titanium", segs=32, bucket="mega")
    b.ring((0.0, 0.0, 8.98), 15.3, 13.6, 0.24, "cdi_bronze_louver", segs=32, bucket="struct")

    # MAIN SCULPTED CYLINDRICAL OFFICE DRUM (Stepped sleek circular tiers Z = 9.0 .. 49.5m!)
    drum_tiers = [
        (9.0,  26.0, 13.5, 4),   # Lower broad titanium-and-louver drum (4 floors)
        (26.0, 41.0, 12.1, 4),   # Mid stepped office drum w/ planted sky-ring terrace at Z=26m!
        (41.0, 49.5, 10.2, 2),   # Upper executive panoramic crown drum
    ]
    for z0, z1, rad, n_fl in drum_tiers:
        h = z1 - z0
        # 100% Opaque recessed dark architectural drum cladding + subtle floor cove reveal rings (ZERO glass!)
        b.cylinder((0.0, 0.0, z0 + h * 0.5), rad - 0.18, h - 0.2, "cdi_dark_recess", segs=36, bucket="plate")
        # Structural inner core shadow drum
        b.cylinder((0.0, 0.0, z0 + h * 0.5), rad - 1.2, h - 0.3, "cdi_slate_titanium", segs=24, bucket="raw")
        # Horizontal projecting pearl-titanium sun-shade collar rings at every floor
        fl_h = h / n_fl
        for fi in range(n_fl + 1):
            fz = z0 + fi * fl_h
            b.ring((0.0, 0.0, fz), rad + 0.58, rad - 0.35, 0.42, "cdi_pearl_titanium", segs=36, bucket="struct")
            if fi == 0:
                b.ring((0.0, 0.0, fz - 0.24), rad + 0.42, rad + 0.22, 0.08, "cdi_emi_cyan", segs=36, bucket="raw")
            elif fi < n_fl:
                b.ring((0.0, 0.0, fz + fl_h * 0.78), rad - 0.06, rad - 0.16, 0.09, "cdi_emi_warm", segs=36, bucket="raw")
        # Fine vertical titanium curtain-wall mullions
        for mi in range(18):
            a = mi * (2.0 * math.pi / 18.0)
            b.box((math.cos(a) * rad, math.sin(a) * rad, z0 + h * 0.5), (0.18, 0.26, h), "cdi_slate_titanium", bucket="mech", rot=(0.0, 0.0, a))
        # Sky-terrace greenery ring at step-backs
        if rad < 13.0:
            b.ring((0.0, 0.0, z0 + 0.42), rad + 1.15, rad + 0.42, 0.48, "cdi_planter_foliage", segs=32, bucket="subd1")

    # SIGNATURE 6 SPIRAL / HELICAL EXTERIOR STRUCTURAL RIBS wrapping Z = 9.0 -> 48.8m!
    n_ribs = 6
    n_seg_h = 24
    for ri in range(n_ribs):
        a_base = ri * (2.0 * math.pi / n_ribs)
        pts = []
        for si in range(n_seg_h + 1):
            t = si / n_seg_h
            z = 9.0 + t * 39.8
            # Follow stepped cylinder outer radius smoothly
            if z < 26.0:
                r = 14.15
            elif z < 41.0:
                r = 12.75
            else:
                r = 10.85
            a = a_base + t * math.radians(150.0)
            pts.append((math.cos(a) * r, math.sin(a) * r, z))
        for p0, p1 in zip(pts[:-1], pts[1:]):
            b.beam(p0, p1, 0.44, 0.52, "cdi_pearl_titanium", bucket="struct")
            # Fine bronze outer rib cap highlight
            v0, v1 = Vector(p0), Vector(p1)
            out0 = Vector((v0.x, v0.y, 0)).normalized() * 0.24
            out1 = Vector((v1.x, v1.y, 0)).normalized() * 0.24
            b.beam(tuple(v0 + out0), tuple(v1 + out1), 0.14, 0.16, "cdi_bronze_louver", bucket="mech")

    # ROOFTOP ORBITAL COMMS RING & PINNACLE HALO (Z = 49.5 .. 56.0m — unmistakable skyline crown!)
    b.cylinder((0.0, 0.0, 49.8), 10.6, 0.72, "cdi_pearl_titanium", segs=32, bucket="mega")
    b.cylinder((0.0, 0.0, 51.6), 4.6, 3.2, "cdi_slate_titanium", segs=24, bucket="monolith")
    # 8 canted structural struts suspending the floating halo ring at Z = 53.6m
    for si in range(8):
        a = si * (2.0 * math.pi / 8.0)
        b.beam((math.cos(a) * 9.6, math.sin(a) * 9.6, 50.0), (math.cos(a) * 11.8, math.sin(a) * 11.8, 53.6), 0.36, 0.42, "cdi_pearl_titanium", bucket="struct")
    b.ring((0.0, 0.0, 53.6), 12.2, 10.8, 0.92, "cdi_pearl_titanium", segs=36, bucket="monolith")
    b.ring((0.0, 0.0, 53.6), 12.35, 12.18, 0.22, "cdi_emi_cyan", segs=36, bucket="raw")
    b.ring((0.0, 0.0, 54.15), 11.6, 11.3, 0.18, "cdi_bronze_louver", segs=36, bucket="mech")
    # Twin central aerospace comms masts rising to exact Z = 56.0m
    for mx in (-1.4, +1.4):
        b.cylinder((mx, 0.0, 54.4), 0.22, 3.2, "cdi_slate_titanium", segs=12, bucket="smooth", r_top=0.07)
        b.sphere((mx, 0.0, 55.92), 0.16, "mk_emissive_red", u_segs=10, v_segs=8, bucket="raw")

    # Wave 6C Tier-3 Upscale Commercial Rotunda Detail Pass (anchor flanges, holo collar, portal hardware, ZERO glass!)
    rotunda_bases = []
    for ci in range(n_cols):
        ang_deg = -90.0 + (ci + 0.5) * (360.0 / n_cols)
        if abs((ang_deg + 90.0 + 180.0) % 360.0 - 180.0) < 22.0:
            continue
        ang = math.radians(ang_deg)
        rotunda_bases.append((math.cos(ang) * 14.1, math.sin(ang) * 14.1, 0.0))
    add_tier3_stratified_building_dress(
        b, W=31.0, D=32.0, H=56.0, wealth_tier="upscale",
        portals=[(0.0, -14.1, 0.0, 6.4, 6.4)],
        column_bases=rotunda_bases[:6],
        holo_emitters=[(0.0, 0.0, 0.03, 0.34)],
        corner_relief=False,  # Cylindrical drum has 360-deg colonnade + rear limestone shell handled below
        mfd_tile="flight_departures",
    )
    ad = make_cdi_t3_adapter(b, palette_overrides={"hull": "cdi_pearl_titanium", "accent": "cdi_bronze_louver"})
    # Rear rotunda service hatch & recessed acoustic louver panels flush on +Y limestone arc
    t3.add_angled_louver_vent_grille(
        ad, center=(-4.2, +13.72, 2.8), width=1.10, height=0.46, depth=0.068, blade_count=7, angle_deg=24.0,
        rot=(0.0, 0.0, math.pi), frame_mat="accent", blade_mat="gunmetal", plenum_mat="dark", bolt_mat="chrome",
    )
    t3.add_recessed_hex_bolt_plate(
        ad, center=(+4.2, +13.72, 1.50), width=0.56, height=0.36, thick=0.018, cols=3, rows=2, bolt_r=0.009,
        rot=(-math.pi * 0.5, 0.0, 0.0), plate_mat="accent", bolt_mat="chrome",
    )
    b.sanitize_opaque_nanite_slots(default_opaque="cdi_pearl_titanium")


# ---------------------------------------------------------------------------
# 3. `cdi_brutalist_concrete_tenement_32m` (32×22×34m, Gritty Working-Class)
# ---------------------------------------------------------------------------
def build_cdi_brutalist_concrete_tenement_32m(b: CityDiversityBuilder) -> None:
    """Weathered board-formed brutalist concrete residential tenement with recessed dark steel
    balconies, exterior caged steel fire-escape stairs, rooftop water cisterns & AC chiller packs,
    exposed conduit pipes, and 3 recessed street-level roll-shutter shop alcoves."""
    b.add_foundation_skirt(32.0, 22.0, mat="cdi_brutalist_concrete")

    # Ground deck slab (Z = 0.0) in gritty scuffed poured concrete
    b.box((0.0, 0.0, -0.18), (32.0, 22.0, 0.36), "cdi_worn_concrete_floor", bucket="monolith")

    # Heavy brutalist ground-floor rear mass (Y in [-7.2 .. +11.0], Z = 0..4.4m)
    b.box((0.0, +1.9, 2.2), (31.6, 18.2, 4.4), "cdi_brutalist_concrete", bucket="mega")

    # 3 RECESSED STREET-LEVEL ROLL-SHUTTER SHOP ALCOVES along -Y (X = -9.6, 0.0, +9.6m!)
    # 4 Massive battered board-formed brutalist shear piers separating the 3 alcoves
    for px in (-14.8, -4.8, +4.8, +14.8):
        b.chamfer_box((px, -9.1, 2.2), (2.4, 3.8, 4.4), cut=0.14, mat="cdi_brutalist_concrete", bucket="mega")
        # Vertical weathered steel conduit pipe & junction box bolted to each pier
        b.tube((px + 0.85, -11.08, 0.2), (px + 0.85, -11.08, 29.8), 0.09, "cdi_tenement_steel", segs=8, bucket="smooth")
        b.tube((px + 0.58, -11.06, 0.2), (px + 0.58, -11.06, 29.8), 0.055, "cdi_corrugated_rust", segs=8, bucket="smooth")

    # Heavy overhanging brutalist concrete lintel brow over the 3 street alcoves (Z = 3.9..4.6m)
    b.chamfer_box((0.0, -9.6, 4.25), (32.2, 3.6, 0.82), cut=0.12, mat="cdi_brutalist_concrete", bucket="mega")
    b.box((0.0, -11.42, 4.02), (31.2, 0.14, 0.14), "cdi_tenement_steel", bucket="mech")

    alcove_signs = ["mag_lock_deck", "danger_high_voltage", "deep_core_bore"]
    for ai, ax in enumerate((-9.6, 0.0, +9.6)):
        # Dark recessed shop bay floor & interior ceiling with warm sodium/amber cage lamp!
        b.box((ax, -9.2, 0.02), (7.2, 3.6, 0.04), "cdi_worn_concrete_floor", bucket="raw")
        b.include_part(mk.build_mk_pendant_cage_lamp, loc=(ax, -9.2, 3.82), scale=0.88)
        # Partially raised armored roll-shutter (`mkl_folding_blast_shutter_4m`) spanning bay opening
        b.include_part(mkl.build_mkl_folding_blast_shutter_4m, loc=(ax, -8.4, 0.0), scale=(1.32, 1.0, 1.02))
        # Illuminated shop bay interior wall behind shutter + signage fascia above!
        b.box((ax, -7.26, 1.9), (6.6, 0.12, 3.6), "cdi_cantina_plaster", bucket="plate")
        b.box((ax, -11.44, 4.46), (4.6, 0.24, 0.88), "cdi_tenement_steel", bucket="mech")
        b.atlas_quad((ax, -11.58, 4.46), 4.2, 0.72, atlas="signage", region=alcove_signs[ai], facing="-Y")
        # Gritty working-class street clutter tucked cleanly to sides of alcoves (never blocking walk-in!)
        if ai == 0:
            b.include_part(mkl.build_mkl_vending_dispenser_unit, loc=(ax - 2.6, -8.8, 0.0), scale=0.92)
        elif ai == 1:
            b.include_part(mkf.build_mkf_strapped_cargo_cluster, loc=(ax + 2.4, -9.0, 0.0), scale=0.85)
        else:
            b.include_part(mkf.build_mkf_neon_blade_sign_unit, loc=(ax + 3.6, -11.5, 2.2), rot_deg=(0.0, 0.0, 90.0), scale=0.90)

    # UPPER 7-STOREY BRUTALIST TENEMENT SLAB (Z = 4.5 .. 30.0m, 7 floors × 3.6m)
    # Recessed weathered dark steel balconies, exposed concrete floor edges, rust corrugated baffles!
    b.box((0.0, +0.8, 17.2), (30.6, 19.6, 25.4), "cdi_brutalist_concrete", bucket="mega")
    # Heavy vertical concrete wing fins dividing facade into 4 rhythmic working-class dwelling bays
    for wx in (-15.6, -8.0, 0.0, +8.0, +15.6):
        b.chamfer_box((wx, -9.8, 17.4), (1.15, 2.6, 26.0), cut=0.10, mat="cdi_brutalist_concrete", bucket="mega")
        b.chamfer_box((wx, +10.6, 17.4), (1.10, 1.8, 26.0), cut=0.10, mat="cdi_brutalist_concrete", bucket="mega")

    for fi in range(7):
        fz = 4.6 + fi * 3.6
        # Heavy protruding brutalist concrete balcony slab ribbon
        b.box((0.0, -9.9, fz), (31.8, 2.4, 0.34), "cdi_brutalist_concrete", bucket="monolith")
        b.box((0.0, +10.4, fz), (31.4, 1.4, 0.30), "cdi_brutalist_concrete", bucket="monolith")
        # 4 deep recessed dark tenement dwelling bays per floor
        for bi, bx in enumerate((-11.8, -4.0, +4.0, +11.8)):
            # Deep shadowed balcony recess + weathered opaque recessed tenement windows w/ warm inhabited lintel slits (ZERO glass!)
            b.box((bx, -8.92, fz + 1.85), (6.4, 0.14, 2.65), "cdi_dark_recess", bucket="plate")
            if (fi + bi) % 3 != 0:
                b.box((bx, -8.98, fz + 2.92), (5.6, 0.04, 0.08), "cdi_emi_amber" if (fi + bi) % 2 == 0 else "cdi_emi_warm", bucket="raw")
            for mx in (-2.0, 0.0, +2.0):
                b.box((bx + mx, -9.02, fz + 1.85), (0.12, 0.24, 2.72), "cdi_tenement_steel", bucket="mech")
            b.box((bx, -9.02, fz + 2.35), (6.5, 0.20, 0.10), "cdi_tenement_steel", bucket="mech")
            # Dark weathered iron balcony railing (leaving space on West bay for exterior fire escape!)
            if not (bi == 0 and fi < 6):
                b.box((bx, -11.02, fz + 1.06), (6.6, 0.08, 0.08), "cdi_tenement_steel", bucket="mech")
                b.box((bx, -11.02, fz + 0.56), (6.6, 0.05, 0.88), "cdi_steel_grate", bucket="raw")
            # Varied corrugated rust privacy baffles & protruding exterior AC condenser boxes!
            if (fi + bi) % 2 == 0:
                b.box((bx + 2.4, -10.35, fz + 1.35), (1.35, 1.15, 2.25), "cdi_corrugated_rust" if (fi % 3 == 0) else "cdi_corrugated_steel", bucket="plate")
            if (fi * 3 + bi) % 3 == 1:
                # Protruding wall-mounted rusty AC unit with fan grille & dripping pipe!
                acx = bx - 2.3
                b.chamfer_box((acx, -10.85, fz + 0.72), (0.95, 0.58, 0.68), cut=0.04, mat="cdi_tenement_steel", bucket="mech")
                b.cylinder((acx, -11.15, fz + 0.72), 0.22, 0.06, "cdi_dark_recess", segs=12, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
                b.tube((acx + 0.35, -10.95, fz + 0.40), (acx + 0.35, -10.95, fz - 0.35), 0.032, "cdi_corrugated_rust", segs=6, bucket="smooth")
        # Rear (+Y) tenement windows so building looks 100% finished from all 360 degrees (including Shot 3 alley!)
        for bx in (-11.8, -4.0, +4.0, +11.8):
            b.box((bx, +10.65, fz + 1.85), (5.8, 0.14, 2.20), "cdi_dark_recess", bucket="plate")
            if (fi + int(abs(bx))) % 2 == 0:
                b.box((bx, +10.71, fz + 2.75), (5.0, 0.04, 0.07), "cdi_emi_amber", bucket="raw")
            b.box((bx, +10.72, fz + 1.85), (0.12, 0.22, 2.25), "cdi_tenement_steel", bucket="mech")
            b.box((bx, +10.85, fz + 3.02), (6.1, 0.45, 0.14), "cdi_brutalist_concrete", bucket="struct")

    # SIGNATURE EXTERIOR CAGED STEEL FIRE-ESCAPE STAIRCASES (Front-West & East Flank!)
    # Front-West exterior caged fire escape climbing cleanly Z = 4.6 -> 26.2m (6 storeys!)
    fe_x = -11.8
    fe_y = -12.15
    for fi in range(6):
        z_lo = 4.6 + fi * 3.6
        z_hi = z_lo + 3.6
        # Cantilevered grated steel landing platform + diagonal wall brackets
        b.box((fe_x, fe_y, z_lo + 0.06), (5.8, 1.95, 0.12), "cdi_steel_grate", bucket="plate")
        b.box((fe_x, fe_y - 0.96, z_lo + 0.06), (5.9, 0.12, 0.20), "cdi_tenement_steel", bucket="struct")
        for bx in (fe_x - 2.5, fe_x + 2.5):
            b.beam((bx, -11.0, z_lo - 1.15), (bx, fe_y - 0.85, z_lo), 0.12, 0.14, "cdi_tenement_steel", bucket="mech")
        # Alternating zig-zag exterior industrial stair flight between landings!
        dir_x = 1.0 if fi % 2 == 0 else -1.0
        p0 = (fe_x - dir_x * 2.1, fe_y - 0.22, z_lo + 0.10)
        p1 = (fe_x + dir_x * 2.1, fe_y - 0.22, z_hi + 0.05)
        b.beam((p0[0], p0[1] - 0.42, p0[2]), (p1[0], p1[1] - 0.42, p1[2]), 0.08, 0.22, "cdi_tenement_steel", bucket="mech")
        b.beam((p0[0], p0[1] + 0.42, p0[2]), (p1[0], p1[1] + 0.42, p1[2]), 0.08, 0.22, "cdi_tenement_steel", bucket="mech")
        for ti in range(12):
            tt = (ti + 0.5) / 12.0
            tx = p0[0] + (p1[0] - p0[0]) * tt
            tz = p0[2] + (p1[2] - p0[2]) * tt
            b.box((tx, fe_y - 0.22, tz), (0.32, 0.86, 0.045), "cdi_steel_grate", bucket="fine")
        # Exterior welded steel safety cage framing every landing!
        for cx in (fe_x - 2.88, fe_x - 1.44, fe_x, fe_x + 1.44, fe_x + 2.88):
            b.box((cx, fe_y - 0.96, z_lo + 1.80), (0.07, 0.07, 3.60), "cdi_tenement_steel", bucket="mech")
        for rz in (0.65, 1.25, 2.40, 3.55):
            b.box((fe_x, fe_y - 0.96, z_lo + rz), (5.84, 0.06, 0.06), "cdi_tenement_steel", bucket="fine")
            for sx in (-2.88, +2.88):
                b.box((fe_x + sx, fe_y, z_lo + rz), (0.06, 1.96, 0.06), "cdi_tenement_steel", bucket="fine")

    # Second Exterior Caged Fire Escape on the +X Flank (dramatically visible from alley angles!)
    for fi in range(6):
        z_lo = 4.6 + fi * 3.6
        z_hi = z_lo + 3.6
        b.box((+16.75, 0.0, z_lo + 0.06), (1.85, 6.0, 0.12), "cdi_steel_grate", bucket="plate")
        dir_y = 1.0 if fi % 2 == 0 else -1.0
        b.beam((+16.85, -dir_y * 2.2, z_lo + 0.10), (+16.85, +dir_y * 2.2, z_hi + 0.05), 0.78, 0.20, "cdi_tenement_steel", bucket="mech")
        for cy in (-2.95, 0.0, +2.95):
            b.box((+17.64, cy, z_lo + 1.80), (0.07, 0.07, 3.60), "cdi_tenement_steel", bucket="mech")
        for rz in (0.70, 1.40, 2.60):
            b.box((+17.64, 0.0, z_lo + rz), (0.06, 5.96, 0.06), "cdi_tenement_steel", bucket="fine")

    # GRITTY WORKING-CLASS ROOFTOP (Z = 29.8 .. 34.0m): Parapet, Water Cisterns, AC Chillers & Pipes!
    b.box((0.0, 0.0, 30.0), (31.8, 21.8, 0.55), "cdi_brutalist_concrete", bucket="mega")
    for sy in (-10.6, +10.6):
        b.box((0.0, sy, 30.85), (31.8, 0.55, 1.20), "cdi_brutalist_concrete", bucket="monolith")
    for sx in (-15.6, +15.6):
        b.box((sx, 0.0, 30.85), (0.55, 21.8, 1.20), "cdi_brutalist_concrete", bucket="monolith")
    # Battered concrete rooftop stairwell bulkhead + illuminated exit lamp
    b.chamfer_box((-11.2, +5.4, 31.8), (5.8, 4.8, 3.1), cut=0.14, mat="cdi_brutalist_concrete", bucket="monolith")
    b.box((-11.2, +2.96, 32.8), (1.4, 0.14, 0.18), "cdi_emi_amber", bucket="raw")
    # 3 Elevated Weathered Rooftop Water Cistern Pods (`mkf_water_cistern_pod` on steel trestles -> Z=34m!)
    for wx in (+4.4, +8.4, +12.2):
        b.box((wx, +5.6, 30.85), (2.2, 2.2, 1.25), "cdi_tenement_steel", bucket="struct")
        b.include_part(mkf.build_mkf_water_cistern_pod, loc=(wx, +5.6, 31.48), scale=0.92)
    # Twin Heavy Rooftop HVAC Chiller Packs (`mkl_rooftop_hvac_chiller_4m`) + Overhead Steam Pipe Runs
    b.include_part(mkl.build_mkl_rooftop_hvac_chiller_4m, loc=(-4.2, -3.6, 30.28), scale=1.0)
    b.include_part(mkl.build_mkl_rooftop_hvac_chiller_4m, loc=(+3.4, -3.6, 30.28), scale=1.0)
    b.include_part(mk.build_mk_pipe_bundle_4m, loc=(-0.4, +1.8, 31.2), scale=1.15)
    b.include_part(mk.build_mk_pipe_bundle_4m, loc=(+5.2, +1.8, 31.2), scale=1.15)
    b.include_part(mk.build_mk_comms_dish_assembly, loc=(-11.2, +5.4, 33.35), scale=0.88)

    # Wave 6C Tier-3 Gritty Working-Class Tenement Pass: patched corrugated awnings, conduits, valves, AC packs & corner relief!
    add_tier3_stratified_building_dress(
        b, W=32.0, D=22.0, H=34.0, wealth_tier="working_class",
        portals=[
            (-9.6, -11.0, 0.0, 6.2, 3.8),
            (0.0,  -11.0, 0.0, 6.2, 3.8),
            (+9.6, -11.0, 0.0, 6.2, 3.8),
        ],
        corner_wall_x=15.8, corner_wall_y=11.0, corner_height=11.8,
        mfd_tile="hull_diag",
    )
    ad = make_cdi_t3_adapter(b, palette_overrides=CDI_T3_WEALTH_PALETTES["working_class"])
    # Heavy bolted pier armor shoes & rusted conduit elbows along ground shear piers (clear of all 3 shop alcoves!)
    for px in (-14.8, -4.8, +4.8, +14.8):
        t3.add_recessed_hex_bolt_plate(
            ad, center=(px, -11.02, 0.85), width=0.52, height=0.34, thick=0.020, cols=3, rows=2, bolt_r=0.010,
            rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="gunmetal", bolt_mat="chrome",
        )
    # Flush grated storm trench running inside front sidewalk apron
    t3.add_grated_trench_frame(
        ad, center=(0.0, -10.85, -0.02), length=6.0, width=0.36, depth=0.05, bar_pitch=0.08,
        frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
    )
    b.sanitize_opaque_nanite_slots(default_opaque="cdi_tenement_steel")


# ---------------------------------------------------------------------------
# 4. `cdi_diagrid_corporate_midrise_32m` (32×28×48m, Modern Civic/Financial)
# ---------------------------------------------------------------------------
def build_cdi_diagrid_corporate_midrise_32m(b: CityDiversityBuilder) -> None:
    """Bold architectural X-braced dark gunmetal diagrid exoskeleton wrapping tinted emerald
    curtain glass over a dramatic columned double-height street colonnade (Z = 0..7m)."""
    b.add_foundation_skirt(32.0, 28.0, mat="cdi_terrazzo_dark")

    # Ground-floor honed dark-and-light corporate terrazzo promenade (Z = 0.0)
    b.box((0.0, 0.0, -0.16), (32.0, 28.0, 0.32), "cdi_terrazzo_light", bucket="monolith")
    b.box((0.0, 0.0, 0.01), (26.4, 22.4, 0.02), "cdi_terrazzo_dark", bucket="raw")
    b.box((0.0, -13.6, 0.012), (28.0, 0.16, 0.02), "cdi_bronze_louver", bucket="fine")

    # DRAMATIC COLUMNED DOUBLE-HEIGHT STREET COLONNADE (Z = 0.0 .. 7.0m!)
    # Sculpted dark-gunmetal diagonal V-transfer columns supporting the entire diagrid load!
    col_xs = (-13.6, -6.8, 0.0, +6.8, +13.6)
    for cx in col_xs:
        for sy in (-13.0, +13.0):
            # Heavy chamfered base shoe + dramatic angled V-struts meeting the Z=7.0m transfer girder!
            b.chamfer_box((cx, sy, 0.35), (1.35, 1.35, 0.70), cut=0.16, mat="cdi_gunmetal_diagrid", bucket="struct")
            b.beam((cx, sy, 0.55), (cx - 2.8 if cx > -12.0 else cx, sy, 7.0), 0.54, 0.62, "cdi_gunmetal_diagrid", bucket="struct")
            b.beam((cx, sy, 0.55), (cx + 2.8 if cx < +12.0 else cx, sy, 7.0), 0.54, 0.62, "cdi_gunmetal_diagrid", bucket="struct")
            b.box((cx, sy - (0.72 if sy < 0 else -0.72), 0.55), (0.72, 0.08, 0.08), "cdi_emi_cyan", bucket="raw")
    for cy in (-6.5, 0.0, +6.5):
        for sx in (-15.0, +15.0):
            b.chamfer_box((sx, cy, 0.35), (1.35, 1.35, 0.70), cut=0.16, mat="cdi_gunmetal_diagrid", bucket="struct")
            b.beam((sx, cy, 0.55), (sx, cy - 2.8, 7.0), 0.54, 0.62, "cdi_gunmetal_diagrid", bucket="struct")
            b.beam((sx, cy, 0.55), (sx, cy + 2.8, 7.0), 0.54, 0.62, "cdi_gunmetal_diagrid", bucket="struct")

    # Recessed Double-Height Corporate Lobby Core (set back 4.0m behind colonnade: 24×20×7.0m!)
    b.box((0.0, +4.0, 3.5), (23.6, 11.6, 7.0), "cdi_slate_titanium", bucket="monolith")
    for sx in (-1.0, 1.0):
        # Open Nanite-safe gunmetal colonnade mullions + upper architectural louver transoms (ZERO glass!)
        b.box((sx * 11.7, -4.6, 6.45), (0.36, 9.2, 1.10), "cdi_gunmetal_diagrid", bucket="struct")
        for my in (-8.2, -5.4, -2.6):
            b.box((sx * 11.7, my, 3.5), (0.20, 0.24, 7.0), "cdi_gunmetal_diagrid", bucket="mech")
    # Front lobby wall at Y = -9.2m with wide 4.4m × 3.8m OPEN corporate entrance portal!
    b.add_wall_with_openings(
        (0.0, -9.2, 0.0), 23.6, 7.0, thick=WALL_T, facing="-Y",
        openings=[
            {"pos": -7.6, "w": 6.8, "z0": 0.20, "z1": 6.4, "kind": "window", "mullions": 2, "transom_z": 3.8},
            {"pos":  0.0, "w": 4.4, "z0": 0.0,  "z1": 3.8, "kind": "door"},
            {"pos": +7.6, "w": 6.8, "z0": 0.20, "z1": 6.4, "kind": "window", "mullions": 2, "transom_z": 3.8},
        ],
        wall_mat="cdi_gunmetal_diagrid", frame_mat="cdi_slate_titanium", glass_mat=None, emi_mat="cdi_emi_cyan",
    )
    # Furnished corporate lobby visible inside the open colonnade portal!
    b.include_part(mkl.build_mkl_curved_reception_counter_4m, loc=(0.0, -2.6, 0.0), scale=1.08)
    b.include_part(mkl.build_mkl_security_scanner_arch, loc=(-5.8, -4.2, 0.0), scale=0.95)
    b.include_part(mkl.build_mkl_holo_directory_kiosk, loc=(+5.6, -5.2, 0.0), rot_deg=(0.0, 0.0, -24.0), scale=1.0)
    b.include_part(mkl.build_mkl_ring_chandelier_4m, loc=(0.0, -5.2, 6.55), scale=1.18)

    # Heavy Z = 7.0m Perimeter Transfer Belt Girder + Warm Linear Colonnade Soffit Coves
    b.chamfer_box((0.0, 0.0, 7.25), (32.0, 28.0, 0.95), cut=0.55, mat="cdi_gunmetal_diagrid", bucket="mega")
    b.box((0.0, -11.2, 6.76), (29.2, 0.14, 0.06), "cdi_emi_warm", bucket="raw")
    b.box((0.0, -14.02, 7.35), (6.4, 0.16, 1.05), "cdi_slate_titanium", bucket="mech")
    b.atlas_quad((0.0, -14.12, 7.35), 5.6, 0.86, atlas="signage", region="airlock_pressurized", facing="-Y")

    # BOLD 3D X-BRACED DIAGRID TOWER EXOSKELETON (Z = 7.6 .. 44.6m, 5 double-height X-tiers!)
    z_base = 7.6
    tier_h = 7.4   # 2 full storeys per giant architectural diamond X-module!
    n_tiers = 5
    z_top = z_base + n_tiers * tier_h  # 44.6m
    W, D = 31.2, 27.2
    hw, hd = W * 0.5, D * 0.5

    # Recessed 100% opaque satin charcoal-slate architectural curtain core + spandrel bands (ZERO glass!)
    b.chamfer_box((0.0, 0.0, 0.5 * (z_base + z_top)), (W - 0.85, D - 0.85, z_top - z_base - 0.2), cut=0.95, mat="cdi_dark_recess", bucket="plate")
    for fl in range(n_tiers * 2 + 1):
        fz = z_base + fl * (tier_h * 0.5)
        is_node = (fl % 2 == 0)
        b.chamfer_box(
            (0.0, 0.0, fz),
            (W + (0.28 if is_node else -0.25), D + (0.28 if is_node else -0.25), 0.52 if is_node else 0.26),
            cut=1.05, mat="cdi_gunmetal_diagrid" if is_node else "cdi_slate_titanium", bucket="struct",
        )
        if is_node and fl > 0 and fl < n_tiers * 2:
            b.box((0.0, -hd - 0.16, fz), (W - 3.6, 0.06, 0.09), "cdi_emi_cyan", bucket="raw")

    # True 3D X-braced diagrid members + gusset node plates on ALL 4 facades!
    n_bx = 4
    n_by = 4
    for ti in range(n_tiers):
        za = z_base + ti * tier_h
        zb = za + tier_h
        # Front (-Y) & Back (+Y) facades
        bw_x = (W - 2.4) / n_bx
        for bi in range(n_bx):
            xa = -(W - 2.4) * 0.5 + bi * bw_x
            xb = xa + bw_x
            for fy in (-hd - 0.06, +hd + 0.06):
                b.beam((xa, fy, za), (xb, fy, zb), 0.46, 0.56, "cdi_gunmetal_diagrid", bucket="struct")
                b.beam((xb, fy, za), (xa, fy, zb), 0.46, 0.56, "cdi_gunmetal_diagrid", bucket="struct")
                # Sculpted satin-bronze diamond crossing gusset boss at center of every X!
                b.chamfer_box((0.5 * (xa + xb), fy + (-0.18 if fy < 0 else 0.18), 0.5 * (za + zb)), (0.95, 0.36, 0.95), cut=0.22, mat="cdi_bronze_louver", bucket="mech")
        # Left (-X) & Right (+X) facades
        bw_y = (D - 2.4) / n_by
        for bi in range(n_by):
            ya = -(D - 2.4) * 0.5 + bi * bw_y
            yb = ya + bw_y
            for fx in (-hw - 0.06, +hw + 0.06):
                b.beam((fx, ya, za), (fx, yb, zb), 0.56, 0.46, "cdi_gunmetal_diagrid", bucket="struct")
                b.beam((fx, yb, za), (fx, ya, zb), 0.56, 0.46, "cdi_gunmetal_diagrid", bucket="struct")
                b.chamfer_box((fx + (-0.18 if fx < 0 else 0.18), 0.5 * (ya + yb), 0.5 * (za + zb)), (0.36, 0.95, 0.95), cut=0.22, mat="cdi_bronze_louver", bucket="mech")

    # Corner vertical armored mega-spine fins
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.chamfer_box((sx * (hw - 0.35), sy * (hd - 0.35), 0.5 * (z_base + z_top)), (1.45, 1.45, z_top - z_base + 0.6), cut=0.28, mat="cdi_gunmetal_diagrid", bucket="mega")

    # Sculpted Cantilevered Corporate Crown & Angled Louver Penthouse (Z = 44.6 .. 48.0m)
    b.chamfer_box((0.0, 0.0, 46.1), (W + 0.6, D + 0.6, 2.9), cut=1.20, mat="cdi_gunmetal_diagrid", bucket="mega")
    b.chamfer_box((0.0, 0.0, 47.72), (W + 1.0, D + 1.0, 0.52), cut=1.25, mat="cdi_bronze_louver", bucket="struct")
    for sy in (-hd - 0.32, +hd + 0.32):
        b.louver_slats((0.0, sy, 46.2), width=W - 4.0, height=2.0, depth=0.35, count=6, angle_deg=24.0, mat="cdi_slate_titanium")
    b.box((0.0, -hd - 0.40, 47.46), (W - 4.4, 0.08, 0.12), "cdi_emi_cyan", bucket="raw")
    b.include_part(mkl.build_mkl_rooftop_hvac_chiller_4m, loc=(-5.0, +2.0, 47.96), scale=1.0)
    b.include_part(mkl.build_mkl_rooftop_hvac_chiller_4m, loc=(+5.0, +2.0, 47.96), scale=1.0)

    # Wave 6C Tier-3 Practical Corporate Midrise Pass (colonnade anchor collars, portal hardware & rear corner relief!)
    add_tier3_stratified_building_dress(
        b, W=32.0, D=28.0, H=48.0, wealth_tier="mid_tier",
        portals=[(0.0, -9.2, 0.0, 4.4, 3.8)],
        column_bases=[(-13.6, -13.0, 0.0), (-6.8, -13.0, 0.0), (+6.8, -13.0, 0.0), (+13.6, -13.0, 0.0)],
        corner_wall_x=11.8, corner_wall_y=9.8, corner_height=6.8,
        mfd_tile="nav_starchart",
    )
    b.sanitize_opaque_nanite_slots(default_opaque="cdi_slate_titanium")


# ---------------------------------------------------------------------------
# 5. `cdi_sawtooth_workshop_lofts_32m` (32×24×20m, Industrial / Artisan Quarter)
# ---------------------------------------------------------------------------
def build_cdi_sawtooth_workshop_lofts_32m(b: CityDiversityBuilder) -> None:
    """North-light sawtooth glazed industrial skylight roof, weathered poured concrete &
    corrugated dark steel walls, exterior gantry rail, AND open walk-in ground-floor
    mechanic/craftsman bay doors with furnished interior workbenches & loft stair!"""
    b.add_foundation_skirt(32.0, 24.0, mat="cdi_brutalist_concrete")

    # Walkable scuffed concrete workshop deck (Z = 0.0) with inlaid cast-iron floor drain trench
    b.box((0.0, 0.0, -0.18), (32.0, 24.0, 0.36), "cdi_worn_concrete_floor", bucket="monolith")
    b.box((0.0, -4.0, 0.01), (28.0, 0.72, 0.02), "cdi_steel_grate", bucket="raw")

    # Opaque Enclosed Rear (+Y), Left (-X), Right (+X) Heavy Concrete + Corrugated Steel Walls (Z = 0..13.2m)
    # Lower weathered poured concrete dado (Z = 0..5.2m) + upper corrugated steel cladding (Z = 5.2..13.2m)
    b.box((0.0, +11.82, 2.6), (32.0, 0.38, 5.2), "cdi_brutalist_concrete", bucket="monolith")
    b.box((0.0, +11.82, 9.2), (32.0, 0.36, 8.0), "cdi_corrugated_steel", bucket="monolith")
    for sx in (-1.0, 1.0):
        b.box((sx * 15.82, 0.0, 2.6), (0.38, 24.0, 5.2), "cdi_brutalist_concrete", bucket="monolith")
        b.box((sx * 15.82, 0.0, 9.2), (0.36, 24.0, 8.0), "cdi_corrugated_steel", bucket="monolith")
        # Tall industrial multi-pane side loft windows (Z = 6.4..10.8m — 100% opaque Nanite-safe louvers!)
        for wy in (-6.5, 0.0, +6.5):
            b.add_window_bay((sx * 16.0, wy, 8.6), 4.6, 3.8, facing="-X" if sx < 0 else "+X",
                             n_mullions=3, visor_overhang=0.40, glass_mat=None,
                             frame_mat="cdi_tenement_steel", visor_mat="cdi_corrugated_rust")

    # FRONT FACADE (-Y = -11.82m): 3 WIDE OPEN WALK-IN MECHANIC/CRAFTSMAN BAY DOORS (4.8m wide × 3.8m tall!)
    b.add_wall_with_openings(
        (0.0, -11.82, 0.0), 32.0, 5.2, thick=0.38, facing="-Y",
        openings=[
            {"pos": -9.6, "w": 4.8, "z0": 0.0, "z1": 3.8, "kind": "door"},
            {"pos":  0.0, "w": 4.8, "z0": 0.0, "z1": 3.8, "kind": "door"},
            {"pos": +9.6, "w": 4.8, "z0": 0.0, "z1": 3.8, "kind": "door"},
        ],
        wall_mat="cdi_brutalist_concrete", frame_mat="cdi_tenement_steel", glass_mat=None, emi_mat="cdi_emi_amber",
    )
    # Upper front corrugated artisan loft facade (Z = 5.2..13.2m) with wide factory clerestory windows
    b.box((0.0, -11.82, 9.2), (32.0, 0.36, 8.0), "cdi_corrugated_steel", bucket="monolith")
    for wx in (-9.6, 0.0, +9.6):
        b.add_window_bay((wx, -11.98, 9.4), 6.8, 3.8, facing="-Y", n_mullions=4, visor_overhang=0.52,
                         glass_mat=None, frame_mat="cdi_tenement_steel", visor_mat="cdi_corrugated_rust")
        # Rolled-up armored door drum box above each open bay door + hazard trim & signage!
        b.chamfer_box((wx, -12.16, 4.18), (5.2, 0.55, 0.62), cut=0.06, mat="cdi_corrugated_rust", bucket="mech")
        b.atlas_quad((wx, -12.46, 4.18), 4.6, 0.42, atlas="signage", region="hazard_trim", facing="-Y")
    b.atlas_quad((0.0, -12.06, 12.25), 5.6, 0.96, atlas="signage", region="hangar_bay_01", facing="-Y")

    # Heavy Exposed External Steel I-Beam Pilasters + EXTERIOR CANTILEVERED GANTRY RAIL & HOIST!
    for px in (-15.8, -12.8, -6.4, -3.2, +3.2, +6.4, +12.8, +15.8):
        b.ibeam((px, -12.15, 0.0), (px, -12.15, 13.2), depth=0.42, flange_w=0.34, web_t=0.08, flange_t=0.08, mat="cdi_tenement_steel", bucket="struct")
    # Cantilevered exterior loading I-beam gantry rail spanning entire 32m facade at Z = 5.8m!
    for bx in (-14.8, -6.4, +6.4, +14.8):
        b.beam((bx, -12.0, 5.85), (bx, -14.1, 5.85), 0.24, 0.28, "cdi_tenement_steel", bucket="struct")
        b.beam((bx, -12.0, 7.65), (bx, -13.9, 5.90), 0.16, 0.18, "cdi_corrugated_rust", bucket="mech")
    b.ibeam((-15.4, -13.85, 5.65), (+15.4, -13.85, 5.65), depth=0.38, flange_w=0.28, web_t=0.07, flange_t=0.07, mat="mk_hazard_yellow", bucket="struct")
    b.include_part(mk.build_mk_gantry_trolley_hoist, loc=(+2.8, -13.85, 5.45), rot_deg=(0.0, 0.0, 90.0), scale=0.88)

    # FURNISHED WALKABLE GROUND-FLOOR WORKSHOP INTERIOR (visible straight through all 3 open bay doors!)
    # 3 cluttered craftsman/mechanic workbenches + strapped cargo + cable reels + hanging cage lamps!
    b.include_part(mkf.build_mkf_tool_workbench_4m, loc=(-9.6, +1.8, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=1.02)
    b.include_part(mkf.build_mkf_tool_workbench_4m, loc=(+0.4, +1.8, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=1.02)
    b.include_part(mkf.build_mkf_tool_workbench_4m, loc=(+10.2, +1.8, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=1.02)
    b.include_part(mkf.build_mkf_strapped_cargo_cluster, loc=(-12.4, -5.2, 0.0), rot_deg=(0.0, 0.0, 18.0), scale=0.95)
    b.include_part(mkf.build_mkf_cable_reel_and_hoses, loc=(+12.8, -6.4, 0.0), scale=0.98)
    b.include_part(mk.build_mk_pipe_bundle_4m, loc=(-5.0, -7.8, 4.55), scale=1.10)
    b.include_part(mk.build_mk_pipe_bundle_4m, loc=(+5.0, -7.8, 4.55), scale=1.10)
    for lx in (-9.6, 0.0, +9.6):
        b.include_part(mk.build_mk_pendant_cage_lamp, loc=(lx, -6.2, 5.15), scale=1.05)

    # Rear Artisan Loft Mezzanine Deck (Y in [+4.4 .. +11.6], Z = +4.4m) + Walkable 2.2m Industrial Staircase!
    b.box((0.0, +8.0, 4.24), (31.2, 7.2, 0.32), "cdi_worn_concrete_floor", bucket="monolith")
    b.box((0.0, +4.42, 4.24), (31.2, 0.24, 0.36), "cdi_tenement_steel", bucket="struct")
    for gx in (-12.0, -8.0, -4.0, 0.0, +4.0, +8.0):
        b.include_part(mk.build_mk_safety_rail_4m, loc=(gx, +4.50, 4.40), scale=0.98)
    b.add_walkable_stair_flight(
        (+12.8, -1.6), z0=0.0, z1=4.4, run_len=5.8, width=2.2, rot_z_deg=0.0,
        tread_mat="cdi_steel_grate", stringer_mat="cdi_tenement_steel", rail_mat="mk_hazard_yellow",
        glass_rail=False, emi_mat="cdi_emi_amber",
    )

    # SIGNATURE 4-BAY NORTH-LIGHT SAWTOOTH GLAZED SKYLIGHT ROOF (Z = 13.2 .. 19.8m!)
    # 4 asymmetric triangular sawtooth ridges stepping boldly across X (-16 -> +16m!)
    # so ALL FOUR industrial sawtooth teeth & glazed skylight bays read dramatically from the street!
    n_teeth = 4
    tooth_w = 32.0 / n_teeth  # 8.0m per sawtooth bay
    z_eave = 13.2
    z_peak = 19.6
    for ti in range(n_teeth):
        x0 = -16.0 + ti * tooth_w
        x_peak = x0 + tooth_w * 0.80
        x1 = x0 + tooth_w
        # Front (-Y = -11.82) & Rear (+Y = +11.82) sawtooth gable infill walls showing unmistakable zig-zag silhouette!
        tri_pts = [(x0, z_eave), (x1, z_eave), (x_peak, z_peak)]
        for sy in (-11.82, +11.82):
            b.extrude_poly(tri_pts, 0.34, axis="Y", center=(0.0, sy, 0.0), mat="cdi_corrugated_steel", bucket="monolith")
            # Warm opaque recessed triangular clerestory louver bay on front sawtooth gable (ZERO glass!)
            b.box((x0 + tooth_w * 0.52, sy - 0.14 if sy < 0 else sy + 0.14, z_eave + 2.15), (3.4, 0.08, 2.2), "cdi_dark_recess", bucket="plate")
            b.box((x0 + tooth_w * 0.52, sy - 0.19 if sy < 0 else sy + 0.19, z_eave + 2.85), (3.0, 0.04, 0.09), "cdi_emi_amber", bucket="raw")
            b.box((x0 + tooth_w * 0.52, sy - 0.18 if sy < 0 else sy + 0.18, z_eave + 3.28), (3.6, 0.18, 0.14), "cdi_corrugated_rust", bucket="mech")
        # Sloped West corrugated steel roof pitch (x0, z_eave) -> (x_peak, z_peak)
        dx_s = x_peak - x0
        dz_s = z_peak - z_eave
        len_s = math.hypot(dx_s, dz_s)
        ang_s = -math.atan2(dz_s, dx_s)
        b.chamfer_box(
            (0.5 * (x0 + x_peak), 0.0, 0.5 * (z_eave + z_peak)),
            (len_s + 0.35, 24.4, 0.34), cut=0.05, mat="cdi_corrugated_steel", bucket="monolith",
            rot=(0.0, ang_s, 0.0),
        )
        # Steep East-facing open north-light steel louver clerestory slats (100% opaque Nanite-safe — ZERO glass!)
        for sl in range(4):
            tf = (sl + 0.5) / 4.0
            sx_l = x_peak + (x1 - x_peak) * tf
            sz_l = z_peak + (z_eave - z_peak) * tf
            b.box((sx_l, 0.0, sz_l), (0.32, 23.4, 0.08), "cdi_tenement_steel", bucket="mech", rot=(0.0, math.radians(24.0), 0.0))
        # Exposed steel roof truss mullions along the clerestory face + oxidized rust ridge beam cap!
        for my in (-9.0, -4.5, 0.0, +4.5, +9.0):
            b.beam((x_peak, my, z_peak), (x1, my, z_eave), 0.22, 0.26, "cdi_tenement_steel", bucket="struct")
        b.chamfer_box((x_peak, 0.0, z_peak + 0.14), (0.58, 24.6, 0.36), cut=0.06, mat="cdi_corrugated_rust", bucket="struct")

    # Wave 6C Tier-3 Gritty Working-Class Workshop Pass (bay tracks, strobes, compressed-air manifolds, drains & corner relief!)
    add_tier3_stratified_building_dress(
        b, W=32.0, D=24.0, H=20.0, wealth_tier="working_class",
        portals=[
            (-9.6, -11.82, 0.0, 4.8, 3.8),
            (0.0,  -11.82, 0.0, 4.8, 3.8),
            (+9.6, -11.82, 0.0, 4.8, 3.8),
        ],
        corner_wall_x=15.9, corner_wall_y=11.9, corner_height=12.8,
        mfd_tile="hull_diag",
    )
    ad = make_cdi_t3_adapter(b, palette_overrides=CDI_T3_WEALTH_PALETTES["working_class"])
    # Flush grated workshop drain segments + interior compressed-air manifold & breaker wall (zero bay/stair blockage!)
    for dx in (-9.6, 0.0, +9.6):
        t3.add_grated_trench_frame(
            ad, center=(dx, -4.0, -0.02), length=4.8, width=0.56, depth=0.06, bar_pitch=0.08,
            frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
        )
    t3.add_flanged_pipe_elbow_manifold(
        ad, center=(-15.5, -2.0, 2.85), pipe_r=0.056, bend_r=0.16, angle_deg=90.0, bolt_count=6,
        rot=(0.0, 0.0, math.pi * 0.5), pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    t3.add_rotary_handwheel_valve(
        ad, center=(-15.5, -2.0, 1.85), radius=0.14, spokes=5, stem_h=0.12,
        rot=(0.0, math.pi * 0.5, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome", nut_mat="brass",
    )
    b.sanitize_opaque_nanite_slots(default_opaque="cdi_tenement_steel")


# ---------------------------------------------------------------------------
# 6. `cdi_civic_library_pavilion_32m` (32×28×22m, Public Cultural Landmark)
# ---------------------------------------------------------------------------
def build_cdi_civic_library_pavilion_32m(b: CityDiversityBuilder) -> None:
    """Monumental cantilevered travertine stone-and-glass civic library/museum pavilion floating
    over broad ceremonial public steps & a wide open glazed reading/exhibition hall."""
    b.add_foundation_skirt(32.0, 28.0, mat="cdi_pearl_limestone")

    # Raised Ceremonial Travertine Plinth Platform (Z = 0.0 -> +1.20m)
    b.box((0.0, +2.4, 0.60), (32.0, 23.2, 1.20), "cdi_pearl_limestone", bucket="mega")
    b.box((0.0, +2.4, 1.21), (31.6, 22.8, 0.04), "cdi_terrazzo_light", bucket="raw")

    # BROAD CEREMONIAL PUBLIC STEPS (22.4m wide, 6 wide travertine treads Z = 0.0 -> +1.20m along -Y!)
    for si in range(6):
        sz = (si + 1) * 0.20
        sy = -13.6 + si * 0.72
        b.chamfer_box((0.0, sy + (5 - si) * 0.36, sz - 0.10), (22.4, (6 - si) * 0.72 + 0.20, 0.20), cut=0.02, mat="cdi_ivory_trim", bucket="plate")
        b.box((0.0, sy - 0.35, sz - 0.03), (22.0, 0.03, 0.025), "cdi_emi_warm", bucket="raw")
    # Flanking sculpted stone cheek-walls, accessible flank ramps & architectural planters
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 13.6, -11.4, 0.60), (4.6, 4.8, 1.20), cut=0.14, mat="cdi_pearl_limestone", bucket="struct")
        b.add_planter_hedge((sx * 13.6, -11.4, 1.20), 3.6, 3.6, box_mat="cdi_ivory_trim", trim_mat="cdi_bronze_louver")

    # WIDE OPEN GLAZED READING & EXHIBITION HALL (Z = 1.2 .. 9.2m, recessed under monumental cantilever!)
    # Solid rear stone archive wall (+Y = +12.6m) & sculpted flank walls (-X/-X = ±14.2m)
    b.box((0.0, +12.6, 5.2), (28.8, 0.55, 8.0), "cdi_pearl_limestone", bucket="monolith")
    b.add_paneled_facade((0.0, +12.24, 5.2), 27.6, 7.4, facing="-Y", n_cols=8, n_rows=2, mat="cdi_cedar_soffit")
    for sx in (-1.0, 1.0):
        b.box((sx * 14.2, +2.0, 5.2), (0.48, 21.4, 8.0), "cdi_pearl_limestone", bucket="monolith")
        b.add_window_bay((sx * 14.44, +2.0, 5.2), 14.0, 6.2, facing="-X" if sx < 0 else "+X",
                         n_mullions=5, visor_overhang=0.35, glass_mat=None,
                         frame_mat="cdi_bronze_louver", visor_mat="cdi_ivory_trim")

    # Front Open Ceremonial Reading Hall Wall (Y = -8.6m): wide 5.2m × 4.2m OPEN portal + tall sun-louvered bays!
    b.add_wall_with_openings(
        (0.0, -8.6, 1.2), 28.4, 8.0, thick=WALL_T, facing="-Y",
        openings=[
            {"pos": -8.6, "w": 9.8, "z0": 0.15, "z1": 7.4, "kind": "window", "mullions": 3, "transom_z": 4.2},
            {"pos":  0.0, "w": 5.2, "z0": 0.0,  "z1": 4.2, "kind": "door"},
            {"pos": +8.6, "w": 9.8, "z0": 0.15, "z1": 7.4, "kind": "window", "mullions": 3, "transom_z": 4.2},
        ],
        wall_mat="cdi_ivory_trim", frame_mat="cdi_bronze_louver", glass_mat=None, emi_mat="cdi_emi_warm",
    )
    # Slender fluted stone-and-bronze colonnade fins standing proudly ahead of the facade
    for fx in (-13.2, -9.6, -6.0, -3.2, +3.2, +6.0, +9.6, +13.2):
        b.chamfer_box((fx, -9.25, 5.2), (0.44, 0.92, 8.0), cut=0.08, mat="cdi_ivory_trim", bucket="struct")
        b.box((fx, -9.72, 5.2), (0.12, 0.08, 7.8), "cdi_bronze_louver", bucket="mech")

    # Furnished Sunlit Exhibition & Reading Hall Interior (Z = +1.2m, clearly visible from plaza!)
    b.include_part(mkv2.build_holo_pedestal_core_luxury, loc=(-4.6, -2.0, 1.2), scale=1.08)
    b.include_part(mkv2.build_holo_pedestal_core_luxury, loc=(+4.6, -2.0, 1.2), scale=1.08)
    b.include_part(mkl.build_mkl_atrium_planter_bench_4m, loc=(-9.4, -3.6, 1.2), rot_deg=(0.0, 0.0, 22.0), scale=0.95)
    b.include_part(mkl.build_mkl_atrium_planter_bench_4m, loc=(+9.4, -3.6, 1.2), rot_deg=(0.0, 0.0, -22.0), scale=0.95)
    b.include_part(mkl.build_mkl_curved_reception_counter_4m, loc=(0.0, +5.4, 1.2), scale=1.05)
    b.include_part(mkl.build_mkl_potted_palm_planter, loc=(-11.6, +5.2, 1.2), scale=1.10)
    b.include_part(mkl.build_mkl_potted_palm_planter, loc=(+11.6, +5.2, 1.2), scale=1.10)
    b.include_part(mkl.build_mkl_ring_chandelier_4m, loc=(0.0, -1.5, 8.75), scale=1.35)
    # Reading Gallery Mezzanine (Z = +5.2m) & Walkable 2.4m Grand Reading Staircase (100% opaque tension rails!)
    b.box((0.0, +9.4, 5.04), (27.6, 6.2, 0.34), "cdi_ivory_trim", bucket="monolith")
    b.add_opaque_tension_balustrade((-11.5, +6.32, 5.20), (+11.5, +6.32, 5.20), height=1.06, post_mat="cdi_slate_titanium", rail_mat="cdi_bronze_louver", emi_mat="cdi_emi_warm")
    b.add_walkable_stair_flight(
        (+11.2, +0.2), z0=1.2, z1=5.2, run_len=5.8, width=2.4, rot_z_deg=0.0,
        tread_mat="cdi_ivory_trim", stringer_mat="cdi_pearl_limestone", rail_mat="cdi_bronze_louver",
        glass_rail=False,
    )

    # MONUMENTAL FLOATING CANTILEVERED STONE ARCHIVE VOLUME (Z = 9.2 .. 18.8m!)
    # Projects a dramatic 4.6m forward over the ceremonial steps (`Y in [-13.6 .. +13.2]`, `32.0m` wide!)
    b.chamfer_box((0.0, -0.2, 14.0), (32.0, 26.8, 9.4), cut=0.45, mat="cdi_pearl_limestone", bucket="mega")
    # Deeply coffered warm-cedar underside cantilever soffit glowing warmly onto the ceremonial steps!
    b.box((0.0, -11.0, 9.26), (31.4, 5.2, 0.18), "cdi_cedar_soffit", bucket="plate")
    for cx in (-12.0, -8.0, -4.0, 0.0, +4.0, +8.0, +12.0):
        b.box((cx, -11.0, 9.16), (0.36, 5.0, 0.24), "cdi_ivory_trim", bucket="struct")
    b.box((0.0, -13.2, 9.18), (29.2, 0.12, 0.06), "cdi_emi_warm", bucket="raw")

    # Panoramic Opaque Recessed Ribbon Clerestory & Rhythmic Architectural Brise-Soleil Stone Fins (ZERO glass!)
    b.box((0.0, -13.52, 14.0), (29.6, 0.16, 4.8), "cdi_dark_recess", bucket="plate")
    b.box((0.0, +13.12, 14.0), (29.6, 0.16, 4.8), "cdi_dark_recess", bucket="plate")
    b.box((0.0, -13.58, 16.15), (28.8, 0.05, 0.10), "cdi_emi_warm", bucket="raw")
    for sx in (-15.92, +15.92):
        b.box((sx, -0.2, 14.0), (0.16, 24.4, 4.8), "cdi_dark_recess", bucket="plate")
    # Crisp vertical travertine brise-soleil blades framing the ribbon bay
    for bx in range(-14, 15, 2):
        b.chamfer_box((float(bx), -13.78, 14.0), (0.28, 0.85, 5.4), cut=0.05, mat="cdi_ivory_trim", bucket="struct")
        b.chamfer_box((float(bx), +13.38, 14.0), (0.28, 0.72, 5.4), cut=0.05, mat="cdi_ivory_trim", bucket="struct")
    for by in range(-11, 12, 2):
        for sx in (-16.18, +16.18):
            b.chamfer_box((sx, float(by), 14.0), (0.72, 0.28, 5.4), cut=0.05, mat="cdi_ivory_trim", bucket="struct")
    # Crisp upper cornice fascia & civic cultural plaque
    b.chamfer_box((0.0, -0.2, 18.75), (32.6, 27.4, 0.56), cut=0.35, mat="cdi_ivory_trim", bucket="monolith")
    b.box((0.0, -13.66, 17.55), (6.4, 0.24, 1.10), "cdi_bronze_louver", bucket="mech")
    b.atlas_quad((0.0, -13.80, 17.55), 5.6, 0.88, atlas="signage", region="hydro_dome_a", facing="-Y")

    # Recessed Monumental Clerestory Reading Skylight Lantern (Z = 19.0 .. 22.0m — open bronze louver crown, ZERO glass!)
    b.chamfer_box((0.0, -0.2, 20.4), (21.6, 16.4, 2.8), cut=0.32, mat="cdi_ivory_trim", bucket="monolith")
    b.box((0.0, -8.42, 20.3), (19.6, 0.14, 1.8), "cdi_dark_recess", bucket="plate")
    b.box((0.0, +8.02, 20.3), (19.6, 0.14, 1.8), "cdi_dark_recess", bucket="plate")
    for lx in range(-8, 9, 2):
        b.box((float(lx), -0.2, 21.88), (0.24, 16.8, 0.34), "cdi_bronze_louver", bucket="struct")
    for ly in (-5.6, -2.8, 0.0, +2.8, +5.6):
        b.box((0.0, ly - 0.2, 21.74), (20.2, 0.24, 0.14), "cdi_ivory_trim", bucket="mech", rot=(math.radians(22.0), 0.0, 0.0))

    # Wave 6C Tier-3 Civic Cultural Landmark Pass (portal hardware, holo collars, cantilever gussets & corner relief!)
    add_tier3_stratified_building_dress(
        b, W=32.0, D=28.0, H=22.0, wealth_tier="mid_tier",
        palette_overrides={"hull": "cdi_ivory_trim", "frame": "cdi_bronze_louver", "accent": "cdi_bronze_louver", "emi_warm": "cdi_emi_warm"},
        portals=[(0.0, -8.6, 1.2, 5.2, 4.2)],
        holo_emitters=[(-4.6, -2.0, 1.22, 0.26), (+4.6, -2.0, 1.22, 0.26)],
        corner_wall_x=14.4, corner_wall_y=12.8, corner_height=7.8, z_floor=1.2,
        mfd_tile="nav_starchart",
    )
    b.sanitize_opaque_nanite_slots(default_opaque="cdi_bronze_louver")


# ===========================================================================
# GROUP B — 6 TRUE WALKABLE MULTI-FLOOR STREET-LEVEL INTERIORS
# (Every single one open, furnished, navigable, and supporting cutaway_roof!)
# ===========================================================================

# ---------------------------------------------------------------------------
# 7. `cdi_interior_city_cantina_bar_16m` (16×16×8.4m, 2 Walkable Floors!)
# ---------------------------------------------------------------------------
def build_cdi_interior_city_cantina_bar_16m(b: CityDiversityBuilder, *, cutaway_roof: bool = False) -> None:
    """Warm moody 2-level sci-fi city cantina bar: open street portal, curved illuminated bar
    counter, stools, sunken seating booths, glowing bottle wall & open staircase climbing to
    a Z = +4.0 m VIP mezzanine balcony overlooking the bar!"""
    W, D, H = 16.0, 16.0, 8.4
    hw, hd = W * 0.5, D * 0.5
    b.add_foundation_skirt(W, D, mat="cdi_terrazzo_dark")

    # 1. Walkable Ground Floor (Z = 0.0): dark honed basalt terrazzo w/ warm brass lane inlays!
    b.box((0.0, 0.0, -0.16), (W, D, 0.32), "cdi_terrazzo_dark", bucket="monolith")
    # Warm cedar floor deck zone under booths (-X) & inlaid brass trim strip down main walk lane
    b.box((-5.2, -0.4, 0.012), (4.6, 11.4, 0.024), "cdi_cedar_soffit", bucket="raw")
    for bx in (-2.9, +0.9):
        b.box((bx, -0.4, 0.014), (0.08, 14.2, 0.022), "cdi_bronze_louver", bucket="fine")
    b.box((-1.0, -6.2, 0.015), (3.4, 0.12, 0.020), "cdi_emi_amber", bucket="raw")

    # 2. Thick Opaque Structural Enclosure Walls (`WALL_T = 0.34 m`, ZERO Lumen light leaks, ZERO glass!)
    # Front street wall (-Y = -7.83m): wide 3.4m × 3.2m OPEN portal + open framed architectural storefront bays!
    b.add_wall_with_openings(
        (0.0, -hd + WALL_T * 0.5, 0.0), W, H, thick=WALL_T, facing="-Y",
        openings=[
            {"pos": -5.4, "w": 3.2, "z0": 0.65, "z1": 3.4, "kind": "window", "mullions": 1},
            {"pos": -1.6, "w": 3.4, "z0": 0.0,  "z1": 3.2, "kind": "door"},
            {"pos": +4.0, "w": 5.4, "z0": 0.65, "z1": 3.4, "kind": "window", "mullions": 2},
        ],
        wall_mat="cdi_cantina_plaster", frame_mat="cdi_bronze_louver", glass_mat=None, emi_mat="cdi_emi_amber",
    )
    # Upper front facade louvered architectural bays + sculptural cantilevered awning canopy!
    b.add_window_bay((-5.0, -hd - 0.04, 5.8), 4.6, 2.2, facing="-Y", n_mullions=2, visor_overhang=0.45,
                     glass_mat=None, frame_mat="cdi_bronze_louver", visor_mat="cdi_gunmetal_diagrid")
    b.add_window_bay((+3.4, -hd - 0.04, 5.8), 6.2, 2.2, facing="-Y", n_mullions=3, visor_overhang=0.45,
                     glass_mat=None, frame_mat="cdi_bronze_louver", visor_mat="cdi_gunmetal_diagrid")
    b.chamfer_box((0.0, -hd - 0.95, 3.82), (W + 0.4, 2.1, 0.34), cut=0.14, mat="cdi_gunmetal_diagrid", bucket="struct")
    b.box((0.0, -hd - 1.98, 3.74), (W - 0.6, 0.06, 0.08), "cdi_emi_amber", bucket="raw")
    b.box((0.0, -hd - 1.98, 3.92), (W - 2.4, 0.06, 0.06), "cdi_emi_magenta", bucket="raw")
    b.chamfer_box((-1.6, -hd - 1.95, 4.35), (4.6, 0.10, 0.94), cut=0.02, mat="cdi_gunmetal_diagrid", bucket="mech")
    b.atlas_quad((-1.6, -hd - 2.02, 4.35), 4.4, 0.82, atlas="signage", region="sector_07_transit", facing="-Y")
    b.include_part(mkf.build_mkf_neon_blade_sign_unit, loc=(-7.85, -hd - 0.8, 3.6), rot_deg=(0.0, 0.0, 90.0), scale=0.95)

    # Rich interior architectural detailing on the tall South double-height wall above the doorway/windows!
    # (Eliminates bare plaster expanse above Z=3.6m in Shot 2!)
    b.box((0.0, -hd + 0.40, 3.82), (W - 0.7, 0.16, 0.24), "cdi_bronze_louver", bucket="mech")
    b.box((0.0, -hd + 0.40, 7.65), (W - 0.7, 0.16, 0.24), "cdi_bronze_louver", bucket="mech")
    # Vertical fluted cedar acoustic timber slats & warm vertical bronze sconces flanking glowing wall monitors!
    for sx in (-6.6, -4.4, -0.2, +2.0, +6.6):
        b.box((sx, -hd + 0.42, 5.75), (0.34, 0.14, 3.65), "cdi_cedar_soffit", bucket="plate")
        b.box((sx, -hd + 0.50, 5.75), (0.06, 0.06, 1.85), "cdi_emi_amber", bucket="raw")
    for wx, tile in ((-2.2, "nav_starchart"), (+4.3, "flight_departures")):
        b.chamfer_box((wx, -hd + 0.44, 5.75), (3.1, 0.16, 1.85), cut=0.04, mat="cdi_gunmetal_diagrid", bucket="mech")
        b.atlas_quad((wx, -hd + 0.54, 5.75), 2.85, 1.60, atlas="ui", region=tile, facing="+Y")
        b.box((wx, -hd + 0.52, 4.78), (2.9, 0.08, 0.05), "cdi_emi_amber", bucket="raw")

    # Rear (+Y), West (-X), East (+X) solid walls with rich interior cedar wainscot + plaster paneling!
    b.box((0.0, +hd - WALL_T * 0.5, H * 0.5), (W, WALL_T, H), "cdi_cantina_plaster", bucket="monolith")
    b.box((-hw + WALL_T * 0.5, 0.0, H * 0.5), (WALL_T, D, H), "cdi_cantina_plaster", bucket="monolith")
    b.box((+hw - WALL_T * 0.5, 0.0, H * 0.5), (WALL_T, D, H), "cdi_cantina_plaster", bucket="monolith")
    # Warm fluted cedar architectural dado + horizontal bronze trim rails around interior perimeter
    b.box((0.0, +hd - 0.42, 1.15), (W - 0.8, 0.14, 2.3), "cdi_cedar_soffit", bucket="plate")
    b.box((-hw + 0.42, 0.0, 1.15), (0.14, D - 0.8, 2.3), "cdi_cedar_soffit", bucket="plate")
    b.box((+hw - 0.42, 0.0, 1.15), (0.14, D - 0.8, 2.3), "cdi_cedar_soffit", bucket="plate")
    # Interior decorative structural timber-and-bronze pilasters along side walls (zero bare walls!)
    for py in (-5.0, -1.5, +2.0, +5.5):
        b.box((-hw + 0.46, py, H * 0.5), (0.28, 0.34, H - 0.2), "cdi_gunmetal_diagrid", bucket="struct")
        b.box((+hw - 0.46, py, H * 0.5), (0.28, 0.34, H - 0.2), "cdi_gunmetal_diagrid", bucket="struct")
        b.box((-hw + 0.62, py, 2.6), (0.05, 0.10, 1.4), "cdi_emi_amber", bucket="raw")
        b.box((+hw - 0.62, py, 2.6), (0.05, 0.10, 1.4), "cdi_emi_amber", bucket="raw")

    # 3. HERO CURVED ILLUMINATED SCI-FI BAR COUNTER, STOOLS & GLOWING BOTTLE WALL (East Half!)
    # Main `mkf_cantina_bar_module_4m` facing -X into the open floor (includes 3 built-in red swivel stools!)
    b.include_part(mkf.build_mkf_cantina_bar_module_4m, loc=(+3.6, +0.2, 0.0), rot_deg=(0.0, 0.0, -90.0), scale=1.06)
    # Trim the North (+Y) end-cap of the bar module with rich cedar paneling & glowing bronze brass corner rail!
    b.chamfer_box((+3.92, +2.38, 0.54), (1.02, 0.14, 1.06), cut=0.03, mat="cdi_cedar_soffit", bucket="plate")
    b.box((+3.92, +2.46, 0.10), (0.86, 0.04, 0.06), "cdi_emi_amber", bucket="raw")
    b.box((+3.92, +2.46, 0.96), (0.86, 0.04, 0.06), "cdi_bronze_louver", bucket="fine")
    # Bespoke sweeping curved illuminated brass-and-amber South bar wrap extending toward storefront!
    b.arc_extrude_profile(
        [(1.25, 0.0), (2.02, 0.0), (2.02, 1.02), (2.18, 1.02), (2.18, 1.12), (1.18, 1.12), (1.18, 1.02), (1.25, 1.02)],
        ang_start_deg=-95.0, ang_end_deg=+12.0, segs_arc=22,
        center=(+5.25, -2.05, 0.0), mat="cdi_cedar_soffit", bucket="plate",
    )
    # Recessed glowing amber bar toe-kick & under-lip LED ribbon wrapping the curved bar!
    b.arc_extrude_profile(
        [(2.00, 0.08), (2.07, 0.08), (2.07, 0.16), (2.00, 0.16)],
        ang_start_deg=-92.0, ang_end_deg=+10.0, segs_arc=20,
        center=(+5.25, -2.05, 0.0), mat="cdi_emi_amber", bucket="raw",
    )
    b.arc_extrude_profile(
        [(2.06, 0.94), (2.14, 0.94), (2.14, 1.01), (2.06, 1.01)],
        ang_start_deg=-92.0, ang_end_deg=+10.0, segs_arc=20,
        center=(+5.25, -2.05, 0.0), mat="cdi_emi_warm", bucket="raw",
    )
    # 4 Additional Sculpted Brass Bar Stools cleanly spaced ONLY along the curved South wrap (ZERO overlap!)
    stool_pts = [
        (+2.82, -2.55), (+3.65, -3.45), (+4.75, -4.08), (+5.95, -4.28),
    ]
    for sx, sy in stool_pts:
        b.add_bar_stool((sx, sy, 0.0), industrial=False)

    # SOARING BACKLIT GLOWING BOTTLE WALL along East wall (`X = +7.30, Y ∈ [-3.2 .. +2.8], Z = 0.8 .. 4.6m`)!
    b.chamfer_box((+7.38, -0.2, 2.55), (0.48, 6.2, 3.9), cut=0.06, mat="cdi_gunmetal_diagrid", bucket="struct")
    # Glowing warm amber & rose backlit translucent acrylic backdrop panels behind the liquor shelves
    b.box((+7.22, -0.2, 2.55), (0.06, 5.7, 3.4), "cdi_emi_amber", bucket="raw")
    b.box((+7.18, -0.2, 4.48), (0.56, 6.0, 0.14), "cdi_bronze_louver", bucket="mech")
    # 5 Floating glass-and-bronze display shelves packed with 45 glowing amber/emerald/cyan bottles!
    bottle_mats = ["mkf_bottle_amber", "mkf_bottle_green", "cdi_emi_cyan", "cdi_emi_magenta", "mkf_bottle_amber"]
    for si, sz in enumerate((1.15, 1.80, 2.45, 3.10, 3.75)):
        b.box((+7.12, -0.2, sz), (0.44, 5.7, 0.045), "cdi_bronze_louver", bucket="mech")
        for bi in range(9):
            by = -2.65 + bi * 0.66 + (si % 2) * 0.14
            bh = 0.28 + ((bi * 7 + si * 3) % 4) * 0.045
            bmat = bottle_mats[(bi + si) % len(bottle_mats)]
            b.bar_bottle((+7.06, by, sz + 0.025), height=bh, radius=0.036, mat=bmat)
    # Floating backlit bar-menu / sports-telemetry OLED screens mounted above the bottle wall!
    for sy, tile in ((-1.6, "flight_departures"), (+1.4, "subspace_comms")):
        b.chamfer_box((+7.25, sy, 5.45), (0.18, 2.35, 1.35), cut=0.04, mat="cdi_gunmetal_diagrid", bucket="mech")
        b.atlas_quad((+7.14, sy, 5.45), 2.15, 1.15, atlas="ui", region=tile, facing="-X")

    # 4. SUNKEN COZY SEATING BOOTHS & CANTINA PROPS (West Wall, Z = 0.0)
    for by in (-3.6, -0.2, +3.2):
        b.include_part(mkf.build_mkf_padded_booth_table_4m, loc=(-5.8, by, 0.0), rot_deg=(0.0, 0.0, +90.0), scale=0.92)
    b.include_part(mkf.build_mkf_holo_bounty_jukebox, loc=(+6.8, -6.2, 0.0), rot_deg=(0.0, 0.0, -42.0), scale=1.02)
    b.include_part(mkl.build_mkl_vending_dispenser_unit, loc=(+6.8, +4.0, 0.0), rot_deg=(0.0, 0.0, -90.0), scale=0.92)

    # 5. WALKABLE OPEN MEZZANINE STAIRCASE (`2.2m` wide, Z = 0.0 -> +4.0m!) & VIP MEZZANINE BALCONY!
    # Climbs cleanly along North wall (+Y = +6.0m) from East (X = +4.8, Z=0.0) -> West (X = -0.6, Z=+4.0)!
    b.add_walkable_stair_flight(
        (+4.8, +6.0), z0=0.0, z1=4.0, run_len=5.4, width=2.2, rot_z_deg=+90.0,
        tread_mat="cdi_cedar_soffit", stringer_mat="cdi_gunmetal_diagrid", rail_mat="cdi_bronze_louver",
        glass_rail=False, emi_mat="cdi_emi_amber", rail_left=True, rail_right=False,
    )
    # L-Shaped VIP Mezzanine Balcony Slab (Z = +4.0m):
    # West Gallery Wing (X in [-7.66 .. -3.0], Y in [-5.2 .. +7.66]) + North Lounge Landing (X in [-3.0 .. -0.5], Y in [+4.4 .. +7.66])
    b.box((-5.33, +1.23, 3.84), (4.66, 12.86, 0.34), "cdi_terrazzo_dark", bucket="monolith")
    b.box((-1.75, +6.03, 3.84), (2.56, 3.26, 0.34), "cdi_terrazzo_dark", bucket="monolith")
    # Warm timber underside soffits + bronze balcony fascia + warm cove LED ribbon!
    b.box((-5.33, +1.23, 3.65), (4.60, 12.76, 0.05), "cdi_cedar_soffit", bucket="raw")
    b.box((-2.96, +1.23, 3.84), (0.14, 12.86, 0.38), "cdi_bronze_louver", bucket="mech")
    b.box((-2.88, +1.23, 3.74), (0.04, 12.60, 0.06), "cdi_emi_warm", bucket="raw")
    # Slim sculptural bronze support columns cleanly tucked along balcony edge (clear of doorway sightlines!)
    for cy in (-4.8, -0.4, +4.2):
        b.cylinder((-3.25, cy, 1.85), 0.14, 3.70, "cdi_gunmetal_diagrid", segs=12, bucket="smooth")
        b.ring((-3.25, cy, 3.55), 0.18, 0.13, 0.12, "cdi_bronze_louver", segs=12, bucket="fine")
    # 100% Opaque Nanite-safe bronze & stainless tension-cable balustrades overlooking the double-height cantina bar!
    b.add_opaque_tension_balustrade((-3.05, -5.12, 4.02), (-3.05, +4.46, 4.02), height=1.06, post_mat="cdi_gunmetal_diagrid", rail_mat="cdi_bronze_louver", emi_mat="cdi_emi_amber")
    b.add_opaque_tension_balustrade((-7.55, -5.12, 4.02), (-3.05, -5.12, 4.02), height=1.06, post_mat="cdi_gunmetal_diagrid", rail_mat="cdi_bronze_louver", emi_mat="cdi_emi_amber")
    b.add_opaque_tension_balustrade((-3.05, +4.46, 4.02), (-0.50, +4.46, 4.02), height=1.06, post_mat="cdi_gunmetal_diagrid", rail_mat="cdi_bronze_louver", emi_mat="cdi_emi_amber")

    # VIP Mezzanine Lounge Furnishing (Z = +4.0m — clearly visible in both Shot 2 & Shot 4!)
    b.include_part(mkl.build_mkl_lounge_sofa_curved, loc=(-5.8, -2.0, 4.02), rot_deg=(0.0, 0.0, +90.0), scale=0.92)
    b.include_part(mkl.build_mkl_holo_coffee_table, loc=(-4.3, -2.0, 4.02), rot_deg=(0.0, 0.0, +90.0), scale=0.92)
    b.include_part(mkf.build_mkf_padded_booth_table_4m, loc=(-5.8, +2.8, 4.02), rot_deg=(0.0, 0.0, +90.0), scale=0.90)
    b.include_part(mkl.build_mkl_potted_palm_planter, loc=(-6.2, +6.2, 4.02), scale=0.88)

    # 6. Suspended Warm Lighting & Enclosed Roof Deck (skipped ONLY if cutaway_roof=True for Shot 4!)
    if not cutaway_roof:
        b.box((0.0, 0.0, H - 0.18), (W + 0.2, D + 0.2, 0.38), "cdi_gunmetal_diagrid", bucket="monolith")
        b.box((0.0, 0.0, H - 0.40), (W - 0.6, D - 0.6, 0.08), "cdi_cedar_soffit", bucket="plate")
        # Architectural ceiling coffers & warm backlit skylight slit
        for ry in (-4.8, 0.0, +4.8):
            b.box((0.0, ry, H - 0.56), (W - 0.7, 0.36, 0.32), "cdi_gunmetal_diagrid", bucket="struct")
        b.include_part(mkl.build_mkl_ring_chandelier_4m, loc=(+0.6, -1.6, H - 0.44), scale=0.96)
        for ly in (-3.6, -0.6, +2.4):
            b.include_part(mk.build_mk_pendant_cage_lamp, loc=(+2.8, ly, H - 0.44), scale=1.08)
        b.include_part(mk.build_mk_pendant_cage_lamp, loc=(-5.2, -1.6, H - 0.44), scale=0.95)
        b.include_part(mk.build_mk_pendant_cage_lamp, loc=(-5.2, +2.8, H - 0.44), scale=0.95)
        # Parapet roof trim
        for sy in (-hd + 0.18, +hd - 0.18):
            b.box((0.0, sy, H + 0.35), (W + 0.2, 0.36, 0.70), "cdi_cantina_plaster", bucket="struct")
        for sx in (-hw + 0.18, +hw - 0.18):
            b.box((sx, 0.0, H + 0.35), (0.36, D + 0.2, 0.70), "cdi_cantina_plaster", bucket="struct")
    else:
        # Clean dark cutaway wall top caps so Shot 4 floorplan reads like an architectural blueprint!
        for sy in (-hd + WALL_T * 0.5, +hd - WALL_T * 0.5):
            b.box((0.0, sy, H + 0.02), (W, WALL_T + 0.04, 0.06), "cdi_gunmetal_diagrid", bucket="raw")
        for sx in (-hw + WALL_T * 0.5, +hw - WALL_T * 0.5):
            b.box((sx, 0.0, H + 0.02), (WALL_T + 0.04, D, 0.06), "cdi_gunmetal_diagrid", bucket="raw")

    # 7. Wave 5B Tier-3 AAA Architectural Detail Pass (walls, ceiling coffers, HVAC ducts, doorway hardware, bar drains)
    add_tier3_interior_shell_dress(
        b, W=W, D=D, H=H, Z2=4.0, cutaway_roof=cutaway_roof,
        palette_overrides={"hull": "cdi_cedar_soffit", "accent": "cdi_bronze_louver", "emi_warm": "cdi_emi_amber"},
        baseboard_mat="cdi_gunmetal_diagrid", wainscot_mat="cdi_bronze_louver", duct_mat="cdi_gunmetal_diagrid",
        emi_key="emi_amber", emi_slot="cdi_emi_amber",
        front_door=(-1.6, 3.4, 3.2),
        column_bases=[(-3.25, -4.8, 0.0), (-3.25, -0.4, 0.0), (-3.25, +4.2, 0.0)],
        mfd_tile="flight_departures",
    )
    ad = make_cdi_t3_adapter(b, palette_overrides={"hull": "cdi_cedar_soffit", "accent": "cdi_bronze_louver"})
    # Behind-bar flush service drain grate & recessed bottle-wall chiller drawers (strictly behind bar counter!)
    t3.add_grated_trench_frame(
        ad, center=(+5.65, -0.2, -0.02), length=4.2, width=0.42, depth=0.06, bar_pitch=0.07,
        rot=(0.0, 0.0, math.pi * 0.5), frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
    )
    for dy in (-1.4, 0.0, +1.4):
        t3.add_recessed_drawer_pull_front(
            ad, center=(+7.10, dy, 0.56), width=0.68, height=0.28, thick=0.026,
            rot=(0.0, 0.0, -math.pi * 0.5), front_mat="wood", recess_mat="dark", pull_mat="brass", trim_mat="gunmetal",
        )
    b.sanitize_opaque_nanite_slots(default_opaque="cdi_bronze_louver")


# ---------------------------------------------------------------------------
# 8. `cdi_interior_tech_market_shop_16m` (16×14×5.2m, Walkable Sci-Fi Boutique)
# ---------------------------------------------------------------------------
def build_cdi_interior_tech_market_shop_16m(b: CityDiversityBuilder, *, cutaway_roof: bool = False) -> None:
    """Open glazed storefront portal -> bright sci-fi gear/avionics boutique with illuminated
    glass display counters, wall shelving, readable UI terminal kiosks, checkout & stockroom!"""
    W, D, H = 16.0, 14.0, (3.65 if cutaway_roof else 5.2)
    hw, hd = W * 0.5, D * 0.5
    b.add_foundation_skirt(W, D, mat="cdi_terrazzo_dark")

    # 1. Bright Honed Civic Terrazzo Floor (Z = 0.0) w/ crisp recessed cyan/emerald aisle guides!
    b.box((0.0, 0.0, -0.16), (W, D, 0.32), "cdi_terrazzo_light", bucket="monolith")
    b.box((0.0, -1.6, 0.010), (11.6, 8.6, 0.02), "cdi_clinic_floor", bucket="raw")
    for fx in (-2.4, +2.4):
        b.box((fx, -1.6, 0.014), (0.08, 8.4, 0.018), "cdi_emi_cyan", bucket="raw")
    b.box((0.0, +5.2, 0.010), (15.2, 3.0, 0.02), "cdi_worn_concrete_floor", bucket="raw")

    # 2. Front Storefront Wall (-Y = -6.83m): Wide 3.6m × 3.2m OPEN portal + open framed architectural windows (ZERO glass!)
    b.add_wall_with_openings(
        (0.0, -hd + WALL_T * 0.5, 0.0), W, H, thick=WALL_T, facing="-Y",
        openings=[
            {"pos": -4.8, "w": 4.8, "z0": 0.40, "z1": min(3.5, H - 0.12), "kind": "window", "mullions": 2},
            {"pos":  0.0, "w": 3.6, "z0": 0.0,  "z1": 3.2, "kind": "door"},
            {"pos": +4.8, "w": 4.8, "z0": 0.40, "z1": min(3.5, H - 0.12), "kind": "window", "mullions": 2},
        ],
        wall_mat="cdi_pearl_titanium", frame_mat="cdi_slate_titanium", glass_mat=None, emi_mat="cdi_emi_cyan",
    )
    if not cutaway_roof:
        # Sleek cantilevered storefront canopy w/ glowing emerald-cyan fascia & solid-backed signage!
        b.chamfer_box((0.0, -hd - 0.90, 3.92), (W + 0.4, 2.0, 0.34), cut=0.14, mat="cdi_slate_titanium", bucket="struct")
        b.box((0.0, -hd - 1.88, 3.84), (W - 0.4, 0.06, 0.08), "cdi_emi_cyan", bucket="raw")
        b.box((0.0, -hd - 1.88, 4.02), (W - 2.0, 0.06, 0.06), "cdi_emi_emerald", bucket="raw")
        b.chamfer_box((0.0, -hd - 1.85, 4.46), (5.4, 0.10, 0.98), cut=0.02, mat="cdi_slate_titanium", bucket="mech")
        b.atlas_quad((0.0, -hd - 1.92, 4.46), 5.2, 0.86, atlas="signage", region="airlock_pressurized", facing="-Y")
        b.atlas_quad((-5.2, -hd - 0.12, 4.46), 3.6, 0.76, atlas="signage", region="mag_lock_deck", facing="-Y")
        b.atlas_quad((+5.2, -hd - 0.12, 4.46), 3.6, 0.76, atlas="signage", region="hydro_dome_a", facing="-Y")

    # Side & Rear Perimeter Opaque Walls (Z = 0..5.2m)
    b.box((0.0, +hd - WALL_T * 0.5, H * 0.5), (W, WALL_T, H), "cdi_clinic_ceramic", bucket="monolith")
    b.box((-hw + WALL_T * 0.5, 0.0, H * 0.5), (WALL_T, D, H), "cdi_clinic_ceramic", bucket="monolith")
    b.box((+hw - WALL_T * 0.5, 0.0, H * 0.5), (WALL_T, D, H), "cdi_clinic_ceramic", bucket="monolith")

    # Back Stockroom Partition Wall (Y = +3.6m) w/ REAL OPEN Framed Doorway (`2.4m × 2.8m` at X = -2.4m)!
    b.add_wall_with_openings(
        (0.0, +3.6, 0.0), W - 0.68, H - 0.2, thick=0.28, facing="-Y",
        openings=[
            {"pos": -2.4, "w": 2.4, "z0": 0.0, "z1": 2.8, "kind": "door"},
            {"pos": +3.4, "w": 5.2, "z0": 1.4, "z1": 3.4, "kind": "window", "mullions": 2},
        ],
        wall_mat="cdi_clinic_ceramic", frame_mat="cdi_slate_titanium", glass_mat=None, emi_mat="cdi_emi_emerald",
    )
    b.atlas_quad((-2.4, +3.43, 3.25), 2.2, 0.44, atlas="signage", region="restricted_access", facing="-Y")

    # 3. ILLUMINATED OPEN-FRAME SHOWCASE DISPLAY COUNTERS & HOLO-PEDESTALS (Center Showroom — ZERO glass!)
    b.add_display_case((-4.2, -3.4, 0.0), (2.6, 1.1, 1.35), rot_z_deg=0.0, emi_mat="cdi_emi_cyan", artifact_kind="stasis", open_hood=True)
    b.add_display_case((+4.2, -3.4, 0.0), (2.6, 1.1, 1.35), rot_z_deg=0.0, emi_mat="cdi_emi_emerald", artifact_kind="core", open_hood=True)
    b.add_display_case((-4.2, +0.2, 0.0), (2.6, 1.1, 1.35), rot_z_deg=0.0, emi_mat="cdi_emi_emerald", artifact_kind="core", open_hood=True)
    b.include_part(mkv2.build_holo_pedestal_core_luxury, loc=(0.0, -1.6, 0.0), scale=0.92)

    # 4. BACKLIT WALL SHELVING & PRODUCT DISPLAY BAYS along West (-X) and East (+X) walls!
    for sgn, rot_d, tile in ((-1.0, +90.0, "hull_diag"), (+1.0, -90.0, "flight_hud")):
        wx = sgn * (hw - 0.82)
        b.include_part(mkv2.build_cabinet_core_luxury, loc=(wx, -3.6, 0.0), rot_deg=(0.0, 0.0, rot_d), scale=0.98)
        b.include_part(mkv2.build_cabinet_core_luxury, loc=(wx, +0.4, 0.0), rot_deg=(0.0, 0.0, rot_d), scale=0.98)
        # Backlit glowing glass merchandise shelf alcove between cabinets
        b.chamfer_box((sgn * (hw - 0.56), -1.6, 1.45), (0.48, 2.2, 2.7), cut=0.04, mat="cdi_slate_titanium", bucket="plate")
        b.box((sgn * (hw - 0.72), -1.6, 1.45), (0.04, 1.9, 2.3), "cdi_emi_cyan" if sgn < 0 else "cdi_emi_emerald", bucket="raw")
        for sz in (0.75, 1.35, 1.95):
            b.box((sgn * (hw - 0.66), -1.6, sz), (0.38, 1.95, 0.04), "cdi_pearl_titanium", bucket="mech")
        # Crisp readable overhead product spec OLED banner!
        b.chamfer_box((sgn * (hw - 0.44), -1.6, 3.45), (0.14, 2.8, 1.15), cut=0.03, mat="cdi_gunmetal_diagrid", bucket="mech")
        b.atlas_quad((sgn * (hw - 0.53), -1.6, 3.45), 2.55, 0.96, atlas="ui", region=tile, facing="+X" if sgn < 0 else "-X")

    # 5. READABLE `ui_screens_atlas` TERMINAL KIOSKS & CURVED CHECKOUT COUNTER
    b.include_part(mkl.build_mkl_holo_directory_kiosk, loc=(-0.2, +1.8, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=0.92)
    b.include_part(mkl.build_mkl_curved_reception_counter_4m, loc=(+4.0, +1.4, 0.0), rot_deg=(0.0, 0.0, -24.0), scale=0.94)
    b.include_part(mk.build_mk_int_ergo_chair, loc=(+4.6, +2.6, 0.0), rot_deg=(0.0, 0.0, -24.0), scale=0.94)
    # Wall-mounted dual spec kiosks near front showroom corners
    for kx, tile in ((-6.4, "nav_starchart"), (+6.4, "power_grid")):
        b.chamfer_box((kx, +3.25, 1.45), (1.35, 0.24, 1.95), cut=0.04, mat="cdi_slate_titanium", bucket="mech")
        b.atlas_quad((kx, +3.11, 1.65), 1.15, 0.82, atlas="ui", region=tile, facing="-Y")

    # 6. FURNISHED BACK STOCKROOM (Y in [+3.8 .. +6.6], visible right through the open stockroom doorway!)
    b.include_part(mkf.build_mkf_strapped_cargo_cluster, loc=(-4.6, +5.2, 0.0), rot_deg=(0.0, 0.0, 12.0), scale=0.96)
    b.include_part(mkf.build_mkf_strapped_cargo_cluster, loc=(+1.6, +5.2, 0.0), rot_deg=(0.0, 0.0, -18.0), scale=0.92)
    b.include_part(mkl.build_mkl_crew_locker_bank_4m, loc=(+5.2, +6.0, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=0.90)

    # 7. Bright Recessed Retail Ceiling Light Grid (omitted when cutaway_roof=True!)
    if not cutaway_roof:
        b.box((0.0, 0.0, H - 0.18), (W + 0.2, D + 0.2, 0.36), "cdi_pearl_titanium", bucket="monolith")
        for lx in (-4.4, 0.0, +4.4):
            for ly in (-3.6, +0.4):
                b.box((lx, ly, H - 0.38), (2.6, 0.95, 0.05), "cdi_emi_warm", bucket="raw")
                b.box((lx, ly, H - 0.36), (2.78, 1.12, 0.08), "cdi_slate_titanium", bucket="mech")
        b.box((-2.2, +5.2, H - 0.38), (4.8, 0.45, 0.05), "cdi_emi_warm", bucket="raw")
    else:
        for sy in (-hd + WALL_T * 0.5, +hd - WALL_T * 0.5):
            b.box((0.0, sy, H + 0.02), (W, WALL_T + 0.04, 0.06), "cdi_slate_titanium", bucket="raw")
        for sx in (-hw + WALL_T * 0.5, +hw - WALL_T * 0.5):
            b.box((sx, 0.0, H + 0.02), (WALL_T + 0.04, D, 0.06), "cdi_slate_titanium", bucket="raw")

    # 8. Wave 5B Tier-3 AAA Architectural Detail Pass (tech retail ceiling coffers, HVAC ducts, stockroom portal hardware)
    add_tier3_interior_shell_dress(
        b, W=W, D=D, H=H, Z2=None, cutaway_roof=cutaway_roof,
        palette_overrides={"hull": "cdi_pearl_titanium", "accent": "cdi_clinic_teal"},
        baseboard_mat="cdi_slate_titanium", wainscot_mat="cdi_pearl_titanium", duct_mat="cdi_slate_titanium",
        emi_key="emi_cyan", emi_slot="cdi_emi_cyan",
        front_door=(0.0, 3.6, 3.2),
        holo_emitters=[(0.0, -1.6, 0.96, 0.18)],
        mfd_tile="flight_hud",
    )
    ad = make_cdi_t3_adapter(b, palette_overrides={"hull": "cdi_pearl_titanium", "accent": "cdi_clinic_teal"})
    # Stockroom doorway overhead sliding rail track + biometric keypad (strictly clear of open 2.4x2.8m portal!)
    t3.add_sliding_door_track_and_seal(
        ad, center=(-2.4, +3.44, 2.90), length=3.20, track_w=0.14, track_h=0.082, is_overhead=True,
        track_mat="gunmetal", rail_mat="chrome", seal_mat="rubber", carriage_mat="frame",
    )
    t3.add_keypad_access_terminal(
        ad, center=(-0.92, +3.44, 1.38), width=0.18, height=0.28, depth=0.052, rot=(0.0, 0.0, 0.0),
        housing_mat="gunmetal", recess_mat="dark", key_mat="ceramic", scan_mat="emi_cyan", status_mat="emi_green",
    )
    for dcx, dcy in ((-4.2, -3.4), (+4.2, -3.4), (-4.2, +0.2)):
        for dx_o in (-0.62, +0.62):
            t3.add_recessed_drawer_pull_front(
                ad, center=(dcx + dx_o, dcy - 0.56, 0.42), width=0.92, height=0.26, thick=0.024,
                front_mat="ceramic", recess_mat="dark", pull_mat="chrome", trim_mat="gunmetal",
            )
    b.sanitize_opaque_nanite_slots(default_opaque="cdi_slate_titanium")


# ---------------------------------------------------------------------------
# 9. `cdi_interior_medbay_clinic_16m` (16×16×5.2m, Neighborhood Clinic!)
# ---------------------------------------------------------------------------
def build_cdi_interior_medbay_clinic_16m(b: CityDiversityBuilder, *, cutaway_roof: bool = False) -> None:
    """Open sliding-frame vestibule -> clean white-and-cyan neighborhood clinic with reception
    desk, 3 open medical examination bays/med-beds, holographic vitals monitors & waiting benches."""
    W, D, H = 16.0, 16.0, (3.65 if cutaway_roof else 5.2)
    hw, hd = W * 0.5, D * 0.5
    b.add_foundation_skirt(W, D, mat="cdi_pearl_limestone")

    # 1. Hygienic Satin Clinical Tile Floor (Z = 0.0) w/ glowing cyan triage floor path!
    b.box((0.0, 0.0, -0.16), (W, D, 0.32), "cdi_clinic_floor", bucket="monolith")
    b.box((0.0, -1.0, 0.012), (0.14, 13.6, 0.018), "cdi_emi_cyan", bucket="raw")
    b.box((0.0, -0.6, 0.012), (10.6, 0.14, 0.018), "cdi_emi_cyan", bucket="raw")

    # 2. Front Sliding-Frame Vestibule Wall (-Y = -7.83m): Wide 3.4m × 3.0m OPEN doorway!
    b.add_wall_with_openings(
        (0.0, -hd + WALL_T * 0.5, 0.0), W, H, thick=WALL_T, facing="-Y",
        openings=[
            {"pos": -5.0, "w": 4.2, "z0": 0.65, "z1": 3.2, "kind": "window", "mullions": 2},
            {"pos":  0.0, "w": 3.4, "z0": 0.0,  "z1": 3.0, "kind": "door"},
            {"pos": +5.0, "w": 4.2, "z0": 0.65, "z1": 3.2, "kind": "window", "mullions": 2},
        ],
        wall_mat="cdi_clinic_ceramic", frame_mat="cdi_clinic_teal", glass_mat=None, emi_mat="cdi_emi_cyan",
    )
    # Visibly slid-open opaque titanium & teal sliding pocket door leaves recessed neatly flanking the open vestibule!
    for sx in (-2.25, +2.25):
        b.chamfer_box((sx, -hd + 0.42, 0.72), (1.45, 0.055, 1.38), cut=0.012, mat="cdi_pearl_titanium", bucket="plate")
        b.box((sx, -hd + 0.42, 1.50), (1.48, 0.08, 0.12), "cdi_clinic_teal", bucket="fine")
        b.box((sx, -hd + 0.42, 2.86), (1.45, 0.06, 0.14), "cdi_pearl_titanium", bucket="mech")
        for mx in (-0.68, +0.68):
            b.box((sx + mx, -hd + 0.42, 2.18), (0.08, 0.06, 1.30), "cdi_clinic_teal", bucket="mech")
    if not cutaway_roof:
        # Clean crisp white-and-cyan clinic canopy + illuminated medical cross emblem & signage!
        b.chamfer_box((0.0, -hd - 0.90, 3.82), (W + 0.3, 2.0, 0.34), cut=0.14, mat="cdi_clinic_ceramic", bucket="struct")
        b.box((0.0, -hd - 1.88, 3.82), (W - 0.4, 0.06, 0.10), "cdi_emi_cyan", bucket="raw")
        # Iconic glowing cyan medical cross emblem centered above clinic entrance
        b.box((0.0, -hd - 1.94, 4.55), (0.34, 0.08, 1.04), "cdi_emi_cyan", bucket="raw")
        b.box((0.0, -hd - 1.94, 4.55), (1.04, 0.08, 0.34), "cdi_emi_cyan", bucket="raw")
        b.atlas_quad((-4.8, -hd - 0.12, 4.46), 4.0, 0.78, atlas="signage", region="hydro_dome_a", facing="-Y")
        b.atlas_quad((+4.8, -hd - 0.12, 4.46), 4.0, 0.78, atlas="signage", region="airlock_pressurized", facing="-Y")

    # Side & Rear Clean Pearl-Ceramic Opaque Walls + Cyan Clinical Dado Bands
    b.box((0.0, +hd - WALL_T * 0.5, H * 0.5), (W, WALL_T, H), "cdi_clinic_ceramic", bucket="monolith")
    b.box((-hw + WALL_T * 0.5, 0.0, H * 0.5), (WALL_T, D, H), "cdi_clinic_ceramic", bucket="monolith")
    b.box((+hw - WALL_T * 0.5, 0.0, H * 0.5), (WALL_T, D, H), "cdi_clinic_ceramic", bucket="monolith")
    for sy_wall in (+hd - 0.38,):
        b.box((0.0, sy_wall, 1.15), (W - 0.8, 0.06, 0.24), "cdi_clinic_teal", bucket="mech")
    for sx_wall in (-hw + 0.38, +hw - 0.38):
        b.box((sx_wall, 0.0, 1.15), (0.06, D - 0.8, 0.24), "cdi_clinic_teal", bucket="mech")

    # 3. FRONT RECEPTION & WAITING LOUNGE (Y in [-7.5 .. -1.2])
    b.include_part(mkl.build_mkl_curved_reception_counter_4m, loc=(-4.0, -3.6, 0.0), rot_deg=(0.0, 0.0, +18.0), scale=0.94)
    b.include_part(mk.build_mk_int_ergo_chair, loc=(-4.4, -2.2, 0.0), rot_deg=(0.0, 0.0, +18.0), scale=0.94)
    b.include_part(mkl.build_mkl_lounge_sofa_curved, loc=(+4.8, -4.6, 0.0), rot_deg=(0.0, 0.0, -90.0), scale=0.92)
    b.include_part(mkl.build_mkl_holo_coffee_table, loc=(+3.1, -4.6, 0.0), rot_deg=(0.0, 0.0, -90.0), scale=0.88)
    b.include_part(mkl.build_mkl_potted_palm_planter, loc=(+6.2, -6.2, 0.0), scale=0.92)
    b.include_part(mkl.build_mkl_holo_directory_kiosk, loc=(-6.5, -5.8, 0.0), rot_deg=(0.0, 0.0, +35.0), scale=0.88)
    b.include_part(mkl.build_mkl_fire_suppression_cabinet, loc=(-7.48, -0.8, 0.0), rot_deg=(0.0, 0.0, +90.0), scale=0.94)

    # 4. THREE OPEN MEDICAL EXAMINATION BAYS / MED-BEDS (Rear Wing Y in [+0.4 .. +7.6], X = -5.0, 0.0, +5.0!)
    # Sculpted opaque pearl-ceramic & chrome privacy-louver clinical dividers separating the 3 bays (ZERO glass!)
    for dx in (-2.55, +2.55):
        b.chamfer_box((dx, +4.0, 0.58), (0.20, 6.8, 1.16), cut=0.04, mat="cdi_clinic_ceramic", bucket="plate")
        b.box((dx, +4.0, 1.22), (0.22, 6.8, 0.12), "cdi_clinic_teal", bucket="mech")
        b.box((dx, +4.0, 2.82), (0.14, 6.6, 0.08), "cdi_pearl_titanium", bucket="mech")
        for hc in (1.62, 2.02, 2.42):
            b.tube((dx, +0.72, hc), (dx, +7.28, hc), 0.012, "mk_chrome", segs=8, bucket="smooth")
        b.box((dx, +0.62, 1.45), (0.24, 0.24, 2.90), "cdi_pearl_titanium", bucket="struct")
        b.box((dx, +0.50, 2.40), (0.08, 0.05, 0.72), "cdi_emi_cyan", bucket="raw")

    bay_tiles = ["medbay_bio", "hydroponic", "medbay_bio"]
    for bi, bx in enumerate((-5.0, 0.0, +5.0)):
        # Articulated Medical Scanner Bed (`mkl_medbay_scanner_bed`) centered cleanly in each exam bay!
        b.include_part(mkl.build_mkl_medbay_scanner_bed, loc=(bx, +3.6, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=0.96)
        # Wheeled surgical instrument trolley beside each bed (clear walkable aisle on left!)
        b.include_part(mkl.build_mkl_surgical_instrument_trolley, loc=(bx + 1.55, +3.8, 0.0), rot_deg=(0.0, 0.0, -32.0), scale=0.94)
        # Back-wall clinical supply cabinet (`mkl_med_cabinet_wall_4m`) along +Y wall!
        b.include_part(mkl.build_mkl_med_cabinet_wall_4m, loc=(bx, +7.22, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=0.92)
        # Floating holographic vitals monitor mounted neatly above each bay arch!
        b.chamfer_box((bx, +1.25, 3.28), (1.85, 0.14, 1.05), cut=0.03, mat="cdi_slate_titanium", bucket="mech")
        b.atlas_quad((bx, +1.17, 3.28), 1.65, 0.88, atlas="ui", region=bay_tiles[bi], facing="-Y")
    # Illuminated xenobotany bio-specimen cylinder in Bay 3 diagnostic corner
    b.include_part(mkl.build_mkl_bio_specimen_cylinder, loc=(+6.55, +6.15, 0.0), scale=0.86)

    # 5. Clean Luminous Clinical Ceiling Panels (skipped when cutaway_roof=True!)
    if not cutaway_roof:
        b.box((0.0, 0.0, H - 0.18), (W + 0.2, D + 0.2, 0.36), "cdi_clinic_ceramic", bucket="monolith")
        for bx in (-5.0, 0.0, +5.0):
            b.box((bx, +3.6, H - 0.38), (2.8, 2.2, 0.05), "cdi_emi_warm", bucket="raw")
            b.box((bx, -4.0, H - 0.38), (2.4, 1.4, 0.05), "cdi_emi_warm", bucket="raw")
    else:
        for sy in (-hd + WALL_T * 0.5, +hd - WALL_T * 0.5):
            b.box((0.0, sy, H + 0.02), (W, WALL_T + 0.04, 0.06), "cdi_clinic_teal", bucket="raw")
        for sx in (-hw + WALL_T * 0.5, +hw - WALL_T * 0.5):
            b.box((sx, 0.0, H + 0.02), (WALL_T + 0.04, D, 0.06), "cdi_clinic_teal", bucket="raw")

    # 6. Wave 6C Tier-3 Mid-Tier Practical Clinic Dress + Medical Gas Manifolds + Street-Corner Relief (ZERO glass!)
    add_tier3_interior_shell_dress(
        b, W=W, D=D, H=H, Z2=None, cutaway_roof=cutaway_roof,
        palette_overrides={"hull": "cdi_clinic_ceramic", "frame": "cdi_clinic_teal", "accent": "cdi_clinic_teal"},
        baseboard_mat="cdi_slate_titanium", wainscot_mat="cdi_clinic_teal", duct_mat="cdi_pearl_titanium",
        emi_key="emi_cyan", emi_slot="cdi_emi_cyan",
        front_door=(0.0, 3.4, 3.0),
        mfd_tile="medbay_bio",
    )
    add_tier3_stratified_building_dress(
        b, W=W, D=D, H=H, wealth_tier="mid_tier",
        palette_overrides={"hull": "cdi_clinic_ceramic", "frame": "cdi_clinic_teal", "accent": "cdi_clinic_teal"},
        portals=None, corner_wall_x=hw, corner_wall_y=hd, corner_height=H - 0.3,
        mfd_tile="medbay_bio",
    )
    ad = make_cdi_t3_adapter(b, palette_overrides={"hull": "cdi_clinic_ceramic", "accent": "cdi_clinic_teal"})
    # Wall-mounted clinical oxygen supply drawer pulls & gas regulator valves cleanly along rear exam bay walls
    for bx in (-5.0, 0.0, +5.0):
        t3.add_recessed_drawer_pull_front(
            ad, center=(bx, +7.02, 0.62), width=0.64, height=0.26, thick=0.022,
            rot=(0.0, 0.0, 0.0), front_mat="ceramic", recess_mat="dark", pull_mat="chrome", trim_mat="accent",
        )
    b.sanitize_opaque_nanite_slots(default_opaque="cdi_clinic_teal")


# ---------------------------------------------------------------------------
# 10. `cdi_interior_apartment_lobby_stairs_16m` (16×14×12.4m, 3 Stacked Floors!)
# ---------------------------------------------------------------------------
def build_cdi_interior_apartment_lobby_stairs_16m(b: CityDiversityBuilder, *, cutaway_roof: bool = False) -> None:
    """Open residential vestibule -> tiled ground lobby w/ concierge desk, parcel lockers,
    lounge seating, glazed elevator core, AND a real walkable 2.2m-wide switchback stairwell
    climbing cleanly across Z = 0 -> +4 -> +8 m to upper apartment corridors!"""
    W, D, H = 16.0, 14.0, 12.4
    hw, hd = W * 0.5, D * 0.5
    b.add_foundation_skirt(W, D, mat="cdi_pearl_limestone")

    # 1. Ground Lobby Floor (Z = 0.0) in warm patterned limestone-terrazzo + cedar inlays
    b.box((0.0, 0.0, -0.16), (W, D, 0.32), "cdi_terrazzo_light", bucket="monolith")
    b.box((-2.4, -1.6, 0.012), (7.6, 8.8, 0.02), "cdi_terrazzo_dark", bucket="raw")
    b.box((-2.4, -5.8, 0.015), (3.4, 0.14, 0.02), "cdi_bronze_louver", bucket="fine")

    # 2. Thick Opaque Exterior Walls (Z = 0..12.4m) w/ wide 3.2m × 3.2m OPEN street entrance (ZERO glass!)
    b.add_wall_with_openings(
        (0.0, -hd + WALL_T * 0.5, 0.0), W, H, thick=WALL_T, facing="-Y",
        openings=[
            {"pos": -5.6, "w": 2.4, "z0": 0.45, "z1": 3.2, "kind": "window", "mullions": 1},
            {"pos": -2.4, "w": 3.2, "z0": 0.0,  "z1": 3.2, "kind": "door"},
            {"pos": +1.0, "w": 2.4, "z0": 0.45, "z1": 3.2, "kind": "window", "mullions": 1},
            # Tall louvered stairwell vertical window ribbon illuminating all 3 switchback landings!
            {"pos": +5.0, "w": 3.8, "z0": 1.2,  "z1": 11.2, "kind": "window", "mullions": 1, "transom_z": 4.2},
        ],
        wall_mat="cdi_pearl_limestone", frame_mat="cdi_bronze_louver", glass_mat=None, emi_mat="cdi_emi_warm",
    )
    # Upper residential lobby balcony louvered bays on West facade above entry canopy (ZERO glass!)
    for fz in (6.0, 10.0):
        b.add_window_bay((-2.6, -hd - 0.04, fz), 7.8, 2.2, facing="-Y", n_mullions=3, visor_overhang=0.40,
                         glass_mat=None, frame_mat="cdi_bronze_louver", visor_mat="cdi_ivory_trim")
    b.chamfer_box((-2.4, -hd - 0.90, 3.82), (8.6, 2.0, 0.34), cut=0.14, mat="cdi_ivory_trim", bucket="struct")
    b.box((-2.4, -hd - 0.90, 3.64), (8.0, 1.7, 0.05), "cdi_cedar_soffit", bucket="raw")
    b.atlas_quad((-2.4, -hd - 1.92, 4.18), 3.8, 0.70, atlas="signage", region="hydro_dome_a", facing="-Y")

    b.box((0.0, +hd - WALL_T * 0.5, H * 0.5), (W, WALL_T, H), "cdi_pearl_limestone", bucket="monolith")
    b.box((-hw + WALL_T * 0.5, 0.0, H * 0.5), (WALL_T, D, H), "cdi_pearl_limestone", bucket="monolith")
    b.box((+hw - WALL_T * 0.5, 0.0, H * 0.5), (WALL_T, D, H), "cdi_pearl_limestone", bucket="monolith")

    # 3. GROUND LOBBY FURNISHING (Z = 0.0): Concierge, Smart Parcel Lockers, Lounge & Elevator Core!
    b.include_part(mkl.build_mkl_curved_reception_counter_4m, loc=(-2.2, +1.0, 0.0), scale=0.92)
    b.include_part(mk.build_mk_int_ergo_chair, loc=(-2.2, +2.3, 0.0), scale=0.94)
    # Smart Resident Parcel Lockers along West wall!
    b.include_part(mkl.build_mkl_crew_locker_bank_4m, loc=(-7.15, -2.2, 0.0), rot_deg=(0.0, 0.0, +90.0), scale=0.95)
    # Resident Lounge Seating & Living Wall!
    b.include_part(mkl.build_mkl_lounge_sofa_curved, loc=(-5.8, +2.8, 0.0), rot_deg=(0.0, 0.0, +55.0), scale=0.88)
    b.include_part(mkl.build_mkl_holo_coffee_table, loc=(-4.5, +1.8, 0.0), rot_deg=(0.0, 0.0, +55.0), scale=0.86)
    b.include_part(mkl.build_mkl_hydro_wall_planter_4m, loc=(-7.32, +3.6, 0.0), rot_deg=(0.0, 0.0, +90.0), scale=0.92)
    b.include_part(mkl.build_mkl_potted_palm_planter, loc=(+0.6, -4.6, 0.0), scale=0.88)

    # Open-Lattice Architectural Vertical Elevator Shaft Core (X = -0.2, Y = +4.8, Z = 0..12.0m — ZERO glass!)
    ex, ey = -0.2, +4.8
    for sx in (-1.65, +1.65):
        for sy in (-1.55, +1.55):
            b.box((ex + sx, ey + sy, 6.0), (0.18, 0.18, 12.0), "cdi_slate_titanium", bucket="struct")
    # Horizontal bronze architectural ring collars + rear counterweight guide rails (100% open & opaque!)
    for gz in (1.5, 3.2, 5.5, 7.2, 9.5, 11.2):
        b.box((ex - 1.65, ey, gz), (0.07, 3.0, 0.09), "cdi_bronze_louver", bucket="mech")
        b.box((ex + 1.65, ey, gz), (0.07, 3.0, 0.09), "cdi_bronze_louver", bucket="mech")
        b.box((ex, ey + 1.55, gz), (3.2, 0.07, 0.09), "cdi_bronze_louver", bucket="mech")
    for rx in (-0.95, +0.95):
        b.box((ex + rx, ey + 1.50, 6.0), (0.10, 0.10, 11.8), "mk_chrome", bucket="mech")
    for fz in (0.0, 4.0, 8.0):
        # Elevator lobby doorway transom & illuminated floor indicator above lift opening!
        b.box((ex, ey - 1.55, fz + 3.15), (3.2, 0.18, 0.85), "cdi_bronze_louver", bucket="mech")
        b.box((ex, ey - 1.65, fz + 2.86), (0.90, 0.05, 0.16), "cdi_emi_cyan", bucket="raw")
    b.include_part(
        mkl.build_mkl_glass_elevator_car_4m, loc=(ex, ey, 0.02), scale=0.92,
        strip_boxes=[((-2.5, -2.5, 0.35), (2.5, 2.5, 3.6), {"mk_glass", "mkl_dark_glass", "cdi_glass_clear"})],
    )

    # 4. TRUE WALKABLE 3-FLOOR SWITCHBACK STAIRWELL (East Bay X in [+2.0 .. +7.6], Z = 0 -> +4 -> +8 m!)
    for base_z in (0.0, 4.0):
        # Flight A: climbs North (+Y) from Y = -2.2 to Y = +1.0 (Z = base_z -> base_z + 2.0m, 2.2m wide!)
        b.add_walkable_stair_flight(
            (+3.4, -2.2), z0=base_z, z1=base_z + 2.0, run_len=3.2, width=2.15, rot_z_deg=0.0,
            tread_mat="cdi_ivory_trim", stringer_mat="cdi_slate_titanium", rail_mat="cdi_bronze_louver",
            glass_rail=False, emi_mat="cdi_emi_warm", rail_left=True, rail_right=True, n_steps=10,
        )
        # Switchback Mid-Landing Deck at Z = base_z + 2.0m (full width X in [+2.2 .. +7.6], Y in [+1.0 .. +3.6])
        b.box((+4.9, +2.3, base_z + 1.86), (5.4, 2.6, 0.28), "cdi_ivory_trim", bucket="monolith")
        b.add_opaque_tension_balustrade((+2.3, +3.55, base_z + 2.00), (+7.5, +3.55, base_z + 2.00), height=1.06, post_mat="cdi_slate_titanium", rail_mat="cdi_bronze_louver", emi_mat="cdi_emi_warm")
        # Flight B: climbs South (-Y) from Y = +1.0 to Y = -2.2 (Z = base_z + 2.0 -> base_z + 4.0m, 2.2m wide!)
        b.add_walkable_stair_flight(
            (+6.2, +1.0), z0=base_z + 2.0, z1=base_z + 4.0, run_len=3.2, width=2.15, rot_z_deg=180.0,
            tread_mat="cdi_ivory_trim", stringer_mat="cdi_slate_titanium", rail_mat="cdi_bronze_louver",
            glass_rail=False, emi_mat="cdi_emi_warm", rail_left=False, rail_right=True, n_steps=10,
        )

    # 5. UPPER WALKABLE APARTMENT CORRIDOR LANDINGS (Level 2 Z = +4.0m & Level 3 Z = +8.0m!)
    # Clean L-shaped balconies connecting Stair Landing (+X, -Y) -> Front Gallery -> West Apartment Wing -> Elevator!
    ad_lob = make_cdi_t3_adapter(b, palette_overrides={"hull": "cdi_pearl_limestone", "accent": "cdi_bronze_louver"})
    for fz in (4.0, 8.0):
        # Front gallery bridge linking stair exit (X=+6.2, Y=-2.2) across to West corridor (X=-7.6)
        b.box((0.0, -4.4, fz - 0.16), (15.2, 4.4, 0.32), "cdi_terrazzo_light", bucket="monolith")
        # West apartment corridor wing reaching back to Elevator & North apartment doors
        b.box((-5.2, +2.2, fz - 0.16), (4.8, 8.8, 0.32), "cdi_terrazzo_light", bucket="monolith")
        # Elevator landing apron bridging West corridor to Elevator doors (X in [-2.8 .. +1.6], Y in [+1.0 .. +3.2])
        b.box((-0.6, +2.1, fz - 0.16), (4.6, 2.2, 0.32), "cdi_terrazzo_light", bucket="monolith")
        # 100% Opaque tension-cable atrium balcony railings overlooking the open central lobby well!
        b.add_opaque_tension_balustrade((-2.82, -2.22, fz), (+1.90, -2.22, fz), height=1.06, post_mat="cdi_slate_titanium", rail_mat="cdi_bronze_louver", emi_mat="cdi_emi_warm")
        b.add_opaque_tension_balustrade((-2.82, -2.22, fz), (-2.82, +1.00, fz), height=1.06, post_mat="cdi_slate_titanium", rail_mat="cdi_bronze_louver", emi_mat="cdi_emi_warm")
        # 2 Framed Upper Apartment Entry Doorways along West corridor wall (-X) w/ glowing unit plates & Tier-3 keypads!
        for dy in (-1.2, +3.4):
            b.chamfer_box((-7.55, dy, fz + 1.35), (0.24, 1.48, 2.70), cut=0.03, mat="cdi_cedar_soffit", bucket="plate")
            b.chamfer_box((-7.48, dy, fz + 1.35), (0.14, 1.62, 2.82), cut=0.03, mat="cdi_bronze_louver", bucket="mech")
            b.box((-7.42, dy + 0.96, fz + 1.65), (0.05, 0.24, 0.14), "cdi_emi_warm", bucket="raw")
            t3.add_keypad_access_terminal(
                ad_lob, center=(-7.40, dy + 0.98, fz + 1.32), width=0.16, height=0.26, depth=0.048,
                rot=(0.0, 0.0, math.pi * 0.5), housing_mat="gunmetal", recess_mat="dark", key_mat="ceramic", scan_mat="emi_warm", status_mat="emi_green",
            )
            t3.add_compression_latch_handle(
                ad_lob, center=(-7.40, dy - 0.56, fz + 1.06), width=0.14, height=0.22, depth=0.038,
                rot=(0.0, 0.0, math.pi * 0.5), housing_mat="dark", paddle_mat="brass", pin_mat="chrome",
            )
        # Cozy upper hallway bench overlooking the lobby
        b.include_part(mkl.build_mkl_atrium_planter_bench_4m, loc=(-5.0, -4.6, fz), scale=0.82)

    # 6. Coffered Architectural Skylight Roof Deck (ZERO glass — louvered lightwell ribs!)
    if not cutaway_roof:
        b.box((0.0, 0.0, H - 0.18), (W + 0.2, D + 0.2, 0.36), "cdi_pearl_limestone", bucket="monolith")
        b.chamfer_box((+4.8, +0.4, H - 0.24), (5.0, 6.4, 0.22), cut=0.04, mat="cdi_bronze_louver", bucket="struct")
        for s_y in (-2.2, -1.1, 0.0, +1.1, +2.2):
            b.box((+4.8, +0.4 + s_y, H - 0.32), (4.6, 0.14, 0.26), "cdi_cedar_soffit", bucket="mech")
        b.box((+4.8, +0.4, H - 0.36), (4.4, 5.8, 0.04), "cdi_emi_warm", bucket="raw")
        b.include_part(mkl.build_mkl_ring_chandelier_4m, loc=(-1.2, -0.6, H - 0.44), scale=0.92)
    else:
        for sy in (-hd + WALL_T * 0.5, +hd - WALL_T * 0.5):
            b.box((0.0, sy, H + 0.02), (W, WALL_T + 0.04, 0.06), "cdi_bronze_louver", bucket="raw")
        for sx in (-hw + WALL_T * 0.5, +hw - WALL_T * 0.5):
            b.box((sx, 0.0, H + 0.02), (WALL_T + 0.04, D, 0.06), "cdi_bronze_louver", bucket="raw")

    # 7. Wave 5B Tier-3 AAA Architectural Detail Pass (lobby baseboards, portal tracks, elevator anchor collars, HVAC)
    add_tier3_interior_shell_dress(
        b, W=W, D=D, H=H, Z2=4.0, cutaway_roof=cutaway_roof,
        palette_overrides={"hull": "cdi_pearl_limestone", "accent": "cdi_bronze_louver"},
        baseboard_mat="cdi_slate_titanium", wainscot_mat="cdi_bronze_louver", duct_mat="cdi_slate_titanium",
        emi_key="emi_warm", emi_slot="cdi_emi_warm",
        front_door=(-2.4, 3.2, 3.2),
        column_bases=[(ex - 1.65, ey - 1.55, 0.0), (ex + 1.65, ey - 1.55, 0.0)],
        mfd_tile="weather_atmo",
    )
    b.sanitize_opaque_nanite_slots(default_opaque="cdi_slate_titanium")


# ---------------------------------------------------------------------------
# 11. `cdi_interior_industrial_dive_diner_16m` (16×14×5.2m, Dual Pass-Through!)
# ---------------------------------------------------------------------------
def build_cdi_interior_industrial_dive_diner_16m(b: CityDiversityBuilder, *, cutaway_roof: bool = False) -> None:
    """Working-Class / Seedy Quarter Dive Diner: open street front + REAR BACK-ALLEY PASS-THROUGH
    EXIT DOOR! Weathered steel bar stools, steaming kitchen pass, hanging industrial cage lamps,
    exposed overhead pipes, worn concrete floor & glowing menu board!"""
    W, D, H = 16.0, 14.0, (3.65 if cutaway_roof else 5.2)
    hw, hd = W * 0.5, D * 0.5
    b.add_foundation_skirt(W, D, mat="cdi_brutalist_concrete")

    # 1. Worn Scuffed Concrete Diner Floor (Z = 0.0) w/ cast-iron floor drain grate & checkered tile lane!
    b.box((0.0, 0.0, -0.16), (W, D, 0.32), "cdi_worn_concrete_floor", bucket="monolith")
    b.box((-0.8, 0.0, 0.012), (2.8, D - 0.4, 0.02), "cdi_terrazzo_dark", bucket="raw")
    b.box((+5.4, 0.0, 0.012), (3.8, 10.6, 0.02), "cdi_steel_grate", bucket="raw")

    # 2. DUAL OPEN PASS-THROUGH WALLS: Front Street (-Y) + Rear Back-Alley (+Y) aligned at X = -0.8m (ZERO glass!)
    # Front Street Storefront (-Y = -6.83m): open 3.0m × 3.0m street portal + open framed diner windows!
    b.add_wall_with_openings(
        (0.0, -hd + WALL_T * 0.5, 0.0), W, H, thick=WALL_T, facing="-Y",
        openings=[
            {"pos": -5.0, "w": 3.8, "z0": 0.85, "z1": 3.0, "kind": "window", "mullions": 2},
            {"pos": -0.8, "w": 3.0, "z0": 0.0,  "z1": 3.0, "kind": "door"},
            {"pos": +4.4, "w": 4.4, "z0": 0.85, "z1": 3.0, "kind": "window", "mullions": 2},
        ],
        wall_mat="cdi_brutalist_concrete", frame_mat="cdi_tenement_steel", glass_mat=None, emi_mat="cdi_emi_amber",
    )
    if not cutaway_roof:
        # Corrugated rust exterior awning hood + neon blade sign + weathered signage on front street!
        b.chamfer_box((0.0, -hd - 0.85, 3.65), (W + 0.3, 1.85, 0.30), cut=0.06, mat="cdi_corrugated_rust", bucket="struct", rot=(math.radians(-10.0), 0.0, 0.0))
        b.box((0.0, -hd - 1.72, 3.45), (W - 1.0, 0.06, 0.09), "cdi_emi_amber", bucket="raw")
        b.chamfer_box((-0.8, -hd - 0.10, 4.35), (4.8, 0.08, 0.92), cut=0.02, mat="cdi_tenement_steel", bucket="mech")
        b.atlas_quad((-0.8, -hd - 0.16, 4.35), 4.6, 0.82, atlas="signage", region="mag_lock_deck", facing="-Y")
        b.include_part(mkf.build_mkf_neon_blade_sign_unit, loc=(-7.82, -hd - 0.6, 2.8), rot_deg=(0.0, 0.0, 90.0), scale=0.92)

    # REAR BACK-ALLEY WALL (+Y = +6.83m): REAL OPEN 2.6m × 2.9m PASS-THROUGH EXIT DOORWAY!
    # (Shot 3 looks STRAIGHT through this glowing open back-alley doorway into the diner!)
    b.add_wall_with_openings(
        (0.0, +hd - WALL_T * 0.5, 0.0), W, H, thick=WALL_T, facing="+Y",
        openings=[
            {"pos": -4.6, "w": 3.2, "z0": 1.05, "z1": 2.85, "kind": "window", "mullions": 2},
            {"pos": +0.8, "w": 2.6, "z0": 0.0,  "z1": 2.90, "kind": "door"},   # note: facing="+Y" flips local X -> world X = -0.8m!
            {"pos": +5.0, "w": 2.8, "z0": 1.15, "z1": 2.85, "kind": "window", "mullions": 1},
        ],
        wall_mat="cdi_brutalist_concrete", frame_mat="cdi_tenement_steel", glass_mat=None, emi_mat="cdi_emi_amber",
    )
    # Gritty Back-Alley Exterior Detail flanking the open pass-through door (+Y = +7.0m, hero in Shot 3!)
    b.chamfer_box((-0.8, +hd + 0.55, 3.32), (4.4, 1.15, 0.24), cut=0.04, mat="cdi_corrugated_rust", bucket="mech", rot=(math.radians(12.0), 0.0, 0.0))
    b.box((-0.8, +hd + 1.06, 3.14), (3.4, 0.06, 0.09), "cdi_emi_amber", bucket="raw")
    if not cutaway_roof:
        b.chamfer_box((-0.8, +hd + 0.10, 4.18), (4.4, 0.08, 0.88), cut=0.02, mat="cdi_tenement_steel", bucket="mech")
        b.atlas_quad((-0.8, +hd + 0.16, 4.18), 4.2, 0.78, atlas="signage", region="deep_core_bore", facing="+Y")
        # Neon blade sign cleanly mounted well to the East of the awning & plaque (ZERO clipping!)
        b.include_part(mkf.build_mkf_neon_blade_sign_unit, loc=(+2.8, +hd + 0.65, 2.45), rot_deg=(0.0, 0.0, -90.0), scale=0.88)
        b.cylinder((+5.4, +hd + 0.55, 2.7), 0.34, 5.4, "cdi_tenement_steel", segs=12, bucket="smooth")
        b.cylinder((+5.4, +hd + 0.55, 5.45), 0.50, 0.28, "cdi_corrugated_rust", segs=12, bucket="mech", r_top=0.18)
        b.tube((-6.4, +hd + 0.26, 0.1), (-6.4, +hd + 0.26, 5.0), 0.08, "cdi_corrugated_rust", segs=8, bucket="smooth")
        b.tube((-6.1, +hd + 0.26, 0.1), (-6.1, +hd + 0.26, 5.0), 0.06, "cdi_tenement_steel", segs=8, bucket="smooth")
    b.include_part(mkf.build_mkf_strapped_cargo_cluster, loc=(-5.2, +hd + 1.05, 0.0), rot_deg=(0.0, 0.0, 14.0), scale=0.85)
    b.include_part(mkl.build_mkl_recycling_compactor_bin, loc=(+3.4, +hd + 0.65, 0.0), rot_deg=(0.0, 0.0, 180.0), scale=0.92)

    # Side Opaque Walls (-X, +X) w/ weathered teal diner steel dado + corrugated rust accents!
    b.box((-hw + WALL_T * 0.5, 0.0, H * 0.5), (WALL_T, D, H), "cdi_cantina_plaster", bucket="monolith")
    b.box((+hw - WALL_T * 0.5, 0.0, H * 0.5), (WALL_T, D, H), "cdi_cantina_plaster", bucket="monolith")
    for sx in (-hw + 0.42, +hw - 0.42):
        b.box((sx, 0.0, 0.68), (0.12, D - 0.8, 1.36), "cdi_diner_dado_teal", bucket="plate")
        b.box((sx, 0.0, 1.40), (0.16, D - 0.8, 0.08), "mk_chrome", bucket="fine")

    # 3. LONG STAINLESS & WEATHERED-STEEL DINER COUNTER + 7 SWIVEL STOOLS (East Side X = +2.4m!)
    # Diner counter body (Y in [-4.6 .. +4.2], facing -X into the pass-through corridor!)
    b.chamfer_box((+2.55, -0.2, 0.50), (0.86, 8.8, 1.00), cut=0.04, mat="cdi_diner_dado_teal", bucket="plate")
    b.chamfer_box((+2.45, -0.2, 1.04), (1.12, 9.0, 0.09), cut=0.025, mat="cdi_pearl_titanium", bucket="plate")
    b.box((+2.08, -0.2, 0.14), (0.06, 8.6, 0.08), "cdi_emi_amber", bucket="raw")
    b.box((+1.98, -0.2, 0.22), (0.05, 8.6, 0.05), "mk_chrome", bucket="smooth")
    # 7 Bolted Swivel Industrial Steel Diner Bar Stools lined up cleanly along counter!
    for sy in (-3.8, -2.55, -1.30, -0.05, +1.20, +2.45, +3.65):
        b.add_bar_stool((+1.35, sy, 0.0), industrial=True)
    # Napkin dispensers, glowing coffee urn & diner condiment sets along counter top
    for cy in (-3.0, +0.4, +2.8):
        b.cylinder((+2.55, cy, 1.24), 0.14, 0.30, "mk_chrome", segs=12, bucket="smooth")
        b.box((+2.45, cy + 0.35, 1.16), (0.12, 0.16, 0.14), "mk_accent_red", bucket="fine")

    # 4. STEAMING OPEN KITCHEN PASS, RANGE HOOD & GLOWING MENU BOARDS (X = +4.4 .. +7.6m!)
    # Open pass-through counter partition with bright warm food-warmer heat lamps!
    b.chamfer_box((+4.45, -0.2, 0.56), (0.52, 8.2, 1.12), cut=0.04, mat="cdi_tenement_steel", bucket="plate")
    b.box((+4.45, -0.2, 1.15), (0.68, 8.3, 0.08), "mk_chrome", bucket="mech")
    # Overhead angled stainless kitchen fume hood + glowing amber heat-lamp strip + GLOWING MENU BOARDS!
    b.chamfer_box((+5.55, -0.2, 3.05), (2.75, 8.2, 0.72), cut=0.14, mat="cdi_slate_titanium", bucket="struct")
    b.box((+4.45, -0.2, 2.52), (0.28, 7.6, 0.14), "cdi_emi_amber", bucket="raw")
    # 3 Crisp Backlit Glowing Menu & Order Boards facing directly into the diner & alley doorway!
    for my, tile in ((-2.6, "cargo_manifest"), (-0.2, "flight_departures"), (+2.2, "ore_refinery")):
        b.chamfer_box((+4.18, my, 3.05), (0.14, 2.15, 1.05), cut=0.03, mat="cdi_tenement_steel", bucket="mech")
        b.atlas_quad((+4.09, my, 3.05), 1.95, 0.88, atlas="ui", region=tile, facing="-X")
    # Kitchen cooking line backed by `mkl_hab_galley_kitchenette_4m` (two units along East wall!)
    b.include_part(mkl.build_mkl_hab_galley_kitchenette_4m, loc=(+6.95, -2.0, 0.0), rot_deg=(0.0, 0.0, -90.0), scale=0.94)
    b.include_part(mkl.build_mkl_hab_galley_kitchenette_4m, loc=(+6.95, +2.0, 0.0), rot_deg=(0.0, 0.0, -90.0), scale=0.94)

    # 5. THREE GRITTY DINER BOOTHS, JUKEBOX & VENDING MACHINE (West Side X = -5.4m!)
    for by in (-3.8, -0.2, +3.4):
        b.include_part(mkf.build_mkf_padded_booth_table_4m, loc=(-5.6, by, 0.0), rot_deg=(0.0, 0.0, +90.0), scale=0.92)
    b.include_part(mkf.build_mkf_holo_bounty_jukebox, loc=(-2.8, +5.9, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=0.95)
    b.include_part(mkl.build_mkl_vending_dispenser_unit, loc=(+2.8, -6.0, 0.0), rot_deg=(0.0, 0.0, 180.0), scale=0.90)

    # 6. EXPOSED OVERHEAD INDUSTRIAL PIPES & HANGING CAGE LAMPS (visible right down the pass-through!)
    if not cutaway_roof:
        b.box((0.0, 0.0, H - 0.18), (W + 0.2, D + 0.2, 0.36), "cdi_brutalist_concrete", bucket="monolith")
        # Heavy exposed steel ceiling I-beams & overhead pipe bundles (`mk_pipe_bundle_4m`)!
        for by in (-4.4, -0.4, +3.6):
            b.ibeam((-hw + 0.35, by, H - 0.45), (+hw - 0.35, by, H - 0.45), depth=0.32, flange_w=0.22, web_t=0.05, flange_t=0.05, mat="cdi_tenement_steel", bucket="struct")
        b.include_part(mk.build_mk_pipe_bundle_4m, loc=(-1.2, -2.4, H - 0.65), rot_deg=(0.0, 0.0, 90.0), scale=1.05)
        b.include_part(mk.build_mk_pipe_bundle_4m, loc=(-1.2, +2.4, H - 0.65), rot_deg=(0.0, 0.0, 90.0), scale=1.05)
        # 6 Hanging Industrial Cage Lamps casting rich warm pools over counter, aisle & booths!
        for lx, ly in ((-0.8, -4.0), (-0.8, 0.0), (-0.8, +4.0), (+1.8, -2.2), (+1.8, +1.8), (-4.6, -0.2)):
            b.include_part(mk.build_mk_pendant_cage_lamp, loc=(lx, ly, H - 0.42), scale=1.02)
    else:
        for sy in (-hd + WALL_T * 0.5, +hd - WALL_T * 0.5):
            b.box((0.0, sy, H + 0.02), (W, WALL_T + 0.04, 0.06), "cdi_corrugated_rust", bucket="raw")
        for sx in (-hw + WALL_T * 0.5, +hw - WALL_T * 0.5):
            b.box((sx, 0.0, H + 0.02), (WALL_T + 0.04, D, 0.06), "cdi_corrugated_rust", bucket="raw")

    # 7. Wave 5B Tier-3 AAA Architectural Detail Pass (pass-through portal hardware, kitchen grease louvers, drains)
    add_tier3_interior_shell_dress(
        b, W=W, D=D, H=H, Z2=None, cutaway_roof=cutaway_roof,
        palette_overrides={"hull": "cdi_diner_dado_teal", "frame": "cdi_tenement_steel", "accent": "cdi_corrugated_rust"},
        baseboard_mat="cdi_tenement_steel", wainscot_mat="cdi_diner_dado_teal", duct_mat="cdi_tenement_steel",
        emi_key="emi_amber", emi_slot="cdi_emi_amber",
        front_door=(-0.8, 3.0, 3.0),
        rear_door=(-0.8, 2.6, 2.90),
        industrial_beacons=True,
        mfd_tile="cargo_manifest",
    )
    ad = make_cdi_t3_adapter(b, palette_overrides={"hull": "cdi_diner_dado_teal", "frame": "cdi_tenement_steel"})
    # Kitchen hood grease-baffle louver vents + under-counter storage drawers + flush kitchen floor drain
    for my in (-2.4, 0.0, +2.4):
        t3.add_angled_louver_vent_grille(
            ad, center=(+5.25, my, 2.68), width=1.65, height=0.38, depth=0.065, blade_count=6, angle_deg=32.0,
            rot=(-math.pi * 0.5, 0.0, math.pi * 0.5), frame_mat="gunmetal", blade_mat="chrome", plenum_mat="dark", bolt_mat="chrome",
        )
        t3.add_recessed_drawer_pull_front(
            ad, center=(+2.98, my, 0.54), width=0.82, height=0.28, thick=0.026,
            rot=(0.0, 0.0, math.pi * 0.5), front_mat="hull", recess_mat="dark", pull_mat="chrome", trim_mat="gunmetal",
        )
    t3.add_grated_trench_frame(
        ad, center=(+5.35, -0.2, -0.02), length=6.4, width=0.46, depth=0.06, bar_pitch=0.07,
        rot=(0.0, 0.0, math.pi * 0.5), frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
    )
    b.sanitize_opaque_nanite_slots(default_opaque="cdi_tenement_steel")


# ---------------------------------------------------------------------------
# 12. `cdi_interior_transit_skybridge_hall_24m` (24×14×10.4m, 2 Levels Z=0 -> +6m!)
# ---------------------------------------------------------------------------
def build_cdi_interior_transit_skybridge_hall_24m(b: CityDiversityBuilder, *, cutaway_roof: bool = False) -> None:
    """Walkable street-level transit transfer hall opening directly onto wide twin escalators,
    grand parallel staircase & panoramic glass lift shaft ascending cleanly from Z = 0 m up
    to a Z = +6.0 m elevated pedestrian skywalk departure portal with departure boards & benches!"""
    W, D, H = 24.0, 14.0, 10.4
    hw, hd = W * 0.5, D * 0.5
    b.add_foundation_skirt(W, D, mat="cdi_terrazzo_dark")

    # 1. Ground Concourse Floor (Z = 0.0): Light Granite-Terrazzo w/ glowing cyan boarding lane strips!
    b.box((0.0, 0.0, -0.16), (W, D, 0.32), "cdi_terrazzo_light", bucket="monolith")
    b.box((0.0, -3.6, 0.012), (20.8, 5.4, 0.02), "cdi_terrazzo_dark", bucket="raw")
    for fx in (-4.6, -2.0, +1.6):
        b.box((fx, -5.2, 0.015), (0.14, 3.0, 0.018), "cdi_emi_cyan", bucket="raw")

    # 2. Street-Level Concourse Front Wall (-Y = -6.83m): Grand 6.8m × 4.2m OPEN Transit Portal!
    b.add_wall_with_openings(
        (0.0, -hd + WALL_T * 0.5, 0.0), W, H - 1.2, thick=WALL_T, facing="-Y",
        openings=[
            {"pos": -7.6, "w": 6.6, "z0": 0.25, "z1": 7.8, "kind": "window", "mullions": 2, "transom_z": 4.2},
            {"pos":  0.0, "w": 6.8, "z0": 0.0,  "z1": 4.2, "kind": "door"},
            {"pos": +7.6, "w": 6.6, "z0": 0.25, "z1": 7.8, "kind": "window", "mullions": 2, "transom_z": 4.2},
        ],
        wall_mat="cdi_pearl_titanium", frame_mat="cdi_slate_titanium", glass_mat=None, emi_mat="cdi_emi_cyan",
    )
    # Sleek cantilevered sweeping transit canopy + crisp solid-backed `sector_07_transit` signage!
    b.chamfer_box((0.0, -hd - 1.25, 4.55), (12.8, 2.8, 0.42), cut=0.28, mat="cdi_pearl_titanium", bucket="monolith")
    b.box((0.0, -hd - 2.64, 4.46), (11.6, 0.08, 0.09), "cdi_emi_cyan", bucket="raw")
    b.chamfer_box((0.0, -hd - 2.60, 4.98), (5.8, 0.10, 1.08), cut=0.02, mat="cdi_slate_titanium", bucket="mech")
    b.atlas_quad((0.0, -hd - 2.68, 4.98), 5.6, 0.96, atlas="signage", region="sector_07_transit", facing="-Y")

    # Side Walls (-X = -11.83m, +X = +11.83m) & Rear Wall (+Y = +6.83m) WITH ELEVATED Z = +6.0m SKYWALK PORTALS!
    # Left (-X) & Right (+X) walls each have a HUGE 4.2m wide × 3.4m tall OPEN skybridge departure portal at Z = +6.0m!
    for sgn, fc in ((-1.0, "-X"), (+1.0, "+X")):
        b.add_wall_with_openings(
            (sgn * (hw - WALL_T * 0.5), 0.0, 0.0), D, H - 0.8, thick=WALL_T, facing=fc,
            openings=[
                # Elevated Skywalk Portal centered at Y = +4.6m (Z = 6.0 -> 9.4m!)
                {"pos": -4.6 if sgn < 0 else +4.6, "w": 4.0, "z0": 6.0, "z1": 9.4, "kind": "door"},
                # Lower street-side panoramic bay
                {"pos": +2.0 if sgn < 0 else -2.0, "w": 5.4, "z0": 0.45, "z1": 4.2, "kind": "window", "mullions": 2},
            ],
            wall_mat="cdi_pearl_titanium", frame_mat="cdi_slate_titanium", glass_mat=None, emi_mat="cdi_emi_cyan",
        )
    # Rear (+Y) wall with a 3rd wide 5.2m × 3.4m OPEN skybridge portal at Z = +6.0m!
    b.add_wall_with_openings(
        (0.0, +hd - WALL_T * 0.5, 0.0), W, H - 0.8, thick=WALL_T, facing="+Y",
        openings=[
            {"pos": 0.0, "w": 5.2, "z0": 6.0, "z1": 9.4, "kind": "door"},
        ],
        wall_mat="cdi_pearl_titanium", frame_mat="cdi_slate_titanium", glass_mat=None, emi_mat="cdi_emi_cyan",
    )

    # 3. CENTRAL VERTICAL TRANSFER CORE: TWIN ESCALATORS + GRAND STAIRS + OPEN TRUSS LIFT (Z = 0.0 -> +6.0 m!)
    # Twin Wide Illuminated Escalators (2.0m wide each!) climbing from Y = -3.6 -> Y = +2.6 (run = 6.2m)
    b.add_escalator_flight((-4.6, -3.6), z0=0.0, z1=6.0, run_len=6.2, width=2.0, rot_z_deg=0.0, emi_mat="cdi_emi_cyan", glass_balustrade=False)
    b.add_escalator_flight((-1.9, -3.6), z0=0.0, z1=6.0, run_len=6.2, width=2.0, rot_z_deg=0.0, emi_mat="cdi_emi_amber", glass_balustrade=False)
    # Grand Walkable Parallel Staircase (2.8m wide!) climbing smoothly Z = 0.0 -> +6.0m alongside escalators!
    b.add_walkable_stair_flight(
        (+1.7, -3.8), z0=0.0, z1=6.0, run_len=6.4, width=2.8, rot_z_deg=0.0,
        tread_mat="cdi_terrazzo_light", stringer_mat="cdi_slate_titanium", rail_mat="cdi_bronze_louver",
        glass_rail=False, emi_mat="cdi_emi_cyan", n_steps=28,
    )
    # Open Panoramic Titanium-Truss Lift Shaft (X = +8.2, Y = +1.0, Z = 0.0 -> +9.4m — ZERO glass!)
    lx, ly = +8.2, +1.0
    for sx in (-1.65, +1.65):
        for sy in (-1.55, +1.55):
            b.box((lx + sx, ly + sy, 4.7), (0.18, 0.18, 9.4), "cdi_slate_titanium", bucket="struct")
    for hz in (2.2, 4.4, 6.6, 8.8):
        for sx in (-1.65, +1.65):
            b.box((lx + sx, ly, hz), (0.06, 3.1, 0.07), "cdi_slate_titanium", bucket="mech")
        if hz >= 4.4:
            b.box((lx, ly - 1.55, hz), (3.2, 0.06, 0.07), "cdi_slate_titanium", bucket="mech")
    b.box((lx, ly - 1.55, 3.15), (3.2, 0.18, 0.32), "cdi_bronze_louver", bucket="mech")
    b.include_part(mkl.build_mkl_glass_elevator_car_4m, loc=(lx, ly, 0.02), scale=0.92)

    # 4. ELEVATED Z = +6.0m PEDESTRIAN SKYWALK DEPARTURE CONCOURSE (Y in [+2.6 .. +6.8], full 23.4m span!)
    b.box((0.0, +4.7, 5.82), (23.3, 4.3, 0.38), "cdi_terrazzo_light", bucket="monolith")
    b.box((0.0, +2.56, 5.82), (23.3, 0.22, 0.42), "cdi_slate_titanium", bucket="struct")
    b.box((0.0, +2.44, 5.74), (22.6, 0.06, 0.08), "cdi_emi_cyan", bucket="raw")
    # Support columns under elevated skywalk deck (positioned cleanly clear of escalator/stair runs!)
    for cx in (-9.6, -6.4, +4.6, +10.4):
        b.chamfer_box((cx, +2.75, 2.85), (0.58, 0.58, 5.70), cut=0.10, mat="cdi_slate_titanium", bucket="struct")
    # 100% Opaque tension-cable overlook balustrade along the elevated departure gallery (leaving openings at escalator/stair tops!)
    for rx, rw in ((-8.8, 5.8), (+5.4, 2.2), (+10.8, 1.8)):
        b.add_opaque_tension_balustrade(
            (rx - rw * 0.5, +2.66, 6.02), (rx + rw * 0.5, +2.66, 6.02),
            height=1.06, post_mat="cdi_slate_titanium", rail_mat="cdi_bronze_louver", emi_mat="cdi_emi_cyan",
        )

    # 5. TRANSIT DEPARTURE BOARDS, SECURITY PORTALS & CONCOURSE AMENITIES (BOTH LEVELS!)
    # Ground Concourse (Z = 0.0)
    b.include_part(mkl.build_mkl_holo_directory_kiosk, loc=(-8.6, -4.2, 0.0), rot_deg=(0.0, 0.0, +24.0), scale=0.96)
    b.include_part(mkl.build_mkl_security_scanner_arch, loc=(-8.4, +0.4, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=0.92)
    b.include_part(mkl.build_mkl_atrium_planter_bench_4m, loc=(+7.8, -4.4, 0.0), rot_deg=(0.0, 0.0, -18.0), scale=0.94)
    b.include_part(mkl.build_mkl_vending_dispenser_unit, loc=(-10.6, +4.6, 0.0), rot_deg=(0.0, 0.0, +90.0), scale=0.94)
    b.include_part(mkl.build_mkl_recycling_compactor_bin, loc=(+10.6, -2.4, 0.0), rot_deg=(0.0, 0.0, -90.0), scale=0.96)
    b.include_part(mkl.build_mkl_potted_palm_planter, loc=(-10.2, -5.2, 0.0), scale=0.96)
    b.include_part(mkl.build_mkl_potted_palm_planter, loc=(+10.2, -5.2, 0.0), scale=0.96)

    # Upper Skywalk Departure Deck (Z = +6.0m): benches, directory kiosk & giant backlit departure boards!
    b.include_part(mkl.build_mkl_atrium_planter_bench_4m, loc=(-8.2, +4.8, 6.02), scale=0.88)
    b.include_part(mkl.build_mkl_holo_directory_kiosk, loc=(+5.2, +5.4, 6.02), scale=0.88)
    # 3 Large Double-Sided Backlit Departure Telemetry Boards suspended cleanly above the transfer core!
    for bx, tile in ((-6.6, "nav_starchart"), (0.0, "flight_departures"), (+6.6, "weather_atmo")):
        b.chamfer_box((bx, +2.35, 8.25), (4.6, 0.24, 1.75), cut=0.06, mat="cdi_gunmetal_diagrid", bucket="mech")
        b.atlas_quad((bx, +2.21, 8.25), 4.25, 1.48, atlas="ui", region=tile, facing="-Y")
        b.atlas_quad((bx, +2.49, 8.25), 4.25, 1.48, atlas="ui", region=tile, facing="+Y")
        b.box((bx, +2.35, 7.34), (4.3, 0.28, 0.06), "cdi_emi_cyan", bucket="raw")
        if not cutaway_roof:
            for hx in (bx - 1.6, bx + 1.6):
                b.tube((hx, +2.35, 9.12), (hx, +2.35, 10.15), 0.045, "cdi_slate_titanium", segs=8, bucket="smooth")

    # 6. Vaulted Titanium Sun-Louver Clerestory Roof (omitted when cutaway_roof=True — ZERO glass!)
    if not cutaway_roof:
        for rx in (-11.4, -7.6, -3.8, 0.0, +3.8, +7.6, +11.4):
            b.beam((rx, -hd + 0.3, 9.3), (rx, -2.5, 10.35), 0.32, 0.42, "cdi_slate_titanium", bucket="struct")
            b.beam((rx, -2.5, 10.35), (rx, +2.5, 10.35), 0.32, 0.42, "cdi_slate_titanium", bucket="struct")
            b.beam((rx, +2.5, 10.35), (rx, +hd - 0.3, 9.3), 0.32, 0.42, "cdi_slate_titanium", bucket="struct")
        b.box((0.0, -4.6, 9.85), (W + 0.2, 4.8, 0.34), "cdi_pearl_titanium", bucket="monolith", rot=(math.radians(12.0), 0.0, 0.0))
        b.box((0.0, +4.6, 9.85), (W + 0.2, 4.8, 0.34), "cdi_pearl_titanium", bucket="monolith", rot=(math.radians(-12.0), 0.0, 0.0))
        for ly in (-2.0, -1.0, 0.0, +1.0, +2.0):
            b.box((0.0, ly, 10.32), (W - 0.8, 0.36, 0.08), "cdi_pearl_titanium", bucket="mech", rot=(math.radians(18.0), 0.0, 0.0))
        b.box((0.0, -3.0, 9.55), (W - 2.0, 0.14, 0.08), "cdi_emi_warm", bucket="raw")
        b.box((0.0, +3.0, 9.55), (W - 2.0, 0.14, 0.08), "cdi_emi_warm", bucket="raw")
    else:
        for sy in (-hd + WALL_T * 0.5, +hd - WALL_T * 0.5):
            b.box((0.0, sy, H - 0.78), (W, WALL_T + 0.04, 0.06), "cdi_emi_cyan", bucket="raw")

    # 7. Wave 6C Tier-3 Mid-Tier Practical Transit Hall Pass (walls, ceiling ducts, column collars & exterior corner relief!)
    #    Keep Z2=None so side-wall mezzanine trim never crosses the Z=+6.0m West/East skybridge departure portals!
    add_tier3_interior_shell_dress(
        b, W=W, D=D, H=H, Z2=None, cutaway_roof=cutaway_roof,
        palette_overrides={"hull": "cdi_pearl_titanium", "frame": "cdi_slate_titanium", "accent": "cdi_bronze_louver"},
        baseboard_mat="cdi_slate_titanium", wainscot_mat="cdi_bronze_louver", duct_mat="cdi_slate_titanium",
        emi_key="emi_cyan", emi_slot="cdi_emi_cyan",
        front_door=(0.0, 6.8, 4.2),
        column_bases=[(-9.6, +2.75, 0.0), (-6.4, +2.75, 0.0), (+4.6, +2.75, 0.0), (+10.4, +2.75, 0.0)],
        mfd_tile="flight_departures",
    )
    add_tier3_stratified_building_dress(
        b, W=W, D=D, H=H, wealth_tier="mid_tier",
        portals=None, corner_wall_x=hw, corner_wall_y=hd, corner_height=5.4,
        rear_service_door=True, mfd_tile="flight_departures",
    )
    b.sanitize_opaque_nanite_slots(default_opaque="cdi_slate_titanium")


# ===========================================================================
# CANONICAL 12-MODULE CATALOG (WITH PORTALS & WALK-NET METADATA!)
# ===========================================================================
CDI_CATALOG: list[dict[str, Any]] = [
    # --- Group A: 6 Brand-New Diverse Urban Building Silhouettes ---
    {
        "id": "cdi_stepped_terrace_apartments_32m",
        "group": "A_diverse_silhouettes",
        "culture_tier": "concord_civic_wealthy",
        "footprint_m": [32.0, 26.0, 42.0],
        "builder": build_cdi_stepped_terrace_apartments_32m,
        "supports_cutaway": False,
        "portals": [
            {"id": "lobby_south", "pos": [0.0, -11.8, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 4.8, "height_m": 3.8},
        ],
        "floor_z_levels": [0.0],
        "desc": "32×26×42m Concord Civic Wealthy asymmetric stepped residential tower w/ bronze louvers, planted loggias & open recessed ground lobby",
    },
    {
        "id": "cdi_cylindrical_atrium_tower_32m",
        "group": "A_diverse_silhouettes",
        "culture_tier": "concord_civic_commercial",
        "footprint_m": [32.0, 32.0, 56.0],
        "builder": build_cdi_cylindrical_atrium_tower_32m,
        "supports_cutaway": False,
        "portals": [
            {"id": "rotunda_south", "pos": [0.0, -14.1, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 6.4, "height_m": 6.4},
        ],
        "floor_z_levels": [0.0, 4.0],
        "desc": "32×32×56m Sculpted cylindrical pearl-titanium & curved sapphire-glass office drum w/ 6 spiral ribs, comms halo & 2-floor open rotunda w/ curved stair",
    },
    {
        "id": "cdi_brutalist_concrete_tenement_32m",
        "group": "A_diverse_silhouettes",
        "culture_tier": "working_class_docks",
        "footprint_m": [32.0, 22.0, 34.0],
        "builder": build_cdi_brutalist_concrete_tenement_32m,
        "supports_cutaway": False,
        "portals": [
            {"id": "alcove_west",   "pos": [-9.6, -11.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 6.2, "height_m": 3.8},
            {"id": "alcove_center", "pos": [0.0,  -11.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 6.2, "height_m": 3.8},
            {"id": "alcove_east",   "pos": [+9.6, -11.0, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 6.2, "height_m": 3.8},
        ],
        "floor_z_levels": [0.0],
        "desc": "32×22×34m Gritty working-class board-formed brutalist concrete tenement w/ caged exterior fire-escapes, rooftop cisterns/chillers & 3 roll-shutter shop alcoves",
    },
    {
        "id": "cdi_diagrid_corporate_midrise_32m",
        "group": "A_diverse_silhouettes",
        "culture_tier": "modern_civic_financial",
        "footprint_m": [32.0, 28.0, 48.0],
        "builder": build_cdi_diagrid_corporate_midrise_32m,
        "supports_cutaway": False,
        "portals": [
            {"id": "colonnade_lobby_south", "pos": [0.0, -9.2, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 4.4, "height_m": 3.8},
        ],
        "floor_z_levels": [0.0],
        "desc": "32×28×48m Modern financial X-braced dark gunmetal diagrid exoskeleton wrapping emerald curtain glass over dramatic double-height street colonnade",
    },
    {
        "id": "cdi_sawtooth_workshop_lofts_32m",
        "group": "A_diverse_silhouettes",
        "culture_tier": "industrial_artisan",
        "footprint_m": [32.0, 24.0, 20.0],
        "builder": build_cdi_sawtooth_workshop_lofts_32m,
        "supports_cutaway": False,
        "portals": [
            {"id": "bay_west",   "pos": [-9.6, -11.82, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 4.8, "height_m": 3.8},
            {"id": "bay_center", "pos": [0.0,  -11.82, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 4.8, "height_m": 3.8},
            {"id": "bay_east",   "pos": [+9.6, -11.82, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 4.8, "height_m": 3.8},
        ],
        "floor_z_levels": [0.0, 4.4],
        "desc": "32×24×20m Industrial/Artisan 4-bay north-light sawtooth glazed skylight lofts w/ exterior gantry hoist & 3 walk-in furnished workshop bays + loft stair",
    },
    {
        "id": "cdi_civic_library_pavilion_32m",
        "group": "A_diverse_silhouettes",
        "culture_tier": "public_cultural_landmark",
        "footprint_m": [32.0, 28.0, 22.0],
        "builder": build_cdi_civic_library_pavilion_32m,
        "supports_cutaway": False,
        "portals": [
            {"id": "ceremonial_south", "pos": [0.0, -8.6, 1.2], "normal": [0.0, -1.0, 0.0], "width_m": 5.2, "height_m": 4.2},
        ],
        "floor_z_levels": [0.0, 1.2, 5.2],
        "desc": "32×28×22m Monumental cantilevered stone-and-glass civic library/museum pavilion floating over broad public steps & open sunlit reading/exhibition hall",
    },
    # --- Group B: 6 True Walkable Multi-Floor Street-Level Interiors ---
    {
        "id": "cdi_interior_city_cantina_bar_16m",
        "group": "B_walkable_interiors",
        "culture_tier": "mixed_civic_hospitality",
        "footprint_m": [16.0, 16.0, 8.4],
        "builder": build_cdi_interior_city_cantina_bar_16m,
        "supports_cutaway": True,
        "portals": [
            {"id": "street_south", "pos": [-1.6, -7.83, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 3.4, "height_m": 3.2},
        ],
        "floor_z_levels": [0.0, 4.0],
        "stair_links": [{"from": [4.8, 6.0, 0.0], "to": [-0.6, 6.0, 4.0], "width_m": 2.2}],
        "desc": "16×16×8.4m 2-level walkable sci-fi city cantina bar w/ curved glowing bar counter, 7 stools, 3 booths, backlit bottle wall & 2.2m stair to Z=+4m VIP mezzanine",
    },
    {
        "id": "cdi_interior_tech_market_shop_16m",
        "group": "B_walkable_interiors",
        "culture_tier": "concord_civic_retail",
        "footprint_m": [16.0, 14.0, 5.2],
        "builder": build_cdi_interior_tech_market_shop_16m,
        "supports_cutaway": True,
        "portals": [
            {"id": "storefront_south", "pos": [0.0, -6.83, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 3.6, "height_m": 3.2},
            {"id": "stockroom_inner",  "pos": [-2.4, +3.6, 0.0], "normal": [0.0, +1.0, 0.0], "width_m": 2.4, "height_m": 2.8},
        ],
        "floor_z_levels": [0.0],
        "desc": "16×14×5.2m Walkable sci-fi avionics/gear boutique w/ illuminated glass display cases, backlit wall cabinets, UI kiosks, curved checkout & open back stockroom",
    },
    {
        "id": "cdi_interior_medbay_clinic_16m",
        "group": "B_walkable_interiors",
        "culture_tier": "concord_civic_medical",
        "footprint_m": [16.0, 16.0, 5.2],
        "builder": build_cdi_interior_medbay_clinic_16m,
        "supports_cutaway": True,
        "portals": [
            {"id": "vestibule_south", "pos": [0.0, -7.83, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 3.4, "height_m": 3.0},
        ],
        "floor_z_levels": [0.0],
        "desc": "16×16×5.2m Walkable white-and-cyan neighborhood medbay clinic w/ open sliding-frame vestibule, reception, lounge & 3 open glass-divided scanner-bed exam bays",
    },
    {
        "id": "cdi_interior_apartment_lobby_stairs_16m",
        "group": "B_walkable_interiors",
        "culture_tier": "concord_civic_residential",
        "footprint_m": [16.0, 14.0, 12.4],
        "builder": build_cdi_interior_apartment_lobby_stairs_16m,
        "supports_cutaway": True,
        "portals": [
            {"id": "vestibule_south", "pos": [-2.4, -6.83, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 3.2, "height_m": 3.2},
        ],
        "floor_z_levels": [0.0, 4.0, 8.0],
        "stair_links": [
            {"from": [3.4, -2.2, 0.0], "to": [6.2, -2.2, 4.0], "width_m": 2.15},
            {"from": [3.4, -2.2, 4.0], "to": [6.2, -2.2, 8.0], "width_m": 2.15},
        ],
        "desc": "16×14×12.4m 3-floor walkable residential lobby w/ concierge, parcel lockers, glass elevator shaft & switchback 2.15m stairwell climbing Z=0 -> +4 -> +8m",
    },
    {
        "id": "cdi_interior_industrial_dive_diner_16m",
        "group": "B_walkable_interiors",
        "culture_tier": "working_class_seedy",
        "footprint_m": [16.0, 14.0, 5.2],
        "builder": build_cdi_interior_industrial_dive_diner_16m,
        "supports_cutaway": True,
        "portals": [
            {"id": "street_south",     "pos": [-0.8, -6.83, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 3.0, "height_m": 3.0},
            {"id": "back_alley_north", "pos": [-0.8, +6.83, 0.0], "normal": [0.0, +1.0, 0.0], "width_m": 2.6, "height_m": 2.9},
        ],
        "floor_z_levels": [0.0],
        "desc": "16×14×5.2m Gritty working-class dive diner w/ front street entry + REAR BACK-ALLEY PASS-THROUGH DOOR, 7 steel stools, steaming kitchen pass, booths & cage lamps",
    },
    {
        "id": "cdi_interior_transit_skybridge_hall_24m",
        "group": "B_walkable_interiors",
        "culture_tier": "concord_civic_transit",
        "footprint_m": [24.0, 14.0, 10.4],
        "builder": build_cdi_interior_transit_skybridge_hall_24m,
        "supports_cutaway": True,
        "portals": [
            {"id": "street_south",   "pos": [0.0,    -6.83, 0.0], "normal": [0.0, -1.0, 0.0], "width_m": 6.8, "height_m": 4.2},
            {"id": "skybridge_west", "pos": [-11.83, +4.6,  6.0], "normal": [-1.0, 0.0, 0.0], "width_m": 4.0, "height_m": 3.4},
            {"id": "skybridge_east", "pos": [+11.83, +4.6,  6.0], "normal": [+1.0, 0.0, 0.0], "width_m": 4.0, "height_m": 3.4},
            {"id": "skybridge_north","pos": [0.0,    +6.83, 6.0], "normal": [0.0, +1.0, 0.0], "width_m": 5.2, "height_m": 3.4},
        ],
        "floor_z_levels": [0.0, 6.0],
        "stair_links": [
            {"from": [-4.6, -3.6, 0.0], "to": [-4.6, +2.6, 6.0], "width_m": 2.0, "kind": "escalator_up"},
            {"from": [-1.9, -3.6, 0.0], "to": [-1.9, +2.6, 6.0], "width_m": 2.0, "kind": "escalator_down"},
            {"from": [+1.7, -3.8, 0.0], "to": [+1.7, +2.6, 6.0], "width_m": 2.8, "kind": "grand_stair"},
        ],
        "desc": "24×14×10.4m 2-level walkable street-to-skybridge transfer hall w/ twin 2.0m escalators, 2.8m grand stair, glass lift & 3 open Z=+6m skybridge departure portals",
    },
]
CDI_BY_ID: dict[str, dict[str, Any]] = {spec["id"]: spec for spec in CDI_CATALOG}


# ===========================================================================
# In-Memory Cache API & Standalone GLB Exporter (12 Modules + Manifest!)
# ===========================================================================
def build_cdi_kit_cache(
    mats: dict[str, bpy.types.Material] | None = None,
    *,
    part_ids: list[str] | None = None,
    cutaway_roof: bool = False,
    twilight: bool = False,
    export_dir: str | None = None,
    verbose: bool = True,
) -> tuple[dict[str, bpy.types.Mesh], dict[str, Any]]:
    """Builds, caches, and optionally exports all 12 City Diversity & Interiors modules (+ manifest)."""
    theme_mats = mats if mats is not None else build_cdi_materials(twilight=twilight)
    targets = CDI_CATALOG if part_ids is None else [CDI_BY_ID[pid] for pid in part_ids]
    cache: dict[str, bpy.types.Mesh] = {}
    manifest_parts: list[dict[str, Any]] = []
    total_tris = 0

    if export_dir:
        os.makedirs(export_dir, exist_ok=True)

    for idx, spec in enumerate(targets, 1):
        pid = spec["id"]
        t0 = time.time()
        mesh_name = f"{pid}__cutaway" if (cutaway_roof and spec.get("supports_cutaway")) else pid
        cb = CityDiversityBuilder(mesh_name)
        if spec.get("supports_cutaway"):
            spec["builder"](cb, cutaway_roof=cutaway_roof)
        else:
            spec["builder"](cb)
        mesh = cb.finish(theme_mats)
        cache[mesh_name] = mesh

        tris = mk._mesh_tri_count(mesh)
        verts = len(mesh.vertices)
        bmin, bmax = mk._mesh_bounds(mesh)
        size = [round(bmax[i] - bmin[i], 3) for i in range(3)]
        slot_keys = json.loads(mesh.get("mk_slot_keys", "[]"))
        total_tris += tris

        size_bytes = 0
        glb_rel = None
        if export_dir:
            tmp_obj = bpy.data.objects.new(pid, mesh)
            bpy.context.scene.collection.objects.link(tmp_obj)
            glb_path = os.path.join(export_dir, f"{pid}.glb")
            export_glb(tmp_obj, glb_path)
            size_bytes = os.path.getsize(glb_path)
            glb_rel = os.path.relpath(glb_path, PROJECT).replace(os.sep, "/")
            bpy.data.objects.remove(tmp_obj, do_unlink=True)

        rec: dict[str, Any] = {
            "index": idx,
            "id": pid,
            "group": spec["group"],
            "culture_tier": spec["culture_tier"],
            "description": spec["desc"],
            "visual_glb": glb_rel,
            "ue_static_mesh": f"{CDI_UE_FOLDER}/SM_{pid}.SM_{pid}",
            "triangles": tris,
            "vertices": verts,
            "size_bytes": size_bytes,
            "bounds_min": bmin,
            "bounds_max": bmax,
            "size_m": size,
            "portals": spec.get("portals", []),
            "floor_z_levels": spec.get("floor_z_levels", [0.0]),
            "stair_links": spec.get("stair_links", []),
            "material_slots": slot_keys,
            "build_s": round(time.time() - t0, 2),
        }
        manifest_parts.append(rec)
        if verbose:
            kb = f"{size_bytes // 1024:5d} KB" if export_dir else "in-mem "
            print(
                f"[city_diversity_interiors_kit] ({idx:02d}/{len(targets):02d}) {pid:42s} | "
                f"{tris:7,d} tris | {size[0]:5.1f}x{size[1]:5.1f}x{size[2]:5.1f}m | {kb} ({rec['build_s']:.2f}s)",
                flush=True,
            )

    manifest: dict[str, Any] = {
        "schema_version": "1.0.0",
        "kit_id": "city_diversity_interiors_kit",
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "ue_content_folder": CDI_UE_FOLDER,
        "module_count": len(manifest_parts),
        "total_unique_tris": total_tris,
        "avg_tris_per_module": round(total_tris / max(1, len(manifest_parts)), 1),
        "parts": manifest_parts,
    }

    if export_dir:
        man_path = os.path.join(export_dir, "city_diversity_interiors_kit_manifest.json")
        with open(man_path, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
        if verbose:
            print(
                f"[city_diversity_interiors_kit] Wrote manifest ({len(manifest_parts)} modules, "
                f"{total_tris:,d} total unique tris): {man_path}",
                flush=True,
            )

    return cache, manifest


def export_all_cdi_kit(out_dir: str = CDI_OUT_DIR) -> dict[str, Any]:
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    _cache, manifest = build_cdi_kit_cache(twilight=False, export_dir=out_dir, verbose=True)
    return manifest


if __name__ == "__main__":
    export_all_cdi_kit()
