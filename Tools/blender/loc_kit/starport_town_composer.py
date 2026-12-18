"""Hierarchical `micro_kit`-Assembled High-Concept Sci-Fi Frontier Starport Town (`starport_town`).

Proves SpaceGame's TRUE 4-Tier Hierarchical Pipeline end-to-end by assembling a complete
240m x 180m Frontier Starport Town & Trading Hub (Arden Meridian Crossing / Kharis Dustgate /
Vesper Frostwatch) where EVERY SINGLE building, tower, hangar, skybridge, landing pad substructure,
and navigable interior is assembled 100% by stamping hyper-detailed subcomponents from
`Tools/blender/loc_kit/micro_kit.py` via `MicroAssembler`!

12 Distinct Tier-2/3 Town Building Archetypes (100% `micro_kit`-assembled):
  1.  arch_01_flight_control_tower   — 32m Town Flight-Control & Customs Tower
  2.  arch_02_cantilevered_pad       — 28m Starport Landing Apron & Cantilevered Pad (ZERO 'H'!)
  3.  arch_03_customs_trade_hall     — 2-Storey Navigable Customs & Trade Exchange Hall
  4.  arch_04_mechanic_hangar        — 16m-Span Navigable Starport Mechanic & Refueling Hangar
  5.  arch_05_guild_exchange_tower   — 3-Storey Frontier Merchants' Guild Hall
  6.  arch_06_outfitter_shophouse    — 2-Storey Frontier Outfitter & Cantina Shophouse
  7.  arch_07_frontier_med_clinic    — 2-Storey Starport Med-Clinic & Bio-Station
  8.  arch_08_stacked_hab_block      — 3-Storey Modular Crew Hab-Block & Bunkhouse
  9.  arch_09_fuel_cryo_depot        — Starport Fuel & Cryo-Refining Manifold Tower
  10. arch_10_cargo_warehouse        — Heavy Freight & Customs Bonded Warehouse
  11. arch_11_power_comms_relay      — Town Fusion Substation & Subspace Relay Tower
  12. arch_12_skybridge_span         — 16m Elevated Pedestrian Truss Skybridge & Promenade Gateway

Compatible with Blender 4.2+ and Blender 5.x (Cycles GPU / CPU).
"""

from __future__ import annotations

import json
import math
import os
import sys
from typing import Any

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import micro_kit as mk  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit.geom import PROJECT  # noqa: E402

OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", "starport_town")


# ===========================================================================
# 1. Multi-Biome Theme Palette Factory (Arden / Kharis / Vesper + Sub-Palettes)
# ===========================================================================

BIOME_SPECS: dict[str, dict[str, Any]] = {
    "arden": {
        "title": "ARDEN MERIDIAN CROSSING (TEMPERATE FRONTIER STARPORT)",
        "climate": "temperate",
        "climate_amount": 0.24,
        "wealth": 0.68,
        "wear": 0.38,
        "base_theme": "military_sherman",
        # Weathered olive-slate / copper / warm frontier amber / cyan flight beacons
        "sub_palettes": {
            "civic": {
                "armor_hull":  (0.46, 0.49, 0.47),
                "steel_frame": (0.28, 0.31, 0.34),
                "accent_paint": (0.76, 0.38, 0.14),
            },
            "guild": {
                "armor_hull":  (0.56, 0.53, 0.47),
                "steel_frame": (0.30, 0.32, 0.35),
                "accent_paint": (0.18, 0.44, 0.48),
            },
            "industrial": {
                "armor_hull":  (0.38, 0.41, 0.42),
                "steel_frame": (0.26, 0.28, 0.30),
                "accent_paint": (0.82, 0.44, 0.10),
            },
            "commercial": {
                "armor_hull":  (0.52, 0.48, 0.42),
                "steel_frame": (0.32, 0.31, 0.30),
                "accent_paint": (0.72, 0.24, 0.14),
            },
            "clinic": {
                "armor_hull":  (0.72, 0.74, 0.73),
                "steel_frame": (0.34, 0.38, 0.42),
                "accent_paint": (0.14, 0.48, 0.62),
            },
        },
        "emissive_amber": (1.00, 0.64, 0.18),
        "emissive_warm":  (1.00, 0.88, 0.62),
        "emissive_cyan":  (0.14, 0.88, 1.00),
        "emissive_mult":  1.0,
        "terrain_base":   "cliff_rock",
        "terrain_tint":   (0.34, 0.38, 0.28),
        "ground_base":    "desert_dirt",
        "ground_tint":    (0.30, 0.31, 0.26),
        "concrete_tint":  (0.42, 0.43, 0.40),
    },
    "kharis": {
        "title": "KHARIS DUSTGATE TRADING TOWN (ARID DESERT CANYON STARPORT)",
        "climate": "arid",
        "climate_amount": 0.46,
        "wealth": 0.54,
        "wear": 0.54,
        "base_theme": "refinery_industrial",
        # Sun-baked ochre / sandstone / weathered bronze / desert teal & terracotta
        "sub_palettes": {
            "civic": {
                "armor_hull":  (0.68, 0.55, 0.40),
                "steel_frame": (0.38, 0.31, 0.25),
                "accent_paint": (0.78, 0.30, 0.10),
            },
            "guild": {
                "armor_hull":  (0.74, 0.62, 0.46),
                "steel_frame": (0.40, 0.34, 0.27),
                "accent_paint": (0.16, 0.50, 0.52),
            },
            "industrial": {
                "armor_hull":  (0.52, 0.44, 0.35),
                "steel_frame": (0.34, 0.28, 0.22),
                "accent_paint": (0.86, 0.46, 0.10),
            },
            "commercial": {
                "armor_hull":  (0.66, 0.50, 0.36),
                "steel_frame": (0.36, 0.30, 0.25),
                "accent_paint": (0.72, 0.22, 0.12),
            },
            "clinic": {
                "armor_hull":  (0.78, 0.72, 0.60),
                "steel_frame": (0.44, 0.38, 0.32),
                "accent_paint": (0.18, 0.52, 0.58),
            },
        },
        "emissive_amber": (1.00, 0.56, 0.12),
        "emissive_warm":  (1.00, 0.84, 0.54),
        "emissive_cyan":  (0.16, 0.86, 0.96),
        "emissive_mult":  1.05,
        "terrain_base":   "red_cliff_rock",
        "terrain_tint":   (0.76, 0.46, 0.28),
        "ground_base":    "desert_dirt",
        "ground_tint":    (0.72, 0.52, 0.34),
        "concrete_tint":  (0.58, 0.48, 0.38),
    },
    "vesper": {
        "title": "VESPER FROSTWATCH FRONTIER TOWN (ARCTIC TWILIGHT STARPORT)",
        "climate": "arctic",
        "climate_amount": 0.62,
        "wealth": 0.76,
        "wear": 0.26,
        "base_theme": "megacity_vesper",
        # Crisp frosted white / ice-slate blue + blazing warm amber promenade lights & cyan flight beacons!
        "sub_palettes": {
            "civic": {
                "armor_hull":  (0.80, 0.85, 0.92),
                "steel_frame": (0.38, 0.46, 0.56),
                "accent_paint": (0.90, 0.40, 0.08),
            },
            "guild": {
                "armor_hull":  (0.72, 0.79, 0.88),
                "steel_frame": (0.32, 0.40, 0.52),
                "accent_paint": (0.14, 0.42, 0.68),
            },
            "industrial": {
                "armor_hull":  (0.62, 0.68, 0.76),
                "steel_frame": (0.30, 0.36, 0.46),
                "accent_paint": (0.92, 0.46, 0.08),
            },
            "commercial": {
                "armor_hull":  (0.76, 0.81, 0.88),
                "steel_frame": (0.36, 0.44, 0.54),
                "accent_paint": (0.82, 0.24, 0.14),
            },
            "clinic": {
                "armor_hull":  (0.88, 0.91, 0.96),
                "steel_frame": (0.42, 0.50, 0.62),
                "accent_paint": (0.12, 0.52, 0.78),
            },
        },
        "emissive_amber": (1.00, 0.60, 0.12),
        "emissive_warm":  (1.00, 0.84, 0.50),
        "emissive_cyan":  (0.10, 0.94, 1.00),
        "emissive_mult":  1.75,  # Extra bright warm amber & cyan beacons cutting through arctic twilight!
        "terrain_base":   "cliff_rock",
        "terrain_tint":   (0.54, 0.64, 0.76),
        "ground_base":    "concrete_brutalist",
        "ground_tint":    (0.72, 0.78, 0.86),
        "concrete_tint":  (0.56, 0.62, 0.70),
    },
}


def build_town_biome_palettes(biome: str = "arden") -> dict[str, dict[str, bpy.types.Material]]:
    """Builds and caches 5 cohesive per-building material override palettes for a given planet biome."""
    spec = BIOME_SPECS.get(biome, BIOME_SPECS["arden"])
    clim = spec["climate"]
    camt = spec["climate_amount"]
    wlth = spec["wealth"]
    wr = spec["wear"]
    em_mult = float(spec["emissive_mult"])

    base_mats = mk.build_theme_materials(
        spec["base_theme"],
        climate=clim,
        climate_amount=camt,
        wealth=wlth,
        wear=wr,
    )
    # Override emissives & concrete to match planet atmosphere precisely
    pfx = f"ST_{biome}"
    base_mats["mk_emissive_amber"] = pbr.get_emissive_material(
        f"{pfx}_emi_amber", spec["emissive_amber"], strength=9.5 * em_mult
    )
    base_mats["mk_emissive_warm"] = pbr.get_emissive_material(
        f"{pfx}_emi_warm", spec["emissive_warm"], strength=10.5 * em_mult
    )
    base_mats["mk_emissive_cyan"] = pbr.get_emissive_material(
        f"{pfx}_emi_cyan", spec["emissive_cyan"], strength=8.8 * em_mult
    )
    base_mats["mk_concrete"] = pbr.get_layered_material(
        f"{pfx}_concrete", "concrete_brutalist",
        tint=spec["concrete_tint"], climate=clim, climate_amount=camt * 0.72,
        wealth=wlth * 0.85, wear=wr * 1.05, uv_scale=0.38, triplanar=True,
        rough_bias=0.04, metallic_override=0.0, bump_strength=0.92,
    )

    palettes: dict[str, dict[str, bpy.types.Material]] = {}
    for role, cols in spec["sub_palettes"].items():
        pm = dict(base_mats)
        rp = f"{pfx}_{role}"
        pm["mk_armor_hull"] = pbr.get_layered_material(
            f"{rp}_armor", "brushed_titanium",
            tint=cols["armor_hull"], climate=clim, climate_amount=camt * 0.48,
            wealth=wlth, wear=wr * 0.85, uv_scale=0.62, triplanar=True,
            rough_bias=-0.04, metallic_override=0.62 if biome != "kharis" else 0.42,
            bump_strength=0.44,
        )
        pm["mk_steel_frame"] = pbr.get_layered_material(
            f"{rp}_frame", "painted_steel",
            tint=cols["steel_frame"], climate=clim, climate_amount=camt * 0.52,
            wealth=wlth * 0.90, wear=wr * 1.02, uv_scale=0.58, triplanar=True,
            rough_bias=0.04, metallic_override=0.72, bump_strength=0.56,
        )
        pm["mk_accent_paint"] = pbr.get_layered_material(
            f"{rp}_accent", "painted_steel",
            tint=cols["accent_paint"], climate=clim, climate_amount=camt * 0.30,
            wealth=wlth, wear=wr * 0.92, uv_scale=0.65, triplanar=True,
            rough_bias=-0.05, metallic_override=0.32, bump_strength=0.45,
        )
        palettes[role] = pm

    # Clean, rich interior theme for navigable Customs Hall & Mechanic Hangar
    int_customs = mk.build_theme_materials(
        "interior_clean", climate="none", climate_amount=0.0, wealth=0.84, wear=0.20
    )
    int_customs["mk_armor_hull"] = pbr.get_layered_material(
        f"{pfx}_int_cust_hull", "brushed_titanium",
        tint=(0.56, 0.59, 0.62), climate="none", climate_amount=0.0,
        wealth=0.84, wear=0.22, uv_scale=0.65, triplanar=True,
        rough_bias=-0.04, metallic_override=0.66, bump_strength=0.36,
    )
    int_customs["mk_accent_paint"] = pbr.get_layered_material(
        f"{pfx}_int_cust_acc", "painted_steel",
        tint=(0.82, 0.44, 0.14), climate="none", climate_amount=0.0,
        wealth=0.86, wear=0.22, uv_scale=0.70, triplanar=True,
        rough_bias=-0.06, metallic_override=0.34, bump_strength=0.36,
    )
    int_customs["mk_emissive_warm"] = pbr.get_emissive_material(f"{pfx}_ic_warm", (1.00, 0.86, 0.58), strength=8.5)
    int_customs["mk_emissive_amber"] = pbr.get_emissive_material(f"{pfx}_ic_amb", (1.00, 0.58, 0.14), strength=7.8)
    int_customs["mk_emissive_cyan"] = pbr.get_emissive_material(f"{pfx}_ic_cyn", (0.14, 0.90, 1.00), strength=8.2)
    palettes["interior_customs"] = int_customs

    int_hangar = mk.build_theme_materials(
        "military_sherman", climate="none", climate_amount=0.0, wealth=0.62, wear=0.46
    )
    int_hangar["mk_armor_hull"] = pbr.get_layered_material(
        f"{pfx}_int_hng_hull", "brushed_titanium",
        tint=(0.38, 0.41, 0.44), climate="none", climate_amount=0.0,
        wealth=0.64, wear=0.46, uv_scale=0.62, triplanar=True,
        rough_bias=0.02, metallic_override=0.74, bump_strength=0.46,
    )
    int_hangar["mk_accent_paint"] = pbr.get_layered_material(
        f"{pfx}_int_hng_acc", "painted_steel",
        tint=(0.86, 0.44, 0.10), climate="none", climate_amount=0.0,
        wealth=0.66, wear=0.48, uv_scale=0.65, triplanar=True,
        rough_bias=-0.02, metallic_override=0.32, bump_strength=0.48,
    )
    int_hangar["mk_emissive_warm"] = pbr.get_emissive_material(f"{pfx}_ih_warm", (1.00, 0.84, 0.54), strength=9.5)
    int_hangar["mk_emissive_amber"] = pbr.get_emissive_material(f"{pfx}_ih_amb", (1.00, 0.54, 0.10), strength=8.5)
    int_hangar["mk_emissive_cyan"] = pbr.get_emissive_material(f"{pfx}_ih_cyn", (0.16, 0.88, 1.00), strength=8.0)
    palettes["interior_hangar"] = int_hangar

    return palettes


