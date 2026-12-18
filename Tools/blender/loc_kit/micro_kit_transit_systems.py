"""SpaceGame Shared Tier-1 Futuristic Maglev, Street Tram & Rail Station Micro-Detail Kit
(`micro_kit_transit_systems.py`).

Expands SpaceGame's shared Tier-1 hyper-detailed Nanite micro-subcomponent library
with 24 bespoke futuristic urban & inter-regional rail, maglev, low-floor street tram,
and passenger concourse transit parts (~5,000 - 26,000 tris/part, 2m snap grid):
  - Group 1 — Maglev Rolling Stock, Street Tram & Guideway (8 parts)
  - Group 2 — Station Platform & Passenger Flow (8 parts)
  - Group 3 — Rail Concourse, Tramway & Trackside Infrastructure (8 parts)

STRICT SCOPE: 100% pure sci-fi maglev trains, articulated low-floor street trams,
monorail guideways, tunnel portals, automated glass platform screen doors, fare
gates, escalators, turbolifts, and station concourses — ZERO road cars, ZERO
hovercars, ZERO 2024 traffic lights!

ZERO `dark_metal` (diamond-plate) anywhere! Solid metallic backing behind every
2K `ui_screens_atlas.png` / `scifi_signage_atlas.png` UV screen & sign plate.

Compatible with Blender 4.2+ and Blender 5.2+ (Cycles OptiX + OIDN / GLB export).
"""

from __future__ import annotations

import json
import math
import os
import sys
from typing import Any, Callable

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PARENT_DIR = os.path.dirname(_THIS_DIR)
if _PARENT_DIR not in sys.path:
    sys.path.insert(0, _PARENT_DIR)

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

from loc_kit import micro_kit as mk  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import tier3_detail_lib as t3  # noqa: E402
from loc_kit.geom import PROJECT, export_glb  # noqa: E402

# Kit-native opaque Nanite Tier-3 semantic material palette (ZERO translucent glass!)
_MKTR_T3_PALETTE: dict[str, str] = {
    "hull": "mktr_aero_ceramic_white",
    "gunmetal": "mk_gunmetal",
    "frame": "mk_armor_hull",
    "dark": "mktr_carbon_slate",
    "chrome": "mk_chrome",
    "brass": "mktr_copper_coil",
    "copper": "mktr_copper_coil",
    "rubber": "mktr_rubber_bumper",
    "fabric": "mktr_seat_fabric_blue",
    "wood": "mktr_maglev_livery_teal",
    "concrete": "mktr_station_concrete_deck",
    "grate": "mk_grate",
    "ceramic": "mktr_aero_ceramic_white",
    "accent": "mktr_maglev_livery_teal",
    "accent_red": "mk_accent_red",
    "accent_blue": "mktr_maglev_livery_teal",
    "hazard": "mktr_tactile_hazard_yellow",
    "emi_cyan": "mktr_emissive_mag_cyan",
    "emi_amber": "mk_emissive_amber",
    "emi_warm": "mktr_emissive_headlight_warm",
    "emi_red": "mktr_emissive_brake_red",
    "emi_green": "mktr_emissive_status_green",
    "ui_screen": "mk_ui_screen",
    "signage": "mk_signage_plate",
}

TRANSIT_OUT_DIR = os.path.join(
    PROJECT, "SourceAssets", "generated", "loc_kit", "micro_kit_transit_systems"
)

# ---------------------------------------------------------------------------
# Hard-Surface Bevel Buckets & 36 Canonical Material Slots (21 base + 15 new)
# ---------------------------------------------------------------------------
TRANSIT_BUCKETS: dict[str, tuple[float, int, float]] = {
    "heavy":  (0.018,  2, 26.0),
    "plate":  (0.010,  2, 25.0),
    "mech":   (0.0050, 2, 28.0),
    "fine":   (0.0020, 1, 32.0),
    "smooth": (0.0,    0, 58.0),
    "raw":    (0.0,    0, 32.0),
}

EXTRA_TRANSIT_SLOTS: list[str] = [
    "mktr_aero_ceramic_white",
    "mktr_maglev_livery_teal",
    "mktr_tram_livery_amber",
    "mktr_carbon_slate",
    "mktr_copper_coil",
    "mktr_canopy_glass",
    "mktr_psd_clear_glass",
    "mktr_station_concrete_deck",
    "mktr_tactile_hazard_yellow",
    "mktr_rubber_bumper",
    "mktr_seat_fabric_blue",
    "mktr_emissive_mag_cyan",
    "mktr_emissive_status_green",
    "mktr_emissive_headlight_warm",
    "mktr_emissive_brake_red",
]

TRANSIT_SLOTS: list[str] = list(mk.MICRO_SLOTS) + EXTRA_TRANSIT_SLOTS
TRANSIT_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(TRANSIT_SLOTS)}


# ---------------------------------------------------------------------------
# Theme Presets & Real Scanned PBR Material Builder (36 Distinct Datablocks)
# ---------------------------------------------------------------------------
TRANSIT_THEMES: dict[str, dict[str, Any]] = {
    "concord_transit": {
        "base_theme": "interior_clean",
        "climate": "none", "climate_amount": 0.0, "wealth": 0.92, "wear": 0.14,
        "aero_white":    (0.94, 0.96, 0.98),
        "livery_teal":   (0.08, 0.44, 0.62),
        "tram_amber":    (0.94, 0.56, 0.10),
        "carbon_slate":  (0.14, 0.16, 0.20),
        "copper_coil":   (0.86, 0.46, 0.18),
        "canopy_glass":  (0.12, 0.24, 0.34),
        "clear_glass":   (0.76, 0.92, 0.96),
        "station_deck":  (0.62, 0.65, 0.68),
        "tactile_yel":   (0.96, 0.72, 0.08),
        "rubber":        (0.065, 0.072, 0.082),
        "seat_blue":     (0.14, 0.32, 0.52),
        "mag_cyan":      (0.10, 0.92, 1.00),
        "status_green":  (0.14, 0.98, 0.48),
        "head_warm":     (1.00, 0.95, 0.86),
        "brake_red":     (1.00, 0.12, 0.10),
    },
    "studio": {
        "base_theme": "interior_clean",
        "climate": "none", "climate_amount": 0.0, "wealth": 0.90, "wear": 0.16,
        "aero_white":    (0.94, 0.96, 0.98),
        "livery_teal":   (0.08, 0.46, 0.64),
        "tram_amber":    (0.94, 0.58, 0.10),
        "carbon_slate":  (0.15, 0.17, 0.21),
        "copper_coil":   (0.88, 0.48, 0.20),
        "canopy_glass":  (0.14, 0.26, 0.36),
        "clear_glass":   (0.78, 0.93, 0.97),
        "station_deck":  (0.60, 0.63, 0.66),
        "tactile_yel":   (0.96, 0.72, 0.08),
        "rubber":        (0.070, 0.076, 0.086),
        "seat_blue":     (0.15, 0.34, 0.54),
        "mag_cyan":      (0.10, 0.92, 1.00),
        "status_green":  (0.14, 0.98, 0.48),
        "head_warm":     (1.00, 0.95, 0.86),
        "brake_red":     (1.00, 0.12, 0.10),
    },
}


def build_theme_materials(
    theme: str = "concord_transit",
    *,
    climate: str | None = None,
    climate_amount: float | None = None,
    wealth: float | None = None,
    wear: float | None = None,
    overrides: dict[str, bpy.types.Material] | None = None,
) -> dict[str, bpy.types.Material]:
    """Builds and caches all 36 unified Tier-1 Futuristic Rail/Maglev/Tram PBR materials."""
    cfg = dict(TRANSIT_THEMES.get(theme, TRANSIT_THEMES["concord_transit"]))
    clim = cfg["climate"] if climate is None else climate
    camt = cfg["climate_amount"] if climate_amount is None else float(climate_amount)
    wlth = cfg["wealth"] if wealth is None else float(wealth)
    wr = cfg["wear"] if wear is None else float(wear)

    mats = mk.build_theme_materials(
        cfg["base_theme"],
        climate=clim,
        climate_amount=camt,
        wealth=wlth,
        wear=wr,
    )
    pfx = f"MKTR_{theme}_{int(round(wlth * 100))}"

    extra: dict[str, bpy.types.Material] = {
        "mktr_aero_ceramic_white": pbr.get_layered_material(
            f"{pfx}_aero_white", "interior_plaster",
            tint=cfg["aero_white"], climate="none", climate_amount=0.0,
            wealth=0.96, wear=wr * 0.25, uv_scale=0.65, triplanar=True,
            rough_bias=-0.46, metallic_override=0.14, bump_strength=0.10,
        ),
        "mktr_maglev_livery_teal": pbr.get_layered_material(
            f"{pfx}_livery_teal", "painted_steel",
            tint=cfg["livery_teal"], climate="none", climate_amount=0.0,
            wealth=0.94, wear=wr * 0.30, uv_scale=0.72, triplanar=True,
            rough_bias=-0.28, metallic_override=0.52, bump_strength=0.16,
        ),
        "mktr_tram_livery_amber": pbr.get_layered_material(
            f"{pfx}_tram_amber", "painted_steel",
            tint=cfg["tram_amber"], climate="none", climate_amount=0.0,
            wealth=0.92, wear=wr * 0.35, uv_scale=0.75, triplanar=True,
            rough_bias=-0.24, metallic_override=0.44, bump_strength=0.18,
        ),
        "mktr_carbon_slate": pbr.get_layered_material(
            f"{pfx}_carbon_slate", "brushed_titanium",
            tint=cfg["carbon_slate"], climate="none", climate_amount=0.0,
            wealth=0.88, wear=wr * 0.45, uv_scale=0.95, triplanar=True,
            rough_bias=0.04, metallic_override=0.52, bump_strength=0.28,
        ),
        "mktr_copper_coil": pbr.get_layered_material(
            f"{pfx}_copper_coil", "brushed_titanium",
            tint=cfg["copper_coil"], climate="none", climate_amount=0.0,
            wealth=0.90, wear=wr * 0.40, uv_scale=1.25, triplanar=True,
            rough_bias=-0.22, metallic_override=0.96, bump_strength=0.22,
        ),
        "mktr_canopy_glass": pbr.get_glass_material(
            f"{pfx}_canopy_glass", tint=cfg["canopy_glass"], roughness=0.02, ior=1.52,
        ),
        "mktr_psd_clear_glass": pbr.get_glass_material(
            f"{pfx}_psd_clear_glass", tint=cfg["clear_glass"], roughness=0.025, ior=1.49,
        ),
        "mktr_station_concrete_deck": pbr.get_layered_material(
            f"{pfx}_station_deck", "concrete_brutalist",
            tint=cfg["station_deck"], climate="none", climate_amount=0.0,
            wealth=0.92, wear=wr * 0.45, uv_scale=0.48, triplanar=True,
            rough_bias=-0.22, metallic_override=0.04, bump_strength=0.38,
        ),
        "mktr_tactile_hazard_yellow": pbr.get_layered_material(
            f"{pfx}_tactile_yellow", "painted_steel",
            tint=cfg["tactile_yel"], climate="none", climate_amount=0.0,
            wealth=0.88, wear=wr * 0.40, uv_scale=0.95, triplanar=True,
            rough_bias=0.06, metallic_override=0.08, bump_strength=0.32,
        ),
        "mktr_rubber_bumper": pbr.get_layered_material(
            f"{pfx}_rubber_bumper", "canvas_tarp",
            tint=cfg["rubber"], climate="none", climate_amount=0.0,
            wealth=0.78, wear=wr * 0.65, uv_scale=2.00, triplanar=True,
            rough_bias=0.24, metallic_override=0.0, bump_strength=0.52,
        ),
        "mktr_seat_fabric_blue": pbr.get_layered_material(
            f"{pfx}_seat_blue", "canvas_tarp",
            tint=cfg["seat_blue"], climate="none", climate_amount=0.0,
            wealth=0.90, wear=wr * 0.35, uv_scale=1.90, triplanar=True,
            rough_bias=0.14, metallic_override=0.0, bump_strength=0.42,
        ),
        "mktr_emissive_mag_cyan": pbr.get_emissive_material(
            f"{pfx}_emi_mag_cyan", cfg["mag_cyan"], strength=10.8,
        ),
        "mktr_emissive_status_green": pbr.get_emissive_material(
            f"{pfx}_emi_green", cfg["status_green"], strength=9.4,
        ),
        "mktr_emissive_headlight_warm": pbr.get_emissive_material(
            f"{pfx}_emi_head_warm", cfg["head_warm"], strength=11.5,
        ),
        "mktr_emissive_brake_red": pbr.get_emissive_material(
            f"{pfx}_emi_brake_red", cfg["brake_red"], strength=10.8,
        ),
    }
    mats.update(extra)
    if overrides:
        mats.update(overrides)
    return mats


# ---------------------------------------------------------------------------
# Streamlined Aerospace Rail / Maglev / Tram CAD Builder
# ---------------------------------------------------------------------------
def _rot_mat(rot: tuple[float, float, float]) -> Matrix:
    if rot == (0.0, 0.0, 0.0):
        return Matrix.Identity(4)
    return Euler(rot, "XYZ").to_matrix().to_4x4()


class TransitMicroBuilder(mk.MicroBuilder):
    """Extends `micro_kit.MicroBuilder` with 36 transit PBR slots + multi-station
    aerodynamic lofting for bullet-nose maglev cabs & sleek low-floor trams, curved
    ribbed arches, escalator step arrays, and automated platform screen doors.
    """

    def _tag(self, faces, mat: str) -> None:
        idx = TRANSIT_SLOT_IDX[mat]
        for f in faces:
            f.material_index = idx

    def loft_x_stations(
        self,
        stations: list[tuple[float, list[tuple[float, float]]]],
        mat: str = "mktr_aero_ceramic_white",
        bucket: str = "smooth",
        cap_start: bool = True,
        cap_end: bool = True,
    ) -> None:
        """Lofts a sleek multi-station closed hull along local X; each station is (x, [(y, z), ...]) CCW in YZ."""
        if len(stations) < 2:
            return
        n_pts = len(stations[0][1])
        bm = self._bm(bucket)
        rings = []
        for x, yz_list in stations:
            rings.append([bm.verts.new(self.xform @ Vector((x, y, z))) for y, z in yz_list])
        faces = []
        for si in range(len(rings) - 1):
            r0, r1 = rings[si], rings[si + 1]
            for i in range(n_pts):
                j = (i + 1) % n_pts
                try:
                    faces.append(bm.faces.new([r0[i], r1[i], r1[j], r0[j]]))
                except ValueError:
                    pass
        if cap_start:
            try:
                faces.append(bm.faces.new(list(reversed(rings[0]))))
            except ValueError:
                pass
        if cap_end:
            try:
                faces.append(bm.faces.new(rings[-1]))
            except ValueError:
                pass
        self._tag(faces, mat)

    def maglev_section_yz(self, half_w: float, z_bot: float, z_top: float, pinch_top: float = 0.72, chin_z: float = 0.42) -> list[tuple[float, float]]:
        """Sleek chamfered-hexagonal aerodynamic Shinkansen/Maglev fuselage cross-section (14 pts, CCW in YZ)."""
        zt = z_top
        zb = z_bot
        zh = zt - zb
        z_chin = zb + zh * chin_z
        z_shld = zb + zh * 0.76
        hw = half_w
        hw_top = half_w * pinch_top
        hw_bot = half_w * 0.84
        return [
            (0.0, zb),
            (hw_bot * 0.65, zb + zh * 0.02),
            (hw_bot, zb + zh * 0.14),
            (hw, z_chin),
            (hw * 0.99, z_shld),
            (hw_top, zt - zh * 0.06),
            (hw_top * 0.45, zt),
            (-hw_top * 0.45, zt),
            (-hw_top, zt - zh * 0.06),
            (-hw * 0.99, z_shld),
            (-hw, z_chin),
            (-hw_bot, zb + zh * 0.14),
            (-hw_bot * 0.65, zb + zh * 0.02),
        ]

    def accordion_bellows(self, x_center: float, length: float = 0.62, half_w: float = 1.24, z_bot: float = 0.72, z_top: float = 3.24, n_folds: int = 5) -> None:
        """Ribbed black-rubber articulated inter-car gangway diaphragm bellows along X."""
        for fi in range(n_folds):
            fx = x_center - length * 0.5 + (fi + 0.5) * (length / n_folds)
            w_scale = 1.0 if fi % 2 == 0 else 0.93
            self.chamfer_box((fx, 0.0, (z_bot + z_top) * 0.5), (length / n_folds * 0.88, half_w * 2.0 * w_scale, (z_top - z_bot) * w_scale),
                             cut=0.18, mat="mktr_rubber_bumper", bucket="mech", axis="X")

    def maglev_bogie_skirt(self, x_center: float, length: float = 3.2) -> None:
        """Wrap-around carbon-slate maglev levitation bogie fairing w/ glowing cyan induction coils & copper stators."""
        self.chamfer_box((x_center, 0.0, 0.44), (length, 2.58, 0.52), cut=0.08, mat="mktr_carbon_slate", bucket="plate")
        for sy in (-1.0, 1.0):
            self.box((x_center, sy * 1.31, 0.36), (length - 0.18, 0.04, 0.06), "mktr_emissive_mag_cyan", bucket="raw")
            for ci in range(5):
                cx = x_center - length * 0.36 + ci * (length * 0.18)
                self.chamfer_box((cx, sy * 1.24, 0.22), (0.38, 0.16, 0.16), cut=0.02, mat="mktr_copper_coil", bucket="mech")

    def _build_bucket_obj(self, bucket: str, bm: bmesh.types.BMesh, theme_mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(f"{self.name}_{bucket}")
        bm.to_mesh(mesh)
        bm.free()

        for slot_name in TRANSIT_SLOTS:
            mesh.materials.append(theme_mats[slot_name])

        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)

        b_width, b_segs, angle_deg = TRANSIT_BUCKETS[bucket]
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
                    lp[uv_layer].uv = (co.x * 0.5, co.y * 0.5)
                elif ax >= ay:
                    lp[uv_layer].uv = (co.y * 0.5, co.z * 0.5)
                else:
                    lp[uv_layer].uv = (co.x * 0.5, co.z * 0.5)
        bm_uv.to_mesh(eval_mesh)
        bm_uv.free()

        eval_mesh.polygons.foreach_set("use_smooth", [True] * len(eval_mesh.polygons))
        sharp_deg = angle_deg if b_width == 0.0 else max(angle_deg, 42.0)
        if hasattr(eval_mesh, "set_sharp_from_angle"):
            eval_mesh.set_sharp_from_angle(angle=math.radians(sharp_deg))

        out_obj = bpy.data.objects.new(f"{self.name}_{bucket}", eval_mesh)
        bpy.context.scene.collection.objects.link(out_obj)

        if bucket not in ("raw", "smooth"):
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
                f.material_index = TRANSIT_SLOT_IDX[mat]
                uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                for lp, uv in zip(f.loops, uvs):
                    lp[uv_layer].uv = uv
            except ValueError:
                pass
        mesh = bpy.data.meshes.new(f"{self.name}_atlas")
        bm.to_mesh(mesh)
        bm.free()
        for slot_name in TRANSIT_SLOTS:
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
            raise RuntimeError(f"TransitMicroBuilder '{self.name}' produced zero geometry")

        bpy.ops.object.select_all(action="DESELECT")
        for o in bucket_objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = bucket_objs[0]
        if len(bucket_objs) > 1:
            bpy.ops.object.join()

        joined = bpy.context.view_layer.objects.active
        mesh = joined.data

        orig_mat_indices = [0] * len(mesh.polygons)
        mesh.polygons.foreach_get("material_index", orig_mat_indices)
        used_indices = sorted(set(orig_mat_indices))
        remap = {old_i: new_i for new_i, old_i in enumerate(used_indices)}
        slot_keys = [TRANSIT_SLOTS[i] for i in used_indices]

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
# GROUP 1 — MAGLEV ROLLING STOCK, STREET TRAM & GUIDEWAY (Parts 1 - 8)
# ===========================================================================

