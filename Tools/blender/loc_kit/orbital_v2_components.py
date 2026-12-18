"""AAA High-Poly Nanite-Tier Orbital Station, Drydock & Navigable Spaceport Deck v2 Kit (`orbital_v2`).

30 Modular High-Poly Tier-1 Components on SpaceGame's Universal `4.0 m x 3.6 m` Grid,
combining sweeping realistic orbital aerospace architecture (tubular lattice spine trusses,
8-port octagonal hub cores, 30-deg rotating habitat ring sectors, illuminated ship-repair
drydock cages with articulated robotic welding arms, radiator wings, zero-'H' vacuum
landing pads) WITH Epic Developer Community Guide-grade navigable space-station interiors
(boolean-style recessed bulkheads, WeightedNormal multi-step chamfers, seam-covering
structural rib frames at every 4.0 m joint, towering angled panoramic viewports, double-
height 8 m concourse arches, two-deck fusion reactor hall, sculpted matte-fabric lounge
seating, 3D holographic star-chart table, and crisp patterned UI consoles!).

Categories (30 parts):
  1. Orbital Superstructure, Truss & Drydock Exterior (9 parts):
     - orb_truss_spine_8m
     - orb_hub_octagonal_8m
     - orb_hab_ring_sector_12m
     - orb_drydock_cage_rib_12m
     - orb_docking_pad_12m
     - orb_hangar_bay_portal_12m
     - orb_radiator_wing_12m
     - orb_propellant_tank_cluster
     - orb_comms_sensor_spire
  2. Epic-Guide Modular Navigable Space Interiors (12 parts — >= 0.35 m watertight shells!):
     - orb_int_seam_rib_frame
     - orb_int_corridor_wall_4m
     - orb_int_viewport_wall_4m
     - orb_int_airlock_portal_4m
     - orb_int_cove_ceiling_4m
     - orb_int_deck_grate_4m
     - orb_int_concourse_arch_8m
     - orb_int_catwalk_stair_4m
     - orb_int_fusion_reactor_core
     - orb_int_holo_starchart_table
     - orb_int_flight_ops_console
     - orb_int_lounge_seating_4m
  3. Orbital Deck & Interior Storytelling Props (9 parts):
     - orb_eva_suit_locker_4m
     - orb_cargo_pod_container
     - orb_repair_drone_cradle
     - orb_coolant_manifold_wall
     - orb_terminal_kiosk_stand
     - orb_med_cryo_pod
     - orb_tug_tractor_clamp
     - orb_zero_g_handrail_kit
     - orb_service_crate_pallet

Shared PBR Interface:
  Uses `Tools/blender/loc_kit/pbr_materials.py`:
    - get_layered_material
    - get_emissive_material
    - get_glass_material
    - make_scifi_pad_material
"""

from __future__ import annotations

import json
import math
import os
import sys
import time
from typing import Any

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit.geom import GRID_H, GRID_M, PROJECT, clear_scene, export_glb  # noqa: E402

ORB_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", "orbital_v2")

# Bevel bucket definitions for Nanite-tier aerospace hard-surface + sculpted MLI foil & fabric
ORB_BUCKETS: dict[str, tuple[float, int, float]] = {
    "sculpt": (0.0,    0, 62.0),  # Sculpted lounge cushions, EVA suits, crinkled MLI thermal foil
    "cable":  (0.0,    0, 58.0),  # Bezier coolant hoses, braided umbilicals, reactor plasma conduits
    "chunky": (0.030,  2, 24.0),  # Heavy aerospace bulkhead ribs, hangar cowling, hub core armor
    "plate":  (0.014,  2, 24.0),  # Ceramic cladding panels, chamfered wall bays, airlock leaves
    "frame":  (0.007,  1, 26.0),  # Tubular trusses, mullions, catwalk stringers, handrails, cranes
    "fine":   (0.003,  1, 30.0),  # Hex bolts, valves, gauges, clamp latches, thruster nozzles
    "raw":    (0.0,    0, 32.0),  # Panoramic glass, emissive strips, UI screens, holo map, pad deck
}

# Canonical semantic material slots for orbital_v2 (mapped to 3 distinct orbital archetypes!)
ORB_SLOTS: list[str] = [
    "orb_hull_white",         # Primary ceramic/composite aerospace hull cladding (or rusted ochre on Frontier)
    "orb_hull_titanium",      # Satin brushed titanium structural armor & interior bulkheads
    "orb_hull_dark",          # Heavy dark aerospace gunmetal structural trusses, ribs & machinery
    "orb_accent_primary",     # Station faction stripe (Concord cobalt / Frontier rust-red / Research teal)
    "orb_accent_hazard",      # Aerospace safety gold-yellow handrails, gasket stripes & warning trim
    "orb_accent_orange",      # High-vis aerospace orange hydraulic sleeves, EVA accents & shutoff valves
    "orb_thermal_gold",       # Crinkled gold/copper thermal MLI foil blankets & cryogenic collars
    "orb_chrome",             # Polished hydraulic piston rods, sensor optics & stainless fittings
    "orb_deck_grate",         # Recessed perforated steel deck grating & catwalk treads
    "orb_deck_composite",     # Brushed anti-slip interior concourse deck & corridor floor plates
    "orb_interior_panel",     # Clean matte-satin aerospace composite interior wall & ceiling panels
    "orb_lounge_fabric",      # Soft matte woven fabric cushions (NEVER diamond plate or glossy metal!)
    "orb_cable_dark",         # Ribbed black cryogenic/coolant Bezier hoses & rubber gaskets
    "orb_pad_surface",        # Vacuum-rated sci-fi landing pad (make_scifi_pad_material, ZERO 'H'!)
    "orb_glass_viewport",     # Reinforced orbital panoramic viewport glass (Shadow Ray transparent bypass)
    "orb_glass_visor",        # Gold-tinted EVA helmet visor & cryo-pod canopy glass
    "orb_emissive_cyan",      # Signature station cyan accent lights, holo-table & atmospheric containment
    "orb_emissive_warm",      # Warm-white indirect ceiling cove lighting & passenger lounge lamps
    "orb_emissive_amber",     # Approach strobes, industrial work floods & engineering warning strips
    "orb_emissive_red",       # Aviation obstruction beacons, docking lock alerts & danger indicators
    "orb_emissive_green",     # Airlock pressurized clearance panels & cryo-pod vitals
    "orb_emissive_reactor",   # High-energy fusion plasma containment core glow
    "orb_emissive_radiator",  # Thermal heat-rejection louver glowing hot edge strip
    "orb_ui_screen_flight",   # Crisp patterned orbital traffic-control & trajectory UI screen
    "orb_ui_screen_ops",      # Crisp patterned engineering / reactor telemetry UI screen
    "orb_ui_screen_kiosk",    # Crisp patterned concourse departures & customs terminal UI screen
]
ORB_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(ORB_SLOTS)}

# 3 Distinct Orbital Archetypes using the EXACT SAME 30 high-poly meshes!
ORB_ARCHETYPES: dict[str, dict[str, Any]] = {
    "concord": {
        "display_name": "Highport Concord — Core Civic Ring & Drydock Station",
        "wealth": 0.90,
        "wear": 0.16,
        "climate": "none",
        "climate_ext": 0.0,
        "climate_int": 0.0,
        "hull_white_base": "interior_plaster",
        "hull_white_tint": (0.86, 0.89, 0.93),
        "hull_white_metal": 0.18,
        "hull_white_rough_bias": -0.14,
        "titanium_tint": (0.74, 0.78, 0.84),
        "dark_tint": (0.20, 0.23, 0.28),
        "accent_primary_tint": (0.14, 0.34, 0.62),
        "hazard_tint": (0.94, 0.72, 0.14),
        "orange_tint": (0.94, 0.42, 0.10),
        "thermal_gold_tint": (0.96, 0.70, 0.18),
        "grate_tint": (0.38, 0.42, 0.48),
        "deck_tint": (0.34, 0.38, 0.44),
        "interior_panel_tint": (0.84, 0.86, 0.90),
        "fabric_tint": (0.14, 0.24, 0.34),
        "cyan_color": (0.16, 0.86, 1.00),
        "warm_color": (1.00, 0.92, 0.78),
        "amber_color": (1.00, 0.58, 0.14),
        "red_color": (1.00, 0.14, 0.08),
        "green_color": (0.16, 0.96, 0.46),
        "reactor_color": (0.20, 0.88, 1.00),
        "radiator_color": (1.00, 0.44, 0.12),
    },
    "frontier": {
        "display_name": "Frontier Scrap & Refinery Orbital Depot",
        "wealth": 0.25,
        "wear": 0.78,
        "climate": "volcanic",
        "climate_ext": 0.24,
        "climate_int": 0.06,
        "hull_white_base": "painted_steel",
        "hull_white_tint": (0.74, 0.46, 0.22),
        "hull_white_metal": 0.46,
        "hull_white_rough_bias": 0.14,
        "titanium_tint": (0.44, 0.36, 0.30),
        "dark_tint": (0.18, 0.16, 0.15),
        "accent_primary_tint": (0.76, 0.26, 0.12),
        "hazard_tint": (0.88, 0.58, 0.10),
        "orange_tint": (0.86, 0.34, 0.08),
        "thermal_gold_tint": (0.78, 0.46, 0.14),
        "grate_tint": (0.56, 0.36, 0.24),
        "deck_tint": (0.30, 0.26, 0.22),
        "interior_panel_tint": (0.62, 0.52, 0.40),
        "fabric_tint": (0.28, 0.20, 0.15),
        "cyan_color": (1.00, 0.62, 0.14),     # Frontier flips cool civic strips to industrial sodium amber!
        "warm_color": (1.00, 0.72, 0.34),
        "amber_color": (1.00, 0.48, 0.08),
        "red_color": (1.00, 0.14, 0.04),
        "green_color": (0.46, 0.92, 0.22),
        "reactor_color": (1.00, 0.50, 0.10),
        "radiator_color": (1.00, 0.34, 0.06),
    },
    "research": {
        "display_name": "Deep-Space Research & Relay Outpost",
        "wealth": 0.70,
        "wear": 0.28,
        "climate": "none",
        "climate_ext": 0.0,
        "climate_int": 0.0,
        "hull_white_base": "brushed_titanium",
        "hull_white_tint": (0.76, 0.82, 0.88),
        "hull_white_metal": 0.62,
        "hull_white_rough_bias": -0.06,
        "titanium_tint": (0.52, 0.58, 0.66),
        "dark_tint": (0.14, 0.17, 0.22),
        "accent_primary_tint": (0.94, 0.46, 0.10),  # Scientific high-vis aerospace orange-gold!
        "hazard_tint": (0.92, 0.68, 0.14),
        "orange_tint": (0.96, 0.48, 0.12),
        "thermal_gold_tint": (0.98, 0.74, 0.20),
        "grate_tint": (0.34, 0.38, 0.44),
        "deck_tint": (0.26, 0.30, 0.36),
        "interior_panel_tint": (0.78, 0.84, 0.88),
        "fabric_tint": (0.16, 0.28, 0.30),
        "cyan_color": (0.14, 0.96, 0.86),     # Crisp scientific aqua-teal telemetry glow
        "warm_color": (0.92, 0.96, 1.00),
        "amber_color": (1.00, 0.66, 0.16),
        "red_color": (1.00, 0.18, 0.10),
        "green_color": (0.18, 0.96, 0.62),
        "reactor_color": (0.14, 0.98, 0.88),
        "radiator_color": (0.24, 0.86, 1.00),  # Active blue-cyan plasma-cooled scientific radiator fins!
    },
}


# ---------------------------------------------------------------------------
# Crisp Patterned Orbital UI Display Texture Generator (ZERO blank white boxes!)
# ---------------------------------------------------------------------------
def _make_ui_image(name: str, kind: str, accent_rgb: tuple[float, float, float]) -> bpy.types.Image:
    """Generates a razor-sharp 512x512 patterned sci-fi tactical/orbital UI image and packs it."""
    existing = bpy.data.images.get(name)
    if existing is not None:
        return existing

    w, h = 512, 512
    buf = np.zeros((h, w, 4), dtype=np.float32)
    buf[:, :, 3] = 1.0
    # Deep obsidian anti-glare LCD background
    buf[:, :, 0] = 0.018
    buf[:, :, 1] = 0.032
    buf[:, :, 2] = 0.052

    ac = np.array(accent_rgb, dtype=np.float32)
    warm = np.array([1.0, 0.62, 0.16], dtype=np.float32)
    green = np.array([0.18, 0.95, 0.52], dtype=np.float32)
    pale = np.array([0.82, 0.94, 1.0], dtype=np.float32)

    # Fine background radar/UI grid lines
    buf[::32, :, :3] += ac * 0.10
    buf[:, ::32, :3] += ac * 0.10
    # Crisp outer bezel frame + header bar
    buf[10:16, 10:w - 10, :3] = ac * 0.85
    buf[h - 16:h - 10, 10:w - 10, :3] = ac * 0.85
    buf[10:h - 10, 10:16, :3] = ac * 0.85
    buf[10:h - 10, w - 16:w - 10, :3] = ac * 0.85
    buf[h - 58:h - 22, 22:w - 22, :3] = ac * 0.24
    # Header status pill blocks
    buf[h - 48:h - 32, 32:170, :3] = pale * 0.90
    buf[h - 48:h - 32, 380:430, :3] = green * 0.92
    buf[h - 48:h - 32, 440:480, :3] = warm * 0.92

    yy, xx = np.mgrid[0:h, 0:w]

    if kind == "flight":
        # Concentric orbital trajectory rings + glowing planet core + elliptical docking vector!
        cx, cy = 200.0, 235.0
        dist = np.hypot(xx - cx, yy - cy)
        # Planet core disc
        planet_m = dist < 44.0
        buf[planet_m, :3] = ac * 0.35 + np.array([0.05, 0.14, 0.28], dtype=np.float32)
        buf[np.abs(dist - 44.0) < 2.2, :3] = pale
        # Concentric orbital rings
        for r in (82.0, 126.0, 162.0):
            ring_m = np.abs(dist - r) < 2.0
            buf[ring_m, :3] = ac * 0.92
        # Elliptical transfer orbit in amber
        edist = np.hypot((xx - cx) * 0.72, (yy - cy) * 1.18)
        buf[np.abs(edist - 104.0) < 2.2, :3] = warm
        # Radar crosshairs
        buf[int(cy) - 1:int(cy) + 2, 36:364, :3] = ac * 0.45
        buf[72:398, int(cx) - 1:int(cx) + 2, :3] = ac * 0.45
        # Docking target pips
        for px, py, col in ((282, 235, green), (146, 336, warm), (264, 152, pale)):
            pm = np.hypot(xx - px, yy - py) < 7.0
            buf[pm, :3] = col
        # Right-hand telemetry bar graphs
        for i in range(9):
            y0 = 56 + i * 38
            bar_w = 40 + ((i * 37) % 86)
            buf[y0:y0 + 18, 374:374 + bar_w, :3] = (warm if i in (2, 6) else ac) * 0.88
            buf[y0 + 22:y0 + 26, 374:478, :3] = ac * 0.25

    elif kind == "ops":
        # Engineering & Fusion Reactor telemetry: glowing core cross-section + dual waveforms + bars!
        cx, cy = 148.0, 290.0
        dist = np.hypot(xx - cx, yy - cy)
        buf[dist < 62.0, :3] = ac * 0.22
        for r in (36.0, 62.0, 88.0):
            buf[np.abs(dist - r) < 2.5, :3] = ac * 0.95
        buf[np.abs(dist - 49.0) < 3.5, :3] = warm * 0.92
        # Sine/harmonic plasma containment waveforms on right
        for x in range(268, 480):
            t = (x - 268) / 212.0
            y1 = int(345 + 32.0 * math.sin(t * 6.0 * math.pi) * math.cos(t * 1.5 * math.pi))
            y2 = int(250 + 24.0 * math.sin(t * 9.0 * math.pi + 1.1))
            buf[max(20, y1 - 2):min(h - 20, y1 + 3), x, :3] = green
            buf[max(20, y2 - 2):min(h - 20, y2 + 3), x, :3] = warm
        # Bottom vertical thermal load equalizer bars
        for i in range(14):
            x0 = 36 + i * 32
            bh = 36 + ((i * 53 + 19) % 108)
            col = warm if bh > 118 else (green if bh < 75 else ac)
            buf[44:44 + bh, x0:x0 + 20, :3] = col * 0.90

    else:
        # Concourse departure / customs kiosk board: crisp tabular gate rows + holographic emblem!
        for row in range(7):
            y0 = 46 + row * 52
            buf[y0:y0 + 36, 28:484, :3] = ac * (0.14 if row % 2 == 0 else 0.08)
            # Gate status badge
            bcol = green if row in (0, 2, 4, 6) else (warm if row in (1, 5) else ac)
            buf[y0 + 8:y0 + 28, 38:96, :3] = bcol * 0.94
            # Simulated crisp flight number & destination text stripes
            buf[y0 + 10:y0 + 26, 114:235, :3] = pale * 0.85
            buf[y0 + 12:y0 + 24, 256:388, :3] = ac * 0.72
            buf[y0 + 10:y0 + 26, 408:472, :3] = bcol * 0.82
        # Subtle scanline modulation
        buf[::4, :, :3] *= 0.86

    # Subtle scanlines across all UI displays for authentic aerospace CRT/OLED crispness
    buf[::3, :, :3] *= 0.90
    buf = np.clip(buf, 0.0, 1.0)

    img = bpy.data.images.new(name, width=w, height=h, alpha=False)
    img.pixels.foreach_set(buf.reshape(-1))
    try:
        img.pack()
    except Exception:
        pass
    return img