def get_slab_material(biome: str, kind: str = "concrete") -> bpy.types.Material:
    """Clean scanned PBR materials for foundation plinths, interior floors, and UV-mapped landing pads."""
    spec = BIOME_SPECS.get(biome, BIOME_SPECS["arden"])
    clim = spec["climate"]
    camt = spec["climate_amount"]
    wlth = spec["wealth"]
    wr = spec["wear"]

    if kind == "pad":
        return pbr.make_scifi_pad_material(f"ST_{biome}_SciFiPad", climate=clim, wealth=wlth)
    if kind == "interior_floor":
        return pbr.get_layered_material(
            f"ST_{biome}_IntFloor", "brushed_titanium",
            tint=(0.18, 0.20, 0.23), climate="none", climate_amount=0.0,
            wealth=0.78, wear=0.32, uv_scale=0.55, triplanar=True,
            rough_bias=-0.08, metallic_override=0.42, bump_strength=0.35,
        )
    if kind == "hangar_floor":
        return pbr.get_layered_material(
            f"ST_{biome}_HangarFloor", "concrete_brutalist",
            tint=(0.30, 0.32, 0.35), climate="none", climate_amount=0.0,
            wealth=0.68, wear=0.42, uv_scale=0.35, triplanar=True,
            rough_bias=-0.16, metallic_override=0.22, bump_strength=0.58,
        )
    if kind == "dark_core":
        return pbr.get_layered_material(
            f"ST_{biome}_DarkCore", "brushed_titanium",
            tint=(0.07, 0.08, 0.10), climate="none", climate_amount=0.0,
            wealth=0.70, wear=0.25, uv_scale=0.50, triplanar=True,
            rough_bias=0.18, metallic_override=0.45, bump_strength=0.25,
        )
    if kind == "window_glow_warm":
        em = 2.6 * float(spec["emissive_mult"])
        return pbr.get_emissive_material(f"ST_{biome}_WinGlowWarm", spec["emissive_warm"], strength=em)
    if kind == "window_glow_cyan":
        em = 2.2 * float(spec["emissive_mult"])
        return pbr.get_emissive_material(f"ST_{biome}_WinGlowCyan", spec["emissive_cyan"], strength=em)
    if kind == "street_asphalt":
        return pbr.get_layered_material(
            f"ST_{biome}_StreetAsphalt", "asphalt_pad",
            tint=(0.20, 0.21, 0.23) if biome != "kharis" else (0.38, 0.30, 0.22),
            climate=clim, climate_amount=camt * 0.42,
            wealth=wlth * 0.85, wear=wr * 1.05, uv_scale=0.28, triplanar=True,
            rough_bias=-0.14 if biome == "arden" else -0.04, metallic_override=0.06, bump_strength=0.78,
        )
    if kind == "terrain_rock":
        return pbr.get_layered_material(
            f"ST_{biome}_TerrainRock", spec["terrain_base"],
            tint=spec["terrain_tint"], climate=clim,
            climate_amount=min(0.88, camt * 1.38),
            wealth=0.50, wear=0.62, uv_scale=0.06, triplanar=True,
            rough_bias=0.12, metallic_override=0.0, bump_strength=1.15,
        )
    if kind == "terrain_basin":
        return pbr.get_layered_material(
            f"ST_{biome}_TerrainBasin", spec["ground_base"],
            tint=spec["ground_tint"], climate=clim,
            climate_amount=min(0.82, camt * 1.25),
            wealth=0.52, wear=0.58, uv_scale=0.10, triplanar=True,
            rough_bias=0.10, metallic_override=0.0, bump_strength=0.95,
        )
    return pbr.get_layered_material(
        f"ST_{biome}_PlinthConcrete", "concrete_brutalist",
        tint=spec["concrete_tint"], climate=clim, climate_amount=camt * 0.68,
        wealth=wlth * 0.82, wear=wr * 1.05, uv_scale=0.32, triplanar=True,
        rough_bias=0.04, metallic_override=0.0, bump_strength=0.92,
    )


# ===========================================================================
# 2. LocalMicroAssembler (Rotated Building-Space Wrapper Around mk.MicroAssembler)
# ===========================================================================

class LocalMicroAssembler:
    """Transforms building-local coordinates & yaw into world-space `mk.MicroAssembler.stamp()` calls."""

    def __init__(
        self,
        asm: mk.MicroAssembler,
        origin: tuple[float, float, float] = (0.0, 0.0, 0.0),
        yaw_deg: float = 0.0,
        mat_overrides: dict[str, bpy.types.Material] | None = None,
        collection: bpy.types.Collection | None = None,
    ):
        self.asm = asm
        self.origin = Vector(origin)
        self.yaw_deg = float(yaw_deg)
        self.rot_mat = Euler((0.0, 0.0, math.radians(self.yaw_deg)), "XYZ").to_matrix()
        self.mat_overrides = mat_overrides
        self.collection = collection if collection is not None else asm.collection
        self.objects: list[bpy.types.Object] = []

    def to_world_pt(self, pt: tuple[float, float, float]) -> tuple[float, float, float]:
        wp = self.origin + (self.rot_mat @ Vector(pt))
        return (wp.x, wp.y, wp.z)

    def to_world_rot_rad(self, rot_deg: tuple[float, float, float]) -> tuple[float, float, float]:
        local_m = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ").to_matrix()
        e = (self.rot_mat @ local_m).to_euler("XYZ")
        return (e.x, e.y, e.z)

    def stamp(
        self,
        part_id: str,
        loc: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
        scale: float | tuple[float, float, float] = (1.0, 1.0, 1.0),
        *,
        mat_overrides: dict[str, bpy.types.Material] | None = None,
        name: str | None = None,
    ) -> bpy.types.Object:
        ov = self.mat_overrides
        if mat_overrides is not None:
            ov = dict(ov or {})
            ov.update(mat_overrides)
        obj = self.asm.stamp(
            part_id,
            loc=self.to_world_pt(loc),
            rot=self.to_world_rot_rad(rot_deg),
            scale=scale,
            mat_overrides=ov,
            name=name,
        )
        self.objects.append(obj)
        return obj

    def add_slab(
        self,
        name: str,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        mat: bpy.types.Material,
        *,
        chamfer: float = 0.08,
        uv_pad: bool = False,
    ) -> bpy.types.Object:
        """Creates a clean chamfered structural foundation plinth, roof deck, or UV-mapped landing pad slab."""
        sx, sy, sz = size
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((sx, sy, sz, 1.0)))
        if chamfer > 0.0 and not uv_pad:
            c = min(chamfer, sx * 0.15, sy * 0.15, sz * 0.25)
            bmesh.ops.bevel(
                bm, geom=list(bm.edges), offset=c, offset_type="OFFSET",
                segments=2, profile=0.5, affect="EDGES", clamp_overlap=True,
            )
        uv_layer = bm.loops.layers.uv.new("UVMap")
        for f in bm.faces:
            n = f.normal
            for loop in f.loops:
                co = loop.vert.co
                if uv_pad and abs(n.z) > 0.7:
                    u = (co.x / max(sx, 1e-4)) + 0.5
                    v = (co.y / max(sy, 1e-4)) + 0.5
                elif abs(n.z) > 0.7:
                    u, v = co.x * 0.25, co.y * 0.25
                elif abs(n.x) > 0.7:
                    u, v = co.y * 0.25, co.z * 0.25
                else:
                    u, v = co.x * 0.25, co.z * 0.25
                loop[uv_layer].uv = (u, v)

        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(mat)
        obj = bpy.data.objects.new(name, mesh)
        obj.location = Vector(self.to_world_pt(center))
        obj.rotation_euler = Euler((0.0, 0.0, math.radians(self.yaw_deg)), "XYZ")
        self.collection.objects.link(obj)
        return obj

    def stats(self) -> dict[str, Any]:
        total_tris = 0
        unique_parts: set[str] = set()
        for o in self.objects:
            if o.data:
                total_tris += mk._mesh_tri_count(o.data)
                unique_parts.add(o.data.name)
        return {
            "instances": len(self.objects),
            "unique_parts": len(unique_parts),
            "total_tris": total_tris,
        }


# ===========================================================================
# 3. Real Sculpted 171k-Tri Wyvern V4.5 Loader & Placer (`ship.glb`)
# ===========================================================================

_WYVERN_CACHE: list[tuple[bpy.types.Mesh, Matrix]] | None = None
_WYVERN_TRIS: int = 0


def _get_wyvern_pbr_mat(slot_name: str, biome: str = "arden") -> bpy.types.Material:
    key = f"ST_{biome}_Wyvern_{slot_name}"
    existing = bpy.data.materials.get(key)
    if existing is not None:
        return existing
    clim = BIOME_SPECS.get(biome, BIOME_SPECS["arden"])["climate"]
    camt = 0.08 if clim == "arctic" else (0.06 if clim == "arid" else 0.04)
    s = slot_name.lower().split(".")[0]
    if s in ("hull_primary",):
        return pbr.get_layered_material(
            key, "brushed_titanium", tint=(0.76, 0.79, 0.83), climate=clim, climate_amount=camt,
            wealth=0.92, wear=0.16, uv_scale=0.65, triplanar=True, rough_bias=-0.10, metallic_override=0.40, bump_strength=0.22,
        )
    if s in ("hull_secondary", "interior_panel"):
        return pbr.get_layered_material(
            key, "brushed_titanium", tint=(0.34, 0.38, 0.44), climate=clim, climate_amount=camt * 0.7,
            wealth=0.90, wear=0.20, uv_scale=0.72, triplanar=True, rough_bias=-0.05, metallic_override=0.68, bump_strength=0.28,
        )
    if s in ("hull_accent",):
        return pbr.get_layered_material(
            key, "painted_steel", tint=(0.88, 0.30, 0.08), climate=clim, climate_amount=0.0,
            wealth=0.92, wear=0.18, uv_scale=0.80, triplanar=True, rough_bias=-0.04, metallic_override=0.24, bump_strength=0.25,
        )
    if s in ("armor_dark", "hull_trim", "hull_trim_sheet", "decal_dark", "interior_dark", "machinery"):
        return pbr.get_layered_material(
            key, "brushed_titanium", tint=(0.15, 0.17, 0.21), climate=clim, climate_amount=0.0,
            wealth=0.88, wear=0.22, uv_scale=0.85, triplanar=True, rough_bias=0.02, metallic_override=0.84, bump_strength=0.30,
        )
    if s in ("metal_bare",):
        return pbr.get_layered_material(
            key, "brushed_titanium", tint=(0.70, 0.74, 0.80), climate="none", climate_amount=0.0,
            wealth=0.95, wear=0.10, uv_scale=1.1, triplanar=True, rough_bias=-0.22, metallic_override=0.94, bump_strength=0.18,
        )
    if s in ("metal_dark", "floor_grate"):
        return pbr.get_layered_material(
            key, "brushed_titanium", tint=(0.18, 0.20, 0.24), climate="none", climate_amount=0.0,
            wealth=0.86, wear=0.24, uv_scale=1.0, triplanar=True, rough_bias=-0.06, metallic_override=0.88, bump_strength=0.32,
        )
    if s in ("glass",):
        return pbr.get_glass_material(key, tint=(0.24, 0.38, 0.48), roughness=0.04, ior=1.48)
    if s in ("seat_fabric", "rubber"):
        return pbr.get_layered_material(
            key, "canvas_tarp", tint=(0.08, 0.09, 0.11), climate="none", climate_amount=0.0,
            wealth=0.90, wear=0.16, uv_scale=2.2, triplanar=True, rough_bias=0.22, metallic_override=0.0, bump_strength=0.28,
        )
    if s in ("hazard",):
        return pbr.get_layered_material(
            key, "painted_steel", tint=(0.94, 0.58, 0.08), climate="none", climate_amount=0.0,
            wealth=0.90, wear=0.18, uv_scale=1.0, triplanar=True, rough_bias=0.04, metallic_override=0.16, bump_strength=0.28,
        )
    if s in ("engine_glow",):
        return pbr.get_emissive_material(key, (0.14, 0.88, 1.00), strength=14.0)
    if s in ("light_white",):
        return pbr.get_emissive_material(key, (0.96, 0.98, 1.00), strength=12.0)
    if s in ("light_red",):
        return pbr.get_emissive_material(key, (1.00, 0.14, 0.08), strength=12.0)
    if s in ("light_green",):
        return pbr.get_emissive_material(key, (0.16, 0.98, 0.36), strength=12.0)
    return pbr.get_layered_material(
        key, "brushed_titanium", tint=(0.42, 0.46, 0.52), climate=clim, climate_amount=0.0,
        wealth=0.88, wear=0.18, uv_scale=0.80, triplanar=True, metallic_override=0.72, bump_strength=0.26,
    )


def _load_wyvern_template() -> list[tuple[bpy.types.Mesh, Matrix]]:
    global _WYVERN_CACHE, _WYVERN_TRIS
    if _WYVERN_CACHE is not None:
        return _WYVERN_CACHE
    ship_path = os.path.join(PROJECT, "SourceAssets", "generated", "ship_v4", "ship.glb")
    if not os.path.isfile(ship_path):
        print(f"[starport_town] WARNING: Missing {ship_path}; skipping Wyvern placement!", flush=True)
        _WYVERN_CACHE = []
        return _WYVERN_CACHE

    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=ship_path)
    imported = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()

    mesh_objs = [o for o in imported if o.type == "MESH" and o.data is not None and len(o.data.vertices) > 0]
    lo_x = lo_y = lo_z = 1e9
    hi_x = hi_y = hi_z = -1e9
    total_tris = 0
    parts: list[tuple[bpy.types.Mesh, Matrix]] = []
    for o in mesh_objs:
        mw = o.matrix_world.copy()
        m = o.data
        m.calc_loop_triangles()
        total_tris += len(m.loop_triangles)
        for v in m.vertices:
            wp = mw @ v.co
            lo_x, hi_x = min(lo_x, wp.x), max(hi_x, wp.x)
            lo_y, hi_y = min(lo_y, wp.y), max(hi_y, wp.y)
            lo_z, hi_z = min(lo_z, wp.z), max(hi_z, wp.z)
        m.use_fake_user = True
        parts.append((m, mw))

    cx, cy = (lo_x + hi_x) * 0.5, (lo_y + hi_y) * 0.5
    shift = Matrix.Translation(Vector((-cx, -cy, -lo_z)))
    _WYVERN_CACHE = [(m, shift @ mw) for (m, mw) in parts]
    _WYVERN_TRIS = total_tris

    for o in imported:
        if o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)
    print(
        f"[starport_town] Loaded Wyvern V4.5 ({len(_WYVERN_CACHE)} meshes, {total_tris:,d} tris, "
        f"{hi_x - lo_x:.2f}x{hi_y - lo_y:.2f}x{hi_z - lo_z:.2f}m, auto-grounded Z=0.0)",
        flush=True,
    )
    return _WYVERN_CACHE


def place_wyvern(
    collection: bpy.types.Collection,
    loc: tuple[float, float, float],
    yaw_deg: float = -35.0,
    scale: float = 1.0,
    biome: str = "arden",
    tag: str = "Wyvern_PAD01",
) -> int:
    parts = _load_wyvern_template()
    if not parts:
        return 0
    root_m = (
        Matrix.Translation(Vector(loc))
        @ Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ").to_matrix().to_4x4()
        @ Matrix.Scale(scale, 4)
    )
    for idx, (mesh, local_m) in enumerate(parts):
        obj = bpy.data.objects.new(f"{tag}_{idx:02d}", mesh)
        obj.matrix_world = root_m @ local_m
        collection.objects.link(obj)
        for s_idx, slot in enumerate(obj.material_slots):
            if slot.material is not None:
                pbr_mat = _get_wyvern_pbr_mat(slot.material.name, biome=biome)
                slot.link = "OBJECT"
                slot.material = pbr_mat
    return _WYVERN_TRIS


# ===========================================================================
# 4. Architectural Enclosure Helpers (100% Stamped `micro_kit` Facade Walls!)
# ===========================================================================

def _stamp_facade_ring(
    loc_asm: LocalMicroAssembler,
    nx: int,
    ny: int,
    z: float,
    wall_fn,
    *,
    corner_part: str | None = "mk_corner_bumper_4m",
    fin_part: str | None = None,
    include_cove: bool = False,
) -> None:
    """Stamps a closed rectangular perimeter of 4m `micro_kit` facade bays centered at X=0, Y=0.

    Width W = nx * 4.0, Depth D = ny * 4.0.
    `wall_fn(side, i, n)` returns a part_id (or tuple `(part_id, z_off, y_out)`) for each 4m bay:
      side in ('S', 'N', 'E', 'W').
    """
    W, D = nx * 4.0, ny * 4.0
    hx, hy = W * 0.5, D * 0.5

    # Corner piers covering every 90-deg facade corner cleanly
    if corner_part:
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                loc_asm.stamp(corner_part, loc=(sx * hx, sy * hy, z), scale=(1.0, 1.0, 0.94))

    # South (-Y, rot 0) & North (+Y, rot 180)
    for side, y_pos, rdeg, sgn in (("S", -hy, 0.0, -1.0), ("N", +hy, 180.0, +1.0)):
        for i in range(nx):
            x = -hx + 2.0 + i * 4.0
            spec = wall_fn(side, i, nx)
            if spec is not None:
                pid, zoff, yout = spec if isinstance(spec, tuple) else (spec, 0.0, 0.0)
                loc_asm.stamp(pid, loc=(x, y_pos + sgn * yout, z + zoff), rot_deg=(0.0, 0.0, rdeg))
                if pid == "mk_ballistic_window_4m" and include_cove:
                    loc_asm.stamp("mk_light_cove_4m", loc=(x, y_pos + sgn * 0.24, z + 0.22), rot_deg=(0.0, 0.0, rdeg))
        if fin_part and nx >= 2:
            for i in range(1, nx):
                x = -hx + i * 4.0
                loc_asm.stamp(fin_part, loc=(x, y_pos + sgn * 0.14, z), rot_deg=(0.0, 0.0, rdeg), scale=(1.0, 1.0, 0.92))

    # East (+X, rot +90) & West (-X, rot -90)
    for side, x_pos, rdeg, sgn in (("E", +hx, 90.0, +1.0), ("W", -hx, -90.0, -1.0)):
        for i in range(ny):
            y = -hy + 2.0 + i * 4.0
            spec = wall_fn(side, i, ny)
            if spec is not None:
                pid, zoff, yout = spec if isinstance(spec, tuple) else (spec, 0.0, 0.0)
                loc_asm.stamp(pid, loc=(x_pos + sgn * yout, y, z + zoff), rot_deg=(0.0, 0.0, rdeg))
                if pid == "mk_ballistic_window_4m" and include_cove:
                    loc_asm.stamp("mk_light_cove_4m", loc=(x_pos + sgn * 0.24, y, z + 0.22), rot_deg=(0.0, 0.0, rdeg))
        if fin_part and ny >= 2:
            for i in range(1, ny):
                y = -hy + i * 4.0
                loc_asm.stamp(fin_part, loc=(x_pos + sgn * 0.14, y, z), rot_deg=(0.0, 0.0, rdeg), scale=(1.0, 1.0, 0.92))