def build_mktr_maglev_lead_cab_car_14m(b: TransitMicroBuilder) -> None:
    """1. Tier-3 AAA 14m streamlined bullet-nose maglev locomotive cab car (100% opaque Nanite, ZERO glass)
    w/ swept dark-anodized visor canopy, LED blades, rivet seams, louver grilles, heatsinks & mag-bogie manifolds."""
    a = t3.Tier3Adapter(b, palette=_MKTR_T3_PALETTE)
    # Multi-station aerodynamic duckbill-to-fuselage loft (X=-6.7..+7.0m, nose pointing +X!)
    stations = [
        (-6.70, b.maglev_section_yz(1.58, 0.56, 3.58, pinch_top=0.74)),
        (-2.00, b.maglev_section_yz(1.60, 0.56, 3.60, pinch_top=0.74)),
        (1.60,  b.maglev_section_yz(1.58, 0.56, 3.56, pinch_top=0.72)),
        (3.10,  b.maglev_section_yz(1.48, 0.58, 3.36, pinch_top=0.68)),
        (4.30,  b.maglev_section_yz(1.32, 0.60, 2.86, pinch_top=0.62)),
        (5.40,  b.maglev_section_yz(1.06, 0.62, 2.18, pinch_top=0.56)),
        (6.25,  b.maglev_section_yz(0.72, 0.66, 1.56, pinch_top=0.50)),
        (6.82,  b.maglev_section_yz(0.36, 0.72, 1.14, pinch_top=0.45)),
        (7.02,  b.maglev_section_yz(0.14, 0.78, 0.94, pinch_top=0.42)),
    ]
    b.loft_x_stations(stations, mat="mktr_aero_ceramic_white", bucket="smooth")

    # Swept aerodynamic cobalt-teal signature livery swoosh stripe wrapping both sides & tapered nose cone!
    stripe_stations = [
        (-6.68, b.maglev_section_yz(1.625, 1.04, 1.56, pinch_top=0.98)),
        (1.60,  b.maglev_section_yz(1.610, 1.04, 1.56, pinch_top=0.98)),
        (3.60,  b.maglev_section_yz(1.445, 0.96, 1.44, pinch_top=0.95)),
        (5.35,  b.maglev_section_yz(1.095, 0.86, 1.24, pinch_top=0.92)),
        (6.48,  b.maglev_section_yz(0.620, 0.80, 1.06, pinch_top=0.88)),
    ]
    b.loft_x_stations(stripe_stations, mat="mktr_maglev_livery_teal", bucket="smooth", cap_start=False, cap_end=False)

    # Swept 100% OPAQUE carbon-slate cockpit wrap-around armored visor canopy + titanium mullions & cyan HUD slit!
    canopy_st = [
        (2.45, [(0.0, 2.38), (1.36, 2.36), (1.28, 3.06), (0.86, 3.36), (-0.86, 3.36), (-1.28, 3.06), (-1.36, 2.36)]),
        (3.45, [(0.0, 2.28), (1.30, 2.24), (1.16, 2.86), (0.74, 3.10), (-0.74, 3.10), (-1.16, 2.86), (-1.30, 2.24)]),
        (4.50, [(0.0, 2.08), (1.12, 2.02), (0.94, 2.48), (0.58, 2.66), (-0.58, 2.66), (-0.94, 2.48), (-1.12, 2.02)]),
        (5.25, [(0.0, 1.84), (0.86, 1.78), (0.68, 2.04), (0.38, 2.18), (-0.38, 2.18), (-0.68, 2.04), (-0.86, 1.78)]),
    ]
    b.loft_x_stations(canopy_st, mat="mktr_carbon_slate", bucket="mech")
    # Armored titanium canopy divider mullions + recessed glowing cyan optical HUD slit across windshield!
    b.beam((2.50, 0.0, 3.38), (5.26, 0.0, 2.18), 0.075, 0.065, "mk_armor_hull", bucket="mech")
    b.box((4.48, 0.0, 2.42), (0.48, 1.18, 0.065), "mktr_emissive_mag_cyan", bucket="raw")
    for sy_m in (-1.0, 1.0):
        b.beam((2.55, sy_m * 0.86, 3.34), (5.20, sy_m * 0.42, 2.14), 0.055, 0.055, "mk_chrome", bucket="fine")
    # Recessed nose coupler service access hatch & optical lidar sensor lens on nose cone
    t3.add_recessed_hex_bolt_plate(a, center=(6.12, 0.0, 1.56), width=0.58, height=0.32, thick=0.018, cols=3, rows=2, rot=(0.0, math.radians(-38.0), 0.0))
    t3.add_holo_projector_emitter_lens(a, center=(5.72, 0.0, 1.88), radius=0.085, height=0.065, rot=(0.0, math.radians(58.0), 0.0))

    # Razor-sleek LED aerodynamic blade headlights + cyan flank accent blades + 100% OPAQUE armored side window bays!
    for sy in (-1.0, 1.0):
        rot_side = (0.0, 0.0, 0.0 if sy < 0 else math.pi)
        b.beam((5.45, sy * 0.94, 1.48), (6.68, sy * 0.44, 1.02), 0.08, 0.09, "mktr_emissive_headlight_warm", bucket="raw")
        b.beam((5.45, sy * 0.98, 1.38), (6.64, sy * 0.48, 0.94), 0.04, 0.04, "mktr_emissive_mag_cyan", bucket="raw")
        # Flush dark carbon-slate panoramic window ribbon w/ beveled titanium mullions & warm cabin slit accents (ZERO glass!)
        b.box((-2.25, sy * 1.585, 2.38), (8.40, 0.045, 0.88), "mktr_carbon_slate", bucket="fine")
        for wi in range(6):
            wx = -5.75 + wi * 1.38
            b.chamfer_box((wx, sy * 1.605, 2.38), (1.14, 0.026, 0.74), cut=0.02, mat="mk_steel_dark", bucket="mech")
            b.box((wx, sy * 1.622, 2.68), (1.02, 0.010, 0.032), "mktr_emissive_headlight_warm", bucket="raw")
            b.box((wx, sy * 1.622, 2.06), (1.02, 0.010, 0.024), "mk_chrome", bucket="fine")
        # Twin flush sliding passenger doors with Tier-3 tracks, brushed-titanium mullions, keypad & green boarding strips!
        for dx in (-4.45, 0.65):
            b.chamfer_box((dx, sy * 1.595, 1.98), (1.36, 0.042, 2.24), cut=0.04, mat="mk_armor_hull", bucket="mech")
            b.chamfer_box((dx, sy * 1.612, 2.34), (1.04, 0.020, 0.92), cut=0.018, mat="mktr_carbon_slate", bucket="fine")
            b.box((dx, sy * 1.624, 2.34), (0.028, 0.014, 0.88), "mk_chrome", bucket="fine")
            b.box((dx, sy * 1.625, 3.04), (1.12, 0.016, 0.045), "mktr_emissive_status_green", bucket="raw")
            t3.add_sliding_door_track_and_seal(a, center=(dx, sy * 1.59, 3.12), length=1.32, track_w=0.055, track_h=0.042, is_overhead=True, rot=rot_side)
            t3.add_keypad_access_terminal(a, center=(dx + 0.76, sy * 1.60, 1.38), width=0.11, height=0.16, depth=0.024, rot=rot_side)
        # Longitudinal aerospace rivet seam strip + side bogie cooling louver vents & service hatch plates!
        t3.add_rivet_seam_strip(a, p0=(-6.55, sy * 1.615, 1.72), p1=(1.60, sy * 1.615, 1.72), width=0.042, thick=0.008, pitch=0.38, up=(0.0, sy, 0.0))
        for lx in (-4.10, 2.10):
            t3.add_angled_louver_vent_grille(a, center=(lx, sy * 1.29, 0.56), width=1.12, height=0.22, depth=0.042, blade_count=5, angle_deg=24.0, rot=rot_side)
            t3.add_recessed_hex_bolt_plate(a, center=(lx - 1.05, sy * 1.29, 0.52), width=0.42, height=0.26, thick=0.016, cols=3, rows=2, rot=(-sy * math.pi * 0.5, 0.0, 0.0))

    # Dual lower carbon-slate maglev bogie fairings + central underbelly inverter heatsinks + rear bellows + roof HVAC!
    b.maglev_bogie_skirt(-4.10, length=3.40)
    b.maglev_bogie_skirt(2.10, length=3.40)
    b.chamfer_box((-0.80, 0.0, 0.48), (3.10, 2.48, 0.42), cut=0.06, mat="mktr_carbon_slate", bucket="plate")
    for sy_h in (-1.0, 1.0):
        t3.add_cooling_fin_heatsink_block(a, center=(-0.80, sy_h * 1.22, 0.48), width=1.28, depth=0.08, height=0.26, fin_count=14, rot=(0.0, 0.0, 0.0 if sy_h < 0 else math.pi))
    b.accordion_bellows(-6.88, length=0.38)
    # Flush roof aero HVAC cowling w/ twin louver arrays, heatsinks & swept shark-fin telemetry antenna!
    b.chamfer_box((-2.40, 0.0, 3.64), (5.80, 1.38, 0.16), cut=0.14, mat="mktr_carbon_slate", bucket="plate")
    for hx in (-3.85, -0.95):
        t3.add_angled_louver_vent_grille(a, center=(hx, 0.0, 3.725), width=1.64, height=0.88, depth=0.045, blade_count=7, angle_deg=22.0, rot=(-math.pi * 0.5, 0.0, 0.0))
    t3.add_cable_gland_junction_box(a, center=(-2.40, 0.0, 3.74), width=0.42, height=0.34, depth=0.08, glands_bottom=3, glands_side=2, rot=(-math.pi * 0.5, 0.0, 0.0))
    fin_poly = [(0.4, 3.56), (1.6, 3.56), (1.1, 3.86), (0.6, 3.86)]
    b.extrude_poly(fin_poly, 0.08, axis="Y", center=(0.0, 0.0, 0.0), mat="mktr_maglev_livery_teal", bucket="mech")


def build_mktr_maglev_passenger_coach_14m(b: TransitMicroBuilder) -> None:
    """2. Tier-3 AAA 14m articulated maglev passenger coach (100% opaque Nanite, ZERO glass, SmartObject bounds preserved)
    w/ dual gangway bellows, sliding door tracks, louver bays, inverter heatsinks, rivet seams & mag-skirts."""
    a = t3.Tier3Adapter(b, palette=_MKTR_T3_PALETTE)
    stations = [
        (-6.70, b.maglev_section_yz(1.58, 0.56, 3.58, pinch_top=0.74)),
        (0.00,  b.maglev_section_yz(1.60, 0.56, 3.60, pinch_top=0.74)),
        (6.70,  b.maglev_section_yz(1.58, 0.56, 3.58, pinch_top=0.74)),
    ]
    b.loft_x_stations(stations, mat="mktr_aero_ceramic_white", bucket="smooth")
    # Signature cobalt-teal horizontal livery ribbon + roof HVAC cowling
    stripe_st = [
        (-6.68, b.maglev_section_yz(1.625, 1.04, 1.56, pinch_top=0.98)),
        (6.68,  b.maglev_section_yz(1.625, 1.04, 1.56, pinch_top=0.98)),
    ]
    b.loft_x_stations(stripe_st, mat="mktr_maglev_livery_teal", bucket="smooth", cap_start=False, cap_end=False)
    b.chamfer_box((0.0, 0.0, 3.64), (11.20, 1.42, 0.16), cut=0.14, mat="mktr_carbon_slate", bucket="plate")
    # Rooftop HVAC condenser louver banks & service plates strictly within Z <= 3.72m!
    for hx in (-3.60, 0.0, 3.60):
        t3.add_angled_louver_vent_grille(a, center=(hx, 0.0, 3.695), width=2.10, height=0.92, depth=0.036, blade_count=8, angle_deg=24.0, rot=(-math.pi * 0.5, 0.0, 0.0))
    for rx in (-1.80, 1.80):
        t3.add_recessed_hex_bolt_plate(a, center=(rx, 0.0, 3.705), width=0.88, height=0.62, thick=0.016, cols=4, rows=2, rot=(0.0, 0.0, 0.0))

    # Dual-side 100% OPAQUE recessed window ribbons, 3 twin-leaf sliding doors w/ Tier-3 tracks, keypads & warm cabin trim!
    for sy in (-1.0, 1.0):
        rot_side = (0.0, 0.0, 0.0 if sy < 0 else math.pi)
        b.box((0.0, sy * 1.585, 2.38), (12.80, 0.045, 0.88), "mktr_carbon_slate", bucket="fine")
        t3.add_rivet_seam_strip(a, p0=(-6.50, sy * 1.618, 1.72), p1=(6.50, sy * 1.618, 1.72), width=0.040, thick=0.008, pitch=0.45, up=(0.0, sy, 0.0))
        for wi in range(9):
            wx = -5.60 + wi * 1.40
            if wi in (1, 4, 7):
                # Twin-leaf sliding passenger door bay (100% opaque anodized slate glazing + chrome mullion)
                b.chamfer_box((wx, sy * 1.595, 1.98), (1.36, 0.044, 2.24), cut=0.04, mat="mk_armor_hull", bucket="mech")
                b.chamfer_box((wx, sy * 1.614, 2.34), (1.06, 0.018, 0.92), cut=0.016, mat="mktr_carbon_slate", bucket="fine")
                b.box((wx, sy * 1.624, 2.34), (0.026, 0.014, 0.88), "mk_chrome", bucket="fine")
                b.box((wx, sy * 1.628, 3.04), (1.12, 0.016, 0.045), "mktr_emissive_status_green", bucket="raw")
                t3.add_sliding_door_track_and_seal(a, center=(wx, sy * 1.585, 3.12), length=1.34, track_w=0.052, track_h=0.040, is_overhead=True, rot=rot_side)
                t3.add_keypad_access_terminal(a, center=(wx + 0.74, sy * 1.598, 1.36), width=0.10, height=0.15, depth=0.022, rot=rot_side)
            else:
                b.chamfer_box((wx, sy * 1.608, 2.38), (1.18, 0.024, 0.76), cut=0.016, mat="mk_steel_dark", bucket="mech")
                b.box((wx, sy * 1.622, 2.66), (1.06, 0.012, 0.036), "mktr_emissive_headlight_warm", bucket="raw")
                b.box((wx, sy * 1.622, 2.08), (1.06, 0.012, 0.024), "mk_chrome", bucket="fine")
        # Bogie ventilation louvers, inspection bolt plates & central belly inverter cooling heatsink!
        for bx in (-4.20, 4.20):
            t3.add_angled_louver_vent_grille(a, center=(bx, sy * 1.29, 0.56), width=1.18, height=0.22, depth=0.042, blade_count=5, angle_deg=24.0, rot=rot_side)
        t3.add_cooling_fin_heatsink_block(a, center=(0.0, sy * 1.22, 0.48), width=1.68, depth=0.075, height=0.28, fin_count=16, rot=rot_side)
        t3.add_cable_gland_junction_box(a, center=(-1.55, sy * 1.22, 0.48), width=0.34, height=0.24, depth=0.075, glands_bottom=3, glands_side=1, rot=rot_side)
        t3.add_recessed_hex_bolt_plate(a, center=(1.55, sy * 1.23, 0.48), width=0.46, height=0.24, thick=0.016, cols=3, rows=2, rot=(-sy * math.pi * 0.5, 0.0, 0.0))

    # Twin under-car maglev levitation bogie skirts + central battery/inverter belly pack + dual end bellows!
    b.maglev_bogie_skirt(-4.20, length=3.40)
    b.maglev_bogie_skirt(4.20, length=3.40)
    b.chamfer_box((0.0, 0.0, 0.48), (4.60, 2.48, 0.44), cut=0.06, mat="mktr_carbon_slate", bucket="plate")
    b.accordion_bellows(-6.88, length=0.38)
    b.accordion_bellows(6.88, length=0.38)


def build_mktr_elevated_magrail_track_beam_16m(b: TransitMicroBuilder) -> None:
    """3. Tier-3 AAA 16m elevated hollow box-girder maglev viaduct track beam (100% opaque Nanite)
    w/ 32 copper linear-stator coils, splice bolt plates, expansion trenches, busbar manifolds & underside gussets."""
    a = t3.Tier3Adapter(b, palette=_MKTR_T3_PALETTE)
    # Prestressed architectural concrete & titanium hollow box-girder viaduct spine (16.0 x 3.6 x 2.35m)
    girder_yz = [
        (-1.05, 0.0), (1.05, 0.0), (1.42, 0.72), (1.82, 1.58), (1.82, 1.98),
        (-1.82, 1.98), (-1.82, 1.58), (-1.42, 0.72),
    ]
    b.extrude_poly(girder_yz, 16.00, axis="X", center=(0.0, 0.0, 0.0), mat="mktr_station_concrete_deck", bucket="heavy")
    # Brushed-titanium aerodynamic side acoustic skirts, rivet seams, bolt splice plates & recessed cyan light rails!
    for sy in (-1.0, 1.0):
        rot_side = (0.0, 0.0, 0.0 if sy < 0 else math.pi)
        b.chamfer_box((0.0, sy * 1.84, 1.78), (15.96, 0.14, 0.44), cut=0.025, mat="mk_armor_hull", bucket="plate")
        b.box((0.0, sy * 1.915, 1.74), (15.88, 0.022, 0.055), "mktr_emissive_mag_cyan", bucket="raw")
        # Raised twin brushed-titanium guidance parapet rails flanking the linear stator bed
        b.chamfer_box((0.0, sy * 1.38, 2.16), (16.00, 0.34, 0.36), cut=0.03, mat="mktr_carbon_slate", bucket="mech")
        b.box((0.0, sy * 1.20, 2.22), (15.98, 0.036, 0.055), "mktr_emissive_mag_cyan", bucket="raw")
        t3.add_rivet_seam_strip(a, p0=(-7.80, sy * 1.908, 1.90), p1=(7.80, sy * 1.908, 1.90), width=0.044, thick=0.008, pitch=0.65, up=(0.0, sy, 0.0))
        # Structural splice bolt plates, thermal coil heatsinks & cantilevered under-wing gusset ribs along viaduct flank
        for sx_p in (-5.60, 0.0, 5.60):
            t3.add_recessed_hex_bolt_plate(a, center=(sx_p, sy * 1.905, 1.68), width=0.68, height=0.28, thick=0.016, cols=4, rows=2, rot=(-sy * math.pi * 0.5, 0.0, 0.0))
            t3.add_gusset_bracket_rib(a, center=(sx_p, sy * 1.42, 1.18), length=0.38, height=0.42, thick=0.028, flange_w=0.085, lightening_holes=2, rot=(0.0, 0.0, math.pi * 0.5 if sy > 0 else -math.pi * 0.5))
        for sx_h in (-2.80, 2.80):
            t3.add_cooling_fin_heatsink_block(a, center=(sx_h, sy * 1.62, 1.28), width=0.84, depth=0.09, height=0.32, fin_count=12, rot=rot_side)
            t3.add_cable_gland_junction_box(a, center=(sx_h + 1.10, sy * 1.48, 0.88), width=0.38, height=0.28, depth=0.10, glands_bottom=3, glands_side=2, rot=rot_side)
        # Side HV power conduit loom tucked beneath acoustic wing flange
        t3.add_braided_hose_loom(
            a, p0=(-7.20, sy * 1.56, 1.42), p1=(-2.40, sy * 1.64, 1.36), p2=(2.40, sy * 1.64, 1.36), p3=(7.20, sy * 1.56, 1.42),
            radius=0.024, strands=2, segs=20, ring_segs=8, n_clamps=5,
        )

    # Central raised maglev induction spine + 32 alternating copper linear-induction stator coil windings + drain grates!
    b.chamfer_box((0.0, 0.0, 2.12), (16.00, 0.88, 0.28), cut=0.03, mat="mktr_carbon_slate", bucket="plate")
    for ci in range(32):
        cx = -7.75 + ci * 0.50
        for sy in (-0.82, 0.82):
            b.chamfer_box((cx, sy, 2.04), (0.34, 0.36, 0.14), cut=0.015, mat="mktr_copper_coil", bucket="mech")
        b.box((cx, 0.0, 2.275), (0.36, 0.52, 0.035), "mk_chrome", bucket="fine")
    for gx in (-6.40, 0.0, 6.40):
        t3.add_grated_trench_frame(a, center=(gx, 0.0, 2.255), length=1.12, width=0.46, depth=0.042, bar_pitch=0.075)

    # Heavy bolted steel seismic expansion-joint pier bearing saddles at ends & center (X=-7.55, 0, +7.55)
    for sx in (-7.55, 0.0, 7.55):
        b.chamfer_box((sx, 0.0, 0.10), (0.72, 2.28, 0.22), cut=0.03, mat="mk_gunmetal", bucket="heavy")
        b.bolt_row((sx - 0.22, -1.04, 0.02), (sx + 0.22, -1.04, 0.02), 3, radius=0.018, mat="mk_chrome")
        for sy_a in (-0.72, 0.72):
            t3.add_machined_anchor_flange(a, center=(sx, sy_a, 0.18), outer_r=0.22, inner_r=0.10, height=0.06, bolt_count=6, gusset_count=4)


