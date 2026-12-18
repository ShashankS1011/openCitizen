"""Declarative Multi-Station Composer & Faction/Environment Theme Engine (Pillar 2C-Station).

Demonstrates rapid orbital station construction purely by instancing the 28 Tier-1 atomic
components from `station_components.py` (plus Pillar 2A `atomic.py` interior elements!)
with zero geometry duplication across stations, while applying faction/environment material
and lighting themes:

  1. highport_concord       (Concord Civic Hub over Arden)
     Crisp satin titanium-white & slate-gunmetal cladding, cool cyan beacons, full 360-deg
     24-bay habitation ring, soaring 4-wing vertical thermal sail array, 4 cruciform hangar
     arms, ventral cryo mast, and walkable modular Galleria Atrium interior!

  2. anchorage_refinery     (Guild Ring-Refinery in Brannoch's Icy Rings)
     Weathered industrial charcoal-iron & safety-ochre armor, molten amber-orange thermal
     radiators, heavy asymmetric twin-hub refinery spine, triple-deep pass-through capital
     drydock hangar + 3 orbital cranes, horizontal & vertical cryo-tanker booms, triple
     fusion condenser stacks, angled horizontal radiator wings, and rugged 90-deg crew arc!

  3. frontier_relay_outpost (Frontier Watch / Waypoint Station over Kharis)
     Compact tactical vertical watchtower in olive-graphite & burnt-crimson accents, slender
     96 m counter-ring, twin open starship landing pads, single-slice patrol hangar, twin
     V-angled thermal wings, command cupola, and oversized deep-space comms needle!
"""

from __future__ import annotations

import math
import os
import sys
from collections import Counter
from typing import Dict, List, Optional, Tuple

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import bpy  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import atomic as atomic_kit  # noqa: E402
from loc_kit import station_components as sc_kit  # noqa: E402

# ---------------------------------------------------------------------------
# Faction / Planet Environment Material & Lighting Themes
# ---------------------------------------------------------------------------

STATION_THEMES: Dict[str, dict] = {
    "concord_arden": {
        "label": "Concord Civic Aerospace (Arden Orbit)",
        "materials": {
            "sc_hull_primary":   {"tint": (0.86, 0.89, 0.93), "rough_min": 0.40, "rough_max": 0.56, "wear_edge": 0.20, "wear_grime": 0.24},
            "sc_hull_secondary": {"tint": (0.45, 0.51, 0.59), "rough_min": 0.38, "rough_max": 0.55, "wear_edge": 0.28, "wear_grime": 0.30},
            "sc_hull_accent":    {"tint": (0.20, 0.42, 0.66), "rough_min": 0.42, "rough_max": 0.58, "wear_edge": 0.30, "wear_grime": 0.26},
            "sc_truss_steel":    {"tint": (0.58, 0.63, 0.70), "rough_min": 0.42, "rough_max": 0.58},
            "sc_dark_frame":     {"tint": (0.28, 0.32, 0.38), "rough_min": 0.44, "rough_max": 0.62},
            "sc_radiator_panel": {"tint": (0.20, 0.24, 0.31), "rough_min": 0.38, "rough_max": 0.54},
            "sc_cryo_alloy":     {"tint": (0.84, 0.87, 0.91), "rough_min": 0.28, "rough_max": 0.44},
            "sc_viewport_glass": {"emissive": (1.00, 0.95, 0.86), "emi_strength": 4.4},
            "sc_trim_radiator":  {"emissive": (1.00, 0.62, 0.18), "emi_strength": 11.0},
            "sc_glow_primary":   {"tint": (0.16, 0.88, 1.00), "emissive": (0.16, 0.88, 1.00), "emi_strength": 8.5},
            "sc_glow_secondary": {"tint": (1.00, 0.88, 0.66), "emissive": (1.00, 0.86, 0.60), "emi_strength": 6.5},
            "sc_glow_thermal":   {"tint": (1.00, 0.56, 0.14), "emissive": (1.00, 0.52, 0.12), "emi_strength": 10.5},
            "sc_glow_beacon":    {"tint": (1.00, 0.16, 0.08), "emissive": (1.00, 0.14, 0.06), "emi_strength": 13.0},
        },
    },
    "guild_brannoch": {
        "label": "Guild Heavy Ring-Refinery (Brannoch Icy Rings)",
        "materials": {
            "sc_hull_primary":   {"tex_set": "loc_industrial_steel", "tint": (0.17, 0.18, 0.21), "rough_min": 0.48, "rough_max": 0.68, "metal_min": 0.46, "metal_max": 0.72, "wear_edge": 0.50, "wear_grime": 0.60},
            "sc_hull_secondary": {"tex_set": "loc_industrial_steel", "tint": (0.28, 0.26, 0.25), "rough_min": 0.48, "rough_max": 0.68, "metal_min": 0.54, "metal_max": 0.78, "wear_edge": 0.52, "wear_grime": 0.62},
            "sc_hull_accent":    {"tex_set": "loc_white_cladding",   "tint": (0.94, 0.44, 0.05), "rough_min": 0.46, "rough_max": 0.64, "metal_min": 0.10, "metal_max": 0.22, "wear_edge": 0.48, "wear_grime": 0.45},
            "sc_truss_steel":    {"tint": (0.34, 0.33, 0.34), "rough_min": 0.50, "rough_max": 0.68, "wear_edge": 0.44, "wear_grime": 0.56},
            "sc_dark_frame":     {"tint": (0.14, 0.15, 0.17), "rough_min": 0.50, "rough_max": 0.68, "wear_edge": 0.46, "wear_grime": 0.58},
            "sc_radiator_panel": {"tint": (0.12, 0.11, 0.13), "rough_min": 0.44, "rough_max": 0.60},
            "sc_cryo_alloy":     {"tint": (0.58, 0.55, 0.50), "rough_min": 0.36, "rough_max": 0.54, "wear_edge": 0.36, "wear_grime": 0.48},
            "sc_viewport_glass": {"emissive": (1.00, 0.74, 0.36), "emi_strength": 5.2},
            "sc_trim_radiator":  {"emissive": (1.00, 0.36, 0.03), "emi_strength": 17.5},
            "sc_glow_primary":   {"tint": (1.00, 0.54, 0.08), "emissive": (1.00, 0.50, 0.06), "emi_strength": 10.5},
            "sc_glow_secondary": {"tint": (1.00, 0.76, 0.34), "emissive": (1.00, 0.72, 0.30), "emi_strength": 8.0},
            "sc_glow_thermal":   {"tint": (1.00, 0.34, 0.03), "emissive": (1.00, 0.30, 0.02), "emi_strength": 17.5},
            "sc_glow_beacon":    {"tint": (1.00, 0.18, 0.05), "emissive": (1.00, 0.16, 0.04), "emi_strength": 14.5},
        },
    },
    "frontier_kharis": {
        "label": "Frontier Tactical Relay Outpost (Kharis Orbit)",
        "materials": {
            "sc_hull_primary":   {"tint": (0.42, 0.46, 0.43), "rough_min": 0.44, "rough_max": 0.62, "wear_edge": 0.34, "wear_grime": 0.40},
            "sc_hull_secondary": {"tint": (0.66, 0.69, 0.68), "rough_min": 0.40, "rough_max": 0.56, "wear_edge": 0.30, "wear_grime": 0.34},
            "sc_hull_accent":    {"tint": (0.72, 0.24, 0.14), "rough_min": 0.46, "rough_max": 0.62, "wear_edge": 0.42, "wear_grime": 0.38},
            "sc_truss_steel":    {"tint": (0.50, 0.53, 0.54), "rough_min": 0.44, "rough_max": 0.62},
            "sc_dark_frame":     {"tint": (0.24, 0.27, 0.28), "rough_min": 0.46, "rough_max": 0.64},
            "sc_radiator_panel": {"tint": (0.20, 0.25, 0.28), "rough_min": 0.40, "rough_max": 0.56},
            "sc_cryo_alloy":     {"tint": (0.76, 0.79, 0.80), "rough_min": 0.30, "rough_max": 0.46},
            "sc_viewport_glass": {"emissive": (0.84, 0.96, 1.00), "emi_strength": 4.2},
            "sc_trim_radiator":  {"emissive": (0.26, 0.82, 1.00), "emi_strength": 11.0},
            "sc_glow_primary":   {"tint": (0.28, 0.92, 0.98), "emissive": (0.28, 0.92, 0.98), "emi_strength": 9.0},
            "sc_glow_secondary": {"tint": (1.00, 0.64, 0.16), "emissive": (1.00, 0.60, 0.14), "emi_strength": 7.5},
            "sc_glow_thermal":   {"tint": (0.34, 0.84, 1.00), "emissive": (0.34, 0.84, 1.00), "emi_strength": 11.5},
            "sc_glow_beacon":    {"tint": (1.00, 0.14, 0.08), "emissive": (1.00, 0.14, 0.06), "emi_strength": 13.5},
        },
    },
}