def _stamp_roof_parapet(loc_asm: LocalMicroAssembler, nx: int, ny: int, z: float) -> None:
    """Stamps a full perimeter of sloped armored `mk_parapet_cap_4m` around a roof edge."""
    W, D = nx * 4.0, ny * 4.0
    hx, hy = W * 0.5, D * 0.5
    for i in range(nx):
        x = -hx + 2.0 + i * 4.0
        loc_asm.stamp("mk_parapet_cap_4m", loc=(x, -hy + 0.12, z), rot_deg=(0.0, 0.0, 0.0))
        loc_asm.stamp("mk_parapet_cap_4m", loc=(x, +hy - 0.12, z), rot_deg=(0.0, 0.0, 180.0))
    for i in range(ny):
        y = -hy + 2.0 + i * 4.0
        loc_asm.stamp("mk_parapet_cap_4m", loc=(+hx - 0.12, y, z), rot_deg=(0.0, 0.0, 90.0))
        loc_asm.stamp("mk_parapet_cap_4m", loc=(-hx + 0.12, y, z), rot_deg=(0.0, 0.0, -90.0))


def _add_interior_glow_backing(
    loc_asm: LocalMicroAssembler,
    name_prefix: str,
    W: float,
    D: float,
    z_bot: float,
    z_top: float,
    biome: str,
    warm_floors: list[float] | None = None,
    cyan_floors: list[float] | None = None,
) -> None:
    """Adds a recessed dark opaque core inside non-navigable exterior buildings + warm/cyan window backing strips."""
    h = max(0.4, z_top - z_bot)
    loc_asm.add_slab(
        f"{name_prefix}_Core", (0.0, 0.0, z_bot + h * 0.5),
        (max(1.0, W - 0.85), max(1.0, D - 0.85), h - 0.08),
        get_slab_material(biome, "dark_core"), chamfer=0.0,
    )
    for fz in (warm_floors or []):
        loc_asm.add_slab(
            f"{name_prefix}_WarmLit_{fz:.1f}", (0.0, 0.0, fz + 1.80),
            (max(1.0, W - 0.72), max(1.0, D - 0.72), 1.45),
            get_slab_material(biome, "window_glow_warm"), chamfer=0.0,
        )
    for fz in (cyan_floors or []):
        loc_asm.add_slab(
            f"{name_prefix}_CyanLit_{fz:.1f}", (0.0, 0.0, fz + 1.80),
            (max(1.0, W - 0.72), max(1.0, D - 0.72), 1.45),
            get_slab_material(biome, "window_glow_cyan"), chamfer=0.0,
        )


# ===========================================================================
# 5. THE 12 DISTINCT TIER-2/3 TOWN BUILDING ARCHETYPES (100% `micro_kit`!)
# ===========================================================================

def build_arch_01_flight_control_tower(
    asm: mk.MicroAssembler,
    palettes: dict[str, dict[str, bpy.types.Material]],
    origin: tuple[float, float, float] = (0.0, 0.0, 0.0),
    yaw_deg: float = 0.0,
    biome: str = "arden",
    plinth_depth: float = 1.6,
) -> dict[str, Any]:
    """Archetype 01: 32.5m Town Flight-Control & Customs Tower (100% `micro_kit`-assembled!)."""
    la = LocalMicroAssembler(asm, origin, yaw_deg, palettes["civic"])
    la.add_slab("Tower_Plinth", (0.0, 0.0, -plinth_depth * 0.5), (14.2, 14.2, plinth_depth), get_slab_material(biome, "concrete"), chamfer=0.14)

    # --- TIER A: Armored Podium Base (12m x 12m, 3 storeys, Z=0..10.8m) ---
    _add_interior_glow_backing(la, "TwrBase", 12.0, 12.0, 0.05, 10.8, biome, warm_floors=[3.6, 7.2])
    for sz in (0.0, 3.6, 7.2):
        def _base_wall(side, i, n, _sz=sz):
            if _sz == 0.0:
                if side == "S" and i == 1:
                    return ("mk_int_bulkhead_frame", 0.0, 0.02)
                if side in ("E", "W") and i == 1:
                    return ("mk_blast_shutter_4m", 0.0, 0.0)
                return "mk_armor_panel_4m"
            if _sz == 3.6:
                if i == 1:
                    return ("mk_ballistic_window_4m", 0.55, 0.0)
                return "mk_ribbed_bulkhead_4m" if (side in ("E", "W")) else "mk_armor_panel_4m"
            if i == 1 and side in ("S", "E"):
                return ("mk_hvac_louver_bay_4m", 0.60, 0.05)
            return "mk_armor_panel_4m"
        _stamp_facade_ring(la, 3, 3, sz, _base_wall, corner_part="mk_corner_bumper_4m", fin_part="mk_aero_shroud_fin_4m", include_cove=True)

    # Heavy vertical I-beam structural piers + collar bands flanking podium front & sides
    for sx in (-6.2, 6.2):
        for sy in (-2.0, 2.0):
            la.stamp("mk_ibeam_column_4m", loc=(sx, sy, 0.0))
            la.stamp("mk_ibeam_column_4m", loc=(sx, sy, 3.6))
            la.stamp("mk_ibeam_column_4m", loc=(sx, sy, 7.2))
            la.stamp("mk_column_collar_band", loc=(sx, sy, 3.6))
            la.stamp("mk_column_collar_band", loc=(sx, sy, 7.2))
    # Front cantilevered canopy + signage + maintenance balconies on podium
    la.stamp("mk_maint_balcony_4m", loc=(0.0, -6.12, 3.60))
    la.stamp("mk_holo_sign_housing", loc=(0.0, -6.48, 7.05))
    la.stamp("mk_holo_sign_housing", loc=(6.48, 0.0, 7.05), rot_deg=(0.0, 0.0, 90.0))
    for sz in (0.0, 3.6, 7.2):
        la.stamp("mk_conduit_riser_4m", loc=(-4.8, -6.16, sz))
        la.stamp("mk_conduit_riser_4m", loc=(4.8, 6.16, sz), rot_deg=(0.0, 0.0, 180.0))
    _stamp_roof_parapet(la, 3, 3, 10.8)

    # --- TIER B: Tapered Aerodynamic Structural Neck (8m x 8m, Z=10.8..18.0m) ---
    _add_interior_glow_backing(la, "TwrNeck", 8.0, 8.0, 10.8, 18.0, biome, cyan_floors=[14.4])
    for sz in (10.8, 14.4):
        def _neck_wall(side, i, n, _sz=sz):
            if _sz == 14.4 and side in ("S", "E") and i == 0:
                return ("mk_ballistic_window_4m", 0.55, 0.0)
            return "mk_armor_panel_4m"
        _stamp_facade_ring(la, 2, 2, sz, _neck_wall, corner_part="mk_corner_bumper_4m", fin_part="mk_aero_shroud_fin_4m", include_cove=True)
        # Ablative dark thermal shield arrays & radiator cooling banks hugging the tower neck!
        la.stamp("mk_thermal_tile_array", loc=(0.0, -4.16, sz + 1.80))
        la.stamp("mk_thermal_tile_array", loc=(0.0, +4.16, sz + 1.80), rot_deg=(0.0, 0.0, 180.0))
    la.stamp("mk_radiator_fin_bank", loc=(-4.30, 0.0, 11.4), rot_deg=(0.0, 0.0, -90.0))
    la.stamp("mk_radiator_fin_bank", loc=(+4.30, 0.0, 11.4), rot_deg=(0.0, 0.0, 90.0))
    la.stamp("mk_maint_balcony_4m", loc=(0.0, -4.15, 14.4))

    # --- TIER C: Cantilevered 360-deg Flight-Control Bridge Deck (16m x 12m at Z=18.0..23.2m) ---
    # 8 massive diagonal blast braces + Warren truss ring supporting the overhanging control deck!
    for x in (-4.0, 4.0):
        la.stamp("mk_diag_blast_brace_4m", loc=(x, -3.6, 15.2), rot_deg=(0.0, 0.0, 180.0))
        la.stamp("mk_diag_blast_brace_4m", loc=(x, +3.6, 15.2), rot_deg=(0.0, 0.0, 0.0))
    for y in (-2.0, 2.0):
        la.stamp("mk_diag_blast_brace_4m", loc=(-3.6, y, 15.2), rot_deg=(0.0, 0.0, 90.0))
        la.stamp("mk_diag_blast_brace_4m", loc=(+3.6, y, 15.2), rot_deg=(0.0, 0.0, -90.0))
    for i in range(4):
        x = -6.0 + i * 4.0
        la.stamp("mk_warren_truss_4m", loc=(x, -5.8, 18.4))
        la.stamp("mk_warren_truss_4m", loc=(x, +5.8, 18.4))
    for i in range(3):
        y = -4.0 + i * 4.0
        la.stamp("mk_warren_truss_4m", loc=(-7.8, y, 18.4), rot_deg=(0.0, 0.0, 90.0))
        la.stamp("mk_warren_truss_4m", loc=(+7.8, y, 18.4), rot_deg=(0.0, 0.0, 90.0))

    # Bridge floor & ceiling slabs + glowing interior command bay visible through 360-deg ballistic glass!
    la.add_slab("TwrBridgeFloor", (0.0, 0.0, 19.12), (15.8, 11.8, 0.36), get_slab_material(biome, "interior_floor"), chamfer=0.05)
    la.add_slab("TwrBridgeCeil", (0.0, 0.0, 22.88), (15.8, 11.8, 0.42), get_slab_material(biome, "dark_core"), chamfer=0.05)
    _add_interior_glow_backing(la, "TwrBridgeGlow", 12.6, 8.8, 19.35, 22.65, biome, cyan_floors=[19.3], warm_floors=[19.35])
    # Visible interior tactical consoles inside the panoramic control room
    la.stamp("mk_int_tactical_console", loc=(-2.2, -3.6, 19.3), rot_deg=(0.0, 0.0, 180.0))
    la.stamp("mk_int_tactical_console", loc=(+2.2, -3.6, 19.3), rot_deg=(0.0, 0.0, 180.0))
    la.stamp("mk_int_holo_pedestal", loc=(0.0, 0.0, 19.3))

    # Panoramic 360-deg ballistic control windows + swept aerodynamic corner fins
    def _bridge_wall(side, i, n):
        return ("mk_ballistic_window_4m", 0.50, 0.0)
    _stamp_facade_ring(la, 4, 3, 19.30, _bridge_wall, corner_part="mk_corner_bumper_4m", fin_part="mk_aero_shroud_fin_4m", include_cove=True)

    # Walkable exterior observation catwalk + safety railings + approach laser beacons + floodlights!
    for x in (-6.0, -2.0, 2.0, 6.0):
        la.stamp("mk_catwalk_grate_4m", loc=(x, -6.75, 19.25))
        la.stamp("mk_safety_rail_4m", loc=(x, -7.42, 19.25))
    la.stamp("mk_laser_beacon_arm", loc=(-7.8, -6.2, 18.8))
    la.stamp("mk_laser_beacon_arm", loc=(+7.8, -6.2, 18.8))
    la.stamp("mk_laser_beacon_arm", loc=(+8.2, 0.0, 18.8), rot_deg=(0.0, 0.0, 90.0))
    la.stamp("mk_holo_sign_housing", loc=(0.0, -6.55, 18.55), rot_deg=(0.0, 0.0, 180.0))
    la.stamp("mk_holo_sign_housing", loc=(+8.55, 0.0, 18.55), rot_deg=(0.0, 0.0, 90.0))

    # --- TIER D: Rooftop Radar Gantry & 32.5m Comms Spire Crown (Z=23.1..32.5m) ---
    _stamp_roof_parapet(la, 4, 3, 23.10)
    # Elevated radar truss frame
    for x in (-4.0, 0.0, 4.0):
        la.stamp("mk_ibeam_column_4m", loc=(x, 0.0, 23.10), scale=(0.85, 0.85, 0.85))
    for x in (-4.0, 0.0, 4.0):
        la.stamp("mk_warren_truss_4m", loc=(x, 0.0, 26.55))
    la.stamp("mk_phased_radar_panel", loc=(-4.6, -0.35, 27.15), rot_deg=(0.0, 0.0, 22.0))
    la.stamp("mk_phased_radar_panel", loc=(+4.6, +0.35, 27.15), rot_deg=(0.0, 0.0, -155.0))
    la.stamp("mk_comms_dish_assembly", loc=(+4.8, -3.2, 23.10), rot_deg=(0.0, 0.0, -32.0))
    la.stamp("mk_comms_dish_assembly", loc=(-4.8, +3.0, 23.10), rot_deg=(0.0, 0.0, 140.0))
    la.stamp("mk_floodlight_bank", loc=(-5.8, -4.6, 23.10), rot_deg=(0.0, 0.0, 18.0))
    la.stamp("mk_floodlight_bank", loc=(+5.8, -4.6, 23.10), rot_deg=(0.0, 0.0, -18.0))
    # Towering central telemetry spire reaching Z = 32.5m!
    la.stamp("mk_gusset_node_cluster", loc=(0.0, 0.0, 26.85))
    la.stamp("mk_sensor_mast_tall", loc=(0.0, 0.0, 27.15), scale=(1.25, 1.25, 1.35))
    return la.stats()