def build_mktr_magrail_power_collector_pylon_6m(b: TransitMicroBuilder) -> None:
    """4. Tier-3 AAA Sculptural 6m cantilevered Y-tapered maglev guideway support & HV power-feed pylon
    (100% opaque Nanite) w/ machined anchor flanges, copper busbar manifolds, cooling fins & hooded MFD cabinet."""
    a = t3.Tier3Adapter(b, palette=_MKTR_T3_PALETTE)
    # Heavy chamfered concrete & titanium seismic anchor plinth (Z=0..0.68) + machined anchor flanges & coping
    b.chamfer_box((0.0, 0.0, 0.18), (2.36, 2.86, 0.36), cut=0.14, mat="mktr_station_concrete_deck", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 0.52), (1.76, 2.12, 0.34), cut=0.12, mat="mktr_carbon_slate", bucket="heavy")
    for sx in (-0.84, 0.84):
        for sy in (-1.08, 1.08):
            t3.add_machined_anchor_flange(a, center=(sx, sy, 0.36), outer_r=0.19, inner_r=0.09, height=0.06, bolt_count=6, gusset_count=4)
        b.bolt_row((sx, -0.84, 0.70), (sx, 0.84, 0.70), 4, radius=0.022, mat="mk_chrome")
        t3.add_gusset_bracket_rib(a, center=(sx * 0.86, 0.0, 0.68), length=0.28, height=0.38, thick=0.026, flange_w=0.075, lightening_holes=2, rot=(0.0, 0.0, 0.0 if sx > 0 else math.pi))
    for sy_c in (-1.30, 1.30):
        t3.add_architectural_coping_drip_trim(a, center=(0.0, sy_c, 0.34), length=2.04, width=0.22, height=0.08, joints=2)

    # Sculptural tapered Y-pier concrete & titanium column splitting cleanly into curved saddle cradle (Z=0.68..5.65)!
    bot_p = [(-0.76, -0.84), (0.76, -0.84), (0.76, 0.84), (-0.76, 0.84)]
    mid_p = [(-0.62, -0.68), (0.62, -0.68), (0.62, 0.68), (-0.62, 0.68)]
    b.tapered_prism(bot_p, mid_p, 0.68, 3.85, mat="mktr_station_concrete_deck", bucket="heavy")
    # Swept brushed-titanium aerodynamic outer rib flares, splice plates, rivet seams & cooling heatsinks!
    for sy in (-1.0, 1.0):
        b.beam((0.0, sy * 0.72, 0.72), (0.0, sy * 1.44, 5.45), 0.56, 0.34, "mk_armor_hull", bucket="plate")
        b.beam((0.0, sy * 0.84, 0.84), (0.0, sy * 1.56, 5.38), 0.08, 0.04, "mktr_emissive_mag_cyan", bucket="raw")
        t3.add_rivet_seam_strip(a, p0=(0.0, sy * 0.82, 1.05), p1=(0.0, sy * 1.44, 5.15), width=0.046, thick=0.010, pitch=0.38, up=(0.0, sy, 0.0))
        t3.add_recessed_hex_bolt_plate(a, center=(0.0, sy * 1.06, 2.95), width=0.52, height=0.34, thick=0.022, cols=3, rows=2, rot=(-sy * math.pi * 0.5, 0.0, 0.0))
        t3.add_cooling_fin_heatsink_block(a, center=(-0.48, sy * 0.76, 3.15), width=0.34, depth=0.10, height=0.56, fin_count=10, rot=(0.0, 0.0, 0.0 if sy < 0 else math.pi))
        # Heavy under-saddle cantilever gusset webs bracing top guideway cradle
        t3.add_gusset_bracket_rib(a, center=(0.0, sy * 0.92, 4.92), length=0.46, height=0.46, thick=0.028, flange_w=0.082, lightening_holes=2, rot=(0.0, 0.0, math.pi * 0.5 if sy > 0 else -math.pi * 0.5))
    # Rear (-X) transformer ventilation louver bay & NEMA junction box
    t3.add_angled_louver_vent_grille(a, center=(-0.68, 0.0, 2.95), width=0.84, height=0.68, depth=0.062, blade_count=7, angle_deg=28.0, rot=(0.0, 0.0, -math.pi * 0.5))
    t3.add_cable_gland_junction_box(a, center=(-0.74, 0.0, 1.12), width=0.44, height=0.34, depth=0.11, glands_bottom=4, glands_side=2, rot=(0.0, 0.0, -math.pi * 0.5))

    # Wide cantilevered top guideway bearing saddle cap (Z=5.32..6.00) w/ twin neoprene bearing pads & obstruction strobes!
    b.chamfer_box((0.0, 0.0, 5.62), (1.72, 3.42, 0.56), cut=0.08, mat="mk_armor_hull", bucket="heavy")
    for sy in (-1.12, 1.12):
        b.chamfer_box((0.0, sy, 5.95), (1.28, 0.58, 0.12), cut=0.03, mat="mktr_rubber_bumper", bucket="mech")
    for sx_b in (-0.86, 0.86):
        t3.add_recessed_hex_bolt_plate(a, center=(sx_b, 0.0, 5.62), width=0.34, height=1.32, thick=0.020, cols=2, rows=4, rot=(0.0, math.pi * 0.5 if sx_b > 0 else -math.pi * 0.5, 0.0))
    for sy_st in (-1.52, 1.52):
        t3.add_fresnel_strobe_beacon(a, center=(0.0, sy_st, 5.86), radius=0.072, height=0.14, guard_posts=4, emitter_mat="emi_amber")

    # High-voltage copper power-collector busbar risers climbing +X flank w/ flanged manifolds, braided loom & MFD cabinet!
    for py in (-0.34, 0.0, 0.34):
        b.tube((0.88, py, 1.88), (0.88, py, 5.42), 0.044, "mktr_copper_coil", segs=14)
        if py == 0.0:
            t3.add_flanged_pipe_elbow_manifold(a, center=(0.86, py, 5.34), pipe_r=0.046, bend_r=0.12, angle_deg=90.0, bolt_count=6, rot=(0.0, 0.0, math.pi))
        for cz in (2.56, 3.66, 4.76):
            b.cylinder((0.76, py, cz), 0.056, 0.24, "mktr_aero_ceramic_white", segs=12, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
    t3.add_braided_hose_loom(
        a, p0=(0.86, -0.42, 1.86), p1=(1.04, -0.48, 2.75), p2=(0.98, -0.46, 3.95), p3=(0.82, -0.42, 5.20),
        radius=0.018, strands=2, segs=16, ring_segs=8, n_clamps=3,
    )
    # Armored HV diagnostics cabinet on +X w/ recessed hooded MFD, breaker bank, knuckle hinges & compression latch
    b.chamfer_box((0.88, 0.0, 1.38), (0.48, 1.18, 1.12), cut=0.03, mat="mktr_carbon_slate", bucket="plate")
    t3.add_recessed_mfd_bezel_screen(a, center=(1.122, -0.18, 1.54), width=0.52, height=0.38, depth=0.058, tile="power_grid", hood_depth=0.042, rot=(0.0, 0.0, math.pi * 0.5))
    t3.add_industrial_toggle_breaker_panel(a, center=(1.122, 0.30, 1.54), width=0.32, height=0.28, depth=0.040, cols=4, rows=2, rot=(0.0, 0.0, math.pi * 0.5))
    t3.add_compression_latch_handle(a, center=(1.124, 0.42, 1.12), width=0.12, height=0.18, depth=0.032, rot=(0.0, 0.0, math.pi * 0.5))
    t3.add_hinge_knuckle_pin(a, center=(1.12, -0.56, 1.38), length=0.64, leaf_w=0.075, leaf_t=0.014, knuckle_r=0.018, knuckles=5, rot=(0.0, 0.0, math.pi * 0.5))
    b.atlas_quad((-0.78, 0.0, 1.62), 0.88, 0.32, atlas="signage", region="danger_high_voltage", facing="-X")


def build_mktr_guideway_switch_junction_16m(b: TransitMicroBuilder) -> None:
    """5. Tier-3 AAA 16m articulated maglev beam-bending track switch junction (100% opaque Nanite)
    w/ diverging spur, 4 telescoping hydraulic rams, braided looms, junction boxes, breaker cabinet & strobe beacon."""
    a = t3.Tier3Adapter(b, palette=_MKTR_T3_PALETTE)
    # Heavy transverse steel actuator bridge girders spanning beneath the diverging rails (Z=0..1.48)
    for sx in (-6.8, -2.4, 2.2, 6.8):
        b.ibeam((sx, -2.10, 0.55), (sx, 3.60, 0.55), depth=0.46, flange_w=0.38, web_t=0.05, flange_t=0.05, mat="mk_steel_frame", roll_deg=0.0)
        for py in (-1.75, 0.65, 3.15):
            b.chamfer_box((sx, py, 0.16), (0.68, 0.72, 0.32), cut=0.04, mat="mktr_station_concrete_deck", bucket="heavy")
            t3.add_machined_anchor_flange(a, center=(sx, py, 0.32), outer_r=0.22, inner_r=0.10, height=0.055, bolt_count=6, gusset_count=4)

    # Primary straight elevated magrail track spine (X=-8..+8, Y=0, Z=0.80..2.22)
    b.chamfer_box((0.0, 0.0, 1.48), (16.00, 2.48, 1.24), cut=0.08, mat="mktr_station_concrete_deck", bucket="heavy")
    for sy in (-1.08, 1.08):
        b.chamfer_box((0.0, sy, 2.18), (16.00, 0.28, 0.24), cut=0.025, mat="mktr_carbon_slate", bucket="mech")
        b.box((0.0, sy - (0.14 if sy > 0 else -0.14), 2.22), (15.96, 0.03, 0.045), "mktr_emissive_mag_cyan", bucket="raw")
    for ci in range(24):
        cx = -7.6 + ci * 0.66
        b.box((cx, 0.0, 2.14), (0.42, 0.64, 0.09), "mktr_copper_coil", bucket="mech")
    t3.add_rivet_seam_strip(a, p0=(-7.60, -1.242, 1.66), p1=(7.60, -1.242, 1.66), width=0.048, thick=0.008, pitch=0.72, up=(0.0, -1.0, 0.0))

    # Articulated segmented curving diverging turnout guideway branching from X=-5.5 toward Y=+2.8 at X=+8.0!
    n_seg = 10
    for si in range(n_seg):
        t0 = si / n_seg
        t1 = (si + 1) / n_seg
        x0, x1 = -5.5 + t0 * 13.5, -5.5 + t1 * 13.5
        y0, y1 = 2.75 * (t0 ** 1.85), 2.75 * (t1 ** 1.85)
        xm, ym = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
        yaw = math.atan2(y1 - y0, x1 - x0)
        seg_l = math.hypot(x1 - x0, y1 - y0) * 1.04
        b.chamfer_box((xm, ym, 1.54), (seg_l, 2.12, 1.08), cut=0.05, mat="mk_armor_hull", bucket="plate", rot=(0.0, 0.0, yaw))
        b.box((xm, ym, 2.13), (seg_l * 0.72, 0.56, 0.08), "mktr_copper_coil", bucket="mech", rot=(0.0, 0.0, yaw))
        b.box((xm, ym, 2.18), (seg_l * 0.92, 1.88, 0.035), "mktr_emissive_status_green", bucket="raw", rot=(0.0, 0.0, yaw))

    # 4 massive Tier-3 telescoping hydraulic track-bending rams + braided pressure looms + maintenance catwalk & signal!
    for sx, ry in ((-1.8, -1.65), (1.8, -1.65), (4.6, -1.55), (6.8, -1.45)):
        b.chamfer_box((sx, ry, 1.14), (0.52, 0.88, 0.44), cut=0.03, mat="mk_hazard_yellow", bucket="mech")
        t3.add_telescoping_hydraulic_piston(a, p0=(sx, ry + 0.36, 1.18), p1=(sx, 0.45, 1.32), barrel_r=0.072, extend_frac=0.48, stages=2)
        t3.add_braided_hose_loom(
            a, p0=(sx - 0.16, ry - 0.34, 1.12), p1=(sx - 0.24, ry - 0.42, 0.94), p2=(sx + 0.12, ry - 0.42, 0.88), p3=(sx + 0.16, ry - 0.12, 0.96),
            radius=0.018, strands=2, segs=14, ring_segs=8, n_clamps=2,
        )
    b.perforated_grate((0.0, -1.96, 0.96), 14.8, 0.74, thick=0.04, cell_x=0.18, cell_y=0.12, bar_t=0.018, mat="mk_grate", frame_mat="mk_gunmetal")
    t3.add_grated_trench_frame(a, center=(-4.20, -1.96, 0.975), length=2.40, width=0.58, depth=0.042, bar_pitch=0.085)
    t3.add_cable_gland_junction_box(a, center=(-5.20, -1.32, 1.44), width=0.46, height=0.34, depth=0.12, glands_bottom=4, glands_side=2)
    t3.add_industrial_toggle_breaker_panel(a, center=(-3.60, -1.28, 1.48), width=0.38, height=0.28, depth=0.045, cols=4, rows=2)
    b.cylinder((-6.8, -2.06, 2.38), 0.068, 2.68, "mk_gunmetal", segs=14, bucket="mech")
    b.chamfer_box((-6.8, -2.06, 3.44), (0.34, 0.28, 0.78), cut=0.03, mat="mktr_carbon_slate", bucket="plate")
    b.cylinder((-6.98, -2.06, 3.60), 0.085, 0.03, "mktr_emissive_status_green", segs=16, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))
    b.cylinder((-6.98, -2.06, 3.28), 0.085, 0.03, "mktr_emissive_mag_cyan", segs=16, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))
    t3.add_fresnel_strobe_beacon(a, center=(-6.8, -2.06, 3.74), radius=0.065, height=0.09, guard_posts=4, emitter_mat="emi_amber")


def build_mktr_acoustic_glass_noise_barrier_8m(b: TransitMicroBuilder) -> None:
    """6. Tier-3 AAA 8m curved elevated-transit acoustic noise barrier wall (100% opaque Nanite, ZERO glass)
    w/ 5 brushed-titanium ribs, louvered acoustic attenuator panels, anchor flanges, coping & cyan guideway strip."""
    a = t3.Tier3Adapter(b, palette=_MKTR_T3_PALETTE)
    # Precast chamfered architectural concrete sound-absorber base plinth (8.0 x 0.64 x 0.78m)
    b.chamfer_box((0.0, 0.0, 0.38), (8.00, 0.64, 0.76), cut=0.045, mat="mktr_station_concrete_deck", bucket="heavy")
    b.box((0.0, -0.328, 0.62), (7.96, 0.022, 0.055), "mktr_emissive_mag_cyan", bucket="raw")
    for sx in (-3.0, -1.0, 1.0, 3.0):
        t3.add_angled_louver_vent_grille(a, center=(sx, -0.305, 0.34), width=1.42, height=0.38, depth=0.048, blade_count=6, angle_deg=24.0)
        t3.add_recessed_hex_bolt_plate(a, center=(sx, 0.315, 0.38), width=0.52, height=0.28, thick=0.016, cols=3, rows=2, rot=(-math.pi * 0.5, 0.0, 0.0))

    # 5 gracefully inward-curving brushed-titanium structural ribs rising from Z=0.76 to Z=3.24 + anchor flanges & gussets!
    rib_xs = (-3.92, -1.96, 0.0, 1.96, 3.92)
    curve_yz = [(0.0, 0.74), (0.04, 1.44), (0.14, 2.12), (0.32, 2.74), (0.58, 3.22)]
    for rx in rib_xs:
        for i in range(len(curve_yz) - 1):
            y0, z0 = curve_yz[i]
            y1, z1 = curve_yz[i + 1]
            b.beam((rx, y0, z0), (rx, y1, z1), 0.14, 0.22, "mk_armor_hull", bucket="plate")
        b.chamfer_box((rx, 0.0, 0.78), (0.28, 0.42, 0.12), cut=0.025, mat="mk_gunmetal", bucket="mech")
        t3.add_machined_anchor_flange(a, center=(rx, 0.0, 0.76), outer_r=0.18, inner_r=0.09, height=0.055, bolt_count=6, gusset_count=4)
        t3.add_gusset_bracket_rib(a, center=(rx, 0.12, 0.84), length=0.22, height=0.28, thick=0.022, flange_w=0.062, lightening_holes=1, rot=(0.0, 0.0, math.pi * 0.5))

    # 4 segmented curved 100% OPAQUE acoustic baffle & louver-slotted slate panels (REPLACES mktr_psd_clear_glass!)
    for bi in range(4):
        bx = -2.94 + bi * 1.96
        for i in range(len(curve_yz) - 1):
            y0, z0 = curve_yz[i]
            y1, z1 = curve_yz[i + 1]
            ym, zm = 0.5 * (y0 + y1), 0.5 * (z0 + z1)
            seg_h = math.hypot(y1 - y0, z1 - z0)
            ang = math.atan2(y1 - y0, z1 - z0)
            b.chamfer_box((bx, ym, zm), (1.82, 0.036, seg_h + 0.01), cut=0.008, mat="mktr_carbon_slate", bucket="plate", rot=(-ang, 0.0, 0.0))
            b.box((bx, ym - 0.020, zm), (1.82, 0.016, 0.036), "mk_armor_hull", bucket="fine", rot=(-ang, 0.0, 0.0))
            if i in (1, 2):
                t3.add_angled_louver_vent_grille(a, center=(bx, ym - 0.014, zm), width=1.56, height=seg_h * 0.72, depth=0.036, blade_count=5, angle_deg=20.0, rot=(-ang, 0.0, 0.0))
    # Continuous top aerodynamic sound-diffractor lip rail w/ coping trim & rivet seam strip
    b.chamfer_box((0.0, 0.60, 3.24), (8.00, 0.28, 0.12), cut=0.025, mat="mktr_maglev_livery_teal", bucket="plate")
    t3.add_architectural_coping_drip_trim(a, center=(0.0, 0.60, 3.26), length=7.92, width=0.26, height=0.06, joints=4)
    t3.add_rivet_seam_strip(a, p0=(-3.80, -0.322, 0.72), p1=(3.80, -0.322, 0.72), width=0.042, thick=0.008, pitch=0.40, up=(0.0, -1.0, 0.0))


def build_mktr_street_tram_articulated_car_12m(b: TransitMicroBuilder) -> None:
    """7. Tier-3 AAA 12m low-floor articulated sci-fi street tram car (100% opaque Nanite, ZERO glass,
    SmartObject bounds preserved) w/ armored dark-slate visor canopy, sliding door tracks, louvers, heatsinks & pantograph."""
    a = t3.Tier3Adapter(b, palette=_MKTR_T3_PALETTE)
    # ZERO road wheels! Bi-directional low-floor articulated 2-section sci-fi promenade tram (X=-6.2..+6.2m)!
    for side in (-1.0, 1.0):
        st = [
            (side * 0.46, b.maglev_section_yz(1.36, 0.26, 3.22, pinch_top=0.84, chin_z=0.30)),
            (side * 3.85, b.maglev_section_yz(1.38, 0.26, 3.24, pinch_top=0.84, chin_z=0.30)),
            (side * 4.65, b.maglev_section_yz(1.34, 0.28, 3.16, pinch_top=0.80, chin_z=0.32)),
            (side * 5.20, b.maglev_section_yz(1.20, 0.30, 2.38, pinch_top=0.72, chin_z=0.36)),
            (side * 5.88, b.maglev_section_yz(0.92, 0.34, 1.46, pinch_top=0.66, chin_z=0.40)),
            (side * 6.26, b.maglev_section_yz(0.62, 0.40, 1.18, pinch_top=0.62, chin_z=0.44)),
        ]
        if side < 0:
            st = list(reversed(st))
        b.loft_x_stations(st, mat="mktr_aero_ceramic_white", bucket="smooth")

        # Iconic futuristic warm-amber urban tram livery lower skirt!
        sk_st = [
            (side * 0.46, b.maglev_section_yz(1.40, 0.32, 0.86, pinch_top=0.98, chin_z=0.5)),
            (side * 3.85, b.maglev_section_yz(1.41, 0.32, 0.86, pinch_top=0.98, chin_z=0.5)),
            (side * 5.35, b.maglev_section_yz(1.22, 0.34, 0.84, pinch_top=0.94, chin_z=0.5)),
            (side * 6.18, b.maglev_section_yz(0.72, 0.40, 0.78, pinch_top=0.90, chin_z=0.5)),
        ]
        if side < 0:
            sk_st = list(reversed(sk_st))
        b.loft_x_stations(sk_st, mat="mktr_tram_livery_amber", bucket="smooth", cap_start=False, cap_end=False)

        # Ultra-sleek 100% OPAQUE curved carbon-slate armored driver canopy visor + chrome mullions (ZERO glass!)
        cab_st = [
            (side * 4.58, [(0.0, 1.34), (1.36, 1.34), (1.30, 2.74), (0.98, 3.16), (-0.98, 3.16), (-1.30, 2.74), (-1.36, 1.34)]),
            (side * 5.28, [(0.0, 1.24), (1.28, 1.24), (1.16, 2.66), (0.88, 2.98), (-0.88, 2.98), (-1.16, 2.66), (-1.28, 1.24)]),
            (side * 5.88, [(0.0, 1.18), (1.06, 1.18), (0.92, 2.18), (0.68, 2.46), (-0.68, 2.46), (-0.92, 2.18), (-1.06, 1.18)]),
            (side * 6.22, [(0.0, 1.14), (0.76, 1.14), (0.64, 1.62), (0.46, 1.76), (-0.46, 1.76), (-0.64, 1.62), (-0.76, 1.14)]),
        ]
        if side < 0:
            cab_st = list(reversed(cab_st))
        b.loft_x_stations(cab_st, mat="mktr_carbon_slate", bucket="mech")
        b.beam((side * 4.62, 0.0, 3.16), (side * 6.18, 0.0, 1.72), 0.058, 0.055, "mk_armor_hull", bucket="mech")
        # Sleek dark carbon-slate lower windshield mullion collar & top brow visor strip
        b.chamfer_box((side * 4.92, 0.0, 3.06), (0.74, 2.02, 0.16), cut=0.06, mat="mktr_carbon_slate", bucket="mech",
                      rot=(0.0, side * math.radians(16.0), 0.0))
        b.box((side * 5.30, 0.0, 2.96), (0.08, 1.36, 0.12), "mktr_emissive_mag_cyan", bucket="raw")
        # Nose optical proximity lidar & access hatch strictly inside X <= 6.26m!
        t3.add_holo_projector_emitter_lens(a, center=(side * 5.98, 0.0, 1.36), radius=0.072, height=0.052, rot=(0.0, side * math.radians(56.0), 0.0))

        # Sleek angled LED blade headlights/taillights along clean nose cheek!
        lamp_mat = "mktr_emissive_headlight_warm" if side > 0 else "mktr_emissive_brake_red"
        for sy in (-1.0, 1.0):
            rot_side = (0.0, 0.0, 0.0 if sy < 0 else math.pi)
            b.beam((side * 5.55, sy * 1.12, 1.04), (side * 6.24, sy * 0.56, 0.96), 0.065, 0.075, lamp_mat, bucket="raw")
            b.beam((side * 5.52, sy * 1.15, 0.94), (side * 6.20, sy * 0.58, 0.86), 0.032, 0.032, "mktr_emissive_mag_cyan", bucket="raw")

        # Expansive low-floor 100% OPAQUE armored side window bays + bi-parting doors w/ Tier-3 tracks & keypads!
        for sy in (-1.0, 1.0):
            rot_side = (0.0, 0.0, 0.0 if sy < 0 else math.pi)
            b.box((side * 2.55, sy * 1.385, 1.98), (4.10, 0.036, 1.44), "mktr_carbon_slate", bucket="fine")
            t3.add_rivet_seam_strip(a, p0=(side * 0.65, sy * 1.402, 0.92), p1=(side * 4.55, sy * 1.402, 0.92), width=0.036, thick=0.008, pitch=0.38, up=(0.0, sy, 0.0))
            for wx_off in (1.28, 2.68, 4.02):
                wx = side * wx_off
                if abs(wx_off - 2.68) < 0.1:
                    b.chamfer_box((wx, sy * 1.395, 1.62), (1.32, 0.042, 2.38), cut=0.03, mat="mk_armor_hull", bucket="mech")
                    b.chamfer_box((wx, sy * 1.412, 1.72), (1.06, 0.018, 1.82), cut=0.016, mat="mk_steel_dark", bucket="fine")
                    b.box((wx, sy * 1.424, 1.72), (0.026, 0.014, 1.78), "mk_chrome", bucket="fine")
                    b.box((wx, sy * 1.428, 2.76), (1.14, 0.014, 0.048), "mktr_emissive_status_green", bucket="raw")
                    t3.add_sliding_door_track_and_seal(a, center=(wx, sy * 1.385, 2.86), length=1.30, track_w=0.048, track_h=0.038, is_overhead=True, rot=rot_side)
                    t3.add_keypad_access_terminal(a, center=(wx + side * 0.72, sy * 1.402, 1.18), width=0.095, height=0.145, depth=0.020, rot=rot_side)
                else:
                    b.chamfer_box((wx, sy * 1.405, 1.98), (1.18, 0.022, 1.28), cut=0.016, mat="mk_steel_dark", bucket="mech")
                    b.box((wx, sy * 1.420, 2.56), (1.04, 0.012, 0.036), "mktr_emissive_headlight_warm", bucket="raw")
                    b.box((wx, sy * 1.420, 1.38), (1.04, 0.012, 0.024), "mk_chrome", bucket="fine")
                    b.contoured_cushion((wx, sy * 0.96, 1.14), 0.92, 0.40, 0.12, bolster_h=0.012, mat="mktr_seat_fabric_blue")
            b.box((side * 2.85, sy * 1.42, 0.28), (4.65, 0.032, 0.055), "mktr_emissive_mag_cyan", bucket="raw")
        # Vertical stainless passenger interior grab stanchion poles
        for px in (1.1, 2.1, 3.3, 4.2):
            b.tube((side * px, 0.0, 0.42), (side * px, 0.0, 3.04), 0.022, "mk_chrome", segs=10)

        # Recessed low-floor guided mag-rail bogie trucks + ribbed roof aerodynamic HVAC louvers & heatsinks!
        b.chamfer_box((side * 2.85, 0.0, 0.18), (2.40, 1.88, 0.24), cut=0.04, mat="mktr_carbon_slate", bucket="mech")
        b.chamfer_box((side * 2.85, 0.0, 0.10), (2.10, 0.92, 0.12), cut=0.02, mat="mktr_copper_coil", bucket="fine")
        b.chamfer_box((side * 2.65, 0.0, 3.30), (3.80, 1.56, 0.18), cut=0.10, mat="mktr_carbon_slate", bucket="plate")
        t3.add_angled_louver_vent_grille(a, center=(side * 2.65, 0.0, 3.40), width=2.40, height=0.88, depth=0.042, blade_count=8, angle_deg=22.0, rot=(-math.pi * 0.5, 0.0, 0.0))
        t3.add_cooling_fin_heatsink_block(a, center=(side * 1.05, 0.0, 3.40), width=0.58, depth=0.08, height=0.68, fin_count=10, rot=(-math.pi * 0.5, 0.0, 0.0))
        b.chamfer_box((side * 2.65, 0.0, 3.38), (3.20, 0.36, 0.10), cut=0.04, mat="mktr_maglev_livery_teal", bucket="mech")

    # Central articulated rubber accordion bellows + folded diamond inductive collector pantograph!
    b.accordion_bellows(0.0, length=0.96, half_w=1.22, z_bot=0.38, z_top=3.14, n_folds=6)
    b.beam((2.10, 0.0, 3.44), (2.78, 0.0, 3.74), 0.045, 0.045, "mk_chrome", bucket="mech")
    b.beam((2.78, 0.0, 3.74), (2.22, 0.0, 3.96), 0.040, 0.040, "mk_chrome", bucket="mech")
    b.box((2.22, 0.0, 3.98), (0.22, 1.24, 0.045), "mktr_copper_coil", bucket="fine")


