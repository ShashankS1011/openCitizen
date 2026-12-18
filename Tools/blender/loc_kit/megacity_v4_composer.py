"""Megacity v4 Street-to-Skyline `micro_kit` District Composer (`megacity_v4_composer.py`).

Closes the last visual gap in `megacity_v3` by combining SpaceGame's 50-part hyper-detailed
`micro_kit.py` (`MicroAssembler`) directly WITH `megacity_v3_components.py` & `megacity_v3_composer.py`:

  - Ground & Low-Rise Layer (0 - 24 m, 100% assembled from `micro_kit.py` — ZERO simple filler boxes!):
      * 4 distinct 2-4 storey `micro_kit`-assembled commercial / customs / security / harbor-depot
        archetypes packed with `mk_armor_panel_4m`, `mk_ballistic_window_4m`, `mk_hvac_louver_bay_4m`,
        `mk_maint_balcony_4m`, `mk_aero_shroud_fin_4m`, `mk_warren_truss_4m`, `mk_pipe_bundle_4m`,
        `mk_floodlight_bank`, `mk_holo_sign_housing` (`HANGAR BAY 01`, `SECTOR 07 TRANSIT`),
        `mk_deck_strobe_bollard`, `mk_stair_flight_4m`, `mk_safety_rail_4m`, `mk_comms_dish_assembly`!
      * Walkable, bustling ground-level Starport Transit Promenade with overhead bolted Warren-truss
        sky-walkways, caged floodlights, curbs, safety rails, taxiway strips & mag-lock pits.
  - Navigable Street-to-Interior Continuity:
      * Walk directly off the Vesper Starport Promenade through an open `mk_int_bulkhead_frame`
        into a double-height vaulted `micro_kit`-assembled Starport Security & Transit Concourse
        (`mk_arch_rib_knee_4m`, `mk_int_seam_rib_pillar`, `mk_int_ceiling_cassette`,
        `mk_int_grate_trench_4m`, `mk_int_tactical_console` + `PRT-03 // FLIGHT DEPARTURES`,
        `mk_int_ergo_chair`, `mk_int_holo_pedestal`, double-height panoramic `mk_ballistic_window_4m`
        looking straight out at the docked 171k-tri Wyvern V4.5 & towering 315 m skyscrapers!).
  - Mid-to-Skyline Layer (24 - 320 m, importing `megacity_v3_components.py` + `megacity_v3_composer.py`):
      * All 18 varied 125-315 m Vesper skyscrapers + elevated 48 m maglev viaduct + Grand Central
        Transit Dome + sculpted Wyvern V4.5 starships + 1.8 km alpine peaks!
      * Upgraded Arden Port Meridian Coastal Twilight v4 with 100% `micro_kit` glowing waterfront
        customs docks, harbor commercial streetscape & seawall promenades reflecting across dark ocean!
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

import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import megacity_v3_components as mc3  # noqa: E402
from loc_kit import megacity_v3_composer as mc3_comp  # noqa: E402
from loc_kit import micro_kit as mk  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit.geom import PROJECT  # noqa: E402

MC4_OUT_DIR = os.path.join(PROJECT, "SourceAssets", "generated", "loc_kit", "megacity_v4")


# ---------------------------------------------------------------------------
# Megacity v4 Custom Micro-Kit Palette Builder (Vesper Arctic + Arden Twilight)
# ---------------------------------------------------------------------------
def build_v4_micro_palettes() -> dict[str, dict[str, bpy.types.Material]]:
    """Builds rich, varied PBR material palettes for `micro_kit` streetscape blocks & concourse."""
    palettes: dict[str, dict[str, bpy.types.Material]] = {}

    def _make_palette(
        key: str,
        base_theme: str,
        *,
        climate: str,
        climate_amount: float,
        wealth: float,
        wear: float,
        armor_tint: tuple[float, float, float],
        accent_tint: tuple[float, float, float],
        frame_tint: tuple[float, float, float] | None = None,
        concrete_tint: tuple[float, float, float] | None = None,
        wet_bias: float = 0.0,
        cyan_str: float = 7.5,
        amber_str: float = 8.4,
        warm_str: float = 9.0,
        sign_str: float = 2.8,
        ui_str: float = 4.2,
    ) -> dict[str, bpy.types.Material]:
        mats = mk.build_theme_materials(
            base_theme,
            climate=climate,
            climate_amount=climate_amount,
            wealth=wealth,
            wear=wear,
        )
        pfx = f"MK4_{key}"
        mats["mk_armor_hull"] = pbr.get_layered_material(
            f"{pfx}_armor", "brushed_titanium",
            tint=armor_tint, climate=climate, climate_amount=climate_amount * 0.45,
            wealth=wealth, wear=wear * 0.85, uv_scale=0.62, triplanar=True,
            rough_bias=-0.05 + wet_bias, metallic_override=0.72, bump_strength=0.45,
        )
        mats["mk_accent_paint"] = pbr.get_layered_material(
            f"{pfx}_accent", "painted_steel",
            tint=accent_tint, climate=climate, climate_amount=climate_amount * 0.30,
            wealth=wealth, wear=wear * 0.90, uv_scale=0.65, triplanar=True,
            rough_bias=-0.05 + wet_bias, metallic_override=0.38, bump_strength=0.45,
        )
        if frame_tint is not None:
            mats["mk_steel_frame"] = pbr.get_layered_material(
                f"{pfx}_frame", "painted_steel",
                tint=frame_tint, climate=climate, climate_amount=climate_amount * 0.45,
                wealth=wealth * 0.90, wear=wear, uv_scale=0.60, triplanar=True,
                rough_bias=0.02 + wet_bias, metallic_override=0.78, bump_strength=0.55,
            )
        if concrete_tint is not None:
            mats["mk_concrete"] = pbr.get_layered_material(
                f"{pfx}_concrete", "concrete_brutalist",
                tint=concrete_tint, climate=climate, climate_amount=climate_amount * 0.65,
                wealth=wealth * 0.86, wear=wear * 1.1, uv_scale=0.35, triplanar=True,
                rough_bias=0.02 + wet_bias * 1.2, metallic_override=0.0, bump_strength=0.95,
            )
        mats["mk_emissive_cyan"] = pbr.get_emissive_material(f"{pfx}_cyan", (0.12, 0.90, 1.00), strength=cyan_str)
        mats["mk_emissive_amber"] = pbr.get_emissive_material(f"{pfx}_amber", (1.00, 0.58, 0.14), strength=amber_str)
        mats["mk_emissive_warm"] = pbr.get_emissive_material(f"{pfx}_warm", (1.00, 0.90, 0.72), strength=warm_str)
        mats["mk_signage_plate"] = mk._make_atlas_material(
            f"{pfx}_signage", mk.SIGNAGE_ATLAS_PATH, emission_strength=sign_str, roughness=0.22, base_mult=0.58,
        )
        mats["mk_ui_screen"] = mk._make_atlas_material(
            f"{pfx}_ui", mk.UI_ATLAS_PATH, emission_strength=ui_str, roughness=0.12, base_mult=0.22,
        )
        return mats

    # --- Vesper New Highspire (Arctic Alpine Capital) Palettes ---
    palettes["vesper_civic"] = _make_palette(
        "vesper_civic", "megacity_vesper",
        climate="arctic", climate_amount=0.28, wealth=0.90, wear=0.18,
        armor_tint=(0.82, 0.86, 0.92), accent_tint=(0.14, 0.44, 0.72),
        frame_tint=(0.44, 0.50, 0.58), concrete_tint=(0.56, 0.60, 0.66),
        cyan_str=8.0, amber_str=8.5, warm_str=9.5, sign_str=3.4,
    )
    palettes["vesper_customs"] = _make_palette(
        "vesper_customs", "megacity_vesper",
        climate="arctic", climate_amount=0.26, wealth=0.82, wear=0.26,
        armor_tint=(0.54, 0.60, 0.68), accent_tint=(0.84, 0.42, 0.14),
        frame_tint=(0.30, 0.35, 0.42), concrete_tint=(0.44, 0.48, 0.54),
        cyan_str=7.8, amber_str=9.2, warm_str=9.2, sign_str=3.4,
    )
    palettes["vesper_slate"] = _make_palette(
        "vesper_slate", "megacity_vesper",
        climate="arctic", climate_amount=0.24, wealth=0.84, wear=0.22,
        armor_tint=(0.34, 0.39, 0.46), accent_tint=(0.12, 0.54, 0.62),
        frame_tint=(0.24, 0.28, 0.34), concrete_tint=(0.36, 0.40, 0.46),
        cyan_str=8.5, amber_str=8.5, warm_str=9.0, sign_str=3.4,
    )
    palettes["vesper_warm"] = _make_palette(
        "vesper_warm", "megacity_vesper",
        climate="arctic", climate_amount=0.24, wealth=0.86, wear=0.20,
        armor_tint=(0.74, 0.69, 0.62), accent_tint=(0.24, 0.38, 0.52),
        frame_tint=(0.40, 0.38, 0.36), concrete_tint=(0.50, 0.49, 0.48),
        cyan_str=7.6, amber_str=8.8, warm_str=9.5, sign_str=3.2,
    )
    palettes["vesper_concourse_int"] = _make_palette(
        "vesper_concourse_int", "interior_clean",
        climate="none", climate_amount=0.0, wealth=0.90, wear=0.14,
        armor_tint=(0.48, 0.53, 0.60), accent_tint=(0.12, 0.42, 0.66),
        frame_tint=(0.24, 0.28, 0.34), concrete_tint=(0.18, 0.21, 0.26),
        cyan_str=7.8, amber_str=8.2, warm_str=5.6, sign_str=2.6, ui_str=5.2,
    )
    # Slightly richer contrast on signage atlas across Vesper promenade palettes (crisp dark-navy + bright gold/cyan!)
    for pk in ("vesper_civic", "vesper_customs", "vesper_slate", "vesper_warm"):
        palettes[pk]["mk_signage_plate"] = mk._make_atlas_material(
            f"MK4_{pk}_sign_crisp", mk.SIGNAGE_ATLAS_PATH, emission_strength=2.4, roughness=0.35, base_mult=0.22,
        )
    # Ultra-clear panoramic ballistic glass for the concourse windows so docked Wyvern & skyscrapers shine through!
    palettes["vesper_concourse_int"]["mk_glass"] = _make_clear_arch_glass(
        "MK4_ConcoursePanoramicGlass", tint=(0.86, 0.94, 0.98),
    )

    # --- Arden Port Meridian (Coastal Twilight Rain-Slicked Cyber-Capital) Palettes ---
    palettes["arden_dark"] = _make_palette(
        "arden_dark", "studio",
        climate="temperate", climate_amount=0.32, wealth=0.72, wear=0.38,
        armor_tint=(0.26, 0.31, 0.39), accent_tint=(0.10, 0.44, 0.62),
        frame_tint=(0.16, 0.20, 0.26), concrete_tint=(0.18, 0.21, 0.26),
        wet_bias=-0.22, cyan_str=11.0, amber_str=11.5, warm_str=11.0, sign_str=4.8,
    )
    palettes["arden_amber"] = _make_palette(
        "arden_amber", "studio",
        climate="temperate", climate_amount=0.32, wealth=0.68, wear=0.42,
        armor_tint=(0.34, 0.38, 0.46), accent_tint=(0.82, 0.34, 0.12),
        frame_tint=(0.20, 0.23, 0.28), concrete_tint=(0.22, 0.25, 0.30),
        wet_bias=-0.22, cyan_str=10.5, amber_str=12.5, warm_str=11.5, sign_str=4.8,
    )
    palettes["arden_teal"] = _make_palette(
        "arden_teal", "studio",
        climate="temperate", climate_amount=0.28, wealth=0.76, wear=0.32,
        armor_tint=(0.40, 0.47, 0.56), accent_tint=(0.10, 0.56, 0.64),
        frame_tint=(0.22, 0.27, 0.34), concrete_tint=(0.24, 0.28, 0.34),
        wet_bias=-0.20, cyan_str=11.8, amber_str=11.0, warm_str=10.5, sign_str=5.0,
    )
    return palettes


def _make_clear_arch_glass(name: str, tint=(0.88, 0.95, 1.0)) -> bpy.types.Material:
    """Thin architectural anti-reflective ballistic glass (zero dark refraction distortion or shadow blocking!)."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (*tint, 1.0)
    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.inputs["Color"].default_value = (*tint, 1.0)
    glossy.inputs["Roughness"].default_value = 0.04
    fresnel = nt.nodes.new("ShaderNodeLayerWeight")
    fresnel.inputs["Blend"].default_value = 0.08
    mix_cam = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fresnel.outputs["Facing"], mix_cam.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_cam.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix_cam.inputs[2])
    # Shadow rays pass 100% cleanly through panoramic concourse windows!
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix_cam.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


