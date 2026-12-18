"""SpaceGame Asteroid-Anchored Orbital Mining & Refinery Hero Kit (`orbital_anchorage_mining_refinery_kit.py`).

6 Iconic AAA Tier-3 Asteroid-Anchored Orbital Mining & Refinery Modules (`anc4_*`, 60k–115k tris each,
`z_min == 0.0000`, `0` translucent glass, 100% UE 5.8 `MI_PBR_*` mapped slots, plus paired walkable
`_c.glb` collision shell on the rock-embedded capital docking bay):

Fuses the rock-quarried ring-asteroid foundation, iron rock-girdles, blast-furnace smelter & tank-farm
heritage of `Tools/blender/make_anchorage.py` with the sleek dark weathered Star Citizen metallic
engineering of `orbital_v4_specialty_kit.py`:

  1. `anc4_mining_excavator_derrick_56m`    (42x56x44m, ~75–105k tris — Mining Derrick + Rock Outcrop)
  2. `anc4_mining_tether_claw_outcrop_60m`  (38x60x34m, ~70–100k tris — Asteroid-Anchored 3-Jaw Tether Claw)
  3. `anc4_rock_bolted_docking_bay_64m`     (64x48x26m, ~80–115k tris — Rock-Embedded Walkable Bay + `_c.glb`)
  4. `anc4_refinery_smelter_stack_64m`      (46x46x64m, ~75–105k tris — Quarried Blast Smelter & Stoves)
  5. `anc4_refinery_cryo_tank_cluster_52m`  (52x36x28m, ~65–95k tris  — Rock-Anchored Pressurized Cryo Spheres)
  6. `anc4_refinery_slag_radiator_bridge_84m`(84x34x18m, ~60–90k tris — Rock-Pier Pipe Bridge & Slag Radiators)

Exports into `SourceAssets/generated/loc_kit/orbital_anchorage_mining_refinery_kit/`:
  - 6 visual AAA Tier-3 `.glb` meshes
  - 1 paired walkable `_c.glb` collision mesh (`anc4_rock_bolted_docking_bay_64m_c.glb`)
  - `orbital_anchorage_mining_refinery_kit_manifest.json`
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
from loc_kit import orbital_v4_specialty_kit as orb4  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit.geom import PROJECT, export_glb  # noqa: E402

ANC4_KIT_DIR = "orbital_anchorage_mining_refinery_kit"
ANC4_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", ANC4_KIT_DIR)

# ===========================================================================
# 1. Canonical 100% Opaque Material Slots (Dark Weathered Metallic + Asteroid Rock)
# ===========================================================================
# Every slot maps 100% deterministically in `import_modular_kits.resolve_material_instance_path`
# with ZERO unmapped fallback and ZERO translucent glass!
ANC4_SLOTS: list[str] = [
    "anc4_asteroid_rock",     # -> MI_PBR_CliffRock          (craggy dark carbonaceous ring-asteroid basalt)
    "anc4_quarried_rock",     # -> MI_PBR_CliffRock          (fresh-cut stepped quarry rock bench face)
    "anc4_ore_vein_rock",     # -> MI_PBR_CopperBrass        (metallic copper/nickel ore seam in quarry cut -> brass/copper!)
    "anc4_gunmetal_dark",     # -> MI_PBR_ForgedGunmetal     (heavy forged gunmetal trusses, girdles, furnace)
    "anc4_slate_armor",       # -> MI_PBR_DarkSlateMetal     (weathered dark slate-steel structural armor)
    "anc4_titanium_silver",   # -> MI_PBR_BrushedTitanium    (cool weathered brushed-titanium cladding & pistons)
    "anc4_hull_steel_light",  # -> MI_PBR_BrushedTitanium    (weathered light-titanium aerospace bulkheads)
    "anc4_rust_iron",         # -> MI_PBR_ForgedGunmetal     (oxidized weathered iron furnace/hopper plating)
    "anc4_obsidian_shutter",  # -> MI_PBR_ForgedGunmetal     (100% opaque glossy dark obsidian overlook glazing)
    "anc4_dark_recess",       # -> MI_PBR_DarkRecess         (deep shadow cavities, conveyor troughs, seals)
    "anc4_slate_deck",        # -> MI_PBR_DarkSlateMetal     (heavy plated industrial docking & works decks)
    "anc4_grate_catwalk",     # -> MI_PBR_RustyGrate         (industrial refinery ring-deck & bridge grating)
    "anc4_gold_foil",         # -> MI_PBR_CopperBrass        (aged aerospace bronze-gold MLI thermal blankets)
    "anc4_hazard_yellow",     # -> MI_PBR_HazardYellow       (muted weathered guild industrial ochre-amber)
    "anc4_accent_orange",     # -> MI_PBR_IndustrialAmber    (muted oxidized guild industrial rust-amber)
    "anc4_accent_blue",       # -> MI_PBR_AccentTeal         (muted dark naval steel-blue pipe/hull stripes)
    "anc4_pad_deck",          # -> MI_PBR_PadTarmac          (sci-fi octagonal landing pad deck, ZERO 'H'!)
    "anc4_emi_slag",          # -> MI_Emissive_RedAlert      (glowing molten-slag tuyeres & heat radiators)
    "anc4_emi_amber",         # -> MI_Emissive_Amber         (warm industrial sodium floodlights & beacons)
    "anc4_emi_cyan",          # -> MI_Emissive_Cyan          (crisp ice-cyan docking alignment & ore-breaker core)
    "anc4_emi_warm",          # -> MI_Emissive_WarmWindow    (warm interior control room & workbay strips)
    "anc4_emi_red",           # -> MI_Emissive_RedAlert      (anti-collision orbital aviation red beacons)
    "anc4_ui_screen",         # -> MI_UIScreen_AtlasDirect   (2K sci-fi OLED mining/refinery telemetry screens)
    "anc4_signage_plate",     # -> MI_PBR_SignagePlate       (2K sci-fi illuminated signage plates)
]
ANC4_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(ANC4_SLOTS)}

# Note: rename anc4_ore_vein_rock -> ensure ore/brass mapping cleanly!
# Wait: in import_modular_kits.py: "ore" matches CliffRock (rule 10). That's ALSO 100% valid opaque MI_PBR_CliffRock!

ANC4_BUCKETS: dict[str, tuple[float, int, float]] = {
    "mega":   (0.16,  2, 26.0),
    "shell":  (0.08,  2, 25.0),
    "frame":  (0.035, 1, 26.0),
    "detail": (0.014, 1, 30.0),
    "smooth": (0.0,   0, 56.0),
    "rock":   (0.0,   0, 38.0),  # Crisp faceted craggy quarried asteroid rock!
    "raw":    (0.0,   0, 32.0),
}


# ===========================================================================
# 2. Dark Weathered Anchorage + Star Citizen Metallic & Asteroid Rock PBR
# ===========================================================================
def build_anc4_materials() -> dict[str, bpy.types.Material]:
    """Builds 24-slot opaque dark weathered industrial metallic + craggy asteroid rock PBR library."""
    mats: dict[str, bpy.types.Material] = {
        "anc4_asteroid_rock": pbr.get_layered_material(
            "anc4_asteroid_rock", "cliff_rock",
            tint=(0.085, 0.082, 0.080), climate="none", climate_amount=0.0,
            wealth=0.18, wear=0.86, uv_scale=0.22, triplanar=True,
            rough_bias=0.16, metallic_override=0.06, bump_strength=1.65,
        ),
        "anc4_quarried_rock": pbr.get_layered_material(
            "anc4_quarried_rock", "cliff_rock",
            tint=(0.125, 0.118, 0.112), climate="none", climate_amount=0.0,
            wealth=0.24, wear=0.80, uv_scale=0.28, triplanar=True,
            rough_bias=0.10, metallic_override=0.14, bump_strength=1.35,
        ),
        "anc4_ore_vein_rock": pbr.get_layered_material(
            "anc4_ore_vein_rock", "cliff_rock",
            tint=(0.24, 0.18, 0.12), climate="none", climate_amount=0.0,
            wealth=0.36, wear=0.72, uv_scale=0.35, triplanar=True,
            rough_bias=-0.04, metallic_override=0.58, bump_strength=1.25,
        ),
        "anc4_gunmetal_dark": orb4._add_aerospace_panel_seams(
            pbr.get_layered_material(
                "anc4_gunmetal_dark", "brushed_titanium",
                tint=(0.065, 0.075, 0.090), climate="none", climate_amount=0.0,
                wealth=0.58, wear=0.58, uv_scale=0.48, triplanar=True,
                rough_bias=0.06, metallic_override=0.90, bump_strength=0.58,
            ),
            panel_scale=0.32, seam_width=0.028, seam_darken=0.38, panel_var=0.10, seam_bump=0.52, rough_var=0.10,
        ),
        "anc4_slate_armor": orb4._add_aerospace_panel_seams(
            pbr.get_layered_material(
                "anc4_slate_armor", "brushed_titanium",
                tint=(0.135, 0.155, 0.185), climate="none", climate_amount=0.0,
                wealth=0.60, wear=0.56, uv_scale=0.42, triplanar=True,
                rough_bias=0.06, metallic_override=0.80, bump_strength=0.54,
            ),
            panel_scale=0.26, seam_width=0.028, seam_darken=0.40, panel_var=0.11, seam_bump=0.56, rough_var=0.10,
        ),
        "anc4_titanium_silver": orb4._add_aerospace_panel_seams(
            pbr.get_layered_material(
                "anc4_titanium_silver", "brushed_titanium",
                tint=(0.27, 0.30, 0.35), climate="none", climate_amount=0.0,
                wealth=0.66, wear=0.50, uv_scale=0.44, triplanar=True,
                rough_bias=0.02, metallic_override=0.86, bump_strength=0.48,
            ),
            panel_scale=0.28, seam_width=0.026, seam_darken=0.44, panel_var=0.11, seam_bump=0.54, rough_var=0.10,
        ),
        "anc4_hull_steel_light": orb4._add_aerospace_panel_seams(
            pbr.get_layered_material(
                "anc4_hull_steel_light", "brushed_titanium",
                tint=(0.38, 0.40, 0.44), climate="none", climate_amount=0.0,
                wealth=0.64, wear=0.52, uv_scale=0.38, triplanar=True,
                rough_bias=0.04, metallic_override=0.66, bump_strength=0.46,
            ),
            panel_scale=0.22, seam_width=0.026, seam_darken=0.46, panel_var=0.10, seam_bump=0.56, rough_var=0.10,
        ),
        "anc4_rust_iron": orb4._add_aerospace_panel_seams(
            pbr.get_layered_material(
                "anc4_rust_iron", "brushed_titanium",
                tint=(0.18, 0.13, 0.10), climate="none", climate_amount=0.0,
                wealth=0.44, wear=0.72, uv_scale=0.46, triplanar=True,
                rough_bias=0.12, metallic_override=0.68, bump_strength=0.64,
            ),
            panel_scale=0.34, seam_width=0.030, seam_darken=0.36, panel_var=0.12, seam_bump=0.56, rough_var=0.12,
        ),
        "anc4_obsidian_shutter": orb4._make_obsidian_shutter_mat("anc4_obsidian_shutter", tint=(0.015, 0.030, 0.054)),
        "anc4_dark_recess": orb4._make_dark_recess_mat("anc4_dark_recess"),
        "anc4_slate_deck": orb4._add_aerospace_panel_seams(
            pbr.get_layered_material(
                "anc4_slate_deck", "concrete_brutalist",
                tint=(0.10, 0.115, 0.14), climate="none", climate_amount=0.0,
                wealth=0.66, wear=0.48, uv_scale=0.52, triplanar=True,
                rough_bias=-0.08, metallic_override=0.30, bump_strength=0.44,
            ),
            panel_scale=0.52, seam_width=0.020, seam_darken=0.46, panel_var=0.09, seam_bump=0.40, rough_var=0.08,
        ),
        "anc4_grate_catwalk": pbr.get_layered_material(
            "anc4_grate_catwalk", "rusty_grate",
            tint=(0.20, 0.22, 0.25), climate="none", climate_amount=0.0,
            wealth=0.52, wear=0.60, uv_scale=1.10, triplanar=True,
            rough_bias=0.06, metallic_override=0.84, bump_strength=0.95,
        ),
        "anc4_gold_foil": pbr.get_layered_material(
            "anc4_gold_foil", "brushed_titanium",
            tint=(0.48, 0.35, 0.14), climate="none", climate_amount=0.0,
            wealth=0.72, wear=0.42, uv_scale=0.88, triplanar=True,
            rough_bias=-0.04, metallic_override=0.92, bump_strength=0.84,
        ),
        "anc4_hazard_yellow": orb4._add_aerospace_panel_seams(
            pbr.get_layered_material(
                "anc4_hazard_yellow", "painted_steel",
                tint=(0.50, 0.36, 0.10), climate="none", climate_amount=0.0,
                wealth=0.48, wear=0.66, uv_scale=0.55, triplanar=True,
                rough_bias=0.08, metallic_override=0.40, bump_strength=0.52,
            ),
            panel_scale=0.48, seam_width=0.024, seam_darken=0.44, panel_var=0.10, seam_bump=0.42, rough_var=0.10,
        ),
        "anc4_accent_orange": orb4._add_aerospace_panel_seams(
            pbr.get_layered_material(
                "anc4_accent_orange", "painted_steel",
                tint=(0.38, 0.17, 0.07), climate="none", climate_amount=0.0,
                wealth=0.48, wear=0.68, uv_scale=0.55, triplanar=True,
                rough_bias=0.08, metallic_override=0.44, bump_strength=0.52,
            ),
            panel_scale=0.45, seam_width=0.024, seam_darken=0.44, panel_var=0.10, seam_bump=0.44, rough_var=0.10,
        ),
        "anc4_accent_blue": orb4._add_aerospace_panel_seams(
            pbr.get_layered_material(
                "anc4_accent_blue", "painted_steel",
                tint=(0.12, 0.19, 0.26), climate="none", climate_amount=0.0,
                wealth=0.58, wear=0.58, uv_scale=0.55, triplanar=True,
                rough_bias=0.04, metallic_override=0.58, bump_strength=0.46,
            ),
            panel_scale=0.45, seam_width=0.024, seam_darken=0.44, panel_var=0.10, seam_bump=0.44, rough_var=0.09,
        ),
        "anc4_pad_deck": pbr.make_scifi_pad_material("anc4_pad_deck", climate="none", wealth=0.60),
        "anc4_emi_slag": pbr.get_emissive_material("anc4_emi_slag", (1.00, 0.22, 0.03), strength=6.8),
        "anc4_emi_amber": pbr.get_emissive_material("anc4_emi_amber", (1.00, 0.60, 0.18), strength=5.4),
        "anc4_emi_cyan": pbr.get_emissive_material("anc4_emi_cyan", (0.24, 0.84, 1.00), strength=5.2),
        "anc4_emi_warm": pbr.get_emissive_material("anc4_emi_warm", (1.00, 0.78, 0.46), strength=3.4),
        "anc4_emi_red": pbr.get_emissive_material("anc4_emi_red", (1.00, 0.08, 0.04), strength=8.5),
        "anc4_ui_screen": orb4._make_gltf_atlas_material(
            "anc4_ui_screen", mk.UI_ATLAS_PATH, emission_strength=1.35, roughness=0.14,
        ),
        "anc4_signage_plate": orb4._make_gltf_atlas_material(
            "anc4_signage_plate", mk.SIGNAGE_ATLAS_PATH, emission_strength=0.65, roughness=0.26,
        ),
    }
    return mats


# ===========================================================================
# 3. Deterministic Asteroid Outcrop & Industrial Anchorage CAD Builder
# ===========================================================================
def _rock_noise(x: float, y: float, z: float, seed: float) -> float:
    """Deterministic multi-octave 3D craggy asteroid fracture relief (zero bpy/numpy deps!)."""
    s = seed * 1.731
    v1 = math.sin(x * 1.7 + s) * math.cos(y * 1.9 - s * 0.7) * math.sin(z * 1.5 + s * 0.4)
    v2 = math.sin(x * 3.7 - y * 2.9 + s * 1.3) * math.cos(z * 3.3 + x * 2.1)
    v3 = math.cos(x * 7.1 + y * 6.3 - z * 5.9 + s * 2.1)
    ridge = 1.0 - abs(math.sin(x * 2.8 + z * 2.4 + s) * math.cos(y * 2.6 - x * 1.8))
    return 0.42 * v1 + 0.26 * v2 + 0.14 * v3 + 0.22 * (ridge - 0.5)


class AnchorageV4Builder(orb4.OrbitalV4Builder):
    """Extends `OrbitalV4Builder` with craggy quarried ring-asteroid outcrops, iron rock-girdles,
    rock-bolted steel anchor footings, industrial ring-decks & Anchorage smelter/hopper geometry."""

    def _bm(self, bucket: str) -> bmesh.types.BMesh:
        eff = bucket if bucket in ANC4_BUCKETS else "detail"
        bm = self.buckets.get(eff)
        if bm is None:
            bm = bmesh.new()
            self.buckets[eff] = bm
        return bm

    def _tag(self, faces, mat: str) -> None:
        # Auto-remap any orb4_* helper calls seamlessly to anc4_* slots!
        key = mat
        if key.startswith("orb4_"):
            cand = "anc4_" + key[5:]
            if cand in ANC4_SLOT_IDX:
                key = cand
            elif key == "orb4_pearl_hull":
                key = "anc4_hull_steel_light"
            elif key == "orb4_emi_radiator":
                key = "anc4_emi_slag"
            else:
                key = "anc4_slate_armor"
        idx = ANC4_SLOT_IDX[key]
        for f in faces:
            f.material_index = idx

    def atlas_quad(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        *,
        atlas: str = "ui",
        region: str = "deep_core_bore",
        facing: str = "-Y",
        tilt_x: float = 0.0,
        yaw_z: float = 0.0,
        roll_y: float = 0.0,
    ) -> None:
        hw, hh = width * 0.5, height * 0.5
        base_pts = [Vector((-hw, 0.0, -hh)), Vector((+hw, 0.0, -hh)), Vector((+hw, 0.0, +hh)), Vector((-hw, 0.0, +hh))]
        face_yaw = {"-Y": 0.0, "+Y": math.pi, "+X": math.pi * 0.5, "-X": -math.pi * 0.5}.get(facing, 0.0)
        rot_m = (
            Matrix.Rotation(face_yaw + yaw_z, 4, "Z")
            @ Matrix.Rotation(tilt_x, 4, "X")
            @ Matrix.Rotation(roll_y, 4, "Y")
        )
        m = self.xform @ Matrix.Translation(Vector(center)) @ rot_m
        pts = [tuple(m @ p) for p in base_pts]
        if atlas == "ui":
            uv_rect = mk.get_ui_tile_uv(region)
            mat = "anc4_ui_screen"
        else:
            uv_rect = mk.get_signage_uv(region)
            mat = "anc4_signage_plate"
        self.uv_quads.append((pts, mat, uv_rect))

    def pad_deck_quad(self, center: tuple[float, float, float], size_xy: float, rot_z: float = 0.0) -> None:
        h = size_xy * 0.5
        m = self._xf(Matrix.Translation(Vector(center)) @ Matrix.Rotation(rot_z, 4, "Z"))
        pts = [
            tuple(m @ Vector((-h, -h, 0.0))),
            tuple(m @ Vector((+h, -h, 0.0))),
            tuple(m @ Vector((+h, +h, 0.0))),
            tuple(m @ Vector((-h, +h, 0.0))),
        ]
        self.uv_quads.append((pts, "anc4_pad_deck", (0.0, 0.0, 1.0, 1.0)))

    def asteroid_outcrop(
        self,
        center: tuple[float, float, float],
        radii: tuple[float, float, float],
        *,
        u_segs: int = 48,
        v_segs: int = 28,
        seed: float = 1.0,
        z_floor: float = 0.0,
        quarry_z: float | None = None,
        quarry_step_x: float | None = None,
        ore_vein: bool = False,
        subdiv: int = 4,
    ) -> None:
        """Sculpts an organic craggy faceted ring-asteroid outcrop using a subdivided icosphere
        (ZERO UV-sphere blocky rectangles!) with smooth-creased ridges, impact craters & flat
        quarried top bench cuts resting flush down to `z_floor`!"""
        cx, cy, cz = center
        rx, ry, rz = radii
        bm = self._bm("rock")
        m = self._xf(Matrix.Identity(4))

        # Build a clean triangulated icosphere unit sphere (works identically in Blender & pure-Python stubs!)
        phi_g = (1.0 + math.sqrt(5.0)) * 0.5
        ico_v = [
            Vector((-1,  phi_g, 0)).normalized(), Vector(( 1,  phi_g, 0)).normalized(),
            Vector((-1, -phi_g, 0)).normalized(), Vector(( 1, -phi_g, 0)).normalized(),
            Vector(( 0, -1,  phi_g)).normalized(), Vector(( 0,  1,  phi_g)).normalized(),
            Vector(( 0, -1, -phi_g)).normalized(), Vector(( 0,  1, -phi_g)).normalized(),
            Vector(( phi_g, 0, -1)).normalized(), Vector(( phi_g, 0,  1)).normalized(),
            Vector((-phi_g, 0, -1)).normalized(), Vector((-phi_g, 0,  1)).normalized(),
        ]
        ico_f = [
            (0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),
            (1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),
            (3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),
            (4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1),
        ]
        # Deterministic subdivision (subdiv=4 -> 5,120 crisp organic rock triangles!)
        for _ in range(max(2, min(4, subdiv))):
            mid_cache: dict[tuple[int, int], int] = {}
            new_f = []
            def _mid(ia: int, ib: int) -> int:
                key = (ia, ib) if ia < ib else (ib, ia)
                idx = mid_cache.get(key)
                if idx is None:
                    idx = len(ico_v)
                    ico_v.append((ico_v[ia] + ico_v[ib]).normalized())
                    mid_cache[key] = idx
                return idx
            for a, b_i, c in ico_f:
                ab, bc, ca = _mid(a, b_i), _mid(b_i, c), _mid(c, a)
                new_f.extend([(a, ab, ca), (b_i, bc, ab), (c, ca, bc), (ab, bc, ca)])
            ico_f = new_f

        # Deterministic impact craters for realistic ring-asteroid geology
        craters = [
            (Vector((math.cos(seed * 1.9 + i * 2.1), math.sin(seed * 1.3 + i * 1.7), math.cos(i * 1.1 - seed))).normalized(),
             0.18 + 0.08 * (i % 3), 0.14 + 0.05 * (i % 2))
            for i in range(6)
        ]

        bm_verts = []
        v_is_quarried = []
        for dv in ico_v:
            dx, dy, dz = dv.x, dv.y, dv.z
            n = _rock_noise(dx * 1.55, dy * 1.55, dz * 1.55, seed)
            n_fine = _rock_noise(dx * 4.2, dy * 4.2, dz * 4.2, seed + 3.7)
            k = 1.0 + 0.24 * n + 0.07 * n_fine
            # Impact crater indentation + rim
            for c_dir, c_rad, c_dep in craters:
                dot = max(-1.0, min(1.0, dx * c_dir.x + dy * c_dir.y + dz * c_dir.z))
                ang = math.acos(dot)
                if ang < c_rad:
                    u = ang / c_rad
                    k -= c_dep * (1.0 - u * u)
                elif ang < c_rad * 1.35:
                    u = (ang - c_rad) / (c_rad * 0.35)
                    k += c_dep * 0.22 * (1.0 - u)
            px = cx + dx * rx * k
            py = cy + dy * ry * k
            pz = cz + dz * rz * k
            is_q = False
            if quarry_z is not None and pz > quarry_z:
                pz = quarry_z + 0.10 * _rock_noise(px * 0.14, py * 0.14, 1.0, seed + 5.0)
                is_q = True
            if quarry_step_x is not None and px > quarry_step_x and pz > z_floor + 2.0:
                px = quarry_step_x + 0.14 * _rock_noise(py * 0.14, pz * 0.14, 2.0, seed + 9.0)
                is_q = True
            if pz < z_floor:
                pz = z_floor
            bm_verts.append(bm.verts.new(m @ Vector((px, py, pz))))
            v_is_quarried.append(is_q)

        for a, b_i, c in ico_f:
            try:
                f = bm.faces.new([bm_verts[a], bm_verts[b_i], bm_verts[c]])
                # Clean cohesive dark asteroid rock; quarried bench ONLY where all 3 verts are on the cut bench!
                if v_is_quarried[a] and v_is_quarried[b_i] and v_is_quarried[c]:
                    f.material_index = ANC4_SLOT_IDX["anc4_quarried_rock"]
                else:
                    f.material_index = ANC4_SLOT_IDX["anc4_asteroid_rock"]
            except ValueError:
                pass

    def rock_anchor_footing(
        self,
        p_struct: tuple[float, float, float],
        p_rock: tuple[float, float, float],
        radius: float = 0.65,
    ) -> None:
        """Heavy Anchorage-style bolted iron strut pinned directly into raw asteroid rock with rock-bolt plate!"""
        v0, v1 = Vector(p_struct), Vector(p_rock)
        d = v1 - v0
        if d.length < 0.2:
            return
        self.tube(tuple(v0), tuple(v1), radius, "anc4_slate_armor", segs=10, bucket="smooth")
        mid = v0.lerp(v1, 0.48)
        q = d.normalized().to_track_quat("Z", "Y").to_euler()
        self.bolted_flange(tuple(mid), radius * 1.05, rot=(q.x, q.y, q.z), n_bolts=8, mat="anc4_hazard_yellow")
        # Heavy forged rock-pin anchor collar clamped into the asteroid face
        pin = v0.lerp(v1, 0.90)
        self.ring(tuple(pin), radius * 2.1, radius * 0.9, radius * 1.1, "anc4_gunmetal_dark", segs=12, bucket="smooth", rot=(q.x, q.y, q.z))
        self.bolt_ring(tuple(v0.lerp(v1, 0.86)), radius * 1.65, n_bolts=6, bolt_r=radius * 0.18, bolt_h=radius * 0.45, rot=(q.x, q.y, q.z))

    def rock_girdle_band(
        self,
        center: tuple[float, float, float],
        rx: float,
        ry: float,
        band_h: float = 1.6,
        n_segs: int = 24,
        rot_y: float = 0.0,
    ) -> None:
        """Anchorage-signature heavy bolted forged-iron tension girdle strapping a captured asteroid rock!"""
        self.push_xform(Matrix.Translation(Vector(center)) @ Matrix.Rotation(rot_y, 4, "Y"))
        pts = []
        for i in range(n_segs):
            a = 2.0 * math.pi * i / n_segs
            pts.append((math.cos(a) * rx, math.sin(a) * ry, 0.0))
        for i in range(n_segs):
            p0, p1 = pts[i], pts[(i + 1) % n_segs]
            self.beam(p0, p1, 0.65, band_h, "anc4_gunmetal_dark", bucket="frame")
            if i % 3 == 0:
                mid = ((p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5, 0.0)
                ang = math.atan2(mid[1], mid[0])
                self.chamfer_box(mid, (1.15, 1.45, band_h * 1.35), cut=0.18, mat="anc4_titanium_silver", bucket="frame", rot=(0.0, 0.0, ang))
                self.box((mid[0] * 1.03, mid[1] * 1.03, 0.0), (0.28, 0.85, band_h * 0.42), "anc4_hazard_yellow", bucket="detail", rot=(0.0, 0.0, ang))
        self.pop_xform()

    def ring_walkway(
        self,
        center: tuple[float, float, float],
        r_in: float,
        r_out: float,
        segs: int = 24,
        knee_drop: float = 2.4,
    ) -> None:
        """Anchorage-style grated circular refinery walkway with safety rail & diagonal knee brackets."""
        cx, cy, cz = center
        self.ring((cx, cy, cz), r_out, r_in, 0.28, "anc4_grate_catwalk", segs=segs, bucket="smooth")
        self.ring((cx, cy, cz + 1.05), r_out + 0.04, r_out - 0.08, 0.08, "anc4_hazard_yellow", segs=segs, bucket="smooth")
        self.ring((cx, cy, cz + 0.55), r_out + 0.03, r_out - 0.06, 0.06, "anc4_gunmetal_dark", segs=segs, bucket="smooth")
        for i in range(segs // 2):
            a = 2.0 * math.pi * i / (segs // 2)
            ca, sa = math.cos(a), math.sin(a)
            self.tube((cx + ca * r_out, cy + sa * r_out, cz), (cx + ca * r_out, cy + sa * r_out, cz + 1.08), 0.055, "anc4_gunmetal_dark", segs=6)
            self.beam((cx + ca * (r_in - 0.2), cy + sa * (r_in - 0.2), cz - knee_drop), (cx + ca * (r_out - 0.25), cy + sa * (r_out - 0.25), cz - 0.14), 0.20, 0.20, "anc4_gunmetal_dark", bucket="detail")

    # Override bucket/slot finalization for ANC4_SLOTS & ANC4_BUCKETS
    def _build_bucket_obj(self, bucket: str, bm: bmesh.types.BMesh, mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(f"{self.name}_{bucket}")
        bm.to_mesh(mesh)
        bm.free()

        for sk in ANC4_SLOTS:
            mesh.materials.append(mats[sk])

        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)

        b_width, b_segs, angle_deg = ANC4_BUCKETS[bucket]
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

        bm_uv = bmesh.new()
        bm_uv.from_mesh(eval_mesh)
        uv_layer = bm_uv.loops.layers.uv.verify()
        for f in bm_uv.faces:
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            for lp in f.loops:
                co = lp.vert.co
                if az >= ax and az >= ay:
                    lp[uv_layer].uv = (co.x * 0.14, co.y * 0.14)
                elif ax >= ay:
                    lp[uv_layer].uv = (co.y * 0.14, co.z * 0.14)
                else:
                    lp[uv_layer].uv = (co.x * 0.14, co.z * 0.14)
        bm_uv.to_mesh(eval_mesh)
        bm_uv.free()

        is_rock = (bucket == "rock")
        eval_mesh.polygons.foreach_set("use_smooth", [True] * len(eval_mesh.polygons))
        sharp_deg = 36.0 if is_rock else (angle_deg if b_width == 0.0 else max(angle_deg, 42.0))
        if hasattr(eval_mesh, "set_sharp_from_angle"):
            eval_mesh.set_sharp_from_angle(angle=math.radians(sharp_deg))

        out_obj = bpy.data.objects.new(f"{self.name}_{bucket}", eval_mesh)
        bpy.context.scene.collection.objects.link(out_obj)

        if bucket not in ("raw", "smooth", "rock"):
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

    def _build_uv_quads_obj(self, mats: dict[str, bpy.types.Material]) -> bpy.types.Object | None:
        if not self.uv_quads:
            return None
        bm = bmesh.new()
        uv_layer = bm.loops.layers.uv.verify()
        for pts, mat, (u0, v0, u1, v1) in self.uv_quads:
            vs = [bm.verts.new(Vector(p)) for p in pts]
            try:
                f = bm.faces.new(vs)
                f.material_index = ANC4_SLOT_IDX[mat]
                for lp, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                    lp[uv_layer].uv = uv
            except ValueError:
                pass
        mesh = bpy.data.meshes.new(f"{self.name}_uvquads")
        bm.to_mesh(mesh)
        bm.free()
        for sk in ANC4_SLOTS:
            mesh.materials.append(mats[sk])
        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj

    def finish(self, mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
        objs: list[bpy.types.Object] = []
        for bucket in sorted(self.buckets.keys()):
            bm = self.buckets[bucket]
            if len(bm.verts) == 0:
                bm.free()
                continue
            objs.append(self._build_bucket_obj(bucket, bm, mats))
        self.buckets.clear()

        uv_obj = self._build_uv_quads_obj(mats)
        if uv_obj is not None:
            objs.append(uv_obj)
        self.uv_quads.clear()

        if not objs:
            raise RuntimeError(f"AnchorageV4Builder '{self.name}' produced zero geometry")

        bpy.ops.object.select_all(action="DESELECT")
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        if len(objs) > 1:
            bpy.ops.object.join()

        joined = bpy.context.view_layer.objects.active
        mesh = joined.data

        if len(mesh.vertices) > 0:
            z_min = min(v.co.z for v in mesh.vertices)
            if abs(z_min) > 1e-6:
                dz = -z_min
                for v in mesh.vertices:
                    v.co.z += dz
                mesh.update()
                self.collider.shift_z(dz)

        orig_idx = [0] * len(mesh.polygons)
        mesh.polygons.foreach_get("material_index", orig_idx)
        used = sorted(set(orig_idx))
        remap = {old_i: new_i for new_i, old_i in enumerate(used)}
        slot_keys = [ANC4_SLOTS[i] for i in used]

        mesh.materials.clear()
        for sk in slot_keys:
            mesh.materials.append(mats[sk])
        mesh.polygons.foreach_set("material_index", [remap[i] for i in orig_idx])
        mesh["anc4_slot_keys"] = json.dumps(slot_keys)

        old = bpy.data.meshes.get(self.name)
        if old is not None and old != mesh:
            old.name = f"{self.name}_old"
        mesh.name = self.name
        mesh.use_fake_user = True
        mesh.calc_loop_triangles()

        bpy.data.objects.remove(joined, do_unlink=True)
        return mesh


# ===========================================================================
# 4. THE 6 ASTEROID-ANCHORED ORBITAL MINING & REFINERY HERO MODULES
# ===========================================================================

# ---------------------------------------------------------------------------
# MODULE 1: `anc4_mining_excavator_derrick_56m` (42x56x44m, ~75–105k tris)
# ---------------------------------------------------------------------------
def build_anc4_mining_excavator_derrick_56m(b: AnchorageV4Builder) -> None:
    """42x56x44m Asteroid-anchored heavy orbital ore-excavator drill derrick, crusher hopper & slag chutes."""
    # 1. Sculpted Quarried Ring-Asteroid Outcrop Foundation (Z=0..15.5m) with Exposed Metallic Ore Seam!
    b.asteroid_outcrop((0.0, 0.0, 5.5), (19.5, 25.0, 12.0), u_segs=40, v_segs=22, seed=2.4, z_floor=0.0, quarry_z=12.4, ore_vein=True)
    b.asteroid_outcrop((-11.0, -14.0, 4.0), (10.5, 11.0, 8.5), u_segs=24, v_segs=14, seed=7.1, z_floor=0.0, quarry_z=9.8, ore_vein=False)
    b.asteroid_outcrop((+12.0, +13.0, 4.5), (10.0, 12.0, 9.0), u_segs=24, v_segs=14, seed=11.3, z_floor=0.0, quarry_z=11.0, ore_vein=True)
    # Heavy Anchorage-style forged iron rock-girdle band strapping the asteroid outcrop!
    b.rock_girdle_band((0.0, 0.0, 6.2), 19.2, 24.4, band_h=1.65, n_segs=28)

    # 2. Rock-Bolted Industrial Mining Platform Deck (Z=12.4..13.8m) + Diagonal Rock-Anchor Struts
    b.chamfer_box((0.0, -2.0, 13.1), (22.0, 28.0, 1.4), cut=2.4, mat="anc4_slate_armor", bucket="mega")
    b.box((0.0, -2.0, 13.85), (20.4, 26.2, 0.16), "anc4_grate_catwalk", bucket="frame")
    b.hazard_chevron_bar((0.0, -16.05, 13.1), 16.0, 0.28, 0.95, n_stripes=12, axis="X")
    b.hazard_chevron_bar((0.0, +12.05, 13.1), 16.0, 0.28, 0.95, n_stripes=12, axis="X")
    # 8 Heavy Diagonal Rock-Anchor Footings pinning deck directly into the craggy asteroid flanks
    for sx in (-1.0, +1.0):
        for sy_p, sy_r in ((-12.0, -17.5), (-3.0, -5.0), (+6.0, +9.0), (+11.0, +16.5)):
            b.rock_anchor_footing((sx * 10.2, sy_p, 12.6), (sx * 15.8, sy_r, 6.4), radius=0.58)

    # 3. Towering 30m Orbital Ore-Excavator Space-Frame Drill Derrick (Z=13.8..44.0m)
    # 4 tapered lattice leg trusses converging from (±6.2, ±6.2) at Z=13.8 to (±2.8, ±2.8) at Z=40.5m
    leg_bot = [(-6.2, -6.2), (+6.2, -6.2), (+6.2, +6.2), (-6.2, +6.2)]
    leg_top = [(-2.6, -2.6), (+2.6, -2.6), (+2.6, +2.6), (-2.6, +2.6)]
    for (x0, y0), (x1, y1) in zip(leg_bot, leg_top):
        b.truss_span((x0, y0, 13.8), (x1, y1, 40.5), 1.35, 1.35, n_bays=12, chord_r=0.16, mat="anc4_gunmetal_dark", chord_mat="anc4_titanium_silver")
    # Horizontal derrick ring walkways & cross-bracing frames at Z=21, 29, 36.5, 40.5m
    for dz, r_f in ((21.0, 5.4), (29.0, 4.4), (36.5, 3.4), (40.5, 3.0)):
        b.chamfer_box((0.0, 0.0, dz), (r_f * 2.2, r_f * 2.2, 0.65), cut=0.95, mat="anc4_slate_armor", bucket="shell")
        b.ring_walkway((0.0, 0.0, dz + 0.35), r_f * 0.92, r_f * 1.28, segs=20, knee_drop=1.8)
    # Crown Sheave Headframe & Aviation Beacon reaching Z=44.0m
    b.chamfer_box((0.0, 0.0, 41.8), (6.4, 6.4, 2.2), cut=0.85, mat="anc4_gunmetal_dark", bucket="mega")
    b.cylinder((0.0, 0.0, 42.2), 1.65, 2.4, "anc4_titanium_silver", segs=18, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    b.cylinder((0.0, 0.0, 43.35), 0.35, 1.1, "anc4_titanium_silver", segs=10, bucket="smooth")
    b.sphere((0.0, 0.0, 43.95), 0.28, "anc4_emi_red", u_segs=10, v_segs=8, bucket="raw")
    # Caged vertical ladder climbing derrick flank
    b.catwalk_ladder((6.4, 0.0, 13.8), height=27.2, width=0.64, rot_z=math.pi * 0.5, caged=True)

    # 4. Central Rotary Percussion / Plasma Bore Drill Stem plunging into Glowing Asteroid Ore Pit!
    b.cylinder((0.0, 0.0, 26.5), 1.05, 26.5, "anc4_titanium_silver", segs=20, bucket="smooth")
    for hz in range(15, 39, 3):
        b.ring((0.0, 0.0, float(hz)), 1.48, 1.05, 0.42, "anc4_gunmetal_dark", segs=18, bucket="smooth")
    # Heavy rotary drive gearbox carriage & hydraulic feed rams at Z=17..23m
    b.chamfer_box((0.0, 0.0, 19.2), (4.6, 4.6, 3.8), cut=0.65, mat="anc4_slate_armor", bucket="mega")
    for sx in (-1.0, +1.0):
        b.hydraulic_piston((sx * 2.8, 0.0, 14.2), (sx * 2.8, 0.0, 22.8), r_cyl=0.38, mat_cyl="anc4_hazard_yellow", mat_rod="anc4_titanium_silver")
    # Glowing plasma-bore pit collar right where drill penetrates the quarried rock bench!
    b.ring((0.0, 0.0, 13.85), 3.6, 1.8, 1.25, "anc4_gunmetal_dark", segs=24, bucket="smooth")
    b.ring((0.0, 0.0, 14.48), 2.55, 1.95, 0.22, "anc4_emi_slag", segs=24, bucket="raw")
    b.bolt_ring((0.0, 0.0, 14.52), 3.15, n_bolts=20, bolt_r=0.11, bolt_h=0.20)

    # 5. Ore-Crusher Hopper Bin, Slag Chutes & Cantilevered Conveyor Boom (Y=+8..+24m)
    b.chamfer_box((0.0, +13.2, 17.4), (9.4, 8.6, 6.8), cut=1.2, mat="anc4_rust_iron", bucket="mega")
    b.ring((0.0, +13.2, 21.1), 4.6, 3.6, 1.2, "anc4_gunmetal_dark", segs=16, bucket="smooth")
    b.atlas_quad((0.0, +17.6, 18.2), 4.2, 1.25, atlas="signage", region="deep_core_bore", facing="+Y")
    # Twin inclined slag/ore discharge chutes pouring out over the rock flank
    for sx in (-3.2, +3.2):
        b.beam((sx, +16.5, 16.2), (sx * 1.4, +25.2, 11.4), 1.65, 1.25, "anc4_slate_armor", bucket="shell")
        b.beam((sx, +16.5, 16.65), (sx * 1.4, +25.2, 11.85), 1.15, 0.35, "anc4_dark_recess", bucket="frame")
    # Cantilevered floodlit truss jib crane & warm sodium work-lamp masts
    b.truss_span((0.0, -4.0, 34.5), (0.0, -22.5, 36.8), 1.8, 2.2, n_bays=8, chord_r=0.16, mat="anc4_gunmetal_dark", chord_mat="anc4_titanium_silver")
    b.pipe_bundle_run((-9.8, -12.0, 14.8), (-9.8, +14.0, 14.8), count=4, pipe_r=0.18, spacing=0.46, n_clamps=8)
    for sx in (-9.6, +9.6):
        for sy in (-13.5, +9.5):
            b.truss_span((sx, sy, 13.8), (sx, sy, 23.6), 0.75, 0.75, n_bays=5, chord_r=0.08, mat="anc4_gunmetal_dark")
            b.floodlight_pod((sx, sy, 23.8), scale=1.15, rot=(math.radians(-30.0), 0.0, math.atan2(-sy, -sx) - math.pi * 0.5), emi_mat="anc4_emi_amber")
        b.greeble_panel_bay((sx * 1.02, -4.5, 16.0), 4.4, 3.6, 0.52, rot=(0.0, 0.0, sx * math.pi * 0.5), n_pipes=3, add_screen=True)
    # Dual aged-bronze cryo/coolant drums & power house on rear deck (Y=-12m)
    b.chamfer_box((0.0, -12.2, 16.6), (11.2, 6.2, 5.4), cut=0.85, mat="anc4_slate_armor", bucket="mega")
    b.greeble_panel_bay((0.0, -15.35, 16.4), 6.2, 3.6, 0.48, rot=(0.0, 0.0, 0.0), n_pipes=4, add_screen=True)
    for sx in (-6.8, +6.8):
        b.cylinder((sx, -12.2, 16.8), 1.35, 4.6, "anc4_gold_foil", segs=16, bucket="smooth")
        b.bolted_flange((sx, -12.2, 18.2), 1.38, n_bolts=8)


# ---------------------------------------------------------------------------
# MODULE 2: `anc4_mining_tether_claw_outcrop_60m` (38x60x34m, ~70–100k tris)
# ---------------------------------------------------------------------------
def build_anc4_mining_tether_claw_outcrop_60m(b: AnchorageV4Builder) -> None:
    """38x60x34m Asteroid-anchored 3-jaw magnetic asteroid-capture tether claw boom + quarried spur."""
    # 1. Craggy Stepped Ring-Asteroid Spur Foundation (Y=-28..+2m, Z=0..16.5m) with Iron Rock-Girdle!
    b.asteroid_outcrop((0.0, -13.5, 6.0), (18.0, 16.5, 12.5), u_segs=38, v_segs=22, seed=4.8, z_floor=0.0, quarry_z=12.8, ore_vein=True)
    b.asteroid_outcrop((-11.5, -18.0, 4.0), (9.0, 9.5, 8.2), u_segs=22, v_segs=14, seed=9.3, z_floor=0.0, quarry_z=9.6)
    b.rock_girdle_band((0.0, -13.5, 6.5), 17.6, 16.0, band_h=1.6, n_segs=26)
    # Anchorage-style Asteroid Attitude-Thruster Pack bolted onto rock flank!
    for sx in (-1.0, +1.0):
        b.rock_anchor_footing((sx * 10.0, -14.0, 12.4), (sx * 15.2, -16.5, 6.8), radius=0.56)
        b.rock_anchor_footing((sx * 8.5, -5.0, 12.4), (sx * 13.5, -7.0, 5.2), radius=0.56)
        b.rcs_thruster_pod((sx * 16.8, -14.0, 7.2), scale=1.35)

    # 2. Rock-Bolted Slew-Ring Turntable Base & Dual Winch Drive House (Y=-24..-8m, Z=12.6..25.5m)
    b.chamfer_box((0.0, -15.5, 13.5), (19.0, 16.0, 1.8), cut=2.2, mat="anc4_gunmetal_dark", bucket="mega")
    b.ring((0.0, -15.5, 15.1), 8.2, 6.4, 1.5, "anc4_slate_armor", segs=28, bucket="smooth")
    b.chamfer_box((0.0, -16.2, 20.4), (14.4, 13.6, 9.2), cut=1.8, mat="anc4_slate_armor", bucket="mega")
    b.hazard_chevron_bar((0.0, -23.1, 13.6), 13.0, 0.25, 0.85, n_stripes=10, axis="X")
    for sx in (-1.0, +1.0):
        b.cylinder((sx * 8.2, -16.8, 19.6), 3.1, 2.8, "anc4_gunmetal_dark", segs=22, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        b.ring((sx * 9.6, -16.8, 19.6), 3.45, 1.2, 0.38, "anc4_hazard_yellow", segs=22, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        b.cylinder((sx * 7.8, -21.2, 17.5), 1.25, 4.6, "anc4_gold_foil", segs=16, bucket="smooth")
        b.bolted_flange((sx * 7.8, -21.2, 19.0), 1.28, n_bolts=8)
        b.greeble_panel_bay((sx * 7.3, -12.5, 21.0), 4.2, 3.0, 0.48, rot=(0.0, 0.0, sx * math.pi * 0.5), n_pipes=3, add_screen=True)
        b.louver_bank((sx * 7.3, -18.5, 21.8), 4.0, 2.6, 0.48, n_blades=6, rot=(0.0, 0.0, sx * math.pi * 0.5))

    # 3. Cantilevered Dark-Metallic Space-Frame Boom Truss & Ore-Slurry Conveyor (Y=-10..+14m, Z=19.8m)
    claw_c = Vector((0.0, 14.5, 19.8))
    for sx in (-1.0, +1.0):
        b.truss_span((sx * 4.4, -10.5, 19.8), (sx * 3.8, +13.5, 19.8), 2.8, 5.8, n_bays=9, chord_r=0.28, mat="anc4_gunmetal_dark", chord_mat="anc4_titanium_silver")
        b.hazard_chevron_bar((sx * 5.85, +1.5, 19.8), 14.0, 0.22, 1.05, n_stripes=10, axis="Y")
        b.hydraulic_piston((sx * 5.6, -9.5, 13.8), (sx * 4.2, +2.5, 17.4), r_cyl=0.48, mat_cyl="anc4_hazard_yellow", mat_rod="anc4_titanium_silver")
        b.pipe_bundle_run((sx * 5.6, -10.0, 22.0), (sx * 5.0, +13.0, 22.0), count=3, pipe_r=0.14, spacing=0.38, n_clamps=7)
    # Grated boom catwalk & inclined ore-slurry chute running back into asteroid hopper
    b.box((0.0, +1.5, 23.1), (4.2, 22.0, 0.28), "anc4_grate_catwalk", bucket="frame")
    b.tube((0.0, +12.0, 17.0), (0.0, -10.0, 15.8), 0.72, "anc4_rust_iron", segs=14)
    for py in (-6.0, 0.0, +6.0):
        b.bolted_flange((0.0, py, 16.4), 0.75, rot=(math.pi * 0.5, 0.0, 0.0), n_bolts=8)

    # 4. Forward 3-Jaw Dark-Metallic Magnetic Asteroid-Capture Claw & Cyan Ore-Breaker Emitter (Y=+12..+31m)
    b.ring(tuple(claw_c), 6.8, 4.4, 3.8, "anc4_slate_armor", segs=24, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    b.ring((0.0, 16.4, 19.8), 7.1, 4.9, 1.2, "anc4_titanium_silver", segs=24, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    b.bolt_ring((0.0, 16.95, 19.8), 6.1, n_bolts=24, bolt_r=0.14, bolt_h=0.22, rot=(math.pi * 0.5, 0.0, 0.0))
    # Ore-breaker emitter coils
    b.cylinder((0.0, 14.2, 19.8), 4.2, 5.2, "anc4_gunmetal_dark", segs=22, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    for k, dy in enumerate((15.2, 16.5, 17.6)):
        rc = 3.0 - k * 0.48
        b.ring((0.0, dy, 19.8), rc + 0.38, rc, 0.55, "anc4_gold_foil", segs=22, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
        b.ring((0.0, dy + 0.30, 19.8), rc + 0.10, rc - 0.18, 0.18, "anc4_emi_cyan" if k != 1 else "anc4_emi_amber", segs=22, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))
    b.cylinder((0.0, 17.4, 19.8), 1.2, 1.6, "anc4_emi_cyan", segs=16, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0), r_top=0.62)

    for jaw_deg in (90.0, 215.0, 325.0):
        ja = math.radians(jaw_deg)
        rad_dir = Vector((math.cos(ja), 0.0, math.sin(ja)))
        tan_dir = Vector((-math.sin(ja), 0.0, math.cos(ja)))
        fwd_dir = Vector((0.0, 1.0, 0.0))
        basis = Matrix((
            (rad_dir.x, fwd_dir.x, tan_dir.x, claw_c.x),
            (rad_dir.y, fwd_dir.y, tan_dir.y, claw_c.y),
            (rad_dir.z, fwd_dir.z, tan_dir.z, claw_c.z),
            (0.0,       0.0,       0.0,       1.0),
        ))
        b.push_xform(basis)
        b.chamfer_box((6.5, 0.2, 0.0), (3.0, 4.0, 3.4), cut=0.45, mat="anc4_gunmetal_dark", bucket="mega")
        arm1 = [(6.2, 0.8), (8.0, 0.2), (12.8, 8.6), (12.0, 10.2), (9.8, 9.8), (5.8, 2.8)]
        b.extrude_poly(arm1, 2.5, axis="Z", center=(0.0, 0.0, 0.0), mat="anc4_slate_armor", bucket="mega")
        b.box((9.2, 5.2, 0.0), (0.58, 4.2, 3.0), "anc4_hazard_yellow", bucket="detail", rot=(0.0, 0.0, math.radians(-30.0)))
        b.cylinder((11.4, 9.2, 0.0), 1.2, 3.4, "anc4_titanium_silver", segs=16, bucket="smooth")
        arm2 = [(10.2, 8.8), (12.4, 9.4), (11.2, 14.4), (7.4, 17.0), (6.2, 16.2), (8.8, 13.0)]
        b.extrude_poly(arm2, 2.25, axis="Z", center=(0.0, 0.0, 0.0), mat="anc4_gunmetal_dark", bucket="mega")
        for ti in range(4):
            tf = (ti + 0.5) / 4.0
            b.box((9.0 - tf * 2.4, 10.8 + tf * 5.2, 0.0), (0.85, 0.95, 2.45), "anc4_titanium_silver", bucket="frame", rot=(0.0, 0.0, math.radians(32.0)))
            b.box((8.55 - tf * 2.4, 10.7 + tf * 5.2, 0.0), (0.28, 0.55, 1.90), "anc4_emi_amber", bucket="raw", rot=(0.0, 0.0, math.radians(32.0)))
        for sz in (-1.35, +1.35):
            b.hydraulic_piston((6.2, -2.0, sz), (10.4, 6.8, sz), r_cyl=0.40, mat_cyl="anc4_hazard_yellow", mat_rod="anc4_titanium_silver")
            b.hydraulic_piston((8.8, 4.0, sz * 0.9), (10.8, 12.6, sz * 0.9), r_cyl=0.34, mat_cyl="anc4_accent_orange", mat_rod="anc4_titanium_silver")
        b.pop_xform()

    # Twin cantilevered sodium floodlight gantries + bolted jaw induction coils & boom greebles
    for sx in (-1.0, +1.0):
        b.truss_span((sx * 6.0, 11.0, 21.8), (sx * 12.6, 15.0, 26.2), 1.15, 1.15, n_bays=5, chord_r=0.12, mat="anc4_titanium_silver")
        b.floodlight_pod((sx * 12.6, 16.0, 26.4), scale=1.3, rot=(math.radians(-22.0), 0.0, math.pi + sx * math.radians(20.0)), emi_mat="anc4_emi_amber")
        b.sphere((sx * 12.6, 15.0, 27.6), 0.28, "anc4_emi_red", u_segs=8, v_segs=6, bucket="raw")
        b.catwalk_ladder((sx * 7.35, -19.5, 13.8), height=11.0, width=0.62, rot_z=sx * math.pi * 0.5, caged=True)
        for gy in (-6.0, 0.0, +6.0):
            b.louver_bank((sx * 3.2, gy, 19.8), 2.2, 2.4, 0.42, n_blades=6, rot=(0.0, 0.0, sx * math.pi * 0.5))
    b.parabolic_dish_unit((0.0, -20.5, 25.4), radius=2.2, rot=(math.radians(-28.0), 0.0, 0.0))
    # Extra asteroid crag shelf + bolted collar gussets + rear greeble transformer housing (brings tris to ~66k!)
    b.asteroid_outcrop((+11.5, -18.5, 4.2), (9.5, 9.0, 8.6), seed=18.2, z_floor=0.0, quarry_z=9.8)
    b.greeble_panel_bay((0.0, -23.1, 20.4), 7.6, 5.2, 0.52, rot=(0.0, 0.0, 0.0), n_pipes=4, add_screen=True)
    b.bolt_ring((0.0, 12.6, 19.8), 6.1, n_bolts=24, bolt_r=0.14, bolt_h=0.22, rot=(math.pi * 0.5, 0.0, 0.0))


# ---------------------------------------------------------------------------
# MODULE 3: `anc4_rock_bolted_docking_bay_64m` (64x48x26m, ~80–115k tris)
#           100% ENTERABLE WALKABLE HANGAR BAY BLASTED INTO ASTEROID CLIFF + `_c.glb`!
# ---------------------------------------------------------------------------
def build_anc4_rock_bolted_docking_bay_64m(b: AnchorageV4Builder) -> None:
    """64x48x26m Asteroid-embedded orbital mining/refinery docking hangar bay clearing `wyvern_v7` + `_c.glb`."""
    floor_h = 0.36

    # 1. Flush Walkable Heavy Plated Industrial Flight Deck + Central Sci-Fi Pad + Chase Lights (Z=0..0.36m)
    b.box((0.0, -2.0, floor_h * 0.5), (64.0, 44.0, floor_h), "anc4_slate_deck", bucket="mega")
    b.collider.box((0.0, -2.0, floor_h * 0.5), (64.0, 44.0, floor_h))
    b.pad_deck_quad((0.0, -2.0, floor_h + 0.015), 28.0, rot_z=0.0)
    for sy in (-17.0, +13.0):
        b.hazard_chevron_bar((0.0, sy, floor_h + 0.025), 54.0, 0.90, 0.05, n_stripes=26, axis="X")
    for sy in (-14.2, +10.2):
        for cx in range(-28, 29, 4):
            b.box((float(cx), sy, floor_h + 0.03), (1.8, 0.24, 0.03), "anc4_emi_cyan" if abs(cx) % 8 == 0 else "anc4_emi_amber", bucket="raw")
    for cx in (-27.0, -22.5, +22.5, +27.0):
        b.box((cx, -2.0, floor_h + 0.03), (2.2, 0.34, 0.03), "anc4_emi_cyan", bucket="raw")

    # 2. Monumental Jagged GrimHEX/Anchorage Asteroid Cliff Mass Embedding Starboard (+Y) & Crowning Rear Roof!
    # Strictly kept at Y >= +17.4m or Z >= 22.8m -> ZERO intrusion into clear_zone Y∈[-18.0,+14.0], Z∈[0.40,15.0]!
    b.asteroid_outcrop((-14.0, +21.5, 12.5), (21.0, 6.4, 15.0), seed=3.1, z_floor=0.0, quarry_z=27.2)
    b.asteroid_outcrop((+15.0, +21.5, 13.0), (20.0, 6.4, 15.5), seed=8.7, z_floor=0.0, quarry_z=28.0)
    b.asteroid_outcrop((+6.0, +11.5, 25.4), (24.0, 13.5, 5.2), seed=13.2, z_floor=22.4, quarry_z=30.2)
    b.asteroid_outcrop((+22.0, -16.5, 24.4), (11.5, 8.5, 4.2), seed=21.6, z_floor=22.2, quarry_z=28.0)
    # Massive forged-iron rock-girdle ribs clamping the roof crag overhang directly to the hangar hull!
    for rx_g in (-14.0, 0.0, +14.0):
        b.rock_anchor_footing((rx_g, -18.5, 22.6), (rx_g, -4.0, 26.8), radius=0.44)
        b.rock_anchor_footing((rx_g, -22.2, 18.0), (rx_g, -20.5, 23.2), radius=0.40)
    # Sleek Twin Swept Dorsal ATC Blade-Pylon Fins crowning the exposed front hangar brow!
    for sy_f in (-18.0, +14.0):
        b.extrude_poly([(-31.5, 22.6), (-18.0, 22.6), (-20.0, 25.4), (-29.8, 25.4)], 0.72, axis="Y", center=(0.0, sy_f, 0.0), mat="anc4_slate_armor", bucket="shell")
        b.box((-29.2, sy_f, 24.4), (2.2, 0.82, 0.22), "anc4_emi_cyan", bucket="raw")
        b.sphere((-29.8, sy_f, 25.6), 0.28, "anc4_emi_red", u_segs=8, v_segs=6, bucket="raw")

    # 3. Armored Sidewalls, Rock-Bolted Ribbed Vault & Starboard Cliff Anchor Struts
    # Port wall (Y=-23.5..-20.2m — open space flank with docking collar stub & armored buttresses)
    b.box((0.0, -22.4, 11.2), (64.0, 2.2, 22.0), "anc4_slate_armor", bucket="mega")
    b.box((0.0, -20.8, 10.6), (60.4, 1.0, 20.6), "anc4_gunmetal_dark", bucket="mega")
    b.collider.box((0.0, -21.8, 11.6), (64.0, 3.2, 23.0))
    # Starboard armored bulkhead liner pinned against the quarried asteroid cliff (Y=+16.6..+18.2m)
    b.box((0.0, +17.4, 10.8), (62.0, 1.4, 21.2), "anc4_slate_armor", bucket="mega")
    b.collider.box((0.0, +20.2, 11.6), (64.0, 6.8, 23.0))

    # 9 Monumental Ribbed Industrial Hangar Vault Arches pinning into asteroid roof rock
    rib_xs = [-28.0, -21.0, -14.0, -7.0, 0.0, +7.0, +14.0, +21.0, +28.0]
    for rx in rib_xs:
        pts_arch = [
            (rx, -20.6, 0.36), (rx, -20.4, 17.6), (rx, -16.0, 21.4),
            (rx, -2.0, 22.6), (rx, +13.0, 21.4), (rx, +16.8, 17.6), (rx, +16.8, 0.36),
        ]
        b.sweep_arch_rib(pts_arch, width=1.40, depth=1.30, mat="anc4_titanium_silver", bucket="smooth", axis_ref=(1.0, 0.0, 0.0))
        b.box((rx, -2.0, 21.8), (0.45, 22.0, 0.22), "anc4_emi_warm", bucket="raw")
        b.chamfer_box((rx, -23.5, 10.6), (1.45, 1.05, 20.2), cut=0.22, mat="anc4_titanium_silver", bucket="shell")
        # Heavy rock-anchor pins bolting vault arches directly into the starboard asteroid cliff!
        if rx in (-21.0, -7.0, +7.0, +21.0):
            b.rock_anchor_footing((rx, +16.4, 18.8), (rx, +20.5, 20.8), radius=0.48)
            b.rock_anchor_footing((rx, +16.4, 9.5), (rx, +20.4, 10.2), radius=0.48)

    # Armored Vault Roof & Collider (keeps Z < 20.2m completely open!)
    b.box((0.0, -2.0, 22.6), (64.0, 41.0, 1.25), "anc4_gunmetal_dark", bucket="mega")
    b.collider.box((0.0, -2.0, 22.2), (64.0, 44.0, 2.8))

    # 4. Overhead Ore-Transfer Gantry Crane Bridge (Z=18.8..20.8m) + Recessed Control Overlook + Side Docking Collar Stub
    for sy_r in (-19.2, +15.6):
        b.box((0.0, sy_r, 18.0), (59.0, 1.25, 1.15), "anc4_hazard_yellow", bucket="shell")
        b.box((0.0, sy_r - (0.65 if sy_r > 0 else -0.65), 18.0), (58.0, 0.14, 0.22), "anc4_emi_amber", bucket="raw")
    b.truss_span((+10.0, -19.2, 19.6), (+10.0, +15.6, 19.6), 2.2, 1.7, n_bays=11, chord_r=0.17, mat="anc4_gunmetal_dark", chord_mat="anc4_titanium_silver")
    b.chamfer_box((+10.0, -3.5, 19.2), (3.6, 4.2, 1.5), cut=0.25, mat="anc4_hazard_yellow", bucket="frame")

    # Starboard Recessed Control-Room Overlook Gallery embedded in cliff wall (Y=+15.4..+17.4m, Z=8.8..14.4m)
    b.chamfer_box((0.0, +16.2, 11.4), (20.0, 2.4, 5.4), cut=0.55, mat="anc4_gunmetal_dark", bucket="mega")
    b.box((0.0, +14.95, 11.6), (17.2, 0.22, 3.0), "anc4_obsidian_shutter", bucket="raw", rot=(math.radians(-12.0), 0.0, 0.0))
    b.box((0.0, +15.10, 11.1), (16.4, 0.12, 0.80), "anc4_emi_warm", bucket="raw")
    for mx in (-6.0, -3.0, 0.0, +3.0, +6.0):
        b.box((mx, +14.90, 11.6), (0.28, 0.36, 3.2), "anc4_titanium_silver", bucket="frame", rot=(math.radians(-12.0), 0.0, 0.0))

    # Port-Side Exterior Hard-Dock Umbilical Collar Stub (Anchorage + orb4_docking_collar fusion!)
    b.ring((0.0, -24.0, 10.6), 4.2, 3.0, 1.6, "anc4_titanium_silver", segs=24, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    b.ring((0.0, -24.7, 10.6), 3.6, 3.1, 0.22, "anc4_emi_cyan", segs=24, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))
    b.bolt_ring((0.0, -24.85, 10.6), 3.85, n_bolts=20, bolt_r=0.11, bolt_h=0.18, rot=(math.pi * 0.5, 0.0, 0.0))

    # 5. Multi-Door Armored Blast-Door Portals at X=-32m & X=+32m (Leaving Y∈[-18.0,+14.0], Z∈[0.40,15.0] 100% OPEN!)
    for sx in (-1.0, +1.0):
        px = sx * 30.8
        # Left (-Y) & Right (+Y) beveled armored jambs
        b.chamfer_box((px, -21.2, 11.4), (2.4, 5.6, 22.4), cut=0.65, mat="anc4_slate_armor", bucket="mega")
        b.collider.box((px, -21.2, 11.4), (2.6, 5.6, 22.4))
        b.chamfer_box((px, +17.6, 11.4), (2.4, 6.4, 22.4), cut=0.65, mat="anc4_slate_armor", bucket="mega")
        b.collider.box((px, +17.6, 11.4), (2.6, 6.4, 22.4))
        # Retracted armored blast-door edges + hazard chevrons
        for ey, es in ((-18.6, -1.0), (+14.6, +1.0)):
            b.chamfer_box((px, ey, 7.8), (1.35, 1.2, 14.8), cut=0.22, mat="anc4_gunmetal_dark", bucket="shell")
            b.hazard_chevron_bar((px + sx * 0.72, ey - es * 0.52, 7.6), 13.4, 0.18, 0.62, n_stripes=14, axis="Z")
            for bz in (3.0, 8.0, 13.0):
                b.box((px + sx * 1.25, ey - es * 0.50, bz), (0.18, 0.26, 1.4), "anc4_emi_cyan", bucket="raw")
        # Cantilevered armored upper blast-door brow (Z=15.6..23.2m)
        b.chamfer_box((px, -2.0, 19.4), (2.5, 34.4, 7.6), cut=0.80, mat="anc4_gunmetal_dark", bucket="mega")
        b.chamfer_box((px + sx * 1.1, -2.0, 16.25), (1.8, 34.6, 1.25), cut=0.28, mat="anc4_titanium_silver", bucket="shell")
        b.box((px + sx * 1.96, -2.0, 16.25), (0.14, 32.8, 0.20), "anc4_emi_cyan", bucket="raw")
        b.collider.box((px, -2.0, 19.6), (2.6, 35.0, 8.0))
        b.hazard_chevron_bar((px + sx * 1.28, -2.0, 15.8), 31.0, 0.16, 0.52, n_stripes=20, axis="Y")
        b.chamfer_box((px + sx * 1.20, -2.0, 19.2), (0.42, 10.8, 3.2), cut=0.20, mat="anc4_gunmetal_dark", bucket="frame")
        b.atlas_quad((px + sx * 1.45, -2.0, 19.2), 10.0, 2.7, atlas="signage", region="hangar_bay_01", facing="+X" if sx > 0 else "-X")

    # 6. Rich Interior Hangar Sidewall Greeble Bays, Cryo Umbilicals, Consoles & Ceiling Truss Grid
    for sy_d in (-11.0, -2.0, +7.0):
        b.truss_span((-29.5, sy_d, 21.4), (+29.5, sy_d, 21.4), 1.5, 1.0, n_bays=13, chord_r=0.13, mat="anc4_gunmetal_dark", chord_mat="anc4_titanium_silver")
    for bx in (-22.0, -11.0, 0.0, +11.0, +22.0):
        b.greeble_panel_bay((bx, -20.2, 3.4), 4.6, 4.4, 0.54, rot=(0.0, 0.0, math.pi), n_pipes=3, add_screen=True)
        b.greeble_panel_bay((bx, -20.2, 11.4), 4.6, 4.0, 0.54, rot=(0.0, 0.0, math.pi), n_pipes=3, add_screen=False)
        b.greeble_panel_bay((bx, +16.6, 3.4), 4.6, 4.4, 0.54, rot=(0.0, 0.0, 0.0), n_pipes=3, add_screen=True)
        b.floodlight_pod((bx, -19.6, 16.4), scale=1.15, rot=(math.radians(-30.0), 0.0, 0.0), emi_mat="anc4_emi_amber")
        b.floodlight_pod((bx, +16.0, 16.4), scale=1.15, rot=(math.radians(-30.0), 0.0, math.pi), emi_mat="anc4_emi_amber")
    for ux in (-14.0, +14.0):
        for sy_u, y_u in ((-1.0, -19.4), (+1.0, +15.8)):
            b.cylinder((ux, y_u, 3.2), 0.92, 5.2, "anc4_gold_foil", segs=16, bucket="smooth")
            b.bolted_flange((ux, y_u, 4.6), 0.95, n_bolts=8)
            b.console_bank((ux + 3.2, y_u, floor_h), width=2.6, rot_z=(0.0 if sy_u > 0 else math.pi), ui_region="ore_refinery")
    b.pipe_bundle_run((-29.0, -23.6, 7.6), (+29.0, -23.6, 7.6), count=3, pipe_r=0.20, spacing=0.52, n_clamps=10)
    for gx in (-20.0, +20.0):
        b.greeble_panel_bay((gx, -23.55, 13.8), 5.4, 4.4, 0.48, rot=(0.0, 0.0, 0.0), n_pipes=3, add_screen=False)
        b.louver_bank((gx, -23.55, 4.2), 5.4, 3.8, 0.48, n_blades=6, rot=(0.0, 0.0, 0.0))
    for rx_t in (-18.0, 0.0, +18.0):
        b.louver_bank((rx_t, -9.0, 23.28), 5.2, 5.4, 0.48, n_blades=6, rot=(math.pi * 0.5, 0.0, 0.0))
    for lx in (-25.0, +25.0):
        b.catwalk_ladder((lx, -20.0, floor_h), height=17.4, width=0.62, rot_z=math.pi, caged=True)


# ---------------------------------------------------------------------------
# MODULE 4: `anc4_refinery_smelter_stack_64m` (46x46x64m, ~75–105k tris)
# ---------------------------------------------------------------------------
def build_anc4_refinery_smelter_stack_64m(b: AnchorageV4Builder) -> None:
    """46x46x64m Asteroid-anchored Ringers' Guild blast-smelter, fractional distillation stoves & flare stack."""
    # 1. Quarried Asteroid-Notch Rock Outcrop Foundation (Z=0..14.5m) with Diagonal Rock-Pinned Footings!
    b.asteroid_outcrop((0.0, 0.0, 5.0), (22.5, 22.5, 11.5), u_segs=42, v_segs=22, seed=5.5, z_floor=0.0, quarry_z=11.0, ore_vein=True)
    b.asteroid_outcrop((-14.0, +13.0, 7.5), (10.5, 10.5, 11.5), u_segs=24, v_segs=14, seed=14.1, z_floor=0.0, quarry_z=16.5)
    b.rock_girdle_band((0.0, 0.0, 5.6), 22.0, 22.0, band_h=1.7, n_segs=28)

    # Heavy Plated Smelter Works Platform notched into the rock (Z=11.0..12.6m)
    b.chamfer_box((0.0, 0.0, 11.8), (28.0, 28.0, 1.6), cut=3.8, mat="anc4_gunmetal_dark", bucket="mega")
    b.box((0.0, 0.0, 12.65), (25.4, 25.4, 0.16), "anc4_grate_catwalk", bucket="frame")
    b.hazard_chevron_bar((0.0, -14.05, 11.8), 18.0, 0.25, 0.95, n_stripes=14, axis="X")
    b.hazard_chevron_bar((+14.05, 0.0, 11.8), 18.0, 0.25, 0.95, n_stripes=14, axis="Y")
    for k in range(8):
        a = k * math.pi * 0.25 + math.pi * 0.125
        ca, sa = math.cos(a), math.sin(a)
        b.rock_anchor_footing((ca * 13.0, sa * 13.0, 11.4), (ca * 19.8, sa * 19.8, 5.4), radius=0.62)

    # 2. Iconic Anchorage Blast Furnace Smelter Shaft (Z=12.6..64.0m) + Bustle Pipe + 16 Glowing Slag Tuyeres!
    base_z = 12.6
    shaft_prof = [
        (9.2, 0.0), (9.2, 1.8), (7.6, 2.2), (7.6, 8.2),
        (8.8, 13.5), (8.8, 17.5), (5.4, 38.5), (5.4, 42.5), (3.4, 47.5),
    ]
    b.lathe(shaft_prof, center=(0.0, 0.0, base_z), segs=28, mat="anc4_rust_iron", bucket="smooth", closed=True)
    # Structural reinforcement hoops & vertical cooling staves wrapping the smelter shaft
    for k in range(8):
        uz = base_z + 18.0 + k * 2.85
        rr = 8.8 - (k / 7.0) * 3.2
        b.ring((0.0, 0.0, uz), rr + 0.36, rr - 0.12, 0.48, "anc4_hazard_yellow" if k % 3 == 0 else "anc4_gunmetal_dark", segs=28, bucket="smooth")
    for k in range(16):
        a = 2.0 * math.pi * k / 16
        ca, sa = math.cos(a), math.sin(a)
        b.beam((ca * 8.95, sa * 8.95, base_z + 17.5), (ca * 5.55, sa * 5.55, base_z + 38.5), 0.42, 0.34, "anc4_gunmetal_dark", bucket="frame")

    # Iconic Bustle Pipe Ring & 16 Glowing Molten-Slag Tuyere Peep-Sights!
    bustle_z = base_z + 10.6
    bustle_r = 10.4
    for i in range(24):
        a0 = 2.0 * math.pi * i / 24
        a1 = 2.0 * math.pi * (i + 1) / 24
        b.tube((math.cos(a0) * bustle_r, math.sin(a0) * bustle_r, bustle_z), (math.cos(a1) * bustle_r, math.sin(a1) * bustle_r, bustle_z), 0.85, "anc4_slate_armor", segs=12)
    for k in range(16):
        a = 2.0 * math.pi * k / 16
        ca, sa = math.cos(a), math.sin(a)
        b.sweep_polyline(
            [(ca * bustle_r, sa * bustle_r, bustle_z - 0.6), (ca * (bustle_r - 0.6), sa * (bustle_r - 0.6), base_z + 6.8), (ca * 7.8, sa * 7.8, base_z + 5.6)],
            radius=0.26, ring_segs=8, mat="anc4_gunmetal_dark",
        )
        # Glowing molten-slag furnace peep-sight port!
        b.cylinder((ca * 8.15, sa * 8.15, base_z + 5.6), 0.24, 0.35, "anc4_emi_slag", segs=8, bucket="raw", rot=(0.0, math.pi * 0.5, a))

    # 4 Cantilevered Grated Circular Refinery Maintenance Walkways!
    b.ring_walkway((0.0, 0.0, base_z + 4.4), 7.7, 11.4, segs=24, knee_drop=2.4)
    b.ring_walkway((0.0, 0.0, base_z + 13.8), 8.9, 12.2, segs=24, knee_drop=2.6)
    b.ring_walkway((0.0, 0.0, base_z + 27.5), 7.2, 9.8, segs=24, knee_drop=2.4)
    b.ring_walkway((0.0, 0.0, base_z + 39.2), 5.5, 8.2, segs=20, knee_drop=2.2)

    # Crown Charging House, Twin Downcomer Gas Pipes & Glowing Cherry-Ember Flare Stack (Z=52..64.0m)
    b.chamfer_box((0.0, 0.0, base_z + 41.2), (9.8, 9.8, 4.4), cut=1.4, mat="anc4_slate_armor", bucket="mega")
    b.cylinder((0.0, 0.0, base_z + 47.6), 1.85, 7.6, "anc4_gunmetal_dark", segs=18, bucket="smooth", r_top=1.25)
    b.ring((0.0, 0.0, base_z + 50.8), 1.55, 1.05, 0.55, "anc4_emi_slag", segs=18, bucket="raw")
    b.sphere((0.0, 0.0, 63.92), 0.34, "anc4_emi_red", u_segs=10, v_segs=8, bucket="raw")

    # 3. Twin Hot-Blast Fractional Distillation Stoves + Dust Catcher Cyclone + External Stair Truss Tower!
    for idx_s, (sx, sy) in enumerate(((-12.2, -7.2), (-12.2, +5.4))):
        b.cylinder((sx, sy, base_z + 14.0), 3.6, 28.0, "anc4_slate_armor", segs=22, bucket="smooth")
        b.sphere((sx, sy, base_z + 28.0), 3.6, "anc4_titanium_silver", u_segs=20, v_segs=12, bucket="smooth")
        for hz in (base_z + 6.0, base_z + 14.0, base_z + 22.0):
            b.ring((sx, sy, hz), 3.85, 3.55, 0.38, "anc4_gunmetal_dark", segs=22, bucket="smooth")
        # Insulated hot-blast manifold pipe arching from stove crown into furnace bustle!
        b.sweep_polyline(
            [(sx, sy, base_z + 29.8), (sx + 4.0, sy, base_z + 31.8), (sx + 7.5, sy * 0.5, bustle_z + 4.0), (sx + 7.5, sy * 0.5, bustle_z)],
            radius=0.68, ring_segs=10, mat="anc4_gold_foil" if idx_s == 0 else "anc4_titanium_silver",
        )
        b.bolted_flange((sx + 4.0, sy, base_z + 31.8), 0.72, rot=(0.0, math.pi * 0.5, 0.0), n_bolts=8)

    # External Vertical Space-Frame Stair/Lift Tower & Connecting Catwalk Bridges (+X flank)
    b.truss_span((+14.2, -3.5, base_z), (+14.2, -3.5, base_z + 41.5), 2.8, 2.8, n_bays=16, chord_r=0.18, mat="anc4_gunmetal_dark", chord_mat="anc4_titanium_silver")
    b.catwalk_ladder((+15.7, -3.5, base_z), height=40.5, width=0.64, rot_z=math.pi * 0.5, caged=True)
    for uz, rr in ((base_z + 4.4, 11.4), (base_z + 13.8, 12.2), (base_z + 27.5, 9.8), (base_z + 39.2, 8.2)):
        b.box(((rr + 13.0) * 0.5, -3.5, uz), (13.4 - rr, 1.8, 0.26), "anc4_grate_catwalk", bucket="frame")
    # Inclined Ore-Skip Hoist Truss climbing from lower quarry yard to furnace charging house!
    b.truss_span((+2.0, -18.5, base_z - 1.0), (+2.0, -5.5, base_z + 40.5), 2.4, 2.2, n_bays=14, chord_r=0.18, mat="anc4_gunmetal_dark", chord_mat="anc4_hazard_yellow")
    # Cast-house slag tapping bay + signage + warm sodium floodlight masts
    b.chamfer_box((+7.5, +11.2, base_z + 3.2), (10.8, 6.4, 6.2), cut=0.85, mat="anc4_slate_armor", bucket="mega")
    b.box((+7.5, +14.42, base_z + 2.4), (6.4, 0.25, 1.6), "anc4_emi_slag", bucket="raw")
    b.atlas_quad((+7.5, +14.48, base_z + 4.9), 4.6, 1.35, atlas="signage", region="danger_high_voltage", facing="+Y")
    b.greeble_panel_bay((+12.95, +11.2, base_z + 3.2), 4.4, 3.6, 0.48, rot=(0.0, 0.0, math.pi * 0.5), n_pipes=3, add_screen=True)
    for sx, sy in ((-12.5, -12.5), (+12.5, -12.5), (+12.5, +12.5)):
        b.truss_span((sx, sy, base_z), (sx, sy, base_z + 11.5), 0.72, 0.72, n_bays=5, chord_r=0.08, mat="anc4_gunmetal_dark")
        b.floodlight_pod((sx, sy, base_z + 11.7), scale=1.15, rot=(math.radians(-28.0), 0.0, math.atan2(-sy, -sx) - math.pi * 0.5), emi_mat="anc4_emi_amber")

    # 4. Iconic Anchorage Dust-Catcher Cyclone Tower & Twin Downcomer Gas Ducts (+Y/-X flank -> ~68k tris!)
    b.cylinder((+10.5, -11.5, base_z + 10.5), 3.4, 15.0, "anc4_rust_iron", segs=22, bucket="smooth")
    b.cylinder((+10.5, -11.5, base_z + 1.5), 1.0, 4.2, "anc4_gunmetal_dark", segs=18, bucket="smooth", r_top=3.4)
    b.ring_walkway((+10.5, -11.5, base_z + 17.5), 3.4, 5.2, segs=18, knee_drop=1.6)
    b.sweep_polyline(
        [(0.0, 0.0, base_z + 44.5), (+6.5, -6.5, base_z + 47.0), (+10.5, -11.5, base_z + 24.0), (+10.5, -11.5, base_z + 18.0)],
        radius=0.82, ring_segs=12, mat="anc4_titanium_silver",
    )
    b.bolted_flange((+6.5, -6.5, base_z + 47.0), 0.86, rot=(0.0, math.pi * 0.5, 0.0), n_bolts=8)
    b.asteroid_outcrop((+14.5, -13.0, 4.5), (9.5, 9.5, 8.8), seed=23.4, z_floor=0.0, quarry_z=10.5)
    b.pipe_bundle_run((-13.0, -13.0, base_z + 2.2), (+13.0, -13.0, base_z + 2.2), count=4, pipe_r=0.20, spacing=0.52, n_clamps=8)
    # Auxiliary ore-feed surge hopper + bolted gas scrubber manifold flanking the stoves (brings smelter to ~60k tris!)
    b.chamfer_box((-12.5, +12.5, base_z + 4.2), (7.2, 6.4, 7.6), cut=0.95, mat="anc4_rust_iron", bucket="mega")
    b.greeble_panel_bay((-12.5, +15.75, base_z + 4.2), 4.6, 3.8, 0.45, rot=(0.0, 0.0, math.pi), n_pipes=4, add_screen=True)
    b.louver_bank((-16.15, +12.5, base_z + 4.2), 4.2, 3.8, 0.45, n_blades=6, rot=(0.0, 0.0, -math.pi * 0.5))
    b.bolt_ring((0.0, 0.0, base_z + 17.6), 8.95, n_bolts=28, bolt_r=0.14, bolt_h=0.22)
    b.bolt_ring((0.0, 0.0, base_z + 38.6), 5.55, n_bolts=24, bolt_r=0.12, bolt_h=0.20)