def build_mktr_monorail_tunnel_portal_12m(b: TransitMicroBuilder) -> None:
    """8. Tier-3 AAA 12m futuristic rail/monorail tunnel portal arch (100% opaque Nanite)
    w/ acoustic pressure-wave baffles, anchor flanges, louver vents, hooded signal MFD, coping & Fresnel beacons."""
    a = t3.Tier3Adapter(b, palette=_MKTR_T3_PALETTE)
    # Massive beveled architectural concrete & titanium wing-wall piers flanking the 7.6m wide rail bore (Z=0..6.8m)
    for sx in (-4.82, 4.82):
        side = -1.0 if sx < 0 else 1.0
        b.chamfer_box((sx, 0.0, 3.30), (2.36, 4.40, 6.60), cut=0.18, mat="mktr_station_concrete_deck", bucket="heavy")
        b.chamfer_box((sx, -2.24, 3.30), (1.76, 0.22, 6.10), cut=0.06, mat="mk_armor_hull", bucket="plate")
        # Side maintenance inspection catwalk grate & glowing cyan portal edge + Tier-3 louvers, bolt plates & junction box!
        in_x = sx - side * 1.42
        b.perforated_grate((in_x, 0.0, 0.88), 0.72, 4.20, thick=0.045, cell_x=0.14, cell_y=0.18, bar_t=0.018, mat="mk_grate", frame_mat="mk_gunmetal")
        b.box((sx - side * 1.20, -2.22, 2.85), (0.08, 0.04, 4.20), "mktr_emissive_mag_cyan", bucket="raw")
        t3.add_angled_louver_vent_grille(a, center=(sx, -2.355, 4.65), width=1.22, height=0.88, depth=0.058, blade_count=7, angle_deg=24.0)
        t3.add_recessed_hex_bolt_plate(a, center=(sx, -2.355, 2.40), width=1.08, height=0.64, thick=0.020, cols=4, rows=2, rot=(math.pi * 0.5, 0.0, 0.0))
        t3.add_rivet_seam_strip(a, p0=(sx - side * 0.78, -2.352, 0.45), p1=(sx - side * 0.78, -2.352, 6.15), width=0.052, thick=0.010, pitch=0.38, up=(0.0, -1.0, 0.0))
        t3.add_cable_gland_junction_box(a, center=(sx, -2.36, 1.32), width=0.46, height=0.36, depth=0.11, glands_bottom=4, glands_side=2)
        t3.add_gusset_bracket_rib(a, center=(in_x + side * 0.16, -1.80, 0.44), length=0.48, height=0.42, thick=0.028, flange_w=0.085, lightening_holes=2, rot=(0.0, 0.0, math.pi if side > 0 else 0.0))

    # Sculpted vaulted concrete & titanium headwall entablature spanning above the clear 7.4m x 5.2m train bore!
    b.chamfer_box((0.0, 0.0, 6.08), (12.00, 4.60, 1.64), cut=0.16, mat="mktr_station_concrete_deck", bucket="heavy")
    b.chamfer_box((0.0, -2.32, 6.08), (11.60, 0.24, 1.22), cut=0.08, mat="mk_armor_hull", bucket="plate")
    t3.add_architectural_coping_drip_trim(a, center=(0.0, -2.26, 6.86), length=11.60, width=0.42, height=0.12, joints=5)
    # Recessed dark interior tunnel bore liner shell so portal reads deep and authentic from any angle!
    b.box((0.0, 2.15, 2.75), (7.50, 0.14, 5.50), "mk_steel_dark", bucket="raw")
    b.box((0.0, 0.0, 5.22), (7.60, 4.40, 0.14), "mktr_carbon_slate", bucket="mech")

    # 3 stepped projecting aerodynamic micro-pressure-wave acoustic hood ribs framing the mouth (-Y=-2.3..-3.8m)!
    for ri, ry in enumerate((-2.55, -3.15, -3.75)):
        arch_s = 1.0 - ri * 0.03
        for sx in (-3.85 * arch_s, 3.85 * arch_s):
            b.chamfer_box((sx, ry, 2.75), (0.36, 0.34, 5.48), cut=0.04, mat="mktr_carbon_slate", bucket="plate")
        b.chamfer_box((0.0, ry, 5.52), (8.06 * arch_s, 0.34, 0.42), cut=0.05, mat="mktr_carbon_slate", bucket="plate")
        b.box((0.0, ry - 0.18, 5.34), (7.20 * arch_s, 0.025, 0.055), "mktr_emissive_mag_cyan", bucket="raw")

    # Central elevated track-bed slab + drain trench + solid-backed portal sector signage, MFD & Fresnel entry beacons!
    b.chamfer_box((0.0, -0.45, 0.22), (7.60, 5.40, 0.44), cut=0.04, mat="mktr_carbon_slate", bucket="heavy")
    t3.add_grated_trench_frame(a, center=(0.0, -0.45, 0.442), length=4.80, width=0.58, depth=0.045, bar_pitch=0.085, rot=(0.0, 0.0, math.pi * 0.5))
    for sy_r in (-1.45, 1.45):
        b.box((sy_r, -0.45, 0.46), (0.36, 5.35, 0.06), "mktr_copper_coil", bucket="mech")
    b.chamfer_box((0.0, -2.46, 6.18), (3.80, 0.06, 0.88), cut=0.02, mat="mktr_carbon_slate", bucket="mech")
    b.atlas_quad((0.0, -2.502, 6.18), 3.48, 0.72, atlas="signage", region="sector_07_transit", facing="-Y")
    t3.add_recessed_mfd_bezel_screen(a, center=(-3.10, -2.44, 6.18), width=1.18, height=0.68, depth=0.065, tile="flight_departures", hood_depth=0.045)
    t3.add_industrial_toggle_breaker_panel(a, center=(3.10, -2.44, 6.18), width=0.68, height=0.48, depth=0.055, cols=4, rows=2)
    for bx in (-4.40, 4.40):
        t3.add_fresnel_strobe_beacon(a, center=(bx, -2.42, 6.86), radius=0.125, height=0.24, guard_posts=4, emitter_mat="emi_red")


# ===========================================================================
# GROUP 2 — STATION PLATFORM & PASSENGER FLOW (Parts 9 - 16)
# ===========================================================================

def build_mktr_platform_screen_door_bay_8m(b: TransitMicroBuilder) -> None:
    """9. Tier-3 AAA 8m automated Platform Screen Door (PSD) wall (100% opaque Nanite, ZERO glass)
    w/ 4 armored slate-and-titanium door bays, sliding door tracks, hooded arrival MFDs, keypads & anchor flanges."""
    a = t3.Tier3Adapter(b, palette=_MKTR_T3_PALETTE)
    # Brushed-titanium floor threshold sill with glowing green/cyan train-alignment boarding strips (8.0 x 0.62 x 0.10m)
    b.chamfer_box((0.0, 0.0, 0.05), (8.00, 0.62, 0.10), cut=0.02, mat="mk_armor_hull", bucket="heavy")
    b.box((0.0, -0.26, 0.105), (7.92, 0.06, 0.016), "mktr_emissive_mag_cyan", bucket="raw")
    b.box((-2.00, -0.14, 0.105), (1.76, 0.045, 0.016), "mktr_emissive_status_green", bucket="raw")
    b.box((2.00, -0.14, 0.105), (1.76, 0.045, 0.016), "mktr_emissive_status_green", bucket="raw")

    # 5 slender brushed-titanium & carbon-slate structural mullions framing 4 full-height bays (Z=0.10..2.62)!
    for mx in (-3.92, -1.96, 0.0, 1.96, 3.92):
        b.chamfer_box((mx, 0.0, 1.38), (0.16, 0.24, 2.56), cut=0.02, mat="mk_armor_hull", bucket="plate")
        b.box((mx, -0.128, 1.44), (0.04, 0.016, 2.16), "mktr_carbon_slate", bucket="fine")
        t3.add_machined_anchor_flange(a, center=(mx, 0.0, 0.10), outer_r=0.14, inner_r=0.075, height=0.045, bolt_count=6, gusset_count=3)
        t3.add_rivet_seam_strip(a, p0=(mx, 0.124, 0.28), p1=(mx, 0.124, 2.48), width=0.036, thick=0.008, pitch=0.22, up=(0.0, 1.0, 0.0))
        # Emergency door-release manual switch & keypad on central piers
        if abs(mx) < 2.2:
            t3.add_keypad_access_terminal(a, center=(mx, -0.128, 1.18), width=0.11, height=0.18, depth=0.028)

    # Tier-3 precision overhead & sill sliding-door tracks spanning the central boarding bays
    t3.add_sliding_door_track_and_seal(a, center=(0.0, -0.02, 2.58), length=7.72, track_w=0.12, track_h=0.068, is_overhead=True)
    t3.add_sliding_door_track_and_seal(a, center=(0.0, -0.02, 0.10), length=7.72, track_w=0.12, track_h=0.036, is_overhead=False)

    # 4 full-height 100% OPAQUE armored carbon-slate & titanium screen bays (REPLACES mktr_psd_clear_glass!)
    for bi, bx in enumerate((-2.94, -0.98, 0.98, 2.94)):
        if bi in (1, 2):
            # Bi-parting sliding opaque door leaves (slightly parted to show boarding action!)
            for s_leaf in (-1.0, 1.0):
                lx = bx + s_leaf * 0.56
                b.chamfer_box((lx, -0.02, 1.36), (0.76, 0.034, 2.42), cut=0.012, mat="mktr_carbon_slate", bucket="plate")
                b.chamfer_box((lx, -0.02, 0.58), (0.72, 0.044, 0.78), cut=0.010, mat="mk_armor_hull", bucket="mech")
                b.box((lx, -0.02, 2.54), (0.78, 0.048, 0.075), "mk_chrome", bucket="fine")
                b.box((lx - s_leaf * 0.37, -0.02, 1.36), (0.032, 0.044, 2.42), "mktr_rubber_bumper", bucket="fine")
                b.box((lx, -0.042, 1.24), (0.72, 0.010, 0.075), "mktr_maglev_livery_teal", bucket="raw")
                b.box((lx, -0.042, 1.98), (0.64, 0.010, 0.026), "mktr_emissive_mag_cyan", bucket="raw")
        else:
            b.chamfer_box((bx, 0.02, 1.36), (1.80, 0.038, 2.46), cut=0.014, mat="mktr_carbon_slate", bucket="plate")
            b.chamfer_box((bx, 0.02, 0.54), (1.76, 0.052, 0.72), cut=0.012, mat="mk_armor_hull", bucket="mech")
            b.box((bx, -0.002, 1.24), (1.76, 0.012, 0.075), "mktr_maglev_livery_teal", bucket="raw")
            b.box((bx, -0.002, 1.34), (1.76, 0.012, 0.022), "mktr_aero_ceramic_white", bucket="raw")
            t3.add_angled_louver_vent_grille(a, center=(bx, -0.006, 1.96), width=1.42, height=0.82, depth=0.044, blade_count=7, angle_deg=22.0)
            t3.add_recessed_hex_bolt_plate(a, center=(bx, 0.048, 0.54), width=0.58, height=0.28, thick=0.014, cols=3, rows=2, rot=(-math.pi * 0.5, 0.0, 0.0))

    # Sleek continuous overhead linear-operator header fascia (Z=2.62..3.15) w/ hooded arrival MFDs & dual signage!
    b.chamfer_box((0.0, 0.0, 2.88), (8.02, 0.42, 0.54), cut=0.04, mat="mktr_aero_ceramic_white", bucket="plate")
    b.box((0.0, -0.218, 2.66), (7.94, 0.018, 0.045), "mktr_emissive_status_green", bucket="raw")
    for sy_s, face in ((-1.0, "-Y"), (1.0, "+Y")):
        rot_f = (0.0, 0.0, 0.0 if sy_s < 0 else math.pi)
        t3.add_recessed_mfd_bezel_screen(a, center=(0.0, sy_s * 0.212, 2.90), width=2.36, height=0.34, depth=0.036, tile="flight_departures", hood_depth=0.028, rot=rot_f)
        for sx in (-2.72, 2.72):
            b.box((sx, sy_s * 0.205, 2.90), (2.06, 0.024, 0.36), "mktr_carbon_slate", bucket="fine")
            b.atlas_quad((sx, sy_s * 0.224, 2.90), 1.94, 0.30, atlas="signage", region="sector_07_transit", facing=face)
    for tx in (-3.6, -2.4, -1.2, 0.0, 1.2, 2.4, 3.6):
        b.cylinder((tx, 0.0, 2.58), 0.048, 0.09, "mk_chrome", segs=12, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
        b.hex_bolt((tx, -0.24, 0.105), radius=0.015, mat="mk_chrome")
        b.hex_bolt((tx, 0.24, 0.105), radius=0.015, mat="mk_chrome")
    for gx in (-2.94, 2.94):
        b.tube((gx - 0.72, -0.10, 1.04), (gx + 0.72, -0.10, 1.04), 0.018, "mk_chrome", segs=10)
        b.tube((gx - 0.72, -0.02, 1.04), (gx - 0.72, -0.10, 1.04), 0.016, "mk_chrome", segs=8)
        b.tube((gx + 0.72, -0.02, 1.04), (gx + 0.72, -0.10, 1.04), 0.016, "mk_chrome", segs=8)


def build_mktr_contactless_fare_gate_bank_6m(b: TransitMicroBuilder) -> None:
    """10. Tier-3 AAA 6m 4-lane biometric/contactless station fare gate bank (100% opaque Nanite, ZERO glass)
    w/ composite armored flapper paddles, hooded OLED tap consoles, keypads, anchor flanges & service hatches."""
    a = t3.Tier3Adapter(b, palette=_MKTR_T3_PALETTE)
    # Flush brushed-steel floor cabling mat spanning all 4 lanes (6.0 x 1.88 x 0.05m) + recessed cable trench grates
    b.chamfer_box((0.0, 0.0, 0.025), (6.00, 1.88, 0.05), cut=0.02, mat="mktr_station_concrete_deck", bucket="heavy")
    for tx in (-2.14, -0.90, 0.34, 1.86):
        t3.add_grated_trench_frame(a, center=(tx, 0.0, 0.048), length=0.72, width=0.22, depth=0.032, bar_pitch=0.055)

    # 5 sleek boat-nosed pearlescent-white & titanium gate consoles (3 standard lanes + 1 wide ADA lane!)
    xs = (-2.76, -1.52, -0.28, 0.96, 2.76)
    for idx, gx in enumerate(xs):
        b.chamfer_box((gx, 0.0, 0.56), (0.30, 1.66, 1.02), cut=0.10, mat="mktr_aero_ceramic_white", bucket="plate")
        b.chamfer_box((gx, 0.0, 1.09), (0.28, 1.60, 0.045), cut=0.08, mat="mktr_carbon_slate", bucket="mech")
        t3.add_machined_anchor_flange(a, center=(gx, 0.0, 0.05), outer_r=0.145, inner_r=0.075, height=0.045, bolt_count=6, gusset_count=3)
        # Sloped front contactless palm/wrist NFC tap reader pad + Tier-3 keypad & optical scan lens!
        b.chamfer_box((gx, -0.76, 1.08), (0.22, 0.26, 0.055), cut=0.02, mat="mk_gunmetal", bucket="fine", rot=(math.radians(24.0), 0.0, 0.0))
        b.ring((gx, -0.77, 1.115), 0.072, 0.054, 0.014, "mktr_emissive_mag_cyan", segs=18, bucket="raw", rot=(math.radians(24.0), 0.0, 0.0))
        t3.add_holo_projector_emitter_lens(a, center=(gx, -0.50, 1.112), radius=0.056, height=0.032)
        t3.add_recessed_mfd_bezel_screen(a, center=(gx, -0.18, 1.112), width=0.20, height=0.24, depth=0.026, tile="flight_departures", hood_depth=0.018, rot=(-math.pi * 0.5, 0.0, 0.0))
        # Side cooling louver vent & compression service hatch latch on outer/inner flanks
        side_s = -1.0 if idx == 0 else 1.0
        rot_s = (0.0, 0.0, -math.pi * 0.5 if side_s < 0 else math.pi * 0.5)
        t3.add_angled_louver_vent_grille(a, center=(gx + side_s * 0.148, 0.36, 0.56), width=0.44, height=0.38, depth=0.026, blade_count=6, angle_deg=24.0, rot=rot_s)
        t3.add_recessed_hex_bolt_plate(a, center=(gx + side_s * 0.150, -0.36, 0.52), width=0.38, height=0.28, thick=0.012, cols=3, rows=2, rot=(0.0, side_s * math.pi * 0.5, 0.0))
        # Front & back green GO / red STOP lane status indicator chevrons + biometric access terminal!
        for sy_s in (-1.0, 1.0):
            glow = "mktr_emissive_status_green" if idx != 2 else "mktr_emissive_brake_red"
            b.box((gx, sy_s * 0.835, 0.72), (0.14, 0.018, 0.14), glow, bucket="raw")
            b.box((gx, sy_s * 0.835, 0.36), (0.04, 0.016, 0.42), "mktr_emissive_mag_cyan", bucket="raw")
        t3.add_keypad_access_terminal(a, center=(gx, 0.825, 0.88), width=0.14, height=0.18, depth=0.026, rot=(0.0, 0.0, math.pi))

    # Bi-parting 100% OPAQUE beveled carbon-slate & teal composite barrier flapper paddles (REPLACES mktr_canopy_glass!)
    for li in range(4):
        x0, x1 = xs[li] + 0.15, xs[li + 1] - 0.15
        xm = 0.5 * (x0 + x1)
        gap = x1 - x0
        if li == 2:
            continue  # Lane 3 retracted open!
        pw = gap * 0.46
        for s_p in (-1.0, 1.0):
            px = xm + s_p * (gap * 0.25)
            b.chamfer_box((px, 0.0, 0.64), (pw, 0.030, 0.68), cut=0.012, mat="mktr_carbon_slate", bucket="mech")
            b.box((px, 0.0, 0.64), (pw * 0.78, 0.036, 0.12), "mktr_maglev_livery_teal", bucket="fine")
            b.box((px - s_p * pw * 0.48, 0.0, 0.64), (0.024, 0.038, 0.68), "mktr_emissive_mag_cyan", bucket="raw")


def build_mktr_station_escalator_bank_8m(b: TransitMicroBuilder) -> None:
    """11. Tier-3 AAA Dual-lane 8m parallel futuristic station escalator bank (100% opaque Nanite, ZERO glass)
    w/ 44 grooved steps, ribbed titanium-and-slate balustrades, comb trench grates, louver panels & control stations."""
    a = t3.Tier3Adapter(b, palette=_MKTR_T3_PALETTE)
    # Lower landing deck (X=-4.0..-2.8, Z=0..0.28) & upper mezzanine comb deck (X=+2.8..+4.0, Z=3.72..4.02)
    b.chamfer_box((-3.38, 0.0, 0.14), (1.36, 3.04, 0.28), cut=0.03, mat="mk_armor_hull", bucket="heavy")
    b.chamfer_box((3.38, 0.0, 3.88), (1.36, 3.04, 0.28), cut=0.03, mat="mk_armor_hull", bucket="heavy")
    # Recessed comb-plate inspection trench grates at lower & upper landings
    for ly in (-0.74, 0.74):
        t3.add_grated_trench_frame(a, center=(-3.76, ly, 0.275), length=0.92, width=0.38, depth=0.045, bar_pitch=0.065, rot=(0.0, 0.0, math.pi * 0.5))
        t3.add_grated_trench_frame(a, center=(+3.76, ly, 4.015), length=0.92, width=0.38, depth=0.045, bar_pitch=0.065, rot=(0.0, 0.0, math.pi * 0.5))

    # Sloped heavy steel structural truss underbelly chassis bridging lower to upper landings!
    truss_poly = [(-2.80, 0.0), (2.82, 3.66), (2.82, 4.02), (-2.80, 0.28)]
    b.extrude_poly(truss_poly, 2.98, axis="Y", center=(0.0, 0.0, 0.0), mat="mktr_carbon_slate", bucket="heavy")
    b.beam((-2.72, 0.0, 0.04), (2.78, 0.0, 3.66), 2.82, 0.08, "mk_armor_hull", bucket="plate")
    # Under-landing cantilever gussets, motor-room heatsinks & junction boxes tucked cleanly under belly
    for sy_u in (-1.12, 1.12):
        t3.add_gusset_bracket_rib(a, center=(2.82, sy_u, 3.24), length=0.52, height=0.46, thick=0.028, flange_w=0.085, lightening_holes=2)
        t3.add_cooling_fin_heatsink_block(a, center=(-1.10, sy_u * 0.85, 1.02), width=0.64, depth=0.14, height=0.22, fin_count=12, rot=(0.0, -math.atan2(3.66, 5.62), 0.0))
        t3.add_cable_gland_junction_box(a, center=(1.40, sy_u * 0.88, 2.66), width=0.34, height=0.24, depth=0.10, glands_bottom=3, glands_side=1, rot=(0.0, 0.0, 0.0 if sy_u < 0 else math.pi))

    # Twin parallel escalator lanes (Y=-0.74 UP lane, Y=+0.74 DOWN lane) with 22 individual grooved treads each!
    n_steps = 22
    for ly, arrow_mat in ((-0.74, "mktr_emissive_status_green"), (0.74, "mktr_emissive_mag_cyan")):
        b.box((-3.18, ly, 0.29), (0.58, 0.96, 0.02), arrow_mat, bucket="raw")
        b.box((3.18, ly, 4.03), (0.58, 0.96, 0.02), arrow_mat, bucket="raw")
        for si in range(n_steps):
            t = (si + 0.5) / n_steps
            sx = -2.74 + t * 5.48
            sz = 0.24 + t * 3.66
            b.box((sx, ly, sz), (0.28, 1.06, 0.14), "mk_gunmetal", bucket="mech")
            b.box((sx, ly, sz + 0.074), (0.26, 1.02, 0.014), "mk_chrome", bucket="fine")
            for ey in (-0.50, 0.50):
                b.box((sx, ly + ey, sz + 0.076), (0.26, 0.036, 0.016), "mktr_tactile_hazard_yellow", bucket="fine")

    # 3 OPAQUE Tier-3 ribbed titanium-and-slate architectural balustrades (REPLACES mktr_psd_clear_glass!)
    incline = math.atan2(3.68, 5.52)
    for by in (-1.44, 0.0, 1.44):
        # Solid brushed-titanium structural balustrade skirt core + recessed dark slate channel
        g_poly = [(-3.68, 0.28), (-2.76, 0.28), (2.76, 3.96), (3.68, 3.96), (3.68, 4.88), (2.68, 4.88), (-2.84, 1.20), (-3.68, 1.20)]
        b.extrude_poly(g_poly, 0.064, axis="Y", center=(0.0, by, 0.0), mat="mktr_carbon_slate", bucket="plate")
        # 7 sloped architectural titanium-and-teal structural stanchion ribs spanning the balustrade incline
        for ri in range(7):
            frac = ri / 6.0
            rx = -2.64 + frac * 5.28
            rz = 0.36 + frac * 3.52
            b.chamfer_box((rx, by, rz + 0.44), (0.12, 0.11, 0.88), cut=0.016, mat="mk_armor_hull", bucket="mech")
            b.box((rx, by, rz + 0.44), (0.04, 0.122, 0.72), "mktr_maglev_livery_teal", bucket="fine")
        # Continuous black rubber moving handrail looping smoothly over top + glowing cyan under-strip!
        b.tube((-3.68, by, 1.26), (-2.82, by, 1.26), 0.044, "mktr_rubber_bumper", segs=12)
        b.tube((-2.82, by, 1.26), (2.70, by, 4.94), 0.044, "mktr_rubber_bumper", segs=12)
        b.tube((2.70, by, 4.94), (3.68, by, 4.94), 0.044, "mktr_rubber_bumper", segs=12)
        b.beam((-2.78, by, 1.18), (2.68, by, 4.86), 0.072, 0.032, "mktr_emissive_mag_cyan", bucket="raw")
        # Sculpted titanium rounded newel heads at bottom & top entries!
        b.cylinder((-3.68, by, 0.78), 0.48, 0.14, "mk_armor_hull", segs=18, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))
        b.cylinder((3.68, by, 4.46), 0.48, 0.14, "mk_armor_hull", segs=18, bucket="mech", rot=(math.pi * 0.5, 0.0, 0.0))
        # Outer balustrade side cladding: diagonal rivet seam strips, louver vents & inspection bolt plates
        if abs(by) > 0.5:
            sy_s = -1.0 if by < 0 else 1.0
            rot_side = (0.0, 0.0, 0.0) if sy_s < 0 else (0.0, 0.0, math.pi)
            t3.add_rivet_seam_strip(a, p0=(-2.68, by + sy_s * 0.056, 0.42), p1=(2.68, by + sy_s * 0.056, 3.98), width=0.052, thick=0.010, pitch=0.22, up=(0.0, sy_s, 0.0))
            for frac in (0.25, 0.50, 0.75):
                vx = -2.60 + frac * 5.20
                vz = 0.78 + frac * 3.45
                t3.add_angled_louver_vent_grille(a, center=(vx, by + sy_s * 0.042, vz), width=0.68, height=0.38, depth=0.042, blade_count=6, angle_deg=24.0, rot=(0.0, -sy_s * incline, 0.0 if sy_s < 0 else math.pi))
            t3.add_recessed_hex_bolt_plate(a, center=(-3.38, by + sy_s * 0.068, 0.62), width=0.38, height=0.26, thick=0.016, cols=3, rows=2, rot=(sy_s * (-math.pi * 0.5), 0.0, 0.0))
            t3.add_recessed_hex_bolt_plate(a, center=(+3.38, by + sy_s * 0.068, 4.30), width=0.38, height=0.26, thick=0.016, cols=3, rows=2, rot=(sy_s * (-math.pi * 0.5), 0.0, 0.0))
    # Maintenance e-stop & directional key-switch control panels on center divider newels (-X & +X)
    t3.add_keypad_access_terminal(a, center=(-4.10, 0.0, 0.88), width=0.14, height=0.22, depth=0.042, rot=(0.0, 0.0, -math.pi * 0.5))
    t3.add_industrial_toggle_breaker_panel(a, center=(+4.10, 0.0, 4.56), width=0.18, height=0.22, depth=0.042, cols=3, rows=2, rot=(0.0, 0.0, math.pi * 0.5))