# ---------------------------------------------------------------------------
# Placement Helper & Arc Snapping Math
# ---------------------------------------------------------------------------

class StationRecipe:
    """Declarative list of Tier-1 station component & Pillar 2A atomic placements."""

    def __init__(self, station_id: str, theme_id: str, description: str):
        self.station_id = station_id
        self.theme_id = theme_id
        self.description = description
        self.placements: List[dict] = []

    def add(
        self,
        part: str,
        pos: Tuple[float, float, float],
        rot_deg: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        scale: Tuple[float, float, float] = (1.0, 1.0, 1.0),
        source: str = "station",
        tag: str = "",
    ) -> None:
        self.placements.append({
            "part": part,
            "source": source,
            "pos": pos,
            "rot_deg": rot_deg,
            "scale": scale,
            "tag": tag,
        })

    def add_arc_ring(
        self,
        part: str,
        radius: float,
        z: float,
        count: int,
        step_deg: float,
        start_deg: float = 0.0,
        center_xy: Tuple[float, float] = (0.0, 0.0),
        tag: str = "",
    ) -> None:
        """Places curved arc components (whose local ring center is (0, -radius, 0)) seamlessly around center_xy."""
        cx, cy = center_xy
        for i in range(count):
            phi_deg = start_deg + i * step_deg
            phi = math.radians(phi_deg)
            px = cx - radius * math.sin(phi)
            py = cy + radius * math.cos(phi)
            self.add(part, (px, py, z), rot_deg=(0.0, 0.0, phi_deg), tag=tag)

    def add_radial_ring(
        self,
        part: str,
        radius: float,
        z: float,
        angles_deg: List[float],
        center_xy: Tuple[float, float] = (0.0, 0.0),
        rot_x_deg: float = 0.0,
        rot_y_deg: float = 0.0,
        rot_z_offset: float = 0.0,
        scale: Tuple[float, float, float] = (1.0, 1.0, 1.0),
        tag: str = "",
    ) -> None:
        """Places components whose local +Y points radially outward at each angle phi_deg (measured CCW from +Y)."""
        cx, cy = center_xy
        for phi_deg in angles_deg:
            phi = math.radians(phi_deg)
            px = cx - radius * math.sin(phi)
            py = cy + radius * math.cos(phi)
            self.add(part, (px, py, z), rot_deg=(rot_x_deg, rot_y_deg, phi_deg + rot_z_offset), scale=scale, tag=tag)