def build_arch_02_cantilevered_pad(
    asm: mk.MicroAssembler,
    palettes: dict[str, dict[str, bpy.types.Material]],
    origin: tuple[float, float, float] = (0.0, 0.0, 0.0),
    yaw_deg: float = 0.0,
    biome: str = "arden",
    pad_label_rot: float = 0.0,
) -> dict[str, Any]:
    """Archetype 02: 28m Starport Landing Apron & Cantilevered Pad Deck (Z_deck = +4.80m, ZERO 'H'!)."""
    la = LocalMicroAssembler(asm, origin, yaw_deg, palettes["industrial"])
    deck_z = 4.80

    # Ground-level concrete foundation footings under truss piers
    la.add_slab("Pad_Foundation", (0.0, 0.0, -0.60), (24.0, 24.0, 1.20), get_slab_material(biome, "concrete"), chamfer=0.22)

    # 1. Heavy structural I-beam piers + collar bands + gusset nodes (Z=0..4.0m)
    for x in (-9.0, -3.0, 3.0, 9.0):
        for y in (-9.0, -3.0, 3.0, 9.0):
            if abs(x) == 3.0 and abs(y) == 3.0:
                continue  # Open center maintenance bay under pad
            la.stamp("mk_ibeam_column_4m", loc=(x, y, 0.0), scale=(1.1, 1.1, 1.05))
            la.stamp("mk_column_collar_band", loc=(x, y, 2.0))
            la.stamp("mk_gusset_node_cluster", loc=(x, y, 4.15))

    # 2. Cantilevered outer diagonal blast braces & hydraulic stabilizer actuators!
    for pos in (-8.0, 0.0, 8.0):
        la.stamp("mk_diag_blast_brace_4m", loc=(pos, -9.4, 0.9), rot_deg=(0.0, 0.0, 180.0))
        la.stamp("mk_diag_blast_brace_4m", loc=(pos, +9.4, 0.9), rot_deg=(0.0, 0.0, 0.0))
        la.stamp("mk_diag_blast_brace_4m", loc=(-9.4, pos, 0.9), rot_deg=(0.0, 0.0, 90.0))
        la.stamp("mk_diag_blast_brace_4m", loc=(+9.4, pos, 0.9), rot_deg=(0.0, 0.0, -90.0))
    for sx in (-1.0, 1.0):
        la.stamp("mk_hydraulic_actuator", loc=(sx * 9.5, -11.2, 2.8), rot_deg=(0.0, -24.0, 90.0))
        la.stamp("mk_hydraulic_actuator", loc=(sx * 11.2, 0.0, 2.8), rot_deg=(0.0, -24.0, 0.0))

    # 3. Full perimeter cantilevered Warren truss ring girder (24m x 24m at Z=4.15m)
    for i in range(6):
        c = -10.0 + i * 4.0
        la.stamp("mk_warren_truss_4m", loc=(c, -12.0, 4.15))
        la.stamp("mk_warren_truss_4m", loc=(c, +12.0, 4.15))
        la.stamp("mk_warren_truss_4m", loc=(-12.0, c, 4.15), rot_deg=(0.0, 0.0, 90.0))
        la.stamp("mk_warren_truss_4m", loc=(+12.0, c, 4.15), rot_deg=(0.0, 0.0, 90.0))
    for sx in (-12.0, 12.0):
        for sy in (-12.0, 12.0):
            la.stamp("mk_gusset_node_cluster", loc=(sx, sy, 4.15))

    # Under-deck fuel pipe manifolds feeding the pad
    for c in (-6.0, -2.0, 2.0, 6.0):
        la.stamp("mk_pipe_bundle_4m", loc=(c, -10.8, 3.10))
    la.stamp("mk_pipe_elbow_manifold", loc=(-8.6, -10.2, 3.10))

    # 4. Crisp 24m x 24m Sci-Fi Landing Pad Deck UV-mapped to `make_scifi_pad_material()` (ZERO 'H'!)
    la.add_slab("Pad_DeckSlab", (0.0, 0.0, deck_z - 0.16), (24.4, 24.4, 0.32), get_slab_material(biome, "pad"), chamfer=0.0, uv_pad=True)

    # 5. Flight-deck `micro_kit` edge curbs, mag-lock anchor pits, taxiway strips, bollards, beacons & floodlights!
    for i in range(6):
        c = -10.0 + i * 4.0
        la.stamp("mk_deck_curb_edge_4m", loc=(c, -12.25, deck_z), rot_deg=(0.0, 0.0, 0.0))
        la.stamp("mk_deck_curb_edge_4m", loc=(c, +12.25, deck_z), rot_deg=(0.0, 0.0, 180.0))
        la.stamp("mk_deck_curb_edge_4m", loc=(+12.25, c, deck_z), rot_deg=(0.0, 0.0, 90.0))
        if abs(c) > 2.5:  # Leave 8m access opening on West side toward mechanic hangar!
            la.stamp("mk_deck_curb_edge_4m", loc=(-12.25, c, deck_z), rot_deg=(0.0, 0.0, -90.0))

    # Flush recessed starship mag-lock tie-down pits + taxiway alignment strips
    la.stamp("mk_maglock_deck_pit", loc=(0.0, 0.0, deck_z + 0.02))
    for sx in (-6.8, 6.8):
        for sy in (-6.8, 6.8):
            la.stamp("mk_maglock_deck_pit", loc=(sx, sy, deck_z + 0.02), scale=0.82)
    for d in (-9.4, 9.4):
        la.stamp("mk_taxiway_guide_strip", loc=(0.0, d, deck_z))
        la.stamp("mk_taxiway_guide_strip", loc=(d, 0.0, deck_z), rot_deg=(0.0, 0.0, 90.0))

    # Corner apron strobe bollards, approach laser emitters, floodlights & illuminated PAD signage!
    for sx in (-11.5, 11.5):
        for sy in (-11.5, 11.5):
            la.stamp("mk_deck_strobe_bollard", loc=(sx, sy, deck_z))
    for x in (-8.0, 8.0):
        la.stamp("mk_laser_beacon_arm", loc=(x, -12.55, deck_z - 0.35), rot_deg=(0.0, 0.0, 0.0))
        la.stamp("mk_laser_beacon_arm", loc=(x, +12.55, deck_z - 0.35), rot_deg=(0.0, 0.0, 180.0))
    for sx, sy, rz in ((-11.2, 11.2, -135.0), (11.2, 11.2, 135.0), (11.2, -11.2, 45.0)):
        la.stamp("mk_ibeam_column_4m", loc=(sx, sy, deck_z), scale=(0.62, 0.62, 0.92))
        la.stamp("mk_floodlight_bank", loc=(sx, sy, deck_z + 3.65), rot_deg=(0.0, 0.0, rz))
    la.stamp("mk_holo_sign_housing", loc=(0.0, -12.65, deck_z - 0.55), rot_deg=(0.0, 0.0, pad_label_rot))
    la.stamp("mk_holo_sign_housing", loc=(12.65, 0.0, deck_z - 0.55), rot_deg=(0.0, 0.0, 90.0 + pad_label_rot))

    # Ground-to-deck pilot access catwalk & stair flight on South-West corner
    la.stamp("mk_catwalk_grate_4m", loc=(-10.0, -13.15, deck_z))
    la.stamp("mk_safety_rail_4m", loc=(-10.0, -13.80, deck_z))
    la.stamp("mk_stair_flight_4m", loc=(-12.6, -13.2, 0.0), rot_deg=(0.0, 0.0, -90.0), scale=(1.0, 1.0, 1.33))
    return la.stats()