def build_mktr_panoramic_turbolift_car_4m(b: TransitMicroBuilder) -> None:
    """12. Tier-3 AAA Sleek 4m mag-drive station turbolift cabin (100% opaque Nanite, ZERO glass, SmartObject
    interior clearance & control panel preserved) w/ armored louver bays, door tracks, dampers & holo console."""
    a = t3.Tier3Adapter(b, palette=_MKTR_T3_PALETTE)
    # Sculpted hexagonal-chamfered pearlescent-white & carbon-slate lower drive chassis (Z=0..0.44)
    b.chamfer_box((0.0, 0.0, 0.22), (3.12, 2.74, 0.44), cut=0.42, mat="mktr_carbon_slate", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 0.45), (2.88, 2.52, 0.04), cut=0.38, mat="mktr_station_concrete_deck", bucket="plate")
    b.chamfer_box((0.0, 0.0, 0.06), (2.94, 2.58, 0.045), cut=0.38, mat="mktr_emissive_mag_cyan", bucket="raw")
    t3.add_rivet_seam_strip(a, p0=(-1.12, -1.375, 0.26), p1=(1.12, -1.375, 0.26), width=0.044, thick=0.008, pitch=0.14, up=(0.0, -1.0, 0.0))

    # Sculpted matching upper mechanical mag-drive crown & warm interior halo skylight ceiling (Z=3.24..3.82)!
    b.chamfer_box((0.0, 0.0, 3.52), (3.16, 2.78, 0.56), cut=0.42, mat="mktr_aero_ceramic_white", bucket="plate")
    b.chamfer_box((0.0, 0.0, 3.22), (2.64, 2.26, 0.045), cut=0.34, mat="mktr_emissive_headlight_warm", bucket="raw")
    b.chamfer_box((0.0, 0.0, 3.82), (2.42, 2.04, 0.08), cut=0.30, mat="mktr_carbon_slate", bucket="mech")
    t3.add_rivet_seam_strip(a, p0=(-1.12, -1.392, 3.52), p1=(1.12, -1.392, 3.52), width=0.044, thick=0.008, pitch=0.14, up=(0.0, -1.0, 0.0))

    # Twin heavy rear vertical linear mag-drive guideway bogie columns, dampers, heatsinks & braided looms (Y=+1.38)!
    for sx in (-1.08, 1.08):
        b.chamfer_box((sx, 1.38, 1.92), (0.34, 0.28, 3.74), cut=0.04, mat="mk_armor_hull", bucket="plate")
        b.box((sx, 1.53, 1.92), (0.14, 0.04, 3.44), "mktr_copper_coil", bucket="mech")
        b.box((sx, 1.24, 1.92), (0.04, 0.025, 3.12), "mktr_emissive_mag_cyan", bucket="raw")
        # Telescoping hydraulic emergency arrestor shock pistons on top & bottom bogie shoes
        t3.add_telescoping_hydraulic_piston(a, p0=(sx * 0.80, 1.36, 0.34), p1=(sx * 0.80, 1.36, 1.18), barrel_r=0.036, extend_frac=0.45, stages=2)
        t3.add_telescoping_hydraulic_piston(a, p0=(sx * 0.80, 1.36, 2.74), p1=(sx * 0.80, 1.36, 3.56), barrel_r=0.036, extend_frac=0.45, stages=2)
        t3.add_recessed_hex_bolt_plate(a, center=(sx, 1.525, 1.15), width=0.26, height=0.32, thick=0.016, cols=2, rows=3, rot=(-math.pi * 0.5, 0.0, 0.0))
        t3.add_recessed_hex_bolt_plate(a, center=(sx, 1.525, 2.70), width=0.26, height=0.32, thick=0.016, cols=2, rows=3, rot=(-math.pi * 0.5, 0.0, 0.0))
        t3.add_cooling_fin_heatsink_block(a, center=(sx, 1.54, 1.92), width=0.24, depth=0.09, height=0.58, fin_count=12, rot=(0.0, 0.0, math.pi))
        t3.add_gusset_bracket_rib(a, center=(sx, 1.22, 0.44), length=0.24, height=0.28, thick=0.022, flange_w=0.064, lightening_holes=1, rot=(0.0, 0.0, -math.pi * 0.5))
    t3.add_cable_gland_junction_box(a, center=(0.0, 1.32, 0.72), width=0.42, height=0.28, depth=0.10, glands_bottom=4, glands_side=2, rot=(0.0, 0.0, math.pi))
    for sx_l in (-0.52, 0.52):
        t3.add_braided_hose_loom(
            a, p0=(sx_l * 0.35, 1.36, 0.84), p1=(sx_l * 1.15, 1.44, 1.56), p2=(sx_l * 1.25, 1.44, 2.38), p3=(sx_l * 1.65, 1.38, 3.24),
            radius=0.016, strands=2, segs=18, ring_segs=10, n_clamps=3,
        )

    # 270-deg OPAQUE architectural armored louver & mullion cabin walls (REPLACES 3x mktr_psd_clear_glass!)
    for sx in (-1.38, 1.38):
        for sy in (-1.22, 1.18):
            b.tube((sx, sy, 0.44), (sx, sy, 3.24), 0.048, "mk_armor_hull", segs=12)
        side = -1.0 if sx < 0 else 1.0
        rot_x = (0.0, 0.0, -math.pi * 0.5 if side < 0 else math.pi * 0.5)
        # Lower armored wainscoting + upper louvered observation bay + titanium mullions
        b.chamfer_box((side * 1.42, 0.0, 0.88), (0.068, 2.16, 0.86), cut=0.016, mat="mktr_carbon_slate", bucket="plate")
        b.chamfer_box((side * 1.42, 0.0, 2.94), (0.068, 2.16, 0.56), cut=0.016, mat="mk_armor_hull", bucket="plate")
        for my in (-0.72, 0.0, 0.72):
            b.chamfer_box((side * 1.42, my, 1.98), (0.072, 0.095, 1.42), cut=0.014, mat="mk_armor_hull", bucket="mech")
        for by_w in (-0.52, 0.52):
            t3.add_angled_louver_vent_grille(a, center=(side * 1.42, by_w, 1.98), width=0.88, height=1.22, depth=0.056, blade_count=10, angle_deg=20.0, rot=rot_x)
        t3.add_recessed_hex_bolt_plate(a, center=(side * 1.455, 0.0, 0.88), width=0.56, height=0.28, thick=0.016, cols=3, rows=2, rot=(0.0, side * math.pi * 0.5, 0.0))
    # Rear cabin bulkhead wall (Y=+1.24): armored slate/white wainscot + dual architectural louver ribs
    b.chamfer_box((0.0, 1.24, 0.88), (2.10, 0.068, 0.86), cut=0.016, mat="mktr_carbon_slate", bucket="plate")
    b.chamfer_box((0.0, 1.24, 2.94), (2.10, 0.068, 0.56), cut=0.016, mat="mk_armor_hull", bucket="plate")
    for bx_r in (-0.52, 0.52):
        t3.add_angled_louver_vent_grille(a, center=(bx_r, 1.24, 1.98), width=0.86, height=1.22, depth=0.056, blade_count=10, angle_deg=20.0, rot=(0.0, 0.0, math.pi))

    # Bi-parting front OPAQUE armored sliding pocket doors (-Y = -1.26) + Tier-3 overhead/sill sliding door tracks!
    t3.add_sliding_door_track_and_seal(a, center=(0.0, -1.26, 3.16), length=2.44, track_w=0.14, track_h=0.08, is_overhead=True)
    t3.add_sliding_door_track_and_seal(a, center=(0.0, -1.26, 0.48), length=2.44, track_w=0.14, track_h=0.05, is_overhead=False)
    for s_d in (-1.0, 1.0):
        b.chamfer_box((s_d * 0.78, -1.26, 1.80), (0.84, 0.052, 2.60), cut=0.016, mat="mk_armor_hull", bucket="plate")
        b.chamfer_box((s_d * 0.78, -1.28, 1.80), (0.64, 0.024, 1.96), cut=0.012, mat="mktr_carbon_slate", bucket="mech")
        b.box((s_d * 0.36, -1.26, 1.80), (0.036, 0.062, 2.60), "mk_chrome", bucket="fine")
        b.box((s_d * 0.34, -1.285, 1.80), (0.018, 0.016, 2.40), "mktr_emissive_status_green", bucket="raw")
    # Interior stainless handrails
    b.tube((-1.26, 1.08, 1.04), (1.26, 1.08, 1.04), 0.022, "mk_chrome", segs=10)
    b.tube((-1.26, -0.84, 1.04), (-1.26, 1.08, 1.04), 0.022, "mk_chrome", segs=10)
    b.tube((1.26, -0.84, 1.04), (1.26, 1.08, 1.04), 0.022, "mk_chrome", segs=10)
    # Interior hooded holographic floor-selector console pod + call keypad (canonical keypad center Z=1.12 m!)
    b.chamfer_box((0.92, -0.88, 1.26), (0.34, 0.14, 0.64), cut=0.02, mat="mktr_carbon_slate", bucket="mech", rot=(0.0, 0.0, -0.42))
    t3.add_recessed_mfd_bezel_screen(a, center=(0.88, -0.955, 1.40), width=0.28, height=0.28, depth=0.042, tile="nav_starchart", hood_depth=0.026, rot=(0.0, 0.0, -0.42))
    t3.add_keypad_access_terminal(a, center=(0.94, -0.950, 1.12), width=0.16, height=0.22, depth=0.036, rot=(0.0, 0.0, -0.42))
    for rz in (0.48, 3.44):
        for sx in (-1.08, 1.08):
            b.cylinder((sx, 1.54, rz), 0.11, 0.14, "mk_chrome", segs=16, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
            b.bolt_circle((sx, 1.38, rz + 0.04), 0.11, 6, bolt_r=0.012, mat="mk_chrome")
    t3.add_angled_louver_vent_grille(a, center=(0.0, 0.0, 3.845), width=1.44, height=0.88, depth=0.045, blade_count=8, angle_deg=20.0, rot=(-math.pi * 0.5, 0.0, 0.0))


def build_mktr_overhead_departure_gantry_8m(b: TransitMicroBuilder) -> None:
    """13. Tier-3 AAA 8m span station concourse departure gantry (100% opaque Nanite)
    w/ Y-columns, machined anchor flanges, gussets, 3 dual-sided hooded MFD boards, heatsinks & coping."""
    a = t3.Tier3Adapter(b, palette=_MKTR_T3_PALETTE)
    # Twin sculptural tapered Y-profile brushed-titanium portal columns (X=-3.82 & +3.82, Z=0..4.95)!
    for sx in (-3.82, 3.82):
        side = -1.0 if sx < 0 else 1.0
        b.chamfer_box((sx, 0.0, 0.14), (0.72, 1.18, 0.28), cut=0.08, mat="mktr_carbon_slate", bucket="heavy")
        b.bolt_circle((sx, 0.0, 0.29), 0.34, 6, bolt_r=0.016, mat="mk_chrome")
        t3.add_machined_anchor_flange(a, center=(sx, 0.0, 0.28), outer_r=0.32, inner_r=0.16, height=0.06, bolt_count=8, gusset_count=4)
        b.beam((sx, -0.26, 0.28), (sx, -0.44, 4.78), 0.28, 0.24, "mk_armor_hull", bucket="plate")
        b.beam((sx, 0.26, 0.28), (sx, 0.44, 4.78), 0.28, 0.24, "mk_armor_hull", bucket="plate")
        b.box((sx, 0.0, 2.48), (0.08, 0.06, 4.18), "mktr_emissive_mag_cyan", bucket="raw")
        t3.add_rivet_seam_strip(a, p0=(sx + side * 0.14, -0.28, 0.55), p1=(sx + side * 0.14, -0.42, 4.55), width=0.040, thick=0.008, pitch=0.32, up=(side, 0.0, 0.0))
        t3.add_gusset_bracket_rib(a, center=(sx - side * 0.20, 0.0, 3.68), length=0.42, height=0.38, thick=0.026, flange_w=0.075, lightening_holes=2, rot=(0.0, 0.0, math.pi if side > 0 else 0.0))
        t3.add_cable_gland_junction_box(a, center=(sx, 0.0, 0.88), width=0.32, height=0.26, depth=0.10, glands_bottom=3, glands_side=1)
        t3.add_recessed_hex_bolt_plate(a, center=(sx + side * 0.145, 0.0, 1.78), width=0.36, height=0.28, thick=0.016, cols=3, rows=2, rot=(0.0, side * math.pi * 0.5, 0.0))

    # Aerodynamic wing-section overhead departure bridge fascia (8.24 x 1.18 x 1.22m, Z=3.92..5.28)!
    b.chamfer_box((0.0, 0.0, 4.56), (8.24, 1.12, 1.22), cut=0.14, mat="mktr_aero_ceramic_white", bucket="plate")
    b.chamfer_box((0.0, 0.0, 5.18), (8.16, 1.04, 0.12), cut=0.08, mat="mktr_maglev_livery_teal", bucket="mech")
    t3.add_architectural_coping_drip_trim(a, center=(0.0, 0.0, 5.24), length=7.96, width=0.96, height=0.075, joints=4)
    # Underside recessed warm-white linear concourse ceiling downlights + cooling heatsinks!
    for lx in (-2.40, 0.0, 2.40):
        b.box((lx, 0.0, 3.94), (1.88, 0.34, 0.025), "mktr_emissive_headlight_warm", bucket="raw")
    for hx in (-1.20, 1.20):
        t3.add_cooling_fin_heatsink_block(a, center=(hx, 0.0, 5.25), width=0.72, depth=0.07, height=0.58, fin_count=12, rot=(-math.pi * 0.5, 0.0, 0.0))

    # 3 huge dual-sided hooded backlit arrival/departure & transit route screens (-Y & +Y!)
    for sy_s, face in ((-1.0, "-Y"), (1.0, "+Y")):
        rot_f = (0.0, 0.0, 0.0 if sy_s < 0 else math.pi)
        t3.add_recessed_mfd_bezel_screen(a, center=(0.0, sy_s * 0.555, 4.56), width=2.66, height=0.86, depth=0.048, tile="flight_departures", hood_depth=0.036, rot=rot_f)
        for sx, reg, atl in ((-2.68, "sector_07_transit", "signage"), (2.68, "nav_starchart", "ui")):
            if atl == "ui":
                t3.add_recessed_mfd_bezel_screen(a, center=(sx, sy_s * 0.555, 4.56), width=2.08, height=0.82, depth=0.046, tile=reg, hood_depth=0.034, rot=rot_f)
            else:
                b.box((sx, sy_s * 0.56, 4.56), (2.18, 0.036, 0.92), "mktr_carbon_slate", bucket="mech")
                b.atlas_quad((sx, sy_s * 0.586, 4.56), 2.04, 0.80, atlas=atl, region=reg, facing=face)
        b.box((0.0, sy_s * 0.575, 4.02), (7.84, 0.022, 0.042), "mktr_emissive_mag_cyan", bucket="raw")
    # Truss cross-bracing ribs between Y-column arms + overhead suspension tie bolts!
    for sx in (-3.82, 3.82):
        for tz in (1.2, 2.2, 3.2):
            b.tube((sx, -0.34, tz), (sx, 0.34, tz), 0.024, "mk_chrome", segs=10)
            b.bolt_row((sx - 0.10, -0.38, tz), (sx + 0.10, -0.38, tz), 2, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.014, mat="mk_chrome")
    for rx in (-3.2, -1.6, 0.0, 1.6, 3.2):
        b.chamfer_box((rx, 0.0, 5.26), (0.28, 1.14, 0.08), cut=0.02, mat="mk_armor_hull", bucket="mech")
        b.bolt_circle((rx, 0.0, 5.31), 0.08, 4, bolt_r=0.012, mat="mk_chrome")


def build_mktr_platform_bench_and_shelter_6m(b: TransitMicroBuilder) -> None:
    """14. Tier-3 AAA Sweeping 6m cantilevered titanium-and-louver station platform shelter (100% opaque Nanite,
    ZERO glass, canonical SmartObject seat height Z=0.48 m & outer bounds preserved) w/ hooded MFD, tension struts & tufted benches."""
    a = t3.Tier3Adapter(b, palette=_MKTR_T3_PALETTE)
    # Flush beveled concrete mounting plinth (Z=0..0.08) + recessed front drainage trench grates + 3 C-arch titanium ribs
    b.chamfer_box((0.0, 0.0, 0.04), (6.00, 2.20, 0.08), cut=0.03, mat="mktr_station_concrete_deck", bucket="heavy")
    for dx_g in (-1.80, 1.80):
        t3.add_grated_trench_frame(a, center=(dx_g, -0.92, 0.078), length=1.80, width=0.28, depth=0.038, bar_pitch=0.065)
    for rx in (-2.65, 0.0, 2.65):
        b.chamfer_box((rx, 0.72, 0.14), (0.34, 0.52, 0.16), cut=0.03, mat="mktr_carbon_slate", bucket="heavy")
        t3.add_machined_anchor_flange(a, center=(rx, 0.72, 0.08), outer_r=0.26, inner_r=0.14, height=0.08, bolt_count=6, gusset_count=4)
        b.beam((rx, 0.78, 0.18), (rx, 0.86, 2.86), 0.18, 0.24, "mk_armor_hull", bucket="plate")
        b.beam((rx, 0.86, 2.86), (rx, -1.04, 3.12), 0.18, 0.22, "mk_armor_hull", bucket="plate")
        b.beam((rx, 0.82, 2.22), (rx, 0.14, 2.94), 0.10, 0.10, "mktr_maglev_livery_teal", bucket="mech")
        if abs(rx) > 0.5:
            t3.add_gusset_bracket_rib(a, center=(rx, 0.76, 2.52), length=0.38, height=0.34, thick=0.024, flange_w=0.072, lightening_holes=2, rot=(0.0, 0.0, -math.pi * 0.5))
            t3.add_rivet_seam_strip(a, p0=(rx, 0.985, 0.34), p1=(rx, 0.985, 2.74), width=0.044, thick=0.008, pitch=0.28, up=(0.0, 1.0, 0.0))
        t3.add_awning_tension_strut_and_grommet(a, p_wall=(rx, 0.74, 2.42), p_edge=(rx, -0.78, 3.04), strut_r=0.018, wire_r=0.006)

    # Sweeping cantilevered 100% OPAQUE architectural composite & titanium ribbed canopy roof (REPLACES mktr_psd_clear_glass!)
    pitch = math.atan2(-0.26, 1.90)
    b.chamfer_box((0.0, -0.08, 3.04), (6.08, 2.16, 0.062), cut=0.02, mat="mktr_aero_ceramic_white", bucket="plate", rot=(pitch, 0.0, 0.0))
    b.chamfer_box((0.0, -0.08, 3.075), (5.84, 1.88, 0.028), cut=0.02, mat="mktr_carbon_slate", bucket="mech", rot=(pitch, 0.0, 0.0))
    for py_r in (-0.72, -0.36, 0.0, 0.36, 0.72):
        pz_r = 3.01 + (py_r + 0.08) * math.tan(pitch)
        b.box((0.0, py_r, pz_r), (5.92, 0.065, 0.055), "mk_armor_hull", bucket="mech", rot=(pitch, 0.0, 0.0))
    b.chamfer_box((0.0, -1.08, 3.16), (6.12, 0.18, 0.10), cut=0.02, mat="mktr_aero_ceramic_white", bucket="plate")
    b.box((0.0, -0.08, 2.97), (5.64, 0.12, 0.028), "mktr_emissive_headlight_warm", bucket="raw", rot=(pitch, 0.0, 0.0))
    t3.add_architectural_coping_drip_trim(a, center=(0.0, 0.94, 2.90), length=5.96, width=0.22, height=0.085, joints=3)

    # Rear 100% OPAQUE architectural windbreak louver & teal baffle panels (REPLACES mktr_psd_clear_glass!)
    for gx in (-1.34, 1.34):
        # Upper & lower architectural acoustic louver screens + solid brushed-titanium framing mullions
        b.chamfer_box((gx, 0.78, 1.48), (2.44, 0.052, 2.48), cut=0.018, mat="mktr_carbon_slate", bucket="plate")
        b.chamfer_box((gx, 0.78, 1.48), (2.28, 0.066, 0.14), cut=0.012, mat="mktr_maglev_livery_teal", bucket="mech")
        for lx_b in (gx - 0.58, gx + 0.58):
            t3.add_angled_louver_vent_grille(a, center=(lx_b, 0.765, 2.12), width=1.02, height=0.96, depth=0.056, blade_count=8, angle_deg=24.0)
            t3.add_angled_louver_vent_grille(a, center=(lx_b, 0.765, 0.86), width=1.02, height=0.92, depth=0.056, blade_count=7, angle_deg=24.0)
            t3.add_recessed_hex_bolt_plate(a, center=(lx_b, 0.812, 1.48), width=0.38, height=0.20, thick=0.014, cols=3, rows=2, rot=(-math.pi * 0.5, 0.0, 0.0))
    # Central solid-backed backlit transit arrival display w/ hooded MFD bezel, keypad & rear electronics pack!
    b.chamfer_box((0.0, 0.64, 1.54), (1.36, 0.14, 1.92), cut=0.025, mat="mktr_carbon_slate", bucket="plate")
    b.atlas_quad((0.0, 0.562, 2.18), 1.18, 0.34, atlas="signage", region="sector_07_transit", facing="-Y")
    t3.add_recessed_mfd_bezel_screen(a, center=(0.0, 0.568, 1.38), width=1.18, height=1.04, depth=0.055, tile="flight_departures", hood_depth=0.042)
    t3.add_keypad_access_terminal(a, center=(0.54, 0.564, 0.72), width=0.16, height=0.22, depth=0.036)
    t3.add_cooling_fin_heatsink_block(a, center=(-0.28, 0.74, 1.58), width=0.46, depth=0.08, height=0.44, fin_count=12, rot=(0.0, 0.0, math.pi))
    t3.add_cable_gland_junction_box(a, center=(0.30, 0.74, 1.12), width=0.34, height=0.26, depth=0.09, glands_bottom=3, glands_side=1, rot=(0.0, 0.0, math.pi))

    # Twin floating 2.12m ergonomic passenger benches w/ Tier-3 tufted bolster cushions & C-leg frames (canonical seat Z=0.48 m!)
    for bx in (-1.68, 1.68):
        b.chamfer_box((bx, -0.04, 0.225), (1.88, 0.42, 0.29), cut=0.04, mat="mktr_carbon_slate", bucket="plate")
        b.box((bx, -0.26, 0.12), (1.76, 0.022, 0.036), "mktr_emissive_mag_cyan", bucket="raw")
        for cx_l in (-0.84, 0.84):
            t3.add_cantilever_desk_leg_frame(a, center=(bx + cx_l, -0.06, 0.08), depth=0.52, height=0.31, width=0.056, foot_len=0.48)
        # 2 side-by-side tufted bolster seat cushions + backrest cushions per 2.12m bench (canonical seat top Z=0.48 m!)
        for cx_s in (-0.52, 0.52):
            t3.add_tufted_bolster_cushion(a, center=(bx + cx_s, -0.06, 0.425), width=1.00, depth=0.54, thick=0.095, bolster_h=0.015, tufts_x=3, tufts_y=2)
            t3.add_tufted_bolster_cushion(a, center=(bx + cx_s, 0.22, 0.75), width=1.00, depth=0.42, thick=0.080, bolster_h=0.014, tufts_x=3, tufts_y=1, rot=(math.radians(80.0), 0.0, 0.0))
        for ax in (-0.98, 0.0, 0.98):
            b.tube((bx + ax, -0.22, 0.45), (bx + ax, 0.18, 0.68), 0.018, "mk_chrome", segs=10)


def build_mktr_ticket_holo_kiosk_2m(b: TransitMicroBuilder) -> None:
    """15. Tier-3 AAA Sleek 2m freestanding automated transit ticket & pass kiosk (100% opaque Nanite, ZERO glass,
    SmartObject bounds & dual-sided interaction surfaces preserved) w/ hooded OLEDs, keypads, baffles & holo emitter."""
    a = t3.Tier3Adapter(b, palette=_MKTR_T3_PALETTE)
    # Illuminated beveled oval titanium floor plinth (Z=0..0.14) + 4 machined anchor bosses
    b.chamfer_box((0.0, 0.0, 0.06), (1.58, 1.02, 0.12), cut=0.18, mat="mktr_carbon_slate", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 0.13), (1.52, 0.96, 0.024), cut=0.16, mat="mktr_emissive_mag_cyan", bucket="raw")
    for sx in (-0.60, 0.60):
        for sy in (-0.34, 0.34):
            t3.add_machined_anchor_flange(a, center=(sx, sy, 0.09), outer_r=0.095, inner_r=0.045, height=0.045, bolt_count=6, gusset_count=4)

    # Sculpted curved pearlescent-white & cobalt-teal aerospace kiosk body (Z=0.14..2.08) + OPAQUE privacy baffle wings!
    b.chamfer_box((0.0, 0.06, 1.08), (1.38, 0.62, 1.88), cut=0.14, mat="mktr_aero_ceramic_white", bucket="plate")
    b.chamfer_box((0.0, 0.06, 2.04), (1.44, 0.68, 0.10), cut=0.14, mat="mktr_maglev_livery_teal", bucket="mech")
    for sx in (-0.74, 0.74):
        side = -1.0 if sx < 0 else 1.0
        # 100% OPAQUE beveled carbon-slate & titanium privacy wings with acoustic micro-louvers (REPLACES mktr_psd_clear_glass!)
        b.chamfer_box((sx, -0.14, 1.24), (0.042, 0.56, 1.48), cut=0.012, mat="mktr_carbon_slate", bucket="plate")
        b.box((sx + side * 0.016, -0.14, 1.24), (0.018, 0.44, 1.32), "mk_armor_hull", bucket="mech")
        b.box((sx, -0.415, 1.24), (0.018, 0.018, 1.36), "mktr_emissive_mag_cyan", bucket="raw")
        b.tube((sx, -0.42, 0.48), (sx, -0.42, 1.98), 0.018, "mk_chrome", segs=10)
        t3.add_angled_louver_vent_grille(a, center=(sx + side * 0.022, -0.12, 0.88), width=0.34, height=0.46, depth=0.028, blade_count=7, angle_deg=24.0, rot=(0.0, 0.0, math.pi * 0.5 if side > 0 else -math.pi * 0.5))
        t3.add_rivet_seam_strip(a, p0=(sx - side * 0.055, 0.24, 0.30), p1=(sx - side * 0.055, 0.24, 1.90), width=0.036, thick=0.008, pitch=0.14, up=(side, 0.0, 0.0))

    # Dual Tier-3 hooded recessed interactive touchscreens (exact interaction Z=1.32..1.38) + keypads & NFC tap pads!
    for sx, reg in ((-0.32, "flight_departures"), (0.32, "nav_starchart")):
        t3.add_recessed_mfd_bezel_screen(
            a, center=(sx, -0.26, 1.38), width=0.56, height=0.68, depth=0.058,
            tile=reg, hood_depth=0.042, rot=(math.radians(-12.0), 0.0, 0.0),
        )
    # Protruding ergonomic payment/tap shelf with structural under-gussets, keypads, NFC rings & receipt slots!
    b.chamfer_box((0.0, -0.36, 0.92), (1.24, 0.28, 0.08), cut=0.03, mat="mktr_carbon_slate", bucket="mech")
    for sx in (-0.48, 0.48):
        t3.add_gusset_bracket_rib(a, center=(sx, -0.25, 0.72), length=0.22, height=0.18, thick=0.018, flange_w=0.048, lightening_holes=1, rot=(0.0, 0.0, -math.pi * 0.5))
    for sx in (-0.32, 0.32):
        b.ring((sx - 0.12, -0.38, 0.968), 0.064, 0.048, 0.014, "mktr_emissive_mag_cyan", segs=16, bucket="raw")
        b.box((sx + 0.16, -0.502, 0.92), (0.12, 0.016, 0.024), "mktr_emissive_status_green", bucket="raw")
        t3.add_keypad_access_terminal(a, center=(sx + 0.06, -0.36, 0.965), width=0.16, height=0.18, depth=0.028, rot=(-math.pi * 0.5, 0.0, 0.0))
    # Lower front armored service access door w/ hinge knuckles & compression latch
    t3.add_recessed_hex_bolt_plate(a, center=(-0.34, -0.255, 0.48), width=0.44, height=0.42, thick=0.018, cols=3, rows=2, rot=(math.pi * 0.5, 0.0, 0.0))
    t3.add_compression_latch_handle(a, center=(0.48, -0.255, 0.52), width=0.11, height=0.16, depth=0.028)
    t3.add_hinge_knuckle_pin(a, center=(0.06, -0.252, 0.48), length=0.38, leaf_w=0.06, leaf_t=0.012, knuckle_r=0.015, knuckles=5)

    # Rear (+Y) armored ticket-stock refill bay, dual louver vents, heatsink & junction box (inside Y<=0.54)
    t3.add_angled_louver_vent_grille(a, center=(0.0, 0.375, 0.62), width=0.96, height=0.46, depth=0.045, blade_count=8, angle_deg=24.0, rot=(0.0, 0.0, math.pi))
    t3.add_cooling_fin_heatsink_block(a, center=(-0.28, 0.385, 1.34), width=0.46, depth=0.08, height=0.42, fin_count=12, rot=(0.0, 0.0, math.pi))
    t3.add_cable_gland_junction_box(a, center=(0.30, 0.385, 1.34), width=0.34, height=0.28, depth=0.09, glands_bottom=3, glands_side=1, rot=(0.0, 0.0, math.pi))
    t3.add_recessed_hex_bolt_plate(a, center=(0.0, 0.375, 1.76), width=0.88, height=0.22, thick=0.016, cols=4, rows=2, rot=(-math.pi * 0.5, 0.0, 0.0))

    # Overhead floating illuminated wayfinding halo ring + Tier-3 holo emitter lens crowning kiosk!
    b.tube((0.0, 0.06, 2.08), (0.0, 0.06, 2.26), 0.032, "mk_chrome", segs=12)
    t3.add_holo_projector_emitter_lens(a, center=(0.0, 0.06, 2.11), radius=0.14, height=0.085)
    b.ring((0.0, 0.06, 2.28), 0.48, 0.40, 0.055, "mktr_maglev_livery_teal", segs=28, bucket="mech")
    b.ring((0.0, 0.06, 2.28), 0.41, 0.38, 0.032, "mktr_emissive_mag_cyan", segs=28, bucket="raw")
    b.bolt_row((-0.58, -0.44, 0.125), (0.58, -0.44, 0.125), 6, radius=0.014, mat="mk_chrome")