def _make_ui_material(
    mat_name: str,
    kind: str,
    accent_rgb: tuple[float, float, float],
    emission_strength: float = 2.6,
) -> bpy.types.Material:
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing

    img = _make_ui_image(f"TEX_{mat_name}", kind, accent_rgb)
    mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (520, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (200, 0)
    bsdf.inputs["Roughness"].default_value = 0.08
    bsdf.inputs["Metallic"].default_value = 0.0
    if bsdf.inputs.get("Specular IOR Level") is not None:
        bsdf.inputs["Specular IOR Level"].default_value = 0.55

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.location = (-160, 0)
    tex.image = img
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-400, 0)

    nt.links.new(tc.outputs["UV"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if bsdf.inputs.get("Emission Color") is not None:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = float(emission_strength)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def get_orb_material(
    slot: str,
    archetype: str = "concord",
    interior: bool = False,
) -> bpy.types.Material:
    """Returns a cached archetype-layered PBR material built via `loc_kit.pbr_materials`."""
    a = ORB_ARCHETYPES[archetype]
    scope = "int" if interior else "ext"
    mat_name = f"ORB_{archetype}_{scope}_{slot}"
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing

    climate = a["climate"]
    clim_amt = a["climate_int"] if interior else a["climate_ext"]
    wealth = a["wealth"]
    wear = a["wear"]

    if slot == "orb_hull_white":
        return pbr.get_layered_material(
            mat_name, a["hull_white_base"],
            tint=a["hull_white_tint"], climate=climate, climate_amount=clim_amt,
            wealth=wealth, wear=wear, uv_scale=0.45, triplanar=True,
            rough_bias=a["hull_white_rough_bias"],
            metallic_override=a["hull_white_metal"],
            bump_strength=0.65 if archetype != "frontier" else 1.15,
        )
    if slot == "orb_hull_titanium":
        return pbr.get_layered_material(
            mat_name, "brushed_titanium",
            tint=a["titanium_tint"], climate=climate, climate_amount=clim_amt * 0.8,
            wealth=wealth, wear=wear, uv_scale=0.62, triplanar=True,
            rough_bias=0.02 if archetype != "frontier" else 0.16,
            metallic_override=0.86 if archetype != "frontier" else 0.72,
            bump_strength=0.78 if archetype != "frontier" else 1.18,
        )
    if slot == "orb_hull_dark":
        # Smooth dark aerospace gunmetal titanium (NEVER diamond-plate on smooth trim/mullions/arches!)
        return pbr.get_layered_material(
            mat_name, "brushed_titanium",
            tint=a["dark_tint"], climate=climate, climate_amount=clim_amt * 0.70,
            wealth=wealth, wear=wear, uv_scale=0.68, triplanar=True,
            rough_bias=0.06, metallic_override=0.84, bump_strength=0.45,
        )
    if slot == "orb_accent_primary":
        return pbr.get_layered_material(
            mat_name, "painted_steel",
            tint=a["accent_primary_tint"], climate=climate, climate_amount=clim_amt * 0.65,
            wealth=min(1.0, wealth + 0.08), wear=wear * 0.85, uv_scale=0.65, triplanar=True,
            rough_bias=0.06, metallic_override=0.28, bump_strength=0.78,
        )
    if slot == "orb_accent_hazard":
        return pbr.get_layered_material(
            mat_name, "painted_steel",
            tint=a["hazard_tint"], climate=climate, climate_amount=clim_amt * 0.5,
            wealth=max(0.55, wealth), wear=wear * 0.75, uv_scale=0.70, triplanar=True,
            rough_bias=0.10, metallic_override=0.16, bump_strength=0.68,
        )
    if slot == "orb_accent_orange":
        return pbr.get_layered_material(
            mat_name, "painted_steel",
            tint=a["orange_tint"], climate=climate, climate_amount=clim_amt * 0.5,
            wealth=max(0.55, wealth), wear=wear * 0.75, uv_scale=0.70, triplanar=True,
            rough_bias=0.08, metallic_override=0.18, bump_strength=0.70,
        )
    if slot == "orb_thermal_gold":
        # Crinkled gold/copper aerospace thermal MLI foil blanket!
        return pbr.get_layered_material(
            mat_name, "brushed_titanium",
            tint=a["thermal_gold_tint"], climate="none", climate_amount=0.0,
            wealth=max(0.55, wealth), wear=wear * 0.5, uv_scale=1.35, triplanar=True,
            rough_bias=-0.12, metallic_override=0.96, bump_strength=1.25,
        )
    if slot == "orb_chrome":
        return pbr.get_layered_material(
            mat_name, "brushed_titanium",
            tint=(0.92, 0.94, 0.98), climate="none", climate_amount=0.0,
            wealth=0.92, wear=0.10, uv_scale=1.1, triplanar=True,
            rough_bias=-0.22, metallic_override=0.97, bump_strength=0.22,
        )
    if slot == "orb_deck_grate":
        return pbr.get_layered_material(
            mat_name, "rusty_grate",
            tint=a["grate_tint"], climate=climate, climate_amount=clim_amt * 0.5,
            wealth=wealth, wear=wear, uv_scale=1.05, triplanar=True,
            rough_bias=0.05, metallic_override=0.82, bump_strength=1.22,
        )
    if slot == "orb_deck_composite":
        return pbr.get_layered_material(
            mat_name, "concrete_brutalist",
            tint=a["deck_tint"], climate="none", climate_amount=0.0,
            wealth=wealth, wear=wear * 0.65, uv_scale=0.55, triplanar=True,
            rough_bias=-0.04, metallic_override=0.14, bump_strength=0.65,
        )
    if slot == "orb_interior_panel":
        return pbr.get_layered_material(
            mat_name, "interior_plaster",
            tint=a["interior_panel_tint"], climate="none", climate_amount=0.0,
            wealth=wealth, wear=wear * 0.55, uv_scale=0.58, triplanar=True,
            rough_bias=-0.12, metallic_override=0.10, bump_strength=0.42,
        )
    if slot == "orb_lounge_fabric":
        # Strictly matte woven fabric for seating — NEVER diamond plate or metallic!
        return pbr.get_layered_material(
            mat_name, "canvas_tarp",
            tint=a["fabric_tint"], climate="none", climate_amount=0.0,
            wealth=max(0.50, wealth), wear=wear * 0.40, uv_scale=2.20, triplanar=True,
            rough_bias=0.22, metallic_override=0.0, bump_strength=0.95,
        )
    if slot == "orb_cable_dark":
        return pbr.get_layered_material(
            mat_name, "dark_metal",
            tint=(0.07, 0.08, 0.09), climate="none", climate_amount=0.0,
            wealth=wealth, wear=wear * 0.4, uv_scale=1.5, triplanar=True,
            rough_bias=0.34, metallic_override=0.06, bump_strength=0.52,
        )
    if slot == "orb_pad_surface":
        return pbr.make_scifi_pad_material(mat_name, climate=climate, wealth=wealth)
    if slot == "orb_glass_viewport":
        # Crystal-clear architectural space-viewport glass (Fresnel specular glint + 100% undistorted planet/star view!)
        mat = bpy.data.materials.new(mat_name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        mix_sh = nt.nodes.new("ShaderNodeMixShader")
        transp = nt.nodes.new("ShaderNodeBsdfTransparent")
        transp.inputs["Color"].default_value = (0.94, 0.97, 1.0, 1.0)
        gloss = nt.nodes.new("ShaderNodeBsdfGlossy")
        gloss.inputs["Color"].default_value = (0.68, 0.88, 1.0, 1.0)
        gloss.inputs["Roughness"].default_value = 0.025
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.09
        lp = nt.nodes.new("ShaderNodeLightPath")
        # Zero shadow casting so planetshine & sunlight pass cleanly through glass!
        mix_vis = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(lw.outputs["Fresnel"], mix_vis.inputs["Fac"])
        nt.links.new(transp.outputs["BSDF"], mix_vis.inputs[1])
        nt.links.new(gloss.outputs["BSDF"], mix_vis.inputs[2])
        nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
        nt.links.new(mix_vis.outputs["Shader"], mix_sh.inputs[1])
        nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[2])
        nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
        return mat
    if slot == "orb_glass_visor":
        return pbr.get_glass_material(mat_name, tint=(0.96, 0.76, 0.28), roughness=0.05, ior=1.52)
    if slot == "orb_emissive_cyan":
        return pbr.get_emissive_material(mat_name, a["cyan_color"], strength=4.6)
    if slot == "orb_emissive_warm":
        return pbr.get_emissive_material(mat_name, a["warm_color"], strength=5.4)
    if slot == "orb_emissive_amber":
        return pbr.get_emissive_material(mat_name, a["amber_color"], strength=6.8)
    if slot == "orb_emissive_red":
        return pbr.get_emissive_material(mat_name, a["red_color"], strength=9.0)
    if slot == "orb_emissive_green":
        return pbr.get_emissive_material(mat_name, a["green_color"], strength=5.0)
    if slot == "orb_emissive_reactor":
        # Rich plasma containment shader: radiant cyan core fading to deep electric-sapphire edges (zero flat white clip!)
        mat = bpy.data.materials.new(mat_name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Strength"].default_value = 7.8
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.42
        tc = nt.nodes.new("ShaderNodeTexCoord")
        n_pl = nt.nodes.new("ShaderNodeTexNoise")
        n_pl.inputs["Scale"].default_value = 4.5
        n_pl.inputs["Detail"].default_value = 5.0
        n_pl.inputs["Distortion"].default_value = 1.4
        nt.links.new(tc.outputs["Object"], n_pl.inputs["Vector"])
        mix_f = nt.nodes.new("ShaderNodeMix")
        mix_f.data_type = "FLOAT"
        mix_f.inputs[0].default_value = 0.35
        nt.links.new(lw.outputs["Facing"], mix_f.inputs[2])
        nt.links.new(n_pl.outputs["Fac"], mix_f.inputs[3])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        rc = a["reactor_color"]
        ramp.color_ramp.elements[0].position = 0.15
        ramp.color_ramp.elements[0].color = (min(1.0, rc[0] * 1.4 + 0.35), min(1.0, rc[1] * 1.1 + 0.12), 1.0, 1.0)
        ramp.color_ramp.elements[1].position = 0.82
        ramp.color_ramp.elements[1].color = (rc[0] * 0.18, rc[1] * 0.48, rc[2] * 0.92, 1.0)
        nt.links.new(mix_f.outputs[0], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
        return mat
    if slot == "orb_emissive_radiator":
        return pbr.get_emissive_material(mat_name, a["radiator_color"], strength=6.8)
    if slot == "orb_ui_screen_flight":
        return _make_ui_material(mat_name, "flight", a["cyan_color"], emission_strength=2.5)
    if slot == "orb_ui_screen_ops":
        return _make_ui_material(mat_name, "ops", a["cyan_color"], emission_strength=2.4)
    if slot == "orb_ui_screen_kiosk":
        return _make_ui_material(mat_name, "kiosk", a["cyan_color"], emission_strength=2.3)

    return pbr.get_layered_material(mat_name, "dark_metal", climate="none", wealth=wealth)


# ---------------------------------------------------------------------------
# Fast Vectorized 3D Noise (For Crinkled Gold MLI Thermal Foil & Cushions)
# ---------------------------------------------------------------------------
def _hash3(ix: np.ndarray, iy: np.ndarray, iz: np.ndarray, seed: int) -> np.ndarray:
    n = (ix * 374761393 + iy * 668265263 + iz * 2147483647 + seed * 1274126177) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    n = n ^ (n >> 16)
    return n.astype(np.float64) / 4294967295.0


def eval_noise_3d(x: np.ndarray, y: np.ndarray, z: np.ndarray, seed: int = 31) -> np.ndarray:
    ix = np.floor(x).astype(np.int64)
    iy = np.floor(y).astype(np.int64)
    iz = np.floor(z).astype(np.int64)
    fx, fy, fz = x - ix, y - iy, z - iz
    ux = fx * fx * fx * (fx * (fx * 6.0 - 15.0) + 10.0)
    uy = fy * fy * fy * (fy * (fy * 6.0 - 15.0) + 10.0)
    uz = fz * fz * fz * (fz * (fz * 6.0 - 15.0) + 10.0)
    c000 = _hash3(ix,     iy,     iz,     seed)
    c100 = _hash3(ix + 1, iy,     iz,     seed)
    c010 = _hash3(ix,     iy + 1, iz,     seed)
    c110 = _hash3(ix + 1, iy + 1, iz,     seed)
    c001 = _hash3(ix,     iy,     iz + 1, seed)
    c101 = _hash3(ix + 1, iy,     iz + 1, seed)
    c011 = _hash3(ix,     iy + 1, iz + 1, seed)
    c111 = _hash3(ix + 1, iy + 1, iz + 1, seed)
    c00 = c000 + (c100 - c000) * ux
    c10 = c010 + (c110 - c010) * ux
    c01 = c001 + (c101 - c001) * ux
    c11 = c011 + (c111 - c011) * ux
    c0 = c00 + (c10 - c00) * uy
    c1 = c01 + (c11 - c01) * uy
    return c0 + (c1 - c0) * uz


def eval_fbm_3d(pts: np.ndarray, seed: int = 31, scale: float = 0.5, octaves: int = 3) -> np.ndarray:
    out = np.zeros(len(pts), dtype=np.float64)
    amp = 0.55
    freq = scale
    for o in range(octaves):
        n = eval_noise_3d(pts[:, 0] * freq, pts[:, 1] * freq, pts[:, 2] * freq, seed + o * 19)
        out += (n * 2.0 - 1.0) * amp
        amp *= 0.5
        freq *= 2.1
    return out


# 5x7 stencil bitmap font for crisp 3D pad lettering ('PAD 01' — ZERO helicopter 'H'!)
_STENCIL_5X7: dict[str, list[str]] = {
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "D": ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def oct_pts(radius: float, chamfer: float | None = None) -> list[tuple[float, float]]:
    """Returns 8 counter-clockwise XY vertices of a chamfered octagon of half-extent `radius`."""
    c = radius * 0.4142 if chamfer is None else chamfer
    r = radius
    return [
        (-r + c, -r), (+r - c, -r),
        (+r, -r + c), (+r, +r - c),
        (+r - c, +r), (-r + c, +r),
        (-r, +r - c), (-r, -r + c),
    ]


# ---------------------------------------------------------------------------
# High-Poly Nanite-Tier OrbitalBuilder
# ---------------------------------------------------------------------------
class OrbitalBuilder:
    """High-poly aerospace hard-surface + tubular truss + MLI foil + Bezier hose builder."""

    def __init__(self, name: str, pad_uv_span: float | None = None):
        self.name = name
        self.pad_uv_span = pad_uv_span
        self.buckets: dict[str, bmesh.types.BMesh] = {}
        self.colliders: list[dict[str, Any]] = []
        self.sockets: list[dict[str, Any]] = []

    def _bm(self, bucket: str) -> bmesh.types.BMesh:
        bm = self.buckets.get(bucket)
        if bm is None:
            bm = bmesh.new()
            self.buckets[bucket] = bm
        return bm

    def add_socket(
        self,
        name: str,
        pos: tuple[float, float, float],
        direction: tuple[float, float, float],
        tag: str = "wall_edge",
    ) -> None:
        self.sockets.append({
            "name": name,
            "pos": [round(float(v), 4) for v in pos],
            "dir": [round(float(v), 4) for v in direction],
            "tag": tag,
        })

    def add_collider_box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
    ) -> None:
        cx, cy, cz = center
        hx, hy, hz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
        pts = [
            (cx - hx, cy - hy, cz - hz), (cx + hx, cy - hy, cz - hz),
            (cx + hx, cy + hy, cz - hz), (cx - hx, cy + hy, cz - hz),
            (cx - hx, cy - hy, cz + hz), (cx + hx, cy - hy, cz + hz),
            (cx + hx, cy + hy, cz + hz), (cx - hx, cy + hy, cz + hz),
        ]
        faces = [
            (0, 3, 2, 1), (4, 5, 6, 7),
            (0, 1, 5, 4), (2, 3, 7, 6),
            (1, 2, 6, 5), (3, 0, 4, 7),
        ]
        self.colliders.append({"pts": pts, "faces": faces})

    def _tag_faces(self, faces, mat: str) -> None:
        idx = ORB_SLOT_IDX[mat]
        for f in faces:
            f.material_index = idx

    # -- Core Hard-Surface Primitives --
    def add_box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        mat: str,
        bucket: str = "plate",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        bm = self._bm(bucket)
        sx, sy, sz = size
        m = (
            Matrix.Translation(Vector(center))
            @ Euler(rot, "XYZ").to_matrix().to_4x4()
            @ Matrix.Diagonal((sx, sy, sz, 1.0))
        )
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
        verts = set(res["verts"])
        faces = [f for f in bm.faces if all(v in verts for v in f.verts)]
        self._tag_faces(faces, mat)

    def add_ui_screen(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        mat: str = "orb_ui_screen_flight",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """Creates a razor-sharp planar UI screen quad with explicit [0..1]x[0..1] UVs facing -Y."""
        bm = self._bm("raw")
        uv_layer = bm.loops.layers.uv.verify()
        hw, hh = width * 0.5, height * 0.5
        rot_m = Euler(rot, "XYZ").to_matrix().to_4x4()
        m = Matrix.Translation(Vector(center)) @ rot_m
        # Quad facing -Y: bottom-left (-hw, 0, -hh) -> bottom-right (+hw, 0, -hh) -> top-right -> top-left
        corners = [
            (Vector((-hw, 0.0, -hh)), (0.0, 0.0)),
            (Vector((+hw, 0.0, -hh)), (1.0, 0.0)),
            (Vector((+hw, 0.0, +hh)), (1.0, 1.0)),
            (Vector((-hw, 0.0, +hh)), (0.0, 1.0)),
        ]
        verts = [bm.verts.new(m @ p) for p, _ in corners]
        try:
            f = bm.faces.new(verts)
            f.material_index = ORB_SLOT_IDX[mat]
            for loop, (_, uv) in zip(f.loops, corners):
                loop[uv_layer].uv = uv
        except ValueError:
            pass

    def add_prism(
        self,
        pts_xy: list[tuple[float, float]],
        z0: float,
        z1: float,
        mat: str,
        bucket: str = "chunky",
        matrix: Matrix | None = None,
    ) -> None:
        bm = self._bm(bucket)
        n = len(pts_xy)
        bot = [bm.verts.new(Vector((x, y, z0))) for x, y in pts_xy]
        top = [bm.verts.new(Vector((x, y, z1))) for x, y in pts_xy]
        if matrix is not None:
            for v in bot + top:
                v.co = matrix @ v.co
        faces = []
        try:
            faces.append(bm.faces.new(list(reversed(bot))))
        except ValueError:
            pass
        try:
            faces.append(bm.faces.new(top))
        except ValueError:
            pass
        for i in range(n):
            j = (i + 1) % n
            try:
                faces.append(bm.faces.new([bot[i], bot[j], top[j], top[i]]))
            except ValueError:
                pass
        self._tag_faces(faces, mat)

    def add_tapered_prism(
        self,
        pts_bot: list[tuple[float, float]],
        pts_top: list[tuple[float, float]],
        z0: float,
        z1: float,
        mat: str,
        bucket: str = "chunky",
        matrix: Matrix | None = None,
    ) -> None:
        bm = self._bm(bucket)
        n = len(pts_bot)
        bot = [bm.verts.new(Vector((x, y, z0))) for x, y in pts_bot]
        top = [bm.verts.new(Vector((x, y, z1))) for x, y in pts_top]
        if matrix is not None:
            for v in bot + top:
                v.co = matrix @ v.co
        faces = []
        try:
            faces.append(bm.faces.new(list(reversed(bot))))
        except ValueError:
            pass
        try:
            faces.append(bm.faces.new(top))
        except ValueError:
            pass
        for i in range(n):
            j = (i + 1) % n
            try:
                faces.append(bm.faces.new([bot[i], bot[j], top[j], top[i]]))
            except ValueError:
                pass
        self._tag_faces(faces, mat)

    def add_extrude_yz(
        self,
        pts_yz: list[tuple[float, float]],
        x0: float,
        x1: float,
        mat: str,
        bucket: str = "chunky",
    ) -> None:
        bm = self._bm(bucket)
        n = len(pts_yz)
        v0 = [bm.verts.new(Vector((x0, y, z))) for y, z in pts_yz]
        v1 = [bm.verts.new(Vector((x1, y, z))) for y, z in pts_yz]
        faces = []
        try:
            faces.append(bm.faces.new(list(reversed(v0))))
        except ValueError:
            pass
        try:
            faces.append(bm.faces.new(v1))
        except ValueError:
            pass
        for i in range(n):
            j = (i + 1) % n
            try:
                faces.append(bm.faces.new([v0[i], v0[j], v1[j], v1[i]]))
            except ValueError:
                pass
        self._tag_faces(faces, mat)

    def add_extrude_xz(
        self,
        pts_xz: list[tuple[float, float]],
        y0: float,
        y1: float,
        mat: str,
        bucket: str = "chunky",
    ) -> None:
        bm = self._bm(bucket)
        n = len(pts_xz)
        v0 = [bm.verts.new(Vector((x, y0, z))) for x, z in pts_xz]
        v1 = [bm.verts.new(Vector((x, y1, z))) for x, z in pts_xz]
        faces = []
        try:
            faces.append(bm.faces.new(v0))
        except ValueError:
            pass
        try:
            faces.append(bm.faces.new(list(reversed(v1))))
        except ValueError:
            pass
        for i in range(n):
            j = (i + 1) % n
            try:
                faces.append(bm.faces.new([v0[i], v1[i], v1[j], v0[j]]))
            except ValueError:
                pass
        self._tag_faces(faces, mat)

    def add_cyl(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        r0: float,
        r1: float | None = None,
        mat: str = "orb_hull_dark",
        bucket: str = "frame",
        segs: int = 16,
        cap: bool = True,
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        axis = v1 - v0
        length = axis.length
        if length < 1e-5:
            return
        if r1 is None:
            r1 = r0
        mid = (v0 + v1) * 0.5
        quat = Vector((0.0, 0.0, 1.0)).rotation_difference(axis.normalized())
        m = Matrix.Translation(mid) @ quat.to_matrix().to_4x4()
        bm = self._bm(bucket)
        res = bmesh.ops.create_cone(
            bm, cap_ends=cap, cap_tris=False, segments=segs,
            radius1=r0, radius2=r1, depth=length, matrix=m,
        )
        verts = set(res["verts"])
        faces = [f for f in bm.faces if all(v in verts for v in f.verts)]
        self._tag_faces(faces, mat)

    def add_sphere(
        self,
        center: tuple[float, float, float],
        radius: float,
        mat: str = "orb_hull_white",
        bucket: str = "sculpt",
        subdiv: int = 3,
        scale_xyz: tuple[float, float, float] = (1.0, 1.0, 1.0),
        crinkle_amp: float = 0.0,
        seed: int = 11,
    ) -> None:
        bm = self._bm(bucket)
        res = bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
        verts = res["verts"]
        vset = set(verts)
        faces = [f for f in bm.faces if all(v in vset for v in f.verts)]
        c = Vector(center)
        sx, sy, sz = scale_xyz
        if crinkle_amp > 0.0:
            pts = np.array([[v.co.x, v.co.y, v.co.z] for v in verts], dtype=np.float64)
            nv = eval_fbm_3d(pts * (3.2 / max(radius, 0.1)) + seed, seed=seed, scale=1.0, octaves=3)
            for v, d in zip(verts, nv):
                nrm = v.co.normalized()
                v.co = c + Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz)) + nrm * (float(d) * crinkle_amp)
        else:
            for v in verts:
                v.co = c + Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz))
        self._tag_faces(faces, mat)

    def add_mli_foil_collar(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        radius: float,
        mat: str = "orb_thermal_gold",
        segs_radial: int = 24,
        segs_len: int = 8,
        crinkle: float = 0.022,
        seed: int = 17,
    ) -> None:
        """Builds a realistically crinkled multi-layer insulation (MLI) gold thermal blanket sleeve!"""
        v0, v1 = Vector(p0), Vector(p1)
        axis = v1 - v0
        L = axis.length
        if L < 1e-4:
            return
        u = axis.normalized()
        ref = Vector((0.0, 0.0, 1.0)) if abs(u.z) < 0.9 else Vector((1.0, 0.0, 0.0))
        nx = u.cross(ref).normalized()
        ny = u.cross(nx).normalized()

        bm = self._bm("sculpt")
        rings = []
        raw_pts = []
        for i in range(segs_len + 1):
            t = i / segs_len
            p_axis = v0.lerp(v1, t)
            taper = 1.0 - 0.04 * (2.0 * t - 1.0) ** 2
            for s in range(segs_radial):
                ang = (2.0 * math.pi * s) / segs_radial
                radial = nx * math.cos(ang) + ny * math.sin(ang)
                raw_pts.append(p_axis + radial * (radius * taper))

        pts_arr = np.array([[p.x, p.y, p.z] for p in raw_pts], dtype=np.float64)
        noise = eval_fbm_3d(pts_arr * 5.2 + seed * 3.1, seed=seed, scale=1.0, octaves=3)

        idx = 0
        for i in range(segs_len + 1):
            t = i / segs_len
            # Fade crinkle to 0 at clamped foil ends
            end_mask = math.sin(t * math.pi)
            p_axis = v0.lerp(v1, t)
            ring = []
            for s in range(segs_radial):
                ang = (2.0 * math.pi * s) / segs_radial
                radial = nx * math.cos(ang) + ny * math.sin(ang)
                co = raw_pts[idx] + radial * (float(noise[idx]) * crinkle * (0.35 + 0.65 * end_mask))
                ring.append(bm.verts.new(co))
                idx += 1
            rings.append(ring)

        faces = []
        for i in range(segs_len):
            r0, r1 = rings[i], rings[i + 1]
            for s in range(segs_radial):
                sn = (s + 1) % segs_radial
                try:
                    faces.append(bm.faces.new([r0[s], r0[sn], r1[sn], r1[s]]))
                except ValueError:
                    pass
        try:
            faces.append(bm.faces.new(list(reversed(rings[0]))))
            faces.append(bm.faces.new(rings[-1]))
        except ValueError:
            pass
        self._tag_faces(faces, mat)

    def add_strut(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        w: float,
        h: float | None = None,
        mat: str = "orb_hull_dark",
        bucket: str = "frame",
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        axis = v1 - v0
        length = axis.length
        if length < 1e-5:
            return
        if h is None:
            h = w
        mid = (v0 + v1) * 0.5
        quat = Vector((0.0, 0.0, 1.0)).rotation_difference(axis.normalized())
        m = Matrix.Translation(mid) @ quat.to_matrix().to_4x4() @ Matrix.Diagonal((w, h, length, 1.0))
        bm = self._bm(bucket)
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
        verts = set(res["verts"])
        faces = [f for f in bm.faces if all(v in verts for v in f.verts)]
        self._tag_faces(faces, mat)

    def add_ibeam(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        depth: float = 0.24,
        flange_w: float = 0.16,
        web_t: float = 0.026,
        flange_t: float = 0.030,
        up_hint: tuple[float, float, float] = (0.0, 0.0, 1.0),
        mat: str = "orb_hull_dark",
        bucket: str = "plate",
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        L = d.length
        if L < 1e-5:
            return
        z_ax = d.normalized()
        up = Vector(up_hint)
        if abs(z_ax.dot(up.normalized())) > 0.96:
            up = Vector((1.0, 0.0, 0.0)) if abs(z_ax.x) < 0.8 else Vector((0.0, 1.0, 0.0))
        x_ax = up.cross(z_ax).normalized()
        y_ax = z_ax.cross(x_ax).normalized()
        mid = (v0 + v1) * 0.5
        rot_m = Matrix((
            (x_ax.x, y_ax.x, z_ax.x, 0.0),
            (x_ax.y, y_ax.y, z_ax.y, 0.0),
            (x_ax.z, y_ax.z, z_ax.z, 0.0),
            (0.0,    0.0,    0.0,    1.0),
        ))
        bm = self._bm(bucket)
        web_h = max(0.02, depth - 2.0 * flange_t)
        for off, sz in (
            (Vector((0.0, 0.0, 0.0)), (web_t, web_h, L)),
            (Vector((0.0, +(depth - flange_t) * 0.5, 0.0)), (flange_w, flange_t, L)),
            (Vector((0.0, -(depth - flange_t) * 0.5, 0.0)), (flange_w, flange_t, L)),
        ):
            m = Matrix.Translation(mid + (rot_m @ off)) @ rot_m @ Matrix.Diagonal((sz[0], sz[1], sz[2], 1.0))
            res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
            verts = set(res["verts"])
            faces = [f for f in bm.faces if all(v in verts for v in f.verts)]
            self._tag_faces(faces, mat)

    def add_bolt_row(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        count: int,
        normal: tuple[float, float, float],
        radius: float = 0.018,
        height: float = 0.016,
        mat: str = "orb_hull_dark",
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        n = Vector(normal).normalized()
        for i in range(count):
            t = 0.5 if count == 1 else i / (count - 1)
            c = v0.lerp(v1, t)
            self.add_cyl(tuple(c), tuple(c + n * height), radius, radius, mat=mat, bucket="fine", segs=6)

    def add_hydraulic_ram(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        cyl_r: float = 0.072,
        rod_r: float = 0.040,
        mat_cyl: str = "orb_accent_orange",
        mat_rod: str = "orb_chrome",
        mat_clevis: str = "orb_hull_dark",
    ) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        L = d.length
        if L < 0.05:
            return
        u = d.normalized()
        mid_cyl = v0 + u * (L * 0.55)
        self.add_cyl(tuple(v0), tuple(v0 + u * 0.08), cyl_r * 1.2, cyl_r * 1.2, mat=mat_clevis, bucket="frame", segs=12)
        self.add_cyl(tuple(v0 + u * 0.06), tuple(mid_cyl), cyl_r, cyl_r, mat=mat_cyl, bucket="plate", segs=16)
        self.add_cyl(tuple(mid_cyl), tuple(mid_cyl + u * 0.06), cyl_r * 1.22, cyl_r * 1.12, mat=mat_clevis, bucket="frame", segs=16)
        self.add_cyl(tuple(mid_cyl + u * 0.04), tuple(v1 - u * 0.06), rod_r, rod_r, mat=mat_rod, bucket="frame", segs=14)
        self.add_cyl(tuple(v1 - u * 0.08), tuple(v1), cyl_r * 1.08, cyl_r * 1.08, mat=mat_clevis, bucket="frame", segs=12)

    def add_tube_path(
        self,
        points: list[Vector],
        radius: float,
        mat: str,
        bucket: str = "cable",
        radial_segs: int = 10,
        corrugate_amp: float = 0.0,
        corrugate_freq: float = 0.0,
        cap_ends: bool = True,
    ) -> None:
        if len(points) < 2:
            return
        bm = self._bm(bucket)
        rings = []
        cum_dist = 0.0
        prev_n = None
        for i, p in enumerate(points):
            if i > 0:
                cum_dist += (p - points[i - 1]).length
            if i == 0:
                t = (points[1] - points[0]).normalized()
            elif i == len(points) - 1:
                t = (points[-1] - points[-2]).normalized()
            else:
                t = (points[i + 1] - points[i - 1]).normalized()
            if t.length < 1e-6:
                continue
            if prev_n is None:
                ref = Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.9 else Vector((1.0, 0.0, 0.0))
                n = t.cross(ref).normalized()
            else:
                n = prev_n - t * prev_n.dot(t)
                if n.length < 1e-5:
                    ref = Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.9 else Vector((1.0, 0.0, 0.0))
                    n = t.cross(ref).normalized()
                else:
                    n.normalize()
            b = t.cross(n).normalized()
            prev_n = n
            r = radius
            if corrugate_amp > 0.0 and corrugate_freq > 0.0:
                r = radius + corrugate_amp * math.sin(cum_dist * corrugate_freq * 2.0 * math.pi)
            ring = []
            for s in range(radial_segs):
                ang = (2.0 * math.pi * s) / radial_segs
                co = p + (n * math.cos(ang) + b * math.sin(ang)) * r
                ring.append(bm.verts.new(co))
            rings.append(ring)

        faces = []
        for i in range(len(rings) - 1):
            r0, r1 = rings[i], rings[i + 1]
            for s in range(radial_segs):
                sn = (s + 1) % radial_segs
                try:
                    faces.append(bm.faces.new([r0[s], r0[sn], r1[sn], r1[s]]))
                except ValueError:
                    pass
        if cap_ends and len(rings) >= 2:
            try:
                faces.append(bm.faces.new(list(reversed(rings[0]))))
                faces.append(bm.faces.new(rings[-1]))
            except ValueError:
                pass
        self._tag_faces(faces, mat)

    def add_bezier_hose(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        p2: tuple[float, float, float],
        p3: tuple[float, float, float],
        radius: float = 0.055,
        mat: str = "orb_cable_dark",
        steps: int = 22,
        radial_segs: int = 10,
        corrugate_amp: float = 0.005,
        corrugate_freq: float = 7.5,
        flange_mat: str = "orb_hull_titanium",
    ) -> None:
        """Sweeps a cubic Bezier corrugated aerospace coolant hose with bolted end collars."""
        v0, v1, v2, v3 = Vector(p0), Vector(p1), Vector(p2), Vector(p3)
        pts = []
        for i in range(steps + 1):
            t = i / steps
            u = 1.0 - t
            p = (u**3) * v0 + 3.0 * (u**2) * t * v1 + 3.0 * u * (t**2) * v2 + (t**3) * v3
            pts.append(p)
        self.add_tube_path(
            pts, radius=radius, mat=mat, bucket="cable",
            radial_segs=radial_segs, corrugate_amp=corrugate_amp, corrugate_freq=corrugate_freq,
        )
        # End-coupling hexagonal collars
        if len(pts) >= 2:
            t0 = (pts[1] - pts[0]).normalized()
            t1 = (pts[-1] - pts[-2]).normalized()
            self.add_cyl(tuple(pts[0]), tuple(pts[0] + t0 * (radius * 1.9)), radius * 1.38, radius * 1.32, mat=flange_mat, bucket="fine", segs=10)
            self.add_cyl(tuple(pts[-1] - t1 * (radius * 1.9)), tuple(pts[-1]), radius * 1.32, radius * 1.38, mat=flange_mat, bucket="fine", segs=10)

    def add_stencil_text(
        self,
        text: str,
        origin_xy: tuple[float, float],
        z_top: float,
        pixel_m: float = 0.11,
        mat: str = "orb_accent_hazard",
    ) -> None:
        ox, oy = origin_xy
        cx = ox
        for ch in text.upper():
            glyph = _STENCIL_5X7.get(ch, _STENCIL_5X7[" "])
            for gy, row in enumerate(glyph):
                for gx, bit in enumerate(row):
                    if bit == "1":
                        px = cx + gx * pixel_m
                        py = oy - gy * pixel_m
                        self.add_box((px, py, z_top + 0.004), (pixel_m * 0.94, pixel_m * 0.94, 0.008), mat=mat, bucket="raw")
            cx += 6.2 * pixel_m

    def add_handrail(
        self,
        pts: list[tuple[float, float, float]],
        height: float = 1.04,
        kickplate: bool = True,
        mat_rail: str = "orb_accent_hazard",
        mat_post: str = "orb_hull_dark",
    ) -> None:
        vecs = [Vector(p) for p in pts]
        for i in range(len(vecs) - 1):
            a, b = vecs[i], vecs[i + 1]
            L = (b - a).length
            if L < 0.05:
                continue
            self.add_cyl(tuple(a + Vector((0, 0, height))), tuple(b + Vector((0, 0, height))), 0.022, 0.022, mat=mat_rail, bucket="frame", segs=10)
            self.add_cyl(tuple(a + Vector((0, 0, height * 0.54))), tuple(b + Vector((0, 0, height * 0.54))), 0.015, 0.015, mat="orb_hull_titanium", bucket="frame", segs=8)
            if kickplate:
                mid = (a + b) * 0.5 + Vector((0, 0, 0.07))
                yaw = math.atan2(b.y - a.y, b.x - a.x)
                pitch = -math.atan2(b.z - a.z, math.hypot(b.x - a.x, b.y - a.y))
                self.add_box(tuple(mid), (L, 0.020, 0.12), mat=mat_rail, bucket="frame", rot=(0.0, pitch, yaw))
            n_posts = max(2, int(math.ceil(L / 1.25)) + 1)
            for k in range(n_posts):
                if i > 0 and k == 0:
                    continue
                p = a.lerp(b, k / (n_posts - 1))
                self.add_cyl(tuple(p), tuple(p + Vector((0, 0, height + 0.02))), 0.022, 0.022, mat=mat_post, bucket="frame", segs=8)
                self.add_box(tuple(p + Vector((0, 0, 0.018))), (0.085, 0.085, 0.036), mat=mat_post, bucket="fine")

    def add_sculpted_cushion(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        rot_z: float = 0.0,
        mat: str = "orb_lounge_fabric",
        subdiv: int = 3,
    ) -> None:
        """Plush sculpted matte-fabric lounge cushion with rounded bolsters and subtle seam stitching."""
        bm = self._bm("sculpt")
        res = bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=0.5)
        verts = res["verts"]
        vset = set(verts)
        faces = [f for f in bm.faces if all(v in vset for v in f.verts)]
        sx, sy, sz = size
        rot_m = Matrix.Rotation(rot_z, 3, "Z")
        c = Vector(center)
        for v in verts:
            # Superellipsoid squircle shaping for realistic tailored aerospace seating cushions!
            x, y, z = v.co.x * 2.0, v.co.y * 2.0, v.co.z * 2.0
            def _sq(val: float, p: float) -> float:
                return math.copysign(abs(val) ** p, val)
            rx = _sq(x, 0.62) * sx * 0.5
            ry = _sq(y, 0.64) * sy * 0.5
            rz = _sq(z, 0.72) * sz * 0.5
            # Subtle central tuft seam indentation
            rz -= 0.012 * math.exp(-((rx / max(sx * 0.14, 0.05)) ** 2)) * (1.0 if z > 0 else 0.0)
            v.co = c + (rot_m @ Vector((rx, ry, rz)))
        self._tag_faces(faces, mat)

    def add_beacon_pod(
        self,
        pos: tuple[float, float, float],
        facing: tuple[float, float, float] = (0.0, 0.0, 1.0),
        mat_emissive: str = "orb_emissive_amber",
        scale: float = 1.0,
    ) -> None:
        c = Vector(pos)
        n = Vector(facing).normalized()
        self.add_cyl(tuple(c), tuple(c + n * (0.08 * scale)), 0.14 * scale, 0.11 * scale, mat="orb_hull_dark", bucket="frame", segs=12)
        self.add_cyl(tuple(c + n * (0.07 * scale)), tuple(c + n * (0.11 * scale)), 0.11 * scale, 0.11 * scale, mat="orb_accent_hazard", bucket="fine", segs=12)
        self.add_cyl(tuple(c + n * (0.10 * scale)), tuple(c + n * (0.24 * scale)), 0.085 * scale, 0.070 * scale, mat=mat_emissive, bucket="raw", segs=14)
        self.add_cyl(tuple(c + n * (0.23 * scale)), tuple(c + n * (0.26 * scale)), 0.088 * scale, 0.065 * scale, mat="orb_hull_dark", bucket="fine", segs=12)

    # -- Finalize Mesh: Multi-Step Bevels, Weighted Normals, Preserved UI/Pad UVs, Wear, Collision --
    def _apply_mod(self, obj, mod_type: str, **kwargs) -> None:
        mod = obj.modifiers.new(name=mod_type, type=mod_type)
        for k, v in kwargs.items():
            setattr(mod, k, v)
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)

    def _project_uvs(self, mesh: bpy.types.Mesh) -> None:
        bm = bmesh.new()
        bm.from_mesh(mesh)
        uv_layer = bm.loops.layers.uv.verify()
        pad_mat_indices = {
            i for i, m in enumerate(mesh.materials)
            if m is not None and m.name.endswith("orb_pad_surface")
        }
        ui_mat_indices = {
            i for i, m in enumerate(mesh.materials)
            if m is not None and ("orb_ui_screen_" in m.name)
        }
        pad_span = self.pad_uv_span or 12.0
        pad_half = pad_span * 0.5

        for f in bm.faces:
            if f.material_index in ui_mat_indices:
                # Preserve exact [0..1]x[0..1] UI screen UVs set in add_ui_screen()!
                continue
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            if f.material_index in pad_mat_indices and az >= ax and az >= ay:
                for l in f.loops:
                    c = l.vert.co
                    u = (c.x + pad_half) / pad_span
                    v = (c.y + pad_half) / pad_span
                    l[uv_layer].uv = (u, v)
            else:
                for l in f.loops:
                    c = l.vert.co
                    if az >= ax and az >= ay:
                        l[uv_layer].uv = (c.x, c.y)
                    elif ax >= ay:
                        l[uv_layer].uv = (c.y * (1.0 if n.x >= 0 else -1.0), c.z)
                    else:
                        l[uv_layer].uv = (c.x * (1.0 if n.y >= 0 else -1.0), c.z)
        bm.to_mesh(mesh)
        bm.free()

    def _bake_wear_fast(self, mesh: bpy.types.Mesh) -> None:
        n_verts = len(mesh.vertices)
        if n_verts == 0:
            return
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bm.verts.ensure_lookup_table()
        wear_r = np.zeros(n_verts, dtype=np.float32)
        wear_g = np.zeros(n_verts, dtype=np.float32)
        for v in bm.verts:
            convex = 0.0
            concave = 0.0
            for e in v.link_edges:
                if len(e.link_faces) == 2:
                    f0, f1 = e.link_faces[0], e.link_faces[1]
                    dot_n = max(-1.0, min(1.0, f0.normal.dot(f1.normal)))
                    if dot_n < 0.96:
                        ang = math.acos(dot_n)
                        delta = f1.calc_center_median() - f0.calc_center_median()
                        val = min(1.0, (ang - 0.25) / 1.1)
                        if f0.normal.dot(delta) < 0.0:
                            if val > convex:
                                convex = val
                        else:
                            if val > concave:
                                concave = val
            wear_r[v.index] = convex
            wear_g[v.index] = concave
        bm.free()

        col_attr = mesh.color_attributes.get("Wear")
        if col_attr is None:
            col_attr = mesh.color_attributes.new("Wear", "BYTE_COLOR", "CORNER")
        n_loops = len(mesh.loops)
        loop_verts = np.empty(n_loops, dtype=np.int32)
        mesh.loops.foreach_get("vertex_index", loop_verts)
        rgba = np.ones((n_loops, 4), dtype=np.float32)
        rgba[:, 0] = wear_r[loop_verts]
        rgba[:, 1] = wear_g[loop_verts]
        rgba[:, 2] = 0.0
        col_attr.data.foreach_set("color", rgba.reshape(-1))

    def finish(
        self,
        archetype: str = "concord",
        interior: bool = False,
    ) -> tuple[bpy.types.Object, bpy.types.Object | None]:
        bucket_objs = []
        mats = [get_orb_material(s, archetype=archetype, interior=interior) for s in ORB_SLOTS]

        for kind, bm in sorted(self.buckets.items()):
            if len(bm.verts) == 0:
                bm.free()
                continue
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            mesh = bpy.data.meshes.new(f"{self.name}_{kind}")
            bm.to_mesh(mesh)
            bm.free()
            for m in mats:
                mesh.materials.append(m)
            obj = bpy.data.objects.new(mesh.name, mesh)
            bpy.context.scene.collection.objects.link(obj)

            width, segs, angle = ORB_BUCKETS[kind]
            if width > 0.0:
                self._apply_mod(
                    obj, "BEVEL",
                    width=width, segments=segs, limit_method="ANGLE",
                    angle_limit=math.radians(angle), use_clamp_overlap=True, harden_normals=False,
                )
            obj.data.shade_smooth()
            if kind not in ("sculpt", "cable"):
                try:
                    obj.data.set_sharp_from_angle(angle=math.radians(angle if width == 0.0 else max(angle, 44.0)))
                except Exception:
                    pass
                self._apply_mod(obj, "WEIGHTED_NORMAL", keep_sharp=True, weight=65, mode="FACE_AREA")
            bucket_objs.append(obj)

        self.buckets.clear()
        if not bucket_objs:
            raise RuntimeError(f"OrbitalBuilder '{self.name}' produced zero geometry")

        bpy.ops.object.select_all(action="DESELECT")
        for o in bucket_objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = bucket_objs[0]
        if len(bucket_objs) > 1:
            bpy.ops.object.join()
        obj = bpy.context.view_layer.objects.active
        obj.name = self.name
        obj.data.name = self.name
        bpy.ops.object.material_slot_remove_unused()

        self._project_uvs(obj.data)
        self._bake_wear_fast(obj.data)
        obj.data.calc_loop_triangles()

        col_obj = None
        if self.colliders:
            cbm = bmesh.new()
            for col in self.colliders:
                cverts = [cbm.verts.new(Vector(p)) for p in col["pts"]]
                for fidx in col["faces"]:
                    try:
                        cbm.faces.new([cverts[i] for i in fidx])
                    except ValueError:
                        pass
            bmesh.ops.recalc_face_normals(cbm, faces=cbm.faces)
            cmesh = bpy.data.meshes.new(f"{self.name}_c")
            cbm.to_mesh(cmesh)
            cbm.free()
            col_obj = bpy.data.objects.new(f"{self.name}_c", cmesh)
            bpy.context.scene.collection.objects.link(col_obj)

        return obj, col_obj


# ===========================================================================
# CATEGORY 1: Orbital Superstructure, Truss & Drydock Exterior (9 parts)
# ===========================================================================

def _build_truss_spine_8m(b: OrbitalBuilder) -> None:
    """Open tubular aerospace lattice spine segment (8.0m X) w/ gusset nodes, pressurized tube, MLI foil & lines."""
    half_x = 4.0
    hy, hz = 1.65, 1.65
    # 4 Longitudinal main aerospace alloy tubular chords
    for sy in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            b.add_cyl((-half_x, sy * hy, sz * hz), (+half_x, sy * hy, sz * hz), 0.145, 0.145, mat="orb_hull_titanium", bucket="frame", segs=16)

    # 5 Square structural bulkhead bays along X = -4, -2, 0, +2, +4 with bolted corner gusset nodes!
    bay_xs = (-4.0, -2.0, 0.0, +2.0, +4.0)
    for bx in bay_xs:
        is_end = abs(bx) > 3.5
        r_ring = 0.115 if is_end else 0.088
        for sy in (-1.0, 1.0):
            b.add_cyl((bx, sy * hy, -hz), (bx, sy * hy, +hz), r_ring, r_ring, mat="orb_hull_dark", bucket="frame", segs=12)
        for sz in (-1.0, 1.0):
            b.add_cyl((bx, -hy, sz * hz), (bx, +hy, sz * hz), r_ring, r_ring, mat="orb_hull_dark", bucket="frame", segs=12)
        # Bolted corner gusset spheres + flanged collars
        for sy in (-1.0, 1.0):
            for sz in (-1.0, 1.0):
                b.add_box((bx, sy * hy, sz * hz), (0.38 if is_end else 0.28, 0.34, 0.34), mat="orb_hull_dark", bucket="plate")
                b.add_bolt_row((bx - 0.10, sy * (hy + 0.17), sz * (hz - 0.08)), (bx + 0.10, sy * (hy + 0.17), sz * (hz + 0.08)), 3, (0, sy, 0), radius=0.022)

    # Triangulated tubular X-bracing diagonals on all 4 faces of every 2m bay!
    for i in range(4):
        x0, x1 = bay_xs[i], bay_xs[i + 1]
        flip = 1.0 if i % 2 == 0 else -1.0
        for sy in (-1.0, 1.0):
            b.add_cyl((x0, sy * hy, -hz * flip), (x1, sy * hy, +hz * flip), 0.068, 0.068, mat="orb_hull_titanium", bucket="frame", segs=10)
            b.add_cyl((x0, sy * hy, +hz * flip), (x1, sy * hy, -hz * flip), 0.050, 0.050, mat="orb_hull_dark", bucket="frame", segs=10)
        for sz in (-1.0, 1.0):
            b.add_cyl((x0, -hy * flip, sz * hz), (x1, +hy * flip, sz * hz), 0.068, 0.068, mat="orb_hull_titanium", bucket="frame", segs=10)
            b.add_cyl((x0, +hy * flip, sz * hz), (x1, -hy * flip, sz * hz), 0.050, 0.050, mat="orb_hull_dark", bucket="frame", segs=10)

    # Central pressurized personnel/utility transfer tunnel (R = 0.92m) running through spine core!
    b.add_cyl((-half_x, 0.0, 0.0), (+half_x, 0.0, 0.0), 0.92, 0.92, mat="orb_hull_white", bucket="plate", segs=24)
    # Clamped aerospace ring ribs & crinkled gold MLI thermal foil sleeves around the pressurized core!
    for rx in (-3.6, -1.8, 0.0, +1.8, +3.6):
        b.add_cyl((rx - 0.14, 0.0, 0.0), (rx + 0.14, 0.0, 0.0), 1.04, 1.04, mat="orb_hull_dark", bucket="plate", segs=24)
        b.add_cyl((rx - 0.05, 0.0, 0.0), (rx + 0.05, 0.0, 0.0), 1.08, 1.08, mat="orb_accent_primary", bucket="fine", segs=24)
    b.add_mli_foil_collar((-3.40, 0.0, 0.0), (-2.00, 0.0, 0.0), radius=0.96, mat="orb_thermal_gold", seed=11)
    b.add_mli_foil_collar((+2.00, 0.0, 0.0), (+3.40, 0.0, 0.0), radius=0.96, mat="orb_thermal_gold", seed=23)

    # External cryogenic fuel & power conduits + yellow EVA maintenance grab-rails along spine!
    for y_off, z_off, rad, m in (
        (+1.18, +0.42, 0.085, "orb_accent_orange"),
        (+1.18, -0.42, 0.075, "orb_hull_titanium"),
        (-1.18, +0.42, 0.085, "orb_cable_dark"),
        (-1.18, -0.42, 0.075, "orb_accent_hazard"),
    ):
        b.add_cyl((-half_x, y_off, z_off), (+half_x, y_off, z_off), rad, rad, mat=m, bucket="frame", segs=12)
        for bx in (-3.0, -1.0, +1.0, +3.0):
            b.add_box((bx, y_off * 0.92, z_off), (0.14, 0.28, 0.22), mat="orb_hull_dark", bucket="fine")

    # Dorsal EVA handrail catwalk & glowing cyan navigation strips
    b.add_box((0.0, 0.0, hz + 0.08), (7.80, 0.72, 0.07), mat="orb_deck_grate", bucket="frame")
    for sy in (-1.0, 1.0):
        b.add_cyl((-3.8, sy * 0.36, hz + 0.26), (+3.8, sy * 0.36, hz + 0.26), 0.022, 0.022, mat="orb_accent_hazard", bucket="frame", segs=8)
        b.add_box((0.0, sy * (hy + 0.14), 0.0), (6.40, 0.04, 0.09), mat="orb_emissive_cyan", bucket="raw")

    b.add_socket("end_west", (-4.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("end_east", (+4.0, 0.0, 0.0), (+1.0, 0.0, 0.0), "wall_edge")
    b.add_collider_box((0.0, 0.0, 0.0), (8.0, 3.5, 3.5))


def _build_hub_octagonal_8m(b: OrbitalBuilder) -> None:
    """Heavy pressurized 8-port central station core hub (8m x 8m x 7.2m) w/ bolted plating, MLI foil & docking rings."""
    # Main chamfered octagonal pressurized core hull (Z = -3.6..+3.6)
    b.add_tapered_prism(oct_pts(3.65, 1.50), oct_pts(4.05, 1.68), -3.60, -2.55, mat="orb_hull_dark", bucket="chunky")
    b.add_prism(oct_pts(4.05, 1.68), -2.55, +2.55, mat="orb_hull_white", bucket="chunky")
    b.add_tapered_prism(oct_pts(4.05, 1.68), oct_pts(3.65, 1.50), +2.55, +3.60, mat="orb_hull_dark", bucket="chunky")

    # Layered faceted ceramic armor plates + faction accent collar around mid-waist
    b.add_prism(oct_pts(4.16, 1.72), -0.46, +0.46, mat="orb_hull_titanium", bucket="plate")
    b.add_prism(oct_pts(4.20, 1.74), -0.16, +0.16, mat="orb_accent_primary", bucket="plate")

    # 8 Heavy vertical corner structural buttress fins with bolt rows & status strips
    for k in range(8):
        ang = k * (math.pi / 4.0) + math.pi / 8.0
        nx, ny = math.cos(ang), math.sin(ang)
        px, py = nx * 3.88, ny * 3.88
        b.add_box((px, py, 0.0), (0.52, 0.62, 6.20), mat="orb_hull_dark", bucket="chunky", rot=(0, 0, ang))
        b.add_box((nx * 4.16, ny * 4.16, 0.0), (0.14, 0.16, 5.40), mat="orb_hull_titanium", bucket="plate", rot=(0, 0, ang))
        # Diagonal recessed gold MLI thermal blankets on the 4 diagonal 45-deg facets!
        if k % 2 == 0:
            # Glowing observation slit windows on diagonal faces!
            for wz in (-1.45, +1.45):
                b.add_box((nx * 3.92, ny * 3.92, wz), (0.34, 1.65, 0.68), mat="orb_hull_dark", bucket="frame", rot=(0, 0, ang))
                b.add_box((nx * 4.08, ny * 4.08, wz), (0.06, 1.42, 0.46), mat="orb_emissive_warm", bucket="raw", rot=(0, 0, ang))
            # Crinkled MLI foil radiator panel box
            b.add_mli_foil_collar((nx * 3.72, ny * 3.72, -0.95), (nx * 3.72, ny * 3.72, +0.95), radius=0.44, mat="orb_thermal_gold", seed=30 + k)

    # 4 Heavy Cardinal Docking Collar Ports (+/-X, +/-Y at Z = 0)
    for dx, dy, yaw in ((1, 0, 0), (-1, 0, math.pi), (0, 1, math.pi * 0.5), (0, -1, -math.pi * 0.5)):
        p_in = (dx * 3.75, dy * 3.75, 0.0)
        p_out = (dx * 4.45, dy * 4.45, 0.0)
        b.add_cyl(p_in, p_out, 1.88, 1.72, mat="orb_hull_dark", bucket="chunky", segs=24)
        b.add_cyl((dx * 4.25, dy * 4.25, 0.0), (dx * 4.55, dy * 4.55, 0.0), 1.62, 1.56, mat="orb_hull_titanium", bucket="plate", segs=24)
        b.add_cyl((dx * 4.42, dy * 4.42, 0.0), (dx * 4.58, dy * 4.58, 0.0), 1.38, 1.38, mat="orb_accent_hazard", bucket="fine", segs=24)
        b.add_cyl((dx * 4.52, dy * 4.52, 0.0), (dx * 4.60, dy * 4.60, 0.0), 1.24, 1.24, mat="orb_hull_dark", bucket="plate", segs=24)
        # 4 Docking capture alignment petals & cyan guide LEDs around each port
        for p_ang in (0.0, math.pi * 0.5, math.pi, math.pi * 1.5):
            perp_x = -dy * math.cos(p_ang)
            perp_y = dx * math.cos(p_ang)
            pz = math.sin(p_ang)
            b.add_box((dx * 4.48 + perp_x * 1.66, dy * 4.48 + perp_y * 1.66, pz * 1.66), (0.42, 0.22, 0.22), mat="orb_hull_titanium", bucket="frame", rot=(0, 0, yaw))
            b.add_box((dx * 4.62 + perp_x * 1.50, dy * 4.62 + perp_y * 1.50, pz * 1.50), (0.08, 0.14, 0.14), mat="orb_emissive_cyan", bucket="raw", rot=(0, 0, yaw))

    # Top & Bottom Polar Vertical Docking/Spire Ports (Z = +3.6 & -3.6)
    for sz in (-1.0, 1.0):
        b.add_cyl((0.0, 0.0, sz * 3.40), (0.0, 0.0, sz * 3.92), 2.35, 2.10, mat="orb_hull_titanium", bucket="chunky", segs=24)
        b.add_cyl((0.0, 0.0, sz * 3.85), (0.0, 0.0, sz * 4.02), 1.85, 1.85, mat="orb_accent_hazard", bucket="fine", segs=24)
        # 4 Aviation strobe beacons around polar crown
        for ang in (0.0, math.pi * 0.5, math.pi, math.pi * 1.5):
            b.add_beacon_pod((math.cos(ang) * 3.15, math.sin(ang) * 3.15, sz * 3.45), (0, 0, sz), mat_emissive="orb_emissive_red" if sz > 0 else "orb_emissive_amber", scale=0.85)

    b.add_socket("port_n", (0.0, 4.5, 0.0), (0.0, 1.0, 0.0), "wall_edge")
    b.add_socket("port_s", (0.0, -4.5, 0.0), (0.0, -1.0, 0.0), "wall_edge")
    b.add_socket("port_e", (4.5, 0.0, 0.0), (1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("port_w", (-4.5, 0.0, 0.0), (-1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("port_top", (0.0, 0.0, 3.95), (0.0, 0.0, 1.0), "tier")
    b.add_socket("port_bot", (0.0, 0.0, -3.95), (0.0, 0.0, -1.0), "tier")
    b.add_collider_box((0.0, 0.0, 0.0), (8.2, 8.2, 7.6))


def _build_hab_ring_sector_12m(b: OrbitalBuilder) -> None:
    """Curved 30-deg pressurized habitat ring arc segment (R_mid=23.0m, 12 instances = seamless 46m ring!).

    Local origin sits at the center of the arc chord (R_mid shifted to Y=0) OR wait:
    To make composing a seamless 12-segment ring super clean AND make the studio catalogue
    frame the curved arc cleanly centered at (0,0,0), we center the arc around local (0, 0, 0)
    with curvature radius R_MID = 23.0m (center of curvature at Y = -23.0m), spanning theta in [-15°, +15°]!
    Then placing 12 instances around a ring center C at radius R=23.0m is just:
      pos = C + (R * sin(a), R * cos(a), 0), rot_z = -a  for a = k * 30°!
    """
    r_mid = 23.0
    half_ang = math.radians(15.0)
    segs = 12  # Smooth high-poly 30-deg curvature!

    def ring_pt(r: float, ang: float, z: float) -> Vector:
        # Center of curvature at (0, -r_mid, 0), so at ang=0, r=r_mid -> (0, 0, z)!
        return Vector((r * math.sin(ang), r * math.cos(ang) - r_mid, z))

    # Cross-section of pressurized chamfered octagonal habitat torus (dr from r_mid, z from 0)
    # Outer hull faces +Y (radial outward), inner viewport & hull faces -Y (radial inward toward hub)
    hull_prof = [
        (-2.60, -2.05), (+2.60, -2.05),
        (+3.25, -1.35), (+3.25, +1.35),
        (+2.60, +2.05), (-2.60, +2.05),
        (-3.25, +1.35), (-3.25, -1.35),
    ]
    bm_hull = b._bm("chunky")
    rings = []
    for i in range(segs + 1):
        ang = -half_ang + (2.0 * half_ang * i) / segs
        rverts = [bm_hull.verts.new(ring_pt(r_mid + dr, ang, z)) for dr, z in hull_prof]
        rings.append(rverts)
    faces = []
    for i in range(segs):
        r0, r1 = rings[i], rings[i + 1]
        n = len(hull_prof)
        for k in range(n):
            kn = (k + 1) % n
            try:
                faces.append(bm_hull.faces.new([r0[k], r0[kn], r1[kn], r1[k]]))
            except ValueError:
                pass
    try:
        faces.append(bm_hull.faces.new(list(reversed(rings[0]))))
        faces.append(bm_hull.faces.new(rings[-1]))
    except ValueError:
        pass
    b._tag_faces(faces, "orb_hull_white")

    # Recessed glowing panoramic habitat viewport ribbons along BOTH inner & outer faces!
    for radial_sign in (-1.0, 1.0):
        r_face = r_mid + radial_sign * 3.26
        r_glass = r_mid + radial_sign * 3.31
        for i in range(segs):
            a0 = -half_ang + (2.0 * half_ang * i) / segs
            a1 = -half_ang + (2.0 * half_ang * (i + 1)) / segs
            am = 0.5 * (a0 + a1)
            chord = (ring_pt(r_face, a1, 0) - ring_pt(r_face, a0, 0)).length
            # Dark chamfered window bezel & warm illuminated habitat deck strip!
            for wz, wh, wmat in ((+0.52, 0.56, "orb_emissive_warm"), (-0.52, 0.44, "orb_emissive_warm")):
                p_bez = ring_pt(r_face, am, wz)
                b.add_box(tuple(p_bez), (chord * 0.90, 0.14, wh + 0.16), mat="orb_hull_dark", bucket="frame", rot=(0, 0, -am))
                # Lit deck interior strip (skip occasional bay for realistic lived-in rhythm!)
                em_m = wmat if (i % 4 != 2 or wz > 0) else "orb_hull_dark"
                p_gl = ring_pt(r_glass, am, wz)
                b.add_box(tuple(p_gl), (chord * 0.80, 0.06, wh), mat=em_m, bucket="raw", rot=(0, 0, -am))
            # Accent faction stripe along beltline (Z = 0.0)
            p_belt = ring_pt(r_mid + radial_sign * 3.30, am, 0.0)
            b.add_box(tuple(p_belt), (chord * 0.96, 0.10, 0.24), mat="orb_accent_primary", bucket="plate", rot=(0, 0, -am))

    # 5 Massive External Structural Collar Ribs (every 7.5 deg) gripping the habitat torus!
    for k in range(5):
        ang = -half_ang + (2.0 * half_ang * k) / 4.0
        is_joint = (k == 0 or k == 4)
        thick = 0.52 if is_joint else 0.36
        # Collar frame around full torus cross-section
        for dr, z, sx, sy, sz in (
            (0.0, +2.16, thick, 5.45, 0.36),
            (0.0, -2.16, thick, 5.45, 0.36),
            (+3.36, 0.0, thick, 0.38, 3.10),
            (-3.36, 0.0, thick, 0.38, 3.10),
        ):
            p = ring_pt(r_mid + dr, ang, z)
            b.add_box(tuple(p), (sx, sy, sz), mat="orb_hull_dark" if is_joint else "orb_hull_titanium", bucket="chunky", rot=(0, 0, -ang))
        # Diagonal chamfer gussets connecting top/bottom to outer/inner ribs
        for rs in (-1.0, 1.0):
            for zs in (-1.0, 1.0):
                p0 = ring_pt(r_mid + rs * 2.55, ang, zs * 2.15)
                p1 = ring_pt(r_mid + rs * 3.36, ang, zs * 1.42)
                b.add_strut(tuple(p0), tuple(p1), w=thick * 0.92, h=0.34, mat="orb_hull_dark", bucket="plate")
        # Gold MLI thermal expansion bellows at end joints + cyan nav strip
        if is_joint:
            p_nav = ring_pt(r_mid + 3.56, ang, 0.0)
            b.add_box(tuple(p_nav), (0.14, 0.12, 1.85), mat="orb_emissive_cyan", bucket="raw", rot=(0, 0, -ang))

    # Dorsal Aerospace Spine Truss & Thermal Radiator Louver Fins riding on top of ring (Z = +2.35..+3.55)!
    for k in range(3):
        ang = -half_ang * 0.65 + (half_ang * 1.30 * k) / 2.0
        p_base = ring_pt(r_mid, ang, +2.25)
        b.add_box(tuple(p_base), (2.45, 1.45, 0.42), mat="orb_hull_dark", bucket="plate", rot=(0, 0, -ang))
        # Thermal gold collar & heat-rejection louver fins
        b.add_mli_foil_collar(tuple(ring_pt(r_mid - 1.1, ang, +2.55)), tuple(ring_pt(r_mid + 1.1, ang, +2.55)), radius=0.26, mat="orb_thermal_gold", seed=40 + k)
        for fin in (-0.85, -0.42, 0.0, +0.42, +0.85):
            pf = ring_pt(r_mid + fin, ang, +3.05)
            b.add_box(tuple(pf), (1.85, 0.06, 0.72), mat="orb_hull_titanium", bucket="frame", rot=(0, 0, -ang))
            pf_e = ring_pt(r_mid + fin, ang, +3.42)
            b.add_box(tuple(pf_e), (1.80, 0.04, 0.06), mat="orb_emissive_radiator", bucket="raw", rot=(0, 0, -ang))

    # Ventral structural keel rail & cyan beacon nodes underneath ring (Z = -2.45)
    for k in (-1, 0, 1):
        ang = k * math.radians(9.0)
        b.add_beacon_pod(tuple(ring_pt(r_mid, ang, -2.25)), (0, 0, -1), mat_emissive="orb_emissive_cyan", scale=0.9)

    b.add_socket("arc_west", tuple(ring_pt(r_mid, -half_ang, 0.0)), (-math.cos(half_ang), -math.sin(half_ang), 0.0), "wall_edge")
    b.add_socket("arc_east", tuple(ring_pt(r_mid, +half_ang, 0.0)), (+math.cos(half_ang), -math.sin(half_ang), 0.0), "wall_edge")
    b.add_collider_box((0.0, 0.0, 0.0), (12.0, 6.8, 5.6))


def _build_drydock_cage_rib_12m(b: OrbitalBuilder) -> None:
    """Massive open-frame orbital ship-repair drydock gantry arch (14m span x 11m tall) w/ robotic welding arm & floods!"""
    # Arch spans Y in [-7.8, +7.8] (inner clear ship bay Y in [-6.4, +6.4], Z in [0.6, 9.6]), X depth = 3.2m
    hy_in, hy_out = 6.45, 7.85
    z_bot, z_knee, z_top = 0.0, 8.20, 10.60
    hx = 1.15

    # Heavy twin lower docking keel cradle pedestals (Z = 0..1.4) + magnetic clamp beds
    for sy in (-1.0, 1.0):
        b.add_box((0.0, sy * 7.15, 0.70), (2.80, 2.20, 1.40), mat="orb_hull_dark", bucket="chunky")
        b.add_box((0.0, sy * 6.35, 1.45), (2.50, 0.72, 0.28), mat="orb_accent_hazard", bucket="plate")
        # Vertical open-frame lattice tower columns (Z = 1.4..8.2)
        for sx in (-1.0, 1.0):
            for cy in (hy_in, hy_out):
                b.add_cyl((sx * hx, sy * cy, 1.2), (sx * hx, sy * cy, z_knee), 0.145, 0.145, mat="orb_hull_titanium", bucket="frame", segs=14)
        # Cross-braced lattice struts climbing both legs!
        z_levels = [1.4, 3.1, 4.8, 6.5, 8.2]
        for i in range(len(z_levels) - 1):
            z0, z1 = z_levels[i], z_levels[i + 1]
            for sx in (-1.0, 1.0):
                b.add_cyl((sx * hx, sy * hy_in, z0), (sx * hx, sy * hy_out, z0), 0.085, 0.085, mat="orb_hull_dark", bucket="frame", segs=10)
                b.add_cyl((sx * hx, sy * hy_in, z0), (sx * hx, sy * hy_out, z1), 0.072, 0.072, mat="orb_hull_titanium", bucket="frame", segs=10)
                b.add_cyl((sx * hx, sy * hy_out, z0), (sx * hx, sy * hy_in, z1), 0.055, 0.055, mat="orb_hull_dark", bucket="frame", segs=10)
            for cy in (hy_in, hy_out):
                b.add_cyl((-hx, sy * cy, z0), (+hx, sy * cy, z1), 0.068, 0.068, mat="orb_hull_dark", bucket="frame", segs=10)
                b.add_cyl((+hx, sy * cy, z0), (-hx, sy * cy, z1), 0.068, 0.068, mat="orb_hull_dark", bucket="frame", segs=10)
        # Mid-height cantilevered maintenance catwalk & handrails inside the drydock!
        b.add_box((0.0, sy * 5.80, 4.80), (3.10, 1.15, 0.16), mat="orb_deck_grate", bucket="frame")
        b.add_handrail([(-1.50, sy * 5.28, 4.88), (+1.50, sy * 5.28, 4.88)], height=1.02, mat_rail="orb_accent_hazard")

        # Massive diagonal chamfered haunch knee connecting leg to overhead gantry bridge
        for sx in (-1.0, 1.0):
            b.add_cyl((sx * hx, sy * hy_out, z_knee), (sx * hx, sy * 4.40, z_top), 0.155, 0.155, mat="orb_hull_titanium", bucket="frame", segs=14)
            b.add_cyl((sx * hx, sy * hy_in, z_knee - 0.5), (sx * hx, sy * 4.90, z_top - 1.25), 0.145, 0.145, mat="orb_hull_dark", bucket="frame", segs=14)
            b.add_cyl((sx * hx, sy * hy_out, z_knee), (sx * hx, sy * 4.90, z_top - 1.25), 0.080, 0.080, mat="orb_hull_titanium", bucket="frame", segs=10)
        # Armored crane gusset plates at knees + high-intensity amber/warm work floodlight banks!
        b.add_box((0.0, sy * 6.90, z_knee + 0.15), (2.55, 1.75, 1.15), mat="orb_hull_white", bucket="chunky")
        b.add_box((0.0, sy * 5.75, z_knee - 0.25), (2.10, 0.42, 0.55), mat="orb_hull_dark", bucket="plate", rot=(sy * 0.48, 0, 0))
        b.add_box((0.0, sy * 5.54, z_knee - 0.36), (1.82, 0.10, 0.34), mat="orb_emissive_warm", bucket="raw", rot=(sy * 0.48, 0, 0))
        # Red aviation obstruction strobe on outer upper shoulder
        b.add_beacon_pod((0.0, sy * 7.65, z_knee + 0.75), (0, 0, 1), mat_emissive="orb_emissive_red", scale=1.1)

    # Overhead Horizontal Gantry Bridge Truss (Y in [-4.9, +4.9], Z in [9.35, 10.60])
    for sx in (-1.0, 1.0):
        for cz in (z_top - 1.25, z_top):
            b.add_cyl((sx * hx, -4.90, cz), (sx * hx, +4.90, cz), 0.15, 0.15, mat="orb_hull_titanium", bucket="frame", segs=14)
    y_bays = [-4.8, -3.2, -1.6, 0.0, +1.6, +3.2, +4.8]
    for i in range(len(y_bays) - 1):
        y0, y1 = y_bays[i], y_bays[i + 1]
        for sx in (-1.0, 1.0):
            b.add_cyl((sx * hx, y0, z_top - 1.25), (sx * hx, y0, z_top), 0.085, 0.085, mat="orb_hull_dark", bucket="frame", segs=10)
            b.add_cyl((sx * hx, y0, z_top - 1.25), (sx * hx, y1, z_top), 0.072, 0.072, mat="orb_hull_titanium", bucket="frame", segs=10)
            b.add_cyl((sx * hx, y0, z_top), (sx * hx, y1, z_top - 1.25), 0.055, 0.055, mat="orb_hull_dark", bucket="frame", segs=10)
    # Overhead traveling gantry trolley carriage + down-facing floodlight bar
    b.add_box((0.0, 0.0, z_top - 1.38), (2.55, 2.40, 0.42), mat="orb_accent_primary", bucket="plate")
    b.add_box((0.0, 0.0, z_top - 1.62), (1.80, 1.20, 0.10), mat="orb_emissive_warm", bucket="raw")

    # HERO ARTICULATED ROBOTIC WELDING & SHIP-REPAIR MANIPULATOR ARM (mounted on +Y side at Z=5.8m, reaching inward!)
    # Rotary turret shoulder on +Y inner tower
    sh = Vector((0.0, 5.95, 6.20))
    el = Vector((0.45, 3.15, 7.25))
    wr = Vector((0.85, 1.35, 5.45))
    tip = Vector((0.95, 0.55, 4.95))
    b.add_cyl((0.0, 6.45, 6.20), (0.0, 5.70, 6.20), 0.58, 0.48, mat="orb_hull_dark", bucket="plate", segs=18)
    b.add_mli_foil_collar((0.0, 6.18, 6.20), (0.0, 5.82, 6.20), radius=0.52, mat="orb_thermal_gold", seed=61)
    # Upper boom arm (twin parallel aerospace struts + orange hydraulic actuator ram!)
    for ox in (-0.18, +0.18):
        b.add_strut(tuple(sh + Vector((ox, 0, 0))), tuple(el + Vector((ox, 0, 0))), w=0.14, h=0.20, mat="orb_accent_hazard", bucket="plate")
    b.add_hydraulic_ram(tuple(sh + Vector((0, 0, -0.45))), tuple(sh.lerp(el, 0.62) + Vector((0, 0, -0.18))), cyl_r=0.085, rod_r=0.048)
    # Elbow rotary servo drum
    b.add_cyl(tuple(el + Vector((-0.34, 0, 0))), tuple(el + Vector((+0.34, 0, 0))), 0.34, 0.34, mat="orb_hull_dark", bucket="plate", segs=16)
    b.add_cyl(tuple(el + Vector((-0.38, 0, 0))), tuple(el + Vector((+0.38, 0, 0))), 0.22, 0.22, mat="orb_accent_orange", bucket="fine", segs=14)
    # Forearm boom + second hydraulic ram
    b.add_strut(tuple(el), tuple(wr), w=0.22, h=0.22, mat="orb_hull_white", bucket="plate")
    b.add_hydraulic_ram(tuple(el + Vector((0, 0.28, 0.24))), tuple(el.lerp(wr, 0.65) + Vector((0, 0.16, 0.14))), cyl_r=0.070, rod_r=0.038)
    # Multi-axis wrist claw & glowing cyan plasma arc-welder emitter head!
    b.add_sphere(tuple(wr), 0.24, mat="orb_hull_dark", bucket="frame", subdiv=2)
    b.add_cyl(tuple(wr), tuple(tip), 0.14, 0.08, mat="orb_hull_titanium", bucket="frame", segs=12)
    b.add_cyl(tuple(tip), tuple(tip + (tip - wr).normalized() * 0.22), 0.065, 0.035, mat="orb_emissive_cyan", bucket="raw", segs=10)
    # Sweeping Bezier umbilical power & gas hoses draping along the manipulator arm & drydock leg!
    b.add_bezier_hose((0.35, 6.20, 5.65), (0.65, 4.80, 5.10), (0.85, 3.60, 6.55), tuple(el + Vector((0.28, 0, -0.12))), radius=0.055, mat="orb_cable_dark")
    b.add_bezier_hose((0.25, 6.15, 5.35), (0.70, 4.65, 4.70), (0.90, 3.50, 6.15), tuple(el + Vector((0.20, 0, -0.22))), radius=0.042, mat="orb_accent_orange")
    # Opposite (-Y) umbilical refuel boom hose hanging ready for docked hull!
    b.add_bezier_hose((0.0, -6.10, 7.10), (0.20, -4.60, 5.60), (-0.15, -3.50, 4.95), (0.0, -2.90, 5.35), radius=0.068, mat="orb_cable_dark")

    b.add_socket("bay_west", (-1.8, 0.0, 0.0), (-1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("bay_east", (+1.8, 0.0, 0.0), (+1.0, 0.0, 0.0), "wall_edge")
    b.add_collider_box((0.0, -7.1, 5.0), (2.8, 2.2, 10.0))
    b.add_collider_box((0.0, +7.1, 5.0), (2.8, 2.2, 10.0))
    b.add_collider_box((0.0, 0.0, 9.9), (2.8, 12.0, 1.5))


def _build_docking_pad_12m(b: OrbitalBuilder) -> None:
    """External vacuum-rated 12m x 12m sci-fi starship landing & mag-lock pad (make_scifi_pad_material, ZERO 'H'!)."""
    # Deep cantilevered orbital truss under-deck (Z = -2.20..-0.42) so pad floats realistically in space!
    b.add_tapered_prism(oct_pts(4.2, 1.7), oct_pts(6.0, 2.1), -2.20, -0.45, mat="orb_hull_dark", bucket="chunky")
    for k in range(8):
        ang = k * math.pi * 0.25
        nx, ny = math.cos(ang), math.sin(ang)
        b.add_strut((nx * 3.8, ny * 3.8, -2.05), (nx * 5.85, ny * 5.85, -0.45), w=0.28, h=0.32, mat="orb_hull_titanium", bucket="plate")

    # Main beveled octagonal-chamfered armored deck plinth (12m x 12m, Z = -0.48..0.0)
    b.add_prism(oct_pts(6.28, 1.85), -0.48, -0.06, mat="orb_hull_dark", bucket="chunky")
    b.add_prism(oct_pts(6.14, 1.80), -0.06, +0.02, mat="orb_hull_titanium", bucket="plate")

    # Top landing deck slab (12m x 12m) mapped cleanly [0..1]x[0..1] to make_scifi_pad_material() (ZERO 'H'!)
    b.add_box((0.0, 0.0, -0.02), (11.40, 11.40, 0.08), mat="orb_pad_surface", bucket="raw")

    # 3D Beveled Octagonal Mag-Lock Reticle Ring + Recessed Central Exhaust Grate (ZERO 'H'!)
    for k in range(8):
        a0 = k * math.pi * 0.25 + math.pi * 0.125
        a1 = (k + 1) * math.pi * 0.25 + math.pi * 0.125
        p0 = (math.cos(a0) * 4.45, math.sin(a0) * 4.45, 0.03)
        p1 = (math.cos(a1) * 4.45, math.sin(a1) * 4.45, 0.03)
        b.add_strut(p0, p1, w=0.22, h=0.045, mat="orb_accent_hazard", bucket="frame")
        # Mag-lock clamp shoes at each octagon vertex
        mx, my = math.cos(a0) * 4.65, math.sin(a0) * 4.65
        b.add_box((mx, my, 0.09), (0.68, 0.42, 0.16), mat="orb_hull_dark", bucket="plate", rot=(0, 0, a0))
        b.add_box((math.cos(a0) * 4.98, math.sin(a0) * 4.98, 0.11), (0.14, 0.28, 0.10), mat="orb_emissive_cyan", bucket="raw", rot=(0, 0, a0))

    # Central recessed thruster blast-grate well (NOT an 'H' — circular/octagonal louver pit!)
    b.add_cyl((0.0, 0.0, 0.00), (0.0, 0.0, 0.045), 1.65, 1.55, mat="orb_hull_dark", bucket="frame", segs=16)
    b.add_cyl((0.0, 0.0, 0.01), (0.0, 0.0, 0.052), 1.38, 1.38, mat="orb_deck_grate", bucket="frame", segs=16)
    for g in (-0.95, -0.48, 0.0, +0.48, +0.95):
        span = math.sqrt(max(0.05, 1.32 * 1.32 - g * g))
        b.add_box((0.0, g, 0.062), (span * 1.9, 0.07, 0.035), mat="orb_hull_titanium", bucket="fine")

    # Crisp 3D flush "PAD 01" stencil along south approach apron (ZERO helicopter 'H'!)
    b.add_stencil_text("PAD 01", (-1.92, -4.72), z_top=0.024, pixel_m=0.105, mat="orb_accent_hazard")

    # Folded/low-profile vacuum perimeter safety rails, corner approach beacon pylons & blast baffle on north edge!
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            # Angled corner strobe stanchion
            px, py = sx * 5.65, sy * 5.65
            b.add_box((px, py, 0.36), (0.58, 0.58, 0.76), mat="orb_hull_dark", bucket="plate")
            b.add_box((px, py, 0.78), (0.44, 0.44, 0.16), mat="orb_accent_hazard", bucket="frame")
            b.add_beacon_pod((px, py, 0.86), (0, 0, 1), mat_emissive="orb_emissive_amber" if sy < 0 else "orb_emissive_cyan", scale=1.05)
    # 4 Side glowing approach guide strips + perimeter safety curb
    for side_x, side_y, yaw in ((0, -5.88, 0), (0, +5.88, 0), (-5.88, 0, math.pi * 0.5), (+5.88, 0, math.pi * 0.5)):
        b.add_box((side_x, side_y, 0.14), (7.60, 0.34, 0.28), mat="orb_hull_white", bucket="plate", rot=(0, 0, yaw))
        b.add_box((side_x, side_y, 0.28), (6.60, 0.12, 0.06), mat="orb_emissive_cyan" if side_y >= 0 else "orb_emissive_amber", bucket="raw", rot=(0, 0, yaw))
    # North-edge louvered orbital thruster blast deflector shield (Z = 0.0..1.75)
    for bx in (-3.2, 0.0, +3.2):
        b.add_box((bx, +5.55, 0.86), (2.75, 0.24, 1.62), mat="orb_hull_titanium", bucket="plate", rot=(0.34, 0, 0))
        b.add_hydraulic_ram((bx - 0.8, +5.95, 0.12), (bx - 0.8, +5.55, 1.25), cyl_r=0.06, rod_r=0.032)
        b.add_hydraulic_ram((bx + 0.8, +5.95, 0.12), (bx + 0.8, +5.55, 1.25), cyl_r=0.06, rod_r=0.032)

    b.add_socket("pad_north", (0.0, +6.0, 0.0), (0.0, 1.0, 0.0), "pad_edge")
    b.add_socket("pad_south", (0.0, -6.0, 0.0), (0.0, -1.0, 0.0), "pad_edge")
    b.add_socket("pad_east", (+6.0, 0.0, 0.0), (1.0, 0.0, 0.0), "pad_edge")
    b.add_socket("pad_west", (-6.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "pad_edge")
    b.add_collider_box((0.0, 0.0, -0.5), (12.2, 12.2, 1.0))


def _build_hangar_bay_portal_12m(b: OrbitalBuilder) -> None:
    """Heavy recessed pressurized ship hangar mouth (12m W x 7.2m H x 4.0m D) w/ segmented blast shutter & blue containment field!"""
    # Outer heavy chamfered trapezoidal hangar frame (X in [-6.0, +6.0], Y in [-2.0, +2.0], Z in [0.0, 7.2], opening faces -Y!)
    # Left & Right armored cheek towers (clear opening X in [-4.55, +4.55] = 9.1m wide!)
    for sx in (-1.0, 1.0):
        b.add_box((sx * 5.28, 0.0, 3.60), (1.44, 4.00, 7.20), mat="orb_hull_white", bucket="chunky")
        # Angled inner bevelled jamb chamfer
        b.add_box((sx * 4.52, -0.10, 3.60), (0.48, 3.85, 6.40), mat="orb_hull_dark", bucket="chunky", rot=(0, sx * 0.06, 0))
        # Armored armor ribs + yellow hazard chevron bumpers along mouth edge
        for rz in (1.0, 2.6, 4.2, 5.8):
            b.add_box((sx * 5.35, -1.96, rz), (1.55, 0.34, 0.42), mat="orb_hull_titanium", bucket="plate")
        b.add_box((sx * 4.56, -1.94, 2.80), (0.28, 0.24, 5.20), mat="orb_accent_hazard", bucket="plate")
        # Vertical approach beacon chase lights
        for lz in (0.9, 2.0, 3.1, 4.2, 5.3):
            b.add_box((sx * 4.82, -2.06, lz), (0.14, 0.12, 0.42), mat="orb_emissive_amber", bucket="raw")

    # Massive Overhead Hangar Header Lintel & Retracted Blast Shutter Housing (Z = 5.4..7.2)
    b.add_box((0.0, 0.0, 6.32), (12.00, 4.00, 1.76), mat="orb_hull_white", bucket="chunky")
    b.add_box((0.0, -1.86, 5.65), (9.60, 0.56, 0.72), mat="orb_hull_dark", bucket="chunky")
    b.add_box((0.0, -2.06, 6.55), (10.60, 0.24, 0.34), mat="orb_accent_primary", bucket="plate")

    # Heavy recessed segmented armored blast shutter leaves partially retracted overhead (Z = 4.65..5.55)!
    for iz, sz in enumerate((5.38, 5.02, 4.72)):
        b.add_box((0.0, -0.85 - iz * 0.10, sz), (9.10, 0.22, 0.36), mat="orb_hull_titanium" if iz % 2 == 0 else "orb_hull_dark", bucket="plate")
        for rx in (-3.6, -1.8, 0.0, +1.8, +3.6):
            b.add_box((rx, -0.96 - iz * 0.10, sz), (0.22, 0.12, 0.34), mat="orb_hull_dark", bucket="fine")
    # Bottom edge hazard trim of shutter
    b.add_box((0.0, -1.08, 4.54), (9.05, 0.24, 0.14), mat="orb_accent_hazard", bucket="frame")

    # Lower armored threshold sill & recessed deck track (Z = 0.0..0.38)
    b.add_box((0.0, 0.0, 0.18), (12.00, 4.00, 0.36), mat="orb_hull_dark", bucket="chunky")
    b.add_box((0.0, 0.0, 0.36), (9.00, 3.60, 0.06), mat="orb_deck_grate", bucket="frame")

    # Glowing Blue Atmospheric Containment Field Emitter Rim framing the entire inner hangar mouth!
    b.add_box((0.0, -1.62, 4.46), (8.90, 0.14, 0.12), mat="orb_emissive_cyan", bucket="raw")
    b.add_box((0.0, -1.62, 0.42), (8.90, 0.14, 0.10), mat="orb_emissive_cyan", bucket="raw")
    for sx in (-1.0, 1.0):
        b.add_box((sx * 4.38, -1.62, 2.44), (0.12, 0.14, 4.05), mat="orb_emissive_cyan", bucket="raw")
    # Subtle recessed backlit hangar interior ceiling & work floodlights inside mouth
    for fx in (-3.0, 0.0, +3.0):
        b.add_box((fx, -1.65, 5.42), (1.15, 0.32, 0.22), mat="orb_hull_dark", bucket="frame", rot=(-0.32, 0, 0))
        b.add_box((fx, -1.78, 5.36), (0.94, 0.08, 0.14), mat="orb_emissive_warm", bucket="raw", rot=(-0.32, 0, 0))
    # Overhead rooftop beacon bar & comms antennas
    for sx in (-4.8, +4.8):
        b.add_beacon_pod((sx, -1.45, 7.20), (0, 0, 1), mat_emissive="orb_emissive_red", scale=1.0)
        b.add_cyl((sx, +1.2, 7.20), (sx, +1.2, 8.65), 0.045, 0.018, mat="orb_hull_titanium", bucket="frame", segs=8)

    b.add_socket("mouth_front", (0.0, -2.0, 0.0), (0.0, -1.0, 0.0), "door_portal")
    b.add_socket("mouth_back", (0.0, +2.0, 0.0), (0.0, +1.0, 0.0), "door_portal")
    b.add_collider_box((-5.28, 0.0, 3.6), (1.44, 4.0, 7.2))
    b.add_collider_box((+5.28, 0.0, 3.6), (1.44, 4.0, 7.2))
    b.add_collider_box((0.0, 0.0, 5.9), (9.2, 4.0, 2.6))


def _build_radiator_wing_12m(b: OrbitalBuilder) -> None:
    """Long articulated 12m thermal heat-rejection louver wing on gimballed truss mast w/ glowing heat edges!"""
    # Gimballed rotary thermal turret base at origin (0, 0, 0) -> extends 12.2m along +X!
    b.add_cyl((0.0, 0.0, -0.65), (0.0, 0.0, +0.65), 0.78, 0.72, mat="orb_hull_dark", bucket="chunky", segs=20)
    b.add_mli_foil_collar((0.0, 0.0, -0.45), (0.0, 0.0, +0.45), radius=0.82, mat="orb_thermal_gold", seed=73)
    b.add_cyl((0.0, 0.0, 0.0), (1.35, 0.0, 0.0), 0.44, 0.34, mat="orb_hull_titanium", bucket="plate", segs=18)
    # Dual gimbal actuator rams
    for sy in (-1.0, 1.0):
        b.add_hydraulic_ram((0.15, sy * 0.65, 0.0), (1.45, sy * 0.42, 0.0), cyl_r=0.068, rod_r=0.036)

    # Central articulated tubular boom spine (X = 1.2..12.2)
    for sz in (-0.28, +0.28):
        b.add_cyl((1.10, 0.0, sz), (12.10, 0.0, sz), 0.095, 0.072, mat="orb_hull_titanium", bucket="frame", segs=12)
    for i in range(11):
        x0 = 1.2 + i * 1.0
        x1 = x0 + 1.0
        b.add_cyl((x0, 0.0, -0.28), (x0, 0.0, +0.28), 0.055, 0.055, mat="orb_hull_dark", bucket="frame", segs=8)
        b.add_cyl((x0, 0.0, -0.28), (x1, 0.0, +0.28), 0.048, 0.048, mat="orb_hull_dark", bucket="frame", segs=8)
        # Cryogenic thermal coolant distribution header pipes running along both sides of spine!
        for sy in (-1.0, 1.0):
            b.add_cyl((1.25, sy * 0.26, 0.0), (11.90, sy * 0.26, 0.0), 0.068, 0.062, mat="orb_accent_orange", bucket="frame", segs=10)

    # Twin sweeping articulated thermal radiator panel wings (+Y and -Y, spanning Y in [-3.1, +3.1], X in [1.8, 12.0])!
    # 5 Segmented heat-rejection bays along X, each filled with angled glowing-edge heat-dissipation louvers!
    for bay in range(5):
        bx = 2.60 + bay * 2.04
        for sy in (-1.0, 1.0):
            # Structural perimeter wing frame around each panel bay
            b.add_box((bx, sy * 1.72, 0.0), (1.88, 2.75, 0.08), mat="orb_hull_dark", bucket="frame")
            b.add_strut((bx - 0.94, sy * 0.32, 0.0), (bx - 0.94, sy * 3.12, 0.0), w=0.09, h=0.14, mat="orb_hull_titanium", bucket="frame")
            b.add_strut((bx + 0.94, sy * 0.32, 0.0), (bx + 0.94, sy * 3.12, 0.0), w=0.09, h=0.14, mat="orb_hull_titanium", bucket="frame")
            b.add_strut((bx - 0.94, sy * 3.12, 0.0), (bx + 0.94, sy * 3.12, 0.0), w=0.12, h=0.14, mat="orb_hull_dark", bucket="frame")
            # 6 Angled thermal louver blades per bay + glowing radiant heat-rejection plasma-orange edge strips!
            for lv in range(6):
                ly = sy * (0.58 + lv * 0.44)
                b.add_box((bx, ly, 0.0), (1.72, 0.30, 0.045), mat="orb_hull_white", bucket="plate", rot=(0.24 * sy, 0, 0))
                b.add_box((bx, ly, 0.036), (1.66, 0.055, 0.025), mat="orb_emissive_radiator", bucket="raw", rot=(0.24 * sy, 0, 0))
                b.add_box((bx, ly, -0.036), (1.66, 0.055, 0.025), mat="orb_emissive_radiator", bucket="raw", rot=(0.24 * sy, 0, 0))
        # Folding hinge joint collars between bays
        if bay < 4:
            hx = bx + 1.02
            for sy in (-1.0, 1.0):
                b.add_cyl((hx, sy * 1.1, 0.0), (hx, sy * 2.4, 0.0), 0.09, 0.09, mat="orb_thermal_gold", bucket="fine", segs=10)

    # Tip aviation strobe beacon at X = 12.25
    b.add_beacon_pod((12.15, 0.0, 0.0), (1, 0, 0), mat_emissive="orb_emissive_red", scale=0.85)

    b.add_socket("mount_root", (0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "roof_mount")
    b.add_collider_box((6.2, 0.0, 0.0), (12.4, 6.4, 1.0))


def _build_propellant_tank_cluster(b: OrbitalBuilder) -> None:
    """Clustered pressurized spherical & cylindrical orbital propellant tanks w/ cage struts, valves & gold MLI collars."""
    # Heavy open octahedral/box structural mounting cradle (4.4m x 4.4m x 5.2m)
    hx, hy = 2.05, 2.05
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.add_cyl((sx * hx, sy * hy, 0.0), (sx * hx, sy * hy, 5.00), 0.135, 0.135, mat="orb_hull_dark", bucket="frame", segs=14)
    for tz in (0.15, 2.50, 4.85):
        for sx in (-1.0, 1.0):
            b.add_cyl((sx * hx, -hy, tz), (sx * hx, +hy, tz), 0.11, 0.11, mat="orb_hull_titanium", bucket="frame", segs=12)
        for sy in (-1.0, 1.0):
            b.add_cyl((-hx, sy * hy, tz), (+hx, sy * hy, tz), 0.11, 0.11, mat="orb_hull_titanium", bucket="frame", segs=12)
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                b.add_box((sx * hx, sy * hy, tz), (0.36, 0.36, 0.32), mat="orb_hull_dark", bucket="plate")

    # Diagonal truss bracing around cage exterior
    for sx in (-1.0, 1.0):
        b.add_cyl((sx * hx, -hy, 0.15), (sx * hx, +hy, 2.50), 0.062, 0.062, mat="orb_hull_dark", bucket="frame", segs=8)
        b.add_cyl((sx * hx, +hy, 2.50), (sx * hx, -hy, 4.85), 0.062, 0.062, mat="orb_hull_dark", bucket="frame", segs=8)
    for sy in (-1.0, 1.0):
        b.add_cyl((-hx, sy * hy, 0.15), (+hx, sy * hy, 2.50), 0.062, 0.062, mat="orb_hull_dark", bucket="frame", segs=8)
        b.add_cyl((+hx, sy * hy, 2.50), (-hx, sy * hy, 4.85), 0.062, 0.062, mat="orb_hull_dark", bucket="frame", segs=8)

    # 2 Large Vertical Pressurized Cylindrical LH2 Tanks (at X = -1.0, Y = +/-0.95) w/ domed caps & gold MLI collars!
    for sy in (-1.0, 1.0):
        cx, cy = -0.96, sy * 0.96
        b.add_cyl((cx, cy, 0.85), (cx, cy, 4.15), 0.86, 0.86, mat="orb_hull_white", bucket="plate", segs=24)
        b.add_sphere((cx, cy, 4.15), 0.86, mat="orb_hull_titanium", bucket="sculpt", subdiv=3, scale_xyz=(1.0, 1.0, 0.62))
        b.add_sphere((cx, cy, 0.85), 0.86, mat="orb_hull_titanium", bucket="sculpt", subdiv=3, scale_xyz=(1.0, 1.0, 0.62))
        # Equatorial hazard stripe + crinkled gold thermal MLI blanket band!
        b.add_cyl((cx, cy, 2.38), (cx, cy, 2.66), 0.89, 0.89, mat="orb_accent_orange", bucket="plate", segs=24)
        b.add_mli_foil_collar((cx, cy, 1.05), (cx, cy, 2.15), radius=0.90, mat="orb_thermal_gold", seed=81 + int(sy + 2))
        # Cryogenic top relief valve assembly
        b.add_cyl((cx, cy, 4.60), (cx, cy, 5.15), 0.18, 0.14, mat="orb_hull_dark", bucket="frame", segs=12)

    # 4 Stacked Pressurized Spherical LOX/Helium Cryo Tanks (at X = +1.0, Y = +/-0.95, Z = 1.45 & 3.55)!
    for sy in (-1.0, 1.0):
        for sz in (1.42, 3.56):
            cx, cy = +0.96, sy * 0.96
            b.add_sphere((cx, cy, sz), 0.86, mat="orb_hull_titanium" if sz > 2.5 else "orb_thermal_gold", bucket="sculpt", subdiv=3, crinkle_amp=0.015 if sz < 2.5 else 0.0, seed=90 + int(sy * 5 + sz))
            # Bolted equatorial retention band & strut mounts to cage
            b.add_cyl((cx, cy, sz - 0.10), (cx, cy, sz + 0.10), 0.91, 0.91, mat="orb_hull_dark", bucket="plate", segs=24)
            b.add_strut((cx, cy, sz), (+hx, sy * hy, sz), w=0.10, h=0.10, mat="orb_hull_dark", bucket="frame")

    # Central Cryogenic Valve Manifold & Sweeping Bezier Transfer Pipes linking all tanks!
    b.add_cyl((0.0, 0.0, 0.20), (0.0, 0.0, 4.95), 0.16, 0.16, mat="orb_hull_titanium", bucket="frame", segs=14)
    for sz in (1.42, 3.56):
        b.add_bezier_hose((-0.96, -0.96, sz), (-0.45, -0.40, sz + 0.45), (+0.35, -0.40, sz + 0.45), (+0.96, -0.96, sz), radius=0.055, mat="orb_accent_orange")
        b.add_bezier_hose((-0.96, +0.96, sz), (-0.45, +0.40, sz - 0.45), (+0.35, +0.40, sz - 0.45), (+0.96, +0.96, sz), radius=0.055, mat="orb_cable_dark")
    # Pressurized hazard beacon on crown
    b.add_beacon_pod((0.0, 0.0, 4.98), (0, 0, 1), mat_emissive="orb_emissive_amber", scale=0.95)

    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "roof_mount")
    b.add_socket("top", (0.0, 0.0, 5.0), (0.0, 0.0, 1.0), "tier")
    b.add_collider_box((0.0, 0.0, 2.5), (4.4, 4.4, 5.2))


def _build_comms_sensor_spire(b: OrbitalBuilder) -> None:
    """High-detail 14m tall orbital phased-array radar, parabolic dishes & flashing aviation strobe mast."""
    # Octagonal armored telemetry base pedestal (Z = 0.0..2.20)
    b.add_tapered_prism(oct_pts(2.25, 0.88), oct_pts(1.65, 0.65), 0.0, 1.45, mat="orb_hull_dark", bucket="chunky")
    b.add_prism(oct_pts(1.65, 0.65), 1.45, 2.25, mat="orb_hull_white", bucket="plate")
    b.add_mli_foil_collar((0.0, 0.0, 1.60), (0.0, 0.0, 2.12), radius=1.70, mat="orb_thermal_gold", seed=105)

    # Tapered 4-leg aerospace lattice telemetry mast climbing Z = 2.20..11.20!
    z_tiers = [2.2, 4.0, 5.8, 7.6, 9.4, 11.2]
    r_tiers = [1.35, 1.14, 0.94, 0.74, 0.56, 0.38]
    for i in range(len(z_tiers) - 1):
        z0, z1 = z_tiers[i], z_tiers[i + 1]
        r0, r1 = r_tiers[i], r_tiers[i + 1]
        for k in range(4):
            a = k * math.pi * 0.5 + math.pi * 0.25
            an = (k + 1) * math.pi * 0.5 + math.pi * 0.25
            p00 = (math.cos(a) * r0, math.sin(a) * r0, z0)
            p01 = (math.cos(a) * r1, math.sin(a) * r1, z1)
            p10 = (math.cos(an) * r0, math.sin(an) * r0, z0)
            p11 = (math.cos(an) * r1, math.sin(an) * r1, z1)
            b.add_cyl(p00, p01, 0.088, 0.075, mat="orb_hull_titanium", bucket="frame", segs=10)
            b.add_cyl(p00, p10, 0.058, 0.058, mat="orb_hull_dark", bucket="frame", segs=8)
            b.add_cyl(p00, p11, 0.048, 0.048, mat="orb_hull_titanium", bucket="frame", segs=8)
            b.add_cyl(p10, p01, 0.042, 0.042, mat="orb_hull_dark", bucket="frame", segs=8)
    # Central coaxial waveguide spine pipe
    b.add_cyl((0.0, 0.0, 2.20), (0.0, 0.0, 14.20), 0.22, 0.06, mat="orb_hull_dark", bucket="frame", segs=16)

    # 2 High-Detail Articulated Parabolic Deep-Space Comms Dishes (at Z = 5.4 & Z = 8.4)
    def add_dish(center: Vector, aim_dir: Vector, radius: float) -> None:
        u = aim_dir.normalized()
        quat = Vector((0.0, 0.0, 1.0)).rotation_difference(u)
        rx = quat @ Vector((1, 0, 0))
        ry = quat @ Vector((0, 1, 0))
        # Parabolic segmented reflector dish bowl (concentric rings!)
        bm_d = b._bm("plate")
        n_rad, n_ring = 24, 5
        rings_d = []
        for ir in range(n_ring + 1):
            frac = ir / n_ring
            rr = max(0.08, frac * radius)
            dz = (frac ** 2) * (radius * 0.34)
            ring = []
            for s in range(n_rad):
                ang = (2.0 * math.pi * s) / n_rad
                pt = center + (rx * math.cos(ang) + ry * math.sin(ang)) * rr + u * dz
                ring.append(bm_d.verts.new(pt))
            rings_d.append(ring)
        dfaces = []
        for ir in range(n_ring):
            r0, r1 = rings_d[ir], rings_d[ir + 1]
            for s in range(n_rad):
                sn = (s + 1) % n_rad
                try:
                    dfaces.append(bm_d.faces.new([r0[s], r0[sn], r1[sn], r1[s]]))
                except ValueError:
                    pass
        b._tag_faces(dfaces, "orb_hull_white")
        # Back reinforcement gimbal drum + tripod feed-horn struts + glowing receiver tip!
        b.add_cyl(tuple(center - u * 0.38), tuple(center + u * 0.08), radius * 0.34, radius * 0.26, mat="orb_hull_dark", bucket="plate", segs=14)
        feed_tip = center + u * (radius * 0.85)
        for k in range(3):
            ang = k * (2.0 * math.pi / 3.0)
            base_p = center + (rx * math.cos(ang) + ry * math.sin(ang)) * (radius * 0.82) + u * (radius * 0.22)
            b.add_cyl(tuple(base_p), tuple(feed_tip), 0.024, 0.018, mat="orb_hull_titanium", bucket="frame", segs=8)
        b.add_cyl(tuple(feed_tip - u * 0.14), tuple(feed_tip + u * 0.14), 0.11, 0.06, mat="orb_accent_orange", bucket="fine", segs=12)
        b.add_cyl(tuple(feed_tip + u * 0.14), tuple(feed_tip + u * 0.20), 0.05, 0.05, mat="orb_emissive_cyan", bucket="raw", segs=10)

    b.add_strut((0.0, 0.0, 5.4), (0.0, -1.65, 5.4), w=0.22, h=0.22, mat="orb_hull_dark", bucket="frame")
    add_dish(Vector((0.0, -1.85, 5.4)), Vector((0.18, -0.92, 0.34)), radius=1.75)
    b.add_strut((0.0, 0.0, 8.2), (+1.35, +0.45, 8.2), w=0.18, h=0.18, mat="orb_hull_dark", bucket="frame")
    add_dish(Vector((+1.52, +0.52, 8.2)), Vector((0.86, 0.30, 0.42)), radius=1.22)

    # Rotating Phased-Array Radar Wing Bar at Z = 10.6m
    b.add_box((0.0, 0.0, 10.55), (4.20, 0.38, 0.86), mat="orb_hull_white", bucket="plate", rot=(0, 0, 0.32))
    b.add_box((0.0, -0.22, 10.55), (3.80, 0.08, 0.62), mat="orb_hull_dark", bucket="frame", rot=(0, 0, 0.32))
    b.add_box((0.0, -0.26, 10.55), (3.60, 0.04, 0.12), mat="orb_emissive_cyan", bucket="raw", rot=(0, 0, 0.32))

    # Sensor Crown & Flashing Red/Cyan Aviation Strobe Spire Tip (Z = 11.2..14.4)
    b.add_cyl((0.0, 0.0, 11.15), (0.0, 0.0, 11.75), 0.62, 0.42, mat="orb_accent_primary", bucket="plate", segs=16)
    for k in range(4):
        ang = k * math.pi * 0.5
        b.add_cyl((0.0, 0.0, 12.6), (math.cos(ang) * 1.45, math.sin(ang) * 1.45, 12.6), 0.028, 0.015, mat="orb_hull_titanium", bucket="frame", segs=8)
    b.add_beacon_pod((0.0, 0.0, 14.10), (0, 0, 1), mat_emissive="orb_emissive_red", scale=1.15)

    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "roof_mount")
    b.add_collider_box((0.0, 0.0, 7.0), (4.2, 4.2, 14.2))


# ===========================================================================
# CATEGORY 2: Epic-Guide Modular Navigable Space Interiors (12 parts — >= 0.35m watertight shells!)
# ===========================================================================

def _build_int_seam_rib_frame(b: OrbitalBuilder) -> None:
    """Hard-surface chamfered full-arch structural bulkhead rib framing every 4.0m interior joint."""
    # Spans X in [-2.0, +2.0] (4.0m corridor width), Z in [0.0, 3.60], depth Y in [-0.22, +0.22] (0.44m!)
    # Clear walkable arch opening: X in [-1.62, +1.62] = 3.24m wide, Z up to 3.16m!
    for sx in (-1.0, 1.0):
        # Bolted floor shoe & angled lower bulkhead pilaster
        b.add_box((sx * 1.84, 0.0, 0.14), (0.46, 0.50, 0.28), mat="orb_hull_dark", bucket="chunky")
        b.add_box((sx * 1.84, 0.0, 1.50), (0.36, 0.44, 2.55), mat="orb_hull_titanium", bucket="chunky")
        # Multi-step beveled inner cladding flange + recessed vertical cyan/warm accent light cove!
        b.add_box((sx * 1.66, 0.0, 1.50), (0.14, 0.34, 2.40), mat="orb_hull_dark", bucket="plate")
        b.add_box((sx * 1.62, 0.0, 1.55), (0.05, 0.10, 2.10), mat="orb_emissive_cyan", bucket="raw")
        # Chamfered 45-degree upper structural haunch knee
        b.add_strut((sx * 1.80, 0.0, 2.52), (sx * 1.18, 0.0, 3.38), w=0.38, h=0.44, mat="orb_hull_dark", bucket="chunky")
        b.add_strut((sx * 1.66, 0.0, 2.58), (sx * 1.24, 0.0, 3.24), w=0.14, h=0.22, mat="orb_accent_primary", bucket="plate")
        # Hex bolt rows on pilaster side faces
        b.add_bolt_row((sx * 1.84, -0.22, 0.42), (sx * 1.84, -0.22, 2.38), 6, (0, -1, 0), radius=0.018)
        b.add_bolt_row((sx * 1.84, +0.22, 0.42), (sx * 1.84, +0.22, 2.38), 6, (0, +1, 0), radius=0.018)

    # Overhead chamfered structural arch crown beam + exposed life-support conduit bridge (Z = 3.16..3.60)
    b.add_box((0.0, 0.0, 3.38), (2.80, 0.46, 0.44), mat="orb_hull_dark", bucket="chunky")
    b.add_box((0.0, 0.0, 3.16), (2.30, 0.30, 0.12), mat="orb_hull_titanium", bucket="plate")
    b.add_box((0.0, 0.0, 3.11), (1.95, 0.09, 0.05), mat="orb_emissive_warm", bucket="raw")

    b.add_socket("floor_snap", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "interior_floor")
    b.add_collider_box((-1.84, 0.0, 1.8), (0.38, 0.46, 3.6))
    b.add_collider_box((+1.84, 0.0, 1.8), (0.38, 0.46, 3.6))


def _build_int_corridor_wall_4m(b: OrbitalBuilder) -> None:
    """Epic-guide boolean-recessed aerospace bulkhead bay (4.0m W x 3.6m H x 0.44m thick watertight shell!)."""
    # Interior face faces +Y (toward Y = +0.22), exterior watertight pressure hull face at Y = -0.22 (total thickness 0.44m >= 0.35m!)
    # Solid watertight back structural hull shell (X in [-2.0, +2.0], Y in [-0.24, +0.02], Z in [0.0, 3.60])
    b.add_box((0.0, -0.11, 1.80), (4.00, 0.26, 3.60), mat="orb_hull_white", bucket="chunky")
    # Exterior armor ribbing on -Y side so wall also reads beautifully from exterior/airlock angles!
    for rx in (-1.90, 0.0, +1.90):
        b.add_box((rx, -0.24, 1.80), (0.20, 0.12, 3.58), mat="orb_hull_dark", bucket="plate")

    # Epic-Guide Multi-Step Layered Interior Bulkhead Frame (Y = +0.02..+0.24)
    # 1. Angled lower kick-plinth & recessed floor kick-light channel (Z = 0.0..0.46)
    kick_prof = [(+0.02, 0.0), (+0.26, 0.0), (+0.22, 0.36), (+0.14, 0.46), (+0.02, 0.46)]
    b.add_extrude_yz(kick_prof, -2.0, +2.0, mat="orb_hull_dark", bucket="chunky")
    b.add_box((0.0, +0.21, 0.12), (3.62, 0.04, 0.055), mat="orb_emissive_cyan", bucket="raw")

    # 2. Upper cantilevered cornice valance & recessed ceiling cove slot (Z = 3.04..3.60)
    top_prof = [(+0.02, 3.04), (+0.18, 3.04), (+0.26, 3.24), (+0.26, 3.60), (+0.02, 3.60)]
    b.add_extrude_yz(top_prof, -2.0, +2.0, mat="orb_hull_dark", bucket="chunky")
    b.add_box((0.0, +0.20, 3.06), (3.55, 0.06, 0.05), mat="orb_emissive_warm", bucket="raw")

    # 3. 3 Vertical chamfered structural rib pilasters framing 2 deep boolean-style recessed bays!
    for px in (-1.86, 0.0, +1.86):
        w = 0.28 if abs(px) > 1.0 else 0.34
        b.add_box((px, +0.13, 1.75), (w, 0.22, 2.66), mat="orb_hull_titanium", bucket="chunky")
        b.add_box((px, +0.24, 1.75), (w * 0.52, 0.06, 2.48), mat="orb_hull_dark", bucket="plate")
        b.add_bolt_row((px, +0.27, 0.65), (px, +0.27, 2.85), 5, (0, 1, 0), radius=0.015)

    # 4. Left Recessed Bay (X in [-1.72, -0.18]): Angled bevelled aerospace composite panels + horizontal accent band!
    b.add_box((-0.95, +0.10, 2.26), (1.38, 0.14, 1.24), mat="orb_interior_panel", bucket="plate")
    b.add_box((-0.95, +0.14, 1.44), (1.42, 0.10, 0.22), mat="orb_accent_primary", bucket="plate")
    b.add_box((-0.95, +0.09, 0.90), (1.38, 0.14, 0.72), mat="orb_hull_titanium", bucket="plate")
    # Recessed horizontal grab-rail along left bay
    b.add_cyl((-1.52, +0.23, 1.18), (-0.38, +0.23, 1.18), 0.018, 0.018, mat="orb_accent_hazard", bucket="frame", segs=8)

    # 5. Right Recessed Bay (X in [+0.18, +1.72]): Deep inset life-support access bay + horizontal coolant pipe chase!
    # Inset back panel + protective horizontal pipe chase with 3 color-coded pipes & bolted flanges
    b.add_box((+0.95, +0.05, 1.75), (1.44, 0.06, 2.46), mat="orb_hull_dark", bucket="plate")
    for pz, pmat, prad in ((0.76, "orb_accent_orange", 0.052), (0.94, "orb_hull_titanium", 0.044), (1.10, "orb_cable_dark", 0.038)):
        b.add_cyl((+0.24, +0.14, pz), (+1.66, +0.14, pz), prad, prad, mat=pmat, bucket="frame", segs=12)
        for fx in (+0.52, +1.38):
            b.add_box((fx, +0.14, pz), (0.08, 0.14, 0.14), mat="orb_hull_dark", bucket="fine")
    # Upper life-support access hatch with recessed handle & illuminated cyan diagnostic strip!
    b.add_box((+0.95, +0.12, 2.15), (1.32, 0.12, 1.25), mat="orb_interior_panel", bucket="plate")
    b.add_box((+0.95, +0.18, 2.66), (1.05, 0.05, 0.07), mat="orb_emissive_cyan", bucket="raw")
    b.add_box((+0.95, +0.18, 1.72), (0.86, 0.06, 0.24), mat="orb_deck_grate", bucket="frame")

    b.add_socket("edge_w", (-2.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("edge_e", (+2.0, 0.0, 0.0), (+1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("top", (0.0, 0.0, 3.6), (0.0, 0.0, 1.0), "tier")
    b.add_collider_box((0.0, 0.0, 1.8), (4.0, 0.48, 3.6))


def _build_int_viewport_wall_4m(b: OrbitalBuilder) -> None:
    """Dramatic floor-to-ceiling angled reinforced orbital panoramic viewport window (4.0m x 3.6m x 0.46m watertight frame!)."""
    # Interior faces +Y, outer space faces -Y! Angled outward slightly at top for dramatic sweeping space vista!
    # Solid watertight lower sill bulkhead (Z = 0.0..0.52) & upper structural header lintel (Z = 3.24..3.60)
    b.add_box((0.0, 0.0, 0.26), (4.00, 0.48, 0.52), mat="orb_hull_dark", bucket="chunky")
    b.add_box((0.0, +0.18, 0.50), (3.80, 0.16, 0.08), mat="orb_hull_titanium", bucket="plate")
    b.add_box((0.0, +0.20, 0.16), (3.60, 0.05, 0.05), mat="orb_emissive_warm", bucket="raw")
    b.add_box((0.0, -0.06, 3.42), (4.00, 0.52, 0.36), mat="orb_hull_dark", bucket="chunky")
    b.add_box((0.0, +0.14, 3.22), (3.70, 0.12, 0.05), mat="orb_emissive_cyan", bucket="raw")

    # Massive angled chamfered side structural window mullions (X = -1.86, +1.86) + slim central aerodynamic vertical mullion
    for sx in (-1.0, 1.0):
        b.add_box((sx * 1.86, -0.02, 1.88), (0.30, 0.50, 3.60), mat="orb_hull_titanium", bucket="chunky")
        b.add_box((sx * 1.72, -0.02, 1.88), (0.12, 0.36, 2.86), mat="orb_hull_dark", bucket="plate")
        b.add_bolt_row((sx * 1.86, +0.24, 0.65), (sx * 1.86, +0.24, 3.15), 7, (0, 1, 0), radius=0.016)
        b.add_bolt_row((sx * 1.86, -0.28, 0.65), (sx * 1.86, -0.28, 3.15), 7, (0, -1, 0), radius=0.016)
        # Dramatic corner chamfer gussets giving iconic sci-fi octagonal viewport silhouette!
        b.add_strut((sx * 1.72, -0.02, 0.52), (sx * 1.32, -0.02, 0.88), w=0.14, h=0.38, mat="orb_hull_dark", bucket="plate")
        b.add_strut((sx * 1.72, -0.02, 3.24), (sx * 1.32, -0.02, 2.88), w=0.14, h=0.38, mat="orb_hull_dark", bucket="plate")
    # Slim center structural tie-bar (leaves huge unobstructed view of planet & stars!)
    b.add_box((0.0, -0.04, 1.88), (0.10, 0.30, 2.76), mat="orb_hull_dark", bucket="frame")
    # Recessed lower HVAC defogger louver vent slots along windowsill!
    for vx in np.linspace(-1.45, +1.45, 11):
        b.add_box((float(vx), +0.12, 0.535), (0.18, 0.14, 0.024), mat="orb_hull_dark", bucket="fine")

    # Reinforced crystal-clear transparent orbital viewport glass pane (single thin pane — ZERO refraction blur!)
    b.add_box((0.0, -0.05, 1.88), (3.52, 0.014, 2.74), mat="orb_glass_viewport", bucket="raw")

    # Sleek interior brushed-titanium & safety-glass lower observation railing (Y = +0.34, Z = 0.52..1.04)!
    b.add_cyl((-1.78, +0.34, 1.04), (+1.78, +0.34, 1.04), 0.026, 0.026, mat="orb_chrome", bucket="frame", segs=12)
    b.add_cyl((-1.78, +0.34, 0.62), (+1.78, +0.34, 0.62), 0.014, 0.014, mat="orb_hull_titanium", bucket="frame", segs=10)
    for rx in (-1.65, -0.82, 0.0, +0.82, +1.65):
        b.add_cyl((rx, +0.34, 0.50), (rx, +0.34, 1.04), 0.022, 0.022, mat="orb_hull_dark", bucket="frame", segs=10)
        b.add_box((rx, +0.34, 0.52), (0.09, 0.09, 0.04), mat="orb_hull_titanium", bucket="fine")
    b.add_box((0.0, +0.34, 0.82), (3.24, 0.012, 0.36), mat="orb_glass_viewport", bucket="raw")

    b.add_socket("edge_w", (-2.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("edge_e", (+2.0, 0.0, 0.0), (+1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("top", (0.0, 0.0, 3.6), (0.0, 0.0, 1.0), "tier")
    b.add_collider_box((0.0, 0.0, 1.8), (4.0, 0.50, 3.6))


def _build_int_airlock_portal_4m(b: OrbitalBuilder) -> None:
    """Heavy chamfered octagonal pressurized docking airlock doorway (2.20m x 2.65m clear opening, 0.48m watertight frame!)."""
    # Clear walkable opening: X in [-1.10, +1.10] (2.20m wide), Z in [0.0, 2.68] (2.68m tall)!
    # Left & Right armored pressurized bulkhead jamb pockets (X in [-2.0, -1.10] & [+1.10, +2.0])
    for sx in (-1.0, 1.0):
        b.add_box((sx * 1.56, 0.0, 1.80), (0.88, 0.48, 3.60), mat="orb_hull_white", bucket="chunky")
        b.add_box((sx * 1.14, 0.0, 1.42), (0.16, 0.54, 2.84), mat="orb_hull_dark", bucket="chunky")
        # Octagonal upper chamfered doorway corners (clears Z > 2.25 at corners, full 2.20m below!)
        b.add_strut((sx * 1.12, 0.0, 2.34), (sx * 0.78, 0.0, 2.74), w=0.18, h=0.52, mat="orb_hull_dark", bucket="chunky")
        # Yellow pressurized rubber seal gasket trim around inner opening
        b.add_box((sx * 1.07, 0.0, 1.24), (0.055, 0.36, 2.32), mat="orb_accent_hazard", bucket="frame")
        # Parted heavy armored sliding blast door leaf tucked into side pocket (clearly readable as openable airlock!)
        b.add_box((sx * 1.18, 0.0, 1.32), (0.14, 0.18, 2.52), mat="orb_hull_titanium", bucket="plate")
        b.add_box((sx * 1.12, 0.0, 1.32), (0.04, 0.22, 2.36), mat="orb_accent_orange", bucket="fine")
        # Hydraulic door lock bolts & airlock status control keypad on BOTH sides of portal!
        for sy in (-1.0, 1.0):
            b.add_box((sx * 1.52, sy * 0.27, 1.36), (0.32, 0.08, 0.56), mat="orb_hull_dark", bucket="frame")
            b.add_box((sx * 1.52, sy * 0.31, 1.48), (0.20, 0.03, 0.16), mat="orb_emissive_green" if sx > 0 else "orb_emissive_cyan", bucket="raw")
            b.add_box((sx * 1.52, sy * 0.31, 1.24), (0.20, 0.03, 0.12), mat="orb_accent_hazard", bucket="fine")
            b.add_bolt_row((sx * 1.88, sy * 0.25, 0.35), (sx * 1.88, sy * 0.25, 3.25), 7, (0, sy, 0), radius=0.016)

    # Heavy Armored Overhead Airlock Header & Pressure Lock Mechanism (Z = 2.68..3.60)
    b.add_box((0.0, 0.0, 3.16), (4.00, 0.48, 0.88), mat="orb_hull_white", bucket="chunky")
    b.add_box((0.0, 0.0, 2.74), (2.40, 0.54, 0.18), mat="orb_hull_dark", bucket="chunky")
    for sy in (-1.0, 1.0):
        b.add_box((0.0, sy * 0.27, 2.94), (1.85, 0.08, 0.14), mat="orb_accent_hazard", bucket="frame")
        b.add_box((0.0, sy * 0.29, 3.16), (0.84, 0.06, 0.12), mat="orb_emissive_green", bucket="raw")
    # Flush magnetic threshold plate (Z = 0.0..0.035 — zero trip hazard!)
    b.add_box((0.0, 0.0, 0.018), (2.30, 0.50, 0.036), mat="orb_deck_grate", bucket="frame")

    b.add_socket("portal_n", (0.0, +0.24, 0.0), (0.0, +1.0, 0.0), "door_portal")
    b.add_socket("portal_s", (0.0, -0.24, 0.0), (0.0, -1.0, 0.0), "door_portal")
    b.add_collider_box((-1.56, 0.0, 1.8), (0.88, 0.52, 3.6))
    b.add_collider_box((+1.56, 0.0, 1.8), (0.88, 0.52, 3.6))
    b.add_collider_box((0.0, 0.0, 3.16), (2.24, 0.52, 0.90))


def _build_int_cove_ceiling_4m(b: OrbitalBuilder) -> None:
    """Chamfered recessed light-cove orbital ceiling (4.0m x 4.0m, Z = 3.22..3.98 watertight upper hull shell!)."""
    # Watertight upper pressure hull slab (Z = 3.56..3.98, thickness 0.42m >= 0.35m!)
    b.add_box((0.0, 0.0, 3.77), (4.04, 4.04, 0.42), mat="orb_hull_dark", bucket="chunky")
    # Perimeter coffered drop-soffit frame framing deep recessed central light-cove bay (Z = 3.24..3.58)
    for sx in (-1.0, 1.0):
        b.add_box((sx * 1.66, 0.0, 3.40), (0.68, 4.00, 0.32), mat="orb_interior_panel", bucket="plate")
    for sy in (-1.0, 1.0):
        b.add_box((0.0, sy * 1.66, 3.40), (2.72, 0.68, 0.32), mat="orb_interior_panel", bucket="plate")

    # Recessed indirect warm-white architectural cove light strips tucked cleanly inside the coffer rim!
    for sx in (-1.0, 1.0):
        b.add_box((sx * 1.30, 0.0, 3.48), (0.08, 2.52, 0.08), mat="orb_emissive_warm", bucket="raw")
    for sy in (-1.0, 1.0):
        b.add_box((0.0, sy * 1.30, 3.48), (2.52, 0.08, 0.08), mat="orb_emissive_warm", bucket="raw")

    # Exposed aerospace life-support HVAC ducting, structural ribs & fire-suppression nozzles inside coffer!
    for rx in (-0.95, -0.32, +0.32, +0.95):
        b.add_box((rx, 0.0, 3.44), (0.12, 2.66, 0.22), mat="orb_hull_titanium", bucket="frame")
    for dy in (-0.72, 0.0, +0.72):
        b.add_cyl((-1.32, dy, 3.50), (+1.32, dy, 3.50), 0.088, 0.088, mat="orb_hull_dark", bucket="frame", segs=14)
        for fx in (-0.95, 0.0, +0.95):
            b.add_cyl((fx - 0.04, dy, 3.50), (fx + 0.04, dy, 3.50), 0.112, 0.112, mat="orb_hull_titanium", bucket="fine", segs=12)
    # Central recessed skylight diffuser bar + bolted ceiling access plates + 4 corner fire-suppression nozzles
    b.add_box((0.0, 0.0, 3.34), (1.45, 0.26, 0.06), mat="orb_emissive_warm", bucket="raw")
    for sx in (-1.55, +1.55):
        for sy in (-1.55, +1.55):
            b.add_cyl((sx, sy, 3.24), (sx, sy, 3.15), 0.058, 0.032, mat="orb_chrome", bucket="fine", segs=12)
            b.add_bolt_row((sx - 0.16, sy, 3.23), (sx + 0.16, sy, 3.23), 3, (0, 0, -1), radius=0.015)

    b.add_socket("ceiling_mount", (0.0, 0.0, 3.60), (0.0, 0.0, 1.0), "tier")
    b.add_collider_box((0.0, 0.0, 3.70), (4.0, 4.0, 0.50))


def _build_int_deck_grate_4m(b: OrbitalBuilder) -> None:
    """Brushed composite & recessed steel deck grating floor (4.0m x 4.0m, Z = -0.44..0.0 watertight hull deck!)."""
    # Watertight lower hull pressure slab (Z = -0.44..-0.14)
    b.add_box((0.0, 0.0, -0.29), (4.04, 4.04, 0.30), mat="orb_hull_dark", bucket="chunky")

    # Recessed under-floor utility trench (X in [-0.72, +0.72], Y in [-1.96, +1.96], Z = -0.14..0.0)
    # Glowing cyan cable conduit & coolant pipes visible right beneath the perforated deck grating!
    for tx, tmat, tr in ((-0.42, "orb_accent_orange", 0.045), (-0.18, "orb_hull_titanium", 0.040), (+0.18, "orb_cable_dark", 0.042), (+0.42, "orb_emissive_cyan", 0.028)):
        b.add_cyl((tx, -1.98, -0.09), (tx, +1.98, -0.09), tr, tr, mat=tmat, bucket="raw" if "emissive" in tmat else "frame", segs=10)
    # Recessed perforated steel grating frame & dense high-poly aerospace grating bars flush at Z = -0.015..0.0!
    b.add_box((0.0, 0.0, -0.024), (1.38, 3.96, 0.020), mat="orb_deck_grate", bucket="frame")
    for gy in np.linspace(-1.90, +1.90, 21):
        b.add_box((0.0, float(gy), -0.008), (1.40, 0.042, 0.018), mat="orb_hull_dark", bucket="fine")
    for gx in (-0.72, -0.36, 0.0, +0.36, +0.72):
        b.add_box((gx, 0.0, -0.011), (0.048, 3.98, 0.022), mat="orb_hull_titanium", bucket="frame")
    # Bolted deck inspection latches along composite walkway borders
    for sx in (-1.0, 1.0):
        b.add_bolt_row((sx * 0.96, -1.75, 0.002), (sx * 0.96, +1.75, 0.002), 8, (0, 0, 1), radius=0.016)

    # Raised beveled brushed-composite perimeter walkway deck plates (X in [-2.0, -0.76] & [+0.76, +2.0], flush at Z = 0.0!)
    for sx in (-1.0, 1.0):
        for py in (-1.0, +1.0):
            b.add_box((sx * 1.38, py, -0.07), (1.22, 1.94, 0.14), mat="orb_deck_composite", bucket="plate")
        # Subtle recessed yellow/cobalt guidance strip bordering the central grate trench
        b.add_box((sx * 0.84, 0.0, -0.004), (0.055, 3.84, 0.012), mat="orb_accent_hazard", bucket="raw")
        # Flush bolted floor access tie-down rings
        for py in (-1.45, 0.0, +1.45):
            b.add_box((sx * 1.65, py, -0.005), (0.24, 0.24, 0.016), mat="orb_hull_dark", bucket="fine")

    b.add_socket("floor_top", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), "interior_floor")
    b.add_collider_box((0.0, 0.0, -0.22), (4.0, 4.0, 0.44))


def _build_int_concourse_arch_8m(b: OrbitalBuilder) -> None:
    """Sweeping 8.0m wide x 7.2m tall double-height orbital concourse arch rib framing panoramic halls & reactor bays!"""
    # Spans X in [-4.0, +4.0], Z in [0.0, 7.20], depth Y in [-0.28, +0.28] (0.56m deep heroic structural rib!)
    # Clear vaulted interior span: X in [-3.42, +3.42], Z up to 6.55m!
    for sx in (-1.0, 1.0):
        # Heavy tapered base pedestal boot
        b.add_box((sx * 3.74, 0.0, 0.26), (0.62, 0.66, 0.52), mat="orb_hull_dark", bucket="chunky")
        # Vertical lower structural leg (Z = 0.52..4.40)
        b.add_box((sx * 3.76, 0.0, 2.46), (0.48, 0.56, 3.88), mat="orb_hull_white", bucket="chunky")
        b.add_box((sx * 3.50, 0.0, 2.46), (0.16, 0.42, 3.68), mat="orb_hull_dark", bucket="plate")
        # Recessed vertical architectural light ribbon climbing inner face!
        b.add_box((sx * 3.44, 0.0, 2.50), (0.05, 0.11, 3.30), mat="orb_emissive_warm", bucket="raw")
        # Dramatic curved multi-segment vaulted aerospace arch haunch (Z = 4.30 -> 6.85)
        arch_pts = [
            Vector((sx * 3.72, 0.0, 4.35)),
            Vector((sx * 3.45, 0.0, 5.45)),
            Vector((sx * 2.72, 0.0, 6.32)),
            Vector((sx * 1.65, 0.0, 6.82)),
            Vector((0.0, 0.0, 6.96)),
        ]
        for i in range(len(arch_pts) - 1):
            a0, a1 = arch_pts[i], arch_pts[i + 1]
            b.add_strut(tuple(a0), tuple(a1), w=0.46, h=0.54, mat="orb_hull_white", bucket="chunky")
            # Inner dark structural I-chord + glowing cyan architectural accent strip along underside of vault!
            in_dir = Vector((-sx * 0.20, 0.0, -0.26))
            b.add_strut(tuple(a0 + in_dir), tuple(a1 + in_dir), w=0.18, h=0.34, mat="orb_hull_dark", bucket="plate")
            b.add_strut(tuple(a0 + in_dir * 1.38), tuple(a1 + in_dir * 1.38), w=0.05, h=0.09, mat="orb_emissive_cyan", bucket="raw")
            # Bolted gusset web braces between arch and upper roof deck (Z = 7.20)
            b.add_cyl(tuple(a0), (a0.x, 0.0, 7.16), 0.065, 0.065, mat="orb_hull_titanium", bucket="frame", segs=10)

        # Bolted architectural accent plates on lower legs
        b.add_bolt_row((sx * 3.76, -0.28, 0.85), (sx * 3.76, -0.28, 4.10), 8, (0, -1, 0), radius=0.020)
        b.add_bolt_row((sx * 3.76, +0.28, 0.85), (sx * 3.76, +0.28, 4.10), 8, (0, +1, 0), radius=0.020)

    # Top horizontal spandrel tie-beam locking cleanly into upper ceiling deck (Z = 6.95..7.22)
    b.add_box((0.0, 0.0, 7.08), (8.00, 0.56, 0.28), mat="orb_hull_dark", bucket="chunky")
    b.add_box((0.0, 0.0, 6.82), (2.40, 0.42, 0.24), mat="orb_accent_primary", bucket="plate")

    b.add_socket("arch_base_w", (-4.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "wall_edge")
    b.add_socket("arch_base_e", (+4.0, 0.0, 0.0), (+1.0, 0.0, 0.0), "wall_edge")
    b.add_collider_box((-3.75, 0.0, 3.6), (0.55, 0.60, 7.2))
    b.add_collider_box((+3.75, 0.0, 3.6), (0.55, 0.60, 7.2))


def _build_int_catwalk_stair_4m(b: OrbitalBuilder) -> None:
    """Two-deck aerospace perforated grating staircase & cantilevered upper gallery railing climbing 3.6m over 4.0m!"""
    # Climbs along +X from X = -2.0 (Z = 0.0) to X = +2.0 (Z = 3.60), width Y in [-0.92, +0.92] (1.84m wide!).
    # Heavy diagonal aerospace I-beam stair stringers on both sides
    for sy in (-0.90, +0.90):
        b.add_ibeam((-2.0, sy, 0.05), (+1.45, sy, 3.45), depth=0.30, flange_w=0.14, mat="orb_hull_dark", bucket="plate")
        b.add_ibeam((+1.45, sy, 3.45), (+2.00, sy, 3.45), depth=0.28, flange_w=0.14, mat="orb_hull_dark", bucket="plate")
        # Structural vertical support columns under upper landing & mid-span
        b.add_cyl((+1.82, sy, 0.0), (+1.82, sy, 3.48), 0.095, 0.095, mat="orb_hull_titanium", bucket="frame", segs=12)
        b.add_cyl((+0.15, sy, 0.0), (+0.15, sy, 1.85), 0.078, 0.078, mat="orb_hull_dark", bucket="frame", segs=10)
    # Cross-brace under upper landing
    b.add_cyl((+1.82, -0.90, 0.40), (+1.82, +0.90, 3.10), 0.048, 0.048, mat="orb_hull_dark", bucket="frame", segs=8)
    b.add_cyl((+1.82, +0.90, 0.40), (+1.82, -0.90, 3.10), 0.048, 0.048, mat="orb_hull_dark", bucket="frame", segs=8)

    # 16 Perforated steel grating stair treads + high-vis yellow anti-slip nosings + glowing cyan step-riser strips!
    n_steps = 16
    for i in range(n_steps):
        t = (i + 0.5) / n_steps
        sx = -1.92 + t * 3.32
        sz = (i + 1) * (3.60 / (n_steps + 1))
        b.add_box((sx, 0.0, sz), (0.25, 1.72, 0.045), mat="orb_deck_grate", bucket="frame")
        b.add_box((sx - 0.11, 0.0, sz + 0.015), (0.04, 1.70, 0.024), mat="orb_accent_hazard", bucket="fine")
        if i % 2 == 0:
            b.add_box((sx - 0.12, 0.0, sz - 0.055), (0.025, 1.42, 0.025), mat="orb_emissive_cyan", bucket="raw")

    # Upper cantilevered landing grate slab (X in [1.38, 2.02], Z = 3.58)
    b.add_box((+1.70, 0.0, 3.56), (0.64, 1.84, 0.08), mat="orb_deck_grate", bucket="frame")
    # Sleek aerospace yellow/titanium tubular safety handrails climbing BOTH sides!
    for sy in (-0.90, +0.90):
        b.add_handrail([(-1.95, sy, 0.05), (+1.45, sy, 3.58), (+1.98, sy, 3.58)], height=1.04, kickplate=True, mat_rail="orb_accent_hazard")

    b.add_socket("stair_bottom", (-2.0, 0.0, 0.0), (-1.0, 0.0, 0.0), "stair_bottom")
    b.add_socket("stair_top", (+2.0, 0.0, 3.60), (+1.0, 0.0, 0.0), "stair_top")
    b.add_collider_box((0.0, 0.0, 1.8), (4.0, 1.9, 3.6))


def _build_int_fusion_reactor_core(b: OrbitalBuilder) -> None:
    """Hero two-storey (6.9m tall, 3.4m dia) cylindrical magnetic-confinement fusion core w/ plasma coils & Bezier hoses!"""
    # Heavy armored octagonal containment base plinth (Z = 0.0..0.95) & upper ceiling anchor collar (Z = 6.20..7.15)
    b.add_prism(oct_pts(1.92, 0.76), 0.0, 0.42, mat="orb_hull_dark", bucket="chunky")
    b.add_tapered_prism(oct_pts(1.85, 0.72), oct_pts(1.52, 0.60), 0.42, 0.96, mat="orb_hull_titanium", bucket="chunky")
    b.add_prism(oct_pts(1.62, 0.64), 0.42, 0.56, mat="orb_accent_hazard", bucket="plate")

    b.add_tapered_prism(oct_pts(1.52, 0.60), oct_pts(1.88, 0.74), 6.22, 6.76, mat="orb_hull_titanium", bucket="chunky")
    b.add_prism(oct_pts(1.92, 0.76), 6.76, 7.18, mat="orb_hull_dark", bucket="chunky")

    # Central Glowing High-Energy Plasma Confinement Column (Z = 0.95..6.22)!
    # Inner radiant plasma core cylinder (R = 0.76m) + concentric glowing plasma pulse rings!
    b.add_cyl((0.0, 0.0, 0.96), (0.0, 0.0, 6.22), 0.72, 0.72, mat="orb_emissive_reactor", bucket="raw", segs=32)
    # Protective transparent containment sleeve glass surrounding plasma
    b.add_cyl((0.0, 0.0, 1.05), (0.0, 0.0, 6.15), 0.96, 0.96, mat="orb_glass_viewport", bucket="raw", segs=32, cap=False)

    # 7 Heavy Concentric Magnetic Toroidal Confinement Coils & Heat-Exchanger Fin Collars!
    coil_zs = [1.35, 2.05, 2.75, 3.55, 4.35, 5.05, 5.75]
    for iz, cz in enumerate(coil_zs):
        is_mid = (iz == 3)
        r_out = 1.48 if is_mid else 1.28
        h_c = 0.42 if is_mid else 0.24
        b.add_cyl((0.0, 0.0, cz - h_c * 0.5), (0.0, 0.0, cz + h_c * 0.5), r_out, r_out, mat="orb_hull_dark", bucket="chunky", segs=28)
        b.add_cyl((0.0, 0.0, cz - 0.06), (0.0, 0.0, cz + 0.06), r_out + 0.05, r_out + 0.05, mat="orb_hull_titanium", bucket="plate", segs=28)
        # Radiant plasma induction gap glowing right inside each coil collar!
        b.add_cyl((0.0, 0.0, cz - 0.025), (0.0, 0.0, cz + 0.025), r_out + 0.065, r_out + 0.065, mat="orb_emissive_reactor" if iz % 2 == 0 else "orb_emissive_amber", bucket="raw", segs=28)
        # Radial copper/gold thermal heat-exchanger cooling fins around middle coils
        if iz in (2, 3, 4):
            for k in range(16):
                ang = k * (2.0 * math.pi / 16.0)
                fx, fy = math.cos(ang) * (r_out + 0.14), math.sin(ang) * (r_out + 0.14)
                b.add_box((fx, fy, cz), (0.28, 0.045, h_c * 0.85), mat="orb_thermal_gold" if is_mid else "orb_hull_titanium", bucket="fine", rot=(0, 0, ang))

    # 6 Heavy Vertical Armored Structural Cage Pillars & Hydraulic Damper Struts framing the plasma core!
    for k in range(6):
        ang = k * (math.pi / 3.0)
        nx, ny = math.cos(ang), math.sin(ang)
        b.add_box((nx * 1.46, ny * 1.46, 3.60), (0.28, 0.26, 5.80), mat="orb_hull_white", bucket="chunky", rot=(0, 0, ang))
        b.add_box((nx * 1.62, ny * 1.62, 3.60), (0.12, 0.18, 5.20), mat="orb_accent_primary", bucket="plate", rot=(0, 0, ang))
        b.add_bolt_row((nx * 1.68, ny * 1.68, 1.20), (nx * 1.68, ny * 1.68, 5.95), 8, (nx, ny, 0), radius=0.022)
        # Lower & upper angled hydraulic stabilizer rams
        b.add_hydraulic_ram((nx * 1.92, ny * 1.92, 0.42), (nx * 1.50, ny * 1.50, 1.55), cyl_r=0.075, rod_r=0.042)
        b.add_hydraulic_ram((nx * 1.92, ny * 1.92, 6.72), (nx * 1.50, ny * 1.50, 5.55), cyl_r=0.075, rod_r=0.042)

    # 6 Heavy Sweeping Bezier Cryogenic Coolant Conduits & Power Bus Hoses curving out to the deck floor!
    for k in range(6):
        ang = k * (math.pi / 3.0) + math.pi / 6.0
        nx, ny = math.cos(ang), math.sin(ang)
        # Lower heavy coolant sweep (Z = 2.6 -> floor at R = 2.05m)
        b.add_bezier_hose(
            (nx * 1.32, ny * 1.32, 2.75),
            (nx * 2.15, ny * 2.15, 2.40),
            (nx * 2.25, ny * 2.25, 0.95),
            (nx * 1.88, ny * 1.88, 0.08),
            radius=0.082, mat="orb_cable_dark" if k % 2 == 0 else "orb_accent_orange",
            steps=24, radial_segs=10,
        )
        # Upper cryogenic sweep (Z = 4.5 -> ceiling at R = 2.0m)
        b.add_bezier_hose(
            (nx * 1.32, ny * 1.32, 4.45),
            (nx * 2.12, ny * 2.12, 4.85),
            (nx * 2.20, ny * 2.20, 6.15),
            (nx * 1.85, ny * 1.85, 7.05),
            radius=0.074, mat="orb_hull_titanium" if k % 2 == 0 else "orb_cable_dark",
            steps=22, radial_segs=10,
        )

    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "prop_ground")
    b.add_collider_box((0.0, 0.0, 3.6), (3.8, 3.8, 7.2))


def _build_int_holo_starchart_table(b: OrbitalBuilder) -> None:
    """Hero panoramic lounge centerpiece: sleek octagonal star-system holo-map projector w/ orbital rings & planets!"""
    # Sculpted chamfered octagonal brushed-titanium pedestal base + recessed cyan under-glow!
    b.add_prism(oct_pts(1.38, 0.44), 0.0, 0.14, mat="orb_hull_dark", bucket="plate")
    b.add_prism(oct_pts(1.26, 0.40), 0.14, 0.21, mat="orb_emissive_cyan", bucket="raw")
    b.add_tapered_prism(oct_pts(1.24, 0.38), oct_pts(0.98, 0.30), 0.20, 0.68, mat="orb_hull_white", bucket="chunky")
    # Cantilevered octagonal console table deck (Z = 0.68..0.98)
    b.add_tapered_prism(oct_pts(1.00, 0.30), oct_pts(1.52, 0.48), 0.68, 0.90, mat="orb_hull_dark", bucket="plate")
    b.add_prism(oct_pts(1.52, 0.48), 0.90, 0.98, mat="orb_hull_titanium", bucket="plate")

    # Recessed dark obsidian holographic optical projection well (R = 1.02m, Z = 0.94..1.02 — ZERO blown-out white disc!)
    b.add_cyl((0.0, 0.0, 0.92), (0.0, 0.0, 1.015), 1.08, 1.04, mat="orb_hull_dark", bucket="frame", segs=32)
    b.add_cyl((0.0, 0.0, 0.96), (0.0, 0.0, 1.005), 0.98, 0.98, mat="orb_cable_dark", bucket="plate", segs=32)
    # Thin glowing cyan projector perimeter emitter ring framing the dark optical well!
    rim_pts = [Vector((math.cos(a) * 1.00, math.sin(a) * 1.00, 1.025)) for a in np.linspace(0.0, 2.0 * math.pi, 37)]
    b.add_tube_path(rim_pts, radius=0.016, mat="orb_emissive_cyan", bucket="raw", radial_segs=8, cap_ends=False)
    # Central optical projector lens aperture at bottom of dark well
    b.add_cyl((0.0, 0.0, 1.005), (0.0, 0.0, 1.035), 0.24, 0.18, mat="orb_hull_titanium", bucket="frame", segs=20)
    b.add_cyl((0.0, 0.0, 1.032), (0.0, 0.0, 1.042), 0.14, 0.14, mat="orb_emissive_cyan", bucket="raw", segs=18)

    # 8 Angled Operator Touch-Control UI Panels around octagonal rim (using patterned UI screens!)
    for k in range(8):
        ang = k * math.pi * 0.25
        nx, ny = math.cos(ang), math.sin(ang)
        px, py = nx * 1.28, ny * 1.28
        b.add_box((px, py, 1.01), (0.62, 0.32, 0.055), mat="orb_hull_dark", bucket="frame", rot=(0.24, 0.0, ang + math.pi * 0.5))
        # Crisp patterned UI touch console screen!
        b.add_ui_screen((nx * 1.27, ny * 1.27, 1.044), 0.48, 0.22, mat="orb_ui_screen_flight" if k % 2 == 0 else "orb_ui_screen_ops", rot=(math.pi * 0.5 - 0.24, 0.0, ang + math.pi * 0.5))

    # GLOWING 3D HOLOGRAPHIC STAR-SYSTEM PROJECTION FLOATING ABOVE TABLE (Z = 1.08..1.92m)!
    # 1. Central radiant golden-amber star sphere + equatorial flare ring
    b.add_sphere((0.0, 0.0, 1.48), 0.145, mat="orb_emissive_amber", bucket="raw", subdiv=3)
    star_halo = [Vector((math.cos(a) * 0.22, math.sin(a) * 0.22, 1.48 + 0.03 * math.sin(a * 2))) for a in np.linspace(0, 2.0 * math.pi, 33)]
    b.add_tube_path(star_halo, radius=0.008, mat="orb_emissive_warm", bucket="raw", radial_segs=6, cap_ends=False)

    # 2. Concentric & Inclined Glowing Cyan/Amber Orbital Trajectory Rings + Holographic Planets!
    orbits = [
        (0.36, 0.08, 0.10, 0.4,  0.048, "orb_emissive_cyan",  "orb_emissive_warm"),
        (0.58, -0.14, 0.16, 1.8, 0.072, "orb_emissive_cyan",  "orb_emissive_cyan"),
        (0.80, 0.16, -0.10, 3.6, 0.095, "orb_emissive_cyan",  "orb_emissive_amber"),
        (0.98, -0.10, -0.14, 5.1, 0.058, "orb_emissive_amber", "orb_emissive_green"),
    ]
    for r_orb, tilt_x, tilt_y, p_ang, p_rad, ring_mat, planet_mat in orbits:
        pts_o = []
        for a in np.linspace(0.0, 2.0 * math.pi, 41):
            x = math.cos(a) * r_orb
            y = math.sin(a) * r_orb
            z = 1.48 + x * tilt_x + y * tilt_y
            pts_o.append(Vector((x, y, z)))
        b.add_tube_path(pts_o, radius=0.009, mat=ring_mat, bucket="raw", radial_segs=6, cap_ends=False)
        # Holographic planet sphere + vertical telemetry drop-stem down to glass emitter plate!
        px = math.cos(p_ang) * r_orb
        py = math.sin(p_ang) * r_orb
        pz = 1.48 + px * tilt_x + py * tilt_y
        b.add_sphere((px, py, pz), p_rad, mat=planet_mat, bucket="raw", subdiv=2)
        b.add_cyl((px, py, 1.03), (px, py, pz - p_rad), 0.005, 0.005, mat="orb_emissive_cyan", bucket="raw", segs=6)
        # Planetary ring around largest gas-giant hologram!
        if p_rad > 0.085:
            gr = [Vector((px + math.cos(a) * 0.15, py + math.sin(a) * 0.15, pz + math.sin(a) * 0.05)) for a in np.linspace(0, 2.0 * math.pi, 25)]
            b.add_tube_path(gr, radius=0.006, mat="orb_emissive_warm", bucket="raw", radial_segs=5, cap_ends=False)

    # Base holographic compass grid crosshairs at Z = 1.06m
    for g in (-0.60, -0.30, 0.0, +0.30, +0.60):
        sp = math.sqrt(max(0.05, 0.90 * 0.90 - g * g))
        b.add_cyl((-sp, g, 1.05), (+sp, g, 1.05), 0.005, 0.005, mat="orb_emissive_cyan", bucket="raw", segs=6)
        b.add_cyl((g, -sp, 1.05), (g, +sp, 1.05), 0.005, 0.005, mat="orb_emissive_cyan", bucket="raw", segs=6)

    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "prop_ground")
    b.add_collider_box((0.0, 0.0, 0.55), (3.0, 3.0, 1.1))


def _build_int_flight_ops_console(b: OrbitalBuilder) -> None:
    """Curved orbital traffic-control workstation w/ 3 crisp patterned UI displays, switches & matte-fabric chairs!"""
    # Curved wraparound white-ceramic & dark-titanium flight-control console desk (3.4m wide, facing -Y!)
    # Center desk bay + angled left/right wings (+/-22 deg)
    wing_specs = [
        (0.0,   0.00, 0.00,  1.22, "orb_ui_screen_flight"),
        (-1.12, -0.22, +0.36, 1.08, "orb_ui_screen_ops"),
        (+1.12, -0.22, -0.36, 1.08, "orb_ui_screen_kiosk"),
    ]
    for wx, wy, wyaw, ww, ui_mat in wing_specs:
        c = Vector((wx, wy, 0.0))
        rm = Matrix.Rotation(wyaw, 4, "Z")

        def xp(dx: float, dy: float, dz: float) -> tuple[float, float, float]:
            return tuple(c + (rm @ Vector((dx, dy, dz))))

        # Sculpted pedestal legs, lower recessed modesty panel & glowing base kick-strip
        b.add_box(xp(0.0, 0.24, 0.38), (ww * 0.92, 0.52, 0.72), mat="orb_hull_white", bucket="chunky", rot=(0, 0, wyaw))
        b.add_box(xp(0.0, -0.02, 0.08), (ww * 0.86, 0.08, 0.06), mat="orb_emissive_cyan", bucket="raw", rot=(0, 0, wyaw))
        # Cantilevered chamfered worktop deck (Z = 0.76)
        b.add_box(xp(0.0, 0.02, 0.77), (ww * 1.02, 0.86, 0.09), mat="orb_hull_dark", bucket="plate", rot=(0, 0, wyaw))
        # Sloped illuminated tactile switch bank & orbital vector keyboard panel!
        b.add_box(xp(0.0, -0.14, 0.85), (ww * 0.78, 0.34, 0.065), mat="orb_hull_titanium", bucket="frame", rot=(0.20, 0, wyaw))
        b.add_ui_screen(xp(0.0, -0.15, 0.89), ww * 0.66, 0.24, mat="orb_ui_screen_ops", rot=(math.pi * 0.5 - 0.20, 0, wyaw))
        # Articulated monitor riser stalk & beveled high-res tactical UI display bezel!
        b.add_box(xp(0.0, 0.34, 1.12), (0.24, 0.14, 0.68), mat="orb_hull_dark", bucket="frame", rot=(0, 0, wyaw))
        b.add_box(xp(0.0, 0.20, 1.42), (ww * 0.90, 0.08, 0.62), mat="orb_hull_dark", bucket="plate", rot=(0.14, 0, wyaw))
        b.add_box(xp(0.0, 0.24, 1.42), (ww * 0.94, 0.05, 0.66), mat="orb_hull_white", bucket="plate", rot=(0.14, 0, wyaw))
        # CRISP PATTERNED TACTICAL/ORBITAL UI DISPLAY (NEVER blank white!)
        b.add_ui_screen(xp(0.0, 0.15, 1.42), ww * 0.80, 0.50, mat=ui_mat, rot=(0.14, 0, wyaw))
        # Small top-bezel LED status pips
        for lx in (-0.28, -0.10, +0.10, +0.28):
            b.add_box(xp(lx, 0.16, 1.72), (0.06, 0.03, 0.03), mat="orb_emissive_green" if lx < 0.2 else "orb_emissive_amber", bucket="raw", rot=(0.14, 0, wyaw))

    # Central dual-axis spacecraft docking flight-stick & throttle quadrant!
    b.add_cyl((0.36, -0.18, 0.82), (0.36, -0.18, 1.02), 0.020, 0.014, mat="orb_hull_dark", bucket="fine", segs=10)
    b.add_cyl((0.36, -0.18, 1.00), (0.36, -0.18, 1.07), 0.032, 0.026, mat="orb_accent_orange", bucket="fine", segs=10)

    # 2 Ergonomic Aerospace Swivel Chairs w/ STRICTLY MATTE WOVEN FABRIC CUSHIONS (ZERO diamond plate!)
    for cx, cy, cyaw in ((-0.74, -0.92, 0.24), (+0.74, -0.92, -0.24)):
        # Polished chrome hydraulic column & 5-spoke aluminum spider base
        b.add_cyl((cx, cy, 0.08), (cx, cy, 0.45), 0.040, 0.034, mat="orb_chrome", bucket="frame", segs=12)
        for k in range(5):
            ang = k * (2.0 * math.pi / 5.0) + cyaw
            fx, fy = cx + math.cos(ang) * 0.32, cy + math.sin(ang) * 0.32
            b.add_strut((cx, cy, 0.09), (fx, fy, 0.045), w=0.04, h=0.035, mat="orb_hull_dark", bucket="frame")
            b.add_cyl((fx, fy, 0.0), (fx, fy, 0.05), 0.028, 0.028, mat="orb_cable_dark", bucket="fine", segs=8)
        # Sculpted white aerospace outer shell + plush matte-fabric seat & contoured headrest cushions!
        b.add_sculpted_cushion((cx, cy, 0.48), (0.50, 0.48, 0.11), rot_z=cyaw, mat="orb_lounge_fabric", subdiv=2)
        bx = cx - math.sin(cyaw) * 0.22
        by = cy - math.cos(cyaw) * 0.22
        b.add_box((bx, by - math.cos(cyaw) * 0.05, 0.84), (0.48, 0.06, 0.62), mat="orb_hull_white", bucket="plate", rot=(-0.14, 0, cyaw))
        b.add_sculpted_cushion((bx + math.sin(cyaw) * 0.03, by + math.cos(cyaw) * 0.03, 0.84), (0.44, 0.11, 0.56), rot_z=cyaw, mat="orb_lounge_fabric", subdiv=2)

    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "prop_ground")
    b.add_collider_box((0.0, -0.35, 0.90), (3.4, 1.9, 1.8))


def _build_int_lounge_seating_4m(b: OrbitalBuilder) -> None:
    """Sleek curved orbital passenger lounge seating pod (3.8m) w/ matte woven fabric cushions, side tables & soft base strip!"""
    # Gentle 4-segment panoramic arc curving around a social radius R = 4.6m (facing +Y toward viewport/holo-table!)
    n_pods = 4
    arc_span = math.radians(46.0)
    r_arc = 4.60

    def arc_pt(r: float, ang: float, z: float) -> Vector:
        return Vector((r * math.sin(ang), r_arc - r * math.cos(ang), z))

    # Sculpted curved white-ceramic outer shell + recessed glowing warm base light plinth
    for i in range(n_pods):
        a0 = -arc_span * 0.5 + (arc_span * i) / n_pods
        a1 = -arc_span * 0.5 + (arc_span * (i + 1)) / n_pods
        am = 0.5 * (a0 + a1)
        chord = (arc_pt(r_arc, a1, 0) - arc_pt(r_arc, a0, 0)).length

        # Recessed dark plinth + soft warm architectural floor glow strip!
        b.add_box(tuple(arc_pt(r_arc - 0.04, am, 0.08)), (chord * 0.96, 0.72, 0.16), mat="orb_hull_dark", bucket="plate", rot=(0, 0, am))
        b.add_box(tuple(arc_pt(r_arc - 0.36, am, 0.045)), (chord * 0.90, 0.06, 0.05), mat="orb_emissive_warm", bucket="raw", rot=(0, 0, am))
        # Sleek sculpted white-ceramic seating shell (seat base & curved wraparound backrest)
        b.add_box(tuple(arc_pt(r_arc, am, 0.28)), (chord * 0.98, 0.88, 0.24), mat="orb_hull_white", bucket="chunky", rot=(0, 0, am))
        b.add_box(tuple(arc_pt(r_arc + 0.38, am, 0.68)), (chord * 0.98, 0.16, 0.66), mat="orb_hull_white", bucket="chunky", rot=(-0.16, 0, am))
        # Plush sculpted MATTE WOVEN FABRIC seat & backrest cushions (STRICTLY orb_lounge_fabric — NEVER diamond plate!)
        b.add_sculpted_cushion(tuple(arc_pt(r_arc - 0.06, am, 0.45)), (chord * 0.88, 0.68, 0.17), rot_z=am, mat="orb_lounge_fabric", subdiv=3)
        b.add_sculpted_cushion(tuple(arc_pt(r_arc + 0.24, am, 0.74)), (chord * 0.86, 0.20, 0.46), rot_z=am, mat="orb_lounge_fabric", subdiv=3)
        # Brushed titanium seat divider armrest
        if i < n_pods - 1:
            b.add_box(tuple(arc_pt(r_arc - 0.05, a1, 0.56)), (0.09, 0.58, 0.24), mat="orb_hull_titanium", bucket="plate", rot=(0, 0, a1))

    # Integrated sculptural end side-tables with glowing warm passenger reading lamps!
    for end_ang in (-arc_span * 0.56, +arc_span * 0.56):
        pt = arc_pt(r_arc - 0.04, end_ang, 0.0)
        b.add_cyl(tuple(pt), tuple(pt + Vector((0, 0, 0.54))), 0.22, 0.28, mat="orb_hull_dark", bucket="plate", segs=16)
        b.add_cyl(tuple(pt + Vector((0, 0, 0.54))), tuple(pt + Vector((0, 0, 0.60))), 0.36, 0.34, mat="orb_hull_titanium", bucket="plate", segs=20)
        # Warm lounge table lamp cylinder
        b.add_cyl(tuple(pt + Vector((0, 0, 0.60))), tuple(pt + Vector((0, 0, 0.78))), 0.08, 0.07, mat="orb_emissive_warm", bucket="raw", segs=14)
        b.add_cyl(tuple(pt + Vector((0, 0, 0.78))), tuple(pt + Vector((0, 0, 0.82))), 0.10, 0.08, mat="orb_hull_dark", bucket="fine", segs=14)

    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "prop_ground")
    b.add_collider_box((0.0, 0.25, 0.55), (4.2, 1.35, 1.1))


# ===========================================================================
# CATEGORY 3: Orbital Deck & Interior Storytelling Props (9 parts)
# ===========================================================================

def _build_eva_suit_locker_4m(b: OrbitalBuilder) -> None:
    """Illuminated recessed 3-bay EVA spacesuit locker holding sculpted armored pressure suits, helmets & tether packs!"""
    # Heavy 3-bay recessed locker cabinet (3.60m W x 0.90m D x 2.52m H, open face toward -Y!)
    b.add_box((0.0, 0.05, 0.10), (3.60, 0.90, 0.20), mat="orb_hull_dark", bucket="chunky")
    b.add_box((0.0, 0.44, 1.32), (3.56, 0.12, 2.40), mat="orb_hull_white", bucket="chunky")
    b.add_box((0.0, 0.05, 2.46), (3.64, 0.94, 0.16), mat="orb_hull_dark", bucket="chunky")
    # 4 Vertical partition walls separating 3 EVA suit bays
    for px in (-1.74, -0.58, +0.58, +1.74):
        b.add_box((px, 0.05, 1.32), (0.11, 0.86, 2.34), mat="orb_hull_titanium", bucket="plate")
    # Overhead warm-white + cyan bay status illumination bar & hazard header
    b.add_box((0.0, -0.38, 2.38), (3.44, 0.12, 0.10), mat="orb_accent_hazard", bucket="frame")
    for bx in (-1.16, 0.0, +1.16):
        b.add_box((bx, -0.10, 2.36), (0.86, 0.16, 0.05), mat="orb_emissive_warm", bucket="raw")
        b.add_box((bx, +0.34, 2.24), (0.68, 0.06, 0.08), mat="orb_emissive_cyan", bucket="raw")
        # Perforated boot drain grate inside each bay
        b.add_box((bx, 0.0, 0.21), (0.96, 0.68, 0.03), mat="orb_deck_grate", bucket="frame")

    # 3 SCULPTED ARMORED EVA SPACESUITS + GOLD-VISOR HELMETS + LIFE-SUPPORT PACKS hanging inside bays!
    for idx, bx in enumerate((-1.16, 0.0, +1.16)):
        suit_mat = "orb_hull_white" if idx != 1 else "orb_accent_orange"
        # Backpack PLSS life-support unit mounted to rear rack
        b.add_box((bx, +0.24, 1.38), (0.44, 0.22, 0.64), mat="orb_hull_titanium", bucket="plate")
        b.add_cyl((bx - 0.12, +0.26, 1.12), (bx - 0.12, +0.26, 1.66), 0.085, 0.085, mat="orb_accent_orange", bucket="frame", segs=12)
        b.add_cyl((bx + 0.12, +0.26, 1.12), (bx + 0.12, +0.26, 1.66), 0.085, 0.085, mat="orb_thermal_gold", bucket="frame", segs=12)
        # Sculpted armored hard-upper-torso (HUT) cuirass & chest telemetry pack
        b.add_sphere((bx, +0.04, 1.38), 0.26, mat=suit_mat, bucket="sculpt", subdiv=3, scale_xyz=(1.05, 0.72, 1.25))
        b.add_box((bx, -0.14, 1.40), (0.24, 0.10, 0.18), mat="orb_hull_dark", bucket="fine")
        b.add_box((bx, -0.195, 1.42), (0.14, 0.02, 0.07), mat="orb_emissive_green", bucket="raw")
        # Neck pressure locking ring
        b.add_cyl((bx, +0.04, 1.68), (bx, +0.04, 1.76), 0.155, 0.155, mat="orb_chrome", bucket="frame", segs=16)
        # Sculpted EVA Helmet with reflective GOLD-TINTED VISOR (resting in top helmet cradle at Z = 2.02m or on collar!)
        hz = 1.94 if idx != 2 else 2.06
        b.add_sphere((bx, +0.02, hz), 0.175, mat=suit_mat, bucket="sculpt", subdiv=3, scale_xyz=(0.98, 1.08, 1.02))
        b.add_sphere((bx, -0.09, hz + 0.01), 0.135, mat="orb_glass_visor", bucket="sculpt", subdiv=2, scale_xyz=(1.04, 0.78, 0.88))
        # Articulated shoulders, arms & pressurized legs with ribbed knee/elbow joints & magnetic boots!
        for sx in (-1.0, 1.0):
            # Arm
            b.add_cyl((bx + sx * 0.25, +0.04, 1.56), (bx + sx * 0.32, -0.02, 1.16), 0.072, 0.058, mat=suit_mat, bucket="sculpt", segs=12)
            b.add_cyl((bx + sx * 0.32, -0.02, 1.16), (bx + sx * 0.30, -0.08, 0.90), 0.058, 0.048, mat="orb_hull_dark", bucket="frame", segs=10)
            # Leg & mag-lock EVA boot
            b.add_cyl((bx + sx * 0.12, +0.04, 1.06), (bx + sx * 0.13, +0.02, 0.42), 0.095, 0.078, mat=suit_mat, bucket="sculpt", segs=12)
            b.add_box((bx + sx * 0.13, -0.04, 0.30), (0.14, 0.28, 0.16), mat="orb_hull_dark", bucket="plate")
        # Coiled Bezier EVA safety umbilical tether hanging on side hook!
        b.add_bezier_hose((bx + 0.42, +0.22, 1.65), (bx + 0.46, +0.05, 1.25), (bx + 0.44, -0.05, 0.90), (bx + 0.38, +0.18, 0.75), radius=0.022, mat="orb_accent_hazard", steps=16, radial_segs=8)

    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "prop_ground")
    b.add_collider_box((0.0, 0.05, 1.26), (3.64, 0.94, 2.54))


def _build_cargo_pod_container(b: OrbitalBuilder) -> None:
    """Standardized magnetized zero-G hexagonal/chamfered orbital freight pod w/ grapple lugs & stencil stripe."""
    # Chamfered hexagonal/octagonal horizontal orbital freight container (2.40m X x 1.56m Y x 1.48m Z)
    prof_yz = [
        (-0.56, 0.12), (+0.56, 0.12),
        (+0.78, 0.42), (+0.78, 1.12),
        (+0.54, 1.44), (-0.54, 1.44),
        (-0.78, 1.12), (-0.78, 0.42),
    ]
    b.add_extrude_yz(prof_yz, -1.16, +1.16, mat="orb_hull_white", bucket="chunky")
    # 4 External heavy dark-metal structural shock ribs & magnetic clamping skids!
    for rx in (-1.12, -0.42, +0.42, +1.12):
        rib_yz = [(y * 1.05, 0.06 + (z - 0.12) * 1.05) for y, z in prof_yz]
        b.add_extrude_yz(rib_yz, rx - 0.075, rx + 0.075, mat="orb_hull_dark", bucket="plate")
    # Bottom zero-G mag-lock skid rails
    for sy in (-0.52, +0.52):
        b.add_box((0.0, sy, 0.05), (2.36, 0.18, 0.10), mat="orb_hull_dark", bucket="plate")
    # Faction color identity stripe + hazard corner bumpers
    b.add_box((0.0, 0.0, 0.78), (2.20, 1.62, 0.24), mat="orb_accent_primary", bucket="plate")
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            # Zero-G robotic arm grapple lugs at top & bottom corners!
            b.add_box((sx * 1.18, sy * 0.62, 1.38), (0.18, 0.18, 0.16), mat="orb_accent_hazard", bucket="frame")
            b.add_cyl((sx * 1.24, sy * 0.62, 1.38), (sx * 1.34, sy * 0.62, 1.38), 0.032, 0.032, mat="orb_chrome", bucket="fine", segs=10)
    # Recessed end cargo hatch doors + manifest telemetry status LED!
    for sx in (-1.0, 1.0):
        b.add_box((sx * 1.18, 0.0, 0.78), (0.08, 1.02, 0.96), mat="orb_hull_titanium", bucket="plate")
        b.add_box((sx * 1.22, -0.32, 1.08), (0.04, 0.18, 0.08), mat="orb_emissive_green", bucket="raw")
        b.add_cyl((sx * 1.24, +0.26, 0.66), (sx * 1.24, +0.26, 0.94), 0.018, 0.018, mat="orb_accent_orange", bucket="fine", segs=8)

    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "prop_ground")
    b.add_collider_box((0.0, 0.0, 0.75), (2.5, 1.65, 1.5))


def _build_repair_drone_cradle(b: OrbitalBuilder) -> None:
    """Compact thruster-equipped orbital maintenance drone docked in charging cradle w/ twin manipulator claws!"""
    # Illuminated Mag-Lock Charging Cradle Pedestal (Z = 0.0..0.72)
    b.add_prism(oct_pts(0.86, 0.28), 0.0, 0.14, mat="orb_hull_dark", bucket="chunky")
    b.add_prism(oct_pts(0.76, 0.24), 0.14, 0.20, mat="orb_emissive_cyan", bucket="raw")
    b.add_tapered_prism(oct_pts(0.74, 0.24), oct_pts(0.62, 0.20), 0.20, 0.56, mat="orb_hull_titanium", bucket="plate")
    # 4 Articulated cradle retention fingers gripping drone chassis
    for k in range(4):
        ang = k * math.pi * 0.5 + math.pi * 0.25
        nx, ny = math.cos(ang), math.sin(ang)
        b.add_strut((nx * 0.55, ny * 0.55, 0.45), (nx * 0.72, ny * 0.72, 0.92), w=0.09, h=0.09, mat="orb_hull_dark", bucket="frame")
        b.add_box((nx * 0.70, ny * 0.70, 0.95), (0.14, 0.14, 0.10), mat="orb_accent_hazard", bucket="fine", rot=(0, 0, ang))
    # Rear diagnostic charging pylon + umbilical cord plugged into drone!
    b.add_box((0.0, +0.76, 0.88), (0.56, 0.22, 1.48), mat="orb_hull_dark", bucket="plate")
    b.add_ui_screen((0.0, +0.64, 1.32), 0.38, 0.28, mat="orb_ui_screen_ops", rot=(0.0, 0.0, 0.0))
    b.add_bezier_hose((0.14, +0.66, 0.95), (0.35, +0.52, 0.78), (0.38, +0.26, 0.85), (0.28, +0.12, 1.08), radius=0.026, mat="orb_accent_orange", steps=16)

    # Compact High-Poly Spherical/Faceted Orbital Maintenance Drone docked at Z = 1.18m!
    dz = 1.18
    b.add_sphere((0.0, 0.0, dz), 0.46, mat="orb_hull_white", bucket="sculpt", subdiv=3)
    # Equatorial dark-titanium sensor belt & orange high-vis work bands
    b.add_cyl((0.0, 0.0, dz - 0.12), (0.0, 0.0, dz + 0.12), 0.49, 0.49, mat="orb_hull_dark", bucket="plate", segs=24)
    b.add_cyl((0.0, 0.0, dz + 0.12), (0.0, 0.0, dz + 0.18), 0.46, 0.43, mat="orb_accent_orange", bucket="plate", segs=24)
    # Forward optical stereo camera turret & glowing cyan scanner eye (facing -Y!)
    b.add_cyl((0.0, -0.34, dz + 0.04), (0.0, -0.54, dz + 0.04), 0.16, 0.13, mat="orb_hull_dark", bucket="frame", segs=16)
    b.add_cyl((0.0, -0.52, dz + 0.04), (0.0, -0.56, dz + 0.04), 0.10, 0.10, mat="orb_emissive_cyan", bucket="raw", segs=16)
    # 4 Corner RCS cold-gas thruster quads around drone shell
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            b.add_box((sx * 0.42, +0.16, dz + sz * 0.24), (0.16, 0.16, 0.14), mat="orb_hull_titanium", bucket="frame")
            b.add_cyl((sx * 0.48, +0.16, dz + sz * 0.24), (sx * 0.56, +0.16, dz + sz * 0.24), 0.032, 0.052, mat="orb_hull_dark", bucket="fine", segs=10)
    # Twin Articulated Front Manipulator Claws & Plasma Cutter Tool!
    for sx in (-1.0, 1.0):
        p0 = Vector((sx * 0.34, -0.26, dz - 0.14))
        p1 = Vector((sx * 0.48, -0.62, dz - 0.22))
        p2 = Vector((sx * 0.26, -0.88, dz - 0.12))
        b.add_strut(tuple(p0), tuple(p1), w=0.065, h=0.065, mat="orb_hull_titanium", bucket="frame")
        b.add_sphere(tuple(p1), 0.055, mat="orb_accent_orange", bucket="fine", subdiv=2)
        b.add_strut(tuple(p1), tuple(p2), w=0.052, h=0.052, mat="orb_hull_dark", bucket="frame")
        # Twin gripper pincer fingers
        b.add_strut(tuple(p2), tuple(p2 + Vector((-sx * 0.06, -0.14, +0.05))), w=0.025, h=0.025, mat="orb_chrome", bucket="fine")
        b.add_strut(tuple(p2), tuple(p2 + Vector((-sx * 0.06, -0.14, -0.05))), w=0.025, h=0.025, mat="orb_chrome", bucket="fine")
    # Dorsal status strobe & antenna whip
    b.add_beacon_pod((0.0, 0.0, dz + 0.44), (0, 0, 1), mat_emissive="orb_emissive_amber", scale=0.65)

    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "prop_ground")
    b.add_collider_box((0.0, -0.05, 0.92), (1.75, 1.85, 1.85))


def _build_coolant_manifold_wall(b: OrbitalBuilder) -> None:
    """Dense wall-mounted aerospace mechanical cluster (3.2m x 2.6m) w/ pipes, gauges, red shutoff wheels & hoses."""
    # Backing dark structural frame rail bolted to bulkhead wall (faces -Y!)
    b.add_box((0.0, +0.20, 1.35), (3.20, 0.10, 2.52), mat="orb_hull_dark", bucket="plate")
    for hz in (0.35, 1.35, 2.35):
        b.add_box((0.0, +0.14, hz), (3.16, 0.14, 0.12), mat="orb_hull_titanium", bucket="frame")

    # 6 Vertical & Horizontal Color-Coded Cryogenic/Coolant Header Pipes w/ Bolted Flanges!
    vpipes = [
        (-1.26, 0.095, "orb_accent_orange"),
        (-0.88, 0.075, "orb_hull_titanium"),
        (-0.54, 0.068, "orb_cable_dark"),
        (+0.54, 0.088, "orb_hull_white"),
        (+0.94, 0.075, "orb_accent_primary"),
        (+1.28, 0.095, "orb_accent_orange"),
    ]
    for px, pr, pm in vpipes:
        b.add_cyl((px, +0.02, 0.05), (px, +0.02, 2.62), pr, pr, mat=pm, bucket="frame", segs=14)
        for fz in (0.35, 1.35, 2.35):
            b.add_cyl((px, +0.02, fz - 0.045), (px, +0.02, fz + 0.045), pr * 1.48, pr * 1.48, mat="orb_hull_dark", bucket="fine", segs=12)

    # Central Pressurized Heat-Exchanger Manifold Drum + Gold MLI Wrap + Diagnostic Strip!
    b.add_cyl((0.0, +0.02, 0.45), (0.0, +0.02, 2.22), 0.30, 0.30, mat="orb_hull_titanium", bucket="plate", segs=20)
    b.add_mli_foil_collar((0.0, +0.02, 0.65), (0.0, +0.02, 1.35), radius=0.33, mat="orb_thermal_gold", seed=141)
    b.add_box((0.0, -0.26, 1.82), (0.42, 0.10, 0.34), mat="orb_hull_dark", bucket="frame")
    b.add_ui_screen((0.0, -0.32, 1.82), 0.34, 0.24, mat="orb_ui_screen_ops", rot=(0, 0, 0))

    # 3 Red Spoked Manual Emergency Shutoff Handwheels + Analog Pressure Gauges!
    for wx, wz in ((-1.26, 1.20), (-0.88, 1.55), (+1.28, 1.20)):
        # Valve stem & circular spoked red wheel facing -Y!
        b.add_cyl((wx, +0.02, wz), (wx, -0.18, wz), 0.038, 0.032, mat="orb_chrome", bucket="fine", segs=10)
        wheel_pts = [Vector((wx + math.cos(a) * 0.145, -0.19, wz + math.sin(a) * 0.145)) for a in np.linspace(0, 2.0 * math.pi, 17)]
        b.add_tube_path(wheel_pts, radius=0.018, mat="orb_emissive_red" if False else "orb_accent_orange", bucket="frame", radial_segs=8, cap_ends=False)
        for sa in (0.0, math.pi * 0.5, math.pi, math.pi * 1.5):
            b.add_cyl((wx, -0.19, wz), (wx + math.cos(sa) * 0.145, -0.19, wz + math.sin(sa) * 0.145), 0.014, 0.014, mat="orb_accent_orange", bucket="fine", segs=6)
    # Circular illuminated pressure dials
    for gx, gz in ((-0.54, 1.85), (+0.54, 1.85), (+0.94, 1.85)):
        b.add_cyl((gx, -0.02, gz), (gx, -0.12, gz), 0.095, 0.095, mat="orb_hull_dark", bucket="fine", segs=16)
        b.add_cyl((gx, -0.11, gz), (gx, -0.13, gz), 0.072, 0.072, mat="orb_emissive_cyan", bucket="raw", segs=16)

    # Sweeping braided Bezier expansion bypass loops across lower manifold!
    b.add_bezier_hose((-1.26, -0.04, 0.65), (-0.85, -0.34, 0.45), (-0.35, -0.34, 0.52), (0.0, -0.22, 0.72), radius=0.036, mat="orb_cable_dark", steps=16)
    b.add_bezier_hose((+1.28, -0.04, 0.65), (+0.85, -0.34, 0.45), (+0.35, -0.34, 0.52), (0.0, -0.22, 0.72), radius=0.036, mat="orb_cable_dark", steps=16)

    b.add_socket("wall_mount", (0.0, +0.25, 0.0), (0.0, 1.0, 0.0), "prop_ground")
    b.add_collider_box((0.0, 0.0, 1.35), (3.24, 0.62, 2.64))


def _build_terminal_kiosk_stand(b: OrbitalBuilder) -> None:
    """Freestanding sleek passenger waypoint/customs terminal w/ crisp patterned UI screen & glowing scan pad!"""
    # Sculpted chamfered base plinth + vertical aerospace monolith column (1.1m W x 0.85m D x 2.18m H, facing -Y!)
    b.add_prism(oct_pts(0.56, 0.18), 0.0, 0.12, mat="orb_hull_dark", bucket="plate")
    b.add_prism(oct_pts(0.48, 0.15), 0.12, 0.17, mat="orb_emissive_cyan", bucket="raw")
    b.add_box((0.0, +0.10, 1.12), (0.88, 0.36, 1.94), mat="orb_hull_white", bucket="chunky")
    # Dark beveled side cheeks & cobalt accent hood canopy
    for sx in (-1.0, 1.0):
        b.add_box((sx * 0.46, +0.06, 1.14), (0.08, 0.44, 1.96), mat="orb_hull_dark", bucket="plate")
    b.add_box((0.0, -0.02, 2.12), (0.98, 0.62, 0.14), mat="orb_accent_primary", bucket="plate")
    b.add_box((0.0, -0.24, 2.04), (0.76, 0.10, 0.05), mat="orb_emissive_warm", bucket="raw")

    # Large Crisp Patterned Vertical Departure / Customs UI Screen (NEVER blank white!)
    b.add_box((0.0, -0.07, 1.50), (0.78, 0.08, 0.86), mat="orb_hull_dark", bucket="frame", rot=(0.08, 0, 0))
    b.add_ui_screen((0.0, -0.12, 1.50), 0.68, 0.74, mat="orb_ui_screen_kiosk", rot=(0.08, 0, 0))

    # Cantilevered biometric ID scan shelf & glowing cyan palm-scanner pad (Z = 0.94m)
    b.add_box((0.0, -0.24, 0.92), (0.86, 0.42, 0.09), mat="orb_hull_titanium", bucket="plate")
    b.add_box((-0.18, -0.26, 0.97), (0.34, 0.24, 0.025), mat="orb_hull_dark", bucket="fine")
    b.add_box((-0.18, -0.26, 0.986), (0.26, 0.18, 0.012), mat="orb_emissive_cyan", bucket="raw")
    b.add_box((+0.22, -0.26, 0.97), (0.24, 0.22, 0.025), mat="orb_hull_dark", bucket="fine")
    b.add_box((+0.22, -0.26, 0.986), (0.16, 0.08, 0.012), mat="orb_emissive_green", bucket="raw")
    # Lower recessed luggage rest shelf
    b.add_box((0.0, -0.22, 0.34), (0.78, 0.36, 0.07), mat="orb_deck_grate", bucket="frame")

    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "prop_ground")
    b.add_collider_box((0.0, 0.0, 1.10), (1.05, 0.85, 2.20))


def _build_med_cryo_pod(b: OrbitalBuilder) -> None:
    """Armored glass-lid orbital stasis/medical bay pod w/ curved canopy, matte bed, cryo tanks & glowing vitals!"""
    # Heavy bolted aerospace stasis base plinth (2.38m X x 1.22m Y x 1.55m Z)
    b.add_prism(oct_pts(0.60, 0.16), 0.0, 0.14, mat="orb_hull_dark", bucket="chunky", matrix=Matrix.Diagonal((1.95, 1.0, 1.0, 1.0)))
    b.add_box((0.0, 0.0, 0.48), (2.26, 1.12, 0.68), mat="orb_hull_white", bucket="chunky")
    b.add_box((0.0, 0.0, 0.18), (2.06, 1.16, 0.08), mat="orb_emissive_cyan", bucket="raw")
    # Tailored ergonomic matte-fabric medical stasis mattress inside bed well!
    b.add_box((0.0, 0.0, 0.84), (1.96, 0.86, 0.10), mat="orb_hull_dark", bucket="plate")
    b.add_sculpted_cushion((-0.04, 0.0, 0.93), (1.82, 0.72, 0.14), rot_z=0.0, mat="orb_lounge_fabric", subdiv=3)
    b.add_sculpted_cushion((-0.72, 0.0, 1.02), (0.34, 0.44, 0.12), rot_z=0.0, mat="orb_lounge_fabric", subdiv=2)

    # Armored Tilted Curved Glass Stasis Canopy + External Structural Clamp Ribs (Z = 0.86..1.52)!
    # Curved glass canopy arch extruded along X in [-0.94, +0.94]
    arc_yz = []
    for k in range(11):
        a = math.pi * (k / 10.0)
        arc_yz.append((math.cos(a) * 0.46, 0.88 + math.sin(a) * 0.56))
    # Build thin-shell curved glass vault + dark structural clamp hoops
    bm_g = b._bm("raw")
    n_arc = len(arc_yz)
    v_w = [bm_g.verts.new(Vector((-0.92, y, z))) for y, z in arc_yz]
    v_e = [bm_g.verts.new(Vector((+0.92, y, z))) for y, z in arc_yz]
    gfaces = []
    for i in range(n_arc - 1):
        try:
            gfaces.append(bm_g.faces.new([v_w[i], v_w[i + 1], v_e[i + 1], v_e[i]]))
        except ValueError:
            pass
    b._tag_faces(gfaces, "orb_glass_viewport")
    # 3 External structural clamp ribs gripping canopy
    for rx in (-0.92, 0.0, +0.92):
        pts_rib = [Vector((rx, y * 1.04, z + 0.02)) for y, z in arc_yz]
        b.add_tube_path(pts_rib, radius=0.045, mat="orb_hull_titanium", bucket="frame", radial_segs=10)
    # Head-end life-support cryo-gas manifold tower + crisp vitals monitor display!
    b.add_box((-1.14, 0.0, 1.04), (0.34, 1.08, 1.12), mat="orb_hull_dark", bucket="chunky")
    for sy in (-0.34, +0.34):
        b.add_cyl((-1.26, sy, 0.52), (-1.26, sy, 1.38), 0.11, 0.11, mat="orb_thermal_gold" if sy > 0 else "orb_accent_primary", bucket="frame", segs=14)
    # Side vitals telemetry screen & green bio-status strip
    b.add_box((-0.62, -0.58, 1.18), (0.56, 0.08, 0.38), mat="orb_hull_dark", bucket="frame", rot=(0.20, 0, 0))
    b.add_ui_screen((-0.62, -0.63, 1.18), 0.46, 0.28, mat="orb_ui_screen_ops", rot=(0.20, 0, 0))
    b.add_box((+0.35, -0.58, 0.62), (0.95, 0.05, 0.07), mat="orb_emissive_green", bucket="raw")

    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "prop_ground")
    b.add_collider_box((0.0, 0.0, 0.78), (2.5, 1.3, 1.58))


def _build_tug_tractor_clamp(b: OrbitalBuilder) -> None:
    """External orbital docking umbilical claw & floodlight bar (2.8m x 2.2m x 1.8m) w/ hydraulic capture jaws."""
    # Heavy armored umbilical base turret & shock-absorber mounting ring
    b.add_cyl((0.0, 0.0, 0.0), (0.0, 0.0, 0.52), 0.96, 0.84, mat="orb_hull_dark", bucket="chunky", segs=20)
    b.add_mli_foil_collar((0.0, 0.0, 0.14), (0.0, 0.0, 0.44), radius=0.92, mat="orb_thermal_gold", seed=161)
    # Central telescopic docking collar & optical alignment target ring!
    b.add_cyl((0.0, 0.0, 0.52), (0.0, 0.0, 1.35), 0.54, 0.46, mat="orb_hull_titanium", bucket="plate", segs=20)
    b.add_cyl((0.0, 0.0, 1.28), (0.0, 0.0, 1.44), 0.62, 0.62, mat="orb_accent_hazard", bucket="frame", segs=20)
    b.add_cyl((0.0, 0.0, 1.42), (0.0, 0.0, 1.48), 0.44, 0.44, mat="orb_emissive_cyan", bucket="raw", segs=20)

    # Twin Massive Articulated Hydraulic Capture Jaws flanking the docking collar (+/-X)!
    for sx in (-1.0, 1.0):
        p_sh = (sx * 0.76, 0.0, 0.58)
        p_el = (sx * 1.32, 0.0, 1.26)
        p_tip = (sx * 0.88, 0.0, 1.88)
        b.add_strut(p_sh, p_el, w=0.22, h=0.34, mat="orb_hull_white", bucket="chunky")
        b.add_strut(p_el, p_tip, w=0.18, h=0.28, mat="orb_accent_hazard", bucket="plate")
        b.add_cyl((sx * 1.32, -0.22, 1.26), (sx * 1.32, +0.22, 1.26), 0.18, 0.18, mat="orb_hull_dark", bucket="frame", segs=14)
        # Dual hydraulic actuation rams driving each capture jaw
        b.add_hydraulic_ram((sx * 0.88, -0.22, 0.25), (sx * 1.18, -0.22, 1.08), cyl_r=0.068, rod_r=0.036)
        b.add_hydraulic_ram((sx * 0.88, +0.22, 0.25), (sx * 1.18, +0.22, 1.08), cyl_r=0.068, rod_r=0.036)
        # Rubber-faced mag-lock grip pad at jaw tip
        b.add_box((sx * 0.82, 0.0, 1.84), (0.12, 0.42, 0.28), mat="orb_cable_dark", bucket="frame", rot=(0, sx * 0.32, 0))
    # Twin High-Intensity Orbital Docking Floodlight Bars (+/-Y)!
    for sy in (-1.0, 1.0):
        b.add_box((0.0, sy * 0.92, 0.96), (1.32, 0.24, 0.26), mat="orb_hull_dark", bucket="plate", rot=(sy * 0.45, 0, 0))
        b.add_box((0.0, sy * 1.02, 1.04), (1.12, 0.06, 0.16), mat="orb_emissive_warm", bucket="raw", rot=(sy * 0.45, 0, 0))

    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "roof_mount")
    b.add_collider_box((0.0, 0.0, 0.96), (2.8, 2.2, 1.95))


def _build_zero_g_handrail_kit(b: OrbitalBuilder) -> None:
    """Modular yellow/titanium corridor grab-rails, magnetic boot-strip deck plates & emergency tether anchors (3.6m)."""
    # Wall-mounted dual horizontal & vertical zero-G astronaut grab-rails (Y = 0.0 wall mount, protruding -Y!)
    for gz in (1.05, 2.08):
        b.add_cyl((-1.72, -0.14, gz), (+1.72, -0.14, gz), 0.022, 0.022, mat="orb_accent_hazard", bucket="frame", segs=12)
        for bx in (-1.65, -0.55, +0.55, +1.65):
            b.add_box((bx, -0.04, gz), (0.10, 0.10, 0.14), mat="orb_hull_dark", bucket="fine")
            b.add_cyl((bx, 0.0, gz), (bx, -0.14, gz), 0.018, 0.018, mat="orb_hull_titanium", bucket="fine", segs=8)
    # 2 Vertical zero-G orientation handholds + emergency tether D-ring anchor plates + glowing guidance LEDs
    for vx in (-1.10, +1.10):
        b.add_cyl((vx, -0.14, 1.15), (vx, -0.14, 1.98), 0.020, 0.020, mat="orb_hull_titanium", bucket="frame", segs=10)
        b.add_box((vx, -0.03, 1.56), (0.22, 0.06, 0.22), mat="orb_accent_orange", bucket="fine")
        b.add_box((vx, -0.07, 1.56), (0.08, 0.04, 0.08), mat="orb_emissive_cyan", bucket="raw")
    # Magnetic boot-strip deck alignment plates on floor (Z = 0.0..0.025, Y = -0.52)
    for fx in (-1.20, 0.0, +1.20):
        b.add_box((fx, -0.52, 0.012), (0.96, 0.36, 0.024), mat="orb_hull_dark", bucket="plate")
        b.add_box((fx, -0.52, 0.024), (0.82, 0.07, 0.012), mat="orb_accent_hazard", bucket="fine")
        b.add_box((fx, -0.38, 0.024), (0.72, 0.035, 0.010), mat="orb_emissive_cyan", bucket="raw")

    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "prop_ground")
    b.add_collider_box((0.0, -0.15, 1.10), (3.6, 0.5, 2.2))


def _build_service_crate_pallet(b: OrbitalBuilder) -> None:
    """Strapped aerospace spare-part cases, pressurized RCS thruster canisters & tethered mobile tool chest on mag-pallet."""
    # Heavy aluminum mag-lock aerospace deck pallet (1.95m x 1.35m x 0.14m)
    b.add_box((0.0, 0.0, 0.07), (1.95, 1.35, 0.14), mat="orb_hull_dark", bucket="plate")
    b.add_box((0.0, 0.0, 0.14), (1.82, 1.22, 0.025), mat="orb_deck_grate", bucket="frame")
    for sx in (-0.92, +0.92):
        for sy in (-0.62, +0.62):
            b.add_box((sx, sy, 0.12), (0.16, 0.16, 0.14), mat="orb_accent_hazard", bucket="fine")

    # 2 Stacked Ribbed Aerospace Hardcases (Left side, X = -0.44) w/ corner latches & tie-down straps!
    b.add_box((-0.44, -0.12, 0.42), (0.92, 0.72, 0.52), mat="orb_hull_white", bucket="plate")
    for rx in (-0.74, -0.44, -0.14):
        b.add_box((rx, -0.12, 0.42), (0.06, 0.76, 0.54), mat="orb_hull_dark", bucket="frame")
    b.add_box((-0.48, -0.10, 0.86), (0.78, 0.58, 0.36), mat="orb_accent_primary", bucket="plate", rot=(0, 0, 0.08))
    b.add_box((-0.48, -0.39, 0.94), (0.24, 0.04, 0.08), mat="orb_emissive_green", bucket="raw", rot=(0, 0, 0.08))

    # Red/Orange Mobile Aerospace Tool Chest w/ Drawers & Chrome Pulls (Right-Front, X = +0.48, Y = -0.16)
    b.add_box((+0.48, -0.16, 0.54), (0.74, 0.56, 0.78), mat="orb_accent_orange", bucket="plate")
    for dz in (0.26, 0.42, 0.58, 0.74, 0.86):
        b.add_box((+0.48, -0.45, dz), (0.64, 0.03, 0.10), mat="orb_hull_dark", bucket="fine")
        b.add_cyl((+0.26, -0.48, dz), (+0.70, -0.48, dz), 0.012, 0.012, mat="orb_chrome", bucket="fine", segs=8)

    # 3 Pressurized RCS Thruster Gas Canisters in Retention Rack (Back-Right, Y = +0.36)
    for cx, cm in ((+0.12, "orb_thermal_gold"), (+0.44, "orb_hull_titanium"), (+0.74, "orb_accent_hazard")):
        b.add_cyl((cx, +0.36, 0.16), (cx, +0.36, 1.06), 0.125, 0.125, mat=cm, bucket="frame", segs=16)
        b.add_sphere((cx, +0.36, 1.06), 0.125, mat=cm, bucket="sculpt", subdiv=2)
        b.add_cyl((cx, +0.36, 1.18), (cx, +0.36, 1.28), 0.04, 0.03, mat="orb_chrome", bucket="fine", segs=10)
    # Retention cradle bar & coiled Bezier calibration tether
    b.add_box((+0.43, +0.36, 0.74), (0.86, 0.32, 0.08), mat="orb_hull_dark", bucket="frame")
    b.add_bezier_hose((+0.74, +0.36, 1.22), (+0.92, +0.10, 1.05), (+0.88, -0.18, 0.82), (+0.68, -0.18, 0.94), radius=0.022, mat="orb_cable_dark", steps=14)

    b.add_socket("base", (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), "prop_ground")
    b.add_collider_box((0.0, 0.0, 0.65), (2.0, 1.4, 1.32))


# ===========================================================================
# Canonical Registry of All 30 High-Poly Tier-1 Orbital Components
# ===========================================================================
ORB_COMPONENTS: dict[str, dict[str, Any]] = {
    # Category 1: Orbital Superstructure, Truss & Drydock Exterior (9 parts)
    "orb_truss_spine_8m": {
        "category": "1_orbital_exterior",
        "builder": _build_truss_spine_8m,
        "interior": False,
        "desc": "Open tubular aerospace lattice spine w/ gusset nodes, pressurized tunnel, MLI foil & rails",
    },
    "orb_hub_octagonal_8m": {
        "category": "1_orbital_exterior",
        "builder": _build_hub_octagonal_8m,
        "interior": False,
        "desc": "Heavy pressurized 8-port central station core hub w/ bolted armor, MLI blankets & docking collars",
    },
    "orb_hab_ring_sector_12m": {
        "category": "1_orbital_exterior",
        "builder": _build_hab_ring_sector_12m,
        "interior": False,
        "desc": "Curved 30-deg pressurized habitat ring arc (12 instances = 46m ring) w/ viewports & radiators",
    },
    "orb_drydock_cage_rib_12m": {
        "category": "1_orbital_exterior",
        "builder": _build_drydock_cage_rib_12m,
        "interior": False,
        "desc": "Open-frame orbital ship-repair drydock gantry arch w/ floodlights & articulated welding arm",
    },
    "orb_docking_pad_12m": {
        "category": "1_orbital_exterior",
        "builder": _build_docking_pad_12m,
        "interior": False,
        "pad_uv_span": 12.0,
        "no_helicopter_h_verified": True,
        "desc": "Vacuum-rated 12m sci-fi starship mag-lock pad (octagonal reticle, PAD 01, ZERO H!)",
    },
    "orb_hangar_bay_portal_12m": {
        "category": "1_orbital_exterior",
        "builder": _build_hangar_bay_portal_12m,
        "interior": False,
        "desc": "Heavy recessed pressurized ship hangar mouth w/ blast shutter & blue containment strip",
    },
    "orb_radiator_wing_12m": {
        "category": "1_orbital_exterior",
        "builder": _build_radiator_wing_12m,
        "interior": False,
        "desc": "Articulated 12m glowing-edge thermal heat-rejection louver wing on gimballed truss mast",
    },
    "orb_propellant_tank_cluster": {
        "category": "1_orbital_exterior",
        "builder": _build_propellant_tank_cluster,
        "interior": False,
        "desc": "Clustered spherical & cylindrical cryogenic propellant tanks w/ cage struts & gold MLI foil",
    },
    "orb_comms_sensor_spire": {
        "category": "1_orbital_exterior",
        "builder": _build_comms_sensor_spire,
        "interior": False,
        "desc": "14m orbital phased-array radar, articulated parabolic dishes & flashing aviation strobe mast",
    },

    # Category 2: Epic-Guide Modular Navigable Space Interiors (12 parts — >= 0.35m watertight shells!)
    "orb_int_seam_rib_frame": {
        "category": "2_navigable_interiors",
        "builder": _build_int_seam_rib_frame,
        "interior": True,
        "desc": "Chamfered full-arch structural bulkhead rib framing 4.0m interior joints w/ vertical light coves",
    },
    "orb_int_corridor_wall_4m": {
        "category": "2_navigable_interiors",
        "builder": _build_int_corridor_wall_4m,
        "interior": True,
        "desc": "Epic-guide recessed aerospace bulkhead bay (0.44m watertight) w/ pipe chase & floor kick-light",
    },
    "orb_int_viewport_wall_4m": {
        "category": "2_navigable_interiors",
        "builder": _build_int_viewport_wall_4m,
        "interior": True,
        "desc": "Floor-to-ceiling angled reinforced orbital panoramic viewport window w/ safety glass railing",
    },
    "orb_int_airlock_portal_4m": {
        "category": "2_navigable_interiors",
        "builder": _build_int_airlock_portal_4m,
        "interior": True,
        "desc": "Heavy octagonal pressurized docking airlock doorway (2.20m x 2.68m clear opening)",
        "navigable_portal": {"width": 2.20, "height": 2.68},
    },
    "orb_int_cove_ceiling_4m": {
        "category": "2_navigable_interiors",
        "builder": _build_int_cove_ceiling_4m,
        "interior": True,
        "desc": "Chamfered recessed light-cove orbital ceiling (0.42m watertight) w/ HVAC ducts & nozzles",
    },
    "orb_int_deck_grate_4m": {
        "category": "2_navigable_interiors",
        "builder": _build_int_deck_grate_4m,
        "interior": True,
        "desc": "Brushed composite & recessed steel deck grating over illuminated under-floor cable trenches",
    },
    "orb_int_concourse_arch_8m": {
        "category": "2_navigable_interiors",
        "builder": _build_int_concourse_arch_8m,
        "interior": True,
        "desc": "Sweeping 8.0m x 7.2m double-height vaulted orbital concourse arch rib w/ recessed light ribbons",
    },
    "orb_int_catwalk_stair_4m": {
        "category": "2_navigable_interiors",
        "builder": _build_int_catwalk_stair_4m,
        "interior": True,
        "desc": "Two-deck aerospace perforated grating staircase climbing 3.6m over 4.0m w/ yellow handrails",
    },
    "orb_int_fusion_reactor_core": {
        "category": "2_navigable_interiors",
        "builder": _build_int_fusion_reactor_core,
        "interior": True,
        "desc": "Hero two-storey magnetic-confinement fusion core w/ glowing plasma coils & Bezier coolant hoses",
    },
    "orb_int_holo_starchart_table": {
        "category": "2_navigable_interiors",
        "builder": _build_int_holo_starchart_table,
        "interior": True,
        "desc": "Hero octagonal star-system holographic map projector displaying glowing orbital rings & planets",
    },
    "orb_int_flight_ops_console": {
        "category": "2_navigable_interiors",
        "builder": _build_int_flight_ops_console,
        "interior": True,
        "desc": "Curved orbital traffic-control console w/ 3 crisp patterned UI screens & matte-fabric chairs",
    },
    "orb_int_lounge_seating_4m": {
        "category": "2_navigable_interiors",
        "builder": _build_int_lounge_seating_4m,
        "interior": True,
        "desc": "Sleek curved orbital lounge pod w/ sculpted matte woven fabric cushions, side tables & lamps",
    },

    # Category 3: Orbital Deck & Interior Storytelling Props (9 parts)
    "orb_eva_suit_locker_4m": {
        "category": "3_orbital_props",
        "builder": _build_eva_suit_locker_4m,
        "interior": True,
        "desc": "Illuminated 3-bay EVA spacesuit locker w/ sculpted armored suits, gold-visor helmets & tethers",
    },
    "orb_cargo_pod_container": {
        "category": "3_orbital_props",
        "builder": _build_cargo_pod_container,
        "interior": False,
        "desc": "Standardized zero-G chamfered hexagonal orbital freight pod w/ mag-lock skids & grapple lugs",
    },
    "orb_repair_drone_cradle": {
        "category": "3_orbital_props",
        "builder": _build_repair_drone_cradle,
        "interior": True,
        "desc": "Thruster-equipped orbital maintenance drone in illuminated charging cradle w/ manipulator claws",
    },
    "orb_coolant_manifold_wall": {
        "category": "3_orbital_props",
        "builder": _build_coolant_manifold_wall,
        "interior": True,
        "desc": "Dense wall-mounted aerospace manifold w/ color-coded pipes, gauges, red shutoff wheels & hoses",
    },
    "orb_terminal_kiosk_stand": {
        "category": "3_orbital_props",
        "builder": _build_terminal_kiosk_stand,
        "interior": True,
        "desc": "Freestanding passenger waypoint & customs terminal w/ crisp patterned UI screen & scan pad",
    },
    "orb_med_cryo_pod": {
        "category": "3_orbital_props",
        "builder": _build_med_cryo_pod,
        "interior": True,
        "desc": "Armored glass-lid orbital stasis/medical pod w/ curved canopy, matte bed & vitals telemetry",
    },
    "orb_tug_tractor_clamp": {
        "category": "3_orbital_props",
        "builder": _build_tug_tractor_clamp,
        "interior": False,
        "desc": "External orbital docking umbilical capture claw w/ twin hydraulic jaws & floodlight bars",
    },
    "orb_zero_g_handrail_kit": {
        "category": "3_orbital_props",
        "builder": _build_zero_g_handrail_kit,
        "interior": True,
        "desc": "Modular yellow/titanium corridor zero-G grab-rails, magnetic boot strips & tether anchors",
    },
    "orb_service_crate_pallet": {
        "category": "3_orbital_props",
        "builder": _build_service_crate_pallet,
        "interior": True,
        "desc": "Strapped aerospace spare-part cases, pressurized RCS canisters & mobile tool chest on mag-pallet",
    },
}


def build_component(
    name: str,
    archetype: str = "concord",
    interior: bool | None = None,
) -> tuple[bpy.types.Object, bpy.types.Object | None, dict[str, Any]]:
    """Builds a single Tier-1 orbital component and returns (visual_obj, col_obj, metadata)."""
    spec = ORB_COMPONENTS[name]
    use_int = spec["interior"] if interior is None else interior
    b = OrbitalBuilder(name, pad_uv_span=spec.get("pad_uv_span"))
    spec["builder"](b)
    obj, col_obj = b.finish(archetype=archetype, interior=use_int)

    mesh = obj.data
    tris = len(mesh.loop_triangles)
    verts = len(mesh.vertices)
    coords = np.empty(verts * 3, dtype=np.float32)
    mesh.vertices.foreach_get("co", coords)
    coords = coords.reshape(-1, 3)
    bmin = coords.min(axis=0).tolist() if verts else [0.0, 0.0, 0.0]
    bmax = coords.max(axis=0).tolist() if verts else [0.0, 0.0, 0.0]
    size = [round(bmax[i] - bmin[i], 3) for i in range(3)]
    meta = {
        "name": name,
        "category": spec["category"],
        "interior_default": spec["interior"],
        "description": spec["desc"],
        "tris": int(tris),
        "verts": int(verts),
        "bounds_min": [round(float(x), 3) for x in bmin],
        "bounds_max": [round(float(x), 3) for x in bmax],
        "size": size,
        "materials": [m.name for m in mesh.materials if m is not None],
        "sockets": b.sockets,
        "navigable_portal": spec.get("navigable_portal"),
        "no_helicopter_h_verified": spec.get("no_helicopter_h_verified", True),
        "glb": f"{name}.glb",
        "collision_glb": f"{name}_c.glb" if col_obj is not None else None,
    }
    return obj, col_obj, meta


def export_all_components(out_dir: str = ORB_OUT_DIR, archetype: str = "concord") -> dict[str, Any]:
    """Builds and exports all 30 visual GLBs, collision GLBs, and `orbital_v2_components.json`."""
    os.makedirs(out_dir, exist_ok=True)
    t0 = time.time()
    manifest: dict[str, Any] = {
        "kit": "orbital_v2",
        "grid_m": GRID_M,
        "grid_h": GRID_H,
        "archetype_default": archetype,
        "count": len(ORB_COMPONENTS),
        "components": {},
    }
    total_tris = 0

    for idx, name in enumerate(ORB_COMPONENTS.keys(), 1):
        clear_scene()
        obj, col_obj, meta = build_component(name, archetype=archetype)
        export_glb(obj, os.path.join(out_dir, f"{name}.glb"))
        if col_obj is not None:
            export_glb(col_obj, os.path.join(out_dir, f"{name}_c.glb"))
        manifest["components"][name] = meta
        total_tris += meta["tris"]
        print(f"  [{idx:02d}/{len(ORB_COMPONENTS)}] {name:30s} | {meta['tris']:6d} tris | size={meta['size']}", flush=True)

    manifest["total_tris"] = total_tris
    manifest["elapsed_s"] = round(time.time() - t0, 2)
    json_path = os.path.join(out_dir, "orbital_v2_components.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"[orbital_v2_components] Exported {len(ORB_COMPONENTS)} parts ({total_tris:,} tris) -> {out_dir}", flush=True)
    return manifest


if __name__ == "__main__":
    export_all_components()