def build_arch_03_customs_trade_hall(
    asm: mk.MicroAssembler,
    palettes: dict[str, dict[str, bpy.types.Material]],
    origin: tuple[float, float, float] = (0.0, 0.0, 0.0),
    yaw_deg: float = 0.0,
    biome: str = "arden",
    with_interior: bool = True,
    plinth_depth: float = 1.4,
) -> dict[str, Any]:
    """Archetype 03: 2-Storey Navigable Customs & Trade Exchange Hall (20m x 16m x 8.5m, 100% `micro_kit`!)."""
    ext_pal = palettes["guild"]
    int_pal = palettes["interior_customs"]
    la = LocalMicroAssembler(asm, origin, yaw_deg, ext_pal)

    W, D = 20.0, 16.0  # 5 x 4 bays of 4m
    # Ground floor slab & ceiling/roof backing slabs (watertight — plinth sits cleanly below floor, top of floor at Z=+0.01!)
    la.add_slab("Cust_Plinth", (0.0, 0.0, -plinth_depth * 0.5 - 0.18), (W + 1.4, D + 1.4, plinth_depth), get_slab_material(biome, "concrete"), chamfer=0.14)
    la.add_slab("Cust_Floor", (0.0, 0.0, -0.06), (W - 0.1, D - 0.1, 0.14), get_slab_material(biome, "interior_floor"), chamfer=0.0)
    la.add_slab("Cust_RoofCap", (0.0, 0.0, 7.62), (W + 0.2, D + 0.2, 0.24), get_slab_material(biome, "dark_core"), chamfer=0.04)

    # --- EXTERIOR ENVELOPE (2 storeys, Z=0.0 & Z=3.6m) ---
    for sz in (0.0, 3.6):
        def _cust_wall(side, i, n, _sz=sz):
            if _sz == 0.0:
                if side == "S" and i == 2:
                    return ("mk_int_bulkhead_frame", 0.0, 0.0)
                if side == "N" and i == 2:
                    return ("mk_int_bulkhead_frame", 0.0, 0.0)
                if side == "S" and i in (1, 3):
                    return ("mk_ballistic_window_4m", 0.55, 0.0)
                return "mk_armor_panel_4m"
            else:
                if side in ("S", "N") and i in (1, 2, 3):
                    return ("mk_ballistic_window_4m", 0.55, 0.0)
                if side in ("E", "W") and i in (1, 2):
                    return ("mk_ballistic_window_4m", 0.55, 0.0)
                return "mk_armor_panel_4m"
        _stamp_facade_ring(la, 5, 4, sz, _cust_wall, corner_part="mk_corner_bumper_4m", fin_part="mk_aero_shroud_fin_4m", include_cove=True)

    # Exterior entry canopy, signage, balconies, rooftop parapet & comms gear
    la.stamp("mk_maint_balcony_4m", loc=(0.0, -8.12, 3.60))
    la.stamp("mk_holo_sign_housing", loc=(0.0, -8.52, 3.25), rot_deg=(0.0, 0.0, 180.0))  # SECTOR 07 TRANSIT
    la.stamp("mk_holo_sign_housing", loc=(0.0, -8.52, 6.85), rot_deg=(0.0, 0.0, 0.0))    # HANGAR BAY 01
    la.stamp("mk_conduit_riser_4m", loc=(-8.2, -8.16, 0.0))
    la.stamp("mk_conduit_riser_4m", loc=(-8.2, -8.16, 3.6))
    _stamp_roof_parapet(la, 5, 4, 7.20)
    la.stamp("mk_hvac_louver_bay_4m", loc=(-4.0, 2.0, 7.65))
    la.stamp("mk_comms_dish_assembly", loc=(6.5, 4.5, 7.65), rot_deg=(0.0, 0.0, -24.0))
    la.stamp("mk_phased_radar_panel", loc=(-6.5, 4.5, 7.65), rot_deg=(0.0, 0.0, 20.0))
    la.stamp("mk_floodlight_bank", loc=(0.0, -7.2, 8.35))

    if not with_interior:
        _add_interior_glow_backing(la, "CustLit", W, D, 0.1, 7.1, biome, warm_floors=[0.0, 3.6])
        return la.stats()

    # --- FULL NAVIGABLE 2-STOREY INTERIOR (100% `micro_kit`!) ---
    # 1. Vaulted `mk_arch_rib_knee_4m` structural arches marching down the hall + overhead Warren trusses!
    for y in (-4.0, 0.0, 4.0):
        # West & East wall arched ribs curving inward at both lower & upper vault
        la.stamp("mk_arch_rib_knee_4m", loc=(-9.45, y, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=(1.15, 1.0, 1.72), mat_overrides=int_pal)
        la.stamp("mk_arch_rib_knee_4m", loc=(+9.45, y, 0.0), rot_deg=(0.0, 0.0, 180.0), scale=(1.15, 1.0, 1.72), mat_overrides=int_pal)
        # Spanning overhead Warren trusses linking left & right vaults
        for tx in (-4.0, 0.0, 4.0):
            la.stamp("mk_warren_truss_4m", loc=(tx, y, 6.72), mat_overrides=int_pal)

    # 2. Coffered acoustic-ribbed ceiling cassettes (Z=7.18m) + suspended industrial cage pendant lamps!
    for ix in (-6.0, -2.0, 2.0, 6.0):
        for iy in (-4.0, 0.0, 4.0):
            la.stamp("mk_int_ceiling_cassette", loc=(ix, iy, 7.16), mat_overrides=int_pal)
    for ix in (-5.0, 0.0, 5.0):
        for iy in (-3.2, 2.8):
            la.stamp("mk_pendant_cage_lamp", loc=(ix, iy, 6.20), scale=1.22, mat_overrides=int_pal)

    # 3. Epic-guide `mk_int_seam_rib_pillar` covering EVERY interior wall bay joint (lower & upper)!
    for sz in (0.0, 3.6):
        for x in (-6.0, -2.0, 2.0, 6.0):
            la.stamp("mk_int_seam_rib_pillar", loc=(x, +7.68, sz), rot_deg=(0.0, 0.0, 0.0), mat_overrides=int_pal)
            la.stamp("mk_int_seam_rib_pillar", loc=(x, -7.68, sz), rot_deg=(0.0, 0.0, 180.0), mat_overrides=int_pal)
        for y in (-4.0, 0.0, 4.0):
            la.stamp("mk_int_seam_rib_pillar", loc=(-9.68, y, sz), rot_deg=(0.0, 0.0, 90.0), mat_overrides=int_pal)
            la.stamp("mk_int_seam_rib_pillar", loc=(+9.68, y, sz), rot_deg=(0.0, 0.0, -90.0), mat_overrides=int_pal)

    # 4. Rich interior architectural hardware lining North, East & West walls!
    # North wall (Y=+7.6m, facing -Y into room)
    la.stamp("mk_int_pipe_chase_bay", loc=(-4.0, 7.52, 0.15), rot_deg=(0.0, 0.0, 0.0), mat_overrides=int_pal)
    la.stamp("mk_int_wall_cabinet", loc=(-7.8, 7.46, 0.0), rot_deg=(0.0, 0.0, 0.0), mat_overrides=int_pal)
    la.stamp("mk_int_wall_cabinet", loc=(+4.0, 7.46, 0.0), rot_deg=(0.0, 0.0, 0.0), mat_overrides=int_pal)
    la.stamp("mk_int_access_hatch", loc=(+7.8, 7.64, 0.35), rot_deg=(0.0, 0.0, 0.0), mat_overrides=int_pal)
    la.stamp("mk_holo_sign_housing", loc=(0.0, 7.22, 3.35), rot_deg=(0.0, 0.0, 180.0), mat_overrides=int_pal)
    # East wall (X=+9.5m, facing -X into room)
    la.stamp("mk_int_pipe_chase_bay", loc=(9.48, 2.0, 0.15), rot_deg=(0.0, 0.0, -90.0), mat_overrides=int_pal)
    la.stamp("mk_int_wall_cabinet", loc=(9.44, -2.0, 0.0), rot_deg=(0.0, 0.0, -90.0), mat_overrides=int_pal)
    la.stamp("mk_switchgear_box", loc=(9.46, -5.6, 0.0), rot_deg=(0.0, 0.0, -90.0), mat_overrides=int_pal)
    la.stamp("mk_int_access_hatch", loc=(9.62, 5.8, 0.35), rot_deg=(0.0, 0.0, -90.0), mat_overrides=int_pal)
    # West wall (X=-9.5m, facing +X into room)
    la.stamp("mk_int_wall_cabinet", loc=(-9.44, 2.0, 0.0), rot_deg=(0.0, 0.0, 90.0), mat_overrides=int_pal)
    la.stamp("mk_int_access_hatch", loc=(-9.62, -2.0, 0.35), rot_deg=(0.0, 0.0, 90.0), mat_overrides=int_pal)
    la.stamp("mk_switchgear_box", loc=(-9.46, 5.6, 0.0), rot_deg=(0.0, 0.0, 90.0), mat_overrides=int_pal)
    # Warm indirect wall light coves around lower perimeter
    for x in (-6.0, 0.0, 6.0):
        la.stamp("mk_light_cove_4m", loc=(x, 7.45, 3.45), mat_overrides=int_pal)

    # 5. Walkable 3D steel-grate sub-floor pipe trenches running in a crisp cross-axis!
    for x in (-6.0, -2.0, 2.0, 6.0):
        la.stamp("mk_int_grate_trench_4m", loc=(x, -1.8, 0.02), mat_overrides=int_pal)
        la.stamp("mk_int_grate_trench_4m", loc=(x, +2.6, 0.02), mat_overrides=int_pal)
    for y in (-5.0, 5.0):
        la.stamp("mk_int_grate_trench_4m", loc=(0.0, y, 0.02), rot_deg=(0.0, 0.0, 90.0), mat_overrides=int_pal)

    # 6. Navigable Upper Mezzanine Balcony (Z=3.65m along North & East walls) + Staircase!
    for x in (-6.0, -2.0, 2.0, 6.0):
        la.stamp("mk_catwalk_grate_4m", loc=(x, 6.55, 3.65), mat_overrides=int_pal)
        la.stamp("mk_safety_rail_4m", loc=(x, 5.88, 3.65), mat_overrides=int_pal)
    for y in (-2.0, 2.0):
        la.stamp("mk_catwalk_grate_4m", loc=(8.55, y, 3.65), rot_deg=(0.0, 0.0, 90.0), mat_overrides=int_pal)
        la.stamp("mk_safety_rail_4m", loc=(7.88, y, 3.65), rot_deg=(0.0, 0.0, 90.0), mat_overrides=int_pal)
    # Open-riser aerospace staircase rising from ground floor up to East mezzanine!
    la.stamp("mk_stair_flight_4m", loc=(7.55, -5.85, 0.0), rot_deg=(0.0, 0.0, 0.0), mat_overrides=int_pal)
    # Upper mezzanine customs control desk + chair
    la.stamp("mk_int_tactical_console", loc=(-2.2, 6.75, 3.66), rot_deg=(0.0, 0.0, 0.0), mat_overrides=int_pal)

    # 7. Central Trade Exchange Holographic Manifest Table + 4 Customs Processing Workstations!
    la.stamp("mk_int_holo_pedestal", loc=(-0.6, 0.4, 0.0), mat_overrides=int_pal)
    la.stamp("mk_int_ergo_chair", loc=(-2.05, 0.2, 0.0), rot_deg=(0.0, 0.0, -82.0), mat_overrides=int_pal)
    la.stamp("mk_int_ergo_chair", loc=(-0.55, -1.05, 0.0), rot_deg=(0.0, 0.0, 8.0), mat_overrides=int_pal)

    # Customs inspection desks arranged cleanly facing the camera & holo-table
    la.stamp("mk_int_tactical_console", loc=(3.2, 3.8, 0.0), rot_deg=(0.0, 0.0, -28.0), mat_overrides=int_pal)
    la.stamp("mk_int_ergo_chair", loc=(3.7, 2.85, 0.0), rot_deg=(0.0, 0.0, -20.0), mat_overrides=int_pal)

    la.stamp("mk_int_tactical_console", loc=(-4.4, 4.2, 0.0), rot_deg=(0.0, 0.0, 22.0), mat_overrides=int_pal)
    la.stamp("mk_int_ergo_chair", loc=(-4.8, 3.25, 0.0), rot_deg=(0.0, 0.0, 28.0), mat_overrides=int_pal)

    la.stamp("mk_int_tactical_console", loc=(4.2, -2.8, 0.0), rot_deg=(0.0, 0.0, -68.0), mat_overrides=int_pal)
    la.stamp("mk_int_ergo_chair", loc=(5.15, -3.15, 0.0), rot_deg=(0.0, 0.0, -60.0), mat_overrides=int_pal)

    return la.stats()


def build_arch_04_mechanic_hangar(
    asm: mk.MicroAssembler,
    palettes: dict[str, dict[str, bpy.types.Material]],
    origin: tuple[float, float, float] = (0.0, 0.0, 0.0),
    yaw_deg: float = 0.0,
    biome: str = "arden",
    with_interior: bool = True,
    plinth_depth: float = 4.8,
) -> dict[str, Any]:
    """Archetype 04: 16m-Span Navigable Starport Mechanic & Refueling Hangar Bay (20m deep x 16m wide x 9.2m tall).

    Note: Wide 12m open blast-door mouth faces `+X` (East) so when placed beside `PAD 01`
    at `yaw_deg=0`, the open hangar frames the parked sculpted Wyvern V4.5 directly outside!
    """
    ext_pal = palettes["industrial"]
    int_pal = palettes["interior_hangar"]
    la = LocalMicroAssembler(asm, origin, yaw_deg, ext_pal)

    # Local X = depth (-10..+10m, open mouth at +10m!), Local Y = span (-8..+8m = 16m clear!)
    L, W = 20.0, 16.0
    # Plinth sits cleanly below floor slab (top at Z=-0.20) so ZERO coplanar z-fighting occurs with Hng_Floor (top at Z=0.0)!
    la.add_slab("Hng_Plinth", (0.0, 0.0, -plinth_depth * 0.5 - 0.20), (L + 1.6, W + 1.6, plinth_depth), get_slab_material(biome, "concrete"), chamfer=0.16)
    la.add_slab("Hng_Floor", (0.0, 0.0, -0.09), (L + 0.4, W + 0.4, 0.18), get_slab_material(biome, "hangar_floor"), chamfer=0.0)
    la.add_slab("Hng_RoofDeck", (0.0, 0.0, 8.76), (L + 0.6, W + 0.6, 0.30), get_slab_material(biome, "dark_core"), chamfer=0.06)

    # 1. Heavy 2-tier I-beam portal columns + collar bands + gusset nodes along North & South walls
    for x in (-10.0, -6.0, -2.0, 2.0, 6.0, 10.0):
        for y in (-8.0, +8.0):
            la.stamp("mk_ibeam_column_4m", loc=(x, y, 0.0), scale=(1.08, 1.08, 1.0))
            la.stamp("mk_ibeam_column_4m", loc=(x, y, 4.0), scale=(1.08, 1.08, 1.0))
            la.stamp("mk_column_collar_band", loc=(x, y, 4.0))
            la.stamp("mk_gusset_node_cluster", loc=(x, y, 8.0))
        # Wide 16m spanning Warren roof trusses across Y = -6, -2, +2, +6 at Z = 8.0m!
        for y in (-6.0, -2.0, 2.0, 6.0):
            la.stamp("mk_warren_truss_4m", loc=(x, y, 8.0), rot_deg=(0.0, 0.0, 90.0), mat_overrides=int_pal)

    # Longitudinal overhead bridge-crane runway trusses at Y = ±5.2m!
    for y in (-5.2, 5.2):
        for x in (-8.0, -4.0, 0.0, 4.0, 8.0):
            la.stamp("mk_warren_truss_4m", loc=(x, y, 7.15), mat_overrides=int_pal)

    # 2. Exterior & Interior Cladding Walls (South Y=-8, North Y=+8, West Rear X=-10; East X=+10 OPEN MOUTH!)
    for sz in (0.0, 3.6):
        # South & North side walls (5 bays of 4m)
        for i in range(5):
            x = -8.0 + i * 4.0
            part_s = "mk_ribbed_bulkhead_4m" if (i % 2 == 0) else "mk_armor_panel_4m"
            part_n = "mk_armor_panel_4m" if (i % 2 == 0) else "mk_ribbed_bulkhead_4m"
            la.stamp(part_s, loc=(x, -8.12, sz), rot_deg=(0.0, 0.0, 0.0))
            la.stamp(part_n, loc=(x, +8.12, sz), rot_deg=(0.0, 0.0, 180.0))
            if sz == 3.6 and i in (1, 3):
                la.stamp("mk_hvac_louver_bay_4m", loc=(x, -8.28, sz + 0.55), rot_deg=(0.0, 0.0, 0.0))
                la.stamp("mk_hvac_louver_bay_4m", loc=(x, +8.28, sz + 0.55), rot_deg=(0.0, 0.0, 180.0))
        # West rear wall (4 bays of 4m)
        for i in range(4):
            y = -6.0 + i * 4.0
            if sz == 0.0 and i == 1:
                la.stamp("mk_int_bulkhead_frame", loc=(-10.05, y, 0.0), rot_deg=(0.0, 0.0, -90.0), mat_overrides=int_pal)
            else:
                la.stamp("mk_ribbed_bulkhead_4m", loc=(-10.12, y, sz), rot_deg=(0.0, 0.0, -90.0))
        # East hangar mouth (+X = +10.0m): flanking armored door pockets + retracted upper blast shutters!
        if sz == 0.0:
            la.stamp("mk_armor_panel_4m", loc=(+10.05, -6.4, 0.0), rot_deg=(0.0, 0.0, 90.0), scale=(0.82, 1.0, 1.0))
            la.stamp("mk_armor_panel_4m", loc=(+10.05, +6.4, 0.0), rot_deg=(0.0, 0.0, 90.0), scale=(0.82, 1.0, 1.0))
            la.stamp("mk_corner_bumper_4m", loc=(+10.05, -4.65, 0.0))
            la.stamp("mk_corner_bumper_4m", loc=(+10.05, +4.65, 0.0))
        else:
            # Raised armored blast shutter lintel header across top of the 9.3m-wide open hangar portal (sealed cleanly to roof!)
            for y in (-6.0, -2.0, 2.0, 6.0):
                la.stamp("mk_blast_shutter_4m", loc=(+10.08, y, 5.15), rot_deg=(0.0, 0.0, 90.0), scale=(1.0, 1.0, 1.05))
                la.stamp("mk_armor_panel_4m", loc=(+10.06, y, 5.10), rot_deg=(0.0, 0.0, 90.0), scale=(1.0, 1.0, 1.02))
    # Exterior signage & rooftop crown
    la.stamp("mk_holo_sign_housing", loc=(+10.55, 0.0, 6.20), rot_deg=(0.0, 0.0, 90.0))
    la.stamp("mk_holo_sign_housing", loc=(0.0, -8.55, 6.80), rot_deg=(0.0, 0.0, 0.0))
    _stamp_roof_parapet(la, 5, 4, 8.90)
    la.stamp("mk_turbine_exhaust_unit", loc=(-6.0, -8.35, 5.4))
    la.stamp("mk_turbine_exhaust_unit", loc=(+4.0, -8.35, 5.4))
    la.stamp("mk_floodlight_bank", loc=(+9.6, -5.8, 9.6), rot_deg=(0.0, 0.0, 90.0))
    la.stamp("mk_floodlight_bank", loc=(+9.6, +5.8, 9.6), rot_deg=(0.0, 0.0, 90.0))

    if not with_interior:
        return la.stats()

    # --- DENSE NAVIGABLE MECHANIC & REFUELING INTERIOR (100% `micro_kit`!) ---
    # 1. Overhead bridge-crane trolley hoists + heavy suspended industrial cage lamps!
    la.stamp("mk_gantry_trolley_hoist", loc=(+1.5, -1.2, 6.85), rot_deg=(0.0, 0.0, 90.0), scale=1.18, mat_overrides=int_pal)
    la.stamp("mk_gantry_trolley_hoist", loc=(-5.2, +2.0, 6.85), rot_deg=(0.0, 0.0, 90.0), scale=1.12, mat_overrides=int_pal)
    for x in (-6.0, 0.0, 6.0):
        for y in (-3.2, +3.2):
            la.stamp("mk_pendant_cage_lamp", loc=(x, y, 7.15), scale=1.30, mat_overrides=int_pal)

    # 2. Heavy curved structural arch knees lining interior walls
    for x in (-6.0, 0.0, 6.0):
        la.stamp("mk_arch_rib_knee_4m", loc=(x, -7.6, 0.0), rot_deg=(0.0, 0.0, 90.0), scale=(1.1, 1.0, 1.80), mat_overrides=int_pal)
        la.stamp("mk_arch_rib_knee_4m", loc=(x, +7.6, 0.0), rot_deg=(0.0, 0.0, -90.0), scale=(1.1, 1.0, 1.80), mat_overrides=int_pal)

    # 3. Cryogenic Starfighter Refueling Sphere Banks, Pipe Manifolds & Hydraulic Repair Booms!
    for x in (-5.6, -1.6, 2.4):
        la.stamp("mk_cryo_sphere_cluster", loc=(x, +6.15, 0.0), rot_deg=(0.0, 0.0, 0.0), mat_overrides=int_pal)
    for x in (-6.0, -2.0, 2.0, 6.0):
        la.stamp("mk_pipe_bundle_4m", loc=(x, +7.35, 3.35), rot_deg=(0.0, 0.0, 0.0), mat_overrides=int_pal)
        la.stamp("mk_pipe_bundle_4m", loc=(x, -7.35, 3.35), rot_deg=(0.0, 0.0, 180.0), mat_overrides=int_pal)
    la.stamp("mk_pipe_elbow_manifold", loc=(+8.2, +6.75, 3.35), rot_deg=(0.0, 0.0, 90.0), mat_overrides=int_pal)
    la.stamp("mk_pipe_elbow_manifold", loc=(-8.2, +6.75, 3.35), rot_deg=(0.0, 0.0, 0.0), mat_overrides=int_pal)
    # Heavy hydraulic blast-door actuators & refueling gantry arms anchored cleanly to flanking piers
    la.stamp("mk_hydraulic_actuator", loc=(+7.8, +6.35, 2.25), rot_deg=(0.0, -18.0, -14.0), scale=1.08, mat_overrides=int_pal)
    la.stamp("mk_hydraulic_actuator", loc=(+7.8, -6.35, 2.25), rot_deg=(0.0, -18.0, +14.0), scale=1.08, mat_overrides=int_pal)
    la.stamp("mk_hydraulic_actuator", loc=(-1.2, -6.2, 0.48), rot_deg=(0.0, 0.0, 8.0), mat_overrides=int_pal)

    # 4. Mechanic workstations, switchgear, radiators, tool lockers & pipe chases along South/West walls!
    la.stamp("mk_radiator_fin_bank", loc=(-5.8, -6.95, 0.0), rot_deg=(0.0, 0.0, 180.0), mat_overrides=int_pal)
    la.stamp("mk_switchgear_box", loc=(-2.6, -7.45, 0.0), rot_deg=(0.0, 0.0, 180.0), mat_overrides=int_pal)
    la.stamp("mk_switchgear_box", loc=(-0.9, -7.45, 0.0), rot_deg=(0.0, 0.0, 180.0), mat_overrides=int_pal)
    la.stamp("mk_int_wall_cabinet", loc=(+1.6, -7.42, 0.0), rot_deg=(0.0, 0.0, 180.0), mat_overrides=int_pal)
    la.stamp("mk_int_pipe_chase_bay", loc=(+4.4, -7.45, 0.15), rot_deg=(0.0, 0.0, 180.0), mat_overrides=int_pal)
    la.stamp("mk_int_tactical_console", loc=(-3.6, -5.4, 0.0), rot_deg=(0.0, 0.0, 148.0), mat_overrides=int_pal)
    la.stamp("mk_int_ergo_chair", loc=(-3.0, -4.4, 0.0), rot_deg=(0.0, 0.0, 154.0), mat_overrides=int_pal)
    la.stamp("mk_holo_sign_housing", loc=(+8.8, +5.8, 3.85), rot_deg=(0.0, 0.0, -90.0), mat_overrides=int_pal)

    # 5. Walkable elevated mechanic inspection catwalk (Z=4.25m) + stair flight + sub-floor fuel grate trenches!
    for x in (-6.0, -2.0, 2.0, 6.0):
        la.stamp("mk_catwalk_grate_4m", loc=(x, +6.55, 4.25), mat_overrides=int_pal)
        la.stamp("mk_safety_rail_4m", loc=(x, +5.88, 4.25), mat_overrides=int_pal)
    la.stamp("mk_stair_flight_4m", loc=(-8.4, +2.6, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.18), mat_overrides=int_pal)

    for x in (-6.0, -2.0, 2.0, 6.0):
        la.stamp("mk_int_grate_trench_4m", loc=(x, -2.6, 0.02), mat_overrides=int_pal)
        la.stamp("mk_int_grate_trench_4m", loc=(x, +2.6, 0.02), mat_overrides=int_pal)
    la.stamp("mk_maglock_deck_pit", loc=(+1.5, 0.0, 0.02), mat_overrides=int_pal)
    la.stamp("mk_taxiway_guide_strip", loc=(+6.8, 0.0, 0.0), mat_overrides=int_pal)
    la.stamp("mk_deck_strobe_bollard", loc=(+9.2, -4.1, 0.0), mat_overrides=int_pal)
    la.stamp("mk_deck_strobe_bollard", loc=(+9.2, +4.1, 0.0), mat_overrides=int_pal)
    return la.stats()


def build_arch_05_guild_exchange_tower(
    asm: mk.MicroAssembler,
    palettes: dict[str, dict[str, bpy.types.Material]],
    origin: tuple[float, float, float] = (0.0, 0.0, 0.0),
    yaw_deg: float = 0.0,
    biome: str = "arden",
    plinth_depth: float = 1.6,
) -> dict[str, Any]:
    """Archetype 05: 3-Storey Frontier Merchants' Guild Hall (16m x 12m x 12.2m — stepped civic silhouette)."""
    la = LocalMicroAssembler(asm, origin, yaw_deg, palettes["guild"])
    la.add_slab("Guild_Plinth", (0.0, 0.0, -plinth_depth * 0.5), (17.2, 13.2, plinth_depth), get_slab_material(biome, "concrete"), chamfer=0.14)
    _add_interior_glow_backing(la, "GuildCore", 16.0, 12.0, 0.05, 7.2, biome, warm_floors=[0.0, 3.6])
    _add_interior_glow_backing(la, "GuildTop", 12.0, 8.0, 7.2, 10.8, biome, cyan_floors=[7.2])

    # Lower 2 storeys: 16m x 12m (4 x 3 bays)
    for sz in (0.0, 3.6):
        def _g_wall(side, i, n, _sz=sz):
            if _sz == 0.0:
                if side == "S" and i in (1, 2):
                    return ("mk_int_bulkhead_frame", 0.0, 0.0) if i == 1 else ("mk_blast_shutter_4m", 0.0, 0.0)
                return "mk_armor_panel_4m"
            else:
                if side in ("S", "E", "W") and i in (1, 2):
                    return ("mk_ballistic_window_4m", 0.55, 0.0)
                if side == "N" and i == 1:
                    return ("mk_hvac_louver_bay_4m", 0.60, 0.05)
                return "mk_armor_panel_4m"
        _stamp_facade_ring(la, 4, 3, sz, _g_wall, corner_part="mk_corner_bumper_4m", fin_part="mk_aero_shroud_fin_4m", include_cove=True)

    # Set-back 3rd storey penthouse: 12m x 8m (3 x 2 bays at Z=7.2..10.8m)
    def _g_top(side, i, n):
        if side == "S" and i == 1:
            return ("mk_ballistic_window_4m", 0.55, 0.0)
        return "mk_armor_panel_4m"
    _stamp_facade_ring(la, 3, 2, 7.2, _g_top, corner_part="mk_corner_bumper_4m", fin_part="mk_aero_shroud_fin_4m", include_cove=True)
    _stamp_roof_parapet(la, 4, 3, 7.20)
    _stamp_roof_parapet(la, 3, 2, 10.80)

    # Frontier mercantile hardware: cantilevered balconies, illuminated signage, thermal tiles, rooftop comms!
    la.stamp("mk_maint_balcony_4m", loc=(-2.0, -6.12, 3.60))
    la.stamp("mk_maint_balcony_4m", loc=(+2.0, -6.12, 3.60))
    la.stamp("mk_holo_sign_housing", loc=(+2.0, -6.55, 3.15), rot_deg=(0.0, 0.0, 180.0))
    la.stamp("mk_holo_sign_housing", loc=(-2.0, -6.55, 6.85), rot_deg=(0.0, 0.0, 0.0))
    la.stamp("mk_thermal_tile_array", loc=(-6.0, -6.18, 5.40))
    la.stamp("mk_thermal_tile_array", loc=(+6.0, -6.18, 5.40))
    for sz in (0.0, 3.6):
        la.stamp("mk_conduit_riser_4m", loc=(+7.1, -6.18, sz))
    la.stamp("mk_comms_dish_assembly", loc=(+3.6, 0.6, 10.85), rot_deg=(0.0, 0.0, -25.0))
    la.stamp("mk_sensor_mast_tall", loc=(-3.6, 0.6, 10.85))
    la.stamp("mk_floodlight_bank", loc=(0.0, -3.5, 11.4))
    return la.stats()


def build_arch_06_outfitter_shophouse(
    asm: mk.MicroAssembler,
    palettes: dict[str, dict[str, bpy.types.Material]],
    origin: tuple[float, float, float] = (0.0, 0.0, 0.0),
    yaw_deg: float = 0.0,
    biome: str = "arden",
    plinth_depth: float = 1.6,
) -> dict[str, Any]:
    """Archetype 06: 2-Storey Frontier Outfitter & Cantina Shophouse (12m x 8m x 8.4m — lively storefront!)."""
    la = LocalMicroAssembler(asm, origin, yaw_deg, palettes["commercial"])
    la.add_slab("Shop_Plinth", (0.0, 0.0, -plinth_depth * 0.5), (13.2, 9.2, plinth_depth), get_slab_material(biome, "concrete"), chamfer=0.12)
    _add_interior_glow_backing(la, "ShopCore", 12.0, 8.0, 0.05, 7.2, biome, warm_floors=[0.0, 3.6])

    for sz in (0.0, 3.6):
        def _s_wall(side, i, n, _sz=sz):
            if _sz == 0.0:
                if side == "S" and i == 1:
                    return ("mk_int_bulkhead_frame", 0.0, 0.0)
                if side == "S" and i == 0:
                    return ("mk_ballistic_window_4m", 0.55, 0.0)
                return "mk_ribbed_bulkhead_4m"
            else:
                if side == "S" and i in (0, 2):
                    return ("mk_ballistic_window_4m", 0.55, 0.0)
                if side == "S" and i == 1:
                    return ("mk_hvac_louver_bay_4m", 0.60, 0.05)
                if side in ("E", "W") and i == 0:
                    return ("mk_ballistic_window_4m", 0.55, 0.0)
                return "mk_armor_panel_4m"
        _stamp_facade_ring(la, 3, 2, sz, _s_wall, corner_part="mk_corner_bumper_4m", include_cove=True)

    # Projecting storefront canopy, hanging cage lamps, signage & rooftop AC/radiator!
    la.stamp("mk_catwalk_grate_4m", loc=(0.0, -4.72, 3.55))
    la.stamp("mk_catwalk_grate_4m", loc=(-4.0, -4.72, 3.55))
    la.stamp("mk_safety_rail_4m", loc=(0.0, -5.38, 3.55))
    la.stamp("mk_safety_rail_4m", loc=(-4.0, -5.38, 3.55))
    la.stamp("mk_pendant_cage_lamp", loc=(-2.0, -4.95, 3.40))
    la.stamp("mk_pendant_cage_lamp", loc=(+2.0, -4.95, 3.40))
    la.stamp("mk_holo_sign_housing", loc=(+4.0, -4.58, 3.30), rot_deg=(0.0, 0.0, 180.0))
    la.stamp("mk_holo_sign_housing", loc=(-4.4, -4.85, 5.20), rot_deg=(0.0, 0.0, 90.0))  # Projecting blade sign!
    la.stamp("mk_switchgear_box", loc=(+4.8, -4.28, 0.0))
    la.stamp("mk_pipe_bundle_4m", loc=(0.0, -4.28, 6.85))
    la.stamp("mk_conduit_riser_4m", loc=(+5.2, -4.18, 0.0))
    la.stamp("mk_conduit_riser_4m", loc=(+5.2, -4.18, 3.6))
    _stamp_roof_parapet(la, 3, 2, 7.20)
    la.stamp("mk_radiator_fin_bank", loc=(-2.2, 0.4, 7.25))
    la.stamp("mk_turbine_exhaust_unit", loc=(+3.0, 0.0, 8.35), rot_deg=(90.0, 0.0, 0.0))
    return la.stats()


def build_arch_07_frontier_med_clinic(
    asm: mk.MicroAssembler,
    palettes: dict[str, dict[str, bpy.types.Material]],
    origin: tuple[float, float, float] = (0.0, 0.0, 0.0),
    yaw_deg: float = 0.0,
    biome: str = "arden",
    plinth_depth: float = 1.6,
) -> dict[str, Any]:
    """Archetype 07: 2-Storey Starport Med-Clinic & Bio-Station (12m x 12m x 8.6m — crisp pale hull + O2 cryo bay)."""
    la = LocalMicroAssembler(asm, origin, yaw_deg, palettes["clinic"])
    la.add_slab("Clinic_Plinth", (0.0, 0.0, -plinth_depth * 0.5), (13.6, 13.6, plinth_depth), get_slab_material(biome, "concrete"), chamfer=0.14)
    _add_interior_glow_backing(la, "ClinicCore", 12.0, 12.0, 0.05, 7.2, biome, cyan_floors=[0.0, 3.6])

    for sz in (0.0, 3.6):
        def _c_wall(side, i, n, _sz=sz):
            if _sz == 0.0 and side == "S" and i == 1:
                return ("mk_int_bulkhead_frame", 0.0, 0.0)
            if _sz == 3.6 and i == 1:
                return ("mk_ballistic_window_4m", 0.55, 0.0)
            return "mk_armor_panel_4m"
        _stamp_facade_ring(la, 3, 3, sz, _c_wall, corner_part="mk_corner_bumper_4m", fin_part="mk_aero_shroud_fin_4m", include_cove=True)

    # Medical oxygen cryo-tanks & air-scrubbing turbine bay on side plinth
    la.stamp("mk_cryo_sphere_cluster", loc=(+7.1, 0.0, 0.0), rot_deg=(0.0, 0.0, 90.0))
    la.stamp("mk_pipe_bundle_4m", loc=(+6.25, 0.0, 3.35), rot_deg=(0.0, 0.0, 90.0))
    la.stamp("mk_turbine_exhaust_unit", loc=(-6.28, 0.0, 5.2), rot_deg=(0.0, 0.0, -90.0))
    la.stamp("mk_maint_balcony_4m", loc=(0.0, -6.12, 3.60))
    la.stamp("mk_holo_sign_housing", loc=(0.0, -6.55, 6.85), rot_deg=(0.0, 0.0, 180.0))
    _stamp_roof_parapet(la, 3, 3, 7.20)
    la.stamp("mk_sensor_mast_tall", loc=(+3.2, +3.2, 7.25))
    la.stamp("mk_floodlight_bank", loc=(0.0, -5.2, 8.2))
    return la.stats()


def build_arch_08_stacked_hab_block(
    asm: mk.MicroAssembler,
    palettes: dict[str, dict[str, bpy.types.Material]],
    origin: tuple[float, float, float] = (0.0, 0.0, 0.0),
    yaw_deg: float = 0.0,
    biome: str = "arden",
    plinth_depth: float = 1.6,
) -> dict[str, Any]:
    """Archetype 08: 3-Storey Modular Crew Hab-Block & Bunkhouse (12m x 8m x 12.0m — exterior stair & catwalks!)."""
    la = LocalMicroAssembler(asm, origin, yaw_deg, palettes["civic"])
    la.add_slab("Hab_Plinth", (0.0, 0.0, -plinth_depth * 0.5), (13.4, 9.6, plinth_depth), get_slab_material(biome, "concrete"), chamfer=0.12)
    _add_interior_glow_backing(la, "HabCore", 12.0, 8.0, 0.05, 10.8, biome, warm_floors=[0.0, 3.6, 7.2])

    for sz in (0.0, 3.6, 7.2):
        def _h_wall(side, i, n, _sz=sz):
            if side == "S":
                if _sz == 0.0 and i == 0:
                    return ("mk_int_bulkhead_frame", 0.0, 0.0)
                if (i == 1) or (_sz > 0 and i == 2):
                    return ("mk_ballistic_window_4m", 0.55, 0.0)
                return "mk_armor_panel_4m"
            if side == "N" and i == 1:
                return ("mk_hvac_louver_bay_4m", 0.60, 0.05)
            return "mk_ribbed_bulkhead_4m" if (_sz == 0.0) else "mk_armor_panel_4m"
        _stamp_facade_ring(la, 3, 2, sz, _h_wall, corner_part="mk_corner_bumper_4m", include_cove=True)

    # Open-air frontier hab catwalk balconies + exterior steel stairs + conduit spines!
    for sz in (3.60, 7.20):
        for x in (-4.0, 0.0, 4.0):
            la.stamp("mk_catwalk_grate_4m", loc=(x, -4.72, sz))
            la.stamp("mk_safety_rail_4m", loc=(x, -5.38, sz))
    la.stamp("mk_stair_flight_4m", loc=(-6.85, -4.2, 0.0), rot_deg=(0.0, 0.0, 0.0))
    la.stamp("mk_stair_flight_4m", loc=(-6.85, -0.4, 3.6), rot_deg=(0.0, 0.0, 180.0))
    for sz in (0.0, 3.6, 7.2):
        la.stamp("mk_conduit_riser_4m", loc=(+5.2, -4.18, sz))
    la.stamp("mk_holo_sign_housing", loc=(+2.0, -5.58, 7.05), rot_deg=(0.0, 0.0, 0.0))
    _stamp_roof_parapet(la, 3, 2, 10.80)
    la.stamp("mk_radiator_fin_bank", loc=(0.0, 0.0, 10.85))
    la.stamp("mk_comms_dish_assembly", loc=(+3.8, 1.4, 10.85), rot_deg=(0.0, 0.0, -35.0))
    return la.stats()


def build_arch_09_fuel_cryo_depot(
    asm: mk.MicroAssembler,
    palettes: dict[str, dict[str, bpy.types.Material]],
    origin: tuple[float, float, float] = (0.0, 0.0, 0.0),
    yaw_deg: float = 0.0,
    biome: str = "arden",
    plinth_depth: float = 1.6,
) -> dict[str, Any]:
    """Archetype 09: Starport Fuel & Cryo-Refining Manifold Tower (16m x 8m x 9.6m — heavy industrial icon!)."""
    la = LocalMicroAssembler(asm, origin, yaw_deg, palettes["industrial"])
    la.add_slab("Cryo_Plinth", (0.0, 0.0, -plinth_depth * 0.5), (17.2, 9.6, plinth_depth), get_slab_material(biome, "concrete"), chamfer=0.14)

    # 2-tier open structural steel frame
    for x in (-6.0, -2.0, 2.0, 6.0):
        for y in (-2.4, +2.4):
            la.stamp("mk_ibeam_column_4m", loc=(x, y, 0.0))
            la.stamp("mk_ibeam_column_4m", loc=(x, y, 4.0))
            la.stamp("mk_gusset_node_cluster", loc=(x, y, 4.0))
            la.stamp("mk_gusset_node_cluster", loc=(x, y, 8.0))
    for z in (4.0, 8.0):
        for x in (-6.0, -2.0, 2.0, 6.0):
            la.stamp("mk_warren_truss_4m", loc=(x, -2.4, z))
            la.stamp("mk_warren_truss_4m", loc=(x, +2.4, z))
    # Rear blast wall + exhaust turbines
    for x in (-4.0, 0.0, 4.0):
        la.stamp("mk_ribbed_bulkhead_4m", loc=(x, +2.65, 0.0))
        la.stamp("mk_ribbed_bulkhead_4m", loc=(x, +2.65, 3.6))
    la.stamp("mk_turbine_exhaust_unit", loc=(-4.0, +2.35, 5.65))
    la.stamp("mk_turbine_exhaust_unit", loc=(+4.0, +2.35, 5.65))

    # 4 pressurized cryo-fuel sphere clusters (2 ground + 2 mid-deck) + radiator coolers + switchgear!
    la.stamp("mk_cryo_sphere_cluster", loc=(-4.0, -0.2, 0.0))
    la.stamp("mk_cryo_sphere_cluster", loc=(0.0, -0.2, 0.0))
    la.stamp("mk_cryo_sphere_cluster", loc=(+4.0, -0.2, 0.0))
    la.stamp("mk_radiator_fin_bank", loc=(-4.0, -0.2, 4.60))
    la.stamp("mk_radiator_fin_bank", loc=(0.0, -0.2, 4.60))
    la.stamp("mk_switchgear_box", loc=(+4.2, +2.18, 0.0))
    la.stamp("mk_switchgear_box", loc=(+5.8, +2.18, 0.0))

    # Elevated inspection catwalk, open-riser stair, pipe bundles, crane hoist & lighting!
    for x in (-6.0, -2.0, 2.0, 6.0):
        la.stamp("mk_catwalk_grate_4m", loc=(x, -3.35, 4.05))
        if x < 4.0:
            la.stamp("mk_safety_rail_4m", loc=(x, -4.02, 4.05))
    la.stamp("mk_stair_flight_4m", loc=(5.0, -6.95, 0.0))
    for x in (-4.0, 0.0, 4.0):
        la.stamp("mk_pipe_bundle_4m", loc=(x, -2.55, 2.85))
    la.stamp("mk_pipe_elbow_manifold", loc=(-6.55, -1.85, 2.85))
    la.stamp("mk_pipe_elbow_manifold", loc=(+6.55, -1.85, 2.85), rot_deg=(0.0, 0.0, 90.0))
    la.stamp("mk_gantry_trolley_hoist", loc=(+4.0, -0.35, 7.55))
    la.stamp("mk_pendant_cage_lamp", loc=(-4.0, -3.2, 7.45))
    la.stamp("mk_pendant_cage_lamp", loc=(0.0, -3.2, 7.45))
    la.stamp("mk_floodlight_bank", loc=(-6.0, -2.4, 8.60))
    la.stamp("mk_sensor_mast_tall", loc=(+6.0, +2.4, 8.60))
    la.stamp("mk_holo_sign_housing", loc=(-2.0, -2.95, 7.90))
    return la.stats()


def build_arch_10_cargo_warehouse(
    asm: mk.MicroAssembler,
    palettes: dict[str, dict[str, bpy.types.Material]],
    origin: tuple[float, float, float] = (0.0, 0.0, 0.0),
    yaw_deg: float = 0.0,
    biome: str = "arden",
    plinth_depth: float = 1.6,
) -> dict[str, Any]:
    """Archetype 10: Heavy Freight & Customs Bonded Warehouse (16m x 12m x 5.8m — squat armored cargo bay!)."""
    la = LocalMicroAssembler(asm, origin, yaw_deg, palettes["industrial"])
    la.add_slab("Wh_Plinth", (0.0, 0.0, -plinth_depth * 0.5), (17.4, 13.4, plinth_depth), get_slab_material(biome, "concrete"), chamfer=0.14)
    _add_interior_glow_backing(la, "WhCore", 16.0, 12.0, 0.05, 4.4, biome, warm_floors=[0.0])

    def _w_wall(side, i, n):
        if side == "S" and i in (1, 2):
            return ("mk_blast_shutter_4m", 0.0, 0.0)
        if side in ("E", "W") and i == 1:
            return ("mk_hvac_louver_bay_4m", 0.70, 0.05)
        return "mk_ribbed_bulkhead_4m"
    _stamp_facade_ring(la, 4, 3, 0.0, _w_wall, corner_part="mk_corner_bumper_4m")
    # Heavy overhanging freight loading canopy with Warren truss & bridge hoist!
    for x in (-6.0, -2.0, 2.0, 6.0):
        la.stamp("mk_warren_truss_4m", loc=(x, -7.25, 4.15))
    for x in (-6.0, 6.0):
        la.stamp("mk_diag_blast_brace_4m", loc=(x, -5.6, 1.05), rot_deg=(0.0, 0.0, 180.0))
    la.stamp("mk_gantry_trolley_hoist", loc=(0.0, -7.25, 3.65))
    la.stamp("mk_pendant_cage_lamp", loc=(-3.5, -7.25, 3.65))
    la.stamp("mk_pendant_cage_lamp", loc=(+3.5, -7.25, 3.65))
    la.stamp("mk_holo_sign_housing", loc=(0.0, -7.75, 4.45), rot_deg=(0.0, 0.0, 0.0))
    la.stamp("mk_thermal_tile_array", loc=(-6.0, -6.22, 2.0))
    la.stamp("mk_thermal_tile_array", loc=(+6.0, -6.22, 2.0))
    la.stamp("mk_switchgear_box", loc=(+7.8, -6.25, 0.0))
    _stamp_roof_parapet(la, 4, 3, 3.85)
    la.stamp("mk_radiator_fin_bank", loc=(-3.5, 0.0, 4.05))
    la.stamp("mk_radiator_fin_bank", loc=(+3.5, 0.0, 4.05))
    return la.stats()


def build_arch_11_power_comms_relay(
    asm: mk.MicroAssembler,
    palettes: dict[str, dict[str, bpy.types.Material]],
    origin: tuple[float, float, float] = (0.0, 0.0, 0.0),
    yaw_deg: float = 0.0,
    biome: str = "arden",
    plinth_depth: float = 1.8,
) -> dict[str, Any]:
    """Archetype 11: Town Fusion Substation & Subspace Relay Tower (12m x 8m x 14.8m — secondary skyline beacon!)."""
    la = LocalMicroAssembler(asm, origin, yaw_deg, palettes["civic"])
    la.add_slab("Pwr_Plinth", (0.0, 0.0, -plinth_depth * 0.5), (13.4, 9.4, plinth_depth), get_slab_material(biome, "concrete"), chamfer=0.14)
    _add_interior_glow_backing(la, "PwrCore", 12.0, 8.0, 0.05, 7.2, biome, cyan_floors=[3.6])

    for sz in (0.0, 3.6):
        def _p_wall(side, i, n, _sz=sz):
            if _sz == 0.0 and side == "S" and i == 1:
                return ("mk_hvac_louver_bay_4m", 0.60, 0.05)
            return "mk_ribbed_bulkhead_4m" if (_sz == 0.0) else "mk_armor_panel_4m"
        _stamp_facade_ring(la, 3, 2, sz, _p_wall, corner_part="mk_corner_bumper_4m", fin_part="mk_aero_shroud_fin_4m")

    # Massive thermal rejection walls + dual turbine intakes + switchgear + elevated relay truss tower!
    la.stamp("mk_radiator_fin_bank", loc=(-3.6, -4.35, 0.4))
    la.stamp("mk_radiator_fin_bank", loc=(+3.6, -4.35, 0.4))
    la.stamp("mk_turbine_exhaust_unit", loc=(-3.2, -4.25, 5.4))
    la.stamp("mk_turbine_exhaust_unit", loc=(+3.2, -4.25, 5.4))
    la.stamp("mk_switchgear_box", loc=(-6.28, 0.0, 0.0), rot_deg=(0.0, 0.0, -90.0))
    _stamp_roof_parapet(la, 3, 2, 7.20)
    # Upper truss antenna scaffold (Z=7.2..11.2m) + dual dishes + 15m spire!
    for x in (-4.0, 4.0):
        for y in (-2.0, 2.0):
            la.stamp("mk_ibeam_column_4m", loc=(x, y, 7.2))
            la.stamp("mk_gusset_node_cluster", loc=(x, y, 11.2))
    for y in (-2.0, 2.0):
        la.stamp("mk_warren_truss_4m", loc=(-2.0, y, 11.2))
        la.stamp("mk_warren_truss_4m", loc=(+2.0, y, 11.2))
    la.stamp("mk_comms_dish_assembly", loc=(-3.2, -0.4, 11.75), rot_deg=(0.0, 0.0, 24.0))
    la.stamp("mk_phased_radar_panel", loc=(+3.2, -0.4, 11.75), rot_deg=(0.0, 0.0, -20.0))
    la.stamp("mk_sensor_mast_tall", loc=(0.0, 0.2, 11.75), scale=(1.1, 1.1, 1.15))
    return la.stats()


def build_arch_12_skybridge_span(
    asm: mk.MicroAssembler,
    palettes: dict[str, dict[str, bpy.types.Material]],
    origin: tuple[float, float, float] = (0.0, 0.0, 4.8),
    yaw_deg: float = 0.0,
    biome: str = "arden",
    sign_flip: float = 180.0,
) -> dict[str, Any]:
    """Archetype 12: 16m Elevated Pedestrian Truss Skybridge & Promenade Gateway spanning Main Street!"""
    la = LocalMicroAssembler(asm, origin, yaw_deg, palettes["civic"])
    # Origin Z is the walkable bridge deck height (e.g. Z = 4.8m or 5.4m); piers drop straight to ground!
    deck_h = origin[2]

    # End heavy support piers & diagonal knee braces anchoring skybridge into flanking street buildings!
    for sx in (-8.2, +8.2):
        for sy in (-1.45, +1.45):
            la.stamp("mk_ibeam_column_4m", loc=(sx, sy, -deck_h), scale=(0.95, 0.95, deck_h / 4.0))
            la.stamp("mk_gusset_node_cluster", loc=(sx, sy, -0.2))
        la.stamp("mk_diag_blast_brace_4m", loc=(sx, 0.0, -3.55), rot_deg=(0.0, 0.0, -90.0 if sx < 0 else 90.0))

    # 16m twin parallel Warren structural bridge trusses (4 spans of 4m) + overhead cross-trusses
    for x in (-6.0, -2.0, 2.0, 6.0):
        la.stamp("mk_warren_truss_4m", loc=(x, -1.45, 0.15))
        la.stamp("mk_warren_truss_4m", loc=(x, +1.45, 0.15))
        # Double-wide walkable perforated steel catwalk deck + side safety rails
        la.stamp("mk_catwalk_grate_4m", loc=(x, -0.68, 0.0))
        la.stamp("mk_catwalk_grate_4m", loc=(x, +0.68, 0.0))
        la.stamp("mk_safety_rail_4m", loc=(x, -1.42, 0.72))
        la.stamp("mk_safety_rail_4m", loc=(x, +1.42, 0.72))
        # Under-slung industrial utility pipes & indirect warm street light coves!
        la.stamp("mk_pipe_bundle_4m", loc=(x, 0.0, -0.78))
        la.stamp("mk_light_cove_4m", loc=(x, -1.48, -0.52))
    # Overhead bridge portal arch frames + hanging street cage lamps + bold illuminated street signage!
    for x in (-4.0, 0.0, 4.0):
        la.stamp("mk_pendant_cage_lamp", loc=(x, 0.0, -0.72), scale=1.15)
    la.stamp("mk_holo_sign_housing", loc=(0.0, -1.85, 0.35), rot_deg=(0.0, 0.0, sign_flip), scale=1.22)
    la.stamp("mk_holo_sign_housing", loc=(0.0, +1.85, 0.35), rot_deg=(0.0, 0.0, 180.0 - sign_flip), scale=1.22)
    la.stamp("mk_floodlight_bank", loc=(-5.8, -1.55, 1.85), rot_deg=(0.0, 0.0, -12.0))
    la.stamp("mk_floodlight_bank", loc=(+5.8, -1.55, 1.85), rot_deg=(0.0, 0.0, 12.0))
    return la.stats()


# ===========================================================================
# 6. Sculpted Enveloping Frontier Valley / Canyon / Glacial Terrain (ZERO Void!)
# ===========================================================================

def _terrain_height(x: float, y: float, biome: str) -> float:
    """Procedural broad frontier valley basin with sweeping distant mountain/canyon skyline ridges.

    Keeps the town valley open so golden-hour / arctic-twilight sky and low raking sunlight
    illuminate the 32m Flight-Control Tower, Wyvern, and Main Street cleanly without cliff occlusion!
    """
    rx = x / 158.0
    ry = (y - 12.0) / 142.0
    r = math.sqrt(rx * rx + ry * ry)

    # Smooth valley basin plateau height (0.0m lower town, +3.2m upper West/North terrace)
    west_t = max(0.0, min(1.0, (-x - 24.0) / 14.0))
    north_t = max(0.0, min(1.0, (y - 40.0) / 14.0))
    terrace = 3.2 * max(west_t * west_t * (3.0 - 2.0 * west_t), north_t * north_t * (3.0 - 2.0 * north_t))
    if x > 14.0 and y < 52.0:
        terrace = 0.0

    if r <= 0.98:
        return terrace

    t = min(1.0, (r - 0.98) / 2.25)
    t_s = t * t * (3.0 - 2.0 * t)
    ang = math.atan2(y, x)
    # Sweeping natural distant peaks & passes (lower valley pass behind Main Street +Y so 32m tower pops against the sky!)
    n1 = math.sin(x * 0.013 + y * 0.011) * 0.5 + math.cos(x * 0.009 - y * 0.015) * 0.5
    n2 = math.sin(x * 0.032 - y * 0.028) * 0.30 + math.cos(x * 0.025 + y * 0.036) * 0.30
    n3 = abs(math.sin(ang * 4.0 + 0.5)) * 0.55 + abs(math.cos(ang * 3.0 - 0.8)) * 0.45

    if biome == "kharis":
        # Sculpted desert canyon mesas & distant red-rock buttes (28..58m distant horizon)
        raw_h = t_s * (26.0 + 28.0 * n3 + 11.0 * n1 + 5.0 * n2)
        mesa = math.floor(raw_h / 9.0) * 9.0 + min(9.0, (raw_h % 9.0) * 1.45)
        h = mesa
    elif biome == "vesper":
        # Sweeping alpine glacial peaks (32..68m distant horizon)
        h = t_s * (30.0 + 32.0 * n3 + 14.0 * abs(n1) + 6.0 * n2)
    else:
        # Dramatic temperate mountain valley (Koboh / Highlands — 26..58m distant horizon!)
        h = t_s * (26.0 + 28.0 * n3 + 12.0 * n1 + 6.0 * n2)

    # Gentle valley pass directly North behind the Flight-Control Tower so golden sky frames the 32m spire!
    north_pass = math.exp(-((x - 8.0) / 85.0) ** 2) * (1.0 if y > 40.0 else 0.0)
    h *= (1.0 - 0.52 * north_pass)

    # Keep South-East hero camera corridor open so wide vista never clips a foreground hill!
    if x > 20.0 and y < -30.0:
        h *= 0.22
    return terrace + max(0.0, h)


def build_valley_terrain(collection: bpy.types.Collection, biome: str = "arden") -> bpy.types.Object:
    """Builds an 1100m x 1100m sculpted valley basin & sweeping distant mountain/canyon ridge mesh."""
    size = 1100.0
    nx, ny = 148, 148
    bm = bmesh.new()
    verts = []
    for iy in range(ny + 1):
        y = -size * 0.5 + (iy / ny) * size
        row = []
        for ix in range(nx + 1):
            x = -size * 0.5 + (ix / nx) * size
            z = _terrain_height(x, y, biome) - 0.14
            row.append(bm.verts.new((x, y, z)))
        verts.append(row)

    mat_basin = get_slab_material(biome, "terrain_basin")
    mat_rock = get_slab_material(biome, "terrain_rock")
    for iy in range(ny):
        for ix in range(nx):
            f = bm.faces.new((verts[iy][ix], verts[iy][ix + 1], verts[iy + 1][ix + 1], verts[iy + 1][ix]))
            f.smooth = True
            avg_z = sum(v.co.z for v in f.verts) * 0.25
            f.material_index = 1 if avg_z > 5.5 else 0

    mesh = bpy.data.meshes.new(f"ST_{biome}_ValleyTerrain")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat_basin)
    mesh.materials.append(mat_rock)
    obj = bpy.data.objects.new(f"ST_{biome}_ValleyTerrain", mesh)
    collection.objects.link(obj)
    return obj