def build_mktr_tactile_platform_edge_strip_8m(b: TransitMicroBuilder) -> None:
    """16. Tier-3 AAA 8m station platform boarding edge module (100% opaque Nanite)
    w/ dynamic LED nosing, 3D tactile domes, recessed drain trenches, tie-down D-rings & splice bolt plates."""
    a = t3.Tier3Adapter(b, palette=_MKTR_T3_PALETTE)
    # Main polished station architectural concrete deck slab (8.0 x 1.36 x 0.20m)
    b.chamfer_box((0.0, 0.06, 0.10), (8.00, 1.36, 0.20), cut=0.02, mat="mktr_station_concrete_deck", bucket="heavy")
    # Heavy cantilevered brushed-titanium track-edge coping nosing (-Y = -0.64) + continuous dynamic boarding LED bar!
    b.chamfer_box((0.0, -0.64, 0.13), (8.00, 0.22, 0.22), cut=0.025, mat="mk_armor_hull", bucket="plate")
    b.box((0.0, -0.66, 0.244), (7.94, 0.055, 0.016), "mktr_emissive_mag_cyan", bucket="raw")
    b.box((0.0, -0.755, 0.18), (7.94, 0.018, 0.045), "mktr_emissive_status_green", bucket="raw")
    t3.add_rivet_seam_strip(a, p0=(-3.88, -0.752, 0.10), p1=(3.88, -0.752, 0.10), width=0.040, thick=0.008, pitch=0.36, up=(0.0, -1.0, 0.0))

    # Full-length high-visibility yellow tactile warning tiles (`mktr_tactile_hazard_yellow`) w/ 3D raised domes!
    for ti in range(8):
        tx = -3.50 + ti * 1.00
        b.chamfer_box((tx, -0.34, 0.208), (0.96, 0.34, 0.018), cut=0.005, mat="mktr_tactile_hazard_yellow", bucket="fine")
        for r_i in range(3):
            for c_i in range(7):
                dx = tx - 0.36 + c_i * 0.12
                dy = -0.44 + r_i * 0.10
                b.cylinder((dx, dy, 0.220), 0.020, 0.012, "mktr_tactile_hazard_yellow", segs=8, bucket="smooth", r_top=0.013)

    # Tier-3 recessed stainless linear platform drain trenches, inspection bolt plates, D-rings & boarding queue arrows!
    for gx in (-2.60, 0.0, 2.60):
        t3.add_grated_trench_frame(a, center=(gx, 0.04, 0.202), length=2.40, width=0.24, depth=0.042, bar_pitch=0.065)
    for px in (-3.60, -1.20, 1.20, 3.60):
        t3.add_recessed_hex_bolt_plate(a, center=(px, 0.44, 0.202), width=0.38, height=0.28, thick=0.012, cols=3, rows=2)
    for dx_r in (-3.20, 3.20):
        t3.add_tie_down_d_ring_recess(a, center=(dx_r, 0.46, 0.202), size=0.18, depth=0.025, ring_r=0.055)
    for qx in (-2.40, 0.0, 2.40):
        b.box((qx - 0.14, 0.42, 0.208), (0.28, 0.045, 0.014), "mktr_emissive_status_green", bucket="raw", rot=(0.0, 0.0, 0.55))
        b.box((qx + 0.14, 0.42, 0.208), (0.28, 0.045, 0.014), "mktr_emissive_status_green", bucket="raw", rot=(0.0, 0.0, -0.55))


# ===========================================================================
# GROUP 3 — RAIL CONCOURSE, TRAMWAY & TRACKSIDE INFRASTRUCTURE (Parts 17 - 24)
# ===========================================================================