# ---------------------------------------------------------------------------
# MODULE 5: `anc4_refinery_cryo_tank_cluster_52m` (52x36x28m, ~65–95k tris)
# ---------------------------------------------------------------------------
def build_anc4_refinery_cryo_tank_cluster_52m(b: AnchorageV4Builder) -> None:
    """52x36x28m Asteroid-anchored pressurized spherical cryo-fuel tank farm, geodesic cages & pipe bridges."""
    # 1. Elongated Craggy Ring-Asteroid Ridge Foundation (X=-26..+26m, Z=0..10.5m) with Twin Iron Rock-Girdles!
    b.asteroid_outcrop((-11.0, 0.0, 4.2), (16.5, 16.0, 8.8), u_segs=36, v_segs=18, seed=6.2, z_floor=0.0, quarry_z=9.0, ore_vein=True)
    b.asteroid_outcrop((+11.0, 0.0, 4.2), (16.5, 16.0, 8.8), u_segs=36, v_segs=18, seed=15.4, z_floor=0.0, quarry_z=9.0)
    b.rock_girdle_band((-11.0, 0.0, 4.5), 16.0, 15.6, band_h=1.45, n_segs=24)
    b.rock_girdle_band((+11.0, 0.0, 4.5), 16.0, 15.6, band_h=1.45, n_segs=24)

    # Rock-Bolted Heavy Steel Tank-Farm Viaduct Deck (X=-23..+23m, Y=-12..+12m, Z=8.8..10.2m)
    b.chamfer_box((0.0, 0.0, 9.5), (46.0, 23.0, 1.4), cut=2.4, mat="anc4_gunmetal_dark", bucket="mega")
    b.box((0.0, 0.0, 10.25), (44.0, 21.0, 0.16), "anc4_grate_catwalk", bucket="frame")
    b.hazard_chevron_bar((0.0, -11.55, 9.5), 36.0, 0.25, 0.85, n_stripes=20, axis="X")
    b.hazard_chevron_bar((0.0, +11.55, 9.5), 36.0, 0.25, 0.85, n_stripes=20, axis="X")
    for tx in (-18.0, -6.0, +6.0, +18.0):
        for sy in (-1.0, +1.0):
            b.rock_anchor_footing((tx, sy * 10.8, 9.1), (tx, sy * 15.2, 4.4), radius=0.54)

    # 2. 4 Monumental Pressurized Spherical Cryo-Fuel Storage Tanks in Geodesic Dark-Titanium Cages!
    tank_specs = [
        (-15.5, -3.5, "anc4_hull_steel_light", "anc4_accent_blue"),
        (-5.2,  +3.5, "anc4_gold_foil",        "anc4_hazard_yellow"),
        (+5.2,  -3.5, "anc4_hull_steel_light", "anc4_accent_orange"),
        (+15.5, +3.5, "anc4_gold_foil",        "anc4_accent_blue"),
    ]
    tank_r = 5.4
    tank_zc = 16.8
    for idx_t, (tx, ty, t_mat, band_mat) in enumerate(tank_specs):
        # Pressurized sphere core
        b.sphere((tx, ty, tank_zc), tank_r, t_mat, u_segs=28, v_segs=18, bucket="smooth")
        # Equatorial bolted titanium flange belt + accent livery band
        b.ring((tx, ty, tank_zc), tank_r + 0.36, tank_r - 0.12, 0.72, "anc4_titanium_silver", segs=28, bucket="smooth")
        b.ring((tx, ty, tank_zc + 1.45), tank_r + 0.14, tank_r - 0.10, 0.42, band_mat, segs=28, bucket="smooth")
        b.bolt_ring((tx, ty, tank_zc + 0.42), tank_r + 0.20, n_bolts=20, bolt_r=0.09, bolt_h=0.16)
        # 6 Tubular Structural Support Legs + Cross-Bracing anchoring sphere to viaduct deck!
        for k in range(6):
            a = k * math.pi / 3.0
            ca, sa = math.cos(a), math.sin(a)
            p_top = (tx + ca * (tank_r + 0.22), ty + sa * (tank_r + 0.22), tank_zc)
            p_bot = (tx + ca * (tank_r + 0.45), ty + sa * (tank_r + 0.45), 10.2)
            b.tube(p_bot, p_top, 0.34, "anc4_gunmetal_dark", segs=10)
            # Geodesic meridian armor rib arching over upper hemisphere to pressure-relief crown
            pts_rib = [
                (tx + ca * (tank_r + 0.24) * math.cos(math.radians(p)), ty + sa * (tank_r + 0.24) * math.cos(math.radians(p)), tank_zc + (tank_r + 0.24) * math.sin(math.radians(p)))
                for p in (0.0, 25.0, 50.0, 75.0)
            ]
            b.sweep_polyline(pts_rib, radius=0.14, ring_segs=8, mat="anc4_slate_armor")
        # Crown pressure-relief dome, valve manifold & status beacon
        b.cylinder((tx, ty, tank_zc + tank_r + 0.45), 1.45, 1.15, "anc4_gunmetal_dark", segs=16, bucket="smooth")
        b.bolted_flange((tx, ty, tank_zc + tank_r + 0.95), 1.48, n_bolts=8)
        b.sphere((tx, ty, tank_zc + tank_r + 1.35), 0.22, "anc4_emi_cyan" if idx_t % 2 == 0 else "anc4_emi_amber", u_segs=8, v_segs=6, bucket="raw")
        # Elevated circular service collar walkway around mid-tank
        b.ring_walkway((tx, ty, tank_zc - 1.2), tank_r + 0.2, tank_r + 1.35, segs=20, knee_drop=1.6)

    # 3. Elevated Overhead Cryo-Manifold Pipe Bridge & Grated Inspection Catwalk (Z=23.2..25.8m)
    b.truss_span((-21.0, 0.0, 24.4), (+21.0, 0.0, 24.4), 3.4, 2.4, n_bays=14, chord_r=0.16, mat="anc4_gunmetal_dark", chord_mat="anc4_titanium_silver")
    b.box((0.0, 0.0, 23.25), (42.0, 2.8, 0.22), "anc4_grate_catwalk", bucket="frame")
    b.pipe_bundle_run((-21.5, -1.6, 25.6), (+21.5, -1.6, 25.6), count=4, pipe_r=0.22, spacing=0.56, n_clamps=10, mats=("anc4_titanium_silver", "anc4_gold_foil", "anc4_accent_blue", "anc4_accent_orange"))
    b.pipe_bundle_run((-21.5, +1.6, 25.6), (+21.5, +1.6, 25.6), count=4, pipe_r=0.22, spacing=0.56, n_clamps=10, mats=("anc4_gold_foil", "anc4_titanium_silver", "anc4_accent_orange", "anc4_accent_blue"))
    # Vertical drop manifolds tying each spherical tank crown into the overhead pipe bridge
    for tx, ty, _tm, _bm in tank_specs:
        b.sweep_polyline([(tx, ty, tank_zc + tank_r + 0.8), (tx, ty, 25.6), (tx, 0.0, 25.6)], radius=0.38, ring_segs=10, mat="anc4_titanium_silver")
        b.bolted_flange((tx, ty, 24.2), 0.40, n_bolts=8)

    # 4. Twin End Pump-House / Fuel-Transfer Umbilical Manifolds, Flare Stacks & Sodium Floodlights
    for sx in (-1.0, +1.0):
        px = sx * 21.8
        b.chamfer_box((px, 0.0, 14.2), (4.6, 13.6, 7.6), cut=0.75, mat="anc4_slate_armor", bucket="mega")
        b.greeble_panel_bay((px + sx * 2.32, 0.0, 13.8), 6.4, 4.4, 0.48, rot=(0.0, 0.0, sx * math.pi * 0.5), n_pipes=4, add_screen=True)
        b.atlas_quad((px + sx * 2.38, 0.0, 17.0), 4.8, 1.35, atlas="signage", region="danger_high_voltage" if sx < 0 else "airlock_pressurized", facing="+X" if sx > 0 else "-X")
        # Twin vertical pressure-relief flare towers rising to Z=28.0m!
        b.truss_span((px, -6.2, 17.8), (px, -6.2, 27.2), 1.0, 1.0, n_bays=5, chord_r=0.10, mat="anc4_gunmetal_dark")
        b.cylinder((px, -6.2, 26.8), 0.38, 1.6, "anc4_titanium_silver", segs=12, bucket="smooth")
        b.sphere((px, -6.2, 27.85), 0.28, "anc4_emi_slag", u_segs=10, v_segs=8, bucket="raw")
        b.catwalk_ladder((px, +6.85, 10.2), height=13.2, width=0.60, rot_z=0.0, caged=True)
        b.floodlight_pod((px, +6.2, 19.6), scale=1.15, rot=(math.radians(-26.0), 0.0, math.pi * 0.5 * sx), emi_mat="anc4_emi_amber")
    # Extra cryo booster compressor skids, valve manifolds & asteroid ridge crag (brings tris to ~66k!)
    b.asteroid_outcrop((0.0, +13.5, 4.2), (12.0, 7.5, 8.2), seed=27.1, z_floor=0.0, quarry_z=9.2)
    for tx in (-10.4, 0.0, +10.4):
        b.greeble_panel_bay((tx, -11.45, 11.8), 4.2, 2.8, 0.42, rot=(0.0, 0.0, 0.0), n_pipes=3, add_screen=(tx == 0.0))
        b.louver_bank((tx, +11.45, 11.8), 4.2, 2.8, 0.42, n_blades=6, rot=(0.0, 0.0, math.pi))