# ===========================================================================
# 7. MASTER TOWN COMPOSER (`compose_starport_town`, 240m x 180m!)
# ===========================================================================

def compose_starport_town(
    scene: bpy.types.Scene,
    cache: dict[str, bpy.types.Mesh],
    biome: str = "arden",
    *,
    include_interiors: bool = False,
) -> dict[str, Any]:
    """Assembles the entire 240m x 180m Frontier Starport Town 100% hierarchically from `micro_kit`."""
    col = bpy.data.collections.new(f"StarportTown_{biome}")
    scene.collection.children.link(col)
    palettes = build_town_biome_palettes(biome)
    asm = mk.MicroAssembler(cache, collection=col, mat_overrides=palettes["civic"])

    # 1. Enveloping sculpted valley terrain (mountain ridges / desert canyons / glacial peaks)
    build_valley_terrain(col, biome=biome)

    # 2. Stepped Town Concrete Aprons, Main Street Promenade & Retaining Terraces
    root_la = LocalMicroAssembler(asm, (0.0, 0.0, 0.0), 0.0, palettes["civic"], collection=col)
    # Main Street Promenade roadbed (X=-9..+9, Y=-66..+54)
    root_la.add_slab("MainStreet_Road", (0.0, -6.0, -0.06), (18.4, 124.0, 0.20), get_slab_material(biome, "street_asphalt"), chamfer=0.04)
    # East Starport Concrete Apron tucked cleanly under Pads & Hangar (ZERO oversized empty slab!)
    root_la.add_slab("Starport_EastApron", (45.0, 2.0, -0.14), (62.0, 96.0, 0.26), get_slab_material(biome, "street_asphalt"), chamfer=0.14)
    # Apron perimeter engineered curb edges & refueling manifolds along South-East apron rim
    for x in (20.0, 28.0, 36.0, 44.0, 52.0, 60.0, 68.0):
        root_la.stamp("mk_deck_curb_edge_4m", loc=(x, -45.5, 0.0))
    for y in (-38.0, -26.0, -14.0, -2.0, 10.0, 22.0, 34.0):
        root_la.stamp("mk_deck_curb_edge_4m", loc=(75.5, y, 0.0), rot_deg=(0.0, 0.0, 90.0))
    # Foreground apron fueling cluster & taxiway beacon line leading toward PAD 01
    root_la.stamp("mk_cryo_sphere_cluster", loc=(52.0, -34.0, 0.0), rot_deg=(0.0, 0.0, 18.0))
    root_la.stamp("mk_cryo_sphere_cluster", loc=(57.0, -35.5, 0.0), rot_deg=(0.0, 0.0, 18.0))
    root_la.stamp("mk_switchgear_box", loc=(48.2, -33.5, 0.0), rot_deg=(0.0, 0.0, 18.0))
    root_la.stamp("mk_pipe_bundle_4m", loc=(54.0, -29.0, 0.65), rot_deg=(0.0, 0.0, 90.0))
    for x in (48.0, 54.0, 60.0):
        root_la.stamp("mk_deck_strobe_bollard", loc=(x, -43.5, 0.0))
    root_la.stamp("mk_taxiway_guide_strip", loc=(54.0, -38.5, 0.0), rot_deg=(0.0, 0.0, 90.0))
    # North Citadel Elevated Terrace (Z=3.2m) for the 32m Flight-Control Tower!
    root_la.add_slab("North_CitadelTerrace", (4.0, 56.0, 1.55), (36.0, 26.0, 3.30), get_slab_material(biome, "concrete"), chamfer=0.18)
    # Upper West Frontier Town Terrace (Z=3.2m)
    root_la.add_slab("West_UpperTerrace", (-50.0, 4.0, 1.55), (48.0, 108.0, 3.30), get_slab_material(biome, "concrete"), chamfer=0.18)

    # Stepped retaining wall curbs, railings & access stairs connecting lower street to North & West terraces
    for x in (-10.0, -6.0, -2.0, 6.0, 10.0, 14.0):
        root_la.stamp("mk_deck_curb_edge_4m", loc=(x, 43.2, 3.20))
        root_la.stamp("mk_safety_rail_4m", loc=(x, 43.35, 3.20))
    root_la.stamp("mk_stair_flight_4m", loc=(2.0, 39.6, 0.0), scale=(1.35, 1.0, 0.90))
    for y in (-34.0, -22.0, -10.0, 2.0, 14.0, 26.0, 38.0):
        root_la.stamp("mk_deck_curb_edge_4m", loc=(-26.2, y, 3.20), rot_deg=(0.0, 0.0, 90.0))
        root_la.stamp("mk_safety_rail_4m", loc=(-26.35, y, 3.20), rot_deg=(0.0, 0.0, 90.0))
    root_la.stamp("mk_stair_flight_4m", loc=(-26.0, -2.0, 0.0), rot_deg=(0.0, 0.0, 90.0), scale=(1.2, 1.0, 0.90))

    bldg_stats: dict[str, dict[str, Any]] = {}

    # 3. HERO FOCAL LANDMARK: 32.5m Town Flight-Control & Customs Tower on North Citadel (Z=3.2m -> top Z=35.7m!)
    bldg_stats["flight_control_tower"] = build_arch_01_flight_control_tower(
        asm, palettes, origin=(3.0, 56.0, 3.2), yaw_deg=-10.0, biome=biome, plinth_depth=1.4
    )

    # 4. STARPORT EAST DISTRICT: PAD 01 + Sculpted Wyvern V4.5, PAD 02, Mechanic Hangar, Fuel Depot & Warehouse!
    bldg_stats["pad_01"] = build_arch_02_cantilevered_pad(
        asm, palettes, origin=(54.0, -12.0, 0.0), yaw_deg=0.0, biome=biome, pad_label_rot=0.0
    )
    bldg_stats["pad_02"] = build_arch_02_cantilevered_pad(
        asm, palettes, origin=(60.0, 32.0, 0.0), yaw_deg=-14.0, biome=biome, pad_label_rot=180.0
    )
    # Park the real sculpted 171k-tri Wyvern V4.5 cleanly on PAD 01 (deck Z = 4.80m)!
    wyvern_tris = place_wyvern(col, loc=(54.0, -12.0, 4.80), yaw_deg=-38.0, scale=1.0, biome=biome, tag="Wyvern_PAD01")

    # Navigable Mechanic & Refueling Hangar perched at apron height right beside PAD 01 (opening East toward Wyvern!)
    bldg_stats["mechanic_hangar"] = build_arch_04_mechanic_hangar(
        asm, palettes, origin=(28.0, -12.0, 4.80), yaw_deg=0.0, biome=biome, with_interior=include_interiors, plinth_depth=5.0
    )
    # Elevated truss catwalk causeway connecting PAD 01 -> PAD 02 and Hangar -> Tower!
    for y in (4.0, 8.0, 12.0, 16.0):
        root_la.stamp("mk_warren_truss_4m", loc=(54.0, y, 4.15), rot_deg=(0.0, 0.0, 90.0))
        root_la.stamp("mk_catwalk_grate_4m", loc=(54.0, y, 4.80), rot_deg=(0.0, 0.0, 90.0))
        root_la.stamp("mk_safety_rail_4m", loc=(53.3, y, 4.80), rot_deg=(0.0, 0.0, 90.0))
        root_la.stamp("mk_safety_rail_4m", loc=(54.7, y, 4.80), rot_deg=(0.0, 0.0, 90.0))
    root_la.stamp("mk_ibeam_column_4m", loc=(54.0, 10.0, 0.0))

    # Fuel & Cryo-Refining Manifold + Freight Warehouse in Starport District
    bldg_stats["fuel_cryo_east"] = build_arch_09_fuel_cryo_depot(
        asm, palettes, origin=(32.0, 24.0, 0.0), yaw_deg=-90.0, biome=biome
    )
    bldg_stats["cargo_warehouse_se"] = build_arch_10_cargo_warehouse(
        asm, palettes, origin=(34.0, -40.0, 0.0), yaw_deg=14.0, biome=biome
    )

    # 5. MAIN STREET PROMENADE (Dense, Bolted Sci-Fi Street Canyon Leading Directly to the 32m Tower!)
    # West Promenade Row (X = -15.5..-16.5, facing East +X onto Main Street -> yaw = +90 deg)
    bldg_stats["prom_w1_shophouse"] = build_arch_06_outfitter_shophouse(
        asm, palettes, origin=(-14.8, -34.0, 0.0), yaw_deg=90.0, biome=biome
    )
    bldg_stats["prom_w2_guild_hall"] = build_arch_05_guild_exchange_tower(
        asm, palettes, origin=(-16.2, -16.0, 0.0), yaw_deg=90.0, biome=biome
    )
    bldg_stats["prom_w3_customs_hall"] = build_arch_03_customs_trade_hall(
        asm, palettes, origin=(-18.2, 6.0, 0.0), yaw_deg=90.0, biome=biome, with_interior=include_interiors
    )
    bldg_stats["prom_w4_med_clinic"] = build_arch_07_frontier_med_clinic(
        asm, palettes, origin=(-16.2, 26.0, 0.0), yaw_deg=90.0, biome=biome
    )

    # East Promenade Row (X = +14.8..+16.5, facing West -X onto Main Street -> yaw = -90 deg)
    bldg_stats["prom_e1_hab_block"] = build_arch_08_stacked_hab_block(
        asm, palettes, origin=(+14.8, -34.0, 0.0), yaw_deg=-90.0, biome=biome
    )
    bldg_stats["prom_e2_shophouse"] = build_arch_06_outfitter_shophouse(
        asm, palettes, origin=(+14.8, -16.0, 0.0), yaw_deg=-90.0, biome=biome
    )
    bldg_stats["prom_e3_guild_offices"] = build_arch_05_guild_exchange_tower(
        asm, palettes, origin=(+16.2, 6.0, 0.0), yaw_deg=-90.0, biome=biome
    )
    bldg_stats["prom_e4_hab_block"] = build_arch_08_stacked_hab_block(
        asm, palettes, origin=(+14.8, 26.0, 0.0), yaw_deg=-90.0, biome=biome
    )

    # 2 Elevated Pedestrian Truss Skybridges Spanning Directly Across Main Street!
    bldg_stats["skybridge_south"] = build_arch_12_skybridge_span(
        asm, palettes, origin=(0.0, -16.0, 4.80), yaw_deg=0.0, biome=biome, sign_flip=180.0  # SECTOR 07 TRANSIT
    )
    bldg_stats["skybridge_north"] = build_arch_12_skybridge_span(
        asm, palettes, origin=(0.0, +24.0, 5.40), yaw_deg=0.0, biome=biome, sign_flip=0.0    # HANGAR BAY 01
    )

    # 6. UPPER WEST & NORTH HILLSIDE FRONTIER DISTRICTS (Z = +3.2m, Rotated Organically ±8..18 deg!)
    bldg_stats["west_power_relay"] = build_arch_11_power_comms_relay(
        asm, palettes, origin=(-46.0, 44.0, 3.2), yaw_deg=-22.0, biome=biome
    )
    bldg_stats["west_hab_north"] = build_arch_08_stacked_hab_block(
        asm, palettes, origin=(-42.0, 20.0, 3.2), yaw_deg=76.0, biome=biome
    )
    bldg_stats["west_guild_mid"] = build_arch_05_guild_exchange_tower(
        asm, palettes, origin=(-46.0, -2.0, 3.2), yaw_deg=84.0, biome=biome
    )
    bldg_stats["west_fuel_depot"] = build_arch_09_fuel_cryo_depot(
        asm, palettes, origin=(-52.0, -24.0, 3.2), yaw_deg=18.0, biome=biome
    )
    bldg_stats["west_warehouse_sw"] = build_arch_10_cargo_warehouse(
        asm, palettes, origin=(-42.0, -44.0, 3.2), yaw_deg=-16.0, biome=biome
    )
    bldg_stats["west_shophouse_outer"] = build_arch_06_outfitter_shophouse(
        asm, palettes, origin=(-64.0, 12.0, 3.2), yaw_deg=72.0, biome=biome
    )
    bldg_stats["north_clinic_annex"] = build_arch_07_frontier_med_clinic(
        asm, palettes, origin=(-20.0, 56.0, 3.2), yaw_deg=-14.0, biome=biome
    )
    bldg_stats["north_cargo_depot"] = build_arch_10_cargo_warehouse(
        asm, palettes, origin=(+30.0, 56.0, 0.0), yaw_deg=16.0, biome=biome
    )

    # 7. MAIN STREET PROMENADE STREET FURNITURE & LIVED-IN FRONTIER HARDWARE (100% `micro_kit`!)
    for y in range(-44, 42, 4):
        # Recessed industrial grate drainage trenches running continuously along both sides of Main Street!
        root_la.stamp("mk_int_grate_trench_4m", loc=(-5.8, float(y), 0.04), rot_deg=(0.0, 0.0, 90.0))
        root_la.stamp("mk_int_grate_trench_4m", loc=(+5.8, float(y), 0.04), rot_deg=(0.0, 0.0, 90.0))
    for y in range(-44, 42, 8):
        # Sidewalk armored curb edges + apron strobe bollards along both sides of Main Street
        for sx, rz in ((-7.4, 90.0), (+7.4, -90.0)):
            root_la.stamp("mk_deck_curb_edge_4m", loc=(sx, float(y), 0.0), rot_deg=(0.0, 0.0, rz))
            if y % 16 == 0:
                root_la.stamp("mk_deck_strobe_bollard", loc=(sx * 0.88, float(y + 2.0), 0.0))
        # Center transit alignment light strips down the promenade spine
        root_la.stamp("mk_taxiway_guide_strip", loc=(0.0, float(y), 0.04), rot_deg=(0.0, 0.0, 90.0))
    # Towering caged street floodlight stanchions lining Main Street
    for y in (-38.0, -24.0, -6.0, 12.0, 32.0):
        for sx, rz in ((-8.2, 68.0), (+8.2, -68.0)):
            root_la.stamp("mk_ibeam_column_4m", loc=(sx, y, 0.0), scale=(0.45, 0.45, 1.35))
            root_la.stamp("mk_floodlight_bank", loc=(sx, y, 5.42), rot_deg=(0.0, 0.0, rz), scale=0.82)
    # Street-side utility switchgear, conduit manifolds & signage beacons
    for loc_pt, rz in (
        ((-9.2, -26.0, 0.0), 90.0),
        ((+9.2, -26.0, 0.0), -90.0),
        ((-9.2, -4.0, 0.0), 90.0),
        ((+9.2, 16.0, 0.0), -90.0),
    ):
        root_la.stamp("mk_switchgear_box", loc=loc_pt, rot_deg=(0.0, 0.0, rz))

    # Overhead street pipe crossings & frontier cable gantries at Y = -32m and Y = +4m!
    for gy, gz in ((-32.0, 7.10), (+4.0, 7.45)):
        for x in (-6.0, -2.0, 2.0, 6.0):
            root_la.stamp("mk_pipe_bundle_4m", loc=(x, gy, gz))
        root_la.stamp("mk_pendant_cage_lamp", loc=(-2.8, gy, gz - 0.35), scale=1.15)
        root_la.stamp("mk_pendant_cage_lamp", loc=(+2.8, gy, gz - 0.35), scale=1.15)

    total = asm.stats()
    total["wyvern_tris"] = wyvern_tris
    total["total_scene_tris_with_ship"] = total["total_tris"] + wyvern_tris
    total["buildings"] = bldg_stats
    print(
        f"[starport_town] Composed {biome.upper()} town: {total['instances']:,d} micro-part instances "
        f"({total['unique_parts']} unique micro-types) | {total['total_tris']:,d} micro-tris + "
        f"{wyvern_tris:,d} Wyvern tris = {total['total_scene_tris_with_ship']:,d} total tris!",
        flush=True,
    )
    return total