def build_mktr_rail_buffer_stop_and_signal_6m(b: TransitMicroBuilder) -> None:
    """17. Tier-3 AAA 6m rail-end hydraulic buffer stop & digital trackside aspect signal mast (100% opaque Nanite)
    w/ telescoping hydraulic buffer rams, anchor flanges, gussets, braided looms, hooded MFD & Fresnel warning beacon."""
    a = t3.Tier3Adapter(b, palette=_MKTR_T3_PALETTE)
    # Trackbed concrete sleeper foundation & twin copper/titanium magrail termination rails (X=-2.98..+2.98m)
    b.chamfer_box((0.0, 0.0, 0.12), (5.96, 3.32, 0.24), cut=0.04, mat="mktr_station_concrete_deck", bucket="heavy")
    t3.add_grated_trench_frame(a, center=(-1.10, 0.0, 0.242), length=2.40, width=0.52, depth=0.042, bar_pitch=0.085)
    for sy in (-1.08, 1.08):
        b.chamfer_box((0.0, sy, 0.30), (5.92, 0.28, 0.18), cut=0.02, mat="mktr_carbon_slate", bucket="mech")
        b.box((0.0, sy, 0.40), (5.88, 0.14, 0.04), "mktr_copper_coil", bucket="fine")

    # Heavy angled A-frame energy-absorbing steel buffer stop structure anchored at +X end (X=+0.6..+2.8m)!
    for sy in (-0.96, 0.96):
        b.ibeam((0.62, sy, 0.32), (1.38, sy, 1.62), depth=0.22, flange_w=0.18, web_t=0.032, flange_t=0.032, mat="mk_steel_frame")
        b.ibeam((2.76, sy, 0.32), (1.38, sy, 1.62), depth=0.22, flange_w=0.18, web_t=0.032, flange_t=0.032, mat="mk_steel_frame")
        t3.add_machined_anchor_flange(a, center=(2.74, sy, 0.24), outer_r=0.20, inner_r=0.09, height=0.055, bolt_count=6, gusset_count=4)
        t3.add_gusset_bracket_rib(a, center=(1.92, sy, 0.24), length=0.34, height=0.36, thick=0.024, flange_w=0.072, lightening_holes=2)
    # Heavy horizontal impact cross-beam + twin Tier-3 telescoping hydraulic buffer rams + braided recoil hoses!
    b.chamfer_box((1.34, 0.0, 1.38), (0.36, 2.42, 0.44), cut=0.04, mat="mktr_tactile_hazard_yellow", bucket="heavy")
    b.box((1.15, 0.0, 1.38), (0.04, 1.88, 0.12), "mktr_emissive_brake_red", bucket="raw")
    for sy in (-0.72, 0.72):
        t3.add_telescoping_hydraulic_piston(a, p0=(1.20, sy, 1.38), p1=(0.08, sy, 1.38), barrel_r=0.135, extend_frac=0.48, stages=2)
        b.chamfer_box((0.04, sy, 1.38), (0.14, 0.42, 0.38), cut=0.04, mat="mktr_rubber_bumper", bucket="mech")
        t3.add_braided_hose_loom(
            a, p0=(1.22, sy, 1.18), p1=(1.54, sy * 1.12, 0.88), p2=(1.72, sy * 1.16, 0.56), p3=(1.82, sy * 1.05, 0.32),
            radius=0.020, strands=2, segs=14, ring_segs=8, n_clamps=2,
        )
    t3.add_recessed_hex_bolt_plate(a, center=(1.525, 0.0, 1.38), width=0.88, height=0.30, thick=0.018, cols=4, rows=2, rot=(0.0, math.pi * 0.5, 0.0))

    # Trackside cantilevered futuristic digital rail-aspect signal mast & armored relay cabinet (Y=+1.68, X=+1.85)!
    b.chamfer_box((1.85, 1.68, 0.62), (0.64, 0.54, 0.92), cut=0.03, mat="mktr_carbon_slate", bucket="plate")
    t3.add_industrial_toggle_breaker_panel(a, center=(1.525, 1.68, 0.72), width=0.34, height=0.28, depth=0.036, cols=4, rows=2, rot=(0.0, 0.0, -math.pi * 0.5))
    t3.add_compression_latch_handle(a, center=(1.525, 1.50, 0.42), width=0.10, height=0.15, depth=0.026, rot=(0.0, 0.0, -math.pi * 0.5))
    t3.add_angled_louver_vent_grille(a, center=(2.175, 1.68, 0.62), width=0.38, height=0.52, depth=0.038, blade_count=7, angle_deg=24.0, rot=(0.0, 0.0, math.pi * 0.5))
    t3.add_cable_gland_junction_box(a, center=(1.85, 1.405, 0.44), width=0.32, height=0.24, depth=0.085, glands_bottom=3, glands_side=1)
    b.cylinder((1.85, 1.68, 2.58), 0.11, 3.24, "mk_armor_hull", segs=16, bucket="plate", r_top=0.085)
    b.beam((1.85, 1.68, 3.88), (1.85, 0.72, 3.88), 0.16, 0.16, "mk_armor_hull", bucket="mech")
    # Sleek vertical digital railway aspect signal head facing oncoming train (-X!)
    b.chamfer_box((1.78, 0.92, 3.44), (0.28, 0.44, 1.18), cut=0.04, mat="mktr_carbon_slate", bucket="plate")
    for lz, glow in ((3.82, "mktr_emissive_brake_red"), (3.52, "mk_emissive_amber"), (3.22, "mktr_emissive_status_green")):
        b.cylinder((1.62, 0.92, lz), 0.095, 0.03, glow, segs=18, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))
        b.ring((1.58, 0.92, lz), 0.115, 0.098, 0.08, "mk_gunmetal", segs=18, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
    t3.add_recessed_mfd_bezel_screen(a, center=(1.635, 0.92, 2.98), width=0.36, height=0.22, depth=0.036, tile="flight_hud", hood_depth=0.026, rot=(0.0, 0.0, -math.pi * 0.5))
    t3.add_fresnel_strobe_beacon(a, center=(1.85, 1.68, 4.02), radius=0.075, height=0.16, guard_posts=4, emitter_mat="emi_amber")


def build_mktr_tram_boarding_canopy_shelter_10m(b: TransitMicroBuilder) -> None:
    """18. Tier-3 AAA 10m street-level cantilevered tram boarding pavilion (100% opaque Nanite, ZERO glass)
    w/ ribbed aerospace canopy, louver windbreaks, tension struts, hooded arrival MFD, tufted benches & drain grates."""
    a = t3.Tier3Adapter(b, palette=_MKTR_T3_PALETTE)
    # Flush low-floor tram boarding platform curb (10.0 x 3.16 x 0.26m) w/ tactile strip, drain trenches & cyan edge!
    b.chamfer_box((0.0, 0.0, 0.13), (10.00, 3.16, 0.26), cut=0.04, mat="mktr_station_concrete_deck", bucket="heavy")
    b.box((0.0, -1.48, 0.265), (9.92, 0.08, 0.018), "mktr_emissive_mag_cyan", bucket="raw")
    b.box((0.0, -1.24, 0.265), (9.92, 0.32, 0.016), "mktr_tactile_hazard_yellow", bucket="fine")
    for dx_g in (-2.94, 2.94):
        t3.add_grated_trench_frame(a, center=(dx_g, -0.92, 0.262), length=2.20, width=0.28, depth=0.040, bar_pitch=0.065)

    # 4 sculpted aerodynamic backward-swept C-arch titanium canopy ribs w/ anchor flanges, gussets & tension struts!
    for rx in (-4.40, -1.48, 1.48, 4.40):
        b.chamfer_box((rx, 1.12, 0.32), (0.38, 0.56, 0.16), cut=0.03, mat="mktr_carbon_slate", bucket="heavy")
        t3.add_machined_anchor_flange(a, center=(rx, 1.12, 0.26), outer_r=0.26, inner_r=0.14, height=0.075, bolt_count=6, gusset_count=4)
        b.beam((rx, 1.18, 0.34), (rx, 1.34, 3.22), 0.20, 0.28, "mk_armor_hull", bucket="plate")
        b.beam((rx, 1.34, 3.22), (rx, -1.28, 3.58), 0.20, 0.24, "mk_armor_hull", bucket="plate")
        b.beam((rx, 1.24, 2.38), (rx, 0.34, 3.36), 0.11, 0.11, "mktr_tram_livery_amber", bucket="mech")
        t3.add_gusset_bracket_rib(a, center=(rx, 1.20, 2.78), length=0.40, height=0.36, thick=0.024, flange_w=0.074, lightening_holes=2, rot=(0.0, 0.0, -math.pi * 0.5))
        t3.add_awning_tension_strut_and_grommet(a, p_wall=(rx, 1.18, 2.58), p_edge=(rx, -1.04, 3.48), strut_r=0.018, wire_r=0.006)
        t3.add_rivet_seam_strip(a, p0=(rx, 1.48, 0.52), p1=(rx, 1.48, 3.08), width=0.044, thick=0.008, pitch=0.30, up=(0.0, 1.0, 0.0))

    # Sweeping 10m cantilevered 100% OPAQUE aerospace composite & ribbed louver roof canopy (REPLACES mktr_psd_clear_glass!)
    pitch = math.atan2(-0.36, 2.62)
    b.chamfer_box((0.0, 0.04, 3.44), (10.12, 2.86, 0.062), cut=0.025, mat="mktr_aero_ceramic_white", bucket="plate", rot=(pitch, 0.0, 0.0))
    b.chamfer_box((0.0, 0.04, 3.48), (9.80, 2.48, 0.028), cut=0.02, mat="mktr_carbon_slate", bucket="mech", rot=(pitch, 0.0, 0.0))
    for py_r in (-0.88, -0.44, 0.0, 0.44, 0.88):
        pz_r = 3.40 + (py_r - 0.04) * math.tan(pitch)
        b.box((0.0, py_r, pz_r), (9.92, 0.068, 0.055), "mk_armor_hull", bucket="mech", rot=(pitch, 0.0, 0.0))
    b.chamfer_box((0.0, -1.36, 3.62), (10.16, 0.24, 0.14), cut=0.025, mat="mktr_aero_ceramic_white", bucket="plate")
    b.box((0.0, -1.485, 3.62), (9.84, 0.022, 0.048), "mktr_emissive_mag_cyan", bucket="raw")
    b.box((0.0, 0.04, 3.38), (9.48, 0.16, 0.030), "mktr_emissive_headlight_warm", bucket="raw", rot=(pitch, 0.0, 0.0))
    t3.add_architectural_coping_drip_trim(a, center=(0.0, 1.40, 3.28), length=9.96, width=0.24, height=0.09, joints=5)

    # Rear 100% OPAQUE architectural acoustic louver windbreaks (REPLACES mktr_psd_clear_glass!) + hooded arrival totem!
    for gx in (-2.94, 0.0, 2.94):
        b.chamfer_box((gx, 1.18, 1.72), (2.72, 0.052, 2.74), cut=0.018, mat="mktr_carbon_slate", bucket="plate")
        b.chamfer_box((gx, 1.18, 1.72), (2.56, 0.068, 0.14), cut=0.012, mat="mktr_tram_livery_amber", bucket="mech")
        if abs(gx) > 0.5:
            for lx_b in (gx - 0.64, gx + 0.64):
                t3.add_angled_louver_vent_grille(a, center=(lx_b, 1.158, 2.34), width=1.10, height=0.98, depth=0.054, blade_count=8, angle_deg=24.0)
                t3.add_angled_louver_vent_grille(a, center=(lx_b, 1.158, 1.04), width=1.10, height=0.92, depth=0.054, blade_count=7, angle_deg=24.0)
    b.chamfer_box((0.0, 0.92, 1.68), (1.76, 0.18, 2.34), cut=0.03, mat="mktr_carbon_slate", bucket="plate")
    b.atlas_quad((0.0, 0.822, 2.50), 1.56, 0.38, atlas="signage", region="sector_07_transit", facing="-Y")
    t3.add_recessed_mfd_bezel_screen(a, center=(0.0, 0.825, 1.52), width=1.54, height=1.34, depth=0.056, tile="flight_departures", hood_depth=0.044)
    t3.add_keypad_access_terminal(a, center=(0.68, 0.825, 0.72), width=0.16, height=0.22, depth=0.036)
    t3.add_cable_gland_junction_box(a, center=(0.0, 1.04, 0.96), width=0.38, height=0.28, depth=0.095, glands_bottom=4, glands_side=1, rot=(0.0, 0.0, math.pi))
    # Twin Tier-3 tufted bolster benches with cantilever leg frames flanking central route totem!
    for bx in (-2.94, 2.94):
        b.chamfer_box((bx, 0.18, 0.44), (2.34, 0.48, 0.32), cut=0.04, mat="mktr_carbon_slate", bucket="plate")
        for cx_l in (-0.98, 0.98):
            t3.add_cantilever_desk_leg_frame(a, center=(bx + cx_l, 0.16, 0.26), depth=0.52, height=0.34, width=0.056, foot_len=0.48)
        for cx_s in (-0.62, 0.62):
            t3.add_tufted_bolster_cushion(a, center=(bx + cx_s, 0.16, 0.66), width=1.20, depth=0.56, thick=0.10, bolster_h=0.015, tufts_x=3, tufts_y=2)
            t3.add_tufted_bolster_cushion(a, center=(bx + cx_s, 0.44, 0.98), width=1.20, depth=0.44, thick=0.085, bolster_h=0.014, tufts_x=3, tufts_y=1, rot=(math.radians(80.0), 0.0, 0.0))


def build_mktr_transit_route_map_wall_4m(b: TransitMicroBuilder) -> None:
    """19. Tier-3 AAA 4m concourse backlit transit network map wall (100% opaque Nanite, ZERO glass)
    w/ 3D glowing color-coded metro lines, hooded telemetry screens, keypad, coping trim, louvers & junction box."""
    a = t3.Tier3Adapter(b, palette=_MKTR_T3_PALETTE)
    # Grounded chamfered brushed-titanium architectural surround monolith (4.02 x 0.68 x 2.72m)
    b.chamfer_box((0.0, 0.0, 0.12), (4.02, 0.56, 0.24), cut=0.04, mat="mktr_carbon_slate", bucket="heavy")
    b.chamfer_box((0.0, 0.06, 1.48), (3.96, 0.40, 2.48), cut=0.05, mat="mktr_aero_ceramic_white", bucket="plate")
    b.box((0.0, -0.145, 1.48), (3.64, 0.04, 2.18), "mktr_carbon_slate", bucket="mech")
    t3.add_architectural_coping_drip_trim(a, center=(0.0, 0.06, 2.68), length=3.92, width=0.38, height=0.075, joints=3)

    # Solid-backed backlit network maps & system header signage!
    b.atlas_quad((0.0, -0.170, 2.34), 3.44, 0.38, atlas="signage", region="sector_07_transit", facing="-Y")
    b.atlas_quad((-0.88, -0.170, 1.28), 1.66, 1.54, atlas="ui", region="nav_starchart", facing="-Y")
    b.atlas_quad((0.88, -0.170, 1.28), 1.66, 1.54, atlas="ui", region="flight_departures", facing="-Y")
    # Precision opaque perimeter shadow-bezel & vertical titanium divider mullion (REPLACES mktr_psd_clear_glass!)
    b.chamfer_box((0.0, -0.190, 1.28), (0.055, 0.045, 1.62), cut=0.010, mat="mk_armor_hull", bucket="mech")
    for gz in (0.50, 2.08):
        b.chamfer_box((0.0, -0.205, gz), (3.64, 0.042, 0.048), cut=0.010, mat="mk_armor_hull", bucket="mech")
    for sx in (-1.82, 1.82):
        b.chamfer_box((sx, -0.205, 1.36), (0.048, 0.042, 1.78), cut=0.010, mat="mk_armor_hull", bucket="mech")
        t3.add_rivet_seam_strip(a, p0=(sx, -0.155, 0.32), p1=(sx, -0.155, 2.54), width=0.040, thick=0.008, pitch=0.22, up=(0.0, -1.0, 0.0))

    # Sculpted 3D raised glowing schematic color-coded rail/maglev network tubes & circular interchange node beads!
    ny = -0.205
    line_cyan = [Vector((-1.56, ny, 0.84)), Vector((-0.68, ny, 1.38)), Vector((0.36, ny, 1.38)), Vector((1.54, ny, 1.88))]
    line_amber = [Vector((-1.52, ny, 1.78)), Vector((-0.34, ny, 1.78)), Vector((0.42, ny, 1.12)), Vector((1.56, ny, 0.86))]
    line_green = [Vector((-0.92, ny, 0.66)), Vector((-0.18, ny, 1.18)), Vector((0.58, ny, 1.74)), Vector((1.32, ny, 1.74))]
    b.sweep_polyline(line_cyan, radius=0.016, ring_segs=8, mat="mktr_emissive_mag_cyan", bucket="smooth")
    b.sweep_polyline(line_amber, radius=0.016, ring_segs=8, mat="mk_emissive_amber", bucket="smooth")
    b.sweep_polyline(line_green, radius=0.014, ring_segs=8, mat="mktr_emissive_status_green", bucket="smooth")
    for p in (line_cyan + line_amber + line_green):
        b.cylinder((p.x, ny - 0.01, p.z), 0.042, 0.022, "mk_chrome", segs=14, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
        b.cylinder((p.x, ny - 0.018, p.z), 0.024, 0.016, "mktr_emissive_headlight_warm", segs=12, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))
    # Tactile stainless interactive ledge w/ route selector buttons, structural under-gussets & keypad!
    b.chamfer_box((0.0, -0.28, 0.44), (3.72, 0.24, 0.075), cut=0.02, mat="mk_armor_hull", bucket="mech")
    for gx in (-1.45, 0.0, 1.45):
        t3.add_gusset_bracket_rib(a, center=(gx, -0.19, 0.25), length=0.18, height=0.16, thick=0.018, flange_w=0.048, lightening_holes=1, rot=(0.0, 0.0, -math.pi * 0.5))
    for bi in range(12):
        bx = -1.54 + bi * 0.28
        b.cylinder((bx, -0.30, 0.488), 0.026, 0.016, "mk_chrome", segs=12, bucket="fine")
        b.cylinder((bx, -0.30, 0.498), 0.014, 0.010, "mktr_emissive_mag_cyan" if bi % 2 == 0 else "mktr_emissive_status_green", segs=10, bucket="raw")
    t3.add_keypad_access_terminal(a, center=(1.74, -0.20, 0.78), width=0.14, height=0.20, depth=0.032)
    # Rear (+Y) ventilation louvers, heatsink & NEMA cable gland junction box (strictly Y <= 0.28)
    for lx in (-1.05, 1.05):
        t3.add_angled_louver_vent_grille(a, center=(lx, 0.248, 1.48), width=1.12, height=0.68, depth=0.042, blade_count=8, angle_deg=24.0, rot=(0.0, 0.0, math.pi))
    t3.add_cooling_fin_heatsink_block(a, center=(0.0, 0.242, 1.82), width=0.64, depth=0.06, height=0.44, fin_count=12, rot=(0.0, 0.0, math.pi))
    t3.add_cable_gland_junction_box(a, center=(0.0, 0.240, 0.78), width=0.38, height=0.28, depth=0.075, glands_bottom=4, glands_side=1, rot=(0.0, 0.0, math.pi))
    b.bolt_row((-1.80, -0.18, 2.66), (1.80, -0.18, 2.66), 8, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.014, mat="mk_chrome")


def build_mktr_pedestrian_concourse_arch_8m(b: TransitMicroBuilder) -> None:
    """20. Tier-3 AAA 8m span architectural station concourse vaulted rib arch (100% opaque Nanite, ZERO glass)
    w/ composite voussoir segments, opaque coffered eave panels, anchor flanges, gussets, louvers & junction boxes."""
    a = t3.Tier3Adapter(b, palette=_MKTR_T3_PALETTE)
    # Twin sculptural tapered composite titanium & pearl-white curved arch piers (X=-3.78 & +3.78, Z=0..2.45)
    for sx in (-3.78, 3.78):
        side = -1.0 if sx < 0 else 1.0
        b.chamfer_box((sx, 0.0, 0.22), (0.94, 1.84, 0.44), cut=0.08, mat="mktr_carbon_slate", bucket="heavy")
        b.chamfer_box((sx, 0.0, 1.46), (0.76, 1.56, 2.08), cut=0.06, mat="mktr_aero_ceramic_white", bucket="plate")
        b.box((sx - side * 0.39, 0.0, 1.46), (0.03, 0.14, 1.98), "mktr_emissive_mag_cyan", bucket="raw")
        for sy_a in (-0.64, 0.64):
            t3.add_machined_anchor_flange(a, center=(sx, sy_a, 0.44), outer_r=0.22, inner_r=0.10, height=0.065, bolt_count=6, gusset_count=4)
        for sy_f in (-1.0, 1.0):
            rot_f = (0.0, 0.0, 0.0 if sy_f < 0 else math.pi)
            t3.add_recessed_hex_bolt_plate(a, center=(sx, sy_f * 0.785, 1.46), width=0.52, height=0.42, thick=0.018, cols=3, rows=2, rot=(-sy_f * math.pi * 0.5, 0.0, 0.0))
            t3.add_rivet_seam_strip(a, p0=(sx - side * 0.30, sy_f * 0.782, 0.56), p1=(sx - side * 0.30, sy_f * 0.782, 2.38), width=0.044, thick=0.008, pitch=0.24, up=(0.0, sy_f, 0.0))
        t3.add_angled_louver_vent_grille(a, center=(sx + side * 0.382, 0.0, 1.48), width=0.92, height=0.72, depth=0.052, blade_count=7, angle_deg=24.0, rot=(0.0, 0.0, math.pi * 0.5 if side > 0 else -math.pi * 0.5))
        t3.add_cable_gland_junction_box(a, center=(sx + side * 0.382, 0.46, 0.76), width=0.34, height=0.26, depth=0.095, glands_bottom=3, glands_side=1, rot=(0.0, 0.0, math.pi * 0.5 if side > 0 else -math.pi * 0.5))
        t3.add_gusset_bracket_rib(a, center=(sx - side * 0.36, 0.0, 2.12), length=0.34, height=0.38, thick=0.026, flange_w=0.075, lightening_holes=2, rot=(0.0, 0.0, math.pi if side > 0 else 0.0))

    # Sweeping vaulted 8m parabolic/elliptical station arch roof rib (18 articulated composite voussoir segments!)
    n_seg = 18
    rx_in, rz_in = 3.42, 2.38
    rx_out, rz_out = 4.18, 3.04
    zc = 2.42
    for i in range(n_seg):
        a0 = math.pi * (i / n_seg)
        a1 = math.pi * ((i + 1) / n_seg)
        am = 0.5 * (a0 + a1)
        ca, sa = math.cos(am), math.sin(am)
        xm = ca * (0.5 * (rx_in + rx_out))
        zm = zc + sa * (0.5 * (rz_in + rz_out))
        tang_x = -math.sin(am) * (0.5 * (rx_in + rx_out))
        tang_z = math.cos(am) * (0.5 * (rz_in + rz_out))
        ang = math.atan2(tang_z, tang_x)
        seg_l = math.hypot(tang_x, tang_z) * (a1 - a0) * 1.06
        b.chamfer_box((xm, 0.0, zm), (seg_l, 1.52, 0.68), cut=0.04, mat="mktr_aero_ceramic_white", bucket="plate", rot=(0.0, -ang, 0.0))
        # Continuous recessed warm & cyan architectural light coves + fluted acoustic soffit fins!
        xi = ca * rx_in
        zi = zc + sa * rz_in
        b.box((xi, 0.0, zi), (seg_l * 0.94, 0.16, 0.045), "mktr_emissive_headlight_warm", bucket="raw", rot=(0.0, -ang, 0.0))
        for sy in (-0.68, 0.68):
            b.box((xi, sy, zi), (seg_l * 1.02, 0.09, 0.09), "mktr_maglev_livery_teal", bucket="mech", rot=(0.0, -ang, 0.0))
        # Flanking 100% OPAQUE coffered carbon-slate & titanium acoustic eave panels (REPLACES mktr_psd_clear_glass!)
        for sy in (-1.04, 1.04):
            b.chamfer_box((xm, sy, zm), (seg_l * 0.96, 0.56, 0.042), cut=0.010, mat="mktr_carbon_slate", bucket="mech", rot=(0.0, -ang, 0.0))
            b.box((xm, sy + (0.24 if sy > 0 else -0.24), zm), (seg_l * 0.96, 0.06, 0.056), "mk_armor_hull", bucket="fine", rot=(0.0, -ang, 0.0))


def build_mktr_luggage_security_scanner_3m(b: TransitMicroBuilder) -> None:
    """21. Tier-3 AAA 3m transit concourse quantum/X-ray baggage scanner (100% opaque Nanite, ZERO glass)
    w/ 22 chrome rollers, leaded rubber flaps, hooded screening MFDs, breaker panel, heatsink, louvers & Fresnel strobe."""
    a = t3.Tier3Adapter(b, palette=_MKTR_T3_PALETTE)
    # Motorized low-profile stainless steel intake & exit conveyor tables (X=-1.56..+1.56, Z=0..0.78)
    for sx in (-1.08, 1.08):
        b.chamfer_box((sx, 0.0, 0.38), (0.98, 0.88, 0.76), cut=0.04, mat="mktr_carbon_slate", bucket="plate")
        t3.add_angled_louver_vent_grille(a, center=(sx, -0.442, 0.38), width=0.66, height=0.38, depth=0.036, blade_count=6, angle_deg=24.0)
        t3.add_recessed_hex_bolt_plate(a, center=(sx, 0.442, 0.38), width=0.58, height=0.34, thick=0.016, cols=3, rows=2, rot=(-math.pi * 0.5, 0.0, 0.0))
    # 22 individual chrome conveyor rollers spanning intake + tunnel + exit beds!
    for ri in range(22):
        rx = -1.48 + ri * 0.14
        b.cylinder((rx, 0.0, 0.78), 0.036, 0.74, "mk_chrome", segs=12, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    # Side brushed-titanium baggage guide rails along conveyor bed
    for sy in (-0.42, 0.42):
        b.box((0.0, sy, 0.84), (3.12, 0.045, 0.10), "mk_armor_hull", bucket="mech")

    # Aerodynamic pearlescent-white & cobalt-teal central scanning tunnel arch (X=-0.58..+0.58, Z=0.14..1.86)!
    b.chamfer_box((0.0, 0.0, 1.34), (1.18, 1.14, 1.04), cut=0.12, mat="mktr_aero_ceramic_white", bucket="plate")
    b.chamfer_box((0.0, 0.0, 1.84), (1.12, 1.06, 0.10), cut=0.08, mat="mktr_maglev_livery_teal", bucket="mech")
    # Recessed dark tunnel cavity + 100% OPAQUE leaded-elastomer radiation flaps (REPLACES mktr_canopy_glass!) + scan ring!
    b.box((0.0, 0.0, 1.24), (1.22, 0.78, 0.76), "mk_steel_dark", bucket="fine")
    for sx in (-0.59, 0.59):
        for ci in range(6):
            cy = -0.30 + ci * 0.12
            b.box((sx, cy, 1.24), (0.018, 0.095, 0.70), "mktr_rubber_bumper", bucket="fine")
        b.ring((sx * 0.98, 0.0, 1.24), 0.42, 0.37, 0.04, "mktr_emissive_mag_cyan", segs=20, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))
    # Rear (+Y) quantum emitter heatsink, NEMA junction box & rivet seam strip (strictly Y <= 0.57)
    t3.add_cooling_fin_heatsink_block(a, center=(0.0, 0.555, 1.36), width=0.72, depth=0.065, height=0.46, fin_count=12, rot=(0.0, 0.0, math.pi))
    t3.add_cable_gland_junction_box(a, center=(-0.36, 0.545, 0.96), width=0.28, height=0.22, depth=0.075, glands_bottom=3, glands_side=1, rot=(0.0, 0.0, math.pi))
    t3.add_rivet_seam_strip(a, p0=(-0.54, -0.568, 1.72), p1=(0.54, -0.568, 1.72), width=0.036, thick=0.008, pitch=0.18, up=(0.0, -1.0, 0.0))
    # Rooftop armored Fresnel green clearance status beacon (Z <= 2.01m)
    t3.add_fresnel_strobe_beacon(a, center=(0.0, 0.0, 1.88), radius=0.075, height=0.13, guard_posts=4, emitter_mat="emi_green")

    # Flanking ergonomic operator inspection desk w/ hooded screening MFDs, keypad, breaker bank & braided umbilical!
    b.chamfer_box((0.0, -0.84, 0.48), (1.24, 0.52, 0.96), cut=0.04, mat="mktr_carbon_slate", bucket="plate")
    t3.add_industrial_toggle_breaker_panel(a, center=(-0.34, -1.060, 0.72), width=0.28, height=0.22, depth=0.032, cols=4, rows=2)
    t3.add_keypad_access_terminal(a, center=(0.34, -1.060, 0.72), width=0.16, height=0.22, depth=0.032)
    t3.add_braided_hose_loom(
        a, p0=(0.56, -0.78, 0.62), p1=(0.68, -0.58, 0.52), p2=(0.66, -0.32, 0.66), p3=(0.54, -0.18, 0.88),
        radius=0.016, strands=2, segs=14, ring_segs=8, n_clamps=2,
    )
    for mx, reg in ((-0.32, "security_cam"), (0.32, "cargo_manifest")):
        b.cylinder((mx, -0.84, 1.08), 0.028, 0.24, "mk_chrome", segs=10, bucket="fine")
        t3.add_recessed_mfd_bezel_screen(a, center=(mx, -0.855, 1.32), width=0.54, height=0.36, depth=0.052, tile=reg, hood_depth=0.036, rot=(math.radians(-14.0), 0.0, 0.0))


def build_mktr_suspended_direction_sign_4m(b: TransitMicroBuilder) -> None:
    """22. Tier-3 AAA 4m double-sided aerodynamic airfoil suspended station wayfinding sign blade (100% opaque Nanite)
    w/ machined ceiling anchor flanges, hooded dual MFDs, cooling fins, rivet seams & chevron end-caps."""
    a = t3.Tier3Adapter(b, palette=_MKTR_T3_PALETTE)
    # Ceiling anchor rail + twin telescoping brushed-chrome suspension rods (Z=0.78..1.36)
    b.chamfer_box((0.0, 0.0, 1.32), (3.44, 0.24, 0.07), cut=0.02, mat="mktr_carbon_slate", bucket="mech")
    for sx in (-1.34, 1.34):
        b.cylinder((sx, 0.0, 1.04), 0.026, 0.54, "mk_chrome", segs=14, bucket="smooth")
        t3.add_machined_anchor_flange(a, center=(sx, 0.0, 1.30), outer_r=0.105, inner_r=0.045, height=0.042, bolt_count=6, gusset_count=3)
        b.ring((sx, 0.0, 0.78), 0.058, 0.026, 0.035, "mk_armor_hull", segs=16, bucket="fine")
        b.clevis_yoke((sx, 0.0, 0.80), rot=(0.0, 0.0, 0.0), width=0.14, depth=0.12, pin_r=0.018, mat="mk_armor_hull")
    t3.add_cable_gland_junction_box(a, center=(0.0, 0.0, 1.24), width=0.32, height=0.18, depth=0.065, glands_bottom=2, glands_side=2, rot=(math.pi * 0.5, 0.0, 0.0))

    # Aerodynamic sleek tapered airfoil sign housing (4.00 x 0.26 x 0.64m, Z=0.14..0.78)!
    b.chamfer_box((0.0, 0.0, 0.46), (3.82, 0.24, 0.62), cut=0.06, mat="mktr_aero_ceramic_white", bucket="plate")
    b.chamfer_box((0.0, 0.0, 0.76), (3.74, 0.20, 0.06), cut=0.03, mat="mktr_maglev_livery_teal", bucket="mech")
    b.box((0.0, 0.0, 0.145), (3.48, 0.08, 0.020), "mktr_emissive_headlight_warm", bucket="raw")
    t3.add_cooling_fin_heatsink_block(a, center=(0.0, 0.0, 0.795), width=1.42, depth=0.045, height=0.14, fin_count=14, rot=(-math.pi * 0.5, 0.0, 0.0))
    # Glowing directional chevron end-caps (left cyan, right green)!
    b.chamfer_box((-1.94, 0.0, 0.46), (0.14, 0.22, 0.52), cut=0.04, mat="mktr_emissive_mag_cyan", bucket="raw")
    b.chamfer_box((1.94, 0.0, 0.46), (0.14, 0.22, 0.52), cut=0.04, mat="mktr_emissive_status_green", bucket="raw")

    # Dual-sided backlit crisp 2K transit direction & hooded flight-departures MFDs + rivet seams!
    for sy_s, face in ((-1.0, "-Y"), (1.0, "+Y")):
        rot_f = (0.0, 0.0, 0.0 if sy_s < 0 else math.pi)
        b.box((0.0, sy_s * 0.118, 0.46), (3.58, 0.022, 0.50), "mktr_carbon_slate", bucket="fine")
        b.atlas_quad((-0.88, sy_s * 0.136, 0.46), 1.66, 0.42, atlas="signage", region="sector_07_transit", facing=face)
        t3.add_recessed_mfd_bezel_screen(a, center=(0.88, sy_s * 0.122, 0.46), width=1.66, height=0.42, depth=0.024, tile="flight_departures", hood_depth=0.018, rot=rot_f)
        t3.add_rivet_seam_strip(a, p0=(-1.72, sy_s * 0.125, 0.74), p1=(1.72, sy_s * 0.125, 0.74), width=0.028, thick=0.006, pitch=0.22, up=(0.0, sy_s, 0.0))
        t3.add_recessed_hex_bolt_plate(a, center=(0.0, sy_s * 0.125, 0.46), width=0.14, height=0.38, thick=0.010, cols=2, rows=3, rot=(-sy_s * math.pi * 0.5, 0.0, 0.0))


def build_mktr_emergency_comm_pillar_2m(b: TransitMicroBuilder) -> None:
    """23. Tier-3 AAA High-visibility 2m transit station emergency intercom & help monolith (100% opaque Nanite,
    ZERO glass) w/ armored Fresnel strobe, hooded video MFD, keypad, opaque AED latch cabinet & rear louvers."""
    a = t3.Tier3Adapter(b, palette=_MKTR_T3_PALETTE)
    # Bolted brushed-titanium plinth base (Z=0..0.18) + machined anchor flange & 4 root gussets
    b.chamfer_box((0.0, 0.0, 0.08), (0.76, 0.66, 0.16), cut=0.08, mat="mktr_carbon_slate", bucket="heavy")
    t3.add_machined_anchor_flange(a, center=(0.0, 0.0, 0.155), outer_r=0.31, inner_r=0.19, height=0.055, bolt_count=8, gusset_count=4)
    for gi in range(4):
        ga = gi * math.pi * 0.5 + math.pi * 0.25
        t3.add_gusset_bracket_rib(a, center=(math.cos(ga) * 0.24, math.sin(ga) * 0.20, 0.16), length=0.14, height=0.22, thick=0.018, flange_w=0.048, lightening_holes=1, rot=(0.0, 0.0, ga))

    # Sleek tapered pearlescent-white & emergency-red aerospace monolith tower (Z=0.16..2.22)!
    bot_p = [(-0.28, -0.22), (0.28, -0.22), (0.28, 0.22), (-0.28, 0.22)]
    top_p = [(-0.22, -0.17), (0.22, -0.17), (0.22, 0.17), (-0.22, 0.17)]
    b.tapered_prism(bot_p, top_p, 0.16, 2.22, mat="mktr_aero_ceramic_white", bucket="plate")
    for sx in (-1.0, 1.0):
        b.beam((sx * 0.28, 0.0, 0.18), (sx * 0.23, 0.0, 2.20), 0.065, 0.32, "mk_accent_red", bucket="mech")
        b.beam((sx * 0.30, -0.10, 0.22), (sx * 0.25, -0.08, 2.16), 0.018, 0.025, "mktr_emissive_brake_red", bucket="raw")
        t3.add_rivet_seam_strip(a, p0=(sx * 0.315, 0.05, 0.32), p1=(sx * 0.268, 0.04, 2.08), width=0.036, thick=0.008, pitch=0.14, up=(sx, 0.0, 0.0))
        t3.add_recessed_hex_bolt_plate(a, center=(sx * 0.295, 0.0, 0.72), width=0.22, height=0.26, thick=0.014, cols=2, rows=2, rot=(0.0, sx * math.pi * 0.5, 0.0))

    # Recessed illuminated emergency intercom alcove w/ security optic lens, hooded video MFD, louvers & keypad!
    b.chamfer_box((0.0, -0.195, 1.92), (0.38, 0.036, 0.18), cut=0.01, mat="mktr_carbon_slate", bucket="fine")
    b.atlas_quad((0.0, -0.218, 1.92), 0.34, 0.13, atlas="signage", region="restricted_access", facing="-Y")
    t3.add_holo_projector_emitter_lens(a, center=(0.0, -0.195, 2.10), radius=0.052, height=0.045, rot=(math.pi * 0.5, 0.0, 0.0))
    t3.add_recessed_mfd_bezel_screen(a, center=(0.0, -0.205, 1.48), width=0.38, height=0.40, depth=0.048, tile="subspace_comms", hood_depth=0.036)
    t3.add_angled_louver_vent_grille(a, center=(0.0, -0.212, 1.14), width=0.32, height=0.16, depth=0.032, blade_count=6, angle_deg=22.0)
    # Emergency push-button + armored numeric keypad beside it
    b.cylinder((-0.09, -0.225, 0.92), 0.052, 0.032, "mk_chrome", segs=16, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
    b.cylinder((-0.09, -0.244, 0.92), 0.038, 0.018, "mktr_emissive_brake_red", segs=16, bucket="raw", rot=(math.pi * 0.5, 0.0, 0.0))
    t3.add_keypad_access_terminal(a, center=(0.085, -0.218, 0.92), width=0.15, height=0.22, depth=0.034)

    # Lower 100% OPAQUE armored AED medical/fire kit cabinet w/ emblem, hinge knuckles & quick-release latch (REPLACES mktr_psd_clear_glass!)
    b.chamfer_box((0.0, -0.215, 0.52), (0.38, 0.06, 0.44), cut=0.015, mat="mk_accent_red", bucket="mech")
    b.chamfer_box((0.0, -0.244, 0.52), (0.30, 0.022, 0.34), cut=0.010, mat="mktr_aero_ceramic_white", bucket="plate")
    b.box((0.0, -0.258, 0.52), (0.14, 0.010, 0.044), "mk_accent_red", bucket="fine")
    b.box((0.0, -0.258, 0.52), (0.044, 0.010, 0.14), "mk_accent_red", bucket="fine")
    b.box((0.0, -0.256, 0.67), (0.18, 0.010, 0.016), "mktr_emissive_status_green", bucket="raw")
    t3.add_hinge_knuckle_pin(a, center=(-0.185, -0.238, 0.52), length=0.30, leaf_w=0.045, leaf_t=0.010, knuckle_r=0.012, knuckles=5)
    t3.add_compression_latch_handle(a, center=(0.145, -0.242, 0.52), width=0.082, height=0.12, depth=0.024)

    # Rooftop armored 360-deg Fresnel crimson strobe beacon (100% opaque, crown at Z=2.54m)
    t3.add_fresnel_strobe_beacon(a, center=(0.0, 0.0, 2.22), radius=0.125, height=0.32, guard_posts=4, emitter_mat="emi_red")
    # Rear (+Y) ventilation louvers, heatsink & NEMA power junction box
    t3.add_angled_louver_vent_grille(a, center=(0.0, 0.205, 1.06), width=0.36, height=0.56, depth=0.042, blade_count=9, angle_deg=24.0, rot=(0.0, 0.0, math.pi))
    t3.add_cooling_fin_heatsink_block(a, center=(0.0, 0.205, 1.66), width=0.30, depth=0.07, height=0.36, fin_count=10, rot=(0.0, 0.0, math.pi))
    t3.add_cable_gland_junction_box(a, center=(0.0, 0.215, 0.48), width=0.28, height=0.24, depth=0.085, glands_bottom=3, glands_side=1, rot=(0.0, 0.0, math.pi))
    b.bolt_row((-0.20, -0.22, 0.22), (0.20, -0.22, 0.22), 5, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.012, mat="mk_chrome")


def build_mktr_charging_dock_bollard_2m(b: TransitMicroBuilder) -> None:
    """24. Tier-3 AAA 2m rail/tram wayside inductive rapid-charging power bollard (100% opaque Nanite)
    w/ twin canted pedestals, hooded power-grid MFDs, braided umbilical looms, anchor flanges, louvers & heatsinks."""
    a = t3.Tier3Adapter(b, palette=_MKTR_T3_PALETTE)
    # Beveled concrete trackside service island + protective brushed-steel tubular crash hoops (1.64 x 0.88 x 0.14m)
    b.chamfer_box((0.0, 0.0, 0.07), (1.64, 0.88, 0.14), cut=0.08, mat="mktr_station_concrete_deck", bucket="heavy")
    for sx in (-0.72, 0.72):
        b.bezier_hose((sx, -0.34, 0.14), (sx, -0.34, 0.62), (sx, 0.34, 0.62), (sx, 0.34, 0.14),
                      radius=0.026, segs=14, ring_segs=8, mat="mk_chrome", clamp_mat="mk_gunmetal", n_clamps=0, add_fittings=False)

    # Twin sleek canted aerospace white & cobalt-teal wayside rail/tram power-feed pedestals (X=-0.36 & +0.36)!
    for sx in (-0.36, 0.36):
        side = -1.0 if sx < 0 else 1.0
        t3.add_machined_anchor_flange(a, center=(sx, 0.0, 0.14), outer_r=0.22, inner_r=0.11, height=0.05, bolt_count=6, gusset_count=4)
        b.push_xform(Matrix.Translation(Vector((sx, 0.0, 0.14))) @ Matrix.Rotation(math.radians(-6.0), 4, "X"))
        b.chamfer_box((0.0, 0.0, 0.72), (0.44, 0.38, 1.44), cut=0.06, mat="mktr_aero_ceramic_white", bucket="plate")
        b.chamfer_box((0.0, 0.02, 1.44), (0.46, 0.40, 0.08), cut=0.05, mat="mktr_maglev_livery_teal", bucket="mech")
        # Vertical segmented glowing charge-level cyan/green LED bar graph!
        for bi in range(5):
            bz = 0.34 + bi * 0.14
            b.box((0.0, -0.198, bz), (0.24, 0.016, 0.08), "mktr_emissive_status_green" if bi < 3 else "mktr_emissive_mag_cyan", bucket="raw")
        # Hooded upper power-grid telemetry MFD + keypad inside tilted pedestal frame!
        a_local = t3.Tier3Adapter(b, palette=_MKTR_T3_PALETTE)
        t3.add_recessed_mfd_bezel_screen(a_local, center=(0.0, -0.195, 1.18), width=0.32, height=0.26, depth=0.036, tile="power_grid", hood_depth=0.026)
        t3.add_industrial_toggle_breaker_panel(a_local, center=(0.0, -0.195, 0.22), width=0.24, height=0.14, depth=0.028, cols=3, rows=1)
        # Magnetic holster docking socket on outer flank + high-voltage copper bus collar!
        b.cylinder((side * 0.23, -0.02, 0.96), 0.065, 0.08, "mktr_copper_coil", segs=14, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
        b.pop_xform()
        # Heavy Tier-3 braided liquid-cooled charging umbilical cable looping gracefully out of pedestal into holster!
        t3.add_braided_hose_loom(
            a, p0=(sx + side * 0.22, 0.02, 1.08), p1=(sx + side * 0.32, -0.18, 0.72),
            p2=(sx + side * 0.28, -0.22, 0.36), p3=(sx + side * 0.18, -0.04, 0.42),
            radius=0.020, strands=2, segs=16, ring_segs=10, n_clamps=2,
        )
        t3.add_angled_louver_vent_grille(a, center=(sx, 0.205, 0.66), width=0.30, height=0.46, depth=0.038, blade_count=8, angle_deg=22.0, rot=(0.0, 0.0, math.pi))
        t3.add_cooling_fin_heatsink_block(a, center=(sx, 0.245, 1.18), width=0.30, depth=0.055, height=0.32, fin_count=10, rot=(0.0, 0.0, math.pi))
        t3.add_cable_gland_junction_box(a, center=(sx, 0.215, 0.32), width=0.26, height=0.18, depth=0.070, glands_bottom=3, glands_side=1, rot=(0.0, 0.0, math.pi))


# ===========================================================================
# CANONICAL 24-PART FUTURISTIC MAGLEV, TRAM & RAIL STATION CATALOG
# ===========================================================================
TRANSIT_CATALOG: list[dict[str, Any]] = [
    # Group 1 — Maglev Rolling Stock, Street Tram & Guideway (8)
    {"id": "mktr_maglev_lead_cab_car_14m",         "category": "1_maglev_tram",     "builder": build_mktr_maglev_lead_cab_car_14m,         "dims": (14.12, 3.30, 3.88), "pivot": "base_center", "desc": "14m streamlined bullet-nose maglev locomotive cab w/ swept canopy, LED blades & mag-bogies"},
    {"id": "mktr_maglev_passenger_coach_14m",      "category": "1_maglev_tram",     "builder": build_mktr_maglev_passenger_coach_14m,      "dims": (14.16, 3.30, 3.74), "pivot": "base_center", "desc": "14m articulated maglev passenger coach w/ dual gangway bellows, panoramic glass & mag-skirts"},
    {"id": "mktr_elevated_magrail_track_beam_16m", "category": "1_maglev_tram",     "builder": build_mktr_elevated_magrail_track_beam_16m, "dims": (16.00, 3.86, 2.36), "pivot": "base_center", "desc": "16m elevated hollow box-girder maglev viaduct track beam w/ 32 copper linear-stator coils"},
    {"id": "mktr_magrail_power_collector_pylon_6m","category": "1_maglev_tram",     "builder": build_mktr_magrail_power_collector_pylon_6m,"dims": (2.36, 3.44, 6.02), "pivot": "base_center", "desc": "6m sculptural Y-tapered maglev support & HV power-feed pylon w/ copper busbars & OLED cabinet"},
    {"id": "mktr_guideway_switch_junction_16m",    "category": "1_maglev_tram",     "builder": build_mktr_guideway_switch_junction_16m,    "dims": (16.00, 6.18, 3.86), "pivot": "base_center", "desc": "16m articulated beam-bending maglev track switch junction w/ diverging spur & 4 hydraulic rams"},
    {"id": "mktr_acoustic_glass_noise_barrier_8m", "category": "1_maglev_tram",     "builder": build_mktr_acoustic_glass_noise_barrier_8m, "dims": (8.00, 1.06, 3.30), "pivot": "base_center", "desc": "8m curved elevated-transit acoustic clear-glass noise barrier wall w/ 5 brushed-titanium ribs"},
    {"id": "mktr_street_tram_articulated_car_12m", "category": "1_maglev_tram",     "builder": build_mktr_street_tram_articulated_car_12m, "dims": (12.00, 2.86, 4.00), "pivot": "base_center", "desc": "12m low-floor articulated bi-directional sci-fi street tram w/ panoramic glass & guided mag-bogies"},
    {"id": "mktr_monorail_tunnel_portal_12m",      "category": "1_maglev_tram",     "builder": build_mktr_monorail_tunnel_portal_12m,      "dims": (12.00, 6.24, 7.12), "pivot": "base_center", "desc": "12m sculpted beveled concrete & titanium rail tunnel portal w/ acoustic pressure-wave baffles"},

    # Group 2 — Station Platform & Passenger Flow (8)
    {"id": "mktr_platform_screen_door_bay_8m",     "category": "2_station_flow",    "builder": build_mktr_platform_screen_door_bay_8m,     "dims": (8.02, 0.64, 3.16), "pivot": "base_center", "desc": "8m automated glass Platform Screen Door (PSD) wall w/ sliding doors & overhead arrival boards"},
    {"id": "mktr_contactless_fare_gate_bank_6m",   "category": "2_station_flow",    "builder": build_mktr_contactless_fare_gate_bank_6m,   "dims": (6.00, 1.88, 1.24), "pivot": "base_center", "desc": "6m 4-lane contactless concourse fare gate bank w/ glass flapper paddles, NFC rings & ADA lane"},
    {"id": "mktr_station_escalator_bank_8m",       "category": "2_station_flow",    "builder": build_mktr_station_escalator_bank_8m,       "dims": (8.34, 3.04, 4.98), "pivot": "base_center", "desc": "8m dual-lane parallel futuristic escalator bank w/ 44 grooved steps, glass rails & cyan LEDs"},
    {"id": "mktr_panoramic_turbolift_car_4m",      "category": "2_station_flow",    "builder": build_mktr_panoramic_turbolift_car_4m,      "dims": (3.16, 3.12, 3.86), "pivot": "base_center", "desc": "4m panoramic clear-glass mag-drive station turbolift cabin w/ vertical guide bogies & console"},
    {"id": "mktr_overhead_departure_gantry_8m",    "category": "2_station_flow",    "builder": build_mktr_overhead_departure_gantry_8m,    "dims": (8.24, 1.26, 5.24), "pivot": "base_center", "desc": "8m span concourse departure gantry w/ Y-columns, 3 huge dual-sided backlit displays & downlights"},
    {"id": "mktr_platform_bench_and_shelter_6m",   "category": "2_station_flow",    "builder": build_mktr_platform_bench_and_shelter_6m,   "dims": (6.12, 2.30, 3.22), "pivot": "base_center", "desc": "6m cantilevered glass-and-titanium platform passenger shelter w/ arrival map & contoured benches"},
    {"id": "mktr_ticket_holo_kiosk_2m",            "category": "2_station_flow",    "builder": build_mktr_ticket_holo_kiosk_2m,            "dims": (1.60, 1.06, 2.38), "pivot": "base_center", "desc": "2m freestanding automated transit pass kiosk w/ dual angled OLEDs, NFC reader & holo halo"},
    {"id": "mktr_tactile_platform_edge_strip_8m",  "category": "2_station_flow",    "builder": build_mktr_tactile_platform_edge_strip_8m,  "dims": (8.00, 1.52, 0.26), "pivot": "base_center", "desc": "8m precision platform boarding edge w/ dynamic cyan/green LED nosing, 3D tactile domes & grate"},

    # Group 3 — Rail Concourse, Tramway & Trackside Infrastructure (8)
    {"id": "mktr_rail_buffer_stop_and_signal_6m",  "category": "3_rail_concourse",  "builder": build_mktr_rail_buffer_stop_and_signal_6m,  "dims": (5.96, 3.96, 4.24), "pivot": "base_center", "desc": "6m heavy hydraulic rail-end buffer stop & cantilevered digital rail-aspect signal mast"},
    {"id": "mktr_tram_boarding_canopy_shelter_10m","category": "3_rail_concourse",  "builder": build_mktr_tram_boarding_canopy_shelter_10m,"dims": (10.16, 3.24, 3.70), "pivot": "base_center", "desc": "10m street-level cantilevered glass-and-titanium tram boarding canopy pavilion w/ benches & map"},
    {"id": "mktr_transit_route_map_wall_4m",       "category": "3_rail_concourse",  "builder": build_mktr_transit_route_map_wall_4m,       "dims": (4.02, 0.68, 2.74), "pivot": "base_center", "desc": "4m concourse backlit transit network map wall w/ 3D raised glowing color-coded metro lines"},
    {"id": "mktr_pedestrian_concourse_arch_8m",    "category": "3_rail_concourse",  "builder": build_mktr_pedestrian_concourse_arch_8m,    "dims": (8.56, 2.66, 5.82), "pivot": "base_center", "desc": "8m span architectural station concourse vaulted rib arch w/ continuous warm/cyan light coves"},
    {"id": "mktr_luggage_security_scanner_3m",     "category": "3_rail_concourse",  "builder": build_mktr_luggage_security_scanner_3m,     "dims": (3.16, 1.72, 2.02), "pivot": "base_center", "desc": "3m concourse baggage screening tunnel w/ 22 chrome rollers, cyan scan ring & dual-OLED console"},
    {"id": "mktr_suspended_direction_sign_4m",     "category": "3_rail_concourse",  "builder": build_mktr_suspended_direction_sign_4m,     "dims": (4.04, 0.30, 1.36), "pivot": "ceiling_top", "desc": "4m sleek double-sided aerodynamic suspended wayfinding blade w/ glowing directional chevrons"},
    {"id": "mktr_emergency_comm_pillar_2m",        "category": "3_rail_concourse",  "builder": build_mktr_emergency_comm_pillar_2m,        "dims": (0.76, 0.66, 2.56), "pivot": "base_center", "desc": "2m station emergency intercom monolith w/ 360 crimson strobe, video link & lower AED cabinet"},
    {"id": "mktr_charging_dock_bollard_2m",        "category": "3_rail_concourse",  "builder": build_mktr_charging_dock_bollard_2m,        "dims": (1.64, 0.94, 1.66), "pivot": "base_center", "desc": "2m wayside rail/tram inductive rapid-charging power bollard w/ twin pedestals & umbilical hoses"},
]

TRANSIT_BY_ID: dict[str, dict[str, Any]] = {spec["id"]: spec for spec in TRANSIT_CATALOG}

MicroBuilder = TransitMicroBuilder
MicroAssembler = mk.MicroAssembler
stamp = mk.stamp
stamp_line = mk.stamp_line
stamp_grid = mk.stamp_grid
_mesh_tri_count = mk._mesh_tri_count
_mesh_bounds = mk._mesh_bounds


def build_transit_cache(
    theme_mats: dict[str, bpy.types.Material] | None = None,
    *,
    part_ids: list[str] | None = None,
    export_dir: str | None = None,
    verbose: bool = True,
) -> dict[str, bpy.types.Mesh]:
    """Builds, caches, and optionally exports all 24 Futuristic Transit Tier-1 GLBs & manifest."""
    mats = theme_mats if theme_mats is not None else build_theme_materials("concord_transit")
    targets = TRANSIT_CATALOG if part_ids is None else [TRANSIT_BY_ID[pid] for pid in part_ids]

    cache: dict[str, bpy.types.Mesh] = {}
    manifest_parts: list[dict[str, Any]] = []
    total_tris = 0

    if export_dir:
        os.makedirs(export_dir, exist_ok=True)

    for idx, spec in enumerate(targets, 1):
        pid = spec["id"]
        builder_fn: Callable[[TransitMicroBuilder], None] = spec["builder"]
        mb = TransitMicroBuilder(pid)
        builder_fn(mb)
        mesh = mb.finish(mats)
        cache[pid] = mesh

        tris = _mesh_tri_count(mesh)
        verts = len(mesh.vertices)
        bmin, bmax = _mesh_bounds(mesh)
        size = [round(bmax[i] - bmin[i], 4) for i in range(3)]
        slot_keys = json.loads(mesh.get("mk_slot_keys", "[]"))
        total_tris += tris

        if export_dir:
            tmp_obj = bpy.data.objects.new(pid, mesh)
            bpy.context.scene.collection.objects.link(tmp_obj)
            glb_path = os.path.join(export_dir, f"{pid}.glb")
            export_glb(tmp_obj, glb_path)
            bpy.data.objects.remove(tmp_obj, do_unlink=True)

        manifest_parts.append({
            "index": idx,
            "id": pid,
            "category": spec["category"],
            "description": spec["desc"],
            "pivot": spec["pivot"],
            "tris": tris,
            "verts": verts,
            "bounds_min": bmin,
            "bounds_max": bmax,
            "size_m": size,
            "materials": slot_keys,
            "glb": f"{pid}.glb" if export_dir else None,
        })
        if verbose:
            print(
                f"[micro_kit_transit_systems] ({idx:02d}/{len(targets):02d}) {pid:40s} | "
                f"{tris:6,d} tris | {size[0]:.2f}x{size[1]:.2f}x{size[2]:.2f}m",
                flush=True,
            )

    if export_dir:
        manifest = {
            "library": "SpaceGame_Tier1_MicroKit_TransitSystems",
            "version": "1.0",
            "part_count": len(manifest_parts),
            "total_unique_tris": total_tris,
            "avg_tris_per_part": round(total_tris / max(1, len(manifest_parts)), 1),
            "categories": sorted({p["category"] for p in manifest_parts}),
            "parts": manifest_parts,
        }
        mpath = os.path.join(export_dir, "micro_kit_transit_systems_manifest.json")
        with open(mpath, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
        if verbose:
            print(
                f"[micro_kit_transit_systems] Manifest written: {mpath} "
                f"({len(manifest_parts)} parts, {total_tris:,d} total unique tris)",
                flush=True,
            )

    return cache


if __name__ == "__main__":
    build_transit_cache(build_theme_materials("concord_transit"), export_dir=TRANSIT_OUT_DIR)