# ---------------------------------------------------------------------------
# Custom `micro_kit` Add-On Parts Built via `MicroBuilder` (Zero Edits to micro_kit.py!)
# ---------------------------------------------------------------------------
def build_v4_extra_micro_parts(
    mk_cache: dict[str, bpy.types.Mesh],
    base_mats: dict[str, bpy.types.Material],
) -> None:
    """Adds 2 concourse-specific micro_kit display assets into `mk_cache` cleanly."""
    if "mk_v4_departure_board" not in mk_cache:
        b = mk.MicroBuilder("mk_v4_departure_board")
        W, H = 3.20, 1.38
        # Heavy chamfered armored overhead display frame + twin ceiling suspension struts
        b.chamfer_box((0.0, 0.04, 0.0), (W, 0.18, H), cut=0.09, mat="mk_gunmetal", bucket="plate", axis="Y")
        b.chamfer_box((0.0, -0.05, H * 0.5 - 0.03), (W + 0.08, 0.24, 0.07), cut=0.025, mat="mk_armor_hull", bucket="mech", axis="X")
        b.chamfer_box((0.0, -0.05, -H * 0.5 + 0.03), (W + 0.08, 0.22, 0.07), cut=0.025, mat="mk_armor_hull", bucket="mech", axis="X")
        for sx in (-1.15, 1.15):
            b.tube((sx, 0.06, H * 0.5), (sx, 0.06, H * 0.5 + 0.65), 0.032, "mk_steel_frame", segs=12, bucket="smooth")
            b.chamfer_box((sx, 0.06, H * 0.5 + 0.04), (0.20, 0.18, 0.08), cut=0.02, mat="mk_gunmetal", bucket="mech")
        for sx in (-1.0, 1.0):
            b.box((sx * (W * 0.5 + 0.02), -0.04, 0.0), (0.024, 0.06, H * 0.72), "mk_emissive_cyan", bucket="raw")
        # Twin high-res UI screens: PRT-03 // FLIGHT DEPARTURES (main left) + MET-10 WEATHER ATMO (right)
        b.atlas_quad((-0.56, -0.055, 0.0), 1.82, 1.12, atlas="ui", region="flight_departures", facing="-Y")
        b.atlas_quad((+0.96, -0.055, 0.0), 1.04, 1.12, atlas="ui", region="weather_atmo", facing="-Y")
        mk_cache["mk_v4_departure_board"] = b.finish(base_mats)

    if "mk_v4_prt03_desk_monitor" not in mk_cache:
        b = mk.MicroBuilder("mk_v4_prt03_desk_monitor")
        # Angled wide PRT-03 // FLIGHT DEPARTURES console hood monitor (fits cleanly atop tactical consoles!)
        sw, sh = 0.86, 0.56
        b.chamfer_box((0.0, 0.04, 0.0), (sw + 0.09, 0.08, sh + 0.09), cut=0.03, mat="mk_gunmetal", bucket="mech", axis="Y")
        b.box((0.0, -0.03, sh * 0.5 + 0.04), (sw + 0.09, 0.11, 0.024), "mk_armor_hull", bucket="fine")
        b.atlas_quad((0.0, -0.004, 0.0), sw, sh, atlas="ui", region="flight_departures", facing="-Y")
        b.tube((0.0, 0.08, -0.04), (0.0, 0.12, -0.34), 0.032, "mk_steel_frame", segs=10, bucket="smooth")
        b.chamfer_box((0.0, 0.12, -0.36), (0.28, 0.22, 0.04), cut=0.02, mat="mk_gunmetal", bucket="mech")
        mk_cache["mk_v4_prt03_desk_monitor"] = b.finish(base_mats)

    if "mk_v4_transit_sign_front" not in mk_cache:
        # Front-facing SECTOR 07 TRANSIT housing (mount at +Y, SECTOR 07 TRANSIT on -Y!) so wall-mounted & truss-mounted signs read cleanly!
        b = mk.MicroBuilder("mk_v4_transit_sign_front")
        W, H = 2.44, 0.96
        for sx in (-0.88, 0.88):
            b.chamfer_box((sx, 0.22, 0.0), (0.20, 0.06, 0.82), cut=0.03, mat="mk_gunmetal", bucket="mech", axis="Y")
            for sz in (-0.30, 0.30):
                b.tube((sx, 0.20, sz), (sx, -0.02, sz), 0.028, "mk_steel_frame", segs=12, bucket="smooth")
        b.chamfer_box((0.0, -0.04, 0.0), (W, 0.16, H), cut=0.08, mat="mk_gunmetal", bucket="plate", axis="Y")
        for sz in (-H * 0.5 + 0.03, H * 0.5 - 0.03):
            b.chamfer_box((0.0, -0.14, sz), (W + 0.06, 0.20, 0.065), cut=0.02, mat="mk_armor_hull", bucket="mech", axis="X")
        for sx in (-1.0, 1.0):
            b.chamfer_box((sx * (W * 0.5 - 0.02), -0.08, 0.0), (0.11, 0.24, H + 0.04), cut=0.03, mat="mk_armor_hull", bucket="mech")
            b.box((sx * (W * 0.5 + 0.04), -0.08, 0.0), (0.022, 0.06, H * 0.65), "mk_emissive_amber", bucket="raw")
        b.atlas_quad((0.0, -0.125, 0.0), W - 0.24, H - 0.18, atlas="signage", region="sector_07_transit", facing="-Y")
        b.atlas_quad((0.0, +0.045, 0.0), W - 0.24, H - 0.18, atlas="signage", region="hangar_bay_01", facing="+Y")
        mk_cache["mk_v4_transit_sign_front"] = b.finish(base_mats)