# ---------------------------------------------------------------------------
# STATION RECIPE 1: HIGHPORT (Concord Civic Orbital Hub over Arden)
# ---------------------------------------------------------------------------

def recipe_highport_concord() -> StationRecipe:
    r = StationRecipe(
        "highport_concord",
        "concord_arden",
        "Concord Civic Orbital Hub over Arden: full 360-deg 24-bay hab ring, 4 soaring vertical thermal sails, 4 cruciform hangar arms, ventral cryo mast & walkable Galleria Atrium",
    )

    # 1. Central Pressurized Galleria Core (Z = 0..16 m) + Polar Armor Caps
    r.add_arc_ring("sc_core_viewport_bay", radius=32.0, z=0.0, count=8, step_deg=45.0, start_deg=22.5, tag="core")
    r.add("sc_core_armor_cap", (0.0, 0.0, 16.0), rot_deg=(0.0, 0.0, 0.0), tag="core_cap_top")
    r.add("sc_core_armor_cap", (0.0, 0.0, 0.0), rot_deg=(180.0, 0.0, 22.5), tag="core_cap_bot")

    # Command bridge cupola + attitude thrusters + hull machinery greebles around core caps
    r.add("sc_command_bridge_pod", (0.0, -21.0, 24.0), rot_deg=(0.0, 0.0, 180.0), tag="core_bridge")
    r.add_radial_ring("sc_attitude_thruster_pod", radius=24.5, z=25.8, angles_deg=[45.0, 135.0, 225.0, 315.0], rot_x_deg=-24.0, tag="core_rcs")
    r.add_radial_ring("sc_external_greeble_pack", radius=35.4, z=-3.2, angles_deg=[0.0, 90.0, 180.0, 270.0], tag="core_greeble")

    # 2. Walkable Modular Galleria Atrium Interior (Z = 0..16 m, R = 0..28 m)
    r.add_arc_ring("sc_int_galleria_floor_wedge", radius=18.0, z=0.0, count=8, step_deg=45.0, start_deg=22.5, tag="galleria_floor")
    r.add("sc_int_core_pillar_ring", (0.0, 0.0, 0.0), tag="galleria_pillar")
    # 225-deg upper mezzanine gallery along -X/-Y/+X rear arc, keeping +Y panoramic viewport vista wide open!
    r.add_arc_ring("sc_int_mezzanine_arc", radius=22.0, z=7.2, count=5, step_deg=45.0, start_deg=112.5, tag="galleria_mezz")
    # Modular shopfront kiosks along the concourse & mezzanine arc (facing inward toward core pillar!)
    for ang_d in (110.0, 155.0, 205.0, 250.0):
        ang = math.radians(ang_d)
        px, py = -21.8 * math.sin(ang), 21.8 * math.cos(ang)
        r.add("sc_int_shopfront_bay", (px, py, 0.0), rot_deg=(0.0, 0.0, ang_d + 180.0), tag="galleria_shop")
    # Upper mezzanine backlit shopfront kiosks
    r.add("sc_int_shopfront_bay", ( 17.5, -14.5, 7.2), rot_deg=(0.0, 0.0,  50.0), tag="galleria_shop_upper")
    r.add("sc_int_shopfront_bay", (-17.5, -14.5, 7.2), rot_deg=(0.0, 0.0, -50.0), tag="galleria_shop_upper")

    # Pillar 2A Tier-1 Atomic Interior Props (ops consoles facing inward/camera with glowing cyan screens!)
    for pos, yaw in (
        ((-10.5,  13.5, 0.0),  155.0),
        (( 10.5,  13.5, 0.0), -155.0),
        ((-13.2,  -2.5, 0.0),  -125.0),
        (( 13.2,  -2.5, 0.0),   125.0),
        (( -7.8, -17.8, 7.2),   -22.0),
        ((  7.8, -17.8, 7.2),    22.0),
    ):
        r.add("int_ops_console_bank", pos, rot_deg=(0.0, 0.0, yaw), source="atomic", tag="galleria_atomic")

    # Twin stacked half-storey modular stairs ascending cleanly to mezzanine balcony on the +X side & -Y side
    for sx, sy_dir, rot_z in ((1.0, 1.0, 180.0), (-1.0, 1.0, 180.0)):
        bx = sx * 19.2
        r.add("int_modular_stairs", (bx,  1.0, 0.0), rot_deg=(0.0, 0.0, rot_z), source="atomic", tag="galleria_stairs")
        r.add("int_modular_stairs", (bx, -3.0, 1.8), rot_deg=(0.0, 0.0, rot_z), source="atomic", tag="galleria_stairs")
        r.add("int_modular_stairs", (bx, -7.0, 3.6), rot_deg=(0.0, 0.0, rot_z), source="atomic", tag="galleria_stairs")
        r.add("int_modular_stairs", (bx, -11.0, 5.4), rot_deg=(0.0, 0.0, rot_z), source="atomic", tag="galleria_stairs")

    # Concourse elevator portal frames at rear mezzanine columns
    r.add("int_elevator_frame", (-14.5, -18.5, 0.0), rot_deg=(0.0, 0.0, -35.0), source="atomic", tag="galleria_lift")
    r.add("int_elevator_frame", ( 14.5, -18.5, 0.0), rot_deg=(0.0, 0.0,  35.0), source="atomic", tag="galleria_lift")

    # 3. Full 360-deg Wide Habitation Ring (R = 120 m, Z = 4.0 m)
    r.add_arc_ring("sc_ring_hab_bay_15deg", radius=120.0, z=4.0, count=24, step_deg=15.0, start_deg=7.5, tag="hab_ring")
    r.add_radial_ring("sc_ring_armor_rib", radius=120.0, z=4.0, angles_deg=[15.0 * i for i in range(24)], tag="hab_rib")
    r.add_radial_ring("sc_ring_dock_blister", radius=134.5, z=4.0, angles_deg=[30.0, 60.0, 120.0, 150.0, 210.0, 240.0, 300.0, 330.0], tag="hab_blister")

    # 4 Diagonal Radial Transit Spokes connecting Core (R=35m) to Hab Ring (R=111m)
    for ang_d in (45.0, 135.0, 225.0, 315.0):
        for rad in (47.5, 71.5, 95.5):
            r.add_radial_ring("sc_ring_spoke_truss", radius=rad, z=4.0, angles_deg=[ang_d], tag="hab_spoke")
        r.add_radial_ring("sc_pressure_collar", radius=36.0, z=4.0, angles_deg=[ang_d], rot_x_deg=90.0, tag="hab_spoke_collar")
        r.add_radial_ring("sc_pressure_collar", radius=109.5, z=4.0, angles_deg=[ang_d], rot_x_deg=90.0, tag="hab_spoke_collar")

    # 4. Soaring Dorsal Thermal Radiator Sail Tower (Z = 31..185 m)
    r.add("sc_reactor_drum", (0.0, 0.0, 38.0), tag="dorsal_reactor")
    r.add("sc_radiator_truss_root", (0.0, 0.0, 45.0), tag="dorsal_sail_root")
    # Central dorsal spine mast running up between the twin vertical radiator pairs (Z = 55..175 m)
    for cz in (63.0, 79.0, 95.0, 111.0, 127.0, 143.0, 159.0):
        r.add("sc_axial_spine_truss", (0.0, 0.0, cz), tag="dorsal_spine")
    # 4 vertical thermal sail stacks (2 pairs x 3 stacked 42m vanes = 126 m towering sails!)
    for sx in (-12.0, 12.0):
        for sy in (-5.5, 5.5):
            for bz in (54.5, 96.5, 138.5):
                r.add("sc_radiator_vane_panel", (sx, sy, bz), rot_deg=(0.0, 0.0, 0.0), tag="dorsal_sail")
    # Comms spire crowning the dorsal tower
    r.add("sc_comms_spire_mast", (0.0, 0.0, 167.0), tag="dorsal_comms")

    # 5. Four Cruciform Docking & Hangar Arms (0, 90, 180, 270 deg; R = 130..248 m)
    #    Pass-through twin-bay hangars open TANGENTIALLY into completely clear space while the
    #    space-frame boom continues straight out to the terminal octagonal starship landing pad!
    for ang_d in (0.0, 90.0, 180.0, 270.0):
        phi = math.radians(ang_d)
        rx, ry = -math.sin(phi), math.cos(phi)  # radial outward unit vector
        tx, ty = math.cos(phi), math.sin(phi)   # tangential unit vector

        r.add_radial_ring("sc_pressure_collar", radius=131.0, z=4.0, angles_deg=[ang_d], rot_x_deg=90.0, tag="arm_collar")
        r.add_radial_ring("sc_arm_truss_span", radius=142.0, z=4.0, angles_deg=[ang_d], tag="arm_span")

        # 2-bay deep Medium Pass-Through Hangar straddling R = 166m, opening tangentially (+/-T)!
        for t_off in (-10.0, 10.0):
            r.add(
                "sc_hangar_frame_bay",
                (rx * 166.0 + tx * t_off, ry * 166.0 + ty * t_off, -2.0),
                rot_deg=(0.0, 0.0, ang_d - 90.0),
                tag="arm_hangar",
            )
        r.add(
            "sc_hangar_portal_door",
            (rx * 166.0 + tx * 21.2, ry * 166.0 + ty * 21.2, -2.0),
            rot_deg=(0.0, 0.0, ang_d - 90.0),
            tag="arm_portal",
        )
        r.add(
            "sc_hangar_portal_door",
            (rx * 166.0 - tx * 21.2, ry * 166.0 - ty * 21.2, -2.0),
            rot_deg=(0.0, 0.0, ang_d + 90.0),
            tag="arm_portal",
        )
        # Roof traffic-control bridge cupola, exterior cargo crane, hull greebles & umbilical arm
        r.add("sc_command_bridge_pod", (rx * 166.0 - tx * 10.0, ry * 166.0 - ty * 10.0, 12.4), rot_deg=(0.0, 0.0, ang_d), tag="arm_tower")
        r.add("sc_orbital_crane", (rx * 166.0 + tx * 10.0, ry * 166.0 + ty * 10.0, 12.4), rot_deg=(0.0, 0.0, ang_d - 90.0), tag="arm_crane")
        r.add("sc_external_greeble_pack", (rx * 181.2, ry * 181.2, 5.0), rot_deg=(0.0, 0.0, ang_d), tag="arm_greeble")
        # Articulated capital-ship boarding umbilical projecting off the outer truss boom
        r.add("sc_docking_umbilical", (rx * 190.0 + tx * 13.5, ry * 190.0 + ty * 13.5, 4.0), rot_deg=(0.0, 0.0, ang_d - 90.0), tag="arm_umbilical")

        # Outer boom + Open Starship Landing Pad at arm tip (R = 216 m)
        r.add_radial_ring("sc_arm_truss_span", radius=190.0, z=4.0, angles_deg=[ang_d], tag="arm_span_tip")
        r.add_radial_ring("sc_landing_pad_ext", radius=216.0, z=5.5, angles_deg=[ang_d], tag="arm_pad")

    # 6. Ventral Counter-Ring & Stacked Cryo Propellant Mast (Z = -16..-185 m)
    r.add("sc_axial_spine_truss", (0.0, 0.0, -23.0), tag="ventral_spine")
    r.add("sc_core_octa_hub", (0.0, 0.0, -39.0), tag="ventral_hub")
    # 96 m counter-ring around ventral hub (Z = -39 m) + 4 short radial spokes
    r.add_arc_ring("sc_counter_ring_arc", radius=48.0, z=-39.0, count=12, step_deg=30.0, start_deg=15.0, tag="counter_ring")
    for ang_d in (0.0, 90.0, 180.0, 270.0):
        r.add_radial_ring("sc_ring_spoke_truss", radius=29.0, z=-39.0, angles_deg=[ang_d], tag="counter_spoke")
    # 5 stacked cryo tank quads (20 ribbed cryo spheres!) alternating with collars
    for cz in (-54.0, -68.0, -82.0, -96.0, -110.0):
        r.add("sc_cryo_tank_quad", (0.0, 0.0, cz), rot_deg=(0.0, 0.0, 45.0 if int(abs(cz)) % 28 == 0 else 0.0), tag="ventral_cryo")
    r.add("sc_reactor_drum", (0.0, 0.0, -124.0), tag="ventral_reactor")
    r.add("sc_comms_spire_mast", (0.0, 0.0, -131.0), rot_deg=(180.0, 0.0, 0.0), tag="ventral_spire")

    return r