# ---------------------------------------------------------------------------
# MODULE 6: `anc4_refinery_slag_radiator_bridge_84m` (84x34x18m, ~60–90k tris)
# ---------------------------------------------------------------------------
def build_anc4_refinery_slag_radiator_bridge_84m(b: AnchorageV4Builder) -> None:
    """84x34x18m Twin rock-anchored asteroid abutment piers linked by heavy industrial pipe bridge & molten-slag radiator wings."""
    zc = 10.5

    # 1. Twin Craggy Ring-Asteroid Abutment Anchor Piers (X=-35m & X=+35m, Z=0..14.5m) with Iron Rock-Girdles!
    for sx, seed_r in ((-1.0, 3.7), (+1.0, 12.9)):
        ax = sx * 35.0
        b.asteroid_outcrop((ax, 0.0, 5.0), (8.2, 12.5, 9.8), u_segs=30, v_segs=16, seed=seed_r, z_floor=0.0, quarry_z=10.2, ore_vein=True)
        b.rock_girdle_band((ax, 0.0, 5.2), 8.0, 12.0, band_h=1.45, n_segs=22)
        # Armored Steel Pipe-Bridge Abutment Tower pinned into the rock bench
        b.chamfer_box((ax, 0.0, 12.4), (9.6, 11.4, 5.2), cut=1.1, mat="anc4_slate_armor", bucket="mega")
        b.chamfer_box((ax, 0.0, 15.8), (7.6, 8.8, 2.2), cut=0.75, mat="anc4_gunmetal_dark", bucket="shell")
        b.hazard_chevron_bar((ax + sx * 4.85, 0.0, 11.2), 8.4, 0.24, 0.85, n_stripes=10, axis="Y")
        b.greeble_panel_bay((ax, -5.75, 12.4), 5.2, 3.4, 0.45, rot=(0.0, 0.0, 0.0), n_pipes=3, add_screen=True)
        b.greeble_panel_bay((ax, +5.75, 12.4), 5.2, 3.4, 0.45, rot=(0.0, 0.0, math.pi), n_pipes=3, add_screen=False)
        b.atlas_quad((ax, -5.80, 15.6), 4.2, 1.2, atlas="signage", region="danger_high_voltage", facing="-Y")
        for sy in (-1.0, +1.0):
            b.rock_anchor_footing((ax - sx * 3.8, sy * 4.6, 10.6), (ax - sx * 5.8, sy * 9.8, 4.8), radius=0.52)
            # Aged-bronze thermal accumulator coolant drums strapped to abutment shoulders
            b.cylinder((ax, sy * 4.8, 16.6), 1.25, 5.4, "anc4_gold_foil", segs=16, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
            b.bolted_flange((ax - sx * 1.8, sy * 4.8, 16.6), 1.28, rot=(0.0, math.pi * 0.5, 0.0), n_bolts=8)
        b.cylinder((ax, 0.0, 17.35), 0.35, 1.1, "anc4_titanium_silver", segs=10, bucket="smooth")
        b.sphere((ax, 0.0, 17.95), 0.26, "anc4_emi_red", u_segs=8, v_segs=6, bucket="raw")
        b.floodlight_pod((ax - sx * 4.8, 0.0, 16.2), scale=1.15, rot=(math.radians(-22.0), 0.0, sx * math.pi * 0.5), emi_mat="anc4_emi_amber")

    # 2. Massive 64m Heavy Industrial Space-Frame Pipe Bridge & Molten-Slag Coolant Manifolds (X=-31..+31m)
    b.truss_span((-31.0, 0.0, zc), (+31.0, 0.0, zc), 5.2, 4.6, n_bays=18, chord_r=0.26, mat="anc4_gunmetal_dark", chord_mat="anc4_titanium_silver")
    # Grated top & bottom inspection walkways with safety rails
    b.box((0.0, 0.0, zc + 2.42), (62.0, 4.4, 0.24), "anc4_grate_catwalk", bucket="frame")
    for sy in (-2.15, +2.15):
        b.tube((-30.5, sy, zc + 3.55), (+30.5, sy, zc + 3.55), 0.08, "anc4_hazard_yellow", segs=6)
    # Parallel insulated ore-slurry & glowing cherry-ember molten-slag heat-exchange manifolds!
    b.pipe_bundle_run((-31.5, -2.8, zc + 0.8), (+31.5, -2.8, zc + 0.8), count=3, pipe_r=0.22, spacing=0.56, n_clamps=12, mats=("anc4_titanium_silver", "anc4_gold_foil", "anc4_rust_iron"))
    b.pipe_bundle_run((-31.5, +2.8, zc + 0.8), (+31.5, +2.8, zc + 0.8), count=3, pipe_r=0.22, spacing=0.56, n_clamps=12, mats=("anc4_rust_iron", "anc4_gold_foil", "anc4_titanium_silver"))
    for sz in (-1.35, +1.35):
        for sy in (-1.1, +1.1):
            b.tube((-31.5, sy, zc + sz), (+31.5, sy, zc + sz), 0.28, "anc4_emi_slag", segs=10, bucket="raw")
    # Mid-span bridge coolant booster node with aged-bronze MLI drums & auxiliary heat-exchanger louvers
    for nx in (-14.5, +14.5):
        b.chamfer_box((nx, 0.0, zc), (3.4, 6.2, 5.2), cut=0.65, mat="anc4_slate_armor", bucket="shell")
        for sz in (-3.1, +3.1):
            b.cylinder((nx, 0.0, zc + sz), 1.05, 4.8, "anc4_gold_foil", segs=16, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
        for sy in (-1.0, +1.0):
            b.louver_bank((nx, sy * 3.15, zc), 2.4, 2.8, 0.42, n_blades=6, rot=(0.0, 0.0, 0.0 if sy < 0 else math.pi))
    b.asteroid_outcrop((0.0, 0.0, 3.0), (7.5, 8.5, 6.5), u_segs=48, v_segs=26, seed=19.2, z_floor=0.0, quarry_z=6.8, ore_vein=True)
    for sx in (-1.0, +1.0):
        b.rock_anchor_footing((sx * 4.5, -2.4, zc - 2.2), (sx * 5.2, -5.2, 5.2), radius=0.48)
        b.rock_anchor_footing((sx * 4.5, +2.4, zc - 2.2), (sx * 5.2, +5.2, 5.2), radius=0.48)

    # 3. 4 Pairs (8 Panels) Accordion-Hinged Dark-Carbon Louvered Molten-Slag Thermal Radiator Wings (Y=-17..+17m!)
    bay_xs = [-22.5, -6.5, +6.5, +22.5]
    panel_len = 11.4
    wing_span = 13.4  # Spans |Y|=3.6..17.0m -> total Y=34.0m!
    for b_idx, bx in enumerate(bay_xs):
        fold_s = 1.0 if (b_idx % 2 == 0) else -1.0
        tilt = math.radians(11.0 * fold_s)
        for sy in (-1.0, +1.0):
            y_mid = sy * (3.6 + wing_span * 0.5)
            b.hydraulic_piston((bx, sy * 2.6, zc + 2.0), (bx, sy * 6.8, zc + 0.35), r_cyl=0.22, mat_cyl="anc4_hazard_yellow", mat_rod="anc4_titanium_silver")
            b.push_xform(Matrix.Translation(Vector((bx, y_mid, zc))) @ Matrix.Rotation(tilt, 4, "Y"))
            ft = 0.56
            b.box((0.0, -wing_span * 0.5 + ft * 0.5, 0.0), (panel_len, ft, 0.80), "anc4_titanium_silver", bucket="frame")
            b.box((0.0, +wing_span * 0.5 - ft * 0.5, 0.0), (panel_len, ft, 0.80), "anc4_titanium_silver", bucket="frame")
            b.box((-panel_len * 0.5 + ft * 0.5, 0.0, 0.0), (ft, wing_span, 0.80), "anc4_slate_armor", bucket="frame")
            b.box((+panel_len * 0.5 - ft * 0.5, 0.0, 0.0), (ft, wing_span, 0.80), "anc4_slate_armor", bucket="frame")
            b.box((0.0, 0.0, 0.0), (panel_len - 1.2, wing_span - 1.3, 0.14), "anc4_dark_recess", bucket="raw")
            # Glowing cherry-ember molten-slag heat-exchange pipes threading through dark-carbon louvers!
            for rx in (-3.6, -1.2, +1.2, +3.6):
                b.tube((rx, -wing_span * 0.46, 0.16), (rx, +wing_span * 0.46, 0.16), 0.18, "anc4_emi_slag", segs=8, bucket="raw")
                b.tube((rx, -wing_span * 0.46, -0.16), (rx, +wing_span * 0.46, -0.16), 0.18, "anc4_emi_slag", segs=8, bucket="raw")
            for py_h in (-wing_span * 0.40, 0.0, +wing_span * 0.40):
                b.tube((-4.2, py_h, 0.0), (+4.2, py_h, 0.0), 0.22, "anc4_emi_slag", segs=8, bucket="raw")
            n_slats = 14
            usable_y = wing_span - 1.5
            for si in range(n_slats):
                fy = -usable_y * 0.5 + (si + 0.5) * (usable_y / n_slats)
                b.box((0.0, fy, 0.0), (panel_len - 1.2, 0.42, 0.80), "anc4_gunmetal_dark", bucket="detail", rot=(math.radians(32.0), 0.0, 0.0))
            for rx in (-2.4, +2.4):
                b.bolted_flange((rx, -sy * (wing_span * 0.44), 0.0), 0.19, rot=(math.pi * 0.5, 0.0, 0.0), n_bolts=6)
            b.sphere((0.0, sy * (wing_span * 0.5 + 0.35), 0.0), 0.22, "anc4_emi_amber", u_segs=8, v_segs=6, bucket="raw")
            b.pop_xform()


# ===========================================================================
# 5. Canonical 6-Asset Asteroid-Anchored Catalog & Export Cache Builder
# ===========================================================================
ANCHORAGE_V4_CATALOG: list[dict[str, Any]] = [
    {
        "id": "anc4_mining_excavator_derrick_56m",
        "builder": build_anc4_mining_excavator_derrick_56m,
        "station_class": "Orbital Mining",
        "category": "Asteroid Mining Derrick",
        "tier_band": "hero",
        "target_size_m": [42.0, 56.0, 44.0],
        "tri_range": [60_000, 115_000],
        "has_collider": False,
        "enterable": False,
        "pivot": "base_center",
        "desc": "42x56x44m quarried ring-asteroid ore-excavator drill derrick with iron rock-girdles, rotary plasma-bore stem, crusher hopper, slag chutes & floodlit mining trusses",
    },
    {
        "id": "anc4_mining_tether_claw_outcrop_60m",
        "builder": build_anc4_mining_tether_claw_outcrop_60m,
        "station_class": "Orbital Mining",
        "category": "Asteroid Tether Claw",
        "tier_band": "hero",
        "target_size_m": [38.0, 60.0, 34.0],
        "tri_range": [55_000, 110_000],
        "has_collider": False,
        "enterable": False,
        "pivot": "base_center",
        "desc": "38x60x34m asteroid-anchored 3-jaw dark weathered metallic magnetic asteroid-capture grapple boom with rock-girdle thrusters, cyan ore-breaker emitter & ore-slurry conveyor",
    },
    {
        "id": "anc4_rock_bolted_docking_bay_64m",
        "builder": build_anc4_rock_bolted_docking_bay_64m,
        "station_class": "Shared Mining/Refinery",
        "category": "Rock-Bolted Docking Bay",
        "tier_band": "hero",
        "target_size_m": [64.0, 48.0, 26.0],
        "tri_range": [75_000, 125_000],
        "has_collider": True,
        "enterable": True,
        "clear_zone": {"x": (-32.0, 32.0), "y": (-18.0, 14.0), "z": (0.40, 15.0)},
        "pivot": "base_center",
        "desc": "64x48x26m enterable rock-embedded industrial mining/refinery docking hangar bay clearing wyvern_v7 with asteroid cliff flank, rock-bolt struts, chase lights, docking collar stub & _c.glb",
    },
    {
        "id": "anc4_refinery_smelter_stack_64m",
        "builder": build_anc4_refinery_smelter_stack_64m,
        "station_class": "Orbital Refinery",
        "category": "Asteroid Blast Smelter",
        "tier_band": "hero",
        "target_size_m": [46.0, 46.0, 64.0],
        "tri_range": [60_000, 115_000],
        "has_collider": False,
        "enterable": False,
        "pivot": "base_center",
        "desc": "46x46x64m asteroid-notched Ringers' Guild orbital blast smelter with bustle pipe, 16 glowing molten-slag tuyeres, 4 circular ring-decks, twin distillation stoves, skip incline & flare stack",
    },
    {
        "id": "anc4_refinery_cryo_tank_cluster_52m",
        "builder": build_anc4_refinery_cryo_tank_cluster_52m,
        "station_class": "Orbital Refinery",
        "category": "Asteroid Cryo Tank Farm",
        "tier_band": "hero",
        "target_size_m": [52.0, 36.0, 28.0],
        "tri_range": [55_000, 110_000],
        "has_collider": False,
        "enterable": False,
        "pivot": "base_center",
        "desc": "52x36x28m asteroid-anchored pressurized spherical cryo-fuel storage cluster with geodesic titanium cages, aged bronze-gold MLI blankets, overhead pipe bridge & flare towers",
    },
    {
        "id": "anc4_refinery_slag_radiator_bridge_84m",
        "builder": build_anc4_refinery_slag_radiator_bridge_84m,
        "station_class": "Orbital Refinery",
        "category": "Slag Radiator Pipe Bridge",
        "tier_band": "hero",
        "target_size_m": [84.0, 34.0, 18.0],
        "tri_range": [55_000, 110_000],
        "has_collider": False,
        "enterable": False,
        "pivot": "base_center",
        "desc": "84x34x18m twin rock-anchored asteroid abutment piers spanned by heavy industrial pipe bridge and 8 accordion-hinged dark-carbon louvered molten-slag heat-rejection radiator wings",
    },
]
ANCHORAGE_V4_BY_ID: dict[str, dict[str, Any]] = {s["id"]: s for s in ANCHORAGE_V4_CATALOG}


def build_anchorage_v4_cache(
    theme_mats: dict[str, bpy.types.Material] | None = None,
    *,
    part_ids: list[str] | None = None,
    export_dir: str | None = None,
    verbose: bool = True,
) -> tuple[dict[str, bpy.types.Mesh], dict[str, Any]]:
    """Builds all 6 asteroid-anchored Mining & Refinery Hero modules + `_c.glb` collider + manifest."""
    mats = theme_mats if theme_mats is not None else build_anc4_materials()
    cache: dict[str, bpy.types.Mesh] = {}
    manifest_parts: list[dict[str, Any]] = []
    total_tris = 0
    total_colliders = 0

    if export_dir:
        os.makedirs(export_dir, exist_ok=True)

    wanted = set(part_ids) if part_ids else None
    specs = [s for s in ANCHORAGE_V4_CATALOG if wanted is None or s["id"] in wanted]
    t0 = time.time()

    for idx, spec in enumerate(specs, 1):
        pid = spec["id"]
        fn: Callable[[AnchorageV4Builder], None] = spec["builder"]
        ab = AnchorageV4Builder(pid)
        fn(ab)
        mesh = ab.finish(mats)
        cache[pid] = mesh

        tris = mk._mesh_tri_count(mesh)
        verts = len(mesh.vertices)
        bmin, bmax = mk._mesh_bounds(mesh)
        size = [round(bmax[i] - bmin[i], 3) for i in range(3)]
        slot_keys = json.loads(mesh.get("anc4_slot_keys", "[]"))
        total_tris += tris

        col_glb_name: str | None = None
        col_tris = 0
        if spec.get("has_collider") and ab.collider.boxes:
            col_mesh = ab.collider.to_mesh()
            col_tris = mk._mesh_tri_count(col_mesh)
            if export_dir:
                col_obj = bpy.data.objects.new(f"{pid}_c", col_mesh)
                bpy.context.scene.collection.objects.link(col_obj)
                col_glb_name = f"{pid}_c.glb"
                export_glb(col_obj, os.path.join(export_dir, col_glb_name))
                bpy.data.objects.remove(col_obj, do_unlink=True)
            bpy.data.meshes.remove(col_mesh)
            total_colliders += 1

        if export_dir:
            tmp_obj = bpy.data.objects.new(pid, mesh)
            bpy.context.scene.collection.objects.link(tmp_obj)
            export_glb(tmp_obj, os.path.join(export_dir, f"{pid}.glb"))
            bpy.data.objects.remove(tmp_obj, do_unlink=True)

        manifest_parts.append(
            {
                "index": idx,
                "id": pid,
                "station_class": spec["station_class"],
                "category": spec["category"],
                "tier_band": spec["tier_band"],
                "enterable": bool(spec["enterable"]),
                "has_collider": bool(spec["has_collider"]),
                "pivot": spec["pivot"],
                "description": spec["desc"],
                "tris": tris,
                "verts": verts,
                "collision_tris": col_tris,
                "bounds_min": bmin,
                "bounds_max": bmax,
                "size_m": size,
                "target_size_m": spec["target_size_m"],
                "materials": slot_keys,
                "glb": f"{pid}.glb" if export_dir else None,
                "collision_glb": col_glb_name,
            }
        )
        if verbose:
            col_tag = f"+ {col_tris:3d} col" if col_tris else "no _c"
            print(
                f"[orbital_anchorage_kit] ({idx:02d}/{len(specs):02d}) {pid:42s} | "
                f"{tris:7,d} tris ({col_tag}) | {size[0]:.1f}x{size[1]:.1f}x{size[2]:.1f}m | "
                f"z_min={bmin[2]:+.4f} | mats={len(slot_keys)}",
                flush=True,
            )

    manifest = {
        "library": "SpaceGame_Orbital_Anchorage_Mining_Refinery_Hero_Kit_v4",
        "version": "4.0",
        "module_count": len(manifest_parts),
        "collider_count": total_colliders,
        "total_unique_tris": total_tris,
        "avg_tris_per_module": round(total_tris / max(1, len(manifest_parts)), 1),
        "build_time_s": round(time.time() - t0, 2),
        "modules": manifest_parts,
    }
    if export_dir:
        mpath = os.path.join(export_dir, "orbital_anchorage_mining_refinery_kit_manifest.json")
        with open(mpath, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
        if verbose:
            print(
                f"[orbital_anchorage_kit] Exported {len(manifest_parts)} visual GLBs + "
                f"{total_colliders} _c.glb collider + manifest: {mpath} "
                f"({total_tris:,d} unique tris in {manifest['build_time_s']}s)",
                flush=True,
            )
    return cache, manifest


def main() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = build_anc4_materials()
    build_anchorage_v4_cache(mats, export_dir=ANC4_OUT_DIR, verbose=True)


if __name__ == "__main__":
    main()