# ---------------------------------------------------------------------------
# Local-Frame `micro_kit` Stamping Helper (Clean World Rotation & Placement!)
# ---------------------------------------------------------------------------
class LocalMicroRig:
    """Wraps `mk.stamp` with a local `(origin, yaw_deg)` coordinate frame so multi-storey
    `micro_kit` buildings & concourses can be authored cleanly in local XYZ and placed anywhere!
    """

    def __init__(
        self,
        mk_cache: dict[str, bpy.types.Mesh],
        collection: bpy.types.Collection,
        origin: tuple[float, float, float],
        yaw_deg: float = 0.0,
        mat_overrides: dict[str, bpy.types.Material] | None = None,
        stats_counter: dict[str, int] | None = None,
    ):
        self.cache = mk_cache
        self.collection = collection
        self.origin = Vector(origin)
        self.yaw_deg = yaw_deg
        self.rad = math.radians(yaw_deg)
        self.c = math.cos(self.rad)
        self.s = math.sin(self.rad)
        self.mat_overrides = mat_overrides
        self.stats_counter = stats_counter

    def to_world(self, lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        wx = self.origin.x + lx * self.c - ly * self.s
        wy = self.origin.y + lx * self.s + ly * self.c
        wz = self.origin.z + lz
        return (wx, wy, wz)

    def stamp(
        self,
        part_id: str,
        loc: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
        scale: float | tuple[float, float, float] = (1.0, 1.0, 1.0),
        mat_overrides: dict[str, bpy.types.Material] | None = None,
        name: str | None = None,
    ) -> bpy.types.Object:
        wloc = self.to_world(loc[0], loc[1], loc[2])
        wrot = (rot_deg[0], rot_deg[1], rot_deg[2] + self.yaw_deg)
        ov = self.mat_overrides if mat_overrides is None else {**(self.mat_overrides or {}), **mat_overrides}
        obj = mk.stamp(
            self.cache, part_id, loc=wloc, rot_deg=wrot, scale=scale,
            collection=self.collection, mat_overrides=ov, name=name,
        )
        if self.stats_counter is not None:
            self.stats_counter["mk_instances"] = self.stats_counter.get("mk_instances", 0) + 1
        return obj

    def add_box_mesh(
        self,
        name: str,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        mat: bpy.types.Material,
    ) -> bpy.types.Object:
        """Adds a clean structural slab/core/backplane box in local coordinates (opaque & watertight)."""
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(mat)
        obj = bpy.data.objects.new(name, mesh)
        obj.location = Vector(self.to_world(*center))
        obj.rotation_euler = Euler((0.0, 0.0, self.rad), "XYZ")
        obj.scale = Vector(size)
        self.collection.objects.link(obj)
        return obj


# ---------------------------------------------------------------------------
# 4 HYPER-DETAILED `micro_kit` LOW-RISE BUILDING ARCHETYPES (2-4 Storeys, 8-18 m!)
# ZERO Simple Filler Boxes! Every Facade Bay, Corner, Balcony & Roof = `micro_kit`!
# ---------------------------------------------------------------------------
def _get_glowing_window_back_mat(biome: str, warm: bool = True) -> bpy.types.Material:
    """Returns an interior window-glow backing material using `megacity_v3` non-uniform interior maps."""
    slot = "mc3_interior_warm" if warm else "mc3_interior_cool"
    return mc3.get_mc3_material(slot, biome=biome, variant="default")


def build_mk_lowrise_block(
    mk_cache: dict[str, bpy.types.Mesh],
    col: bpy.types.Collection,
    archetype: str,
    loc: tuple[float, float, float],
    yaw_deg: float,
    palette: dict[str, bpy.types.Material],
    *,
    biome: str = "vesper",
    storeys: int = 3,
    nx_bays: int = 4,
    ny_bays: int = 3,
    detail_tier: str = "hero",
    sign_front: str = "hangar",
    stats: dict[str, int] | None = None,
    tag: str = "MkBlock",
) -> None:
    """Assembles a 2-4 storey commercial / customs / security / harbor block 100% from `micro_kit` parts!

    Archetypes:
      - `customs_commercial`: Layered armor + glowing ballistic storefront windows + aero fins +
                              cantilevered maintenance balconies + signage + rooftop comms/radar!
      - `transit_pavilion`  : I-beam colonnade + Warren-truss canopy fascia + observation gallery +
                              stair flight + glowing transit signage + rooftop turbine & dish!
      - `security_station`  : Heavy ribbed bulkhead plinth + corner bumpers + thermal tiles +
                              canted upper security windows + phased radar + sensor mast!
      - `harbor_customs`    : Heavy blast shutters + HVAC louvers + flanged pipe bundles +
                              overhanging Warren-truss gantry hoist + cryo spheres + floodlights!
    """
    rig = LocalMicroRig(mk_cache, col, loc, yaw_deg=yaw_deg, mat_overrides=palette, stats_counter=stats)
    bay = 4.0
    storey_h = 3.6
    wx = nx_bays * bay
    wy = ny_bays * bay
    hx = wx * 0.5
    hy = wy * 0.5
    total_h = storeys * storey_h

    # 1. Opaque recessed dark structural core + illuminated window backing plane (0.65m inset from outer skin!)
    core_mat = palette["mk_steel_dark"]
    rig.add_box_mesh(f"{tag}_Core", (0.0, 0.0, total_h * 0.5 - 0.15), (wx - 0.90, wy - 0.90, total_h + 0.30), core_mat)
    # Recessed glowing interior backplane inset 0.42m behind ballistic windows so commercial floors glow warmly!
    glow_mat = _get_glowing_window_back_mat(biome, warm=(archetype in ("customs_commercial", "transit_pavilion")))
    rig.add_box_mesh(f"{tag}_GlowBack", (0.0, 0.0, total_h * 0.5), (wx - 0.62, wy - 0.62, total_h - 0.65), glow_mat)
    # Watertight roof deck slab & ground plinth apron
    rig.add_box_mesh(f"{tag}_RoofSlab", (0.0, 0.0, total_h - 0.08), (wx - 0.12, wy - 0.12, 0.24), palette["mk_concrete"])
    rig.add_box_mesh(f"{tag}_Plinth", (0.0, 0.0, -0.35), (wx + 0.08, wy + 0.08, 0.70), palette["mk_concrete"])

    # 2. Corner armored bumper piers or I-beam exoskeleton columns on all 4 corners across every storey!
    corner_part = "mk_ibeam_column_4m" if archetype in ("transit_pavilion", "harbor_customs") else "mk_corner_bumper_4m"
    for iz in range(storeys):
        z = iz * storey_h
        for cx, cy, crot in (
            (-hx, -hy,   0.0),
            ( hx, -hy,  90.0),
            ( hx,  hy, 180.0),
            (-hx,  hy, -90.0),
        ):
            rig.stamp(corner_part, (cx, cy, z), rot_deg=(0, 0, crot), scale=(1.0, 1.0, storey_h / 4.0))

    # Helper to stamp a single facade wall face (Front=-Y rot 0, Right=+X rot 90, Back=+Y rot 180, Left=-X rot -90)
    def _build_wall_face(side: str, n_bays: int) -> None:
        side_rot = {"S": 0.0, "E": 90.0, "N": 180.0, "W": -90.0}[side]
        # Only dress full tertiary greebles on front/visible sides for distant blocks; ALL 4 sides for hero blocks!
        is_primary = side in ("S", "E", "W") or detail_tier == "hero"
        for iz in range(storeys):
            z = iz * storey_h
            for bi in range(n_bays):
                offset = -n_bays * bay * 0.5 + (bi + 0.5) * bay
                if side == "S":
                    px, py = offset, -hy
                    nx_out, ny_out = 0.0, -1.0
                elif side == "N":
                    px, py = -offset, hy
                    nx_out, ny_out = 0.0, 1.0
                elif side == "E":
                    px, py = hx, offset
                    nx_out, ny_out = 1.0, 0.0
                else:
                    px, py = -hx, -offset
                    nx_out, ny_out = -1.0, 0.0

                # Choose facade module per archetype + storey + bay index for rich architectural rhythm!
                part = "mk_armor_panel_4m"
                z_off = 0.0
                needs_spandrel = False

                if archetype == "customs_commercial":
                    if iz == 0:
                        if side == "S" and bi in (1, 2):
                            part = "mk_ballistic_window_4m"
                            z_off = 0.50
                            needs_spandrel = True
                        elif bi == 0:
                            part = "mk_blast_shutter_4m"
                            z_off = 0.15
                        else:
                            part = "mk_armor_panel_4m"
                    elif iz == 1:
                        if (bi + iz) % 2 == 0:
                            part = "mk_ballistic_window_4m"
                            z_off = 0.52
                            needs_spandrel = True
                        elif bi == 1 and is_primary:
                            part = "mk_hvac_louver_bay_4m"
                            z_off = 0.58
                            needs_spandrel = True
                        else:
                            part = "mk_armor_panel_4m"
                    else:
                        if bi % 2 == 1 or (n_bays <= 3 and bi == 1):
                            part = "mk_ballistic_window_4m"
                            z_off = 0.52
                            needs_spandrel = True
                        else:
                            part = "mk_armor_panel_4m"

                elif archetype == "transit_pavilion":
                    if iz == 0:
                        part = "mk_ballistic_window_4m" if bi in (1, n_bays - 2) else "mk_armor_panel_4m"
                        if part == "mk_ballistic_window_4m":
                            z_off = 0.50
                            needs_spandrel = True
                    else:
                        part = "mk_ballistic_window_4m" if (bi % 2 == 0 or bi == 1) else "mk_hvac_louver_bay_4m"
                        z_off = 0.52
                        needs_spandrel = True

                elif archetype == "security_station":
                    if iz == 0:
                        part = "mk_ribbed_bulkhead_4m" if bi != 1 else "mk_blast_shutter_4m"
                        z_off = 0.15 if part == "mk_blast_shutter_4m" else 0.0
                    elif iz == storeys - 1:
                        part = "mk_ballistic_window_4m"
                        z_off = 0.52
                        needs_spandrel = True
                    else:
                        part = "mk_armor_panel_4m" if bi % 2 == 0 else "mk_hvac_louver_bay_4m"
                        if part == "mk_hvac_louver_bay_4m":
                            z_off = 0.58
                            needs_spandrel = True

                else:  # harbor_customs
                    if iz == 0:
                        part = "mk_blast_shutter_4m" if (bi % 2 == 0) else "mk_ribbed_bulkhead_4m"
                        z_off = 0.15 if part == "mk_blast_shutter_4m" else 0.0
                    elif iz == 1:
                        part = "mk_hvac_louver_bay_4m" if (bi == 0) else ("mk_ballistic_window_4m" if bi % 2 == 1 else "mk_ribbed_bulkhead_4m")
                        if part in ("mk_ballistic_window_4m", "mk_hvac_louver_bay_4m"):
                            z_off = 0.55
                            needs_spandrel = True
                    else:
                        part = "mk_ballistic_window_4m" if bi % 2 == 0 else "mk_armor_panel_4m"
                        if part == "mk_ballistic_window_4m":
                            z_off = 0.52
                            needs_spandrel = True

                rig.stamp(part, (px, py, z + z_off), rot_deg=(0, 0, side_rot))

                # Crisp spandrel beam + illuminated light cove framing windows/louvers cleanly!
                if needs_spandrel:
                    sp_w = (bay, 0.36, 0.54) if side in ("S", "N") else (0.36, bay, 0.54)
                    rig.add_box_mesh(f"{tag}_SpB_{side}_{iz}_{bi}", (px, py, z + 0.27), sp_w, palette["mk_gunmetal"])
                    rig.add_box_mesh(f"{tag}_SpT_{side}_{iz}_{bi}", (px, py, z + storey_h - 0.24), sp_w, palette["mk_gunmetal"])
                    if is_primary and (iz == storeys - 1 or (side == "S" and iz == 0)):
                        rig.stamp("mk_light_cove_4m", (px + nx_out * 0.26, py + ny_out * 0.26, z + storey_h - 0.22), rot_deg=(0, 0, side_rot))

                # Aerodynamic vertical facade fins between bays on hero & primary faces!
                if is_primary and bi < n_bays - 1 and (archetype in ("customs_commercial", "transit_pavilion", "security_station")):
                    fin_off = -n_bays * bay * 0.5 + (bi + 1) * bay
                    fx, fy = ((fin_off, -hy - 0.12) if side == "S" else
                              (-fin_off, hy + 0.12) if side == "N" else
                              (hx + 0.12, fin_off) if side == "E" else
                              (-hx - 0.12, -fin_off))
                    if iz < storeys and (detail_tier == "hero" or bi == 1):
                        rig.stamp("mk_aero_shroud_fin_4m", (fx, fy, z), rot_deg=(0, 0, side_rot), scale=(1.0, 0.9, storey_h / 4.0))

        # Roofline parapet caps cleanly along the top edge of this face!
        for bi in range(n_bays):
            offset = -n_bays * bay * 0.5 + (bi + 0.5) * bay
            px, py = ((offset, -hy) if side == "S" else
                      (-offset, hy) if side == "N" else
                      (hx, offset) if side == "E" else
                      (-hx, -offset))
            rig.stamp("mk_parapet_cap_4m", (px, py, total_h), rot_deg=(0, 0, side_rot))

    _build_wall_face("S", nx_bays)
    _build_wall_face("N", nx_bays)
    _build_wall_face("E", ny_bays)
    _build_wall_face("W", ny_bays)

    # 3. Hero Facade Attachments: Cantilevered Maintenance Balconies, Pipe Bundles, Holo Signage, Floodlights & Gantries!
    sign_part = "mk_holo_sign_housing" if sign_front == "hangar" else "mk_v4_transit_sign_front"
    if detail_tier == "hero":
        # Front cantilevered maintenance balcony with safety cage ladder!
        if storeys >= 2:
            rig.stamp("mk_maint_balcony_4m", (-bay * 0.5, -hy - 0.18, storey_h), rot_deg=(0, 0, 0.0))
        if storeys >= 3:
            rig.stamp("mk_maint_balcony_4m", (bay * 0.5, -hy - 0.18, storey_h * 2.0), rot_deg=(0, 0, 0.0))
        # Illuminated cantilevered signage housing on front facade!
        rig.stamp(sign_part, (bay * 0.5, -hy - 0.44, storey_h - 0.15), rot_deg=(0, 0, 0.0))
        # Horizontal tri-pipe coolant manifold + vertical conduit risers along side/front!
        rig.stamp("mk_pipe_bundle_4m", (0.0, -hy - 0.36, storey_h * 0.96), rot_deg=(0, 0, 0.0))
        for iz in range(storeys):
            rig.stamp("mk_conduit_riser_4m", (hx + 0.24, -hy + 1.6, iz * storey_h), rot_deg=(0, 0, 90.0), scale=(1.0, 1.0, storey_h / 4.0))
        # Floodlight banks lighting the storefront / apron!
        rig.stamp("mk_floodlight_bank", (-hx + 1.8, -hy - 0.30, total_h + 0.95), rot_deg=(0, 0, 0.0))
        rig.stamp("mk_floodlight_bank", ( hx - 1.8, -hy - 0.30, total_h + 0.95), rot_deg=(0, 0, 0.0))

        # Archetype-specific signature exterior hardware!
        if archetype == "transit_pavilion":
            # Overhanging Warren-truss transit canopy + diagonal blast braces + external stair flight!
            for bi in range(nx_bays):
                ox = -hx + (bi + 0.5) * bay
                rig.stamp("mk_warren_truss_4m", (ox, -hy - 1.65, storey_h + 0.45), rot_deg=(0, 0, 0.0))
                rig.stamp("mk_catwalk_grate_4m", (ox, -hy - 1.05, storey_h + 0.04), rot_deg=(0, 0, 0.0))
                rig.stamp("mk_safety_rail_4m", (ox, -hy - 1.72, storey_h + 0.06), rot_deg=(0, 0, 0.0))
            for bx in (-hx + 0.6, hx - 0.6):
                rig.stamp("mk_ibeam_column_4m", (bx, -hy - 1.65, 0.0), scale=(1.0, 1.0, storey_h / 4.0))
                rig.stamp("mk_diag_blast_brace_4m", (bx, -hy - 0.15, 0.45), rot_deg=(0, 0, 180.0))
            rig.stamp("mk_stair_flight_4m", (hx + 1.15, -hy - 2.6, 0.0), rot_deg=(0, 0, 0.0))

        elif archetype == "harbor_customs":
            # Overhanging bridge-crane Warren truss arm + trolley hoist + switchgear!
            rig.stamp("mk_warren_truss_4m", (0.0, -hy - 1.85, total_h - 0.55), rot_deg=(0, 0, 90.0))
            rig.stamp("mk_gantry_trolley_hoist", (0.0, -hy - 2.45, total_h - 1.15), rot_deg=(0, 0, 90.0))
            rig.stamp("mk_switchgear_box", (-hx + 1.4, -hy - 0.32, 0.0), rot_deg=(0, 0, 0.0))
            rig.stamp("mk_pipe_bundle_4m", (hx + 0.34, 0.0, 2.2), rot_deg=(0, 0, 90.0))

        elif archetype == "security_station":
            rig.stamp("mk_thermal_tile_array", (0.0, -hy - 0.24, storey_h + 1.80), rot_deg=(0, 0, 0.0))
            rig.stamp("mk_switchgear_box", (hx + 0.32, -hy + 2.0, 0.0), rot_deg=(0, 0, 90.0))

    else:
        # Mid-distance district block: crisp signage + balcony + rooftop silhouette hardware!
        if storeys >= 2:
            rig.stamp("mk_maint_balcony_4m", (0.0, -hy - 0.18, storey_h), rot_deg=(0, 0, 0.0))
        rig.stamp(sign_part, (bay * 0.5, -hy - 0.42, storey_h - 0.12), rot_deg=(0, 0, 0.0))

    # 4. Rich Rooftop Silhouette Hardware (Zero Flat Empty Roofs!)
    if archetype == "customs_commercial":
        rig.stamp("mk_comms_dish_assembly", (-hx + 2.8, 0.5, total_h), rot_deg=(0, 0, -22.0))
        rig.stamp("mk_radiator_fin_bank", (hx - 3.2, 0.8, total_h), rot_deg=(0, 0, 0.0))
        rig.stamp("mk_sensor_mast_tall", (0.0, hy - 2.2, total_h), rot_deg=(0, 0, 0.0))
    elif archetype == "transit_pavilion":
        rig.stamp("mk_comms_dish_assembly", (hx - 2.8, -0.5, total_h), rot_deg=(0, 0, 20.0))
        rig.stamp("mk_turbine_exhaust_unit", (-hx + 3.0, 0.5, total_h + 1.15), rot_deg=(90.0, 0, 0))
        rig.stamp("mk_sensor_mast_tall", (-hx + 2.2, hy - 2.0, total_h), rot_deg=(0, 0, 0.0))
    elif archetype == "security_station":
        rig.stamp("mk_phased_radar_panel", (0.0, -0.4, total_h), rot_deg=(0, 0, -16.0))
        rig.stamp("mk_sensor_mast_tall", (-hx + 2.2, hy - 2.2, total_h), rot_deg=(0, 0, 0.0))
        rig.stamp("mk_comms_dish_assembly", (hx - 2.4, hy - 2.2, total_h), rot_deg=(0, 0, 24.0))
    else:  # harbor_customs
        rig.stamp("mk_cryo_sphere_cluster", (-hx + 3.2, 0.4, total_h), rot_deg=(0, 0, 0.0))
        rig.stamp("mk_radiator_fin_bank", (hx - 3.2, 0.6, total_h), rot_deg=(0, 0, 180.0))
        rig.stamp("mk_sensor_mast_tall", (0.0, hy - 1.8, total_h), rot_deg=(0, 0, 0.0))


# ---------------------------------------------------------------------------
# NAVIGABLE STREET-TO-INTERIOR STARPORT SECURITY & TRANSIT CONCOURSE!
# ---------------------------------------------------------------------------
def build_starport_concourse_pavilion(
    mk_cache: dict[str, bpy.types.Mesh],
    col: bpy.types.Collection,
    origin: tuple[float, float, float],
    yaw_deg: float,
    ext_palette: dict[str, bpy.types.Material],
    int_palette: dict[str, bpy.types.Material],
    *,
    stats: dict[str, int] | None = None,
) -> dict[str, Any]:
    """Builds the double-height vaulted Starport Security & Transit Concourse 100% from `micro_kit`!

    Spatial layout in local coordinates (origin at floor center, floor Z=0, ceiling Z=6.4m):
      - Width: 16.0 m (X in [-8.0, +8.0]), Depth: 12.0 m (Y in [-6.0, +6.0]), Height: 6.4 m
      - Front Panoramic Wall (Y = +6.0): 4 bays x 2 tiers of REAL transmissive `mk_ballistic_window_4m`
        looking directly out over the Starport Promenade, parked Wyvern V4.5, and 315 m skyline!
      - Left Entry Wall (X = -8.0): Open navigable `mk_int_bulkhead_frame` (2.4m x 2.8m octagonal door)
        connecting directly off the Starport Promenade + `mk_int_pipe_chase_bay` + `mk_int_access_hatch`!
      - Right Ops Wall (X = +8.0): `mk_armor_panel_4m` + `mk_int_wall_cabinet` + `mk_switchgear_box` +
        overhead `PRT-03 // FLIGHT DEPARTURES` board!
      - Floor: Dark ceramic aerospace tile deck inset with twin walkable `mk_int_grate_trench_4m`
        sub-floor trenches revealing glowing cyan conduits!
      - Vaulted Ceiling: `mk_arch_rib_knee_4m` vaulted arch haunches springing from side pillars +
        `mk_int_ceiling_cassette` coffered bays + suspended `mk_pendant_cage_lamp` fixtures!
      - Interior Tactical Hardware: Twin `mk_int_tactical_console` desks + `PRT-03 // FLIGHT DEPARTURES`
        monitors + 4 sculpted matte `mk_int_ergo_chair` swivel chairs + central `mk_int_holo_pedestal`!
    """
    rig_int = LocalMicroRig(mk_cache, col, origin, yaw_deg=yaw_deg, mat_overrides=int_palette, stats_counter=stats)
    rig_ext = LocalMicroRig(mk_cache, col, origin, yaw_deg=yaw_deg, mat_overrides=ext_palette, stats_counter=stats)

    W, D, H = 16.0, 12.0, 6.40
    hx, hy = W * 0.5, D * 0.5

    # 1. Floor Slab (with recessed channel cutouts via raised deck strips flanking the 2 grate trenches!)
    floor_mat = pbr.get_layered_material(
        "MK4_ConcourseFloorTile", "concrete_brutalist",
        tint=(0.15, 0.18, 0.22), climate="none", climate_amount=0.0,
        wealth=0.92, wear=0.14, uv_scale=0.55, triplanar=True,
        rough_bias=-0.26, metallic_override=0.20, bump_strength=0.28,
    )
    # Main sub-floor plinth beneath trenches (Z = -0.70..-0.38)
    rig_int.add_box_mesh("Concourse_SubFloor", (0.0, 0.0, -0.54), (W + 1.2, D + 1.2, 0.36), int_palette["mk_steel_dark"])
    # Raised polished floor strips around the two Y-running grate trenches at X = -3.6 and X = +3.6!
    for cx, sx in ((-6.1, 3.8), (0.0, 5.95), (6.1, 3.8)):
        rig_int.add_box_mesh(f"Concourse_FloorStrip_{cx:.1f}", (cx, 0.0, -0.18), (sx, D + 0.4, 0.36), floor_mat)
    # Walkable 3D grated sub-floor cable/coolant trenches running cleanly straight toward the panoramic windows!
    for tx in (-3.6, 3.6):
        for ty in (-4.0, 0.0, 4.0):
            rig_int.stamp("mk_int_grate_trench_4m", (tx, ty, 0.005), rot_deg=(0, 0, 90.0))

    # 2. Front Panoramic Window Wall (Y = +6.0, facing outward +Y -> rot 180 deg so exterior -Y faces +Y!)
    # Lower armored sill knee-wall (Z = 0..0.72) + two stacked tiers of transparent `mk_ballistic_window_4m`!
    rig_int.add_box_mesh("Concourse_FrontSill", (0.0, hy, 0.36), (W, 0.56, 0.72), int_palette["mk_gunmetal"])
    rig_int.add_box_mesh("Concourse_FrontMidTransom", (0.0, hy, 3.36), (W, 0.42, 0.16), int_palette["mk_gunmetal"])
    rig_int.add_box_mesh("Concourse_FrontHeader", (0.0, hy, 6.18), (W, 0.62, 0.46), int_palette["mk_armor_hull"])
    for bx in (-6.0, -2.0, 2.0, 6.0):
        # Tier 1 panoramic window (Z = 0.72..3.32) + Tier 2 upper clerestory panoramic window (Z = 3.44..6.04)
        rig_int.stamp("mk_ballistic_window_4m", (bx, hy, 0.72), rot_deg=(0, 0, 180.0))
        rig_int.stamp("mk_ballistic_window_4m", (bx, hy, 3.42), rot_deg=(0, 0, 180.0))
    # Sleek Epic-guide seam-rib pillars framing the panoramic mullions (interior side at Y = hy - 0.25)
    for px in (-8.0, -4.0, 0.0, 4.0, 8.0):
        rig_int.stamp("mk_int_seam_rib_pillar", (px, hy - 0.18, 0.0), rot_deg=(0, 0, 0.0))
        rig_int.stamp("mk_int_seam_rib_pillar", (px, hy - 0.18, 3.0), rot_deg=(0, 0, 0.0), scale=(0.95, 0.95, 0.94))
        # Exterior aerodynamic shroud fins framing the panoramic glass from outside!
        rig_ext.stamp("mk_aero_shroud_fin_4m", (px, hy + 0.25, 0.0), rot_deg=(0, 0, 180.0), scale=(0.95, 0.85, 1.55))

    # 3. Left Wall (X = -8.0): OPEN Navigable `mk_int_bulkhead_frame` Entrance to Promenade + Pipe Chase + Hatch!
    # Bay Y = 0.0 is the OPEN octagonal sliding pressure door connecting seamlessly onto the Starport Promenade!
    rig_int.stamp("mk_int_bulkhead_frame", (-hx, 0.0, 0.0), rot_deg=(0, 0, -90.0))
    rig_int.stamp("mk_armor_panel_4m", (-hx, 0.0, 3.40), rot_deg=(0, 0, -90.0), scale=(1.0, 1.0, 0.85))
    # Flanking bays Y = -4.0 and Y = +4.0
    for by in (-4.0, 4.0):
        rig_int.stamp("mk_armor_panel_4m", (-hx, by, 0.0), rot_deg=(0, 0, -90.0))
        rig_int.stamp("mk_ballistic_window_4m", (-hx, by, 3.50), rot_deg=(0, 0, 90.0))
        rig_int.add_box_mesh(f"Concourse_LTop_{by:.0f}", (-hx, by, 6.22), (0.46, 4.0, 0.36), int_palette["mk_gunmetal"])
    for py in (-6.0, -2.0, 2.0, 6.0):
        rig_int.stamp("mk_int_seam_rib_pillar", (-hx + 0.22, py, 0.0), rot_deg=(0, 0, 90.0))
    # Functional interior wall hardware along Left Wall (clearly visible in mc4_3!)
    rig_int.stamp("mk_int_pipe_chase_bay", (-hx + 0.36, 3.75, 0.15), rot_deg=(0, 0, 90.0))
    rig_int.stamp("mk_int_access_hatch", (-hx + 0.24, -3.75, 0.35), rot_deg=(0, 0, 90.0))
    rig_int.stamp("mk_holo_sign_housing", (-hx + 0.56, 0.0, 3.88), rot_deg=(0, 0, 90.0), scale=0.92)

    # 4. Right Wall (X = +8.0): Armored Cladding + Equipment Lockers + Switchgear + Clerestory Windows!
    for by in (-4.0, 0.0, 4.0):
        rig_int.stamp("mk_armor_panel_4m", (hx, by, 0.0), rot_deg=(0, 0, 90.0))
        rig_int.stamp("mk_ballistic_window_4m", (hx, by, 3.50), rot_deg=(0, 0, -90.0))
        rig_int.add_box_mesh(f"Concourse_RTop_{by:.0f}", (hx, by, 6.22), (0.46, 4.0, 0.36), int_palette["mk_gunmetal"])
    for py in (-6.0, -2.0, 2.0, 6.0):
        rig_int.stamp("mk_int_seam_rib_pillar", (hx - 0.22, py, 0.0), rot_deg=(0, 0, -90.0))
    rig_int.stamp("mk_int_wall_cabinet", (hx - 0.42, 3.55, 0.0), rot_deg=(0, 0, -90.0))
    rig_int.stamp("mk_int_wall_cabinet", (hx - 0.42, 1.45, 0.0), rot_deg=(0, 0, -90.0))
    rig_int.stamp("mk_switchgear_box", (hx - 0.42, -0.55, 0.0), rot_deg=(0, 0, -90.0))
    rig_int.stamp("mk_int_access_hatch", (hx - 0.24, -3.50, 0.35), rot_deg=(0, 0, -90.0))
    rig_int.stamp("mk_v4_transit_sign_front", (hx - 0.56, 2.2, 3.10), rot_deg=(0, 0, -90.0), scale=0.95)

    # 5. Back Wall (Y = -6.0, behind camera — sealed so lighting bounces realistically with zero sky leaks!)
    for bx in (-6.0, -2.0, 2.0, 6.0):
        rig_int.stamp("mk_armor_panel_4m", (bx, -hy, 0.0), rot_deg=(0, 0, 180.0))
        rig_int.stamp("mk_armor_panel_4m", (bx, -hy, 3.0), rot_deg=(0, 0, 180.0), scale=(1.0, 1.0, 0.95))

    # 6. Vaulted Structural Arch Ribs (`mk_arch_rib_knee_4m`) + Coffered Ceiling (`mk_int_ceiling_cassette`)!
    for ay in (-2.0, 2.0, 5.4):
        # Left & right curved vaulted arch haunches springing from Z=2.60 up into the Z=6.34 ceiling!
        rig_int.stamp("mk_arch_rib_knee_4m", (-hx + 0.35, ay, 2.60), rot_deg=(0, 0, 0.0), scale=(1.45, 1.0, 1.0))
        rig_int.stamp("mk_arch_rib_knee_4m", ( hx - 0.35, ay, 2.60), rot_deg=(0, 0, 180.0), scale=(1.45, 1.0, 1.0))
    # Full 4x3 grid of acoustic-ribbed coffered ceiling cassettes overhead (Z = 6.36 m)
    for cx in (-6.0, -2.0, 2.0, 6.0):
        for cy in (-4.0, 0.0, 4.0):
            rig_int.stamp("mk_int_ceiling_cassette", (cx, cy, H))
    # Suspended industrial wire-cage pendant lamps hanging cleanly over the workstation zones!
    for px, py in ((-4.6, 2.4), (4.6, 2.4), (-4.6, -1.6), (4.6, -1.6)):
        rig_int.stamp("mk_pendant_cage_lamp", (px, py, H - 0.04), scale=1.18)
    # Recessed indirect light coves framing the left & right wall cornices
    for cy in (-4.0, 0.0, 4.0):
        rig_int.stamp("mk_light_cove_4m", (-hx + 0.55, cy, 3.35), rot_deg=(0, 0, 90.0))
        rig_int.stamp("mk_light_cove_4m", ( hx - 0.55, cy, 3.35), rot_deg=(0, 0, -90.0))

    # 7. Exterior Roof Parapet Caps + Rooftop Comms/Radar/Floodlights (so the Concourse looks EPIC from outside too!)
    rig_ext.add_box_mesh("Concourse_RoofCap", (0.0, 0.0, H + 0.42), (W + 0.3, D + 0.3, 0.32), ext_palette["mk_concrete"])
    for bx in (-6.0, -2.0, 2.0, 6.0):
        rig_ext.stamp("mk_parapet_cap_4m", (bx,  hy, H + 0.56), rot_deg=(0, 0, 180.0))
        rig_ext.stamp("mk_parapet_cap_4m", (bx, -hy, H + 0.56), rot_deg=(0, 0, 0.0))
    for by in (-4.0, 0.0, 4.0):
        rig_ext.stamp("mk_parapet_cap_4m", (-hx, by, H + 0.56), rot_deg=(0, 0, -90.0))
        rig_ext.stamp("mk_parapet_cap_4m", ( hx, by, H + 0.56), rot_deg=(0, 0,  90.0))
    rig_ext.stamp("mk_comms_dish_assembly", (-5.2, -3.2, H + 0.56), rot_deg=(0, 0, 165.0))
    rig_ext.stamp("mk_phased_radar_panel", ( 5.2, -3.2, H + 0.56), rot_deg=(0, 0, 195.0))
    rig_ext.stamp("mk_sensor_mast_tall", (0.0, -4.4, H + 0.56), rot_deg=(0, 0, 0.0))
    rig_ext.stamp("mk_floodlight_bank", (-5.6, hy + 0.15, H + 1.45), rot_deg=(0, 0, 180.0))
    rig_ext.stamp("mk_floodlight_bank", ( 5.6, hy + 0.15, H + 1.45), rot_deg=(0, 0, 180.0))

    # 8. HERO CONCOURSE INTERIOR HARDWARE (Framed for `mc4_3_microkit_concourse_interior.jpg`!)
    # Suspended overhead PRT-03 // FLIGHT DEPARTURES departure boards tucked cleanly outward so upper panoramic view of towers is wide open!
    rig_int.stamp("mk_v4_departure_board", (-4.45, 3.85, 4.65), rot_deg=(0, 0, -18.0), scale=1.02)
    rig_int.stamp("mk_v4_departure_board", ( 4.45, 3.85, 4.65), rot_deg=(0, 0,  18.0), scale=1.02)

    # Left Security & Flight-Dispatch Workstation (`mk_int_tactical_console` angled slightly so camera sees its 3 glowing OLEDs!)
    rig_int.stamp("mk_int_tactical_console", (-2.75, 1.45, 0.0), rot_deg=(0, 0, -28.0))
    # Crisp PRT-03 // FLIGHT DEPARTURES auxiliary monitor mounted cleanly on the left console wing facing the camera!
    rig_int.stamp("mk_v4_prt03_desk_monitor", (-1.62, 1.85, 1.24), rot_deg=(-8.0, 0, -22.0), scale=0.92)
    # Sculpted matte ergonomic swivel chairs (rotated so operator faces console & contoured backrest/cushions catch light!)
    rig_int.stamp("mk_int_ergo_chair", (-2.35, 0.45, 0.0), rot_deg=(0, 0, 156.0))
    rig_int.stamp("mk_int_ergo_chair", (-4.05, 1.30, 0.0), rot_deg=(0, 0, 128.0))

    # Right Customs & Boarding Workstation (`mk_int_tactical_console` + sculpted ergonomic chair + PRT-03 screen!)
    rig_int.stamp("mk_int_tactical_console", (3.05, 1.65, 0.0), rot_deg=(0, 0, 26.0))
    rig_int.stamp("mk_v4_prt03_desk_monitor", (1.88, 1.98, 1.24), rot_deg=(-8.0, 0, 20.0), scale=0.92)
    rig_int.stamp("mk_int_ergo_chair", (2.68, 0.62, 0.0), rot_deg=(0, 0, -158.0))

    # Center-Foreground Octagonal Holographic Waypoint Pedestal (`mk_int_holo_pedestal`, rotated 180 deg so PRT-03 faces camera!)
    rig_int.stamp("mk_int_holo_pedestal", (0.15, -0.55, 0.0), rot_deg=(0, 0, 180.0))
    # Low safety curb & bollard accents framing the panoramic window observation ledge
    for bx in (-4.0, 0.0, 4.0):
        rig_int.stamp("mk_safety_rail_4m", (bx, hy - 0.68, 0.0), rot_deg=(0, 0, 0.0), scale=(0.94, 0.85, 0.88))

    return {
        "concourse_origin": origin,
        "concourse_yaw_deg": yaw_deg,
        "camera_eye": rig_int.to_world(-0.35, -4.65, 1.98),
        "camera_target": rig_int.to_world(0.45, 24.0, 6.2),
        "rig_int": rig_int,
    }


# ---------------------------------------------------------------------------
# HYPER-DETAILED `micro_kit` STARPORT TRANSIT PROMENADE & OVERHEAD TRUSS SKYWALKS
# ---------------------------------------------------------------------------
def build_vesper_starport_promenade(
    mk_cache: dict[str, bpy.types.Mesh],
    col: bpy.types.Collection,
    palettes: dict[str, dict[str, bpy.types.Material]],
    *,
    stats: dict[str, int] | None = None,
) -> None:
    """Builds the walkable ground-level Starport Plaza & Transit Promenade along the Western & Northern
    starport perimeter (X in [-50..-37], Y in [-72..-14] & North apron promenade Y in [-24..-14]).

    Packed with close-up `micro_kit` bolt/flange/louver detail for `mc4_2_eyelevel_starport_promenade.jpg`!
    """
    pal_civic = palettes["vesper_civic"]
    pal_cust = palettes["vesper_customs"]
    pal_slate = palettes["vesper_slate"]
    rig = LocalMicroRig(mk_cache, col, (0.0, 0.0, 0.0), yaw_deg=0.0, mat_overrides=pal_civic, stats_counter=stats)

    # 1. Walkable Raised Granite/Concrete Transit Promenade Sidewalk Deck (Z = 0.0..0.25 m)
    prom_mat = pbr.get_layered_material(
        "MK4_PromenadeDeckStone", "concrete_brutalist",
        tint=(0.46, 0.50, 0.56), climate="arctic", climate_amount=0.22,
        wealth=0.88, wear=0.22, uv_scale=0.35, triplanar=True,
        rough_bias=-0.06, metallic_override=0.05, bump_strength=0.65,
    )
    # West Promenade Boulevard (X = -51..-36.5, Y = -76..-12)
    rig.add_box_mesh("Vesper_WestPromenadeDeck", (-43.8, -44.0, 0.125), (14.6, 64.0, 0.25), prom_mat)
    # North Starport Concourse Apron Promenade (X = -46..+66, Y = -22..-10)
    rig.add_box_mesh("Vesper_NorthPromenadeDeck", (10.0, -16.0, 0.125), (112.0, 12.0, 0.25), prom_mat)
    # East Promenade Edge (X = +36.5..+51, Y = -72..-14)
    rig.add_box_mesh("Vesper_EastPromenadeDeck", (43.8, -43.0, 0.125), (14.6, 58.0, 0.25), prom_mat)

    # 2. Recessed 3D Grated Promenade Cable Trenches running cleanly down the West Promenade!
    for ty in range(-62, -16, 4):
        rig.stamp("mk_int_grate_trench_4m", (-44.8, float(ty), 0.255), rot_deg=(0, 0, 90.0), mat_overrides=pal_cust)

    # 3. Continuous Armored Apron Edge Curbs (`mk_deck_curb_edge_4m`), Cyan Safety Rails (`mk_safety_rail_4m`) & Strobe Bollards!
    for py in range(-66, -18, 4):
        # East edge of West Promenade facing +X onto the active Starport Apron & Wyvern!
        rig.stamp("mk_deck_curb_edge_4m", (-36.5, float(py), 0.08), rot_deg=(0, 0, 90.0), mat_overrides=pal_cust)
        # Keep pedestrian boarding gap open near Y = -44 (opposite Wyvern ramp!)
        if abs(py - (-44)) > 3:
            rig.stamp("mk_safety_rail_4m", (-37.1, float(py), 0.25), rot_deg=(0, 0, 90.0), mat_overrides=pal_civic)
        if py % 8 == 0:
            rig.stamp("mk_deck_strobe_bollard", (-35.6, float(py), 0.08), rot_deg=(0, 0, 0.0), mat_overrides=pal_cust)

    # North promenade perimeter railing & curbs along Y = -22
    for px in range(-32, 36, 4):
        if abs(px) > 6:  # Keep Grand Central Dome central axis open!
            rig.stamp("mk_deck_curb_edge_4m", (float(px), -22.2, 0.08), rot_deg=(0, 0, 0.0), mat_overrides=pal_cust)
            rig.stamp("mk_safety_rail_4m", (float(px), -21.6, 0.25), rot_deg=(0, 0, 0.0), mat_overrides=pal_civic)

    # Flush Runway Taxiway Guide Strips & Recessed Mag-Lock Anchor Pits on the Starport Apron!
    for tx, ty, rot in (
        (-28.0, -54.0, 45.0), (-24.0, -50.0, 45.0), (-14.0, -40.0, 45.0),
        (-30.0, -44.0,  0.0), (-12.0, -56.0, 90.0), (  0.0, -56.0, 90.0),
        ( 22.0, -48.0,  0.0), ( 34.0, -34.0, 90.0),
    ):
        rig.stamp("mk_taxiway_guide_strip", (tx, ty, 0.08), rot_deg=(0, 0, rot), mat_overrides=pal_cust)
    for mx, my in ((-22.0, -45.0), (34.0, -48.0), (0.0, -64.0)):
        rig.stamp("mk_maglock_deck_pit", (mx, my, 0.10), rot_deg=(0, 0, 22.5), mat_overrides=pal_slate)

    # 4. TWO DRAMATIC OVERHEAD BOLTED WARREN-TRUSS SKY-WALKWAY GANTRIES spanning right over the West Promenade!
    # Gantry 1 at Y = -49.5 (foreground hero frame in `mc4_2` — displays crisp `HANGAR BAY 01`!)
    # Gantry 2 at Y = -33.5 (midground hero frame in `mc4_2` — displays crisp `SECTOR 07 TRANSIT`!)
    for gi, (gy, sign_id, pal_g) in enumerate((
        (-49.5, "mk_holo_sign_housing",     pal_cust),
        (-33.5, "mk_v4_transit_sign_front", pal_civic),
    )):
        # Heavy I-beam support piers + armored collar bands + gusset node hubs + diagonal blast braces!
        for px, b_rot in ((-48.8, 90.0), (-37.6, -90.0)):
            rig.stamp("mk_ibeam_column_4m", (px, gy, 0.25), rot_deg=(0, 0, 0.0), scale=(1.0, 1.0, 1.35), mat_overrides=pal_g)
            rig.stamp("mk_column_collar_band", (px, gy, 2.75), rot_deg=(0, 0, 0.0), mat_overrides=pal_g)
            rig.stamp("mk_gusset_node_cluster", (px, gy, 5.65), rot_deg=(0, 0, 0.0), mat_overrides=pal_g)
            rig.stamp("mk_diag_blast_brace_4m", (px, gy, 2.55), rot_deg=(0, 0, b_rot), scale=0.88, mat_overrides=pal_g)
        # Overhead 12m bolted Warren truss bridge spanning X = -49..-37 at Z = 5.65 m!
        for tx in (-47.2, -43.2, -39.2):
            rig.stamp("mk_warren_truss_4m", (tx, gy, 5.65), rot_deg=(0, 0, 0.0), mat_overrides=pal_g)
            rig.stamp("mk_catwalk_grate_4m", (tx, gy, 6.26), rot_deg=(0, 0, 0.0), mat_overrides=pal_g)
            rig.stamp("mk_safety_rail_4m", (tx, gy - 0.65, 6.28), rot_deg=(0, 0, 0.0), mat_overrides=pal_civic)
            rig.stamp("mk_safety_rail_4m", (tx, gy + 0.65, 6.28), rot_deg=(0, 0, 180.0), mat_overrides=pal_civic)
            rig.stamp("mk_pipe_bundle_4m", (tx, gy + 0.55, 5.15), rot_deg=(0, 0, 0.0), mat_overrides=pal_slate)
        # Crisp illuminated cantilevered Signage Housing (`HANGAR BAY 01` / `SECTOR 07 TRANSIT`) facing -Y toward camera!
        rig.stamp(sign_id, (-43.2, gy - 0.72, 4.95), rot_deg=(0, 0, 0.0), scale=1.18, mat_overrides=pal_g)
        # Quad-LED wire-caged Floodlight Banks atop the gantry piers illuminating the promenade & Wyvern!
        rig.stamp("mk_floodlight_bank", (-37.6, gy - 0.35, 6.32), rot_deg=(0, 0, 46.0), scale=1.08, mat_overrides=pal_civic)
        rig.stamp("mk_floodlight_bank", (-47.6, gy + 0.15, 6.32), rot_deg=(0, 0, -32.0), scale=1.02, mat_overrides=pal_civic)
        # Cantilevered docking approach laser beacon arm jutting out over the starport apron!
        rig.stamp("mk_laser_beacon_arm", (-37.1, gy, 5.25), rot_deg=(0, 0, 90.0), mat_overrides=pal_civic)
        # Suspended wire-cage industrial pendant lamps hanging under the skywalk!
        for lx in (-45.6, -40.8):
            rig.stamp("mk_pendant_cage_lamp", (lx, gy, 5.10), scale=1.05, mat_overrides=pal_g)

    # 5. Open-Riser Aerospace Staircase climbing cleanly from the West Promenade up to the 2nd-floor Customs Gallery!
    rig.stamp("mk_stair_flight_4m", (-48.2, -57.2, 0.25), rot_deg=(0, 0, 0.0), mat_overrides=pal_cust)
    rig.stamp("mk_catwalk_grate_4m", (-48.6, -52.8, 3.85), rot_deg=(0, 0, 90.0), mat_overrides=pal_cust)
    rig.stamp("mk_safety_rail_4m", (-47.9, -52.8, 3.87), rot_deg=(0, 0, 90.0), mat_overrides=pal_civic)
    # Street-level promenade electrical switchgear & apron floodlight stanchions
    rig.stamp("mk_switchgear_box", (-49.2, -59.6, 0.25), rot_deg=(0, 0, 90.0), mat_overrides=pal_slate)
    rig.stamp("mk_floodlight_bank", (-37.6, -57.5, 0.25), rot_deg=(0, 0, 58.0), scale=1.05, mat_overrides=pal_civic)
    rig.stamp("mk_floodlight_bank", (-37.6, -24.5, 0.25), rot_deg=(0, 0, 125.0), scale=1.05, mat_overrides=pal_civic)
    # Apron-side comms dish & radar telemetry station overlooking pad W
    rig.stamp("mk_comms_dish_assembly", (-39.0, -21.5, 0.25), rot_deg=(0, 0, 35.0), mat_overrides=pal_civic)


# ---------------------------------------------------------------------------
# SCENE A: VESPER NEW HIGHSPIRE v4 (SEAMLESS STREET-TO-SKYLINE MEGACITY!)
# ---------------------------------------------------------------------------
def compose_vesper_megacity_v4(
    scene: bpy.types.Scene,
    mc3_cache: mc3_comp.Mc3ComponentCache,
    mk_cache: dict[str, bpy.types.Mesh],
    palettes: dict[str, dict[str, bpy.types.Material]],
) -> dict[str, Any]:
    """Composes Vesper New Highspire v4 combining 100% `micro_kit` streetscape + navigable concourse
    with all 18 varied 125-315 m `megacity_v3` skyscrapers, viaduct, Grand Dome & sculpted Wyvern V4.5!
    """
    col = bpy.data.collections.new("VesperMegacityV4")
    scene.collection.children.link(col)
    biome = "vesper"
    stats: dict[str, int] = {"mk_instances": 0, "mk_blocks": 0}

    # 1. Epic 1.8km Glacial Alpine Mountain Range + Drifting Valley Mist Sheets
    mc3_comp.build_vesper_alpine_terrain(col)
    mc3_comp.add_drifting_mist_deck(
        col, z_height=-24.0, span_x=1300.0, span_y=850.0, center_y=60.0,
        color=(0.66, 0.80, 0.94), alpha_max=0.28, name="VesperV4ValleyMistLow",
    )
    mc3_comp.add_drifting_mist_deck(
        col, z_height=48.0, span_x=1500.0, span_y=620.0, center_y=360.0,
        color=(0.76, 0.86, 0.96), alpha_max=0.20, name="VesperV4MountainMistMid",
    )

    # 2. Colossal 360m Elevated Maglev Viaduct sweeping across the snowy foreground valley on 48m piers!
    mc3_comp.build_mega_viaduct_line(mc3_cache, col, (-210.0, -124.0, 4.0), (210.0, -104.0, 4.0), biome=biome, pier_every=2)
    mc3_comp.build_mega_viaduct_line(mc3_cache, col, (180.0, -106.0, 4.0), (228.0, 120.0, 10.0), biome=biome, pier_every=2, add_train_streaks=False)

    # 3. Sprawling Multi-Pad Starport Apron (160m x 64m) + 2 Sweeping Cantilevered Docking Piers!
    for ix, ax in enumerate((-64.0, -32.0, 0.0, 32.0, 64.0)):
        for iy, ay in enumerate((-64.0, -32.0)):
            mc3_cache.place(
                col, "mc3_starport_apron_32m", (ax, ay, 0.0),
                rot_deg=(0, 0, 90.0 * ((ix + iy) % 4)), biome=biome, label=f"ApronV4_{ix}_{iy}",
            )
    # Keep West cantilevered dock arm cleanly outside the Concourse Pavilion footprint!
    mc3_cache.place(col, "mc3_cantilever_dock_arm_32m", (-68.0, -82.0, 0.0), rot_deg=(0, 0, 0.0), biome=biome, label="DockArmV4_W")
    mc3_cache.place(col, "mc3_cantilever_dock_arm_32m", ( 48.0, -80.0, 0.0), rot_deg=(0, 0, 0.0), biome=biome, label="DockArmV4_E")

    # 4. Grand Vaulted Arched Transit Station Dome anchoring the North-Center of the Starport Apron!
    mc3_cache.place(
        col, "mc3_plaza_transit_dome_24m", (8.0, -4.0, 0.0), rot_deg=(0, 0, 0.0),
        scale=(1.25, 1.25, 1.25), biome=biome, variant="ivory_civic", label="GrandCentralDomeV4",
    )

    # 5. Flanking Starport Cargo Hangars & Atmospheric Condenser Towers
    for hy in (-66.0, -40.0, -14.0):
        mc3_cache.place(col, "mc3_cargo_hangar_row_24m", (-102.0, hy, 0.0), rot_deg=(0, 0, -90.0), biome=biome, variant="brutalist_slate")
        mc3_cache.place(col, "mc3_cargo_hangar_row_24m", ( 102.0, hy, 0.0), rot_deg=(0, 0,  90.0), biome=biome, variant="brutalist_slate")
    mc3_cache.place(col, "mc3_atmo_condenser_tower_24m", (-130.0, -76.0, -2.0), scale=(1.2, 1.2, 1.3), biome=biome)
    mc3_cache.place(col, "mc3_atmo_condenser_tower_24m", ( 130.0, -76.0, -2.0), scale=(1.2, 1.2, 1.3), biome=biome)

    # 6. Real Sculpted 171k-tri Wyvern V4.5 Starships Parked on Apron & Dock Arms!
    # Hero Wyvern positioned right inside the wide open panoramic window pane of `mc4_3` AND hero midground of `mc4_2`!
    mc3_cache.place_wyvern_ship(col, (-23.0, -47.0, 0.13), yaw_deg=-26.0, scale=1.0, grounded=True, label="WyvernV4_HeroPad")
    mc3_cache.place_wyvern_ship(col, (  8.0, -64.0, 0.13), yaw_deg= 28.0, scale=1.0, grounded=True, label="WyvernV4_PadC")
    mc3_cache.place_wyvern_ship(col, ( 34.0, -48.0, 0.13), yaw_deg=142.0, scale=1.0, grounded=True, label="WyvernV4_PadE")
    mc3_cache.place_wyvern_ship(col, ( 48.0, -96.0, 0.14), yaw_deg=-14.0, scale=1.0, grounded=True, label="WyvernV4_DockArm")
    mc3_cache.place_wyvern_ship(col, (-78.0, -96.0, 44.0), yaw_deg= 22.0, pitch_deg=11.0, roll_deg=-14.0, scale=1.0, grounded=False, label="WyvernV4_Depart")

    # 7. HYPER-DETAILED `micro_kit` STARPORT PROMENADE & OVERHEAD TRUSS SKYWALKS (`mc4_2` Stage!)
    build_vesper_starport_promenade(mk_cache, col, palettes, stats=stats)

    # 8. NAVIGABLE DOUBLE-HEIGHT `micro_kit` STARPORT SECURITY & TRANSIT CONCOURSE (`mc4_3` Stage!)
    # Positioned at (-54.5, -71.0, 0.25), yaw=-36 deg — 100% clear of all apron corner pylons (nearest corner
    # at (-48,-80) is at local X=+10.7m, completely outside!) with panoramic windows aimed straight at the
    # docked Hero Wyvern at (-23, -47) AND the 170-315 m Vesper skyscrapers rising right behind it!
    concourse_info = build_starport_concourse_pavilion(
        mk_cache, col,
        origin=(-54.5, -71.0, 0.25),
        yaw_deg=-36.0,
        ext_palette=palettes["vesper_civic"],
        int_palette=palettes["vesper_concourse_int"],
        stats=stats,
    )

    # 9. 100% `micro_kit`-ASSEMBLED LOW-RISE COMMERCIAL / CUSTOMS / SECURITY DISTRICT BLOCKS!
    # ZERO `mc3_lowrise_district_block_16m` filler boxes anywhere in Vesper v4!
    vesper_pal_cycle = (
        palettes["vesper_civic"],
        palettes["vesper_customs"],
        palettes["vesper_slate"],
        palettes["vesper_warm"],
    )

    # 9a. HERO PROMENADE & APRON-FRONT `micro_kit` BLOCKS (Full tertiary detail: balconies, louvers, pipes, floodlights, signage!)
    hero_blocks = [
        # West Promenade Commercial & Customs Row (front faces +X directly onto the Starport Promenade!)
        ("customs_commercial", (-56.5, -52.0, 0.25),  90.0, 3, 4, 3, 1, "hangar"),
        ("transit_pavilion",   (-56.5, -34.0, 0.25),  90.0, 3, 4, 3, 0, "transit"),
        ("security_station",   (-56.5, -16.0, 0.25),  90.0, 4, 3, 3, 2, "hangar"),
        # North Plaza Customs & Commercial Blocks flanking the Grand Central Transit Dome (facing -Y onto apron!)
        ("customs_commercial", (-24.0,  -6.0, 0.00),   0.0, 3, 4, 3, 0, "transit"),
        ("security_station",   ( 36.0,  -6.0, 0.00),   0.0, 3, 3, 3, 1, "hangar"),
        ("customs_commercial", ( 56.0,  -6.0, 0.00),   0.0, 4, 4, 3, 3, "transit"),
        # East Apron-Edge Customs & Cargo Depot Row (facing -X onto apron!)
        ("harbor_customs",     ( 58.0, -28.0, 0.25), -90.0, 3, 4, 3, 1, "hangar"),
        ("customs_commercial", ( 58.0, -48.0, 0.25), -90.0, 3, 4, 3, 2, "transit"),
        ("transit_pavilion",   ( 58.0, -68.0, 0.25), -90.0, 2, 4, 3, 0, "hangar"),
    ]
    for bi, (arch, bloc, byaw, st, nx, ny, pidx, sgn) in enumerate(hero_blocks):
        build_mk_lowrise_block(
            mk_cache, col, arch, bloc, byaw, vesper_pal_cycle[pidx % len(vesper_pal_cycle)],
            biome=biome, storeys=st, nx_bays=nx, ny_bays=ny, detail_tier="hero",
            sign_front=sgn, stats=stats, tag=f"VesperHeroMk_{bi}",
        )
        stats["mk_blocks"] += 1

    # 9b. SPRAWLING MID-DISTRICT `micro_kit` URBAN FABRIC (Replaces EVERY single old low-rise filler box!)
    district_blocks = [
        # West sprawling urban district (visible in wide hero shot mc4_1!)
        ("customs_commercial", (-194.0, -52.0, 0.0),   0.0, 3, 4, 3, 0),
        ("harbor_customs",     (-168.0, -50.0, 0.0),   0.0, 3, 4, 3, 1),
        ("security_station",   (-142.0, -48.0, 0.0),   0.0, 4, 3, 3, 2),
        ("transit_pavilion",   (-196.0, -20.0, 0.0),  90.0, 3, 4, 3, 3),
        ("customs_commercial", (-168.0, -18.0, 0.0),   0.0, 4, 4, 3, 0),
        ("harbor_customs",     (-140.0, -16.0, 0.0),  90.0, 3, 4, 3, 1),
        ("customs_commercial", (-208.0,  16.0, 0.0),   0.0, 4, 4, 3, 2),
        ("security_station",   (-178.0,  20.0, 0.0),   0.0, 4, 3, 3, 3),
        ("customs_commercial", (-148.0,  22.0, 0.0),   0.0, 3, 4, 3, 0),
        ("transit_pavilion",   (-122.0,  20.0, 0.0),   0.0, 3, 4, 3, 1),
        ("harbor_customs",     (-180.0,  62.0, 0.0),   0.0, 4, 4, 3, 2),
        ("customs_commercial", (-148.0,  66.0, 0.0),  90.0, 4, 4, 3, 3),
        # Central avenues bridging between Starport & Megatowers
        ("security_station",   ( -76.0,  14.0, 0.0),   0.0, 4, 3, 3, 2),
        ("customs_commercial", ( -20.0,  42.0, 0.0),   0.0, 4, 4, 3, 0),
        ("transit_pavilion",   (  18.0,  50.0, 0.0),   0.0, 3, 4, 3, 1),
        ("security_station",   (  74.0,  14.0, 0.0),   0.0, 4, 3, 3, 3),
        # East sprawling urban district (visible in wide hero shot mc4_1!)
        ("security_station",   ( 142.0, -48.0, 0.0),   0.0, 4, 3, 3, 1),
        ("harbor_customs",     ( 168.0, -50.0, 0.0),   0.0, 3, 4, 3, 2),
        ("customs_commercial", ( 194.0, -52.0, 0.0),   0.0, 3, 4, 3, 0),
        ("harbor_customs",     ( 140.0, -16.0, 0.0), -90.0, 3, 4, 3, 3),
        ("customs_commercial", ( 168.0, -18.0, 0.0),   0.0, 4, 4, 3, 0),
        ("transit_pavilion",   ( 196.0, -20.0, 0.0), -90.0, 3, 4, 3, 1),
        ("transit_pavilion",   ( 124.0,  22.0, 0.0),   0.0, 3, 4, 3, 2),
        ("customs_commercial", ( 152.0,  22.0, 0.0),   0.0, 3, 4, 3, 3),
        ("security_station",   ( 182.0,  18.0, 0.0),   0.0, 4, 3, 3, 0),
        ("customs_commercial", ( 208.0,  16.0, 0.0),   0.0, 4, 4, 3, 1),
        ("harbor_customs",     ( 152.0,  64.0, 0.0),   0.0, 4, 4, 3, 2),
        ("customs_commercial", ( 184.0,  60.0, 0.0), -90.0, 4, 4, 3, 3),
    ]
    for bi, (arch, bloc, byaw, st, nx, ny, pidx) in enumerate(district_blocks):
        build_mk_lowrise_block(
            mk_cache, col, arch, bloc, byaw, vesper_pal_cycle[pidx % len(vesper_pal_cycle)],
            biome=biome, storeys=st, nx_bays=nx, ny_bays=ny, detail_tier="district",
            sign_front=("hangar" if bi % 2 == 0 else "transit"), stats=stats, tag=f"VesperDistMk_{bi}",
        )
        stats["mk_blocks"] += 1

    # 10. ALL 18 VARIED 125-315 m `megacity_v3` SKYSCRAPERS RISING DIRECTLY ABOVE THE `micro_kit` STREETSCAPE!
    tower_specs = [
        # HERO CENTRAL SKYLINE SPINE
        ("arcology_ziggurat",    -14.0,  112.0, 0.0, 312.0,   0.0, "brutalist_slate", 0, "HeroArcology"),
        ("twin_blade_spire",      52.0,   92.0, 0.0, 268.0,  12.0, "ivory_civic",     2, "FinancialTwinBlade"),
        ("cantilever_corp",      -68.0,   68.0, 0.0, 232.0,  -8.0, "obsidian_corp",   1, "AeroCantilever"),
        ("biodome_civic",         34.0,   38.0, 0.0, 196.0,   0.0, "ivory_civic",     0, "ConservatoryDome"),
        ("skyport_ops",          -48.0,   24.0, 0.0, 168.0,   6.0, "glacier_teal",    3, "SkyportOpsTower"),

        # MID-DEPTH FLANKING HERO TOWERS
        ("twin_blade_spire",    -116.0,  118.0, 0.0, 244.0, -15.0, "warm_bronze",     0, "WestSpire"),
        ("cantilever_corp",      108.0,   74.0, 0.0, 218.0, 165.0, "glacier_teal",    0, "EastCantilever"),
        ("biodome_civic",       -112.0,   42.0, 0.0, 174.0,  18.0, "default",         1, "WestBioDome"),
        ("stepped_terrace_slab",  94.0,   20.0, 0.0, 148.0,  -6.0, "ivory_civic",     2, "EastTerraceSlab"),
        ("stepped_terrace_slab", -158.0,  86.0, 0.0, 162.0,  14.0, "warm_bronze",     3, "FarWestTerrace"),
        ("skyport_ops",          156.0,  104.0, 0.0, 178.0, -12.0, "obsidian_corp",   1, "FarEastOps"),
        ("atmo_monolith",       -192.0,   44.0, 0.0, 142.0,   0.0, "brutalist_slate", 0, "WestAtmoTower"),
        ("atmo_monolith",        194.0,   52.0, 0.0, 148.0,  90.0, "brutalist_slate", 0, "EastAtmoTower"),

        # DEEP BACKGROUND MEGASCALE SKYLINE
        ("arcology_ziggurat",     92.0,  178.0, 0.0, 286.0,  10.0, "obsidian_corp",   2, "BackArcologyE"),
        ("cantilever_corp",      -84.0,  184.0, 0.0, 254.0, -14.0, "ivory_civic",     0, "BackWingW"),
        ("twin_blade_spire",       6.0,  196.0, 0.0, 276.0,   0.0, "glacier_teal",    1, "BackSpireC"),
        ("biodome_civic",       -156.0,  164.0, 0.0, 198.0,   0.0, "warm_bronze",     3, "BackBioW"),
        ("stepped_terrace_slab", 168.0,  168.0, 0.0, 184.0,  12.0, "brutalist_slate", 0, "BackTerraceE"),
    ]
    heights: dict[str, float] = {}
    for arch, tx, ty, bz, th, yaw, var, b_idx, tag in tower_specs:
        heights[tag] = mc3_comp.build_megatower(
            mc3_cache, col, arch, tx, ty, bz, th, yaw_deg=yaw,
            biome=biome, variant=var, billboard_idx=b_idx, tag=tag,
        )

    # 11. High-Altitude Panoramic Skybridges linking the skyscrapers!
    for (x0, y0), (x1, y1), sz in (
        ((-14.0, 112.0), ( 52.0,  92.0), 118.0),
        ((-14.0, 112.0), (-68.0,  68.0),  86.0),
        ((-48.0,  24.0), ( 34.0,  38.0),  68.0),
        (( 34.0,  38.0), ( 94.0,  20.0),  54.0),
        (( 52.0,  92.0), (108.0,  74.0), 104.0),
        ((-68.0,  68.0), (-112.0, 42.0),  92.0),
    ):
        dist = math.hypot(x1 - x0, y1 - y0)
        yaw = math.degrees(math.atan2(y1 - y0, x1 - x0))
        mc3_cache.place(
            col, "mc3_skybridge_truss_24m", (0.5 * (x0 + x1), 0.5 * (y0 + y1), sz),
            rot_deg=(0, 0, yaw), scale=(max(0.85, (dist - 16.0) / 24.0), 1.0, 1.0), biome=biome,
        )

    return {
        "scene": "vesper_megacity_v4",
        "towers": len(tower_specs),
        "max_height_m": round(max(heights.values()), 1),
        "mk_lowrise_blocks": stats["mk_blocks"],
        "mk_part_instances": stats["mk_instances"],
        "concourse": concourse_info,
    }


# ---------------------------------------------------------------------------
# SCENE B: ARDEN PORT MERIDIAN COASTAL TWILIGHT v4 (`micro_kit` WATERFRONT DOCKS!)
# ---------------------------------------------------------------------------
def compose_arden_twilight_harbor_v4(
    scene: bpy.types.Scene,
    mc3_cache: mc3_comp.Mc3ComponentCache,
    mk_cache: dict[str, bpy.types.Mesh],
    palettes: dict[str, dict[str, bpy.types.Material]],
) -> dict[str, Any]:
    """Composes Arden Port Meridian Coastal Twilight v4 with 100% `micro_kit` glowing waterfront
    customs docks, harbor commercial blocks, crane gantries, rain-slicked promenades & 17 skyscrapers!
    """
    col = bpy.data.collections.new("ArdenTwilightHarborV4")
    scene.collection.children.link(col)
    biome = "arden"
    stats: dict[str, int] = {"mk_instances": 0, "mk_blocks": 0}
    apals = (palettes["arden_dark"], palettes["arden_amber"], palettes["arden_teal"])

    # 1. Wide Reflective Dark Twilight Ocean + Misty Basalt Coastal Headlands + Harbor Mist
    mc3_comp.build_arden_coastal_ocean_and_headlands(col)
    mc3_comp.add_drifting_mist_deck(
        col, z_height=-14.0, span_x=1350.0, span_y=700.0, center_y=280.0,
        color=(0.24, 0.38, 0.54), alpha_max=0.24, name="ArdenV4HarborMist",
    )

    # 2. Colossal Elevated Sea-Viaducts flanking the harbor cleanly so the glowing `micro_kit` waterfront
    # customs docks, crane gantries & parked Wyverns sit 100% UNOBSTRUCTED right on the reflective twilight ocean!
    mc3_comp.build_mega_viaduct_line(mc3_cache, col, (-260.0, -186.0, 4.0), (-118.0, -42.0, 4.0), biome=biome, pier_every=2)
    mc3_comp.build_mega_viaduct_line(mc3_cache, col, ( 124.0,  -46.0, 4.0), ( 268.0, -152.0, 4.0), biome=biome, pier_every=2)

    # 3. Rain-Slicked Offshore Starport Sea-Apron Platform (Z = -12.0 m) + Sea-Piers + 3 Cantilevered Sea-Docks!
    for ix, ax in enumerate((-64.0, -32.0, 0.0, 32.0, 64.0)):
        for iy, ay in enumerate((-48.0, -16.0)):
            mc3_cache.place(col, "mc3_starport_apron_32m", (ax, ay, -12.0), rot_deg=(0, 0, 90.0 * ((ix + iy) % 4)), biome=biome)
            if iy == 0 and ix % 2 == 0:
                mc3_cache.place(col, "mc3_mega_viaduct_pier_48m", (ax, ay, -14.0), rot_deg=(0, 0, 0.0), biome=biome)
    for dx in (-64.0, 0.0, 64.0):
        mc3_cache.place(col, "mc3_cantilever_dock_arm_32m", (dx, -64.0, -12.0), rot_deg=(0, 0, 0.0), biome=biome)

    # Harbor Grand Central Transit Dome & Waterfront Cargo Hangars
    mc3_cache.place(
        col, "mc3_plaza_transit_dome_24m", (-12.0, 14.0, -12.0), rot_deg=(0, 0, 0.0),
        scale=(1.3, 1.3, 1.3), biome=biome, variant="obsidian_corp",
    )
    for hx in (-104.0, 104.0):
        for hy in (-46.0, -18.0, 10.0):
            mc3_cache.place(
                col, "mc3_cargo_hangar_row_24m", (hx, hy, -12.0),
                rot_deg=(0, 0, -90.0 if hx < 0 else 90.0), biome=biome, variant="obsidian_corp",
            )

    # Parked sculpted Wyvern V4.5 starships on the wet rain-slicked sea-aprons!
    mc3_cache.place_wyvern_ship(col, (-32.0, -48.0, -11.87), yaw_deg=-25.0, scale=1.0, grounded=True, label="ArdenV4Wyvern1")
    mc3_cache.place_wyvern_ship(col, ( 32.0, -16.0, -11.87), yaw_deg=155.0, scale=1.0, grounded=True, label="ArdenV4Wyvern2")
    mc3_cache.place_wyvern_ship(col, (  0.0, -80.0, -11.86), yaw_deg= 10.0, scale=1.0, grounded=True, label="ArdenV4WyvernDock")

    # 4. UPGRADED `micro_kit` WATERFRONT CUSTOMS PIERS, SEAWALL PROMENADE & HARBOR DOCKS (Z = -12.0 m)!
    rig_h = LocalMicroRig(mk_cache, col, (0.0, 0.0, -12.0), yaw_deg=0.0, mat_overrides=apals[0], stats_counter=stats)
    wet_deck_mat = pbr.get_layered_material(
        "MK4_ArdenWetQuay", "concrete_brutalist",
        tint=(0.14, 0.17, 0.22), climate="temperate", climate_amount=0.25,
        wealth=0.68, wear=0.45, uv_scale=0.30, triplanar=True,
        rough_bias=-0.34, metallic_override=0.14, bump_strength=0.65,
    )
    # Extended rain-slicked concrete waterfront quays flanking both sides of the sea-apron + forward customs pier!
    for qx, qy, qw, qd in (
        (-136.0, -42.0, 68.0, 74.0),
        ( 136.0, -42.0, 68.0, 74.0),
        ( -42.0, -76.0, 44.0, 24.0),
        (  42.0, -76.0, 44.0, 24.0),
    ):
        rig_h.add_box_mesh(f"ArdenQuay_{int(qx)}_{int(qy)}", (qx, qy, -1.2), (qw, qd, 2.4), wet_deck_mat)
        # Supporting concrete sea-piers descending into the dark reflective ocean at Z = -28 m!
        mc3_cache.place(col, "mc3_mega_viaduct_pier_48m", (qx, qy, -14.0), rot_deg=(0, 0, 0.0), biome=biome)

    # Continuous cyan-lit seawall safety railings, armored curbs, strobe bollards & dock floodlights along the harbor edge!
    for sx in range(-80, 84, 4):
        if abs(sx) > 12 and abs(sx + 64) > 8 and abs(sx - 64) > 8:
            rig_h.stamp("mk_deck_curb_edge_4m", (float(sx), -64.0, 0.05), rot_deg=(0, 0, 0.0), mat_overrides=apals[1])
            rig_h.stamp("mk_safety_rail_4m", (float(sx), -63.4, 0.18), rot_deg=(0, 0, 0.0), mat_overrides=apals[2])
        if sx % 16 == 0:
            rig_h.stamp("mk_deck_strobe_bollard", (float(sx), -63.0, 0.08), rot_deg=(0, 0, 0.0), mat_overrides=apals[1])
            rig_h.stamp("mk_floodlight_bank", (float(sx), -62.5, 0.15), rot_deg=(0, 0, 180.0), scale=1.15, mat_overrides=apals[2])

    # Overhead Harbor Crane & Transit Gantry spanning across the Western Sea-Customs Dock!
    for gx in (-54.0, -50.0, -46.0, -42.0, -38.0):
        rig_h.stamp("mk_warren_truss_4m", (gx, -66.0, 6.4), rot_deg=(0, 0, 0.0), mat_overrides=apals[1])
        rig_h.stamp("mk_pipe_bundle_4m", (gx, -65.4, 5.7), rot_deg=(0, 0, 0.0), mat_overrides=apals[0])
    for px in (-56.0, -36.0):
        rig_h.stamp("mk_ibeam_column_4m", (px, -66.0, 0.0), scale=(1.1, 1.1, 1.65), mat_overrides=apals[1])
        rig_h.stamp("mk_gusset_node_cluster", (px, -66.0, 6.4), mat_overrides=apals[1])
        rig_h.stamp("mk_floodlight_bank", (px, -66.5, 7.1), rot_deg=(0, 0, 0.0), scale=1.2, mat_overrides=apals[2])
    rig_h.stamp("mk_holo_sign_housing", (-46.0, -66.8, 5.6), rot_deg=(0, 0, 0.0), scale=1.35, mat_overrides=apals[2])
    rig_h.stamp("mk_gantry_trolley_hoist", (-42.0, -66.0, 5.8), rot_deg=(0, 0, 0.0), mat_overrides=apals[1])

    # Eastern Harbor Transit Gantry with `SECTOR 07 TRANSIT` glowing over the dark harbor waves!
    for gx in (34.0, 38.0, 42.0, 46.0, 50.0):
        rig_h.stamp("mk_warren_truss_4m", (gx, -66.0, 6.4), rot_deg=(0, 0, 0.0), mat_overrides=apals[2])
    for px in (32.0, 52.0):
        rig_h.stamp("mk_ibeam_column_4m", (px, -66.0, 0.0), scale=(1.1, 1.1, 1.65), mat_overrides=apals[2])
        rig_h.stamp("mk_gusset_node_cluster", (px, -66.0, 6.4), mat_overrides=apals[2])
    rig_h.stamp("mk_v4_transit_sign_front", (42.0, -66.8, 5.6), rot_deg=(0, 0, 0.0), scale=1.35, mat_overrides=apals[1])

    # 5. 100% `micro_kit` WATERFRONT CUSTOMS & COMMERCIAL HARBOR BLOCKS (ZERO Simple Filler Boxes!)
    arden_mk_blocks = [
        # Foreground Waterfront Customs Piers (HERO detail right over the reflective ocean!)
        ("harbor_customs",     (-122.0, -56.0, -12.0),   0.0, 3, 4, 3, 1, "hero",     "hangar"),
        ("customs_commercial", (-146.0, -54.0, -12.0),   0.0, 4, 4, 3, 2, "hero",     "transit"),
        ("security_station",   ( -84.0, -58.0, -12.0),   0.0, 3, 3, 3, 0, "hero",     "hangar"),
        ("transit_pavilion",   ( -48.0, -76.0, -12.0),   0.0, 2, 4, 3, 2, "hero",     "hangar"),
        ("harbor_customs",     (  46.0, -76.0, -12.0),   0.0, 2, 4, 3, 1, "hero",     "transit"),
        ("security_station",   (  86.0, -58.0, -12.0),   0.0, 3, 3, 3, 0, "hero",     "transit"),
        ("harbor_customs",     ( 122.0, -56.0, -12.0),   0.0, 3, 4, 3, 1, "hero",     "hangar"),
        ("customs_commercial", ( 148.0, -52.0, -12.0),   0.0, 4, 4, 3, 2, "hero",     "transit"),
        # Mid-Harbor Commercial & Industrial Blocks flanking the sea-apron & tower bases
        ("customs_commercial", (-168.0, -22.0, -12.0),   0.0, 4, 4, 3, 0, "district", "hangar"),
        ("harbor_customs",     (-140.0, -18.0, -12.0),  90.0, 3, 4, 3, 1, "district", "transit"),
        ("customs_commercial", (-172.0,  16.0, -12.0),   0.0, 4, 4, 3, 2, "district", "hangar"),
        ("security_station",   (-142.0,  20.0, -12.0),   0.0, 4, 3, 3, 0, "district", "transit"),
        ("transit_pavilion",   ( -74.0,  26.0, -12.0),   0.0, 3, 4, 3, 2, "hero",     "transit"),
        ("customs_commercial", (  48.0,  22.0, -12.0),   0.0, 4, 4, 3, 1, "hero",     "hangar"),
        ("security_station",   (  78.0,  26.0, -12.0),   0.0, 4, 3, 3, 0, "hero",     "transit"),
        ("harbor_customs",     ( 140.0, -18.0, -12.0), -90.0, 3, 4, 3, 1, "district", "hangar"),
        ("customs_commercial", ( 168.0, -22.0, -12.0),   0.0, 4, 4, 3, 2, "district", "transit"),
        ("security_station",   ( 144.0,  20.0, -12.0),   0.0, 4, 3, 3, 0, "district", "hangar"),
        ("customs_commercial", ( 172.0,  16.0, -12.0),   0.0, 4, 4, 3, 1, "district", "transit"),
        ("harbor_customs",     (-154.0,  60.0, -12.0),   0.0, 4, 4, 3, 0, "district", "hangar"),
        ("harbor_customs",     ( 154.0,  60.0, -12.0),   0.0, 4, 4, 3, 2, "district", "transit"),
    ]
    for bi, (arch, bloc, byaw, st, nx, ny, pidx, dtier, sgn) in enumerate(arden_mk_blocks):
        build_mk_lowrise_block(
            mk_cache, col, arch, bloc, byaw, apals[pidx % len(apals)],
            biome=biome, storeys=st, nx_bays=nx, ny_bays=ny, detail_tier=dtier,
            sign_front=sgn, stats=stats, tag=f"ArdenMk_{bi}",
        )
        stats["mk_blocks"] += 1

    # 6. ALL 17 CYBER-COASTAL TWILIGHT MEGATOWERS BLAZING ABOVE THE `micro_kit` WATERFRONT!
    coastal_towers = [
        ("cantilever_corp",       -28.0,  86.0, -12.0, 268.0,  -6.0, "obsidian_corp",   0, "ArdenHeroWing"),
        ("arcology_ziggurat",      38.0, 118.0, -12.0, 314.0,   4.0, "brutalist_slate", 1, "ArdenHeroArcology"),
        ("twin_blade_spire",      -86.0,  64.0, -12.0, 246.0,  10.0, "glacier_teal",    2, "ArdenWestSpire"),
        ("skyport_ops",            84.0,  62.0, -12.0, 194.0, -10.0, "obsidian_corp",   3, "ArdenEastOps"),
        ("biodome_civic",          16.0,  46.0, -12.0, 182.0,   0.0, "default",         0, "ArdenHarborDome"),
        ("cantilever_corp",       128.0, 102.0, -12.0, 234.0, 170.0, "warm_bronze",     1, "ArdenFarWingE"),
        ("twin_blade_spire",     -138.0, 114.0, -12.0, 252.0, -12.0, "obsidian_corp",   3, "ArdenFarSpireW"),
        ("stepped_terrace_slab",  -62.0,  18.0, -12.0, 146.0,   4.0, "brutalist_slate", 0, "ArdenWaterfrontW"),
        ("stepped_terrace_slab",  136.0,  42.0, -12.0, 152.0,  -8.0, "obsidian_corp",   2, "ArdenWaterfrontE"),
        ("atmo_monolith",        -188.0,  28.0, -12.0, 154.0,   0.0, "brutalist_slate", 0, "ArdenSeaScrubberW"),
        ("atmo_monolith",         188.0,  34.0, -12.0, 158.0,  90.0, "brutalist_slate", 0, "ArdenSeaScrubberE"),
        # Deep harbor skyline layer
        ("arcology_ziggurat",     -76.0, 178.0, -12.0, 288.0,   8.0, "obsidian_corp",   2, "ArdenBackArcW"),
        ("twin_blade_spire",       96.0, 184.0, -12.0, 274.0,  -8.0, "glacier_teal",    0, "ArdenBackSpireE"),
        ("biodome_civic",        -172.0, 154.0, -12.0, 196.0,   0.0, "default",         1, "ArdenBackDomeW"),
        ("cantilever_corp",         2.0, 192.0, -12.0, 256.0,   0.0, "obsidian_corp",   3, "ArdenBackWingC"),
        ("skyport_ops",           176.0, 152.0, -12.0, 184.0,  12.0, "brutalist_slate", 1, "ArdenBackOpsE"),
        ("atmo_monolith",        -128.0, -86.0, -24.0, 112.0,  45.0, "obsidian_corp",   0, "ArdenOffshorePylon"),
    ]
    heights: dict[str, float] = {}
    for arch, tx, ty, bz, th, yaw, var, b_idx, tag in coastal_towers:
        heights[tag] = mc3_comp.build_megatower(
            mc3_cache, col, arch, tx, ty, bz, th, yaw_deg=yaw,
            biome=biome, variant=var, billboard_idx=b_idx, tag=tag,
        )

    # High-altitude glowing skybridges linking the harbor towers
    for (x0, y0), (x1, y1), sz in (
        ((-28.0, 86.0), ( 38.0, 118.0), 112.0),
        ((-28.0, 86.0), (-86.0,  64.0),  84.0),
        (( 16.0, 46.0), ( 84.0,  62.0),  72.0),
        (( 38.0, 118.0), (128.0, 102.0), 128.0),
    ):
        dist = math.hypot(x1 - x0, y1 - y0)
        yaw = math.degrees(math.atan2(y1 - y0, x1 - x0))
        mc3_cache.place(
            col, "mc3_skybridge_truss_24m", (0.5 * (x0 + x1), 0.5 * (y0 + y1), sz),
            rot_deg=(0, 0, yaw), scale=(max(0.85, (dist - 16.0) / 24.0), 1.0, 1.0), biome=biome,
        )

    return {
        "scene": "arden_twilight_harbor_v4",
        "towers": len(coastal_towers),
        "max_height_m": round(max(heights.values()), 1),
        "mk_lowrise_blocks": stats["mk_blocks"],
        "mk_part_instances": stats["mk_instances"],
    }
