"""SpaceGame Hyper-Detailed `micro_kit` Variant & Cross-Kitbash Factory — Wave 2 (`micro_kit_variants_wave2.py`).

Expands SpaceGame's shared Tier-1 Cultural Variant Library by 32 MORE brand-new
hyper-detailed geometric cultural variants (`8 NEW base micro_kit.py parts x 4
civilizations`), growing the variant library from 32 -> 64 geometric variants
(and total shared Tier-1 micro-kit assets to 174 unique AAA micro-parts):

  8 NEW Wave 2 Base Parts (ZERO overlap with Wave 1):
    1. `mk_corner_bumper_4m`    (Structural Corner Pillar, 4m)
    2. `mk_stair_flight_4m`     (Navigable Stair Flight, 4m / 3.6m rise)
    3. `mk_catwalk_grate_4m`    (Mezzanine Catwalk / Grate Deck, 4m)
    4. `mk_hvac_louver_bay_4m`  (HVAC / Vent Louver Bay, 4m)
    5. `mk_int_holo_pedestal`   (Holographic Command Pedestal)
    6. `mk_int_ergo_chair`      (Ergonomic Operator Chair)
    7. `mk_int_wall_cabinet`    (Supply Locker & Cargo Case Stack)
    8. `mk_pipe_bundle_4m`      (Pipe Bundle / Wall Mechanical Manifold, 4m)

  4 Radically Distinct Civilizations (real BMesh geometric modification, surgical
  spatial stripping, partial sub-mesh cross-kitbashing, deterministic denting,
  and 38 scanned PBR culture slots — ZERO flat recolors):
    - `core_luxury`      (Pearl-ceramic, champagne-gold, dark marble, frameless glass, teal/warm coves)
    - `military_heavy`   (Angled olive-drab ERA reactive armor, blast-steel, gun-ports, DEFCON strobes)
    - `frontier_salvage` (Stripped cladding exposing internals, 3D corrugated rust, wood planks, draped tarps, cage lanterns)
    - `industrial_heavy` (Cross-kitbashed pipe manifolds & glowing thermal radiators, red shutoff valves, hazard cages & pad-eyes)

Imports and reuses `loc_kit.micro_kit` and `loc_kit.micro_kit_variants` cleanly
without modifying any existing files. Fixes BMesh donor cloning in `include_part`
via `BMVert`-object-identity keying so zero donor vertices with `v.index == -1`
are ever dropped.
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
from loc_kit import micro_kit_variants as mkv  # noqa: E402
from loc_kit import pbr_materials as pbr  # noqa: E402
from loc_kit import tier3_detail_lib as t3  # noqa: E402
from loc_kit.geom import PROJECT, export_glb  # noqa: E402

VARIANTS_W2_OUT_DIR = os.path.join(
    PROJECT, "SourceAssets", "generated", "loc_kit", "micro_kit_variants_w2"
)

CULTURES: list[str] = list(mkv.CULTURES)
CULTURE_META: dict[str, dict[str, Any]] = mkv.CULTURE_META
VARIANT_SLOTS: list[str] = list(mkv.VARIANT_SLOTS)
VARIANT_SLOT_IDX: dict[str, int] = dict(mkv.VARIANT_SLOT_IDX)

BASE_PART_IDS_W2: list[str] = [
    "mk_corner_bumper_4m",
    "mk_stair_flight_4m",
    "mk_catwalk_grate_4m",
    "mk_hvac_louver_bay_4m",
    "mk_int_holo_pedestal",
    "mk_int_ergo_chair",
    "mk_int_wall_cabinet",
    "mk_pipe_bundle_4m",
]


# ---------------------------------------------------------------------------
# Wave 2 Scanned PBR Culture Palette (distinct datablocks + crisp Military rim readability)
# ---------------------------------------------------------------------------
def build_variant_materials_w2(culture: str = "studio") -> dict[str, bpy.types.Material]:
    """Builds all 38 PBR materials tuned per culture with crisp bevel highlights on Military Heavy."""
    mats = dict(mkv.build_variant_materials(culture))
    pfx = f"MKVW2_{culture}"

    if culture == "military_heavy":
        # Lift olive-drab albedo slightly & crisp metallic sheen so ERA bevels & bolts pop unmistakably!
        mats["mk_armor_hull"] = pbr.get_layered_material(
            f"{pfx}_base_armor", "painted_steel",
            tint=(0.30, 0.42, 0.29), climate="arid", climate_amount=0.08,
            wealth=0.68, wear=0.40, uv_scale=0.58, triplanar=True,
            rough_bias=-0.02, metallic_override=0.42, bump_strength=0.48,
        )
        mats["mkv_olive_armor"] = pbr.get_layered_material(
            f"{pfx}_olive_armor", "painted_steel",
            tint=(0.29, 0.42, 0.28), climate="arid", climate_amount=0.07,
            wealth=0.66, wear=0.38, uv_scale=0.55, triplanar=True,
            rough_bias=-0.03, metallic_override=0.40, bump_strength=0.46,
        )
        mats["mkv_blast_steel"] = pbr.get_layered_material(
            f"{pfx}_blast_steel", "brushed_titanium",
            tint=(0.22, 0.26, 0.28), climate="arid", climate_amount=0.06,
            wealth=0.64, wear=0.38, uv_scale=0.72, triplanar=True,
            rough_bias=-0.02, metallic_override=0.82, bump_strength=0.42,
        )
    elif culture == "core_luxury":
        # Crisp architectural slate upholstery for executive seating
        mats["mk_upholstery"] = pbr.get_layered_material(
            f"{pfx}_lux_upholstery", "canvas_tarp",
            tint=(0.18, 0.22, 0.28), climate="none", climate_amount=0.0,
            wealth=0.96, wear=0.04, uv_scale=1.60, triplanar=True,
            rough_bias=0.14, metallic_override=0.0, bump_strength=0.28,
        )
    elif culture == "frontier_salvage":
        mats["mk_upholstery"] = pbr.get_layered_material(
            f"{pfx}_salv_upholstery", "canvas_tarp",
            tint=(0.66, 0.32, 0.17), climate="arid", climate_amount=0.22,
            wealth=0.32, wear=0.66, uv_scale=1.40, triplanar=True,
            rough_bias=0.18, metallic_override=0.0, bump_strength=0.68,
        )

    return mats


# ---------------------------------------------------------------------------
# `VariantBuilderW2(mkv.VariantBuilder)`:
#   Clean BMVert-object-identity `include_part` + Wave 2 Bespoke Primitives
# ---------------------------------------------------------------------------
def _rot_mat_local(rot: tuple[float, float, float]) -> Matrix:
    if rot == (0.0, 0.0, 0.0):
        return Matrix.Identity(4)
    return Euler(rot, "XYZ").to_matrix().to_4x4()


class VariantBuilderW2(mkv.VariantBuilder):
    """Wave 2 VariantBuilder with BMVert-object-identity `include_part` (zero dropped
    donor verts when `v.index == -1`) and bespoke Wave 2 geometric sub-assemblies.
    """

    def include_part(
        self,
        builder_fn: Callable[[mk.MicroBuilder], None],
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
        """Builds a `micro_kit.py` base or donor part, surgically strips/clips/dents
        its BMesh geometry, remaps materials, transforms it, and merges it directly
        into this variant's bevel buckets + atlas quads using BMVert-object identity.
        """
        tmp = VariantBuilderW2(f"{self.name}_inc")
        builder_fn(tmp)

        # 1. Partial sub-mesh clipping (keep ONLY faces inside keep_box)
        if keep_box is not None:
            kmin, kmax = keep_box
            for bname, bm in list(tmp.buckets.items()):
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

        # 2. Surgical spatial stripping
        if strip_boxes:
            for smin, smax, allowed_mats in strip_boxes:
                allowed_idx = {VARIANT_SLOT_IDX[m] for m in allowed_mats} if allowed_mats else None
                for bname, bm in list(tmp.buckets.items()):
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

        # 3. Deterministic salvage denting / warping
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

        # 4. Material slot remapping
        idx_remap: dict[int, int] = {}
        if mat_remap:
            for k, v in mat_remap.items():
                if k in VARIANT_SLOT_IDX and v in VARIANT_SLOT_IDX:
                    idx_remap[VARIANT_SLOT_IDX[k]] = VARIANT_SLOT_IDX[v]

        # 5. Transform & merge using BMVert object identity (immune to unindexed v.index == -1!)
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

    # -- Wave 2 Bespoke Cultural Sub-Assembly Primitives --

    def diplomatic_stasis_case(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float] = (0.72, 0.44, 0.36),
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """Sleek chamfered pearl-ceramic & champagne-gold diplomatic courier stasis case w/ glowing cyan seal latch."""
        sx, sy, sz = size
        self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat_local(rot))
        # Dark marble bumper plinth base + main chamfered white ceramic body & lid
        self.chamfer_box((0.0, 0.0, sz * 0.09), (sx * 0.96, sy * 0.96, sz * 0.18), cut=0.03, mat="mkv_dark_marble", bucket="mech")
        self.chamfer_box((0.0, 0.0, sz * 0.46), (sx, sy, sz * 0.56), cut=0.05, mat="mkv_white_ceramic", bucket="plate")
        self.chamfer_box((0.0, 0.0, sz * 0.86), (sx * 0.98, sy * 0.98, sz * 0.24), cut=0.05, mat="mkv_white_ceramic", bucket="plate")
        # Champagne-gold equatorial seal band & corner reinforcement shoes
        self.chamfer_box((0.0, 0.0, sz * 0.72), (sx * 1.02, sy * 1.02, sz * 0.065), cut=0.04, mat="mkv_brushed_gold", bucket="fine")
        for gx in (-sx * 0.34, sx * 0.34):
            self.box((gx, -sy * 0.505, sz * 0.72), (0.08, 0.032, sz * 0.22), "mkv_brushed_gold", bucket="fine")
            self.box((gx, -sy * 0.522, sz * 0.72), (0.042, 0.014, sz * 0.08), "mkv_emissive_teal", bucket="raw")
        # Recessed biometric cyan stasis status strip on center front + top flush gold grab handles
        self.box((0.0, -sy * 0.508, sz * 0.50), (sx * 0.36, 0.022, 0.045), "mkv_dark_marble", bucket="fine")
        self.box((0.0, -sy * 0.520, sz * 0.50), (sx * 0.26, 0.012, 0.020), "mkv_emissive_teal", bucket="raw")
        for hx in (-sx * 0.49, sx * 0.49):
            self.tube((hx, -sy * 0.16, sz * 0.58), (hx, sy * 0.16, sz * 0.58), 0.012, "mkv_brushed_gold", segs=10, bucket="smooth")
        self.pop_xform()

    def ordnance_munitions_case(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float] = (0.78, 0.48, 0.40),
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        stencil: str = "mag_lock_deck",
    ) -> None:
        """Heavy olive-drab armored ordnance/munitions case w/ steel corner guards, lock bar, stencil & tie-down rings."""
        sx, sy, sz = size
        self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat_local(rot))
        # Armored chassis + heavy flanged lid + perimeter rib stiffeners
        self.chamfer_box((0.0, 0.0, sz * 0.44), (sx, sy, sz * 0.78), cut=0.04, mat="mkv_olive_armor", bucket="plate")
        self.chamfer_box((0.0, 0.0, sz * 0.90), (sx * 1.04, sy * 1.04, sz * 0.20), cut=0.04, mat="mkv_blast_steel", bucket="plate")
        for rx in (-sx * 0.46, 0.0, sx * 0.46):
            self.box((rx, 0.0, sz * 0.48), (0.055, sy * 1.05, sz * 0.88), "mkv_blast_steel", bucket="mech")
        # Heavy bolted steel front lock bar + padlock hasp + corner tie-down D-rings
        self.box((0.0, -sy * 0.535, sz * 0.76), (sx * 0.86, 0.036, 0.055), "mk_steel_frame", bucket="mech")
        for lx in (-sx * 0.26, sx * 0.26):
            self.chamfer_box((lx, -sy * 0.54, sz * 0.74), (0.07, 0.05, 0.15), cut=0.01, mat="mk_gunmetal", bucket="fine")
            self.hex_bolt((lx, -sy * 0.57, sz * 0.76), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.012, mat="mk_chrome")
        for ex in (-sx * 0.52, sx * 0.52):
            self.ring((ex, 0.0, sz * 0.62), 0.055, 0.034, 0.022, "mk_hazard_yellow", segs=12, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
        # Crisp military ordnance stencil on front panel
        self.atlas_quad((0.0, -sy * 0.528, sz * 0.36), sx * 0.62, sz * 0.28, atlas="signage", region=stencil, facing="-Y")
        self.pop_xform()

    def scrap_bin(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float] = (0.64, 0.48, 0.46),
        mat: str = "mkv_corrugated_rust",
        trim_mat: str = "mkv_scrap_teal",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        """Mismatched frontier salvaged storage bin w/ welded angle-iron corners, bolted patch & lid rim."""
        sx, sy, sz = size
        self.push_xform(Matrix.Translation(Vector(center)) @ _rot_mat_local(rot))
        self.chamfer_box((0.0, 0.0, sz * 0.46), (sx, sy, sz * 0.90), cut=0.025, mat=mat, bucket="mech")
        self.chamfer_box((0.0, 0.0, sz * 0.94), (sx * 1.05, sy * 1.05, sz * 0.10), cut=0.02, mat=trim_mat, bucket="mech")
        for cx in (-sx * 0.49, sx * 0.49):
            for cy in (-sy * 0.49, sy * 0.49):
                self.box((cx, cy, sz * 0.48), (0.048, 0.048, sz * 0.94), "mk_gunmetal", bucket="fine")
        # Welded mismatched scrap patch on front
        self.box((sx * 0.08, -sy * 0.51, sz * 0.48), (sx * 0.56, 0.026, sz * 0.42), trim_mat, bucket="fine", rot=(0.0, 0.08, 0.0))
        self.bolt_row((-sx * 0.16, -sy * 0.525, sz * 0.62), (sx * 0.30, -sy * 0.525, sz * 0.58), 3,
                      rot=(math.pi * 0.5, 0.0, 0.0), radius=0.011, mat="mk_chrome")
        self.pop_xform()

    def pressurized_hazmat_cylinder(
        self,
        center: tuple[float, float, float],
        radius: float = 0.15,
        height: float = 1.28,
        body_mat: str = "mkv_ind_pipe_orange",
    ) -> None:
        """High-pressure industrial HazMat gas cylinder w/ domed shoulder, valve guard ring, red handwheel & pressure gauge."""
        self.push_xform(Matrix.Translation(Vector(center)))
        body_h = height * 0.74
        self.cylinder((0.0, 0.0, body_h * 0.5 + 0.03), radius, body_h, body_mat, segs=20, bucket="smooth")
        self.ring((0.0, 0.0, 0.035), radius * 1.06, radius * 0.72, 0.07, "mkv_ind_cast", segs=18, bucket="mech")
        # Domed pressure shoulder + neck collar + steel valve roll-guard collar
        self.sphere((0.0, 0.0, body_h + 0.03), (radius, radius, radius * 0.85), body_mat, u_segs=18, v_segs=10)
        top_z = body_h + 0.03 + radius * 0.78
        self.cylinder((0.0, 0.0, top_z + 0.04), radius * 0.34, 0.09, "mk_chrome", segs=14, bucket="smooth")
        self.ring((0.0, 0.0, top_z + 0.07), radius * 0.76, radius * 0.62, 0.13, "mk_hazard_yellow", segs=16, bucket="mech")
        self.handwheel_valve((0.0, 0.0, top_z + 0.07), rot=(0.0, 0.0, 0.0), radius=radius * 0.52, mat="mk_accent_red")
        self.pressure_gauge((0.0, -radius * 0.72, top_z + 0.02), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.044, glow_mat="mk_emissive_amber")
        # Mid-body hazard clamp band
        self.ring((0.0, 0.0, body_h * 0.54), radius * 1.07, radius * 0.99, 0.065, "mk_hazard_yellow", segs=20, bucket="fine")
        self.pop_xform()


# ===========================================================================
# SHARED MATERIAL REMAP PRESETS
# ===========================================================================
REMAP_LUXURY = dict(mkv.REMAP_LUXURY)
REMAP_MILITARY = {
    **mkv.REMAP_MILITARY,
    "mk_hazard_yellow": "mkv_blast_steel",
    "mk_accent_blue": "mkv_olive_armor",
}
REMAP_SALVAGE = dict(mkv.REMAP_SALVAGE)
REMAP_INDUSTRIAL = dict(mkv.REMAP_INDUSTRIAL)


# ===========================================================================
# PART 1: `mk_corner_bumper_4m` (Structural Corner Pillar, 4m) -> 4 VARIANTS
# ===========================================================================
def build_corner_pillar_core_luxury(b: VariantBuilderW2) -> None:
    """Fluted Ceramic Column: Strips shock pads, adds fluted pearl-ceramic & brushed-gold column w/ inset cyan light cove."""
    # Keep chamfered structural pier core & top/bottom collars, strip industrial rubber shock pads & scuff ribs
    b.include_part(
        mk.build_mk_corner_bumper_4m,
        strip_boxes=[((-0.85, -0.85, 0.22), (0.85, 0.85, 3.78), {"mk_upholstery", "mk_steel_frame", "mk_gunmetal", "mk_signage_plate", "mk_emissive_amber", "mk_chrome"})],
        mat_remap={**REMAP_LUXURY, "mk_gunmetal": "mkv_dark_marble"},
    )
    # Sculpted dark-marble & champagne-gold stepped base plinth and crown capital!
    for cz, h in ((0.14, 0.28), (3.86, 0.28)):
        b.chamfer_box((0.0, 0.0, cz), (1.06, 1.06, h), cut=0.28, mat="mkv_dark_marble", bucket="heavy")
        b.chamfer_box((0.0, 0.0, cz + (0.14 if cz < 1.0 else -0.14)), (1.10, 1.10, 0.075), cut=0.29, mat="mkv_brushed_gold", bucket="mech")
    # Mid-height architectural gold waist ring
    b.chamfer_box((0.0, 0.0, 2.00), (0.98, 0.98, 0.12), cut=0.26, mat="mkv_brushed_gold", bucket="mech")

    # 12 sculpted vertical fluted pearl-ceramic architectural ribs hugging all 4 flanks!
    for ang_deg in range(0, 360, 30):
        # Leave clean recessed channel on primary -45° showcase corner (-135° in XY!)
        if ang_deg in (210, 240):
            continue
        a = math.radians(ang_deg)
        r = 0.45
        b.cylinder((math.cos(a) * r, math.sin(a) * r, 2.00), 0.072, 3.42, "mkv_white_ceramic", segs=14, bucket="smooth")
        if ang_deg % 90 == 0:
            b.box((math.cos(a) * (r + 0.045), math.sin(a) * (r + 0.045), 2.00), (0.028, 0.028, 3.38), "mkv_brushed_gold", bucket="fine")

    # Hero inset vertical cyan architectural light cove down the primary -45° chamfered corner!
    b.push_xform(Matrix.Rotation(math.radians(-45.0), 4, "Z"))
    b.box((0.0, -0.43, 2.00), (0.28, 0.10, 3.44), "mkv_dark_marble", bucket="mech")
    b.box((0.0, -0.445, 2.00), (0.095, 0.030, 3.36), "mkv_emissive_teal", bucket="raw")
    for sx in (-0.17, 0.17):
        b.swept_ceramic_fin((sx, -0.34, 2.00), height=3.40, depth=0.24, width=0.095,
                            mat="mkv_white_ceramic", inlay_mat="mkv_brushed_gold", glow_mat="mk_emissive_warm")
    # Horizontal brushed-gold architectural louver accents across the light cove
    for rz in (0.72, 1.36, 2.64, 3.28):
        b.chamfer_box((0.0, -0.49, rz), (0.34, 0.045, 0.055), cut=0.01, mat="mkv_brushed_gold", bucket="fine", axis="X")
    b.pop_xform()

    # Wave 4B Tier-3 AAA Hard-Surface Sub-Assemblies (strictly within [-0.55..0.55, -0.55..0.55, -0.02..4.02])
    a = t3.Tier3Adapter(b, palette=mkv._MKV_T3_PALETTE_LUXURY)
    # 1. Machined base anchor flange collar w/ 12 bolts & 6 gussets seated at Z=0.000
    t3.add_machined_anchor_flange(
        a, center=(0.0, 0.0, 0.0), outer_r=0.53, inner_r=0.38, height=0.11,
        bolt_count=12, gusset_count=6, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    # 2. 4 vertical aerospace rivet splice strips framing cardinal column flutes
    for ang_deg in (0.0, 90.0, 180.0, 270.0):
        ar = math.radians(ang_deg)
        ca, sa = math.cos(ar), math.sin(ar)
        t3.add_rivet_seam_strip(
            a, p0=(ca * 0.49, sa * 0.49, 0.34), p1=(ca * 0.49, sa * 0.49, 3.66),
            width=0.046, thick=0.009, pitch=0.15, up=(ca, sa, 0.0),
            strip_mat="brass", groove_mat="dark", rivet_mat="chrome",
        )
    # 3. 4 recessed hex-bolt service plates + 2 recessed acoustic HVAC intake grilles
    for ang_deg in (0.0, 90.0):
        ar = math.radians(ang_deg)
        ca, sa = math.cos(ar), math.sin(ar)
        for pz in (0.68, 3.32):
            t3.add_recessed_hex_bolt_plate(
                a, center=(ca * 0.48, sa * 0.48, pz), width=0.32, height=0.24, thick=0.014, cols=2, rows=2,
                rot=(math.pi * 0.5, 0.0, ar + math.pi * 0.5), plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
            )
        t3.add_angled_louver_vent_grille(
            a, center=(ca * 0.47, sa * 0.47, 2.58), width=0.38, height=0.28, depth=0.055,
            blade_count=6, angle_deg=26.0, rot=(0.0, 0.0, ar + math.pi * 0.5),
            frame_mat="gunmetal", blade_mat="brass", plenum_mat="dark",
        )
    # 4. Biometric keypad access terminal, compression service latch & NEMA junction box on lower flanks
    t3.add_keypad_access_terminal(
        a, center=(0.48, 0.0, 1.38), width=0.16, height=0.24, depth=0.042,
        rot=(0.0, 0.0, math.pi * 0.5), housing_mat="gunmetal", recess_mat="dark",
        key_mat="ceramic", scan_mat="emi_cyan", status_mat="emi_warm",
    )
    t3.add_compression_latch_handle(
        a, center=(0.0, 0.48, 1.38), width=0.15, height=0.22, depth=0.038,
        rot=(0.0, 0.0, math.pi), housing_mat="dark", paddle_mat="brass", pin_mat="chrome",
    )
    t3.add_cable_gland_junction_box(
        a, center=(0.0, 0.46, 0.72), width=0.26, height=0.22, depth=0.08, glands_bottom=3, glands_side=1,
        rot=(0.0, 0.0, math.pi), box_mat="frame", lid_mat="gunmetal", led_mat="emi_cyan",
    )
    # 5. Recessed crown optical projector emitter turret tucked cleanly inside Z <= 4.00m
    t3.add_holo_projector_emitter_lens(
        a, center=(0.0, 0.0, 3.88), radius=0.22, height=0.10,
        housing_mat="brass", baffle_mat="dark", ring_mat="chrome", emitter_mat="emi_cyan",
    )


def build_corner_pillar_military_heavy(b: VariantBuilderW2) -> None:
    """ERA Corner Bastion: Chamfered reactive-armor ERA corner column w/ bolted bumper skirt & corner strobe."""
    b.include_part(mk.build_mk_corner_bumper_4m, mat_remap=REMAP_MILITARY)
    # Heavy bolted sloped blast-steel defensive bumper skirt around the lower base (Z=0.0..0.54)!
    b.tapered_prism(
        [(-0.62, -0.40), (-0.40, -0.62), (0.58, -0.62), (0.62, 0.58), (-0.62, 0.58)],
        [(-0.50, -0.32), (-0.32, -0.50), (0.50, -0.50), (0.52, 0.50), (-0.50, 0.50)],
        0.0, 0.52, mat="mkv_blast_steel", bucket="heavy",
    )
    # 3 tiers of thick angled ERA reactive armor blocks wrapping the -45° corner & both exposed flanks!
    b.push_xform(Matrix.Rotation(math.radians(-45.0), 4, "Z"))
    for rz in (0.94, 2.02, 3.10):
        b.reactive_armor_brick((0.0, -0.54, rz), (0.56, 0.24, 0.86), tilt_x_deg=16.0,
                               mat="mkv_olive_armor", frame_mat="mkv_blast_steel")
    # Heavy overhanging armored bastion crown cap + corner red tactical strobe beacon!
    b.chamfer_box((0.0, -0.10, 3.88), (0.98, 1.06, 0.24), cut=0.14, mat="mkv_olive_armor", bucket="heavy")
    b.tactical_strobe((0.0, -0.52, 4.00), scale=1.12)
    b.atlas_quad((0.0, -0.665, 2.56), 0.44, 0.18, atlas="signage", region="restricted_access", facing="-Y")
    b.pop_xform()

    # Flanking ERA armor bricks on -X and -Y walls + forged clevis tie-down lugs at base!
    for rot_z in (0.0, -90.0):
        b.push_xform(Matrix.Rotation(math.radians(rot_z), 4, "Z"))
        for rz in (1.16, 2.66):
            b.reactive_armor_brick((0.0, -0.50, rz), (0.52, 0.20, 0.92), tilt_x_deg=14.0,
                                   mat="mkv_olive_armor", frame_mat="mkv_blast_steel")
        b.clevis_yoke((0.0, -0.54, 0.26), rot=(math.pi * 0.5, 0.0, 0.0), width=0.26, depth=0.18, pin_r=0.032, mat="mkv_blast_steel")
        b.pop_xform()

    # Wave 6I Tier-3 Military Heavy Detailing (strictly within [-0.74..0.61, -0.74..0.57, -0.02..4.27])
    a = t3.Tier3Adapter(b, palette=mkv._MKV_T3_PALETTE_MILITARY)
    t3.add_machined_anchor_flange(
        a, center=(0.0, 0.0, 0.0), outer_r=0.52, inner_r=0.38, height=0.095,
        bolt_count=12, gusset_count=6, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    for ang_deg in (0.0, 90.0):
        ar = math.radians(ang_deg)
        ca, sa = math.cos(ar), math.sin(ar)
        t3.add_recessed_hex_bolt_plate(
            a, center=(ca * 0.48, sa * 0.48, 1.88), width=0.34, height=0.28, thick=0.016, cols=2, rows=2,
            rot=(math.pi * 0.5, 0.0, ar + math.pi * 0.5), plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
        )
        t3.add_rivet_seam_strip(
            a, p0=(ca * 0.49, sa * 0.49, 0.56), p1=(ca * 0.49, sa * 0.49, 3.68),
            width=0.048, thick=0.010, pitch=0.16, up=(ca, sa, 0.0),
            strip_mat="gunmetal", groove_mat="dark", rivet_mat="chrome",
        )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(0.48, 0.0, 1.18), width=0.26, height=0.20, depth=0.042, cols=4, rows=2,
        rot=(0.0, 0.0, math.pi * 0.5), panel_mat="hull", frame_mat="gunmetal", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_red",
    )
    t3.add_cable_gland_junction_box(
        a, center=(0.0, 0.46, 0.88), width=0.26, height=0.22, depth=0.08, glands_bottom=3, glands_side=1,
        rot=(0.0, 0.0, math.pi), box_mat="frame", lid_mat="gunmetal", led_mat="emi_red",
    )


def build_corner_pillar_frontier_salvage(b: VariantBuilderW2) -> None:
    """Scrap-Banded Core Pillar: Stripped steel core wrapped in corrugated rust bands, coiled cables & cage lantern."""
    # Surgically strip middle/upper cladding & rubber shock pads to expose raw steel skeleton core!
    b.include_part(
        mk.build_mk_corner_bumper_4m,
        strip_boxes=[((-0.85, -0.85, 0.42), (0.85, 0.85, 3.55), {"mk_armor_hull", "mk_upholstery", "mk_signage_plate"})],
        dent_boxes=[((-0.65, -0.65, 0.15), (0.65, 0.65, 3.85), 0.022, 17)],
        mat_remap=REMAP_SALVAGE,
    )
    # Exposed raw structural H-core steel spine & vertical corroded conduit pipes inside stripped core!
    b.ibeam((0.0, 0.0, 0.16), (0.0, 0.0, 3.84), depth=0.56, flange_w=0.52, web_t=0.06, flange_t=0.06, mat="mk_steel_frame", bucket="mech")
    for cx, cy in ((-0.32, -0.32), (0.32, -0.32), (-0.32, 0.32), (0.32, 0.32)):
        b.tube((cx, cy, 0.18), (cx, cy, 3.82), 0.036, "mkv_corrugated_rust", segs=10, bucket="smooth")

    # 3 welded 3D corrugated rust reinforcement bands + bolted scrap-teal patch wrapping the exposed core!
    b.push_xform(Matrix.Rotation(math.radians(-45.0), 4, "Z"))
    b.corrugated_sheet((0.0, -0.44, 0.96), 0.72, 0.84, amp=0.026, ridges=7, mat="mkv_corrugated_rust", rot=(0.04, 0.08, 0.0), warp=0.018)
    b.corrugated_sheet((0.0, -0.46, 2.38), 0.76, 0.78, amp=0.024, ridges=7, mat="mkv_corrugated_rust", rot=(-0.03, -0.07, 0.0), warp=0.018, horizontal=True)
    b.chamfer_box((0.0, -0.42, 1.66), (0.66, 0.055, 0.56), cut=0.04, mat="mkv_scrap_teal", bucket="mech", rot=(0.0, 0.07, 0.0), axis="Y")
    b.bolt_row((-0.24, -0.455, 1.84), (0.24, -0.455, 1.80), 3, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.015, mat="mk_chrome")
    # Welded steel rebar gallows arm + hanging glowing amber cage lantern on primary showcase face!
    b.tube((0.0, -0.36, 3.04), (0.0, -0.84, 3.12), 0.022, "mk_steel_frame", segs=8, bucket="smooth")
    b.tube((0.0, -0.36, 2.74), (0.0, -0.76, 3.09), 0.016, "mkv_corrugated_rust", segs=8, bucket="smooth")
    b.cage_lantern((0.0, -0.82, 2.66), scale=1.14, cord_top=(0.0, -0.82, 3.10))
    # Coiled sagging Bezier power cable loops strapped around the column waist!
    b.bezier_hose((-0.44, -0.34, 3.22), (-0.64, -0.58, 2.20), (-0.52, -0.56, 1.24), (-0.36, -0.38, 0.42),
                  radius=0.024, segs=22, mat="mk_upholstery", clamp_mat="mkv_corrugated_rust", n_clamps=2)
    b.bezier_hose((0.42, -0.34, 2.86), (0.62, -0.54, 1.90), (0.50, -0.52, 1.02), (0.38, -0.34, 0.34),
                  radius=0.018, segs=20, mat="mkv_ind_pipe_orange", clamp_mat="mk_gunmetal", n_clamps=2)
    # Draped ochre dust tarp lashed across the top corner cap
    b.draped_tarp((-0.48, -0.44, 3.92), (0.48, -0.44, 3.88), (0.44, -0.76, 3.36), (-0.46, -0.78, 3.32),
                  sag=0.10, folds=4, mat="mkv_tarp_ochre", nx=10, ny=8)
    b.pop_xform()
    # Salvaged wood plank bumper braces on side flanks
    for rz in (0.62, 1.48):
        b.box((-0.46, 0.02, rz), (0.05, 0.62, 0.16), "mkv_wood_plank", bucket="mech", rot=(0.06, 0.0, 0.0))

    # Wave 6I Tier-3 Frontier Salvage Detailing (strictly within [-0.90..0.49, -0.87..0.49, -0.02..4.02])
    a = t3.Tier3Adapter(b, palette=mkv._MKV_T3_PALETTE_SALVAGE)
    t3.add_machined_anchor_flange(
        a, center=(0.0, 0.0, 0.0), outer_r=0.46, inner_r=0.34, height=0.085,
        bolt_count=8, gusset_count=4, mat="frame", gasket_mat="dark", bolt_mat="chrome",
    )
    t3.add_cable_gland_junction_box(
        a, center=(0.38, 0.0, 1.24), width=0.24, height=0.20, depth=0.08, glands_bottom=3, glands_side=1,
        rot=(0.0, 0.0, math.pi * 0.5), box_mat="frame", lid_mat="accent", led_mat="emi_amber",
    )
    t3.add_braided_hose_loom(
        a, p0=(0.38, -0.06, 1.32), p1=(0.44, -0.26, 2.02), p2=(0.24, -0.38, 2.74), p3=(-0.18, -0.36, 3.12),
        radius=0.014, strands=2, segs=18, ring_segs=10, n_clamps=3,
        hose_mat="rubber", braid_mat="frame", clamp_mat="gunmetal", accent_mat="copper",
    )
    t3.add_rotary_handwheel_valve(
        a, center=(-0.34, 0.28, 1.98), radius=0.095, spokes=5, stem_h=0.11,
        rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
    )
    t3.add_recessed_hex_bolt_plate(
        a, center=(0.0, 0.42, 2.24), width=0.34, height=0.26, thick=0.014, cols=2, rows=2,
        rot=(math.pi * 0.5, 0.0, math.pi), plate_mat="frame", bolt_mat="chrome", recess_mat="dark",
    )


def build_corner_pillar_industrial_heavy(b: VariantBuilderW2) -> None:
    """Pipe-Riser Hazard Pillar: Heavy pipe-riser & red-valve manifold column wrapped in yellow/black collision bumpers."""
    b.include_part(mk.build_mk_corner_bumper_4m, mat_remap=REMAP_INDUSTRIAL)
    # KITBASH: Vertical pressurized tri-pipe manifold riser bolted cleanly down the -X and -Y column flanks!
    b.include_part(
        mk.build_mk_pipe_bundle_4m,
        loc=(-0.56, 0.04, 2.00),
        rot_deg=(0.0, 90.0, -90.0),
        scale=(0.88, 0.72, 0.72),
        keep_box=((-1.92, -0.80, -0.80), (1.92, 0.80, 0.80)),
        mat_remap={"mk_armor_hull": "mkv_ind_cast", "mk_accent_paint": "mkv_ind_pipe_orange"},
    )
    b.include_part(
        mk.build_mk_pipe_bundle_4m,
        loc=(0.04, -0.56, 2.00),
        rot_deg=(0.0, 90.0, 0.0),
        scale=(0.88, 0.72, 0.72),
        keep_box=((-1.92, -0.80, -0.80), (1.92, 0.80, 0.80)),
        mat_remap={"mk_armor_hull": "mkv_ind_cast", "mk_accent_paint": "mkv_ind_pipe_orange"},
    )
    # Front -45° red-valve control chest + glowing gauges + wrap-around yellow/black collision bumpers!
    b.push_xform(Matrix.Rotation(math.radians(-45.0), 4, "Z"))
    b.chamfer_box((0.0, -0.54, 1.76), (0.56, 0.24, 0.86), cut=0.04, mat="mkv_ind_cast", bucket="mech")
    b.handwheel_valve((-0.14, -0.68, 1.94), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.14, mat="mk_accent_red")
    b.handwheel_valve((+0.14, -0.68, 1.56), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.12, mat="mk_accent_red")
    b.pressure_gauge((+0.14, -0.68, 2.04), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.056, glow_mat="mk_emissive_amber")
    b.atlas_quad((0.0, -0.665, 2.74), 0.48, 0.20, atlas="signage", region="danger_high_voltage", facing="-Y")
    # Heavy double-tier wrap-around yellow/black hazard collision bumpers guarding base & waist!
    for bz in (0.36, 1.12):
        b.hazard_bumper((-0.66, -0.78, bz), (0.66, -0.78, bz), radius=0.044, segments=7)
        b.hazard_bumper((-0.66, -0.78, bz), (-0.78, -0.10, bz), radius=0.040, segments=5)
        b.hazard_bumper((+0.66, -0.78, bz), (+0.78, -0.10, bz), radius=0.040, segments=5)
        for sx in (-0.54, 0.54):
            b.tube((sx, -0.44, bz), (sx, -0.78, bz), 0.032, "mk_gunmetal", segs=8, bucket="smooth")
    b.pop_xform()
    # Heavy welded crane lifting pad-eyes on top crown
    for sx in (-0.34, 0.34):
        b.lifting_padeye((sx, -0.34, 3.98), scale=1.05)

    # Wave 6I Tier-3 Industrial Heavy Detailing (strictly within [-1.06..0.52, -1.06..0.52, -0.02..4.20])
    a = t3.Tier3Adapter(b, palette=mkv._MKV_T3_PALETTE_INDUSTRIAL)
    t3.add_machined_anchor_flange(
        a, center=(0.0, 0.0, 0.0), outer_r=0.50, inner_r=0.36, height=0.09,
        bolt_count=12, gusset_count=6, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    t3.add_flanged_pipe_elbow_manifold(
        a, center=(-0.44, -0.44, 2.38), pipe_r=0.048, bend_r=0.10, angle_deg=90.0, bolt_count=6,
        rot=(0.0, 0.0, math.radians(-45.0)), pipe_mat="brass", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    t3.add_rotary_handwheel_valve(
        a, center=(0.04, -0.64, 3.12), radius=0.11, spokes=5, stem_h=0.11,
        rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
    )
    t3.add_cable_gland_junction_box(
        a, center=(0.42, 0.0, 1.56), width=0.26, height=0.22, depth=0.08, glands_bottom=4, glands_side=1,
        rot=(0.0, 0.0, math.pi * 0.5), box_mat="frame", lid_mat="hull", led_mat="emi_amber",
    )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(0.0, 0.44, 1.56), width=0.28, height=0.20, depth=0.042, cols=4, rows=2,
        rot=(0.0, 0.0, math.pi), panel_mat="hull", frame_mat="gunmetal", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_amber",
    )


# ===========================================================================
# PART 2: `mk_stair_flight_4m` (Stair Flight 4m / 3.6m rise) -> 4 VARIANTS
# ===========================================================================
def build_stair_core_luxury(b: VariantBuilderW2) -> None:
    """Floating Architectural Stair (Tier-3): Floating pearl-ceramic treads, opaque obsidian-and-gold
    mullioned balustrade, structural spine gussets, machined stanchion flanges, grated landing trenches,
    under-spine power looms & under-step LEDs (ZERO glass!)."""
    # Strip base industrial C-channels, sub-grade anchor shoes, grate treads, yellow nosings & steel railings
    b.include_part(
        mk.build_mk_stair_flight_4m,
        strip_boxes=[((-1.2, -0.5, -0.15), (1.2, 4.2, 5.2), None)],
        mat_remap={**REMAP_LUXURY, "mk_gunmetal": "mkv_dark_marble"},
    )
    W = 1.38
    run, rise, n_steps = 3.60, 3.60, 14
    dy, dz = run / n_steps, rise / n_steps

    # Ground-seated dark-marble & brushed-gold structural entry shoes (strictly Z >= 0.000, preserving X=±0.80, Y=-0.13)
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 0.68, 0.0, 0.045), (0.24, 0.26, 0.09), cut=0.02, mat="mkv_dark_marble", bucket="plate")
        b.chamfer_box((sx * 0.68, 0.0, 0.098), (0.18, 0.20, 0.022), cut=0.006, mat="mkv_brushed_gold", bucket="fine")

    # Sleek sculpted central pearl-ceramic cantilevered mono-spine + brushed-gold belly rib!
    b.beam((0.0, 0.04, 0.14), (0.0, run + 0.02, rise - 0.14), 0.34, 0.28, "mkv_white_ceramic", bucket="heavy")
    b.beam((0.0, 0.08, 0.03), (0.0, run + 0.02, rise - 0.28), 0.08, 0.05, "mkv_brushed_gold", bucket="fine")
    b.chamfer_box((0.0, 0.06, 0.04), (0.64, 0.38, 0.08), cut=0.04, mat="mkv_dark_marble", bucket="plate")

    # 14 floating chamfered pearl-ceramic treads w/ dark-marble anti-slip strip & warm under-step LEDs!
    for i in range(n_steps):
        ty = (i + 0.5) * dy
        tz = (i + 1) * dz
        b.chamfer_box((0.0, ty, tz - 0.032), (W, dy * 1.14, 0.064), cut=0.014, mat="mkv_white_ceramic", bucket="plate")
        b.box((0.0, ty - dy * 0.28, tz + 0.002), (W - 0.14, 0.055, 0.010), "mkv_dark_marble", bucket="fine")
        b.box((0.0, ty - dy * 0.42, tz + 0.002), (W - 0.14, 0.018, 0.010), "mkv_brushed_gold", bucket="fine")
        b.box((0.0, ty - dy * 0.36, tz - 0.072), (W - 0.16, 0.024, 0.016), "mk_emissive_warm", bucket="raw")

    # Twin recessed dark-anodized obsidian & champagne-gold mullioned balustrades (ZERO translucent glass!)
    rail_h = 1.06
    for sx in (-1.0, 1.0):
        rx = sx * (W * 0.5 + 0.03)
        panel_prof = [
            (0.0, 0.14), (run, rise + 0.14),
            (run, rise + rail_h - 0.08), (0.0, rail_h - 0.08),
        ]
        b.extrude_poly(panel_prof, 0.024, axis="X", center=(rx, 0.0, 0.0), mat="mkv_obsidian_glaze", bucket="mech")
        # Horizontal parallel brushed-gold safety louver rails & cyan accent reveal along sloped balustrade
        for frac in (0.34, 0.64):
            b.tube((rx + sx * 0.018, 0.0, rail_h * frac), (rx + sx * 0.018, run, rise + rail_h * frac), 0.012, "mkv_brushed_gold", segs=10, bucket="smooth")
        b.tube((rx + sx * 0.016, 0.04, rail_h - 0.09), (rx + sx * 0.016, run - 0.04, rise + rail_h - 0.09), 0.009, "mkv_emissive_teal", segs=8, bucket="raw")
        # Sleek brushed-gold top handrail + lower gold fascia trim rail
        b.tube((rx, -0.02, rail_h), (rx, run + 0.02, rise + rail_h), 0.028, "mkv_brushed_gold", segs=16, bucket="smooth")
        b.tube((rx, 0.0, 0.09), (rx, run, rise + 0.09), 0.020, "mkv_brushed_gold", segs=14, bucket="smooth")
        # Brushed-gold machined spider clamp standoffs along the treads
        for pi in range(5):
            t = pi / 4.0
            py, pz = t * run, t * rise
            b.cylinder((rx - sx * 0.02, py, pz + 0.18), 0.034, 0.065, "mkv_brushed_gold", segs=14, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
            b.tube((rx, py, pz + 0.10), (rx, py, pz + rail_h), 0.014, "mkv_brushed_gold", segs=10, bucket="smooth")
        for py, pz in ((0.0, 0.0), (run, rise)):
            b.sphere((rx, py, pz + rail_h), 0.032, "mkv_brushed_gold", u_segs=14, v_segs=10)

    # Wave 4B Tier-3 AAA Hard-Surface Sub-Assemblies (Hero >= 35k tris, strictly within [-0.80..0.80, -0.13..3.71, 0.00..4.69])
    a = t3.Tier3Adapter(b, palette=mkv._MKV_T3_PALETTE_LUXURY)
    # 1. 10 machined stanchion anchor flanges (5 stations x 2 flanks) clamping balustrade posts to treads
    for sx in (-1.0, 1.0):
        rx = sx * (W * 0.5 - 0.02)
        for pi in range(5):
            t = pi / 4.0
            py, pz = max(0.06, t * run), max(0.02, t * rise + 0.04)
            t3.add_machined_anchor_flange(
                a, center=(rx, py, pz), outer_r=0.075, inner_r=0.032, height=0.042,
                bolt_count=6, gusset_count=3, mat="brass", gasket_mat="dark", bolt_mat="chrome",
            )
    # 2. 6 structural gusset bracket ribs stiffening cantilevered treads from central mono-spine
    for sx in (-1.0, 1.0):
        for t in (0.22, 0.52, 0.82):
            py, pz = t * run, t * rise
            t3.add_gusset_bracket_rib(
                a, center=(sx * 0.18, py, max(0.18, pz - 0.18)), length=0.38, height=0.26, thick=0.026,
                flange_w=0.072, lightening_holes=2, rot=(0.0, 0.0, 0.0 if sx > 0 else math.pi),
                mat="ceramic", flange_mat="brass", bolt_mat="chrome",
            )
    # 3. Twin full-length diagonal aerospace rivet splice strips along the central mono-spine flanks
    for sx in (-1.0, 1.0):
        t3.add_rivet_seam_strip(
            a, p0=(sx * 0.18, 0.16, 0.20), p1=(sx * 0.18, run - 0.12, rise - 0.24),
            width=0.052, thick=0.010, pitch=0.14, up=(sx, 0.0, 0.0),
            strip_mat="brass", groove_mat="dark", rivet_mat="chrome",
        )
    # 4. Under-spine twin braided LED power conduit looms + NEMA junction boxes + heatsink LED drivers
    for sx in (-1.0, 1.0):
        t3.add_braided_hose_loom(
            a,
            p0=(sx * 0.12, 0.35, 0.24), p1=(sx * 0.14, 1.35, 1.12),
            p2=(sx * 0.14, 2.35, 2.12), p3=(sx * 0.12, 3.35, 3.16),
            radius=0.016, strands=2, segs=20, ring_segs=10, n_clamps=3,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        )
        t3.add_cooling_fin_heatsink_block(
            a, center=(sx * 0.20, 1.85, 1.66), width=0.46, depth=0.09, height=0.18, fin_count=12,
            rot=(math.radians(45.0), 0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5),
            fin_mat="gunmetal", base_mat="dark", pipe_mat="brass", clamp_mat="chrome",
        )
    t3.add_cable_gland_junction_box(
        a, center=(0.0, 0.92, 0.68), width=0.26, height=0.22, depth=0.09, glands_bottom=3, glands_side=1,
        rot=(math.radians(-45.0), 0.0, 0.0), box_mat="frame", lid_mat="gunmetal", led_mat="emi_cyan",
    )
    t3.add_cable_gland_junction_box(
        a, center=(0.0, 2.72, 2.48), width=0.26, height=0.22, depth=0.09, glands_bottom=3, glands_side=1,
        rot=(math.radians(-45.0), 0.0, 0.0), box_mat="frame", lid_mat="gunmetal", led_mat="emi_cyan",
    )
    # 5. Flush entry/landing grated utility trench frames + hex-bolt anchor plates + directory MFD & keypad
    t3.add_grated_trench_frame(
        a, center=(0.0, 0.14, 0.056), length=1.18, width=0.22, depth=0.045, bar_pitch=0.055,
        frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
    )
    t3.add_grated_trench_frame(
        a, center=(0.0, run - 0.14, rise - 0.02), length=1.18, width=0.22, depth=0.045, bar_pitch=0.055,
        frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
    )
    for sx in (-1.0, 1.0):
        t3.add_recessed_hex_bolt_plate(
            a, center=(sx * 0.42, 0.10, 0.06), width=0.26, height=0.18, thick=0.014, cols=2, rows=2,
            plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
        )
    t3.add_recessed_mfd_bezel_screen(
        a, center=(0.72, 3.42, rise + 0.62), width=0.34, height=0.24, depth=0.052,
        tile="flight_departures", hood_depth=0.032, rot=(0.0, 0.0, math.pi * 0.5),
        bezel_mat="brass", recess_mat="dark", key_mat="ceramic", led_mat="emi_cyan",
    )
    t3.add_keypad_access_terminal(
        a, center=(-0.72, 0.28, 0.64), width=0.15, height=0.22, depth=0.040,
        rot=(0.0, 0.0, -math.pi * 0.5), housing_mat="gunmetal", recess_mat="dark",
        key_mat="ceramic", scan_mat="emi_cyan", status_mat="emi_warm",
    )


def build_stair_military_heavy(b: VariantBuilderW2) -> None:
    """Armored Tactical Stairwell: Heavy armored blast-shield cheek walls, ERA flank panels & red tactical tread markers."""
    b.include_part(mk.build_mk_stair_flight_4m, mat_remap=REMAP_MILITARY)
    W = 1.32
    run, rise, n_steps = 3.60, 3.60, 14
    dy, dz = run / n_steps, rise / n_steps

    # Heavy sloped olive-drab armored blast-shield cheek walls enclosing both sides of the stairwell!
    wall_prof = [
        (-0.08, 0.0), (run + 0.08, rise - 0.16), (run + 0.08, rise + 1.12),
        (run - 0.04, rise + 1.16), (-0.08, 1.12),
    ]
    for sx in (-1.0, 1.0):
        wx = sx * (W * 0.5 + 0.10)
        b.extrude_poly(wall_prof, 0.14, axis="X", center=(wx, 0.0, 0.0), mat="mkv_olive_armor", bucket="heavy")
        # Heavy sloped blast-steel top coping armor bar along cheek wall crest
        b.beam((wx, -0.06, 1.14), (wx, run + 0.06, rise + 1.14), 0.18, 0.09, "mkv_blast_steel", bucket="plate")
        # 3 angled ERA reactive armor panels bolted along each outer cheek flank (parallel to 45-deg stringer slope)!
        for ti in (0.18, 0.50, 0.82):
            py = ti * run
            pz = ti * rise + 0.54
            b.reactive_armor_brick(
                (wx + sx * 0.12, py, pz), (0.86, 0.16, 0.56), tilt_x_deg=0.0,
                mat="mkv_olive_armor", frame_mat="mkv_blast_steel",
                rot=(0.0, math.radians(45.0 * sx), math.radians(-90.0 if sx > 0 else 90.0)),
            )
        # Armored entry & landing guard bollards with red tactical strobes!
        b.chamfer_box((wx, -0.10, 0.58), (0.24, 0.24, 1.16), cut=0.04, mat="mkv_blast_steel", bucket="heavy")
        b.tactical_strobe((wx, -0.10, 1.16), scale=0.82)
        b.chamfer_box((wx, run + 0.08, rise + 0.58), (0.24, 0.24, 1.16), cut=0.04, mat="mkv_blast_steel", bucket="heavy")

    # Crisp red tactical tread-edge markers glowing across every single step nosing!
    for i in range(n_steps):
        ty = (i + 0.5) * dy
        tz = (i + 1) * dz
        b.box((0.0, ty - dy * 0.50, tz - 0.008), (W - 0.20, 0.022, 0.022), "mkv_emissive_strobe", bucket="raw")

    # Wave 6I Tier-3 Military Heavy Detailing (strictly within [-0.97..0.97, -0.22..3.80, -0.02..4.76])
    a = t3.Tier3Adapter(b, palette=mkv._MKV_T3_PALETTE_MILITARY)
    for sx in (-1.0, 1.0):
        t3.add_rivet_seam_strip(
            a, p0=(sx * 0.84, 0.14, 0.94), p1=(sx * 0.84, run - 0.14, rise + 0.94),
            width=0.048, thick=0.010, pitch=0.18, up=(sx, 0.0, 0.0),
            strip_mat="gunmetal", groove_mat="dark", rivet_mat="chrome",
        )
        t3.add_recessed_hex_bolt_plate(
            a, center=(sx * 0.76, 0.06, 0.04), width=0.24, height=0.20, thick=0.014, cols=2, rows=2,
            plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
        )
    t3.add_keypad_access_terminal(
        a, center=(0.76, -0.20, 0.72), width=0.16, height=0.22, depth=0.038,
        housing_mat="gunmetal", recess_mat="dark", key_mat="chrome", scan_mat="emi_red", status_mat="emi_amber",
    )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(-0.76, -0.20, 0.72), width=0.22, height=0.18, depth=0.038, cols=3, rows=2,
        panel_mat="hull", frame_mat="gunmetal", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_red",
    )
    t3.add_cable_gland_junction_box(
        a, center=(0.0, 1.80, 1.48), width=0.28, height=0.22, depth=0.08, glands_bottom=4, glands_side=1,
        rot=(math.radians(-45.0), 0.0, 0.0), box_mat="frame", lid_mat="gunmetal", led_mat="emi_red",
    )


def build_stair_frontier_salvage(b: VariantBuilderW2) -> None:
    """Jury-Rigged Salvage Stair: Rusted grate & plank treads, welded rebar rails, draped scrap tarp skirt & work lantern."""
    # Strip right mid-rail & alternating yellow nosings, dent rails slightly
    b.include_part(
        mk.build_mk_stair_flight_4m,
        strip_boxes=[((0.55, 0.4, 0.5), (0.90, 3.2, 4.1), {"mk_gunmetal", "mk_armor_hull"})],
        dent_boxes=[((-0.90, 0.0, 0.4), (0.90, 3.7, 4.7), 0.020, 31)],
        mat_remap=REMAP_SALVAGE,
    )
    W = 1.32
    run, rise, n_steps = 3.60, 3.60, 14
    dy, dz = run / n_steps, rise / n_steps

    # Alternating salvaged weathered wood plank repair treads bolted onto rusted grate steps!
    for i in (1, 3, 5, 8, 10, 12):
        ty = (i + 0.5) * dy
        tz = (i + 1) * dz
        b.box((0.02 * (1 if i % 2 else -1), ty, tz + 0.012), (W - 0.06, dy * 1.02, 0.036), "mkv_wood_plank", bucket="mech",
              rot=(0.0, 0.0, 0.03 * (1 if i % 2 else -1)))

    # Welded jury-rigged rebar & scrap-pipe replacement railing on +X flank!
    rx = W * 0.5 + 0.05
    b.tube((rx, -0.02, 1.02), (rx, run + 0.02, rise + 1.06), 0.022, "mkv_corrugated_rust", segs=8, bucket="smooth")
    b.tube((rx, 0.10, 0.48), (rx, run - 0.10, rise + 0.58), 0.015, "mk_steel_frame", segs=8, bucket="smooth")
    for pi in range(5):
        t = pi / 4.0
        py, pz = t * run, t * rise
        b.tube((rx, py, pz + 0.02), (rx, py, pz + 1.06), 0.018, "mkv_corrugated_rust", segs=8, bucket="smooth")

    # Bolted 3D corrugated rust side-skirt patches flush along both lower 45-deg stringers!
    for sx, mat_s in ((-1.0, "mkv_corrugated_rust"), (1.0, "mkv_scrap_teal")):
        b.corrugated_sheet(
            (sx * (W * 0.5 + 0.08), run * 0.45, rise * 0.45 + 0.34), 1.65, 0.54,
            amp=0.022, ridges=10, mat=mat_s,
            rot=(0.0, math.radians(45.0 * sx), math.radians(-90.0 if sx > 0 else 90.0)), warp=0.014,
        )

    # Sculpted draped weathered ochre canvas tarp side-skirt lashed down the outer -X railing!
    b.draped_tarp(
        (-W * 0.5 - 0.08, 0.18, 1.18), (-W * 0.5 - 0.08, 2.85, 3.85),
        (-W * 0.5 - 0.18, 2.80, 3.05), (-W * 0.5 - 0.18, 0.14, 0.38),
        sag=0.08, folds=5, mat="mkv_tarp_ochre", nx=12, ny=8,
    )
    # Hanging Bezier power wire + welded rebar work lamp post w/ glowing amber cage lantern!
    b.bezier_hose(
        (rx + 0.04, 0.15, 0.96), (rx + 0.24, 1.25, 1.65), (rx + 0.26, 2.35, 2.75), (rx + 0.04, 3.45, 4.42),
        radius=0.016, segs=22, mat="mk_upholstery", clamp_mat="mkv_corrugated_rust", n_clamps=2,
    )
    b.tube((rx, 1.80, 1.85), (rx, 1.80, 3.42), 0.022, "mk_steel_frame", segs=8, bucket="smooth")
    b.tube((rx, 1.80, 3.42), (rx - 0.36, 1.80, 3.48), 0.018, "mk_steel_frame", segs=8, bucket="smooth")
    b.cage_lantern((rx - 0.34, 1.80, 3.06), scale=1.06, cord_top=(rx - 0.34, 1.80, 3.46))

    # Wave 6I Tier-3 Frontier Salvage Detailing (strictly within [-0.87..0.92, -0.11..3.75, -0.02..4.69])
    a = t3.Tier3Adapter(b, palette=mkv._MKV_T3_PALETTE_SALVAGE)
    for sx in (-1.0, 1.0):
        t3.add_machined_anchor_flange(
            a, center=(sx * 0.68, 0.04, 0.02), outer_r=0.095, inner_r=0.045, height=0.045,
            bolt_count=6, gusset_count=3, mat="frame", gasket_mat="dark", bolt_mat="chrome",
        )
    t3.add_cable_gland_junction_box(
        a, center=(0.0, 1.72, 1.48), width=0.26, height=0.22, depth=0.08, glands_bottom=3, glands_side=1,
        rot=(math.radians(-45.0), 0.0, 0.0), box_mat="frame", lid_mat="accent", led_mat="emi_amber",
    )
    t3.add_braided_hose_loom(
        a, p0=(-0.56, 0.36, 0.24), p1=(-0.62, 1.38, 1.18), p2=(-0.60, 2.42, 2.22), p3=(-0.56, 3.36, 3.24),
        radius=0.015, strands=2, segs=20, ring_segs=10, n_clamps=3,
        hose_mat="rubber", braid_mat="frame", clamp_mat="gunmetal", accent_mat="copper",
    )
    t3.add_recessed_hex_bolt_plate(
        a, center=(0.66, 0.64, 0.84), width=0.30, height=0.22, thick=0.014, cols=2, rows=2,
        rot=(0.0, math.pi * 0.5, 0.0), plate_mat="frame", bolt_mat="chrome", recess_mat="dark",
    )


def build_stair_industrial_heavy(b: VariantBuilderW2) -> None:
    """Caged Pipe-Bundle Stair: Under-stringer pressurized pipe bundle, safety-yellow nosing, protective side cage & hazard bars."""
    b.include_part(mk.build_mk_stair_flight_4m, mat_remap=REMAP_INDUSTRIAL)
    W = 1.32
    run, rise = 3.60, 3.60

    # KITBASH: Pressurized `mk_pipe_bundle_4m` climbing 45-deg parallel directly beneath the stair stringers!
    b.include_part(
        mk.build_mk_pipe_bundle_4m,
        loc=(0.0, run * 0.50, rise * 0.50 - 0.46),
        rot_deg=(0.0, -45.0, 90.0),
        scale=(0.86, 0.64, 0.64),
        keep_box=((-1.90, -0.80, -0.80), (1.90, 0.80, 0.80)),
        mat_remap={"mk_armor_hull": "mkv_ind_cast", "mk_accent_paint": "mkv_ind_pipe_orange"},
    )
    # Welded steel mesh side safety-cage enclosure + angled yellow/black hazard bumper rails along both sides!
    for sx in (-1.0, 1.0):
        rx = sx * (W * 0.5 + 0.08)
        b.hazard_bumper((rx, -0.04, 1.12), (rx, run + 0.04, rise + 1.12), radius=0.036, segments=9)
        for ti in range(11):
            t = ti / 10.0
            py, pz = t * run, t * rise
            b.tube((rx, py, pz + 0.06), (rx, py, pz + 1.12), 0.014, "mkv_ind_cast", segs=8, bucket="smooth")
        for hz in (0.34, 0.72):
            b.tube((rx, 0.0, hz), (rx, run, rise + hz), 0.014, "mk_steel_frame", segs=8, bucket="smooth")
        # Heavy forged crane lifting pad-eyes at upper landing stringer heads
        b.lifting_padeye((sx * (W * 0.5), run - 0.14, rise + 0.04), scale=0.88)

    # Overhead industrial protective safety cage arch hoops over mid-flight + pressure gauge on entry post!
    for t in (0.28, 0.54, 0.80):
        py, pz = t * run, t * rise
        pts = [
            Vector((-(W * 0.5 + 0.08), py, pz + 1.12)),
            Vector((-(W * 0.5 + 0.06), py, pz + 1.72)),
            Vector((0.0, py, pz + 1.94)),
            Vector((+(W * 0.5 + 0.06), py, pz + 1.72)),
            Vector((+(W * 0.5 + 0.08), py, pz + 1.12)),
        ]
        b.sweep_polyline(pts, radius=0.020, ring_segs=8, mat="mk_hazard_yellow", bucket="smooth")
    b.pressure_gauge((-W * 0.5 - 0.12, 0.35, 0.88), rot=(0.0, -math.pi * 0.5, 0.0), radius=0.062, glow_mat="mk_emissive_amber")

    # Wave 6I Tier-3 Industrial Heavy Detailing (strictly within [-0.80..0.80, -0.11..3.75, -0.06..4.84])
    a = t3.Tier3Adapter(b, palette=mkv._MKV_T3_PALETTE_INDUSTRIAL)
    for sx in (-1.0, 1.0):
        t3.add_machined_anchor_flange(
            a, center=(sx * 0.68, 0.04, 0.02), outer_r=0.095, inner_r=0.045, height=0.045,
            bolt_count=6, gusset_count=3, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
    t3.add_rotary_handwheel_valve(
        a, center=(0.0, 1.48, 1.02), radius=0.11, spokes=5, stem_h=0.11,
        rot=(math.radians(-45.0), 0.0, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
    )
    t3.add_flanged_pipe_elbow_manifold(
        a, center=(0.66, 0.42, 0.88), pipe_r=0.044, bend_r=0.10, angle_deg=90.0, bolt_count=6,
        rot=(0.0, 0.0, math.pi * 0.5), pipe_mat="brass", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    t3.add_cable_gland_junction_box(
        a, center=(0.0, 2.48, 2.02), width=0.26, height=0.22, depth=0.08, glands_bottom=4, glands_side=1,
        rot=(math.radians(-45.0), 0.0, 0.0), box_mat="frame", lid_mat="hull", led_mat="emi_amber",
    )
    t3.add_grated_trench_frame(
        a, center=(0.0, 0.14, 0.04), length=1.14, width=0.22, depth=0.042, bar_pitch=0.055,
        frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
    )


# ===========================================================================
# PART 3: `mk_catwalk_grate_4m` (Mezzanine Catwalk / Grate Deck, 4m) -> 4 VARIANTS
# ===========================================================================
def build_catwalk_core_luxury(b: VariantBuilderW2) -> None:
    """Mezzanine Sky-Bridge (Tier-3): Sculpted pearl-ceramic soffit, mullioned obsidian balustrade,
    grated deck trench, cantilevered underside gussets, machined anchor flanges & conduit looms (ZERO glass!)."""
    # Keep basic side structural core only; strip industrial grating, yellow kickplates, knee braces & exposed conduits
    b.include_part(
        mk.build_mk_catwalk_grate_4m,
        strip_boxes=[((-2.2, -0.9, -0.95), (2.2, 0.9, 0.25), {"mk_grate", "mk_hazard_yellow", "mk_accent_blue", "mk_accent_paint", "mk_armor_hull"})],
        mat_remap={**REMAP_LUXURY, "mk_gunmetal": "mkv_dark_marble"},
    )
    L, W = 4.00, 1.38
    # Sculpted curved pearl-ceramic aerodynamic underside soffit hull!
    soffit_yz = [
        (-W * 0.52, 0.0), (-W * 0.56, -0.10), (-W * 0.42, -0.28),
        (0.0, -0.34), (W * 0.44, -0.28), (W * 0.52, -0.08), (W * 0.52, 0.0),
    ]
    b.extrude_poly(soffit_yz, L, axis="X", center=(0.0, 0.0, 0.0), mat="mkv_white_ceramic", bucket="plate")
    # Polished dark-marble mezzanine walkway deck w/ brushed-gold inlay ribs & recessed obsidian edge trim (ZERO glass!)
    b.chamfer_box((0.0, 0.06, -0.015), (L - 0.02, W - 0.30, 0.045), cut=0.01, mat="mkv_dark_marble", bucket="plate")
    b.box((0.0, -W * 0.38, -0.008), (L - 0.08, 0.24, 0.026), "mkv_obsidian_glaze", bucket="mech")
    for gx in (-1.33, 0.0, 1.33):
        b.box((gx, 0.0, 0.010), (0.042, W - 0.06, 0.012), "mkv_brushed_gold", bucket="fine")
    # Champagne-gold curved front edge fascia trim + recessed teal & warm indirect architectural coves!
    b.chamfer_box((0.0, -W * 0.54, -0.06), (L, 0.065, 0.085), cut=0.015, mat="mkv_brushed_gold", bucket="fine", axis="X")
    b.box((0.0, -W * 0.49, -0.16), (L - 0.10, 0.028, 0.026), "mkv_emissive_teal", bucket="raw")
    b.box((0.0, 0.0, -0.348), (L - 0.20, 0.060, 0.018), "mk_emissive_warm", bucket="raw")

    # Recessed dark-anodized obsidian mezzanine balustrade w/ champagne-gold mullions & louver rails (ZERO glass!)
    rh = 1.08
    for bx in (-1.28, 0.0, 1.28):
        b.chamfer_box((bx, -W * 0.50, rh * 0.5 + 0.03), (1.20, 0.036, rh - 0.12), cut=0.008, mat="mkv_dark_marble", bucket="mech")
        b.box((bx, -W * 0.50, rh * 0.5 + 0.03), (1.12, 0.022, rh - 0.20), "mkv_obsidian_glaze", bucket="mech")
        for lz in (0.34, 0.62, 0.90):
            b.box((bx, -W * 0.522, lz), (1.14, 0.016, 0.020), "mkv_brushed_gold", bucket="fine")
    b.tube((-L * 0.5, -W * 0.50, rh), (L * 0.5, -W * 0.50, rh), 0.030, "mkv_brushed_gold", segs=16, bucket="smooth")
    for px in (-1.92, -0.64, 0.64, 1.92):
        b.chamfer_box((px, -W * 0.50, 0.08), (0.09, 0.09, 0.16), cut=0.015, mat="mkv_brushed_gold", bucket="fine")
        b.tube((px, -W * 0.50, 0.14), (px, -W * 0.50, rh), 0.015, "mkv_brushed_gold", segs=10, bucket="smooth")

    # Wave 4B Tier-3 AAA Hard-Surface Sub-Assemblies (strictly within [-2.00..2.00, -0.78..0.73, -0.82..1.11])
    a = t3.Tier3Adapter(b, palette=mkv._MKV_T3_PALETTE_LUXURY)
    # 1. 4 machined balustrade stanchion deck anchor flanges
    for px in (-1.90, -0.64, 0.64, 1.90):
        t3.add_machined_anchor_flange(
            a, center=(px, -W * 0.48, 0.01), outer_r=0.085, inner_r=0.040, height=0.044,
            bolt_count=6, gusset_count=3, mat="brass", gasket_mat="dark", bolt_mat="chrome",
        )
    # 2. Twin flush open-bar architectural drainage trenches along deck edge
    for tx in (-0.98, 0.98):
        t3.add_grated_trench_frame(
            a, center=(tx, -0.44, -0.008), length=1.72, width=0.22, depth=0.042, bar_pitch=0.055,
            frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
        )
    # 3. 3 structural cantilevered underside gusset bracket ribs beneath ceramic soffit
    for gx in (-1.45, 0.0, 1.45):
        t3.add_gusset_bracket_rib(
            a, center=(gx, 0.46, -0.74), length=0.58, height=0.46, thick=0.036, flange_w=0.095,
            lightening_holes=2, rot=(0.0, 0.0, -math.pi * 0.5),
            mat="ceramic", flange_mat="brass", bolt_mat="chrome",
        )
    # 4. Twin aerospace rivet splice strips along front/rear soffit fascia + underside acoustic louvers
    for sy in (-1.0, 1.0):
        t3.add_rivet_seam_strip(
            a, p0=(-1.92, sy * 0.62, -0.14), p1=(1.92, sy * 0.62, -0.14),
            width=0.048, thick=0.009, pitch=0.14, up=(0.0, sy, 0.0),
            strip_mat="brass", groove_mat="dark", rivet_mat="chrome",
        )
    for lx in (-0.96, 0.96):
        t3.add_angled_louver_vent_grille(
            a, center=(lx, 0.0, -0.34), width=0.88, height=0.28, depth=0.05,
            blade_count=6, angle_deg=24.0, rot=(-math.pi * 0.5, 0.0, 0.0),
            frame_mat="gunmetal", blade_mat="brass", plenum_mat="dark",
        )
    # 5. Underside braided utility conduit loom + NEMA cable gland junction box + hex-bolt end splice plates
    t3.add_braided_hose_loom(
        a,
        p0=(-1.72, 0.18, -0.38), p1=(-0.62, 0.12, -0.52),
        p2=(0.62, 0.12, -0.52), p3=(1.72, 0.18, -0.38),
        radius=0.018, strands=2, segs=20, ring_segs=10, n_clamps=3,
        hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
    )
    t3.add_cable_gland_junction_box(
        a, center=(0.0, 0.52, -0.52), width=0.28, height=0.20, depth=0.085, glands_bottom=3, glands_side=1,
        rot=(0.0, 0.0, math.pi), box_mat="frame", lid_mat="gunmetal", led_mat="emi_cyan",
    )
    for sx in (-1.94, 1.94):
        t3.add_recessed_hex_bolt_plate(
            a, center=(sx, 0.0, -0.18), width=0.46, height=0.20, thick=0.014, cols=3, rows=2,
            rot=(0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5, 0.0),
            plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
        )


def build_catwalk_military_heavy(b: VariantBuilderW2) -> None:
    """Armored Firing Catwalk: Chest-high ERA blast-shield crenellations, gun-port slots, heavy armor deck & strobe."""
    b.include_part(mk.build_mk_catwalk_grate_4m, mat_remap=REMAP_MILITARY)
    L, W = 4.00, 1.32
    # Heavy bolted blast-steel armored floor plates seated solidly over the walkway grating
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx, 0.0, 0.008), (1.94, W - 0.12, 0.032), cut=0.02, mat="mkv_blast_steel", bucket="plate")
    # Chest-high fortified ERA blast-shield parapet wall along front (-Y) with 3 armored gun-port firing slots!
    b.chamfer_box((0.0, -W * 0.52, 0.34), (L, 0.18, 0.68), cut=0.035, mat="mkv_olive_armor", bucket="heavy", axis="X")
    # 4 crenellated upper armor bastions leaving 3 recessed tactical firing embrasures between them!
    for bx in (-1.62, -0.54, 0.54, 1.62):
        b.chamfer_box((bx, -W * 0.52, 0.90), (0.76, 0.20, 0.50), cut=0.04, mat="mkv_olive_armor", bucket="heavy")
        b.reactive_armor_brick((bx, -W * 0.64, 0.56), (0.70, 0.18, 0.78), tilt_x_deg=16.0,
                               mat="mkv_olive_armor", frame_mat="mkv_blast_steel")
    # Armored gun-port sill frames & protective firing-slit bars inside the 3 crenellated embrasures
    for gx in (-1.08, 0.0, 1.08):
        b.chamfer_box((gx, -W * 0.52, 0.69), (0.38, 0.22, 0.06), cut=0.015, mat="mkv_blast_steel", bucket="mech")
        b.chamfer_box((gx, -W * 0.52, 1.12), (0.44, 0.22, 0.07), cut=0.015, mat="mkv_blast_steel", bucket="mech")
        b.tube((gx, -W * 0.58, 0.72), (gx, -W * 0.58, 1.09), 0.016, "mkv_blast_steel", segs=8, bucket="smooth")
    # Continuous heavy sloped blast-steel underside armor chin + corner tactical strobe + clevis lugs!
    b.chamfer_box((0.0, -W * 0.56, -0.14), (L, 0.16, 0.24), cut=0.03, mat="mkv_blast_steel", bucket="heavy", axis="X")
    b.tactical_strobe((1.78, -W * 0.56, 1.16), scale=0.88)
    for lx in (-1.60, 1.60):
        b.clevis_yoke((lx, -W * 0.62, -0.14), rot=(math.pi * 0.5, 0.0, 0.0), width=0.22, depth=0.16, pin_r=0.028, mat="mkv_blast_steel")

    # Wave 6I Tier-3 Military Heavy Detailing (strictly within [-2.00..2.00, -1.03..0.73, -0.82..1.37])
    a = t3.Tier3Adapter(b, palette=mkv._MKV_T3_PALETTE_MILITARY)
    for gx in (-1.45, 0.0, 1.45):
        t3.add_gusset_bracket_rib(
            a, center=(gx, 0.44, -0.70), length=0.56, height=0.44, thick=0.038, flange_w=0.095,
            lightening_holes=2, rot=(0.0, 0.0, -math.pi * 0.5),
            mat="gunmetal", flange_mat="hull", bolt_mat="chrome",
        )
    for tx in (-1.04, 1.04):
        t3.add_tie_down_d_ring_recess(
            a, center=(tx, 0.12, 0.026), size=0.22, depth=0.034, ring_r=0.058,
            pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
        )
    t3.add_rivet_seam_strip(
        a, p0=(-1.92, -0.76, -0.14), p1=(1.92, -0.76, -0.14),
        width=0.048, thick=0.010, pitch=0.16, up=(0.0, -1.0, 0.0),
        strip_mat="gunmetal", groove_mat="dark", rivet_mat="chrome",
    )
    t3.add_cable_gland_junction_box(
        a, center=(0.0, 0.48, -0.48), width=0.28, height=0.22, depth=0.08, glands_bottom=4, glands_side=1,
        rot=(0.0, 0.0, math.pi), box_mat="frame", lid_mat="gunmetal", led_mat="emi_red",
    )


def build_catwalk_frontier_salvage(b: VariantBuilderW2) -> None:
    """Bazaar Plank Catwalk: Patched plank-and-grate deck, corrugated side patches, hanging festoon wires & cage lanterns."""
    # Surgically strip left grate panel to bridge with salvaged timber planks, dent side kickplates!
    b.include_part(
        mk.build_mk_catwalk_grate_4m,
        strip_boxes=[((-1.98, -0.62, -0.08), (-0.02, 0.62, 0.05), {"mk_grate"})],
        dent_boxes=[((-2.0, -0.78, -0.25), (2.0, 0.78, 0.20), 0.020, 43)],
        mat_remap=REMAP_SALVAGE,
    )
    L, W = 4.00, 1.32
    # Salvaged weathered timber planks laid asymmetrically across the stripped left bay!
    for pi in range(5):
        py = -0.46 + pi * 0.23
        b.box((-0.98 + (0.04 if pi % 2 else -0.03), py, 0.004), (1.96, 0.19, 0.042), "mkv_wood_plank", bucket="mech",
              rot=(0.0, 0.0, 0.02 * (1 if pi % 2 else -1)))
    # Welded scrap-pipe balustrade along front (-Y) w/ corrugated rust & faded-teal side patches!
    rh = 1.04
    b.tube((-L * 0.5, -W * 0.52, rh), (L * 0.5, -W * 0.52, rh), 0.024, "mkv_corrugated_rust", segs=10, bucket="smooth")
    b.tube((-L * 0.5, -W * 0.52, 0.52), (L * 0.5, -W * 0.52, 0.52), 0.016, "mk_steel_frame", segs=8, bucket="smooth")
    for px in (-1.94, -0.65, 0.65, 1.94):
        b.tube((px, -W * 0.52, 0.0), (px, -W * 0.52, rh), 0.022, "mk_steel_frame", segs=8, bucket="smooth")
    b.corrugated_sheet((-1.26, -W * 0.56, 0.44), 1.32, 0.72, amp=0.024, ridges=9, mat="mkv_corrugated_rust", rot=(0.03, 0.04, 0.0), warp=0.018)
    b.corrugated_sheet((1.18, -W * 0.56, 0.36), 1.24, 0.58, amp=0.022, ridges=8, mat="mkv_scrap_teal", rot=(-0.03, -0.05, 0.0), warp=0.016, horizontal=True)
    # Draped weathered bazaar cloth hanging over center rail!
    b.draped_tarp((-0.56, -W * 0.54, rh + 0.02), (0.56, -W * 0.54, rh + 0.02),
                  (0.52, -W * 0.66, 0.24), (-0.52, -W * 0.66, 0.22), sag=0.06, folds=5, mat="mkv_tarp_ochre", nx=10, ny=8)
    # Hanging Bezier festoon power cables + 2 warm glowing amber cage lanterns dangling underneath!
    b.bezier_hose((-1.88, -W * 0.56, -0.12), (-0.65, -W * 0.72, -0.62), (0.65, -W * 0.70, -0.58), (1.88, -W * 0.56, -0.12),
                  radius=0.016, segs=24, mat="mk_upholstery", clamp_mat="mkv_corrugated_rust", n_clamps=2)
    b.cage_lantern((-1.15, -W * 0.66, -0.48), scale=1.02, cord_top=(-1.15, -W * 0.66, -0.08))
    b.cage_lantern((+1.15, -W * 0.66, -0.48), scale=1.02, cord_top=(+1.15, -W * 0.66, -0.08))

    # Wave 6I Tier-3 Frontier Salvage Detailing (strictly within [-2.00..2.00, -1.02..0.74, -0.82..1.07])
    a = t3.Tier3Adapter(b, palette=mkv._MKV_T3_PALETTE_SALVAGE)
    for px in (-1.92, -0.65, 0.65, 1.92):
        t3.add_machined_anchor_flange(
            a, center=(px, -W * 0.50, 0.01), outer_r=0.08, inner_r=0.036, height=0.04,
            bolt_count=6, gusset_count=3, mat="frame", gasket_mat="dark", bolt_mat="chrome",
        )
    t3.add_braided_hose_loom(
        a, p0=(-1.76, 0.22, -0.26), p1=(-0.62, 0.14, -0.52), p2=(0.62, 0.14, -0.50), p3=(1.76, 0.22, -0.26),
        radius=0.016, strands=3, segs=20, ring_segs=10, n_clamps=3,
        hose_mat="rubber", braid_mat="frame", clamp_mat="gunmetal", accent_mat="copper",
    )
    t3.add_cable_gland_junction_box(
        a, center=(0.0, 0.48, -0.46), width=0.26, height=0.22, depth=0.08, glands_bottom=3, glands_side=1,
        rot=(0.0, 0.0, math.pi), box_mat="frame", lid_mat="accent", led_mat="emi_amber",
    )
    t3.add_recessed_hex_bolt_plate(
        a, center=(1.92, 0.0, -0.18), width=0.44, height=0.18, thick=0.014, cols=3, rows=2,
        rot=(0.0, math.pi * 0.5, 0.0), plate_mat="frame", bolt_mat="chrome", recess_mat="dark",
    )


def build_catwalk_industrial_heavy(b: VariantBuilderW2) -> None:
    """Pipe-Sling Utility Deck: Underside pressurized pipe bundle, glowing thermal radiator core, hazard rail & pad-eyes."""
    b.include_part(mk.build_mk_catwalk_grate_4m, mat_remap=REMAP_INDUSTRIAL)
    L, W = 4.00, 1.32
    # KITBASH 1: Pressurized `mk_pipe_bundle_4m` slung solidly beneath front deck belly!
    b.include_part(
        mk.build_mk_pipe_bundle_4m,
        loc=(0.0, -W * 0.36, -0.50),
        scale=(0.94, 0.72, 0.68),
        keep_box=((-1.92, -0.80, -0.80), (1.92, 0.80, 0.80)),
        mat_remap={"mk_armor_hull": "mkv_ind_cast", "mk_accent_paint": "mkv_ind_pipe_orange"},
    )
    # KITBASH 2: Glowing underside thermal `mk_radiator_fin_bank` mounted horizontally beneath central grating!
    b.include_part(
        mk.build_mk_radiator_fin_bank,
        loc=(0.0, 0.24, -0.42),
        rot_deg=(90.0, 0.0, 0.0),
        scale=(0.76, 0.26, 0.36),
        mat_remap={"mk_armor_hull": "mkv_ind_cast"},
    )
    # Heavy industrial front safety handrail w/ yellow/black hazard bumper top bar + crane lifting pad-eyes!
    rh = 1.12
    b.hazard_bumper((-L * 0.5, -W * 0.52, rh), (L * 0.5, -W * 0.52, rh), radius=0.036, segments=11)
    b.tube((-L * 0.5, -W * 0.52, 0.58), (L * 0.5, -W * 0.52, 0.58), 0.022, "mkv_ind_cast", segs=10, bucket="smooth")
    for px in (-1.92, -0.64, 0.64, 1.92):
        b.tube((px, -W * 0.52, 0.0), (px, -W * 0.52, rh), 0.026, "mkv_ind_cast", segs=10, bucket="smooth")
        b.box((px, -W * 0.52, -0.34), (0.08, 0.08, 0.56), "mk_steel_frame", bucket="mech")
    for px in (-1.78, 1.78):
        b.lifting_padeye((px, -W * 0.44, 0.02), scale=0.92)

    # Wave 6I Tier-3 Industrial Heavy Detailing (strictly within [-2.04..2.04, -0.76..0.73, -0.88..1.16])
    a = t3.Tier3Adapter(b, palette=mkv._MKV_T3_PALETTE_INDUSTRIAL)
    for px in (-1.92, -0.64, 0.64, 1.92):
        t3.add_machined_anchor_flange(
            a, center=(px, -W * 0.50, 0.01), outer_r=0.085, inner_r=0.04, height=0.044,
            bolt_count=6, gusset_count=3, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
    t3.add_rotary_handwheel_valve(
        a, center=(-1.12, -0.56, -0.52), radius=0.11, spokes=5, stem_h=0.11,
        rot=(0.0, math.pi * 0.5, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
    )
    t3.add_flanged_pipe_elbow_manifold(
        a, center=(0.0, -0.58, -0.50), pipe_r=0.048, bend_r=0.10, angle_deg=90.0, bolt_count=6,
        pipe_mat="brass", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    t3.add_grated_trench_frame(
        a, center=(0.0, 0.0, -0.008), length=2.84, width=0.46, depth=0.042, bar_pitch=0.06,
        frame_mat="gunmetal", grate_mat="grate", trough_mat="dark", bolt_mat="chrome",
    )
    t3.add_cable_gland_junction_box(
        a, center=(1.32, 0.46, -0.46), width=0.26, height=0.22, depth=0.08, glands_bottom=4, glands_side=1,
        rot=(0.0, 0.0, math.pi), box_mat="frame", lid_mat="hull", led_mat="emi_amber",
    )


# ===========================================================================
# PART 4: `mk_hvac_louver_bay_4m` (HVAC / Vent Louver Bay, 4m) -> 4 VARIANTS
# ===========================================================================
def build_hvac_core_luxury(b: VariantBuilderW2) -> None:
    """Ceramic Acoustic Grille: Sculpted aerodynamic white-ceramic intake shroud, brushed-gold fins & soft teal backlight."""
    # Keep outer shroud & deep internal fans; strip industrial louvers, debris bars, actuators & amber box
    b.include_part(
        mk.build_mk_hvac_louver_bay_4m,
        strip_boxes=[((-1.88, -0.40, 0.18), (1.88, 0.02, 2.22), {"mk_steel_frame", "mk_gunmetal", "mk_accent_paint", "mk_chrome", "mk_emissive_amber"})],
        mat_remap={**REMAP_LUXURY, "mk_gunmetal": "mkv_dark_marble"},
    )
    W, H = 4.00, 2.40
    # Swept aerodynamic pearl-ceramic brow, sill & flanking vertical cheek shrouds!
    brow_yz = [(0.16, 2.18), (-0.42, 2.22), (-0.48, 2.34), (-0.36, 2.46), (0.28, 2.44), (0.28, 2.18)]
    b.extrude_poly(brow_yz, W + 0.08, axis="X", center=(0.0, 0.0, 0.0), mat="mkv_white_ceramic", bucket="heavy")
    sill_yz = [(0.16, -0.02), (-0.38, 0.0), (-0.44, 0.14), (-0.34, 0.24), (0.28, 0.24), (0.28, -0.02)]
    b.extrude_poly(sill_yz, W + 0.08, axis="X", center=(0.0, 0.0, 0.0), mat="mkv_white_ceramic", bucket="heavy")
    for sx in (-1.88, 0.0, 1.88):
        b.swept_ceramic_fin((sx, -0.04, H * 0.5), height=2.16, depth=0.38, width=0.18,
                            mat="mkv_white_ceramic", inlay_mat="mkv_brushed_gold", glow_mat="mkv_emissive_teal")
    # 9 sculpted horizontal champagne-gold airfoil acoustic intake fins spanning both recessed bays!
    for bx in (-0.94, 0.94):
        for i in range(9):
            fz = 0.36 + i * 0.21
            b.chamfer_box((bx, -0.18, fz), (1.64, 0.20, 0.036), cut=0.010, mat="mkv_brushed_gold", bucket="mech",
                          rot=(math.radians(16), 0.0, 0.0), axis="X")
        # Soft teal indirect architectural backlight strips washing the acoustic fins from behind!
        b.box((bx, 0.04, H * 0.5), (1.58, 0.024, 1.84), "mkv_dark_marble", bucket="raw")
        for tz in (0.34, 1.20, 2.06):
            b.box((bx, 0.01, tz), (1.52, 0.024, 0.055), "mkv_emissive_teal", bucket="raw")
    # Gold architectural brow & sill trim strips
    b.chamfer_box((0.0, -0.45, 2.34), (3.92, 0.045, 0.055), cut=0.012, mat="mkv_brushed_gold", bucket="fine", axis="X")
    b.chamfer_box((0.0, -0.41, 0.14), (3.92, 0.045, 0.055), cut=0.012, mat="mkv_brushed_gold", bucket="fine", axis="X")

    # Wave 6I Tier-3 Core Luxury Detailing (strictly within [-2.04..2.04, -0.47..0.28, -0.02..2.45])
    a = t3.Tier3Adapter(b, palette=mkv._MKV_T3_PALETTE_LUXURY)
    t3.add_architectural_coping_drip_trim(
        a, center=(0.0, -0.08, 2.40), length=3.92, width=0.44, height=0.085, joints=3,
        coping_mat="ceramic", trim_mat="brass", drip_mat="dark", cleat_mat="chrome",
    )
    for lx in (-0.94, 0.94):
        t3.add_angled_louver_vent_grille(
            a, center=(lx, -0.14, 1.20), width=1.42, height=1.48, depth=0.06,
            blade_count=8, angle_deg=24.0, frame_mat="gunmetal", blade_mat="brass", plenum_mat="dark",
        )
    for sx in (-1.88, 1.88):
        t3.add_rivet_seam_strip(
            a, p0=(sx, -0.32, 0.24), p1=(sx, -0.32, 2.16),
            width=0.044, thick=0.008, pitch=0.14, up=(0.0, -1.0, 0.0),
            strip_mat="brass", groove_mat="dark", rivet_mat="chrome",
        )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(0.0, -0.34, 1.18), width=0.16, height=0.26, depth=0.036, cols=2, rows=3,
        panel_mat="ceramic", frame_mat="gunmetal", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_cyan",
    )
    t3.add_cable_gland_junction_box(
        a, center=(0.0, 0.18, 0.72), width=0.26, height=0.22, depth=0.075, glands_bottom=3, glands_side=1,
        rot=(0.0, 0.0, math.pi), box_mat="frame", lid_mat="gunmetal", led_mat="emi_cyan",
    )


def build_hvac_military_heavy(b: VariantBuilderW2) -> None:
    """Armored Blast Baffle: Thick angled olive-drab armor slats, ERA brow/sill skirts, steel mesh grill, strobe & stencil."""
    b.include_part(mk.build_mk_hvac_louver_bay_4m, mat_remap=REMAP_MILITARY)
    # Overhanging sloped ballistic blast brow hood + bolted ERA sill skirt bricks!
    brow_yz = [(-0.20, 2.42), (-0.72, 2.28), (-0.74, 2.08), (-0.56, 2.02), (-0.24, 2.20), (-0.20, 2.20)]
    b.extrude_poly(brow_yz, 4.08, axis="X", center=(0.0, 0.0, 0.0), mat="mkv_olive_armor", bucket="heavy")
    for cx in (-1.24, 0.0, 1.24):
        b.reactive_armor_brick((cx, -0.34, 0.16), (1.14, 0.22, 0.34), tilt_x_deg=18.0,
                               mat="mkv_olive_armor", frame_mat="mkv_blast_steel")
    # 6 thick angled olive-drab armored blast-baffle intake shutter blades + heavy blast-steel guard mesh!
    for bx in (-0.98, 0.98):
        for i in range(6):
            sz = 0.44 + i * 0.29
            b.chamfer_box((bx, -0.24, sz), (1.64, 0.24, 0.10), cut=0.022, mat="mkv_olive_armor", bucket="plate",
                          rot=(math.radians(34), 0.0, 0.0), axis="X")
        for gx in (-0.64, -0.32, 0.0, 0.32, 0.64):
            b.tube((bx + gx, -0.38, 0.30), (bx + gx, -0.38, 2.08), 0.018, "mkv_blast_steel", segs=8, bucket="smooth")
    # Central armored pillar plate w/ warning stencil + top tactical red strobes!
    b.chamfer_box((0.0, -0.32, 1.20), (0.38, 0.16, 1.88), cut=0.04, mat="mkv_blast_steel", bucket="plate")
    b.atlas_quad((0.0, -0.405, 1.48), 0.34, 0.14, atlas="signage", region="restricted_access", facing="-Y")
    for sx in (-1.68, 1.68):
        b.tactical_strobe((sx, -0.42, 2.42), scale=0.95)

    # Wave 6I Tier-3 Military Heavy Detailing (strictly within [-2.04..2.04, -0.73..0.27, -0.03..2.65])
    a = t3.Tier3Adapter(b, palette=mkv._MKV_T3_PALETTE_MILITARY)
    for gx in (-1.52, -0.52, 0.52, 1.52):
        t3.add_gusset_bracket_rib(
            a, center=(gx, -0.32, 1.98), length=0.30, height=0.22, thick=0.026, flange_w=0.068,
            lightening_holes=1, rot=(0.0, 0.0, -math.pi * 0.5),
            mat="gunmetal", flange_mat="hull", bolt_mat="chrome",
        )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(0.0, -0.38, 0.86), width=0.28, height=0.20, depth=0.04, cols=4, rows=2,
        panel_mat="hull", frame_mat="gunmetal", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_red",
    )
    t3.add_cable_gland_junction_box(
        a, center=(0.0, 0.18, 1.18), width=0.28, height=0.22, depth=0.08, glands_bottom=4, glands_side=1,
        rot=(0.0, 0.0, math.pi), box_mat="frame", lid_mat="gunmetal", led_mat="emi_red",
    )
    t3.add_recessed_hex_bolt_plate(
        a, center=(-1.54, 0.18, 1.18), width=0.36, height=0.28, thick=0.016, cols=3, rows=2,
        rot=(math.pi * 0.5, 0.0, math.pi), plate_mat="gunmetal", bolt_mat="chrome", recess_mat="dark",
    )
    t3.add_rivet_seam_strip(
        a, p0=(-1.88, -0.68, 2.18), p1=(1.88, -0.68, 2.18),
        width=0.048, thick=0.010, pitch=0.16, up=(0.0, -1.0, 0.0),
        strip_mat="gunmetal", groove_mat="dark", rivet_mat="chrome",
    )


def build_hvac_frontier_salvage(b: VariantBuilderW2) -> None:
    """Exposed-Fan Salvage Vent: Strips right louvers exposing spinning fan, jury-rigged pipe elbow, rust patch & dust cloth."""
    # Surgically strip the ENTIRE right louver bank & guard bars so the internal 8-blade duct fan is 100% exposed!
    b.include_part(
        mk.build_mk_hvac_louver_bay_4m,
        strip_boxes=[((0.12, -0.38, 0.20), (1.84, 0.05, 2.20), {"mk_steel_frame", "mk_gunmetal", "mk_accent_paint", "mk_chrome"})],
        dent_boxes=[((-2.0, -0.36, 0.0), (2.0, 0.10, 2.40), 0.026, 59)],
        mat_remap=REMAP_SALVAGE,
    )
    # Welded corrugated rust patch over upper-left louvers + jury-rigged exhaust pipe elbow jutting out of lower-left!
    b.corrugated_sheet((-1.02, -0.26, 1.56), 1.54, 1.12, amp=0.026, ridges=10, mat="mkv_corrugated_rust",
                       rot=(0.04, 0.07, -0.04), warp=0.020)
    elbow_pts = [
        Vector((-1.10, 0.04, 0.68)),
        Vector((-1.10, -0.46, 0.68)),
        Vector((-1.10, -0.78, 0.56)),
        Vector((-1.10, -0.84, 0.18)),
    ]
    b.sweep_polyline(elbow_pts, radius=0.22, ring_segs=18, mat="mkv_corrugated_rust", bucket="smooth")
    b.flange_joint((-1.10, -0.32, 0.68), (math.pi * 0.5, 0.0, 0.0), 0.22, mat="mk_gunmetal", bolt_count=8)
    b.ring((-1.10, -0.84, 0.18), 0.24, 0.19, 0.06, "mk_steel_dark", segs=18, bucket="mech")

    # Welded scrap rebar safety cross-bars loosely guarding the exposed right spinning duct fan
    b.tube((0.18, -0.24, 0.34), (1.82, -0.24, 2.04), 0.018, "mkv_corrugated_rust", segs=8, bucket="smooth")
    b.tube((0.18, -0.24, 2.02), (1.82, -0.24, 0.42), 0.018, "mk_steel_frame", segs=8, bucket="smooth")
    # Draped weathered ochre canvas dust cloth flopped over upper-right frame + dangling work lantern!
    b.draped_tarp((0.10, -0.28, 2.38), (2.02, -0.28, 2.36), (1.96, -0.88, 1.72), (0.14, -0.82, 1.84),
                  sag=0.14, folds=5, mat="mkv_tarp_ochre", nx=10, ny=8)
    b.bezier_hose((-1.78, -0.30, 2.08), (-0.42, -0.58, 1.18), (0.52, -0.52, 1.24), (1.82, -0.30, 1.98),
                  radius=0.018, segs=22, mat="mk_upholstery", clamp_mat="mkv_corrugated_rust", n_clamps=2)
    b.tube((0.0, -0.24, 1.95), (0.0, -0.68, 2.02), 0.018, "mk_steel_frame", segs=8, bucket="smooth")
    b.cage_lantern((0.0, -0.66, 1.62), scale=1.08, cord_top=(0.0, -0.66, 2.00))

    # Wave 4B Tier-3 AAA Hard-Surface Sub-Assemblies (strictly within [-2.00..2.05, -1.08..0.27, 0.00..2.41])
    a = t3.Tier3Adapter(b, palette=mkv._MKV_T3_PALETTE_SALVAGE)
    # 1. Patched intake louver grille + cooling fin heat-exchanger + flanged bypass elbow + handwheel shutoff
    t3.add_angled_louver_vent_grille(
        a, center=(-0.38, -0.26, 0.64), width=0.58, height=0.38, depth=0.07,
        blade_count=7, angle_deg=30.0, frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark",
    )
    t3.add_flanged_pipe_elbow_manifold(
        a, center=(-1.56, -0.26, 0.66), pipe_r=0.056, bend_r=0.16, angle_deg=90.0, bolt_count=6,
        rot=(0.0, 0.0, math.pi * 0.5), pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    t3.add_rotary_handwheel_valve(
        a, center=(-1.56, -0.36, 0.92), radius=0.12, spokes=5, stem_h=0.12,
        rot=(math.pi * 0.5, 0.0, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
    )
    # 2. Motor-starter breaker box, NEMA cable gland junction box & braided power loom
    t3.add_industrial_toggle_breaker_panel(
        a, center=(0.0, -0.29, 0.72), width=0.32, height=0.24, depth=0.044, cols=4, rows=2,
        panel_mat="hull", frame_mat="gunmetal", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_amber",
    )
    t3.add_cable_gland_junction_box(
        a, center=(0.0, -0.30, 1.18), width=0.26, height=0.22, depth=0.09, glands_bottom=3, glands_side=1,
        box_mat="frame", lid_mat="gunmetal", led_mat="emi_amber",
    )
    t3.add_braided_hose_loom(
        a,
        p0=(0.0, -0.34, 1.06), p1=(-0.44, -0.52, 0.88),
        p2=(-0.78, -0.48, 0.52), p3=(-1.12, -0.34, 0.42),
        radius=0.018, strands=2, segs=18, ring_segs=10, n_clamps=2,
        hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="copper",
    )
    # 3. Bolted repair hex plates, aerospace rivet seam strip & compact Fresnel warning strobe (z <= 2.38)
    for sx in (-1.84, 1.84):
        t3.add_recessed_hex_bolt_plate(
            a, center=(sx, -0.25, 0.34), width=0.28, height=0.26, thick=0.016, cols=2, rows=2,
            rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="accent", bolt_mat="chrome", recess_mat="dark",
        )
    t3.add_rivet_seam_strip(
        a, p0=(-1.88, -0.24, 0.14), p1=(1.88, -0.24, 0.14),
        width=0.052, thick=0.010, pitch=0.14, up=(0.0, -1.0, 0.0),
        strip_mat="frame", groove_mat="dark", rivet_mat="chrome",
    )
    t3.add_fresnel_strobe_beacon(
        a, center=(-1.74, -0.26, 2.16), radius=0.075, height=0.20, guard_posts=4,
        base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_amber",
    )


def build_hvac_industrial_heavy(b: VariantBuilderW2) -> None:
    """Twin-Stack Smelter Exhaust: Glowing furnace radiator cores, twin exhaust stacks, shutoff valves & hazard cage."""
    b.include_part(mk.build_mk_hvac_louver_bay_4m, mat_remap=REMAP_INDUSTRIAL)
    # KITBASH: Twin glowing orange `mk_radiator_fin_bank` furnace cores set across both intake bays!
    for bx in (-0.98, 0.98):
        b.include_part(
            mk.build_mk_radiator_fin_bank,
            loc=(bx, -0.26, 0.34),
            scale=(0.46, 0.34, 0.74),
            mat_remap={"mk_armor_hull": "mkv_ind_cast"},
        )
    # Twin heavy vertical smelter exhaust flue stacks rising from top header w/ flanges & slotted caps!
    for sx in (-1.12, 1.12):
        b.cylinder((sx, 0.02, 2.94), 0.34, 1.12, "mkv_ind_cast", segs=22, bucket="smooth")
        b.flange_joint((sx, 0.02, 2.44), (0.0, 0.0, 0.0), 0.34, mat="mk_gunmetal", bolt_count=10)
        b.flange_joint((sx, 0.02, 3.32), (0.0, 0.0, 0.0), 0.34, mat="mkv_ind_pipe_orange", bolt_count=10)
        b.ring((sx, 0.02, 3.52), 0.38, 0.28, 0.14, "mk_hazard_yellow", segs=22, bucket="mech")
        b.cylinder((sx, 0.02, 3.44), 0.26, 0.04, "mk_emissive_amber", segs=18, bucket="raw")
    # Horizontal pressurized orange bypass manifold across bottom sill w/ twin red shutoff handwheels & gauges!
    b.tube((-1.86, -0.44, 0.26), (1.86, -0.44, 0.26), 0.088, "mkv_ind_pipe_orange", segs=18, bucket="smooth")
    for vx in (-0.72, 0.72):
        b.handwheel_valve((vx, -0.54, 0.26), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.14, mat="mk_accent_red")
        b.pressure_gauge((vx + 0.32, -0.52, 0.42), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.058, glow_mat="mk_emissive_amber")
    # Heavy yellow/black hazard bumper collision cage protecting the front + crane pad-eyes!
    b.hazard_bumper((-1.96, -0.64, 0.52), (1.96, -0.64, 0.52), radius=0.042, segments=11)
    b.hazard_bumper((-1.96, -0.64, 2.18), (1.96, -0.64, 2.18), radius=0.040, segments=11)
    for gx in (-1.92, 0.0, 1.92):
        b.tube((gx, -0.26, 0.52), (gx, -0.64, 0.52), 0.032, "mk_gunmetal", segs=8, bucket="smooth")
        b.tube((gx, -0.26, 2.18), (gx, -0.64, 2.18), 0.032, "mk_gunmetal", segs=8, bucket="smooth")
    b.lifting_padeye((0.0, -0.06, 2.40), scale=1.10)

    # Wave 6I Tier-3 Industrial Heavy Detailing (strictly within [-2.00..2.00, -0.73..0.52, 0.00..3.59])
    a = t3.Tier3Adapter(b, palette=mkv._MKV_T3_PALETTE_INDUSTRIAL)
    for vx in (-1.34, 1.34):
        t3.add_rotary_handwheel_valve(
            a, center=(vx, -0.46, 0.26), radius=0.13, spokes=5, stem_h=0.11,
            rot=(0.0, math.pi * 0.5, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
        )
    t3.add_flanged_pipe_elbow_manifold(
        a, center=(0.0, -0.46, 0.44), pipe_r=0.052, bend_r=0.10, angle_deg=90.0, bolt_count=6,
        pipe_mat="brass", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    t3.add_cable_gland_junction_box(
        a, center=(0.0, -0.30, 1.24), width=0.28, height=0.24, depth=0.09, glands_bottom=4, glands_side=1,
        box_mat="frame", lid_mat="hull", led_mat="emi_amber",
    )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(0.0, -0.30, 1.66), width=0.28, height=0.20, depth=0.042, cols=4, rows=2,
        panel_mat="hull", frame_mat="gunmetal", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_amber",
    )
    for sx in (-1.12, 1.12):
        t3.add_machined_anchor_flange(
            a, center=(sx, 0.02, 2.38), outer_r=0.40, inner_r=0.33, height=0.08,
            bolt_count=10, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )


# ===========================================================================
# PART 5: `mk_int_holo_pedestal` (Holographic Command Pedestal) -> 4 VARIANTS
# ===========================================================================
def build_holo_pedestal_core_luxury(b: VariantBuilderW2) -> None:
    """Atrium Astrolabe Plinth: Curved pearl-ceramic & gold civic holo plinth w/ translucent crystal astrolabe rings."""
    # Strip boxy radial steel buttresses & base floating rings so we can sculpt a civic luxury astrolabe!
    b.include_part(
        mk.build_mk_int_holo_pedestal,
        strip_boxes=[
            ((-1.1, -1.1, 0.12), (1.1, 1.1, 0.90), {"mk_steel_frame"}),
            ((-0.6, -0.6, 1.02), (0.6, 0.6, 1.30), {"mk_emissive_cyan", "mk_emissive_amber"}),
        ],
        mat_remap={**REMAP_LUXURY, "mk_gunmetal": "mkv_dark_marble"},
    )
    # Sculpted curved pearl-ceramic lathe hourglass civic pedestal shell + brushed-gold architectural rings!
    plinth_rz = [
        (0.0, 0.02), (0.92, 0.02), (0.90, 0.12), (0.72, 0.34), (0.68, 0.52),
        (0.84, 0.74), (0.98, 0.88), (0.98, 0.96), (0.64, 0.96), (0.0, 0.96),
    ]
    b.lathe(plinth_rz, center=(0.0, 0.0, 0.0), segs=32, mat="mkv_white_ceramic", bucket="smooth", closed=True)
    for rz, r_o, r_i, h, m in (
        (0.12, 0.93, 0.86, 0.055, "mkv_brushed_gold"),
        (0.46, 0.72, 0.66, 0.065, "mkv_brushed_gold"),
        (0.89, 1.00, 0.62, 0.070, "mkv_brushed_gold"),
        (0.83, 0.94, 0.88, 0.025, "mkv_emissive_teal"),
    ):
        b.ring((0.0, 0.0, rz), r_o, r_i, h, m, segs=32, bucket="mech" if m != "mkv_emissive_teal" else "raw")
    # 8 delicate sculpted brushed-gold fluted vertical ribs wrapping the waist
    for i in range(8):
        a = i * math.pi * 0.25 + math.pi * 0.125
        pts = [
            Vector((math.cos(a) * 0.91, math.sin(a) * 0.91, 0.12)),
            Vector((math.cos(a) * 0.71, math.sin(a) * 0.71, 0.46)),
            Vector((math.cos(a) * 0.96, math.sin(a) * 0.96, 0.88)),
        ]
        b.sweep_polyline(pts, radius=0.022, ring_segs=10, mat="mkv_brushed_gold", bucket="smooth")

    # Hero Civic Atrium Astrolabe Holographic Centerpiece (nested golden & teal orbital rings + opaque emitter core — ZERO glass!)
    b.ring((0.0, 0.0, 1.24), 0.50, 0.46, 0.022, "mkv_brushed_gold", segs=36, bucket="fine", rot=(math.radians(24), 0.0, 0.0))
    b.ring((0.0, 0.0, 1.26), 0.40, 0.37, 0.020, "mkv_emissive_teal", segs=32, bucket="raw", rot=(math.radians(-34), math.radians(26), 0.0))
    b.ring((0.0, 0.0, 1.26), 0.29, 0.265, 0.018, "mk_emissive_warm", segs=28, bucket="raw", rot=(math.radians(52), math.radians(-18), 0.0))
    b.ring((0.0, 0.0, 1.26), 0.19, 0.16, 0.022, "mkv_brushed_gold", segs=28, bucket="fine", rot=(math.radians(72), math.radians(32), 0.0))
    b.sphere((0.0, 0.0, 1.26), 0.105, "mkv_emissive_teal", u_segs=20, v_segs=14, bucket="raw")

    # Wave 4B Tier-3 AAA Hard-Surface Sub-Assemblies (strictly within [-1.00..1.00, -1.00..1.00, 0.00..1.53])
    a = t3.Tier3Adapter(b, palette=mkv._MKV_T3_PALETTE_LUXURY)
    # 1. Machined base floor anchor flange ring seated cleanly at Z=0.000
    t3.add_machined_anchor_flange(
        a, center=(0.0, 0.0, 0.0), outer_r=0.95, inner_r=0.80, height=0.068,
        bolt_count=12, gusset_count=6, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    # 2. Central machined holo-projector optical emitter turret + 4 radial satellite emitter lenses on console deck
    t3.add_holo_projector_emitter_lens(
        a, center=(0.0, 0.0, 0.94), radius=0.20, height=0.11,
        housing_mat="brass", baffle_mat="dark", ring_mat="chrome", emitter_mat="emi_cyan",
    )
    for i in range(4):
        ang = i * math.pi * 0.5 + math.pi * 0.25
        ca, sa = math.cos(ang), math.sin(ang)
        t3.add_holo_projector_emitter_lens(
            a, center=(ca * 0.72, sa * 0.72, 0.95), radius=0.082, height=0.065,
            housing_mat="gunmetal", baffle_mat="dark", ring_mat="chrome", emitter_mat="emi_cyan",
        )
    # 3. Twin angled recessed MFD telemetry operator screens on -Y and +Y flanks
    for sy, rz, tile in ((-1.0, 0.0, "nav_starchart"), (1.0, math.pi, "flight_departures")):
        t3.add_recessed_mfd_bezel_screen(
            a, center=(0.0, sy * 0.84, 0.76), width=0.44, height=0.24, depth=0.062,
            tile=tile, hood_depth=0.032, rot=(math.radians(-32.0), 0.0, rz),
            bezel_mat="brass", recess_mat="dark", key_mat="ceramic", led_mat="emi_cyan",
        )
    # 4. Guarded diagnostic toggle breaker panels + compression service latches on ±X flanks
    for sx, rz in ((-1.0, -math.pi * 0.5), (1.0, math.pi * 0.5)):
        t3.add_industrial_toggle_breaker_panel(
            a, center=(sx * 0.76, 0.0, 0.62), width=0.30, height=0.20, depth=0.038, cols=4, rows=2,
            rot=(0.0, 0.0, rz), panel_mat="ceramic", frame_mat="gunmetal",
            lever_mat="chrome", guard_mat="accent_red", led_mat="emi_cyan",
        )
        t3.add_compression_latch_handle(
            a, center=(sx * 0.78, 0.0, 0.30), width=0.14, height=0.18, depth=0.036,
            rot=(0.0, 0.0, rz), housing_mat="dark", paddle_mat="brass", pin_mat="chrome",
        )
    # 5. 4 radial cooling-fin thermal heatsink blocks around the lower pedestal waist
    for i in range(4):
        ang = i * math.pi * 0.5 + math.pi * 0.25
        ca, sa = math.cos(ang), math.sin(ang)
        t3.add_cooling_fin_heatsink_block(
            a, center=(ca * 0.78, sa * 0.78, 0.32), width=0.34, depth=0.085, height=0.20, fin_count=10,
            rot=(0.0, 0.0, ang + math.pi * 0.5), fin_mat="gunmetal", base_mat="dark", pipe_mat="brass", clamp_mat="chrome",
        )


def build_holo_pedestal_military_heavy(b: VariantBuilderW2) -> None:
    """War-Room Tactical Table: Heavy olive-drab ERA corner shields, bolted armor skirt, red DEFCON trim & threat dome."""
    b.include_part(
        mk.build_mk_int_holo_pedestal,
        strip_boxes=[((-0.6, -0.6, 1.02), (0.6, 0.6, 1.30), {"mk_emissive_cyan", "mk_emissive_amber"})],
        mat_remap={**REMAP_MILITARY, "mk_emissive_cyan": "mkv_emissive_strobe"},
    )
    # 4 heavy angled olive-drab ERA corner armor shields bolted around the diagonal facets!
    for i in range(4):
        a = i * math.pi * 0.5 + math.pi * 0.25
        b.push_xform(Matrix.Rotation(a, 4, "Z"))
        b.reactive_armor_brick((0.0, -0.84, 0.48), (0.68, 0.20, 0.74), tilt_x_deg=16.0,
                               mat="mkv_olive_armor", frame_mat="mkv_blast_steel")
        b.tactical_strobe((0.0, -0.84, 0.98), scale=0.62)
        b.pop_xform()
    # Heavy bolted octagonal blast-steel tabletop armor collar + glowing RED DEFCON trim band!
    b.ring((0.0, 0.0, 0.94), 1.04, 0.92, 0.13, "mkv_blast_steel", segs=8, bucket="heavy", rot=(0.0, 0.0, math.pi / 8.0))
    b.ring((0.0, 0.0, 0.94), 1.055, 1.025, 0.032, "mkv_emissive_strobe", segs=8, bucket="raw", rot=(0.0, 0.0, math.pi / 8.0))
    # War-Room Tactical Holographic Threat-Zone Projection (red concentric radar rings + central tactical spire!)
    b.ring((0.0, 0.0, 1.12), 0.52, 0.495, 0.016, "mkv_emissive_strobe", segs=24, bucket="raw")
    b.ring((0.0, 0.0, 1.24), 0.34, 0.32, 0.015, "mk_emissive_amber", segs=24, bucket="raw")
    b.ring((0.0, 0.0, 1.36), 0.18, 0.165, 0.014, "mkv_emissive_strobe", segs=18, bucket="raw")
    b.cylinder((0.0, 0.0, 1.20), 0.055, 0.36, "mkv_emissive_strobe", segs=6, bucket="raw", r_top=0.012)

    # Wave 6I Tier-3 Military Heavy Detailing (strictly within [-0.97..0.97, -0.97..0.97, 0.00..1.38])
    a = t3.Tier3Adapter(b, palette=mkv._MKV_T3_PALETTE_MILITARY)
    t3.add_machined_anchor_flange(
        a, center=(0.0, 0.0, 0.0), outer_r=0.92, inner_r=0.76, height=0.068,
        bolt_count=12, gusset_count=6, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    t3.add_holo_projector_emitter_lens(
        a, center=(0.0, 0.0, 0.92), radius=0.20, height=0.10,
        housing_mat="gunmetal", baffle_mat="dark", ring_mat="chrome", emitter_mat="emi_red",
    )
    for sy, rz, tile in ((-1.0, 0.0, "radar_tactical"), (1.0, math.pi, "reactor_core")):
        t3.add_recessed_mfd_bezel_screen(
            a, center=(0.0, sy * 0.80, 0.76), width=0.40, height=0.22, depth=0.055,
            tile=tile, hood_depth=0.028, rot=(math.radians(-30.0), 0.0, rz),
            bezel_mat="gunmetal", recess_mat="dark", key_mat="hull", led_mat="emi_red",
        )
    for sx, rz in ((-1.0, -math.pi * 0.5), (1.0, math.pi * 0.5)):
        t3.add_industrial_toggle_breaker_panel(
            a, center=(sx * 0.76, 0.0, 0.60), width=0.28, height=0.18, depth=0.036, cols=4, rows=2,
            rot=(0.0, 0.0, rz), panel_mat="hull", frame_mat="gunmetal",
            lever_mat="chrome", guard_mat="accent_red", led_mat="emi_red",
        )
        t3.add_cooling_fin_heatsink_block(
            a, center=(sx * 0.74, 0.0, 0.30), width=0.34, depth=0.08, height=0.20, fin_count=10,
            rot=(0.0, 0.0, rz), fin_mat="gunmetal", base_mat="dark", pipe_mat="copper", clamp_mat="chrome",
        )


def build_holo_pedestal_frontier_salvage(b: VariantBuilderW2) -> None:
    """Salvaged Nav/Bounty Table: Stripped hull panels, corrugated rust skirt, wood side shelf, datapad, cables & lantern."""
    # Surgically strip right-side hull plates to expose internal wiring & pipes; dent tabletop rim slightly!
    b.include_part(
        mk.build_mk_int_holo_pedestal,
        strip_boxes=[((0.20, -1.0, 0.12), (1.05, 1.0, 0.86), {"mk_armor_hull", "mk_gunmetal"})],
        dent_boxes=[((-1.0, -1.0, 0.10), (1.0, 1.0, 1.00), 0.018, 67)],
        mat_remap=REMAP_SALVAGE,
    )
    # Exposed internal corroded power pipes inside stripped right cavity!
    for py, mat_p in ((-0.26, "mkv_corrugated_rust"), (0.0, "mkv_ind_pipe_orange"), (0.26, "mkv_scrap_teal")):
        b.tube((0.52, py, 0.12), (0.58, py, 0.86), 0.042, mat_p, segs=10, bucket="smooth")
    # Bolted 3D corrugated rust skirt patches around left & front flanks
    b.corrugated_sheet((-0.78, 0.0, 0.48), 0.86, 0.68, amp=0.022, ridges=7, mat="mkv_corrugated_rust",
                       rot=(0.0, 0.0, math.pi * 0.5), warp=0.016)
    # Salvaged weathered timber side workbench shelf bolted to +X flank w/ clipped crisp UI datapad!
    b.box((1.06, -0.06, 0.86), (0.48, 0.84, 0.055), "mkv_wood_plank", bucket="mech", rot=(0.0, 0.03, 0.0))
    for sy in (-0.34, 0.22):
        b.tube((0.68, sy, 0.34), (1.18, sy, 0.84), 0.022, "mk_steel_frame", segs=8, bucket="smooth")
    # Clipped angled bounty/nav datapad with crisp `cargo_manifest` UV atlas screen!
    b.chamfer_box((1.08, -0.10, 0.94), (0.34, 0.24, 0.028), cut=0.015, mat="mk_gunmetal", bucket="fine", rot=(math.radians(18), 0.0, math.radians(-16)))
    b.atlas_quad((1.08, -0.105, 0.962), 0.28, 0.18, atlas="ui", region="cargo_manifest", facing="+Z", tilt_x=math.radians(18), yaw_z=math.radians(-16))

    # Exposed dangling Bezier power cables spilling out of the stripped flank onto the deck!
    b.bezier_hose((0.62, -0.44, 0.72), (1.18, -0.78, 0.44), (1.12, -0.84, 0.08), (0.76, -0.92, 0.03),
                  radius=0.024, segs=20, mat="mk_upholstery", clamp_mat="mkv_corrugated_rust", n_clamps=2)
    b.bezier_hose((-0.68, -0.56, 0.66), (-1.08, -0.78, 0.38), (-0.96, -0.86, 0.08), (-0.64, -0.94, 0.03),
                  radius=0.018, segs=18, mat="mkv_ind_pipe_orange", clamp_mat="mk_gunmetal", n_clamps=1)
    # Welded rebar gooseneck lamp arching over table w/ warm glowing amber cage lantern!
    neck_pts = [
        Vector((-0.78, 0.54, 0.88)),
        Vector((-0.86, 0.62, 1.48)),
        Vector((-0.62, 0.44, 1.72)),
        Vector((-0.36, 0.26, 1.66)),
    ]
    b.sweep_polyline(neck_pts, radius=0.020, ring_segs=10, mat="mk_steel_frame", bucket="smooth")
    b.cage_lantern((-0.36, 0.26, 1.38), scale=0.92, cord_top=(-0.36, 0.26, 1.65))

    # Wave 6I Tier-3 Frontier Salvage Detailing (strictly within [-0.96..1.30, -0.97..0.97, -0.009..1.73])
    a = t3.Tier3Adapter(b, palette=mkv._MKV_T3_PALETTE_SALVAGE)
    t3.add_machined_anchor_flange(
        a, center=(0.0, 0.0, 0.0), outer_r=0.88, inner_r=0.72, height=0.062,
        bolt_count=10, gusset_count=4, mat="frame", gasket_mat="dark", bolt_mat="chrome",
    )
    t3.add_holo_projector_emitter_lens(
        a, center=(0.0, 0.0, 0.92), radius=0.18, height=0.10,
        housing_mat="frame", baffle_mat="dark", ring_mat="chrome", emitter_mat="emi_amber",
    )
    t3.add_cable_gland_junction_box(
        a, center=(0.0, -0.76, 0.46), width=0.26, height=0.22, depth=0.08, glands_bottom=4, glands_side=1,
        box_mat="frame", lid_mat="accent", led_mat="emi_amber",
    )
    t3.add_braided_hose_loom(
        a, p0=(0.14, -0.74, 0.44), p1=(0.64, -0.62, 0.34), p2=(0.84, -0.18, 0.56), p3=(0.56, 0.14, 0.72),
        radius=0.015, strands=3, segs=18, ring_segs=10, n_clamps=3,
        hose_mat="rubber", braid_mat="frame", clamp_mat="gunmetal", accent_mat="copper",
    )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(0.0, 0.76, 0.58), width=0.28, height=0.20, depth=0.038, cols=4, rows=2,
        rot=(0.0, 0.0, math.pi), panel_mat="hull", frame_mat="frame", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_amber",
    )


def build_holo_pedestal_industrial_heavy(b: VariantBuilderW2) -> None:
    """Caged Refinery Holo-Plinth: Pressurized coolant pipes, red valve wheels, hazard roll-frame & amber ore projection."""
    b.include_part(
        mk.build_mk_int_holo_pedestal,
        strip_boxes=[((-0.6, -0.6, 1.02), (0.6, 0.6, 1.30), {"mk_emissive_cyan", "mk_emissive_amber"})],
        mat_remap={**REMAP_INDUSTRIAL, "mk_emissive_cyan": "mk_emissive_amber"},
    )
    # Heavy yellow/black tubular hazard roll-cage perimeter bumper wrapping the entire octagonal tabletop!
    r_cage = 1.08
    for i in range(4):
        a0 = i * math.pi * 0.5 + math.pi * 0.25
        a1 = (i + 1) * math.pi * 0.5 + math.pi * 0.25
        p0 = (math.cos(a0) * r_cage, math.sin(a0) * r_cage, 0.88)
        p1 = (math.cos(a1) * r_cage, math.sin(a1) * r_cage, 0.88)
        b.hazard_bumper(p0, p1, radius=0.036, segments=7)
        # Corner vertical crash guard legs down to deck!
        b.tube((math.cos(a0) * r_cage, math.sin(a0) * r_cage, 0.04), p0, 0.034, "mkv_ind_cast", segs=10, bucket="smooth")
        b.lifting_padeye((math.cos(a0) * 0.94, math.sin(a0) * 0.94, 0.02), rot=(0.0, 0.0, a0), scale=0.72)

    # Pressurized orange coolant pipes + twin red spoked shutoff handwheel valves & gauges around pedestal waist!
    b.ring((0.0, 0.0, 0.44), 0.88, 0.79, 0.085, "mkv_ind_pipe_orange", segs=24, bucket="smooth")
    for a_deg in (-45.0, 135.0):
        a = math.radians(a_deg)
        b.push_xform(Matrix.Rotation(a, 4, "Z"))
        b.handwheel_valve((0.0, -0.88, 0.44), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.14, mat="mk_accent_red")
        b.pressure_gauge((0.26, -0.84, 0.62), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.056, glow_mat="mk_emissive_amber")
        b.pop_xform()
    # Glowing amber mining/refinery ore-seam holographic projection above projector well!
    b.ring((0.0, 0.0, 1.12), 0.46, 0.43, 0.018, "mk_emissive_amber", segs=16, bucket="raw")
    b.ring((0.0, 0.0, 1.28), 0.30, 0.275, 0.016, "mk_emissive_amber", segs=16, bucket="raw")
    b.chamfer_box((0.0, 0.0, 1.24), (0.24, 0.24, 0.28), cut=0.06, mat="mk_emissive_amber", bucket="raw", rot=(0.35, 0.25, 0.4))

    # Wave 6I Tier-3 Industrial Heavy Detailing (strictly within [-0.97..0.97, -0.97..0.97, 0.00..1.42])
    a = t3.Tier3Adapter(b, palette=mkv._MKV_T3_PALETTE_INDUSTRIAL)
    t3.add_machined_anchor_flange(
        a, center=(0.0, 0.0, 0.0), outer_r=0.90, inner_r=0.74, height=0.065,
        bolt_count=12, gusset_count=6, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    t3.add_holo_projector_emitter_lens(
        a, center=(0.0, 0.0, 0.92), radius=0.19, height=0.10,
        housing_mat="gunmetal", baffle_mat="dark", ring_mat="chrome", emitter_mat="emi_amber",
    )
    t3.add_flanged_pipe_elbow_manifold(
        a, center=(0.0, -0.78, 0.66), pipe_r=0.044, bend_r=0.10, angle_deg=90.0, bolt_count=6,
        pipe_mat="brass", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    t3.add_cable_gland_junction_box(
        a, center=(0.0, 0.76, 0.56), width=0.26, height=0.20, depth=0.08, glands_bottom=4, glands_side=1,
        rot=(0.0, 0.0, math.pi), box_mat="frame", lid_mat="hull", led_mat="emi_amber",
    )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(-0.76, 0.0, 0.60), width=0.28, height=0.18, depth=0.038, cols=4, rows=2,
        rot=(0.0, 0.0, -math.pi * 0.5), panel_mat="hull", frame_mat="gunmetal",
        lever_mat="chrome", guard_mat="accent_red", led_mat="emi_amber",
    )


# ===========================================================================
# PART 6: `mk_int_ergo_chair` (Ergonomic Operator Chair) -> 4 VARIANTS
# ===========================================================================
def build_chair_core_luxury(b: VariantBuilderW2) -> None:
    """Executive Lounge Chair: Pearl-white curved architectural shell, champagne-gold tulip pedestal & plush slate cushions."""
    # Strip the industrial 5-star caster spider legs (Z < 0.22) and gunmetal under-mechanism to mount on sculpted gold pedestal!
    b.include_part(
        mk.build_mk_int_ergo_chair,
        strip_boxes=[((-0.50, -0.50, -0.02), (0.50, 0.50, 0.22), None)],
        mat_remap={**REMAP_LUXURY, "mk_gunmetal": "mkv_white_ceramic", "mk_armor_hull": "mkv_white_ceramic"},
    )
    # Sculpted champagne-gold spun circular architectural tulip pedestal base + subtle teal glow ring!
    base_rz = [
        (0.32, 0.0), (0.31, 0.028), (0.22, 0.055), (0.10, 0.11),
        (0.055, 0.20), (0.048, 0.36), (0.14, 0.43),
    ]
    b.lathe(base_rz, center=(0.0, 0.0, 0.0), segs=32, mat="mkv_brushed_gold", bucket="smooth", closed=False)
    b.ring((0.0, 0.0, 0.022), 0.328, 0.308, 0.014, "mkv_emissive_teal", segs=32, bucket="raw")

    # Swept pearl-white curved sculptural lounge outer shell hugging the backrest & seat sides!
    b.contoured_cushion((0.0, 0.278, 0.83), 0.54, 0.56, 0.042, bolster_h=0.055, curve_y=0.040, nx=10, ny=10,
                        mat="mkv_white_ceramic", rot=(math.radians(78), 0.0, 0.0))
    # Champagne-gold architectural wing trim ribs sweeping smoothly from seat pan into armrests!
    for sx in (-1.0, 1.0):
        wing_pts = [
            Vector((sx * 0.24, -0.18, 0.48)),
            Vector((sx * 0.33, -0.12, 0.66)),
            Vector((sx * 0.34, 0.14, 0.68)),
            Vector((sx * 0.28, 0.27, 0.86)),
        ]
        b.sweep_polyline(wing_pts, radius=0.020, ring_segs=12, mat="mkv_brushed_gold", bucket="smooth")
    b.ring((0.0, 0.26, 1.08), 0.11, 0.088, 0.018, "mkv_brushed_gold", segs=18, bucket="fine", rot=(math.radians(78), 0.0, 0.0))

    # Wave 6I Tier-3 Core Luxury Detailing (ergonomic seat pan 0.48m, strictly within [-0.36..0.36, -0.32..0.34, 0.00..1.23])
    a = t3.Tier3Adapter(b, palette=mkv._MKV_T3_PALETTE_LUXURY)
    t3.add_machined_anchor_flange(
        a, center=(0.0, 0.0, 0.0), outer_r=0.30, inner_r=0.14, height=0.048,
        bolt_count=8, gusset_count=4, mat="brass", gasket_mat="dark", bolt_mat="chrome",
    )
    t3.add_tufted_bolster_cushion(
        a, center=(0.0, -0.02, 0.485), width=0.46, depth=0.42, thick=0.070, bolster_h=0.022,
        tufts_x=3, tufts_y=2, cushion_mat="fabric", welt_mat="dark", button_mat="brass",
    )
    t3.add_tufted_bolster_cushion(
        a, center=(0.0, 0.20, 0.83), width=0.42, depth=0.44, thick=0.062, bolster_h=0.020,
        tufts_x=3, tufts_y=2, rot=(math.radians(78.0), 0.0, 0.0),
        cushion_mat="fabric", welt_mat="dark", button_mat="brass",
    )
    t3.add_telescoping_hydraulic_piston(
        a, p0=(0.0, 0.0, 0.08), p1=(0.0, 0.0, 0.43),
        barrel_r=0.032, extend_frac=0.48, stages=2,
        barrel_mat="gunmetal", collar_mat="brass", rod_mat="chrome", seal_mat="rubber",
    )
    t3.add_compression_latch_handle(
        a, center=(0.18, 0.0, 0.42), width=0.09, height=0.12, depth=0.024,
        rot=(0.0, 0.0, math.pi * 0.5), housing_mat="dark", paddle_mat="brass", pin_mat="chrome",
    )


def build_chair_military_heavy(b: VariantBuilderW2) -> None:
    """Armored Gunnery Seat: Heavy olive-drab armored side bolsters, blast headrest wing, harness buckles & turret ring."""
    b.include_part(mk.build_mk_int_ergo_chair, mat_remap=REMAP_MILITARY)
    # Bolted heavy deck-lock armored turret base ring anchoring the 5-star casters for combat G-loads!
    b.ring((0.0, 0.0, 0.032), 0.38, 0.26, 0.064, "mkv_blast_steel", segs=16, bucket="heavy")
    b.bolt_circle((0.0, 0.0, 0.068), 0.33, 8, bolt_r=0.014, bolt_h=0.014, mat="mk_chrome")

    # Heavy chamfered olive-drab armored hip & shoulder side bolster plates flanking the tactical bucket seat!
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 0.31, -0.02, 0.56), (0.085, 0.48, 0.19), cut=0.02, mat="mkv_olive_armor", bucket="plate")
        b.chamfer_box((sx * 0.29, 0.22, 0.88), (0.095, 0.22, 0.44), cut=0.025, mat="mkv_olive_armor", bucket="plate",
                      rot=(math.radians(-12), 0.0, math.radians(-14 * sx)))
        # Protective armored headrest side blast wings
        b.chamfer_box((sx * 0.20, 0.20, 1.15), (0.065, 0.16, 0.18), cut=0.018, mat="mkv_blast_steel", bucket="mech",
                      rot=(0.0, 0.0, math.radians(-22 * sx)))
        # 4-point tactical harness shoulder straps & machined chrome quick-release chest buckles!
        strap_pts = [
            Vector((sx * 0.12, 0.24, 1.04)),
            Vector((sx * 0.11, 0.18, 0.86)),
            Vector((sx * 0.09, 0.14, 0.68)),
        ]
        b.sweep_polyline(strap_pts, radius=0.018, ring_segs=8, mat="mkv_blast_steel", bucket="smooth")
        b.chamfer_box((sx * 0.09, 0.13, 0.72), (0.055, 0.028, 0.068), cut=0.008, mat="mk_chrome", bucket="fine")
    # Heavy bolted rear olive-drab armor shell plate shielding the operator's back!
    b.chamfer_box((0.0, 0.31, 0.84), (0.48, 0.075, 0.56), cut=0.04, mat="mkv_olive_armor", bucket="plate",
                  rot=(math.radians(-12), 0.0, 0.0), axis="Y")
    b.bolt_row((-0.18, 0.352, 1.04), (0.18, 0.352, 1.04), 3, rot=(-math.pi * 0.5, 0.0, 0.0), radius=0.012, mat="mk_chrome")

    # Wave 6I Tier-3 Military Heavy Detailing (ergonomic seat pan 0.48m, strictly within [-0.38..0.38, -0.38..0.40, 0.00..1.24])
    a = t3.Tier3Adapter(b, palette=mkv._MKV_T3_PALETTE_MILITARY)
    t3.add_machined_anchor_flange(
        a, center=(0.0, 0.0, 0.0), outer_r=0.35, inner_r=0.22, height=0.056,
        bolt_count=8, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    t3.add_tufted_bolster_cushion(
        a, center=(0.0, -0.02, 0.485), width=0.44, depth=0.42, thick=0.068, bolster_h=0.020,
        tufts_x=3, tufts_y=2, cushion_mat="fabric", welt_mat="dark", button_mat="gunmetal",
    )
    t3.add_telescoping_hydraulic_piston(
        a, p0=(0.0, 0.0, 0.08), p1=(0.0, 0.0, 0.43),
        barrel_r=0.034, extend_frac=0.46, stages=2,
        barrel_mat="gunmetal", collar_mat="hull", rod_mat="chrome", seal_mat="rubber",
    )
    t3.add_ballistic_reactive_armor_tile(
        a, center=(0.0, 0.33, 0.84), width=0.38, height=0.36, thick=0.038,
        rot=(math.radians(-12.0), 0.0, math.pi), tile_mat="hull", frame_mat="gunmetal",
        backing_mat="dark", bolt_mat="chrome", stripe_mat="hazard",
    )
    t3.add_cable_gland_junction_box(
        a, center=(0.0, 0.24, 0.34), width=0.16, height=0.14, depth=0.06, glands_bottom=2, glands_side=0,
        rot=(0.0, 0.0, math.pi), box_mat="frame", lid_mat="gunmetal", led_mat="emi_red",
    )


def build_chair_frontier_salvage(b: VariantBuilderW2) -> None:
    """Patched Mechanic Chair: Terracotta canvas cushion, bolted corrugated rust backrest shell & welded rebar armrests."""
    # Strip factory armrests & factory headrest so we can weld mismatched salvage replacements!
    b.include_part(
        mk.build_mk_int_ergo_chair,
        strip_boxes=[
            ((-0.45, -0.35, 0.44), (-0.25, 0.35, 0.78), None),
            ((0.25, -0.35, 0.44), (0.45, 0.35, 0.78), None),
            ((-0.25, 0.08, 1.04), (0.25, 0.38, 1.30), None),
        ],
        mat_remap={**REMAP_SALVAGE, "mk_upholstery": "mkv_tarp_ochre"},
    )
    # Bolted 3D corrugated rust & faded-teal scrap-metal backrest reinforcement shell!
    b.corrugated_sheet((0.0, 0.30, 0.84), 0.48, 0.50, amp=0.018, ridges=7, mat="mkv_corrugated_rust",
                       rot=(math.radians(-12), 0.0, 0.0), warp=0.012)
    b.chamfer_box((0.04, 0.32, 0.72), (0.30, 0.032, 0.22), cut=0.02, mat="mkv_scrap_teal", bucket="fine",
                  rot=(math.radians(-12), 0.09, 0.0), axis="Y")
    # Jury-rigged welded rebar armrests w/ bolted salvaged weathered wood plank arm pads!
    for sx in (-1.0, 1.0):
        pts = [
            Vector((sx * 0.16, 0.02, 0.45)),
            Vector((sx * 0.32, 0.02, 0.47)),
            Vector((sx * 0.34, 0.02, 0.68)),
            Vector((sx * 0.34, -0.18, 0.68)),
        ]
        b.sweep_polyline(pts, radius=0.016, ring_segs=8, mat="mkv_corrugated_rust", bucket="smooth")
        b.box((sx * 0.33, -0.04, 0.705), (0.085, 0.30, 0.034), "mkv_wood_plank", bucket="mech", rot=(0.0, 0.0, 0.03 * sx))
    # Patched scrap headrest pillow + hanging coiled wire tool loop under right seat edge
    b.contoured_cushion((0.0, 0.25, 1.13), 0.28, 0.15, 0.062, bolster_h=0.015, curve_y=0.012, nx=8, ny=6,
                        mat="mkv_tarp_cream", rot=(math.radians(80), 0.0, 0.04))
    b.bezier_hose((0.24, 0.06, 0.44), (0.38, -0.02, 0.32), (0.34, 0.14, 0.28), (0.20, 0.10, 0.42),
                  radius=0.012, segs=16, mat="mk_upholstery", clamp_mat="mk_gunmetal", n_clamps=1)

    # Wave 6I Tier-3 Frontier Salvage Detailing (ergonomic seat pan 0.48m, strictly within [-0.37..0.37, -0.30..0.37, 0.00..1.20])
    a = t3.Tier3Adapter(b, palette=mkv._MKV_T3_PALETTE_SALVAGE)
    t3.add_tufted_bolster_cushion(
        a, center=(0.0, -0.02, 0.485), width=0.44, depth=0.40, thick=0.068, bolster_h=0.020,
        tufts_x=3, tufts_y=2, cushion_mat="fabric", welt_mat="dark", button_mat="frame",
    )
    t3.add_telescoping_hydraulic_piston(
        a, p0=(0.0, 0.0, 0.08), p1=(0.0, 0.0, 0.43),
        barrel_r=0.030, extend_frac=0.46, stages=2,
        barrel_mat="frame", collar_mat="accent", rod_mat="chrome", seal_mat="rubber",
    )
    t3.add_braided_hose_loom(
        a, p0=(-0.18, 0.06, 0.43), p1=(-0.30, 0.16, 0.56), p2=(-0.22, 0.24, 0.72), p3=(-0.08, 0.26, 0.80),
        radius=0.009, strands=2, segs=14, ring_segs=8, n_clamps=2,
        hose_mat="rubber", braid_mat="frame", clamp_mat="gunmetal", accent_mat="copper",
    )
    t3.add_recessed_hex_bolt_plate(
        a, center=(0.0, 0.32, 0.88), width=0.26, height=0.20, thick=0.012, cols=2, rows=2,
        rot=(math.radians(78.0), 0.0, math.pi), plate_mat="frame", bolt_mat="chrome", recess_mat="dark",
    )
    t3.add_compression_latch_handle(
        a, center=(-0.18, 0.0, 0.42), width=0.08, height=0.11, depth=0.022,
        rot=(0.0, 0.0, -math.pi * 0.5), housing_mat="dark", paddle_mat="accent", pin_mat="chrome",
    )


def build_chair_industrial_heavy(b: VariantBuilderW2) -> None:
    """Gantry Operator Seat: Steel ROPS roll-bar frame, twin joystick armrest pods, hydraulic base & hazard plinth."""
    # Strip standard caster spider (Z < 0.22) so we can bolt onto heavy hazard-striped gantry swivel plinth!
    b.include_part(
        mk.build_mk_int_ergo_chair,
        scale=(1.0, 0.94, 1.0),
        strip_boxes=[((-0.50, -0.50, -0.02), (0.50, 0.50, 0.22), None)],
        mat_remap=REMAP_INDUSTRIAL,
    )
    # Heavy bolted yellow/black hazard-striped gantry swivel deck base + ribbed hydraulic shock-absorber column!
    b.chamfer_box((0.0, 0.0, 0.045), (0.64, 0.64, 0.09), cut=0.08, mat="mkv_ind_cast", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 0.115), (0.56, 0.56, 0.055), cut=0.07, mat="mk_hazard_yellow", bucket="mech")
    for sx in (-0.24, 0.24):
        for sy in (-0.24, 0.24):
            b.hex_bolt((sx, sy, 0.095), radius=0.016, mat="mk_chrome")
    b.cylinder((0.0, 0.0, 0.27), 0.085, 0.26, "mkv_ind_cast", segs=16, bucket="mech")
    for rz in (0.19, 0.25, 0.31, 0.37):
        b.ring((0.0, 0.0, rz), 0.105, 0.084, 0.026, "mk_hazard_yellow", segs=16, bucket="fine")

    # Heavy-duty tubular yellow/black steel ROPS roll-bar protective frame arching behind the operator!
    rops_pts = [
        Vector((-0.34, 0.14, 0.44)),
        Vector((-0.38, 0.24, 0.88)),
        Vector((-0.34, 0.26, 1.32)),
        Vector((0.0, 0.26, 1.36)),
        Vector((+0.34, 0.26, 1.32)),
        Vector((+0.38, 0.24, 0.88)),
        Vector((+0.34, 0.14, 0.44)),
    ]
    b.sweep_polyline(rops_pts, radius=0.026, ring_segs=10, mat="mkv_ind_cast", bucket="smooth")
    b.hazard_bumper((-0.32, 0.26, 1.34), (0.32, 0.26, 1.34), radius=0.028, segments=5)

    # Upgraded wide gantry operator control armrest pods w/ twin crane joysticks & red E-stop buttons!
    for sx in (-1.0, 1.0):
        b.chamfer_box((sx * 0.36, -0.06, 0.69), (0.16, 0.40, 0.095), cut=0.02, mat="mkv_ind_cast", bucket="mech")
        # Crane control joystick + grip sphere on front tip of each pod
        b.cylinder((sx * 0.36, -0.20, 0.75), 0.036, 0.03, "mk_gunmetal", segs=12, bucket="fine")
        b.tube((sx * 0.36, -0.20, 0.76), (sx * 0.36, -0.23, 0.90), 0.014, "mk_steel_dark", segs=10, bucket="smooth")
        b.sphere((sx * 0.36, -0.23, 0.91), 0.024, "mk_accent_red" if sx > 0 else "mk_hazard_yellow", u_segs=12, v_segs=8)
        # Status LED & safety toggle guard
        b.box((sx * 0.36, -0.10, 0.742), (0.075, 0.028, 0.014), "mk_emissive_amber", bucket="raw")

    # Wave 4B Tier-3 AAA Hard-Surface Sub-Assemblies (Medium >= 20k tris, strictly within [-0.44..0.44, -0.32..0.34, 0.00..1.385])
    a = t3.Tier3Adapter(b, palette=mkv._MKV_T3_PALETTE_INDUSTRIAL)
    # 1. Ground-seated heavy turret swivel anchor flange (Z=0.000)
    t3.add_machined_anchor_flange(
        a, center=(0.0, 0.0, 0.0), outer_r=0.31, inner_r=0.14, height=0.058,
        bolt_count=8, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    # 2. Sculpted tufted bolster ergonomic seat & lumbar backrest cushions (ZERO boxy slabs!)
    t3.add_tufted_bolster_cushion(
        a, center=(0.0, -0.02, 0.49), width=0.46, depth=0.42, thick=0.075, bolster_h=0.024,
        tufts_x=3, tufts_y=2, cushion_mat="fabric", welt_mat="dark", button_mat="gunmetal",
    )
    t3.add_tufted_bolster_cushion(
        a, center=(0.0, 0.21, 0.84), width=0.42, depth=0.46, thick=0.068, bolster_h=0.022,
        tufts_x=3, tufts_y=2, rot=(math.radians(78.0), 0.0, 0.0),
        cushion_mat="fabric", welt_mat="dark", button_mat="gunmetal",
    )
    # 3. Twin telescoping hydraulic shock-damper pistons & braided control hose looms up into joystick pods
    for sx in (-1.0, 1.0):
        t3.add_telescoping_hydraulic_piston(
            a, p0=(sx * 0.14, 0.06, 0.14), p1=(sx * 0.18, 0.06, 0.44),
            barrel_r=0.022, extend_frac=0.46, stages=2,
            barrel_mat="gunmetal", collar_mat="hazard", rod_mat="chrome", seal_mat="rubber",
        )
        t3.add_braided_hose_loom(
            a,
            p0=(sx * 0.10, 0.10, 0.22), p1=(sx * 0.26, 0.14, 0.36),
            p2=(sx * 0.34, 0.12, 0.54), p3=(sx * 0.34, 0.02, 0.66),
            radius=0.010, strands=2, segs=16, ring_segs=10, n_clamps=2,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="accent",
        )
        t3.add_gusset_bracket_rib(
            a, center=(sx * 0.20, -0.04, 0.46), length=0.16, height=0.18, thick=0.016, flange_w=0.046,
            lightening_holes=1, rot=(0.0, 0.0, 0.0 if sx > 0 else math.pi),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
    # 4. Rear armored backrest composite plate, cooling-fin controller heatsink, breaker bank & junction box
    t3.add_ballistic_reactive_armor_tile(
        a, center=(0.0, 0.255, 0.84), width=0.38, height=0.34, thick=0.044,
        rot=(math.radians(-12.0), 0.0, math.pi), tile_mat="hull", frame_mat="gunmetal",
        backing_mat="dark", bolt_mat="chrome", stripe_mat="hazard",
    )
    t3.add_cooling_fin_heatsink_block(
        a, center=(0.0, 0.235, 0.54), width=0.30, depth=0.068, height=0.14, fin_count=10,
        rot=(0.0, 0.0, math.pi), fin_mat="gunmetal", base_mat="dark", pipe_mat="copper", clamp_mat="chrome",
    )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(0.36, -0.02, 0.74), width=0.14, height=0.12, depth=0.026, cols=3, rows=1,
        rot=(math.radians(-90.0), 0.0, 0.0), panel_mat="hull", frame_mat="gunmetal",
        lever_mat="chrome", guard_mat="accent_red", led_mat="emi_amber",
    )
    t3.add_cable_gland_junction_box(
        a, center=(0.0, 0.24, 0.28), width=0.18, height=0.14, depth=0.065, glands_bottom=2, glands_side=1,
        rot=(0.0, 0.0, math.pi), box_mat="frame", lid_mat="gunmetal", led_mat="emi_amber",
    )
    t3.add_recessed_mfd_bezel_screen(
        a, center=(-0.36, 0.02, 0.76), width=0.14, height=0.11, depth=0.028,
        tile="ore_refinery", hood_depth=0.018, rot=(math.radians(-68.0), 0.0, 0.0),
        bezel_mat="gunmetal", recess_mat="dark", key_mat="hull", led_mat="emi_amber",
    )


# ===========================================================================
# PART 7: `mk_int_wall_cabinet` (Supply Locker & Cargo Stack) -> 4 VARIANTS
# ===========================================================================
def build_cabinet_core_luxury(b: VariantBuilderW2) -> None:
    """Diplomatic Stasis Vault: Swept ceramic & gold locker bay w/ glass doors + stacked white-and-gold stasis cases."""
    # Strip industrial louvers, red/blue door stripes, drawer pulls & old signage
    b.include_part(
        mk.build_mk_int_wall_cabinet,
        strip_boxes=[((-0.82, -0.40, 0.16), (0.82, -0.26, 2.18), {"mk_gunmetal", "mk_accent_red", "mk_accent_blue", "mk_chrome", "mk_signage_plate"})],
        mat_remap={**REMAP_LUXURY, "mk_interior_wall": "mkv_white_ceramic", "mk_gunmetal": "mkv_dark_marble"},
    )
    # Swept pearl-ceramic flanking pilasters + brushed-gold crown & trim moldings!
    for sx in (-0.86, 0.86):
        b.swept_ceramic_fin((sx, -0.14, 1.16), height=2.24, depth=0.30, width=0.14,
                            mat="mkv_white_ceramic", inlay_mat="mkv_brushed_gold", glow_mat="mkv_emissive_teal")
    b.chamfer_box((0.0, -0.06, 2.28), (1.84, 0.66, 0.10), cut=0.03, mat="mkv_white_ceramic", bucket="plate", axis="X")
    b.chamfer_box((0.0, -0.38, 2.28), (1.76, 0.04, 0.045), cut=0.01, mat="mkv_brushed_gold", bucket="fine", axis="X")
    # Opaque dark-anodized obsidian stasis vault doors w/ brushed-gold trim & soft teal interior glow (ZERO translucent glass!)
    for sx in (-0.39, 0.39):
        b.box((sx, -0.31, 1.49), (0.68, 0.025, 1.18), "mkv_dark_marble", bucket="mech")
        b.box((sx, -0.326, 1.49), (0.62, 0.016, 1.12), "mkv_obsidian_glaze", bucket="mech")
        for lz in (1.16, 1.49, 1.82):
            b.box((sx, -0.338, lz), (0.60, 0.014, 0.018), "mkv_brushed_gold", bucket="fine")
        b.box((sx, -0.30, 1.98), (0.56, 0.014, 0.026), "mkv_emissive_teal", bucket="raw")
        b.box((sx - (0.24 if sx > 0 else -0.24), -0.34, 1.49), (0.024, 0.026, 0.34), "mkv_brushed_gold", bucket="fine")
    # 2 sleek chamfered white-and-gold diplomatic courier stasis cases stacked neatly on front plinth!
    b.diplomatic_stasis_case((-0.34, -0.56, 0.0), size=(0.76, 0.44, 0.38), rot=(0.0, 0.0, 0.06))
    b.diplomatic_stasis_case((-0.32, -0.56, 0.38), size=(0.68, 0.40, 0.34), rot=(0.0, 0.0, -0.08))
    b.diplomatic_stasis_case((+0.44, -0.54, 0.0), size=(0.62, 0.42, 0.36), rot=(0.0, 0.0, -0.14))

    # Wave 6I Tier-3 Core Luxury Detailing (strictly within [-0.92..0.92, -0.81..0.29, 0.00..2.33])
    a = t3.Tier3Adapter(b, palette=mkv._MKV_T3_PALETTE_LUXURY)
    t3.add_keypad_access_terminal(
        a, center=(0.0, -0.33, 1.48), width=0.14, height=0.22, depth=0.036,
        housing_mat="gunmetal", recess_mat="dark", key_mat="ceramic", scan_mat="emi_cyan", status_mat="emi_warm",
    )
    for sx in (-0.76, 0.76):
        t3.add_hinge_knuckle_pin(
            a, center=(sx, -0.32, 1.84), length=0.18, leaf_w=0.055, leaf_t=0.012,
            knuckle_r=0.014, knuckles=5, mat="brass", pin_mat="chrome", dark_mat="dark",
        )
        t3.add_hinge_knuckle_pin(
            a, center=(sx, -0.32, 1.14), length=0.18, leaf_w=0.055, leaf_t=0.012,
            knuckle_r=0.014, knuckles=5, mat="brass", pin_mat="chrome", dark_mat="dark",
        )
    t3.add_compression_latch_handle(
        a, center=(0.39, -0.34, 1.04), width=0.12, height=0.16, depth=0.032,
        housing_mat="dark", paddle_mat="brass", pin_mat="chrome",
    )
    t3.add_angled_louver_vent_grille(
        a, center=(0.0, 0.22, 1.48), width=0.88, height=0.36, depth=0.05,
        blade_count=6, angle_deg=24.0, rot=(0.0, 0.0, math.pi),
        frame_mat="gunmetal", blade_mat="brass", plenum_mat="dark",
    )
    t3.add_cable_gland_junction_box(
        a, center=(-0.48, 0.20, 0.88), width=0.24, height=0.20, depth=0.075, glands_bottom=3, glands_side=1,
        rot=(0.0, 0.0, math.pi), box_mat="frame", lid_mat="gunmetal", led_mat="emi_cyan",
    )


def build_cabinet_military_heavy(b: VariantBuilderW2) -> None:
    """Ordnance Locker & Cases: Olive-drab armored locker w/ lock bars, ammo stenciling, tie-downs & munitions cases."""
    b.include_part(mk.build_mk_int_wall_cabinet, mat_remap={**REMAP_MILITARY, "mk_interior_wall": "mkv_olive_armor"})
    # Heavy overhanging olive-drab ERA top brow + vertical bolted steel door lock bars + tactical strobe!
    b.chamfer_box((0.0, -0.14, 2.30), (1.84, 0.78, 0.20), cut=0.04, mat="mkv_olive_armor", bucket="heavy", axis="X")
    b.tactical_strobe((0.72, -0.44, 2.40), scale=0.82)
    for sx in (-0.39, 0.39):
        b.box((sx, -0.34, 1.49), (0.065, 0.048, 1.24), "mkv_blast_steel", bucket="mech")
        b.bolt_row((sx, -0.37, 0.98), (sx, -0.37, 2.00), 4, rot=(math.pi * 0.5, 0.0, 0.0), radius=0.013, mat="mk_chrome")
    # Heavy side ERA armor cheek shields & forged tie-down lugs!
    for sx in (-0.88, 0.88):
        b.reactive_armor_brick((sx, -0.04, 1.42), (0.52, 0.14, 1.16), tilt_x_deg=0.0,
                               mat="mkv_olive_armor", frame_mat="mkv_blast_steel",
                               rot=(0.0, 0.0, math.radians(-90.0 if sx > 0 else 90.0)))
        b.clevis_yoke((sx, -0.30, 0.52), rot=(math.pi * 0.5, 0.0, 0.0), width=0.18, depth=0.14, pin_r=0.022, mat="mkv_blast_steel")
    b.atlas_quad((0.39, -0.348, 1.66), 0.48, 0.16, atlas="signage", region="restricted_access", facing="-Y")
    # Stacked heavy olive-drab ordnance/munitions cases with tie-down chains right in front of the locker!
    b.ordnance_munitions_case((-0.34, -0.58, 0.0), size=(0.82, 0.48, 0.42), rot=(0.0, 0.0, 0.05), stencil="mag_lock_deck")
    b.ordnance_munitions_case((-0.36, -0.57, 0.42), size=(0.74, 0.44, 0.36), rot=(0.0, 0.0, -0.07), stencil="restricted_access")
    b.ordnance_munitions_case((+0.48, -0.56, 0.0), size=(0.66, 0.46, 0.38), rot=(0.0, 0.0, -0.16), stencil="hangar_bay_01")

    # Wave 6I Tier-3 Military Heavy Detailing (strictly within [-1.00..1.00, -0.88..0.29, 0.00..2.59])
    a = t3.Tier3Adapter(b, palette=mkv._MKV_T3_PALETTE_MILITARY)
    t3.add_keypad_access_terminal(
        a, center=(0.0, -0.34, 1.48), width=0.15, height=0.22, depth=0.038,
        housing_mat="gunmetal", recess_mat="dark", key_mat="chrome", scan_mat="emi_red", status_mat="emi_amber",
    )
    for sx in (-0.76, 0.76):
        t3.add_hinge_knuckle_pin(
            a, center=(sx, -0.32, 1.82), length=0.22, leaf_w=0.06, leaf_t=0.014,
            knuckle_r=0.016, knuckles=5, mat="gunmetal", pin_mat="chrome", dark_mat="dark",
        )
        t3.add_hinge_knuckle_pin(
            a, center=(sx, -0.32, 1.12), length=0.22, leaf_w=0.06, leaf_t=0.014,
            knuckle_r=0.016, knuckles=5, mat="gunmetal", pin_mat="chrome", dark_mat="dark",
        )
    t3.add_compression_latch_handle(
        a, center=(-0.39, -0.36, 1.32), width=0.14, height=0.18, depth=0.036,
        housing_mat="dark", paddle_mat="hazard", pin_mat="chrome",
    )
    t3.add_cable_gland_junction_box(
        a, center=(0.0, 0.20, 1.48), width=0.26, height=0.22, depth=0.075, glands_bottom=3, glands_side=1,
        rot=(0.0, 0.0, math.pi), box_mat="frame", lid_mat="gunmetal", led_mat="emi_red",
    )


def build_cabinet_frontier_salvage(b: VariantBuilderW2) -> None:
    """Salvage Locker & Scrap Bins: Stripped door revealing spare thruster nozzle, canvas bundle, scrap bins & lantern."""
    # Surgically strip the right upper locker door to reveal internal shelves & salvaged spare thruster nozzle!
    b.include_part(
        mk.build_mk_int_wall_cabinet,
        strip_boxes=[((0.02, -0.40, 0.86), (0.82, -0.25, 2.16), {"mk_interior_wall", "mk_gunmetal", "mk_chrome", "mk_accent_blue", "mk_emissive_cyan"})],
        dent_boxes=[((-0.86, -0.36, 0.12), (0.86, 0.30, 2.28), 0.020, 73)],
        mat_remap={**REMAP_SALVAGE, "mk_interior_wall": "mkv_scrap_plate"},
    )
    # Recessed dark open locker niche + projecting wood shelf holding a sculpted salvaged thruster nozzle bell!
    b.box((0.39, -0.285, 1.48), (0.68, 0.03, 1.18), "mk_steel_dark", bucket="mech")
    b.box((0.39, -0.36, 1.34), (0.68, 0.30, 0.038), "mkv_wood_plank", bucket="mech")
    b.box((0.39, -0.34, 1.88), (0.66, 0.24, 0.034), "mkv_wood_plank", bucket="mech")
    # Lathe spare starship thruster nozzle seated clearly in view on the open right shelf!
    nozzle_rz = [(0.145, 0.0), (0.125, 0.14), (0.072, 0.30), (0.098, 0.38), (0.098, 0.44)]
    b.lathe(nozzle_rz, center=(0.38, -0.38, 1.36), segs=22, mat="mkv_corrugated_rust", bucket="smooth", closed=False)
    b.ring((0.38, -0.38, 1.38), 0.16, 0.135, 0.04, "mk_gunmetal", segs=22, bucket="fine")
    b.cylinder((0.56, -0.36, 1.98), 0.075, 0.16, "mkv_ind_pipe_orange", segs=14, bucket="smooth")
    # Patch left door with 3D corrugated rust sheet!
    b.corrugated_sheet((-0.39, -0.33, 1.48), 0.72, 1.14, amp=0.022, ridges=6, mat="mkv_corrugated_rust", rot=(0.02, 0.05, 0.0), warp=0.015)

    # Strapped weathered ochre canvas supply bundle draped across the cabinet roof!
    b.chamfer_box((0.0, -0.02, 2.44), (1.36, 0.46, 0.28), cut=0.06, mat="mkv_tarp_cream", bucket="smooth")
    b.draped_tarp((-0.86, 0.24, 2.60), (0.86, 0.24, 2.58), (0.82, -0.44, 2.18), (-0.84, -0.46, 2.14),
                  sag=0.08, folds=5, mat="mkv_tarp_ochre", nx=10, ny=8)
    # Mismatched rusted & faded-teal scrap storage bins stacked in front + hanging bazaar cage lantern!
    b.scrap_bin((-0.36, -0.58, 0.0), size=(0.72, 0.46, 0.48), mat="mkv_corrugated_rust", trim_mat="mkv_scrap_teal", rot=(0.0, 0.0, 0.08))
    b.scrap_bin((-0.32, -0.56, 0.48), size=(0.58, 0.40, 0.36), mat="mkv_scrap_teal", trim_mat="mkv_corrugated_rust", rot=(0.0, 0.0, -0.12))
    b.scrap_bin((+0.44, -0.56, 0.0), size=(0.64, 0.44, 0.42), mat="mkv_wood_plank", trim_mat="mkv_corrugated_rust", rot=(0.0, 0.0, -0.10))
    b.tube((-0.82, -0.26, 2.12), (-1.14, -0.54, 2.18), 0.018, "mk_steel_frame", segs=8, bucket="smooth")
    b.cage_lantern((-1.12, -0.54, 1.78), scale=1.02, cord_top=(-1.12, -0.54, 2.16))

    # Wave 6I Tier-3 Frontier Salvage Detailing (strictly within [-1.26..0.89, -0.85..0.29, 0.00..2.61])
    a = t3.Tier3Adapter(b, palette=mkv._MKV_T3_PALETTE_SALVAGE)
    t3.add_hinge_knuckle_pin(
        a, center=(-0.76, -0.32, 1.82), length=0.20, leaf_w=0.058, leaf_t=0.012,
        knuckle_r=0.015, knuckles=5, mat="frame", pin_mat="chrome", dark_mat="dark",
    )
    t3.add_compression_latch_handle(
        a, center=(-0.12, -0.35, 1.46), width=0.12, height=0.16, depth=0.032,
        housing_mat="dark", paddle_mat="accent", pin_mat="chrome",
    )
    t3.add_cable_gland_junction_box(
        a, center=(-0.44, 0.20, 1.38), width=0.24, height=0.20, depth=0.075, glands_bottom=3, glands_side=1,
        rot=(0.0, 0.0, math.pi), box_mat="frame", lid_mat="accent", led_mat="emi_amber",
    )
    t3.add_braided_hose_loom(
        a, p0=(-0.76, -0.24, 2.02), p1=(-0.86, -0.44, 1.48), p2=(-0.82, -0.42, 0.94), p3=(-0.64, -0.28, 0.62),
        radius=0.012, strands=2, segs=16, ring_segs=8, n_clamps=2,
        hose_mat="rubber", braid_mat="frame", clamp_mat="gunmetal", accent_mat="copper",
    )
    t3.add_recessed_hex_bolt_plate(
        a, center=(0.44, 0.22, 1.48), width=0.34, height=0.26, thick=0.014, cols=2, rows=2,
        rot=(math.pi * 0.5, 0.0, math.pi), plate_mat="frame", bolt_mat="chrome", recess_mat="dark",
    )


def build_cabinet_industrial_heavy(b: VariantBuilderW2) -> None:
    """HazMat & Ore Cylinder Cage: Heavy steel containment cage, pressurized HazMat cylinders, forklift pockets & gauges."""
    b.include_part(mk.build_mk_int_wall_cabinet, mat_remap={**REMAP_INDUSTRIAL, "mk_interior_wall": "mkv_ind_cast"})
    # Reinforced heavy steel skid base w/ twin yellow/black FORKLIFT TINE POCKETS!
    b.chamfer_box((0.0, -0.18, 0.07), (1.84, 0.96, 0.14), cut=0.025, mat="mkv_ind_cast", bucket="heavy")
    for fx in (-0.48, 0.48):
        b.box((fx, -0.66, 0.07), (0.30, 0.06, 0.11), "mk_steel_dark", bucket="mech")
        b.box((fx, -0.665, 0.13), (0.36, 0.07, 0.028), "mk_hazard_yellow", bucket="fine")
    # 3 high-pressure HazMat gas cylinders racked cleanly inside a welded front safety containment cage!
    b.pressurized_hazmat_cylinder((-0.56, -0.48, 0.14), radius=0.145, height=1.34, body_mat="mkv_ind_pipe_orange")
    b.pressurized_hazmat_cylinder((-0.18, -0.48, 0.14), radius=0.145, height=1.34, body_mat="mk_hazard_yellow")
    b.pressurized_hazmat_cylinder((+0.20, -0.48, 0.14), radius=0.145, height=1.34, body_mat="mk_accent_blue")
    # Heavy welded ore-sample containment crate beside the cylinders
    b.chamfer_box((+0.64, -0.48, 0.42), (0.48, 0.44, 0.56), cut=0.03, mat="mkv_ind_cast", bucket="plate")
    b.atlas_quad((+0.64, -0.705, 0.46), 0.38, 0.16, atlas="signage", region="danger_high_voltage", facing="-Y")
    # Heavy yellow/black tubular containment cage wrapping the cylinder rack + top lifting pad-eyes!
    for cz in (0.76, 1.38):
        b.hazard_bumper((-0.88, -0.72, cz), (0.88, -0.72, cz), radius=0.030, segments=7)
    for gx in (-0.86, 0.0, 0.86):
        b.tube((gx, -0.72, 0.14), (gx, -0.72, 1.62), 0.026, "mkv_ind_cast", segs=8, bucket="smooth")
        b.tube((gx, -0.28, 1.38), (gx, -0.72, 1.38), 0.024, "mkv_ind_cast", segs=8, bucket="smooth")
    for px in (-0.64, 0.64):
        b.lifting_padeye((px, -0.04, 2.30), scale=0.95)

    # Wave 6I Tier-3 Industrial Heavy Detailing (strictly within [-0.92..0.92, -0.75..0.30, 0.00..2.50])
    a = t3.Tier3Adapter(b, palette=mkv._MKV_T3_PALETTE_INDUSTRIAL)
    t3.add_flanged_pipe_elbow_manifold(
        a, center=(0.0, -0.34, 1.84), pipe_r=0.048, bend_r=0.10, angle_deg=90.0, bolt_count=6,
        pipe_mat="brass", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    t3.add_industrial_toggle_breaker_panel(
        a, center=(0.48, -0.34, 1.72), width=0.26, height=0.20, depth=0.038, cols=4, rows=2,
        panel_mat="hull", frame_mat="gunmetal", lever_mat="chrome", guard_mat="accent_red", led_mat="emi_amber",
    )
    t3.add_cable_gland_junction_box(
        a, center=(-0.48, -0.34, 1.72), width=0.24, height=0.20, depth=0.075, glands_bottom=3, glands_side=1,
        box_mat="frame", lid_mat="hull", led_mat="emi_amber",
    )
    t3.add_rotary_handwheel_valve(
        a, center=(-0.82, -0.18, 1.24), radius=0.095, spokes=5, stem_h=0.11,
        rot=(0.0, 0.0, -math.pi * 0.5), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
    )
    t3.add_cooling_fin_heatsink_block(
        a, center=(0.0, 0.22, 1.48), width=0.84, depth=0.08, height=0.36, fin_count=14,
        rot=(0.0, 0.0, math.pi), fin_mat="gunmetal", base_mat="dark", pipe_mat="copper", clamp_mat="chrome",
    )


# ===========================================================================
# PART 8: `mk_pipe_bundle_4m` (Pipe Bundle / Wall Mechanical Manifold) -> 4 VARIANTS
# ===========================================================================
def build_pipe_bundle_core_luxury(b: VariantBuilderW2) -> None:
    """Ceramic Conduit Fascia (Tier-3): Swept pearl-ceramic architectural soffit shroud w/ opaque obsidian mullions & gleaming gold optical tubes (ZERO glass!)."""
    # Keep inner parallel pipes (remapped to gleaming gold & chrome!), strip raw industrial valves, hose & rear steel backplates
    b.include_part(
        mk.build_mk_pipe_bundle_4m,
        strip_boxes=[((-2.1, -0.5, -0.6), (2.1, 0.4, 0.6), {"mk_accent_red", "mk_upholstery", "mk_steel_dark"})],
        mat_remap={
            **REMAP_LUXURY,
            "mk_armor_hull": "mkv_brushed_gold",
            "mk_accent_blue": "mk_chrome",
            "mk_accent_paint": "mkv_brushed_gold",
            "mk_gunmetal": "mkv_dark_marble",
        },
    )
    L = 4.00
    # Sculpted aerodynamic white-ceramic architectural soffit shroud wrapping top, bottom & end-caps!
    top_yz = [(0.26, 0.24), (-0.34, 0.24), (-0.42, 0.36), (-0.32, 0.54), (0.26, 0.54)]
    bot_yz = [(0.26, -0.54), (-0.32, -0.54), (-0.42, -0.38), (-0.34, -0.28), (0.26, -0.28)]
    b.extrude_poly(top_yz, L, axis="X", center=(0.0, 0.0, 0.0), mat="mkv_white_ceramic", bucket="plate")
    b.extrude_poly(bot_yz, L, axis="X", center=(0.0, 0.0, 0.0), mat="mkv_white_ceramic", bucket="plate")
    for ex in (-1.92, -0.68, 0.68, 1.92):
        b.chamfer_box((ex, -0.06, 0.0), (0.16, 0.68, 1.08), cut=0.05, mat="mkv_white_ceramic", bucket="plate", axis="X")
        b.box((ex, -0.41, 0.0), (0.045, 0.032, 0.94), "mkv_brushed_gold", bucket="fine")
    # Opaque dark-anodized obsidian architectural inspection fascia + brushed-gold mullions (ZERO translucent glass!)
    b.box((0.0, -0.35, -0.02), (L - 0.30, 0.024, 0.54), "mkv_obsidian_glaze", bucket="mech")
    for mx in (-1.30, 0.0, 1.30):
        b.chamfer_box((mx, -0.37, -0.02), (0.042, 0.030, 0.54), cut=0.008, mat="mkv_brushed_gold", bucket="fine")
    # Continuous brushed-gold horizontal fascia rails + indirect teal & warm light coves!
    b.chamfer_box((0.0, -0.41, 0.38), (L - 0.06, 0.045, 0.055), cut=0.012, mat="mkv_brushed_gold", bucket="fine", axis="X")
    b.chamfer_box((0.0, -0.41, -0.40), (L - 0.06, 0.045, 0.055), cut=0.012, mat="mkv_brushed_gold", bucket="fine", axis="X")
    b.box((0.0, -0.36, 0.25), (L - 0.26, 0.024, 0.026), "mkv_emissive_teal", bucket="raw")
    b.box((0.0, -0.36, -0.29), (L - 0.26, 0.024, 0.026), "mk_emissive_warm", bucket="raw")

    # Wave 6I Tier-3 Core Luxury Detailing (strictly within [-2.00..2.00, -0.43..0.30, -0.54..0.54])
    a = t3.Tier3Adapter(b, palette=mkv._MKV_T3_PALETTE_LUXURY)
    for lx in (-1.30, 1.30):
        t3.add_angled_louver_vent_grille(
            a, center=(lx, -0.36, -0.02), width=0.88, height=0.38, depth=0.045,
            blade_count=6, angle_deg=24.0, frame_mat="gunmetal", blade_mat="brass", plenum_mat="dark",
        )
    t3.add_rivet_seam_strip(
        a, p0=(-1.88, -0.38, 0.46), p1=(1.88, -0.38, 0.46),
        width=0.044, thick=0.008, pitch=0.16, up=(0.0, -1.0, 0.0),
        strip_mat="brass", groove_mat="dark", rivet_mat="chrome",
    )
    t3.add_compression_latch_handle(
        a, center=(-0.68, -0.38, 0.0), width=0.12, height=0.16, depth=0.032,
        housing_mat="dark", paddle_mat="brass", pin_mat="chrome",
    )
    t3.add_keypad_access_terminal(
        a, center=(0.68, -0.38, 0.0), width=0.12, height=0.18, depth=0.032,
        housing_mat="gunmetal", recess_mat="dark", key_mat="ceramic", scan_mat="emi_cyan", status_mat="emi_warm",
    )
    t3.add_cable_gland_junction_box(
        a, center=(0.0, 0.22, 0.0), width=0.26, height=0.20, depth=0.075, glands_bottom=3, glands_side=1,
        rot=(0.0, 0.0, math.pi), box_mat="frame", lid_mat="gunmetal", led_mat="emi_cyan",
    )


def build_pipe_bundle_military_heavy(b: VariantBuilderW2) -> None:
    """Armored Ballistic Conduit: Sloped olive-drab ERA blast-shield cowlings, standoff steel cage, clevis lugs & strobe."""
    b.include_part(mk.build_mk_pipe_bundle_4m, mat_remap=REMAP_MILITARY)
    # 3 heavy sloped olive-drab ERA ballistic armor shield cowlings protecting the pipe manifold!
    for cx in (-1.28, 0.0, 1.28):
        b.reactive_armor_brick((cx, -0.34, 0.04), (1.06, 0.22, 0.78), tilt_x_deg=14.0,
                               mat="mkv_olive_armor", frame_mat="mkv_blast_steel")
    # Heavy bolted top & bottom blast-steel armor brow flanges + protective longitudinal steel guard bars!
    for sz in (-0.46, 0.48):
        b.chamfer_box((0.0, -0.08, sz), (4.00, 0.68, 0.14), cut=0.035, mat="mkv_blast_steel", bucket="heavy", axis="X")
        b.tube((-1.94, -0.46, sz), (1.94, -0.46, sz), 0.022, "mkv_blast_steel", segs=10, bucket="smooth")
    for sx in (-1.86, -0.64, 0.64, 1.86):
        b.tube((sx, -0.46, -0.46), (sx, -0.46, 0.48), 0.022, "mkv_blast_steel", segs=8, bucket="smooth")
    # Top tactical pressure strobe + end forged tie-down clevis lugs!
    b.tactical_strobe((1.62, -0.26, 0.55), scale=0.88)
    for sx in (-1.78, 1.78):
        b.clevis_yoke((sx, -0.42, 0.02), rot=(math.pi * 0.5, 0.0, 0.0), width=0.22, depth=0.16, pin_r=0.026, mat="mkv_blast_steel")

    # Wave 6I Tier-3 Military Heavy Detailing (strictly within [-2.00..2.00, -0.60..0.30, -0.57..0.76])
    a = t3.Tier3Adapter(b, palette=mkv._MKV_T3_PALETTE_MILITARY)
    for sx in (-0.64, 0.64):
        t3.add_rotary_handwheel_valve(
            a, center=(sx, -0.44, 0.04), radius=0.10, spokes=5, stem_h=0.11,
            rot=(0.0, math.pi * 0.5, 0.0), wheel_mat="accent_red", body_mat="hull", stem_mat="chrome",
        )
    t3.add_flanged_pipe_elbow_manifold(
        a, center=(-0.64, -0.44, 0.34), pipe_r=0.044, bend_r=0.10, angle_deg=90.0, bolt_count=6,
        pipe_mat="brass", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    t3.add_rivet_seam_strip(
        a, p0=(-1.88, -0.40, 0.48), p1=(1.88, -0.40, 0.48),
        width=0.046, thick=0.010, pitch=0.16, up=(0.0, -1.0, 0.0),
        strip_mat="gunmetal", groove_mat="dark", rivet_mat="chrome",
    )
    t3.add_cable_gland_junction_box(
        a, center=(0.0, 0.22, 0.0), width=0.26, height=0.20, depth=0.075, glands_bottom=3, glands_side=1,
        rot=(0.0, 0.0, math.pi), box_mat="frame", lid_mat="gunmetal", led_mat="emi_red",
    )


def build_pipe_bundle_frontier_salvage(b: VariantBuilderW2) -> None:
    """Jury-Rigged Salvage Pipes: Stripped center saddle, corrugated rust leak sleeves, wild bypass hoses, rag & lantern."""
    # Surgically strip center saddle & dent lower pipes!
    b.include_part(
        mk.build_mk_pipe_bundle_4m,
        strip_boxes=[((-0.30, -0.25, -0.55), (0.30, 0.35, 0.55), {"mk_steel_dark", "mk_steel_frame"})],
        dent_boxes=[((-1.95, -0.35, -0.50), (1.95, 0.15, 0.45), 0.022, 89)],
        mat_remap=REMAP_SALVAGE,
    )
    # Bolted 3D corrugated rust & faded-teal scrap repair sleeves clamped over leaking pipe splices!
    b.corrugated_sheet((-0.72, -0.24, 0.12), 0.86, 0.64, amp=0.022, ridges=7, mat="mkv_corrugated_rust", rot=(0.06, 0.04, 0.0), warp=0.016)
    b.corrugated_sheet((+0.88, -0.22, -0.06), 0.78, 0.56, amp=0.020, ridges=6, mat="mkv_scrap_teal", rot=(-0.05, -0.06, 0.0), warp=0.015, horizontal=True)
    # Wild sagging Bezier bypass hoses looping underneath the manifold!
    b.bezier_hose((-1.52, -0.12, -0.32), (-0.75, -0.48, -0.92), (0.35, -0.44, -0.88), (1.28, -0.14, -0.08),
                  radius=0.028, segs=24, mat="mk_upholstery", clamp_mat="mkv_corrugated_rust", n_clamps=2)
    b.bezier_hose((-1.18, -0.18, 0.24), (-0.28, -0.54, -0.56), (0.68, -0.52, -0.62), (1.64, -0.16, -0.34),
                  radius=0.018, segs=22, mat="mkv_ind_pipe_orange", clamp_mat="mk_gunmetal", n_clamps=2)
    # Draped ochre canvas heat-rag tarp over left flange cluster + dangling glowing amber cage lantern!
    b.draped_tarp((-1.92, 0.12, 0.44), (-0.98, 0.12, 0.42), (-1.02, -0.42, -0.10), (-1.88, -0.44, -0.14),
                  sag=0.09, folds=4, mat="mkv_tarp_ochre", nx=10, ny=8)
    b.cage_lantern((1.36, -0.36, -0.68), scale=1.02, cord_top=(1.36, -0.36, -0.32))

    # Wave 6I Tier-3 Frontier Salvage Detailing (strictly within [-2.00..2.00, -0.51..0.30, -0.86..0.51])
    a = t3.Tier3Adapter(b, palette=mkv._MKV_T3_PALETTE_SALVAGE)
    t3.add_rotary_handwheel_valve(
        a, center=(0.04, -0.26, 0.14), radius=0.11, spokes=5, stem_h=0.11,
        rot=(0.0, math.pi * 0.5, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
    )
    t3.add_flanged_pipe_elbow_manifold(
        a, center=(0.04, -0.28, -0.22), pipe_r=0.046, bend_r=0.10, angle_deg=90.0, bolt_count=6,
        pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    t3.add_braided_hose_loom(
        a, p0=(-1.42, -0.24, 0.12), p1=(-0.48, -0.44, -0.36), p2=(0.48, -0.44, -0.32), p3=(1.42, -0.24, 0.10),
        radius=0.015, strands=3, segs=20, ring_segs=10, n_clamps=3,
        hose_mat="rubber", braid_mat="frame", clamp_mat="gunmetal", accent_mat="copper",
    )
    t3.add_cable_gland_junction_box(
        a, center=(-0.02, 0.20, 0.08), width=0.26, height=0.20, depth=0.075, glands_bottom=3, glands_side=1,
        rot=(0.0, 0.0, math.pi), box_mat="frame", lid_mat="accent", led_mat="emi_amber",
    )
    t3.add_recessed_hex_bolt_plate(
        a, center=(1.54, -0.22, 0.08), width=0.34, height=0.26, thick=0.014, cols=2, rows=2,
        rot=(math.pi * 0.5, 0.0, 0.0), plate_mat="frame", bolt_mat="chrome", recess_mat="dark",
    )


def build_pipe_bundle_industrial_heavy(b: VariantBuilderW2) -> None:
    """Smelter Thermal Header: Kitbashed glowing thermal radiator, 4th orange steam riser, dual valves, hazard rail & pad-eyes."""
    b.include_part(mk.build_mk_pipe_bundle_4m, mat_remap=REMAP_INDUSTRIAL)
    # KITBASH: Glowing orange `mk_radiator_fin_bank` thermal heat-exchanger core piggybacked on upper-right!
    b.include_part(
        mk.build_mk_radiator_fin_bank,
        loc=(0.94, 0.04, 0.40),
        scale=(0.54, 0.38, 0.34),
        mat_remap={"mk_armor_hull": "mkv_ind_cast"},
    )
    # 4th heavy high-pressure orange steam bypass pipe arching over top left + extra red shutoff handwheel & gauges!
    steam_pts = [
        Vector((-1.82, -0.02, 0.26)),
        Vector((-1.62, -0.12, 0.72)),
        Vector((-0.34, -0.12, 0.72)),
        Vector((-0.14, -0.02, 0.26)),
    ]
    b.sweep_polyline(steam_pts, radius=0.088, ring_segs=16, mat="mkv_ind_pipe_orange", bucket="smooth")
    b.flange_joint((-0.98, -0.12, 0.72), (0.0, math.pi * 0.5, 0.0), 0.088, mat="mk_gunmetal", bolt_count=8)
    b.handwheel_valve((-0.98, -0.24, 0.72), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.14, mat="mk_accent_red")
    b.pressure_gauge((-0.58, -0.22, 0.84), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.056, glow_mat="mk_emissive_amber")
    # Full-length yellow/black alternating hazard bumper crash-guard bar cantilevered in front of pipes!
    b.hazard_bumper((-1.96, -0.48, -0.28), (1.96, -0.48, -0.28), radius=0.042, segments=11)
    for gx in (-1.88, 0.0, 1.88):
        b.tube((gx, 0.16, -0.28), (gx, -0.48, -0.28), 0.030, "mk_gunmetal", segs=8, bucket="smooth")
    # Heavy welded crane lifting pad-eyes on upper header!
    for px in (-1.52, 1.52):
        b.lifting_padeye((px, 0.02, 0.42), scale=0.95)

    # Wave 6I Tier-3 Industrial Heavy Detailing (strictly within [-2.00..2.00, -0.52..0.30, -0.57..1.16])
    a = t3.Tier3Adapter(b, palette=mkv._MKV_T3_PALETTE_INDUSTRIAL)
    for vx in (-1.28, 1.28):
        t3.add_rotary_handwheel_valve(
            a, center=(vx, -0.34, 0.04), radius=0.12, spokes=5, stem_h=0.11,
            rot=(0.0, math.pi * 0.5, 0.0), wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome",
        )
    t3.add_flanged_pipe_elbow_manifold(
        a, center=(0.0, -0.36, 0.08), pipe_r=0.052, bend_r=0.10, angle_deg=90.0, bolt_count=6,
        pipe_mat="brass", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    t3.add_flanged_pipe_elbow_manifold(
        a, center=(-1.56, -0.14, 0.52), pipe_r=0.052, bend_r=0.14, angle_deg=90.0, bolt_count=6,
        pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    t3.add_cable_gland_junction_box(
        a, center=(0.0, 0.22, -0.02), width=0.28, height=0.22, depth=0.08, glands_bottom=4, glands_side=1,
        rot=(0.0, 0.0, math.pi), box_mat="frame", lid_mat="hull", led_mat="emi_amber",
    )


# ===========================================================================
# COMPLETE WAVE 2 32-VARIANT REGISTRY (`8 NEW Base Parts x 4 Cultures`)
# ===========================================================================
VARIANT_CATALOG_W2: list[dict[str, Any]] = [
    # 1. mk_corner_bumper_4m
    {"id": "mk_corner_bumper_4m__core_luxury",      "base_id": "mk_corner_bumper_4m",    "culture": "core_luxury",      "title": "Fluted Ceramic Column",  "builder": build_corner_pillar_core_luxury},
    {"id": "mk_corner_bumper_4m__military_heavy",   "base_id": "mk_corner_bumper_4m",    "culture": "military_heavy",   "title": "ERA Corner Bastion",     "builder": build_corner_pillar_military_heavy},
    {"id": "mk_corner_bumper_4m__frontier_salvage", "base_id": "mk_corner_bumper_4m",    "culture": "frontier_salvage", "title": "Scrap-Banded Pillar",    "builder": build_corner_pillar_frontier_salvage},
    {"id": "mk_corner_bumper_4m__industrial_heavy", "base_id": "mk_corner_bumper_4m",    "culture": "industrial_heavy", "title": "Pipe-Riser Pillar",      "builder": build_corner_pillar_industrial_heavy},
    # 2. mk_stair_flight_4m
    {"id": "mk_stair_flight_4m__core_luxury",       "base_id": "mk_stair_flight_4m",     "culture": "core_luxury",      "title": "Floating Glass Stair",   "builder": build_stair_core_luxury},
    {"id": "mk_stair_flight_4m__military_heavy",    "base_id": "mk_stair_flight_4m",     "culture": "military_heavy",   "title": "Armored Tactical Stair", "builder": build_stair_military_heavy},
    {"id": "mk_stair_flight_4m__frontier_salvage",  "base_id": "mk_stair_flight_4m",     "culture": "frontier_salvage", "title": "Jury-Rigged Stair",      "builder": build_stair_frontier_salvage},
    {"id": "mk_stair_flight_4m__industrial_heavy",  "base_id": "mk_stair_flight_4m",     "culture": "industrial_heavy", "title": "Caged Pipe Stair",       "builder": build_stair_industrial_heavy},
    # 3. mk_catwalk_grate_4m
    {"id": "mk_catwalk_grate_4m__core_luxury",      "base_id": "mk_catwalk_grate_4m",    "culture": "core_luxury",      "title": "Glass Mezzanine Bridge", "builder": build_catwalk_core_luxury},
    {"id": "mk_catwalk_grate_4m__military_heavy",   "base_id": "mk_catwalk_grate_4m",    "culture": "military_heavy",   "title": "Armored Firing Deck",    "builder": build_catwalk_military_heavy},
    {"id": "mk_catwalk_grate_4m__frontier_salvage", "base_id": "mk_catwalk_grate_4m",    "culture": "frontier_salvage", "title": "Bazaar Plank Catwalk",   "builder": build_catwalk_frontier_salvage},
    {"id": "mk_catwalk_grate_4m__industrial_heavy", "base_id": "mk_catwalk_grate_4m",    "culture": "industrial_heavy", "title": "Pipe-Sling Deck",        "builder": build_catwalk_industrial_heavy},
    # 4. mk_hvac_louver_bay_4m
    {"id": "mk_hvac_louver_bay_4m__core_luxury",      "base_id": "mk_hvac_louver_bay_4m", "culture": "core_luxury",      "title": "Ceramic Acoustic Vent",  "builder": build_hvac_core_luxury},
    {"id": "mk_hvac_louver_bay_4m__military_heavy",   "base_id": "mk_hvac_louver_bay_4m", "culture": "military_heavy",   "title": "Armored Blast Baffle",   "builder": build_hvac_military_heavy},
    {"id": "mk_hvac_louver_bay_4m__frontier_salvage", "base_id": "mk_hvac_louver_bay_4m", "culture": "frontier_salvage", "title": "Exposed-Fan Salvage",    "builder": build_hvac_frontier_salvage},
    {"id": "mk_hvac_louver_bay_4m__industrial_heavy", "base_id": "mk_hvac_louver_bay_4m", "culture": "industrial_heavy", "title": "Twin-Stack Smelter",     "builder": build_hvac_industrial_heavy},
    # 5. mk_int_holo_pedestal
    {"id": "mk_int_holo_pedestal__core_luxury",      "base_id": "mk_int_holo_pedestal",  "culture": "core_luxury",      "title": "Atrium Astrolabe",       "builder": build_holo_pedestal_core_luxury},
    {"id": "mk_int_holo_pedestal__military_heavy",   "base_id": "mk_int_holo_pedestal",  "culture": "military_heavy",   "title": "War-Room Holo-Table",    "builder": build_holo_pedestal_military_heavy},
    {"id": "mk_int_holo_pedestal__frontier_salvage", "base_id": "mk_int_holo_pedestal",  "culture": "frontier_salvage", "title": "Salvaged Bounty Table",  "builder": build_holo_pedestal_frontier_salvage},
    {"id": "mk_int_holo_pedestal__industrial_heavy", "base_id": "mk_int_holo_pedestal",  "culture": "industrial_heavy", "title": "Caged Refinery Plinth",  "builder": build_holo_pedestal_industrial_heavy},
    # 6. mk_int_ergo_chair
    {"id": "mk_int_ergo_chair__core_luxury",      "base_id": "mk_int_ergo_chair",     "culture": "core_luxury",      "title": "Executive Lounge Chair", "builder": build_chair_core_luxury},
    {"id": "mk_int_ergo_chair__military_heavy",   "base_id": "mk_int_ergo_chair",     "culture": "military_heavy",   "title": "Armored Gunnery Seat",   "builder": build_chair_military_heavy},
    {"id": "mk_int_ergo_chair__frontier_salvage", "base_id": "mk_int_ergo_chair",     "culture": "frontier_salvage", "title": "Patched Mechanic Chair", "builder": build_chair_frontier_salvage},
    {"id": "mk_int_ergo_chair__industrial_heavy", "base_id": "mk_int_ergo_chair",     "culture": "industrial_heavy", "title": "Gantry Operator Seat",   "builder": build_chair_industrial_heavy},
    # 7. mk_int_wall_cabinet
    {"id": "mk_int_wall_cabinet__core_luxury",      "base_id": "mk_int_wall_cabinet",   "culture": "core_luxury",      "title": "Diplomatic Vault",       "builder": build_cabinet_core_luxury},
    {"id": "mk_int_wall_cabinet__military_heavy",   "base_id": "mk_int_wall_cabinet",   "culture": "military_heavy",   "title": "Ordnance Locker+Cases",  "builder": build_cabinet_military_heavy},
    {"id": "mk_int_wall_cabinet__frontier_salvage", "base_id": "mk_int_wall_cabinet",   "culture": "frontier_salvage", "title": "Salvage Locker+Bins",    "builder": build_cabinet_frontier_salvage},
    {"id": "mk_int_wall_cabinet__industrial_heavy", "base_id": "mk_int_wall_cabinet",   "culture": "industrial_heavy", "title": "HazMat Cylinder Cage",   "builder": build_cabinet_industrial_heavy},
    # 8. mk_pipe_bundle_4m
    {"id": "mk_pipe_bundle_4m__core_luxury",      "base_id": "mk_pipe_bundle_4m",     "culture": "core_luxury",      "title": "Ceramic Conduit Fascia", "builder": build_pipe_bundle_core_luxury},
    {"id": "mk_pipe_bundle_4m__military_heavy",   "base_id": "mk_pipe_bundle_4m",     "culture": "military_heavy",   "title": "Armored Conduit Shroud", "builder": build_pipe_bundle_military_heavy},
    {"id": "mk_pipe_bundle_4m__frontier_salvage", "base_id": "mk_pipe_bundle_4m",     "culture": "frontier_salvage", "title": "Jury-Rigged Pipe Run",   "builder": build_pipe_bundle_frontier_salvage},
    {"id": "mk_pipe_bundle_4m__industrial_heavy", "base_id": "mk_pipe_bundle_4m",     "culture": "industrial_heavy", "title": "Smelter Thermal Header", "builder": build_pipe_bundle_industrial_heavy},
]

VARIANT_W2_BY_ID: dict[str, dict[str, Any]] = {spec["id"]: spec for spec in VARIANT_CATALOG_W2}


def variant_id(base_id: str, culture: str) -> str:
    return f"{base_id}__{culture}"


def build_variant_w2_kit_cache(
    *,
    export_dir: str | None = None,
    include_bases: bool = True,
    extra_base_ids: list[str] | None = None,
    part_ids: list[str] | None = None,
    verbose: bool = True,
) -> tuple[dict[str, bpy.types.Mesh], dict[str, dict[str, bpy.types.Material]], dict[str, Any]]:
    """Builds and caches the 8 NEW Wave 2 base parts + 32 culture-variant Mesh datablocks."""
    wanted = set(part_ids) if part_ids else None
    active_specs = [s for s in VARIANT_CATALOG_W2 if wanted is None or s["id"] in wanted]
    needed_cultures = {s["culture"] for s in active_specs}
    culture_mats: dict[str, dict[str, bpy.types.Material]] = {
        **({"studio": build_variant_materials_w2("studio")} if include_bases else {}),
        **{c: build_variant_materials_w2(c) for c in CULTURES if wanted is None or c in needed_cultures},
    }

    cache: dict[str, bpy.types.Mesh] = {}
    base_stats: dict[str, dict[str, Any]] = {}

    if include_bases:
        ids_to_build = list(BASE_PART_IDS_W2)
        for pid in (extra_base_ids or []):
            if pid not in ids_to_build:
                ids_to_build.append(pid)
        base_cache = mk.build_micro_kit_cache(
            culture_mats["studio"], part_ids=ids_to_build, export_dir=None, verbose=False,
        )
        for pid, mesh in base_cache.items():
            cache[pid] = mesh
            tris = mk._mesh_tri_count(mesh)
            bmin, bmax = mk._mesh_bounds(mesh)
            base_stats[pid] = {
                "tris": tris,
                "verts": len(mesh.vertices),
                "size_m": [round(bmax[i] - bmin[i], 4) for i in range(3)],
            }
            if verbose:
                print(f"[micro_kit_variants_w2] BASE {pid:26s} | {tris:6,d} tris", flush=True)

    if export_dir:
        os.makedirs(export_dir, exist_ok=True)

    manifest_variants: list[dict[str, Any]] = []
    total_variant_tris = 0

    for idx, spec in enumerate(active_specs, 1):
        vid = spec["id"]
        culture = spec["culture"]
        mats = culture_mats[culture]
        vb = VariantBuilderW2(vid)
        spec["builder"](vb)
        mesh = vb.finish(mats)
        cache[vid] = mesh

        tris = mk._mesh_tri_count(mesh)
        verts = len(mesh.vertices)
        bmin, bmax = mk._mesh_bounds(mesh)
        size = [round(bmax[i] - bmin[i], 4) for i in range(3)]
        slot_keys = json.loads(mesh.get("mk_slot_keys", "[]"))
        total_variant_tris += tris

        if export_dir:
            tmp_obj = bpy.data.objects.new(vid, mesh)
            bpy.context.scene.collection.objects.link(tmp_obj)
            glb_path = os.path.join(export_dir, f"{vid}.glb")
            export_glb(tmp_obj, glb_path)
            bpy.data.objects.remove(tmp_obj, do_unlink=True)

        base_t = base_stats.get(spec["base_id"], {}).get("tris", 0)
        delta_t = tris - base_t if base_t else 0
        manifest_variants.append({
            "index": idx,
            "id": vid,
            "base_id": spec["base_id"],
            "culture": culture,
            "title": spec["title"],
            "tris": tris,
            "base_tris": base_t,
            "delta_tris": delta_t,
            "verts": verts,
            "bounds_min": bmin,
            "bounds_max": bmax,
            "size_m": size,
            "materials": slot_keys,
            "glb": f"{vid}.glb" if export_dir else None,
        })
        if verbose:
            print(
                f"[micro_kit_variants_w2] ({idx:02d}/{len(VARIANT_CATALOG_W2):02d}) {vid:44s} | "
                f"{tris:6,d} tris (delta {delta_t:+6,d}) | {size[0]:.2f}x{size[1]:.2f}x{size[2]:.2f}m",
                flush=True,
            )

    manifest = {
        "library": "SpaceGame_MicroKit_VariantFactory_Wave2",
        "version": "2.0",
        "base_part_count": len(BASE_PART_IDS_W2),
        "culture_count": len(CULTURES),
        "variant_count": len(manifest_variants),
        "total_variant_tris": total_variant_tris,
        "avg_tris_per_variant": round(total_variant_tris / max(1, len(manifest_variants)), 1),
        "cultures": CULTURES,
        "base_parts": base_stats,
        "variants": manifest_variants,
    }

    if export_dir:
        mpath = os.path.join(export_dir, "micro_kit_variants_w2_manifest.json")
        with open(mpath, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
        if verbose:
            print(
                f"[micro_kit_variants_w2] Manifest written: {mpath} "
                f"({len(manifest_variants)} variants, {total_variant_tris:,d} total unique tris)",
                flush=True,
            )

    return cache, culture_mats, manifest
