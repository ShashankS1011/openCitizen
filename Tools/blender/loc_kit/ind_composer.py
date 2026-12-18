"""Multi-Biome Modular Industrial Outpost Composer (`BIOME_THEMES` + Declarative Recipes).

Demonstrates how a single declarative composer + 3 Planetary Biome Themes rapidly assembles
3 COMPLETELY DIFFERENT, planet-native industrial locations purely from the EXACT SAME
27 Tier-1 industrial components (`ind_components.py`) + Pillar 2A's 28 Tier-1 architectural
parts (`atomic.py`) = 55 total modular surface components!

Every placed piece uses Blender mesh instancing with object-level biome material overrides
(`slot.link = 'OBJECT'`) so:
  - Zero geometry duplication across locations
  - Instant biome palette + weathering (volcanic ash / heavy glacier snow / temperate moss)
  - Full placement & triangle telemetry written to `outposts_manifest.json`

3 Planetary Locations:
  1. `cinder_kiln`     — The Kiln (Volcanic Cinder): Massive terraced 3-derrick heavy smelter
                         refinery, scorched charcoal-basalt steel, oxidized copper trim,
                         blazing molten orange-red crucibles & ash accumulation.
  2. `hale_frosthold`  — Frosthold (Glacial Ice Moon Hale): Compact fortified radial arctic
                         cryo-extraction base, insulated arctic-white & glacier-blue cladding,
                         cryo-cyan extraction cores, heavy snow/rime accumulation on roofs/domes.
  3. `arden_fallow`    — Fallow (Temperate Arden): Sprawling frontier starport cargo & dispatch
                         depot, twin sci-fi starship landing pads, dual portal gantry crane yard,
                         2-storey ops hub, olive-slate/ochre/concrete palette w/ mossy base grime.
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
from mathutils import Vector  # noqa: E402

from loc_kit import atomic  # noqa: E402
from loc_kit import ind_components as ic  # noqa: E402
from loc_kit.geom import GRID_H, GRID_M  # noqa: E402

# ---------------------------------------------------------------------------
# Planetary Biome Theme Definitions (Color, Roughness, Emissives, Weathering)
# ---------------------------------------------------------------------------
BIOME_THEMES: dict[str, dict[str, Any]] = {
    "cinder_kiln": {
        "display_name": "The Kiln — Volcanic Smelter Refinery (Cinder)",
        "planet": "Cinder",
        "grime_color": (0.14, 0.12, 0.11),
        "grime_strength": 0.56,
        "edge_wear_strength": 0.22,
        "weather_overlay": {
            "color": (0.12, 0.115, 0.12),
            "rough": 0.95,
            "metal": 0.0,
            "z_thresh": 0.68,
            "strength": 0.65,
            "noise_scale": 0.28,
        },
        "overrides": {
            "ic_steel_primary":    {"tint": (0.20, 0.20, 0.22), "rough_bias": 0.14},
            "ic_steel_heavy":      {"tint": (0.12, 0.12, 0.14), "rough_bias": 0.12},
            "ic_cladding_shell":   {"tint": (0.26, 0.24, 0.23), "rough_bias": 0.20},
            "ic_accent_paint":     {"tint": (0.76, 0.22, 0.05), "rough_bias": 0.14},
            "ic_safety_yellow":    {"tint": (0.86, 0.44, 0.04), "rough_bias": 0.12},
            "ic_pipe_metal":       {"tint": (0.42, 0.23, 0.14), "rough_bias": 0.14},
            "ic_concrete_heavy":   {"tint": (0.26, 0.25, 0.26), "rough_bias": 0.12},
            "ic_concrete_dark":    {"tint": (0.14, 0.14, 0.15), "rough_bias": 0.12},
            "ic_cargo_paint":      {"tint": (0.44, 0.20, 0.10), "rough_bias": 0.16},
            "ic_core_emitter":     {"tint": (1.0, 0.22, 0.015), "emissive": (1.0, 0.24, 0.015), "emi_strength": 24.0},
            "ic_holo_emitter":     {"tint": (1.0, 0.44, 0.08),  "emissive": (1.0, 0.42, 0.08),  "emi_strength": 7.0},
            "loc_white_cladding":  {"tint": (0.30, 0.28, 0.27), "rough_bias": 0.20},
            "loc_industrial_steel":{"tint": (0.20, 0.20, 0.22), "rough_bias": 0.14},
            "loc_dark_metal":      {"tint": (0.12, 0.12, 0.14), "rough_bias": 0.12},
            "loc_concrete_deck":   {"tint": (0.25, 0.24, 0.25), "rough_bias": 0.12},
            "loc_emissive_cyan":   {"tint": (1.0, 0.42, 0.06),  "emissive": (1.0, 0.38, 0.05),  "emi_strength": 8.0},
            "loc_curtain_glass":   {"tint": (1.0, 0.78, 0.52),  "emissive": (1.0, 0.50, 0.16),  "emi_strength": 3.0},
        },
        "cargo_variants": {
            "rust":   (0.56, 0.24, 0.12),
            "slate":  (0.28, 0.30, 0.33),
            "ochre":  (0.66, 0.40, 0.10),
        },
    },
    "hale_frosthold": {
        "display_name": "Frosthold — Glacier Cryo-Extraction Base (Hale)",
        "planet": "Hale",
        "grime_color": (0.42, 0.52, 0.62),
        "grime_strength": 0.28,
        "edge_wear_strength": 0.16,
        "weather_overlay": {
            "color": (0.93, 0.96, 1.00),
            "rough": 0.84,
            "metal": 0.0,
            "z_thresh": 0.58,
            "strength": 0.86,
            "noise_scale": 0.18,
        },
        "overrides": {
            "ic_steel_primary":    {"tint": (0.36, 0.54, 0.72), "rough_bias": 0.10},
            "ic_steel_heavy":      {"tint": (0.17, 0.26, 0.36), "rough_bias": 0.08},
            "ic_cladding_shell":   {"tint": (0.92, 0.96, 1.00), "rough_bias": 0.14},
            "ic_accent_paint":     {"tint": (0.92, 0.32, 0.07), "rough_bias": 0.10},
            "ic_safety_yellow":    {"tint": (0.94, 0.46, 0.06), "rough_bias": 0.10},
            "ic_pipe_metal":       {"tint": (0.58, 0.72, 0.84), "rough_bias": 0.10},
            "ic_concrete_heavy":   {"tint": (0.66, 0.74, 0.82), "rough_bias": 0.08},
            "ic_concrete_dark":    {"tint": (0.32, 0.42, 0.52), "rough_bias": 0.08},
            "ic_cargo_paint":      {"tint": (0.88, 0.30, 0.08), "rough_bias": 0.12},
            "ic_core_emitter":     {"tint": (0.08, 0.90, 1.00), "emissive": (0.08, 0.90, 1.00), "emi_strength": 20.0},
            "ic_holo_emitter":     {"tint": (0.10, 0.92, 1.00), "emissive": (0.10, 0.92, 1.00), "emi_strength": 8.0},
            "loc_trim_arch":       {"emissive": (0.12, 0.88, 1.00), "emi_strength": 6.0},
            "loc_white_cladding":  {"tint": (0.93, 0.97, 1.00), "rough_bias": 0.14},
            "loc_industrial_steel":{"tint": (0.40, 0.56, 0.74), "rough_bias": 0.10},
            "loc_dark_metal":      {"tint": (0.18, 0.27, 0.38), "rough_bias": 0.08},
            "loc_concrete_deck":   {"tint": (0.68, 0.75, 0.82), "rough_bias": 0.08},
            "loc_emissive_cyan":   {"tint": (0.10, 0.92, 1.00), "emissive": (0.12, 0.92, 1.00), "emi_strength": 9.0},
            "loc_curtain_glass":   {"tint": (0.86, 0.95, 1.00), "emissive": (1.0, 0.84, 0.56),  "emi_strength": 3.2},
        },
        "cargo_variants": {
            "arctic_orange": (0.88, 0.30, 0.08),
            "glacier_blue":  (0.32, 0.54, 0.72),
            "polar_white":   (0.88, 0.92, 0.96),
        },
    },
    "arden_fallow": {
        "display_name": "Fallow — Frontier Cargo & Ops Depot (Arden)",
        "planet": "Arden",
        "grime_color": (0.26, 0.24, 0.20),
        "grime_strength": 0.44,
        "edge_wear_strength": 0.18,
        "weather_overlay": {
            "color": (0.44, 0.43, 0.38),
            "rough": 0.90,
            "metal": 0.0,
            "z_thresh": 0.74,
            "strength": 0.28,
            "noise_scale": 0.35,
            "bottom_moss": {
                "color": (0.13, 0.20, 0.09),
                "z_low": -0.5,
                "z_high": 1.6,
                "strength": 0.48,
            },
        },
        "overrides": {
            "ic_steel_primary":    {"tint": (0.37, 0.43, 0.35), "rough_bias": 0.12},
            "ic_steel_heavy":      {"tint": (0.21, 0.23, 0.22), "rough_bias": 0.10},
            "ic_cladding_shell":   {"tint": (0.80, 0.79, 0.73), "rough_bias": 0.15},
            "ic_accent_paint":     {"tint": (0.76, 0.48, 0.12), "rough_bias": 0.12},
            "ic_safety_yellow":    {"tint": (0.88, 0.62, 0.08), "rough_bias": 0.12},
            "ic_pipe_metal":       {"tint": (0.50, 0.38, 0.26), "rough_bias": 0.12},
            "ic_concrete_heavy":   {"tint": (0.64, 0.62, 0.56), "rough_bias": 0.08},
            "ic_concrete_dark":    {"tint": (0.34, 0.34, 0.31), "rough_bias": 0.08},
            "ic_cargo_paint":      {"tint": (0.34, 0.44, 0.28), "rough_bias": 0.16},
            "ic_core_emitter":     {"tint": (1.0, 0.54, 0.12),  "emissive": (1.0, 0.54, 0.12),  "emi_strength": 13.0},
            "loc_white_cladding":  {"tint": (0.82, 0.81, 0.76), "rough_bias": 0.15},
            "loc_industrial_steel":{"tint": (0.38, 0.44, 0.37), "rough_bias": 0.12},
            "loc_dark_metal":      {"tint": (0.22, 0.24, 0.23), "rough_bias": 0.10},
            "loc_concrete_deck":   {"tint": (0.64, 0.62, 0.56), "rough_bias": 0.08},
            "loc_emissive_cyan":   {"tint": (0.16, 0.86, 0.96), "emissive": (0.16, 0.86, 0.96), "emi_strength": 6.5},
            "loc_curtain_glass":   {"tint": (0.94, 0.98, 1.00), "emissive": (1.0, 0.88, 0.66),  "emi_strength": 2.4},
        },
        "cargo_variants": {
            "olive":    (0.32, 0.42, 0.26),
            "ochre":    (0.76, 0.50, 0.12),
            "bluegrey": (0.24, 0.39, 0.50),
            "tan":      (0.68, 0.63, 0.50),
        },
    },
}


# ---------------------------------------------------------------------------
# Component Library Cache (Builds each Tier-1 mesh ONCE; shared across all outposts!)
# ---------------------------------------------------------------------------
class ComponentCache:
    """Builds and caches all Tier-1 `ind_components` + `atomic` meshes for rapid instancing."""

    def __init__(self, load_textures: bool = True):
        self.load_textures = load_textures
        self.meshes: dict[str, bpy.types.Mesh] = {}
        self.tris: dict[str, int] = {}
        self.sources: dict[str, str] = {}
        self._theme_mats: dict[tuple[str, str], bpy.types.Material] = {}
        self._cargo_mats: dict[tuple[str, str], bpy.types.Material] = {}

    def get_mesh(self, name: str) -> bpy.types.Mesh:
        if name in self.meshes:
            return self.meshes[name]

        # Build inside a temporary isolation step, unlink temporary object, keep mesh datablock!
        if name in ic.IND_COMPONENTS:
            obj, col_obj, _ = ic.build_component(name, load_textures=self.load_textures)
            src = "ind_components"
        elif name in atomic.ATOMIC_PARTS:
            obj, col_obj, _ = atomic.build_part(name, load_textures=self.load_textures)
            src = "atomic"
        else:
            raise KeyError(f"Unknown Tier-1 component '{name}'")

        mesh = obj.data
        mesh.use_fake_user = True
        mesh.calc_loop_triangles()
        self.meshes[name] = mesh
        self.tris[name] = len(mesh.loop_triangles)
        self.sources[name] = src

        # Remove temp scene objects (mesh datablock remains preserved via fake_user)
        bpy.data.objects.remove(obj, do_unlink=True)
        if col_obj is not None:
            cmesh = col_obj.data
            bpy.data.objects.remove(col_obj, do_unlink=True)
            bpy.data.meshes.remove(cmesh)

        return mesh

    def get_themed_material(self, theme_id: str | None, base_mat_name: str, skip_overlay: bool = False) -> bpy.types.Material:
        if theme_id is None or theme_id not in BIOME_THEMES:
            return ic.ensure_ic_material(base_mat_name, load_textures=self.load_textures)

        key = (f"{theme_id}{'_noov' if skip_overlay else ''}", base_mat_name)
        if key in self._theme_mats:
            return self._theme_mats[key]

        theme = BIOME_THEMES[theme_id]
        base_spec = dict(ic.IC_MATERIAL_SPECS[base_mat_name])
        ov = theme["overrides"].get(base_mat_name)
        if ov:
            base_spec.update(ov)

        mat_name = f"{theme_id}__{base_mat_name}{'_int' if skip_overlay else ''}"
        mat = ic.build_pbr_material(
            mat_name,
            base_spec,
            load_textures=self.load_textures,
            weather_overlay=theme.get("weather_overlay"),
            grime_color=theme.get("grime_color", (0.34, 0.32, 0.30)),
            grime_strength=theme.get("grime_strength", 0.38),
            edge_wear_strength=theme.get("edge_wear_strength", 0.18),
            skip_overlay=skip_overlay or (base_mat_name in ("loc_interior_finish", "ic_rubber_matte", "ic_screen_dark", "ic_safety_yellow")),
        )
        self._theme_mats[key] = mat
        return mat

    def get_cargo_variant_material(self, theme_id: str, variant_name: str) -> bpy.types.Material:
        key = (theme_id, variant_name)
        if key in self._cargo_mats:
            return self._cargo_mats[key]
        theme = BIOME_THEMES[theme_id]
        rgb = theme.get("cargo_variants", {}).get(variant_name, (0.36, 0.44, 0.32))
        base_spec = dict(ic.IC_MATERIAL_SPECS["ic_cargo_paint"])
        base_spec["tint"] = rgb
        mat = ic.build_pbr_material(
            f"{theme_id}__cargo_{variant_name}",
            base_spec,
            load_textures=self.load_textures,
            weather_overlay=theme.get("weather_overlay"),
            grime_color=theme.get("grime_color", (0.34, 0.32, 0.30)),
            grime_strength=theme.get("grime_strength", 0.40),
            edge_wear_strength=theme.get("edge_wear_strength", 0.18),
        )
        self._cargo_mats[key] = mat
        return mat


# ---------------------------------------------------------------------------
# Declarative Outpost Composer
# ---------------------------------------------------------------------------
class OutpostComposer:
    """Instantiates Tier-1 components with biome theme overrides and tracks full telemetry."""

    def __init__(self, scene: bpy.types.Scene, cache: ComponentCache, theme_id: str | None):
        self.scene = scene
        self.cache = cache
        self.theme_id = theme_id
        self.objects: list[bpy.types.Object] = []
        self.part_counts: dict[str, int] = {}
        self.lights: list[dict[str, Any]] = []
        self._idx = 0

    def place(
        self,
        part_name: str,
        pos: tuple[float, float, float],
        yaw_deg: float = 0.0,
        scale: tuple[float, float, float] = (1.0, 1.0, 1.0),
        cargo_variant: str | None = None,
        interior: bool = False,
    ) -> bpy.types.Object:
        mesh = self.cache.get_mesh(part_name)
        self._idx += 1
        obj = bpy.data.objects.new(f"{part_name}_{self._idx:03d}", mesh)
        obj.location = Vector(pos)
        obj.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))
        obj.scale = scale
        self.scene.collection.objects.link(obj)

        # Apply biome material overrides cleanly at object-slot level (mesh remains shared!)
        if self.theme_id is not None:
            for i, slot in enumerate(obj.material_slots):
                src_mat = mesh.materials[i] if i < len(mesh.materials) else None
                if src_mat is None:
                    continue
                base_name = src_mat.name
                if base_name not in ic.IC_MATERIAL_SPECS:
                    continue
                slot.link = "OBJECT"
                if cargo_variant and base_name == "ic_cargo_paint":
                    slot.material = self.cache.get_cargo_variant_material(self.theme_id, cargo_variant)
                else:
                    slot.material = self.cache.get_themed_material(self.theme_id, base_name, skip_overlay=interior)

        self.objects.append(obj)
        self.part_counts[part_name] = self.part_counts.get(part_name, 0) + 1
        return obj

    def summary(self) -> dict[str, Any]:
        total_instances = len(self.objects)
        unique_ic = sum(1 for k in self.part_counts if self.cache.sources.get(k) == "ind_components")
        unique_atomic = sum(1 for k in self.part_counts if self.cache.sources.get(k) == "atomic")
        total_tris = sum(self.cache.tris[k] * cnt for k, cnt in self.part_counts.items())
        return {
            "theme": self.theme_id,
            "total_instances": total_instances,
            "unique_ind_components": unique_ic,
            "unique_atomic_parts": unique_atomic,
            "unique_total_parts": unique_ic + unique_atomic,
            "total_instanced_triangles": total_tris,
            "part_counts": dict(sorted(self.part_counts.items())),
        }

    # -----------------------------------------------------------------------
    # Reusable Macro Assembly Recipes (Composed Purely From Tier-1 Parts!)
    # -----------------------------------------------------------------------

    def place_derrick(
        self,
        pos: tuple[float, float, float],
        yaw_deg: float = 0.0,
        truss_stacks: int = 3,
        has_pod: bool = True,
        has_flare: bool = False,
        glow_rgb: tuple[float, float, float] | None = None,
    ) -> None:
        """Assembles a complete extraction/smelter/cryo derrick of arbitrary height from Tier-1 parts."""
        x, y, z = pos
        rad = math.radians(yaw_deg)
        ca, sa = math.cos(rad), math.sin(rad)

        def loc(lx: float, ly: float, lz: float):
            return (x + lx * ca - ly * sa, y + lx * sa + ly * ca, z + lz)

        self.place("ic_derrick_base_aframe", pos, yaw_deg=yaw_deg)
        self.place("ic_crucible_core_pit", pos, yaw_deg=yaw_deg)

        # Stack N 6m truss towers + N matching 6m bolted internal extraction columns!
        for ti in range(truss_stacks):
            self.place("ic_truss_tower_6m", (x, y, z + 4.80 + ti * 6.00), yaw_deg=yaw_deg)
            self.place("ic_column_segment_6m", (x, y, z + 1.78 + ti * 6.00), yaw_deg=yaw_deg + ti * 90.0)

        # Rooftop pulley crown & cantilevered service jib crane!
        self.place("ic_derrick_crown_jib", (x, y, z + 4.80 + truss_stacks * 6.00), yaw_deg=yaw_deg)

        # Optional side-mounted armored counterweight & cable winch pod!
        if has_pod:
            self.place("ic_counterweight_pod", loc(0.0, 3.32, 6.20), yaw_deg=yaw_deg)

        # Optional adjacent refinery flare exhaust chimney!
        if has_flare:
            self.place("ic_exhaust_flare_stack", loc(-4.85, 2.20, 0.0), yaw_deg=yaw_deg + 25.0)

        if glow_rgb is not None:
            self.lights.append({"pos": loc(0.0, -0.6, 2.6), "rgb": glow_rgb, "energy": 36000.0, "radius": 1.6})

    def place_silo_tower(
        self,
        pos: tuple[float, float, float],
        yaw_deg: float = 0.0,
        barrel_stacks: int = 2,
        hopper_bottom: bool = False,
        add_stairs: bool = False,
    ) -> None:
        """Assembles either a grounded plinth dome tank OR an elevated hopper-leg ore silo."""
        x, y, z = pos
        if hopper_bottom:
            self.place("ic_silo_hopper_legs", pos, yaw_deg=yaw_deg)
            seat_z = z + 4.60
        else:
            self.place("ic_silo_plinth_base", pos, yaw_deg=yaw_deg)
            seat_z = z + 0.72

        for bi in range(barrel_stacks):
            self.place("ic_silo_barrel_4m", (x, y, seat_z + bi * 4.00), yaw_deg=yaw_deg + bi * 45.0)

        self.place("ic_silo_dome_cap", (x, y, seat_z + barrel_stacks * 4.00), yaw_deg=yaw_deg)

        if add_stairs:
            rad = math.radians(yaw_deg)
            sx = x + math.cos(rad) * 3.85
            sy = y + math.sin(rad) * 3.85
            self.place("ic_catwalk_stair_flight", (sx, sy, z), yaw_deg=yaw_deg)

    def place_ops_hub(
        self,
        pos: tuple[float, float, float],
        yaw_deg: float = 0.0,
        nx: int = 4,
        ny: int = 3,
        storeys: int = 1,
        style: str = "industrial",
        furnish_interior: bool = True,
    ) -> None:
        """Assembles a multi-bay, 1- or 2-storey Operations Hub from Pillar 2A `atomic` + Tier-1 interior props!"""
        cx, cy, cz = pos
        rad = math.radians(yaw_deg)
        ca, sa = math.cos(rad), math.sin(rad)
        W = nx * GRID_M
        D = ny * GRID_M

        def loc(lx: float, ly: float, lz: float):
            return (cx + lx * ca - ly * sa, cy + lx * sa + ly * ca, cz + lz)

        wall_solid = "wall_industrial_ribbed" if style == "industrial" else "wall_civic_cladding"
        door_part = "wall_airlock_door" if style == "industrial" else "wall_lobby_entrance"

        # 1. Deep retaining plinth foundation grid + interior floors + ceilings
        for ix in range(nx):
            for iy in range(ny):
                gx = -W * 0.5 + (ix + 0.5) * GRID_M
                gy = -D * 0.5 + (iy + 0.5) * GRID_M
                self.place("found_retaining_plinth", loc(gx, gy, 0.0), yaw_deg=yaw_deg)
                for st in range(storeys):
                    self.place("int_concourse_floor", loc(gx, gy, st * GRID_H + 0.04), yaw_deg=yaw_deg, interior=True)
                    is_skylight = (st == storeys - 1 and 0 < ix < nx - 1 and 0 < iy < ny - 1)
                    if not is_skylight:
                        self.place("int_ceiling_truss", loc(gx, gy, st * GRID_H), yaw_deg=yaw_deg, interior=True)

        # 2. Multi-storey perimeter walls + corner structural buttresses + roof parapets!
        for st in range(storeys):
            sz = st * GRID_H
            # Corner buttresses
            for sx in (-W * 0.5, W * 0.5):
                for sy in (-D * 0.5, D * 0.5):
                    self.place("wall_corner_buttress", loc(sx, sy, sz), yaw_deg=yaw_deg)

            # South (-Y, front entrance side) & North (+Y) walls
            for ix in range(nx):
                gx = -W * 0.5 + (ix + 0.5) * GRID_M
                # South face (exterior -Y -> yaw + 180)
                if st == 0 and ix == 1:
                    s_part = door_part
                elif ix in (0, nx - 1) and st == 0:
                    s_part = wall_solid
                else:
                    s_part = "wall_window_bay"
                self.place(s_part, loc(gx, -D * 0.5, sz), yaw_deg=yaw_deg + 180.0)
                if st == 0 and ix == 1:
                    self.place("flair_angled_canopy", loc(gx, -D * 0.5 - 0.16, 2.75), yaw_deg=yaw_deg + 180.0)
                if st == 1 and ix == 1:
                    self.place("flair_catwalk_balcony", loc(gx, -D * 0.5 - 0.16, sz), yaw_deg=yaw_deg + 180.0)

                # North face (exterior +Y -> yaw)
                n_part = "wall_window_bay" if (ix == nx // 2) else wall_solid
                self.place(n_part, loc(gx, D * 0.5, sz), yaw_deg=yaw_deg)
                if st == 0 and ix == 0:
                    self.place("flair_hvac_chiller", loc(gx, D * 0.5 + 0.16, 0.85), yaw_deg=yaw_deg)
                if st == 0 and ix == nx - 1:
                    self.place("flair_pipe_manifold", loc(gx, D * 0.5 + 0.16, 1.10), yaw_deg=yaw_deg)

            # East (+X -> yaw - 90) & West (-X -> yaw + 90) walls
            for iy in range(ny):
                gy = -D * 0.5 + (iy + 0.5) * GRID_M
                e_part = "wall_window_bay" if (iy > 0 or st > 0) else wall_solid
                w_part = "wall_window_bay" if (st > 0 and iy == ny // 2) else wall_solid
                self.place(e_part, loc(W * 0.5, gy, sz), yaw_deg=yaw_deg - 90.0)
                self.place(w_part, loc(-W * 0.5, gy, sz), yaw_deg=yaw_deg + 90.0)
                if st == 0 and iy == 0:
                    self.place("flair_service_ladder", loc(-W * 0.5 - 0.16, gy, 0.0), yaw_deg=yaw_deg + 90.0)
                if st == 0 and iy == ny - 1:
                    self.place("flair_exhaust_louver", loc(-W * 0.5 - 0.16, gy, 1.40), yaw_deg=yaw_deg + 90.0)

        # 3. Roof parapets + skylights + exhaust turbine + comms radar + solar radiator!
        rz = storeys * GRID_H
        for ix in range(nx):
            gx = -W * 0.5 + (ix + 0.5) * GRID_M
            self.place("roof_parapet_coping", loc(gx,  D * 0.5, rz), yaw_deg=yaw_deg)
            self.place("roof_parapet_coping", loc(gx, -D * 0.5, rz), yaw_deg=yaw_deg + 180.0)
        for iy in range(ny):
            gy = -D * 0.5 + (iy + 0.5) * GRID_M
            self.place("roof_parapet_coping", loc( W * 0.5, gy, rz), yaw_deg=yaw_deg - 90.0)
            self.place("roof_parapet_coping", loc(-W * 0.5, gy, rz), yaw_deg=yaw_deg + 90.0)

        # Roof mechanical silhouette props
        for ix in range(1, nx - 1):
            for iy in range(1, ny - 1):
                gx = -W * 0.5 + (ix + 0.5) * GRID_M
                gy = -D * 0.5 + (iy + 0.5) * GRID_M
                self.place("roof_skylight_atrium", loc(gx, gy, rz), yaw_deg=yaw_deg)
        self.place("roof_radar_mast", loc(-W * 0.5 + 2.2, D * 0.5 - 2.2, rz), yaw_deg=yaw_deg - 30.0)
        self.place("roof_exhaust_turbine", loc(W * 0.5 - 2.2, D * 0.5 - 2.2, rz), yaw_deg=yaw_deg)
        if style != "industrial":
            self.place("roof_solar_radiator", loc(W * 0.5 - 2.4, -D * 0.5 + 2.2, rz), yaw_deg=yaw_deg + 180.0)

        # 4. Interior Operations Furniture (Tier-1 ind_components!)
        if furnish_interior:
            self.place("ic_int_holomap_table", loc(0.4, 0.2, 0.05), yaw_deg=yaw_deg, interior=True)
            self.place("ic_int_command_desk",  loc(W * 0.5 - 2.2, 1.2, 0.05), yaw_deg=yaw_deg + 180.0, interior=True)
            self.place("ic_int_ergo_chair",    loc(W * 0.5 - 2.2, 0.3, 0.05), yaw_deg=yaw_deg, interior=True)
            self.place("ic_int_server_rack",   loc(-W * 0.5 + 1.4, D * 0.5 - 1.2, 0.05), yaw_deg=yaw_deg + 180.0, interior=True)
            self.place("ic_int_server_rack",   loc(-W * 0.5 + 2.4, D * 0.5 - 1.2, 0.05), yaw_deg=yaw_deg + 180.0, interior=True)
            self.place("ic_int_workbench_tools", loc(-W * 0.5 + 2.4, -D * 0.5 + 1.1, 0.05), yaw_deg=yaw_deg, interior=True)

        # Warm interior lighting so windows glow invitingly in exterior beauty shots
        self.lights.append({"pos": loc(0.0, 0.0, 2.7), "rgb": (1.0, 0.88, 0.68), "energy": 3200.0, "radius": 2.2})
        if storeys > 1:
            self.lights.append({"pos": loc(0.0, 0.0, GRID_H + 2.7), "rgb": (0.85, 0.94, 1.0), "energy": 3200.0, "radius": 2.2})

    def place_starship_pad(
        self,
        pos: tuple[float, float, float],
        yaw_deg: float = 0.0,
        shield_sides: tuple[str, ...] = ("N", "E"),
        apron_offsets: tuple[tuple[float, float], ...] = ((-12.0, 0.0), (12.0, 0.0), (0.0, 12.0), (0.0, -12.0)),
        add_fuel_skid: bool = True,
    ) -> None:
        """Assembles a sci-fi starship landing pad (ZERO 'H'!) with blast shields, apron slabs & floodlights."""
        cx, cy, cz = pos
        rad = math.radians(yaw_deg)
        ca, sa = math.cos(rad), math.sin(rad)

        def loc(lx: float, ly: float, lz: float):
            return (cx + lx * ca - ly * sa, cy + lx * sa + ly * ca, cz + lz)

        # Center 12x12m sci-fi starship touchdown reticle pad + non-overlapping apron deck slabs
        self.place("ic_starport_pad_12m", pos, yaw_deg=yaw_deg)
        for ox, oy in apron_offsets:
            self.place("ic_deck_slab_12m", loc(ox, oy, 0.0), yaw_deg=yaw_deg)

        # Hydraulic louvered jet-blast deflector shields along requested perimeter sides
        side_defs = {
            "N": (( -3.2,  7.4, 0.0), 180.0, ( 3.2,  7.4, 0.0), 180.0),
            "S": (( -3.2, -7.4, 0.0),   0.0, ( 3.2, -7.4, 0.0),   0.0),
            "E": ((  7.4, -3.2, 0.0),  90.0, ( 7.4,  3.2, 0.0),  90.0),
            "W": (( -7.4, -3.2, 0.0), -90.0, (-7.4,  3.2, 0.0), -90.0),
        }
        for sd in shield_sides:
            p1, y1, p2, y2 = side_defs[sd]
            self.place("ic_pad_blast_shield", loc(*p1), yaw_deg=yaw_deg + y1)
            self.place("ic_pad_blast_shield", loc(*p2), yaw_deg=yaw_deg + y2)

        # Corner yard floodlight masts illuminating touchdown zone
        self.place("ic_floodlight_mast", loc(-8.4,  8.4, 0.0), yaw_deg=yaw_deg - 135.0)
        self.place("ic_floodlight_mast", loc( 8.4, -8.4, 0.0), yaw_deg=yaw_deg + 45.0)

        if add_fuel_skid:
            self.place("ic_pump_manifold_skid", loc(-8.6, -5.2, 0.0), yaw_deg=yaw_deg + 90.0)


# ---------------------------------------------------------------------------
# 3 Distinct Planetary Outpost Recipes (Same Components, Totally Different Worlds!)
# ---------------------------------------------------------------------------

def compose_cinder_kiln(scene: bpy.types.Scene, cache: ComponentCache) -> OutpostComposer:
    """1. The Kiln (Volcanic Cinder) — Massive terraced 3-derrick heavy smelter refinery."""
    comp = OutpostComposer(scene, cache, theme_id="cinder_kiln")
    molten = (1.0, 0.22, 0.02)

    # Terraced concrete & grated utility trench yard foundation (exact 12m grid, zero overlap!)
    for ix in (-2, -1, 0, 1, 2):
        comp.place("ic_deck_trench_12m", (ix * 12.0, 0.0, 0.0), yaw_deg=0.0)
        comp.place("ic_deck_slab_12m",   (ix * 12.0, 12.0, 0.0), yaw_deg=0.0)
        comp.place("ic_deck_slab_12m",   (ix * 12.0, -12.0, 0.0), yaw_deg=0.0)

    # HERO EAST/NORTH RIDGE: 3 Towering Molten Smelter Derricks (heights 28m, 34m, 28m!)
    comp.place_derrick(( 22.0,  13.0, 0.0), yaw_deg=-15.0, truss_stacks=3, has_pod=True, has_flare=True, glow_rgb=molten)
    comp.place_derrick((  4.0,  14.5, 0.0), yaw_deg=  0.0, truss_stacks=4, has_pod=True, has_flare=True, glow_rgb=molten)
    comp.place_derrick((-14.0,  13.0, 0.0), yaw_deg= 15.0, truss_stacks=3, has_pod=True, has_flare=False, glow_rgb=molten)

    # Overhead 12m steel pipe-rack bridges tying derricks to smelter silos!
    comp.place("ic_pipe_bridge_12m", ( 13.0, 13.5, 7.6), yaw_deg=0.0)
    comp.place("ic_pipe_bridge_12m", ( -5.0, 13.5, 7.6), yaw_deg=0.0)
    comp.place("ic_pipe_bridge_12m", (  4.0,  4.5, 6.2), yaw_deg=90.0)

    # CENTER SMELTER TANK FARM: 2 Hopper-Leg Ore/Slag Silos + 1 Pressure Dome Tank + Booster Skids
    comp.place_silo_tower(( 16.5, -1.5, 0.0), yaw_deg=-90.0, barrel_stacks=2, hopper_bottom=True, add_stairs=True)
    comp.place_silo_tower(( 24.5, -1.5, 0.0), yaw_deg=-90.0, barrel_stacks=3, hopper_bottom=True, add_stairs=False)
    comp.place_silo_tower(( 20.5, -11.5, 0.0), yaw_deg=0.0,  barrel_stacks=2, hopper_bottom=False, add_stairs=False)
    comp.place("ic_pump_manifold_skid", ( 9.5, -4.2, 0.0), yaw_deg=0.0)
    comp.place("ic_pump_manifold_skid", ( 9.5, -9.2, 0.0), yaw_deg=180.0)

    # WEST FORTIFIED SMELTER OPS BUNKER (1-storey heavy industrial atomic architecture)
    comp.place_ops_hub((-18.0, -8.5, 0.0), yaw_deg=0.0, nx=4, ny=3, storeys=1, style="industrial")

    # FOREGROUND CARGO GANTRY & SHIELDED ORE SHUTTLE PAD
    comp.place("ic_gantry_crane_bay", (-1.5, -11.0, 0.0), yaw_deg=0.0)
    comp.place("ic_iso_container_6m", (-3.5, -10.8, 0.0), yaw_deg=0.0, cargo_variant="rust")
    comp.place("ic_iso_container_6m", (-3.5, -10.8, 2.59), yaw_deg=2.0, cargo_variant="ochre")
    comp.place("ic_iso_container_6m", ( 2.4, -11.8, 0.0), yaw_deg=90.0, cargo_variant="slate")
    comp.place("ic_int_storage_pallet", ( 4.6, -9.4, 0.0), yaw_deg=15.0)
    comp.place("ic_int_storage_pallet", ( 4.6, -11.6, 0.0), yaw_deg=-10.0)

    # West-South Starship Ore Freighter Touchdown Pad on exact 12m grid (100% sci-fi reticle — NO 'H'!)
    comp.place_starship_pad(
        (-36.0, -12.0, 0.0),
        yaw_deg=0.0,
        shield_sides=("N", "E"),
        apron_offsets=((-12.0, 0.0), (0.0, 12.0), (0.0, -12.0), (-12.0, 12.0), (-12.0, -12.0)),
        add_fuel_skid=True,
    )
    comp.place("ic_floodlight_mast", ( 28.0, -16.0, 0.0), yaw_deg=145.0)
    comp.place("ic_floodlight_mast", (-26.0,  16.0, 0.0), yaw_deg=-45.0)

    return comp


def compose_hale_frosthold(scene: bpy.types.Scene, cache: ComponentCache) -> OutpostComposer:
    """2. Frosthold (Glacial Ice Moon Hale) — Compact radial fortified arctic cryo-extraction base."""
    comp = OutpostComposer(scene, cache, theme_id="hale_frosthold")
    cryo = (0.08, 0.90, 1.00)

    # Compact glacier citadel terrace on exact 12m grid (36m x 36m)
    for ix in (-1, 0, 1):
        for iy in (-1, 0, 1):
            if ix == 0 and iy == -1:
                comp.place("ic_deck_trench_12m", (ix * 12.0, iy * 12.0, 0.0), yaw_deg=90.0)
            else:
                comp.place("ic_deck_slab_12m", (ix * 12.0, iy * 12.0, 0.0), yaw_deg=0.0)

    # CENTRAL FORTIFIED 2-STOREY GLACIER OPS CITADEL (sleek white civic-arctic cladding!)
    comp.place_ops_hub((0.0, 6.0, 0.0), yaw_deg=0.0, nx=4, ny=3, storeys=2, style="civic")
    comp.place("ic_catwalk_stair_flight", (9.6, 3.8, 0.0), yaw_deg=0.0)

    # TWIN COMPACT CRYO-CORE DRILLS FLANKING THE CITADEL (2 stacks high, glowing cryo-cyan!)
    comp.place_derrick((-15.0,  9.0, 0.0), yaw_deg=-25.0, truss_stacks=2, has_pod=True, has_flare=False, glow_rgb=cryo)
    comp.place_derrick(( 15.0,  9.0, 0.0), yaw_deg= 25.0, truss_stacks=2, has_pod=True, has_flare=False, glow_rgb=cryo)

    # Overhead cryo-transfer pipe bridges linking twin cryo-drills to citadel & storage domes
    comp.place("ic_pipe_bridge_12m", (-13.5, -1.5, 5.4), yaw_deg=90.0)
    comp.place("ic_pipe_bridge_12m", ( 13.5, -1.5, 5.4), yaw_deg=90.0)

    # COMPACT FORTIFIED CRYO-STORAGE DOME CLUSTER (short 1-barrel squat insulated pressure domes!)
    comp.place_silo_tower((-13.5, -11.0, 0.0), yaw_deg=45.0,  barrel_stacks=1, hopper_bottom=False, add_stairs=False)
    comp.place_silo_tower(( 13.5, -11.0, 0.0), yaw_deg=-45.0, barrel_stacks=1, hopper_bottom=False, add_stairs=False)
    comp.place_silo_tower(( 22.0,  -4.0, 0.0), yaw_deg=-90.0, barrel_stacks=2, hopper_bottom=False, add_stairs=False)
    comp.place("ic_pump_manifold_skid", (-7.2, -9.8, 0.0), yaw_deg=0.0)
    comp.place("ic_pump_manifold_skid", ( 7.2, -9.8, 0.0), yaw_deg=180.0)

    # High-vis polar-orange insulated supply containers & cargo pallets tucked in sheltered lee
    comp.place("ic_iso_container_6m", (-16.2, -1.0, 0.0), yaw_deg=90.0, cargo_variant="arctic_orange")
    comp.place("ic_iso_container_6m", (-12.5, -1.0, 0.0), yaw_deg=90.0, cargo_variant="polar_white")
    comp.place("ic_iso_container_6m", (-16.2, -1.0, 2.59), yaw_deg=90.0, cargo_variant="glacier_blue")
    comp.place("ic_int_storage_pallet", (-8.5, -2.5, 0.0), yaw_deg=20.0)
    comp.place("ic_int_storage_pallet", ( 8.5, -2.5, 0.0), yaw_deg=-15.0)

    # FOREGROUND ELEVATED ARCTIC SHUTTLE TOUCHDOWN PAD on exact 12m grid (ZERO 'H'!)
    comp.place_starship_pad(
        (0.0, -24.0, 0.0),
        yaw_deg=0.0,
        shield_sides=("N", "W"),
        apron_offsets=((-12.0, 0.0), (12.0, 0.0), (0.0, -12.0)),
        add_fuel_skid=False,
    )
    comp.place("found_hazard_ramp", (0.0, -16.0, -1.15), yaw_deg=180.0)
    comp.place("ic_floodlight_mast", (-17.5, 16.5, 0.0), yaw_deg=-135.0)
    comp.place("ic_floodlight_mast", ( 17.5, 16.5, 0.0), yaw_deg=135.0)

    return comp


def compose_arden_fallow(scene: bpy.types.Scene, cache: ComponentCache) -> OutpostComposer:
    """3. Fallow (Temperate Arden) — Sprawling frontier cargo & starport dispatch depot."""
    comp = OutpostComposer(scene, cache, theme_id="arden_fallow")
    warm_core = (1.0, 0.56, 0.14)

    # Sprawling logistics freight yard apron on exact 12m grid (60m x 48m total deck!)
    for ix in (-2, -1, 0, 1, 2):
        comp.place("ic_deck_trench_12m", (ix * 12.0,   0.0, 0.0), yaw_deg=0.0)
        comp.place("ic_deck_slab_12m",   (ix * 12.0,  12.0, 0.0), yaw_deg=0.0)
    # Center apron corridor between twin starship pads + rear fuel farm deck
    comp.place("ic_deck_slab_12m", ( 0.0, -12.0, 0.0), yaw_deg=0.0)
    comp.place("ic_deck_slab_12m", ( 0.0, -24.0, 0.0), yaw_deg=0.0)
    comp.place("ic_deck_slab_12m", (12.0,  24.0, 0.0), yaw_deg=0.0)
    comp.place("ic_deck_slab_12m", (24.0,  24.0, 0.0), yaw_deg=0.0)

    # HERO DUAL-BAY PORTAL GANTRY CRANE FREIGHT YARD (center-west!)
    comp.place("ic_gantry_crane_bay", (-14.0,  2.5, 0.0), yaw_deg=0.0)
    comp.place("ic_gantry_crane_bay", (-14.0, 11.0, 0.0), yaw_deg=0.0)
    # Varied multi-color ISO freight containers neatly staged under the twin gantry cranes!
    containers = [
        (-17.0,  1.6, 0.0,   0.0, "olive"),
        (-17.0,  1.6, 2.59,  0.0, "ochre"),
        (-10.5,  1.6, 0.0,   0.0, "bluegrey"),
        (-17.0, 10.0, 0.0,   0.0, "tan"),
        (-17.0, 13.0, 0.0,   0.0, "olive"),
        (-17.0, 13.0, 2.59,  2.0, "bluegrey"),
        (-10.2, 10.6, 0.0,   0.0, "ochre"),
        (-10.2, 13.4, 0.0,   0.0, "olive"),
    ]
    for cx, cy, cz, cyaw, cvar in containers:
        comp.place("ic_iso_container_6m", (cx, cy, cz), yaw_deg=cyaw, cargo_variant=cvar)
    for px, py, pyaw in ((-5.2, 3.2, 10.0), (-5.2, 5.4, -8.0), (-5.2, 8.8, 22.0), (-23.0, 3.5, 0.0)):
        comp.place("ic_int_storage_pallet", (px, py, 0.0), yaw_deg=pyaw)

    # EXPANDED 2-STOREY L-SHAPED FRONTIER OPS & DISPATCH HUB (East wing — clean flush L-join!)
    comp.place_ops_hub(( 10.0,  9.0, 0.0), yaw_deg=0.0,   nx=5, ny=3, storeys=2, style="civic")
    comp.place_ops_hub(( 24.0,  3.0, 0.0), yaw_deg=-90.0, nx=3, ny=2, storeys=1, style="industrial")
    comp.place("ic_catwalk_stair_flight", ( 2.5, 1.8, 0.0), yaw_deg=90.0)

    # REAR FUEL TANK FARM + SINGLE SUPPORT UTILITY DRILL RIG
    comp.place_silo_tower(( 25.0, 16.5, 0.0), yaw_deg=0.0, barrel_stacks=2, hopper_bottom=False, add_stairs=True)
    comp.place_silo_tower(( 18.0, 22.5, 0.0), yaw_deg=0.0, barrel_stacks=1, hopper_bottom=False, add_stairs=False)
    comp.place_silo_tower(( 10.0, 22.5, 0.0), yaw_deg=0.0, barrel_stacks=1, hopper_bottom=False, add_stairs=False)
    comp.place_derrick((-26.0, 14.0, 0.0), yaw_deg=-30.0, truss_stacks=2, has_pod=True, has_flare=True, glow_rgb=warm_core)
    comp.place("ic_pipe_bridge_12m", ( 17.5, 17.5, 5.2), yaw_deg=0.0)
    comp.place("ic_pump_manifold_skid", ( 17.0, -4.5, 0.0), yaw_deg=0.0)

    # TWIN STARSHIP CARGO LANDING PADS SIDE-BY-SIDE ALONG SOUTH APRON (exact 12m grid, ZERO 'H'!)
    comp.place_starship_pad(
        (-12.0, -12.0, 0.0),
        yaw_deg=0.0,
        shield_sides=("N", "W"),
        apron_offsets=((-12.0, 0.0), (0.0, -12.0), (-12.0, -12.0)),
        add_fuel_skid=True,
    )
    comp.place_starship_pad(
        ( 12.0, -12.0, 0.0),
        yaw_deg=0.0,
        shield_sides=("N", "E"),
        apron_offsets=((12.0, 0.0), (0.0, -12.0), (12.0, -12.0)),
        add_fuel_skid=True,
    )

    # Vehicle hazard ramps & yard floodlights
    comp.place("found_hazard_ramp", ( 0.0, -32.0, -1.20), yaw_deg=180.0)
    comp.place("ic_floodlight_mast", ( 0.0,  16.5, 0.0), yaw_deg=180.0)
    comp.place("ic_floodlight_mast", (-28.0, -5.0, 0.0), yaw_deg=-45.0)

    return comp