# ===========================================================================
# 8. Dedicated Navigable Interior Scenes (Customs Hall & Mechanic Hangar!)
# ===========================================================================

def compose_customs_hall_interior_scene(
    scene: bpy.types.Scene,
    cache: dict[str, bpy.types.Mesh],
    biome: str = "arden",
) -> dict[str, Any]:
    """Builds the standalone 100% `micro_kit`-assembled Navigable Customs & Trade Exchange Hall + exterior skyline."""
    col = bpy.data.collections.new("CustomsHall_InteriorScene")
    scene.collection.children.link(col)
    palettes = build_town_biome_palettes(biome)
    asm = mk.MicroAssembler(cache, collection=col, mat_overrides=palettes["guild"])

    st = build_arch_03_customs_trade_hall(
        asm, palettes, origin=(0.0, 0.0, 0.0), yaw_deg=0.0, biome=biome, with_interior=True
    )
    # Place sunlit starport promenade apron & tower silhouette cleanly OUTSIDE the North bulkhead wall (Y >= +8.2, Z=-0.02)!
    la_ext = LocalMicroAssembler(asm, (0.0, 0.0, 0.0), 0.0, palettes["civic"], collection=col)
    la_ext.add_slab("ExtApron", (0.0, 34.0, -0.17), (90.0, 50.0, 0.30), get_slab_material(biome, "street_asphalt"), chamfer=0.0)
    build_arch_06_outfitter_shophouse(asm, palettes, origin=(-14.0, 24.0, 0.0), yaw_deg=-15.0, biome=biome)
    build_arch_01_flight_control_tower(asm, palettes, origin=(12.0, 38.0, 0.0), yaw_deg=-25.0, biome=biome)
    return st