# ---------------------------------------------------------------------------
# STATION RECIPE 2: ANCHORAGE (Guild Ring-Refinery in Brannoch's Icy Rings)
#   Dramatically different heavy asymmetric industrial silhouette built 100%
#   from the EXACT SAME 28 Tier-1 components!!
# ---------------------------------------------------------------------------

def recipe_anchorage_refinery() -> StationRecipe:
    r = StationRecipe(
        "anchorage_refinery",
        "guild_brannoch",
        "Guild Ring-Refinery in Brannoch's Icy Rings: heavy asymmetric twin-hub industrial backbone, triple-deep capital drydock, horizontal/vertical cryo-tanker booms, triple fusion condenser stacks & angled molten radiators",
    )

    # 1. Heavy Horizontal 3-Hub Industrial Backbone Spine along X (X = -76, 0, +76 m)
    for hx in (-76.0, 0.0, 76.0):
        r.add("sc_core_octa_hub", (hx, 0.0, 0.0), tag="ref_hub")
    # Horizontal spine trusses linking the 3 core hubs
    for sx in (-54.0, -38.0, -22.0, 22.0, 38.0, 54.0):
        r.add("sc_axial_spine_truss", (sx, 0.0, 0.0), rot_deg=(0.0, 90.0, 0.0), tag="ref_spine_x")
    for cx in (-62.0, -14.0, 14.0, 62.0):
        r.add("sc_pressure_collar", (cx, 0.0, 0.0), rot_deg=(0.0, 90.0, 0.0), tag="ref_collar_x")

    # 2. Central Triple-Stacked Fusion Condenser Refinery Tower (Z = -48..+64 m at X = 0)
    for rz in (15.0, 29.0, 43.0, -15.0, -29.0):
        r.add("sc_reactor_drum", (0.0, 0.0, rz), rot_deg=(0.0, 0.0, 30.0 if rz > 0 else 0.0), tag="ref_reactor")
    r.add("sc_core_octa_hub", (0.0, 0.0, 58.0), tag="ref_crown_hub")
    r.add("sc_command_bridge_pod", (0.0, -14.0, 66.0), rot_deg=(0.0, 0.0, 180.0), tag="ref_command")
    r.add("sc_comms_spire_mast", (0.0, 6.0, 66.0), tag="ref_comms_main")
    # Heavy ventral fuel processor spire under central reactor
    r.add("sc_cryo_tank_quad", (0.0, 0.0, -42.0), tag="ref_cryo_center")
    r.add("sc_cryo_tank_quad", (0.0, 0.0, -54.0), rot_deg=(0.0, 0.0, 45.0), tag="ref_cryo_center")
    r.add("sc_comms_spire_mast", (0.0, 0.0, -61.0), rot_deg=(180.0, 0.0, 0.0), tag="ref_ventral_spire")

    # 3. Angled Horizontal Molten Thermal Radiator Wings projecting out along +Y and -Y from Reactor Stack!
    # Completely different silhouette from Highport's vertical sails!
    for sy in (-1.0, 1.0):
        r.add("sc_radiator_truss_root", (0.0, sy * 14.0, 58.0), rot_deg=(sy * -90.0, 0.0, 0.0), tag="ref_rad_root")
        for sz_off, tilt in ((-7.0, 14.0), (7.0, -14.0)):
            for seg_i in range(2):
                dist = 24.0 + seg_i * 42.0
                r.add(
                    "sc_radiator_vane_panel",
                    (0.0, sy * dist, 58.0 + sz_off),
                    rot_deg=(sy * (-90.0 + tilt), 0.0, 0.0),
                    tag="ref_rad_wing",
                )
    # Second low-slung radiator fin pair off the East Refinery Hub (+X = 76), cleanly connected along +/-Y!
    for sy in (-1.0, 1.0):
        r.add("sc_radiator_truss_root", (76.0, sy * 14.0, 0.0), rot_deg=(sy * -90.0, 0.0, 0.0), tag="ref_rad_east")
        r.add("sc_radiator_vane_panel", (76.0, sy * 24.0, 0.0), rot_deg=(sy * -90.0, 0.0, 0.0), tag="ref_rad_east")
        r.add("sc_radiator_vane_panel", (76.0, sy * 66.0, 0.0), rot_deg=(sy * -90.0, 0.0, 0.0), tag="ref_rad_east")

    # 4. Asymmetric Twin Cryo-Propellant Tanker Booms (East Horizontal Boom + West Vertical Tank Farm!)
    # East Horizontal Boom: 4x stacked sc_cryo_tank_quad extending along +X = 96..144 m!
    r.add("sc_pressure_collar", (90.0, 0.0, 0.0), rot_deg=(0.0, 90.0, 0.0), tag="cryo_boom_collar")
    for cx in (98.0, 110.0, 122.0, 134.0):
        r.add("sc_cryo_tank_quad", (cx, 0.0, 0.0), rot_deg=(0.0, 90.0, 0.0), tag="cryo_boom_east")
    r.add("sc_reactor_drum", (147.0, 0.0, 0.0), rot_deg=(0.0, 90.0, 0.0), tag="cryo_boom_cap")
    # Twin vertical cryo storage towers off East Hub (Z = +16..+52 m and Z = -16..-52 m)
    for cz in (15.0, 27.0, 39.0, -15.0, -27.0, -39.0):
        r.add("sc_cryo_tank_quad", (76.0, 0.0, cz), tag="cryo_stack_east")
    r.add("sc_attitude_thruster_pod", (76.0, 0.0, 45.0), tag="ref_rcs")
    r.add("sc_attitude_thruster_pod", (76.0, 0.0, -45.0), rot_deg=(180.0, 0.0, 0.0), tag="ref_rcs")

    # 5. Triple-Deep Pass-Through Capital Drydock Hangar Complex on -Y side (X = -76, Y = -24..-108 m)!
    r.add("sc_arm_truss_span", (-76.0, -24.0, 10.2), tag="drydock_neck")
    # 3 stacked sc_hangar_frame_bay (60m deep!) + dual blast portals + 3 orbital cargo cranes + control tower!
    for hy in (-44.0, -64.0, -84.0):
        r.add("sc_hangar_frame_bay", (-76.0, hy, -6.0), tag="drydock_bay")
    r.add("sc_hangar_portal_door", (-76.0, -95.2, -6.0), rot_deg=(0.0, 0.0, 180.0), tag="drydock_portal")
    r.add("sc_hangar_portal_door", (-76.0, -32.8, -6.0), rot_deg=(0.0, 0.0, 0.0), tag="drydock_portal")
    # Roof cargo cranes, command tower, hull machinery greebles & capital ship umbilical arms
    r.add("sc_orbital_crane", (-76.0, -44.0, 8.4), rot_deg=(0.0, 0.0, -90.0), tag="drydock_crane")
    r.add("sc_orbital_crane", (-76.0, -64.0, 8.4), rot_deg=(0.0, 0.0,  90.0), tag="drydock_crane")
    r.add("sc_orbital_crane", (-76.0, -84.0, 8.4), rot_deg=(0.0, 0.0, 180.0), tag="drydock_crane")
    r.add("sc_command_bridge_pod", (-61.0, -64.0, 8.4), rot_deg=(0.0, 0.0, -90.0), tag="drydock_tower")
    for uy in (-48.0, -78.0):
        r.add("sc_docking_umbilical", (-96.0, uy, 0.0), rot_deg=(0.0, 0.0, 90.0), tag="drydock_umbilical")
        r.add("sc_external_greeble_pack", (-60.5, uy, 1.0), rot_deg=(0.0, 0.0, -90.0), tag="drydock_greeble")

    # Twin staggered Heavy Cargo Starship Landing Pads off South-Center & West-North arms!
    r.add("sc_arm_truss_span", (0.0, -24.0, -8.0), tag="pad_arm_1")
    r.add("sc_arm_truss_span", (0.0, -44.0, -8.0), tag="pad_arm_1")
    r.add("sc_landing_pad_ext", (0.0, -68.0, -6.5), tag="ref_pad_1")
    r.add("sc_orbital_crane", (-14.0, -56.0, -6.5), rot_deg=(0.0, 0.0, -45.0), tag="pad_crane")

    r.add("sc_arm_truss_span", (-76.0, 24.0, 0.0), tag="pad_arm_2")
    r.add("sc_landing_pad_ext", (-76.0, 48.0, 1.5), tag="ref_pad_2")

    # 6. Rugged 90-deg Crescent Crew Habitation Arc off the West Hub (-X = -76..-196 m)!
    # Uses 6x sc_ring_hab_bay_15deg (NOT a full circle — gives unmistakable industrial crescent silhouette!)
    r.add_arc_ring("sc_ring_hab_bay_15deg", radius=120.0, z=0.0, count=6, step_deg=15.0, start_deg=52.5, center_xy=(-76.0, 0.0), tag="crew_arc")
    r.add_radial_ring("sc_ring_armor_rib", radius=120.0, z=0.0, angles_deg=[45.0 + 15.0 * i for i in range(7)], center_xy=(-76.0, 0.0), tag="crew_rib")
    r.add_radial_ring("sc_ring_dock_blister", radius=134.5, z=0.0, angles_deg=[75.0, 105.0], center_xy=(-76.0, 0.0), tag="crew_blister")
    # 2 heavy radial spokes bracing the crescent crew arc to the West Hub
    for ang_d in (60.0, 120.0):
        for rad in (28.0, 52.0, 76.0, 100.0):
            r.add_radial_ring("sc_ring_spoke_truss", radius=rad, z=0.0, angles_deg=[ang_d], center_xy=(-76.0, 0.0), tag="crew_spoke")

    # Industrial counter-ring stabilizer beneath West Hub
    r.add("sc_axial_spine_truss", (-76.0, 0.0, -16.0), tag="west_spine")
    r.add("sc_reactor_drum", (-76.0, 0.0, -31.0), tag="west_reactor")
    r.add_arc_ring("sc_counter_ring_arc", radius=48.0, z=-31.0, count=12, step_deg=30.0, start_deg=15.0, center_xy=(-76.0, 0.0), tag="west_counter_ring")
    for ang_d in (0.0, 90.0, 180.0, 270.0):
        r.add_radial_ring("sc_ring_spoke_truss", radius=29.0, z=-31.0, angles_deg=[ang_d], center_xy=(-76.0, 0.0), tag="west_counter_spoke")

    # Extra machinery greebles & RCS clusters along main spine
    for gx in (-45.0, 45.0):
        r.add("sc_external_greeble_pack", (gx, -5.6, 0.0), rot_deg=(0.0, 0.0, 180.0), tag="spine_greeble")
        r.add("sc_external_greeble_pack", (gx,  5.6, 0.0), rot_deg=(0.0, 0.0, 0.0), tag="spine_greeble")
        r.add("sc_attitude_thruster_pod", (gx, 0.0, 5.2), tag="spine_rcs")

    return r


# ---------------------------------------------------------------------------
# STATION RECIPE 3: FRONTIER RELAY OUTPOST (Compact Waypoint / Watch Tower)
# ---------------------------------------------------------------------------

def recipe_frontier_relay_outpost() -> StationRecipe:
    r = StationRecipe(
        "frontier_relay_outpost",
        "frontier_kharis",
        "Compact Frontier Military Watch & Telemetry Outpost: vertical command spire, slender 96m counter-ring, twin open starship landing pads, patrol hangar, V-angled radiator wings & oversized comms needle",
    )

    # Compact vertical watchtower spine (Z = -48..+78 m)
    r.add("sc_core_octa_hub", (0.0, 0.0, 0.0), tag="outpost_hub")
    r.add("sc_axial_spine_truss", (0.0, 0.0, 16.0), tag="outpost_spine_top")
    r.add("sc_core_octa_hub", (0.0, 0.0, 32.0), tag="outpost_hub_top")
    r.add("sc_command_bridge_pod", (0.0, 0.0, 40.0), tag="outpost_bridge")
    r.add("sc_comms_spire_mast", (0.0, 0.0, 49.0), scale=(1.25, 1.25, 1.30), tag="outpost_comms")

    # Ventral reactor + single cryo quad + underside telemetry dish
    r.add("sc_reactor_drum", (0.0, 0.0, -15.0), tag="outpost_reactor")
    r.add("sc_cryo_tank_quad", (0.0, 0.0, -28.0), tag="outpost_cryo")
    r.add("sc_comms_spire_mast", (0.0, 0.0, -34.0), rot_deg=(180.0, 0.0, 0.0), scale=(0.8, 0.8, 0.8), tag="outpost_ventral")

    # Slender 360-deg counter-ring (R = 48 m) + 4 radial spokes
    r.add_arc_ring("sc_counter_ring_arc", radius=48.0, z=0.0, count=12, step_deg=30.0, start_deg=15.0, tag="outpost_ring")
    for ang_d in (0.0, 90.0, 180.0, 270.0):
        r.add_radial_ring("sc_ring_spoke_truss", radius=29.0, z=0.0, angles_deg=[ang_d], tag="outpost_spoke")
        r.add_radial_ring("sc_attitude_thruster_pod", radius=51.5, z=2.2, angles_deg=[ang_d + 45.0], tag="outpost_rcs")

    # Twin open exterior Starship Landing Pads (+X, -X)
    for sx in (-1.0, 1.0):
        r.add("sc_arm_truss_span", (sx * 60.0, 0.0, 0.0), rot_deg=(0.0, 0.0, 90.0), tag="outpost_pad_arm")
        r.add("sc_landing_pad_ext", (sx * 84.0, 0.0, 1.5), tag="outpost_pad")

    # Compact Single-Slice Patrol Hangar (+Y) + Shuttle Dock Blister (-Y)
    r.add("sc_arm_truss_span", (0.0, 60.0, 0.0), tag="outpost_hangar_arm")
    r.add("sc_hangar_frame_bay", (0.0, 80.0, -6.0), tag="outpost_hangar")
    r.add("sc_hangar_portal_door", (0.0, 91.2, -6.0), tag="outpost_portal")
    r.add("sc_ring_dock_blister", (0.0, -56.0, 0.0), rot_deg=(0.0, 0.0, 180.0), tag="outpost_blister")

    # Twin V-angled Thermal Radiator Wings off upper hub (+X / -X)
    for sx in (-1.0, 1.0):
        r.add("sc_radiator_truss_root", (sx * 14.0, 0.0, 32.0), rot_deg=(0.0, sx * 65.0, 0.0), tag="outpost_rad_root")
        r.add("sc_radiator_vane_panel", (sx * 23.0, 0.0, 36.0), rot_deg=(0.0, sx * 65.0, 90.0), tag="outpost_rad_wing")
        r.add("sc_external_greeble_pack", (sx * 14.2, 0.0, 0.0), rot_deg=(0.0, 0.0, -sx * 90.0), tag="outpost_greeble")

    return r