def compose_mechanic_hangar_interior_scene(
    scene: bpy.types.Scene,
    cache: dict[str, bpy.types.Mesh],
    biome: str = "arden",
) -> dict[str, Any]:
    """Builds the 100% `micro_kit`-assembled Navigable Mechanic Hangar with the real Wyvern V4.5 framed outside on PAD 01!"""
    col = bpy.data.collections.new("MechanicHangar_InteriorScene")
    scene.collection.children.link(col)
    palettes = build_town_biome_palettes(biome)
    asm = mk.MicroAssembler(cache, collection=col, mat_overrides=palettes["industrial"])

    # Hangar at origin (open 9.3m mouth faces +X!)
    st = build_arch_04_mechanic_hangar(
        asm, palettes, origin=(0.0, 0.0, 0.0), yaw_deg=0.0, biome=biome, with_interior=True, plinth_depth=4.8
    )
    # PAD 01 sits right outside the open East (+X) blast doors at (24.0, 0.0, -4.8) so deck Z = 0.0 flush with hangar floor!
    build_arch_02_cantilevered_pad(
        asm, palettes, origin=(24.0, 0.0, -4.80), yaw_deg=0.0, biome=biome, pad_label_rot=0.0
    )
    # Park our sculpted 171k-tri Wyvern V4.5 right outside the open hangar mouth in golden-hour sunlight!
    wyvern_tris = place_wyvern(col, loc=(22.5, -0.4, 0.0), yaw_deg=-148.0, scale=1.0, biome=biome, tag="Wyvern_HangarView")
    # Background ridge & tower across the apron for depth through the open bay (shifted down to match PAD 01 base!)
    terr = build_valley_terrain(col, biome=biome)
    terr.location.z = -4.80
    build_arch_09_fuel_cryo_depot(asm, palettes, origin=(38.0, 26.0, -4.8), yaw_deg=-45.0, biome=biome)
    st["wyvern_tris"] = wyvern_tris
    return st