STATION_RECIPES = {
    "highport_concord": recipe_highport_concord,
    "anchorage_refinery": recipe_anchorage_refinery,
    "frontier_relay_outpost": recipe_frontier_relay_outpost,
}


# ---------------------------------------------------------------------------
# Instanced Theme-Aware Scene Assembler
# ---------------------------------------------------------------------------

def _get_themed_mesh(
    base_mesh: bpy.types.Mesh,
    theme_id: str,
    theme_mesh_cache: Dict[Tuple[str, str], bpy.types.Mesh],
    load_textures: bool = True,
) -> bpy.types.Mesh:
    """Returns a shallow themed mesh copy sharing geometry while binding faction/planet materials."""
    key = (theme_id, base_mesh.name)
    cached = theme_mesh_cache.get(key)
    if cached is not None:
        return cached

    theme_spec = STATION_THEMES.get(theme_id, {})
    mat_overrides = theme_spec.get("materials", {})
    themed = base_mesh.copy()
    themed.name = f"{theme_id}__{base_mesh.name}"
    for i, mat in enumerate(themed.materials):
        if mat is not None and mat.name in sc_kit.DEFAULT_SC_MATERIAL_SPECS:
            themed.materials[i] = sc_kit.ensure_sc_material(
                mat.name,
                theme_prefix=f"{theme_id}__",
                overrides=mat_overrides,
                load_textures=load_textures,
            )
    theme_mesh_cache[key] = themed
    return themed


def compose_station(
    recipe: StationRecipe,
    kit: Dict[str, Tuple[bpy.types.Object, bpy.types.Object, dict]],
    atomic_cache: Optional[Dict[str, bpy.types.Mesh]] = None,
    theme_mesh_cache: Optional[Dict[Tuple[str, str], bpy.types.Mesh]] = None,
    collection: Optional[bpy.types.Collection] = None,
    load_textures: bool = True,
) -> Tuple[bpy.types.Object, dict]:
    """Instantiates an entire orbital station purely from Tier-1 components + Pillar 2A atomic parts."""
    if atomic_cache is None:
        atomic_cache = {}
    if theme_mesh_cache is None:
        theme_mesh_cache = {}
    if collection is None:
        collection = bpy.context.scene.collection

    root = bpy.data.objects.new(recipe.station_id, None)
    root.empty_display_type = "PLAIN_AXES"
    collection.objects.link(root)

    counts: Counter = Counter()
    total_tris = 0
    bmin = Vector((1e9, 1e9, 1e9))
    bmax = Vector((-1e9, -1e9, -1e9))

    for idx, item in enumerate(recipe.placements):
        part_name = item["part"]
        src = item["source"]
        if src == "atomic":
            mesh = atomic_cache.get(part_name)
            if mesh is None:
                a_obj, a_col, _ = atomic_kit.build_part(part_name, load_textures=load_textures)
                mesh = a_obj.data
                atomic_cache[part_name] = mesh
                # Remove temporary builder objects; keep mesh datablock for instancing
                bpy.data.objects.remove(a_obj, do_unlink=True)
                if a_col is not None:
                    bpy.data.objects.remove(a_col, do_unlink=True)
            part_tris = len(mesh.loop_triangles) if mesh.loop_triangles else len(mesh.polygons) * 2
            inst_mesh = mesh
        else:
            src_obj, _, meta = kit[part_name]
            inst_mesh = _get_themed_mesh(src_obj.data, recipe.theme_id, theme_mesh_cache, load_textures=load_textures)
            part_tris = meta["triangles"]

        inst = bpy.data.objects.new(f"{recipe.station_id}_{idx:03d}_{part_name}", inst_mesh)
        inst.parent = root
        inst.location = Vector(item["pos"])
        rd = item["rot_deg"]
        inst.rotation_euler = Euler((math.radians(rd[0]), math.radians(rd[1]), math.radians(rd[2])), "XYZ")
        inst.scale = Vector(item["scale"])
        collection.objects.link(inst)

        counts[part_name] += 1
        total_tris += part_tris

        # Track approximate world bounds
        mat4 = (
            Matrix.Translation(inst.location)
            @ inst.rotation_euler.to_matrix().to_4x4()
            @ Matrix.Diagonal((inst.scale.x, inst.scale.y, inst.scale.z, 1.0))
        )
        for corner in inst.bound_box:
            wc = mat4 @ Vector(corner)
            bmin.x, bmin.y, bmin.z = min(bmin.x, wc.x), min(bmin.y, wc.y), min(bmin.z, wc.z)
            bmax.x, bmax.y, bmax.z = max(bmax.x, wc.x), max(bmax.y, wc.y), max(bmax.z, wc.z)

    dims = [round(bmax[i] - bmin[i], 2) for i in range(3)]
    meta = {
        "station_id": recipe.station_id,
        "theme": recipe.theme_id,
        "theme_label": STATION_THEMES[recipe.theme_id]["label"],
        "description": recipe.description,
        "instance_count": len(recipe.placements),
        "unique_components_used": len(counts),
        "triangles_instanced_total": total_tris,
        "dimensions_m": dims,
        "bounds": {
            "min": [round(bmin.x, 2), round(bmin.y, 2), round(bmin.z, 2)],
            "max": [round(bmax.x, 2), round(bmax.y, 2), round(bmax.z, 2)],
        },
        "component_breakdown": dict(sorted(counts.items())),
    }
    return root, meta
