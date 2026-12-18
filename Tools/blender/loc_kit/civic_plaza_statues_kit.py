"""SpaceGame Tier-3 Civic Plaza & Pocket-Park Hero Statues Kit (`civic_plaza_statues_kit.py`).

Builds and exports **3 AAA Tier-3 Nanite centerpiece plaza monuments & statues**
(`statue_*` prefix, 100% opaque PBR materials, ZERO translucent glass, flush `z_min == 0.0`
stepped plinth bases, paired `_c.glb` simple collision meshes) into:
    `SourceAssets/generated/loc_kit/civic_plaza_statues_kit/`

3 Canonical `statue_*` Hero Monuments:
  1. `statue_meridian_navigator_monument_6m` (~4.2 x 4.2 x 6.2 m)
     - Octagonal tiered limestone & dark-granite plinth with brass inscription plaques,
       stepped seating rim, warm architectural uplight collar, and a sculpted patinated-bronze
       sci-fi Navigator figure holding interlocking gilded celestial orbital rings.
  2. `statue_concord_founder_obelisk_7m` (~3.8 x 3.8 x 7.2 m)
     - Stepped granite & travertine civic pedestal with cardinal bronze plaques, a tapered
       fluted granite obelisk shaft with inlaid vertical bronze ribs, and a sculpted twin-wing
       Concord crest flanking a gilded faceted pyramidion crown.
  3. `statue_kharis_waterbearer_fountain_5m` (~4.6 x 4.6 x 5.2 m)
     - Carved desert sandstone stepped octagonal basin with corner pilasters, brass pouring
       spouts, opaque sunlit mineral-basin surface, and a sculpted bronze Desert Waterbearer
       holding a tilted amphora framed by a bronze equatorial sun-dial & gnomon blade.

Export on GPU / Blender 5.x:
    blender --background --python Tools/blender/loc_kit/civic_plaza_statues_kit.py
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

try:
    import bmesh
    import bpy
    from mathutils import Euler, Matrix, Vector

    from loc_kit import micro_kit as mk
    from loc_kit import micro_kit_frontier as mkf
    from loc_kit import pbr_materials as pbr
    from loc_kit.geom import PROJECT, export_glb

    _HAS_BLENDER = True
except ImportError:
    bmesh = None  # type: ignore[assignment]
    bpy = None  # type: ignore[assignment]
    Euler = Matrix = Vector = None  # type: ignore[assignment]
    mk = mkf = pbr = None  # type: ignore[assignment]
    PROJECT = os.path.abspath(os.path.join(_THIS_DIR, "..", "..", ".."))
    export_glb = None  # type: ignore[assignment]
    _HAS_BLENDER = False

STATUE_KIT_OUT_DIR = os.path.join(
    PROJECT, "SourceAssets", "generated", "loc_kit", "civic_plaza_statues_kit"
)
STATUE_KIT_UE_FOLDER = "/Game/Art/Modular/civic_plaza_statues_kit"

# ===========================================================================
# 1. Canonical 100% Opaque Material Slots (Zero Glass / Zero Non-Nanite)
# ===========================================================================
STATUE_SLOTS: list[str] = [
    "cps_limestone_carved",     # Warm honed civic limestone steps & plinth blocks
    "cps_granite_dark",         # Deep charcoal-slate granite pedestal & trim collars
    "cps_travertine_cream",     # Pale veined travertine drum & recessed plinth panels
    "cps_sandstone_carved",     # Warm desert Kharis carved sandstone basin & altar
    "cps_adobe_plaster",        # Sun-baked desert plaster inner steps & mortar bands
    "cps_bronze_patina",        # Sculpted aged dark bronze statue body & drapery
    "cps_bronze_verdigris",     # Subtle weathered verdigris bronze crevices & cloak folds
    "cps_gilded_brass",         # Polished champagne-gold orbital rings, wing crests & plaques
    "cps_copper_oxidized",      # Warm hammered copper amphora, spouts & inlays
    "cps_basin_mineral_teal",   # Opaque sunlit turquoise-mineral basin inlay (Nanite-safe!)
    "cps_dark_recess",          # Deep matte shadow cavity & inscription grooves
    "cps_warm_uplight_emi",     # Warm 3000K architectural plinth uplight & star-core glow
    "cps_desert_amber_emi",     # Warm 2500K desert sun-dial lantern glow
]
STATUE_SLOT_IDX: dict[str, int] = {name: i for i, name in enumerate(STATUE_SLOTS)}

STATUE_BUCKETS: dict[str, tuple[float, int, float]] = {
    "heavy":  (0.018, 2, 26.0),   # Tiered stone plinth blocks, obelisk shaft, sandstone basin
    "plate":  (0.008, 2, 26.0),   # Brass plaques, wing vanes, collars, spouts
    "mech":   (0.004, 1, 28.0),   # Orbital rings, degree ticks, fasteners, fillets
    "fine":   (0.002, 1, 32.0),   # Micro trim beads & bolts
    "smooth": (0.0,   0, 56.0),   # Organic sculpted drapery, bronze figure, amphora, spheres
    "raw":    (0.0,   0, 32.0),
}


def build_statue_materials(twilight: bool = False) -> dict[str, Any]:
    """Builds 100% opaque Nanite-ready PBR materials for the Civic Plaza Statues Kit."""
    if not _HAS_BLENDER:
        raise RuntimeError("build_statue_materials() requires Blender (bpy).")
    em_mult = 1.65 if twilight else 1.0
    pfx = "cps"
    mats: dict[str, Any] = {
        "cps_limestone_carved": pbr.get_layered_material(
            f"{pfx}_limestone_carved", "sandstone_block",
            tint=(0.76, 0.72, 0.65), climate="temperate", climate_amount=0.18,
            wealth=0.82, wear=0.28, uv_scale=0.45, triplanar=True,
            rough_bias=0.06, metallic_override=0.0, bump_strength=0.62,
        ),
        "cps_granite_dark": pbr.get_layered_material(
            f"{pfx}_granite_dark", "concrete_brutalist",
            tint=(0.24, 0.25, 0.27), climate="temperate", climate_amount=0.16,
            wealth=0.80, wear=0.30, uv_scale=0.52, triplanar=True,
            rough_bias=-0.04, metallic_override=0.04, bump_strength=0.68,
        ),
        "cps_travertine_cream": pbr.get_layered_material(
            f"{pfx}_travertine_cream", "sandstone_block",
            tint=(0.84, 0.79, 0.70), climate="temperate", climate_amount=0.14,
            wealth=0.88, wear=0.22, uv_scale=0.48, triplanar=True,
            rough_bias=0.02, metallic_override=0.0, bump_strength=0.52,
        ),
        "cps_sandstone_carved": pbr.get_layered_material(
            f"{pfx}_sandstone_carved", "sandstone_block",
            tint=(0.74, 0.59, 0.42), climate="arid", climate_amount=0.42,
            wealth=0.42, wear=0.62, uv_scale=0.44, triplanar=True,
            rough_bias=0.08, metallic_override=0.0, bump_strength=0.92,
        ),
        "cps_adobe_plaster": pbr.get_layered_material(
            f"{pfx}_adobe_plaster", "adobe_plaster",
            tint=(0.78, 0.65, 0.49), climate="arid", climate_amount=0.40,
            wealth=0.36, wear=0.66, uv_scale=0.40, triplanar=True,
            rough_bias=0.12, metallic_override=0.0, bump_strength=0.86,
        ),
        "cps_bronze_patina": pbr.get_layered_material(
            f"{pfx}_bronze_patina", "brushed_titanium",
            tint=(0.34, 0.26, 0.17), climate="temperate", climate_amount=0.22,
            wealth=0.84, wear=0.44, uv_scale=0.72, triplanar=True,
            rough_bias=0.02, metallic_override=0.88, bump_strength=0.42,
        ),
        "cps_bronze_verdigris": pbr.get_layered_material(
            f"{pfx}_bronze_verdigris", "brushed_titanium",
            tint=(0.24, 0.36, 0.31), climate="temperate", climate_amount=0.34,
            wealth=0.76, wear=0.56, uv_scale=0.80, triplanar=True,
            rough_bias=0.10, metallic_override=0.62, bump_strength=0.54,
        ),
        "cps_gilded_brass": pbr.get_layered_material(
            f"{pfx}_gilded_brass", "brushed_titanium",
            tint=(0.86, 0.68, 0.30), climate="temperate", climate_amount=0.10,
            wealth=0.94, wear=0.18, uv_scale=0.85, triplanar=True,
            rough_bias=-0.12, metallic_override=0.95, bump_strength=0.24,
        ),
        "cps_copper_oxidized": pbr.get_layered_material(
            f"{pfx}_copper_oxidized", "brushed_titanium",
            tint=(0.68, 0.39, 0.22), climate="arid", climate_amount=0.26,
            wealth=0.62, wear=0.48, uv_scale=0.78, triplanar=True,
            rough_bias=0.0, metallic_override=0.86, bump_strength=0.40,
        ),
        "cps_basin_mineral_teal": pbr.get_layered_material(
            f"{pfx}_basin_mineral_teal", "painted_steel",
            tint=(0.14, 0.44, 0.46), climate="arid", climate_amount=0.14,
            wealth=0.72, wear=0.20, uv_scale=1.15, triplanar=True,
            rough_bias=-0.26, metallic_override=0.08, bump_strength=0.32,
        ),
        "cps_warm_uplight_emi": pbr.get_emissive_material(
            f"{pfx}_warm_uplight_emi", (1.00, 0.86, 0.58), strength=6.8 * em_mult
        ),
        "cps_desert_amber_emi": pbr.get_emissive_material(
            f"{pfx}_desert_amber_emi", (1.00, 0.68, 0.28), strength=6.4 * em_mult
        ),
    }

    dark_rec = bpy.data.materials.get(f"{pfx}_dark_recess")
    if dark_rec is None:
        dark_rec = bpy.data.materials.new(f"{pfx}_dark_recess")
        dark_rec.use_nodes = True
        bsdf = dark_rec.node_tree.nodes.get("Principled BSDF")
        if bsdf is not None:
            bsdf.inputs["Base Color"].default_value = (0.045, 0.042, 0.040, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.92
            pbr._set_input_if_exists(bsdf, "Specular IOR Level", 0.12)
    mats["cps_dark_recess"] = dark_rec
    return mats


# ===========================================================================
# 2. Simple Box Collider + Sculptural Statue Builder
# ===========================================================================
class SimpleBoxCollider:
    """Lightweight collision box recorder (`<part_id>_c.glb`)."""

    def __init__(self, name: str) -> None:
        self.name = f"{name}_c"
        self.boxes: list[tuple[tuple[float, float, float], tuple[float, float, float], tuple[float, float, float]]] = []

    def box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        self.boxes.append((center, size, rot))

    def to_mesh(self) -> Any:
        bm = bmesh.new()
        for center, size, rot in self.boxes:
            m = (
                Matrix.Translation(Vector(center))
                @ (Euler(rot, "XYZ").to_matrix().to_4x4() if rot != (0.0, 0.0, 0.0) else Matrix.Identity(4))
                @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
            )
            bmesh.ops.create_cube(bm, size=1.0, matrix=m)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(self.name)
        bm.to_mesh(mesh)
        bm.free()
        return mesh


def _rot_mat(rot: tuple[float, float, float]) -> Any:
    if rot == (0.0, 0.0, 0.0):
        return Matrix.Identity(4)
    return Euler(rot, "XYZ").to_matrix().to_4x4()


class CivicStatueBuilder(mkf.FrontierMicroBuilder if _HAS_BLENDER else object):  # type: ignore[misc]
    """High-craft architectural & sculptural bmesh builder for plaza statues and monuments."""

    def __init__(self, name: str) -> None:
        if not _HAS_BLENDER:
            raise RuntimeError("CivicStatueBuilder requires Blender (bpy).")
        super().__init__(name)
        self.collider = SimpleBoxCollider(name)

    def _tag(self, faces: Any, mat: str) -> None:
        idx = STATUE_SLOT_IDX[mat]
        for f in faces:
            f.material_index = idx

    def tapered_prism(
        self,
        center_z0: tuple[float, float, float],
        r_bot: float,
        r_top: float,
        height: float,
        mat: str,
        *,
        segs: int = 8,
        bucket: str = "heavy",
        rot_z: float = 0.0,
    ) -> None:
        """Creates a closed tapered N-gon prism seated flush at `center_z0[2]`."""
        bm = self._bm(bucket)
        cx, cy, z0 = center_z0
        m = self.xform @ Matrix.Translation(Vector((cx, cy, z0 + height * 0.5))) @ _rot_mat((0.0, 0.0, rot_z))
        res = bmesh.ops.create_cone(
            bm,
            cap_ends=True,
            cap_tris=False,
            segments=segs,
            radius1=r_bot,
            radius2=r_top,
            depth=height,
            matrix=m,
        )
        verts = set(res["verts"])
        faces = [f for f in bm.faces if all(v in verts for v in f.verts)]
        self._tag(faces, mat)

    def torus_ring(
        self,
        center: tuple[float, float, float],
        major_r: float,
        minor_r: float,
        mat: str,
        *,
        major_segs: int = 48,
        minor_segs: int = 12,
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        bucket: str = "smooth",
        arc_rad: float = 2.0 * math.pi,
    ) -> None:
        """Creates a smooth sculptural torus or partial arc ring (armillary / sun-dial)."""
        bm = self._bm(bucket)
        m = self.xform @ Matrix.Translation(Vector(center)) @ _rot_mat(rot)
        closed = abs(arc_rad - 2.0 * math.pi) < 1e-3
        steps = major_segs if closed else major_segs + 1
        rings: list[list[Any]] = []
        for i in range(steps):
            theta = (arc_rad * i) / major_segs
            ct, st = math.cos(theta), math.sin(theta)
            ring_v = []
            for j in range(minor_segs):
                phi = 2.0 * math.pi * j / minor_segs
                cp, sp = math.cos(phi), math.sin(phi)
                rr = major_r + minor_r * cp
                p = Vector((rr * ct, rr * st, minor_r * sp))
                ring_v.append(bm.verts.new(m @ p))
            rings.append(ring_v)

        faces = []
        n_pairs = major_segs if closed else major_segs
        for i in range(n_pairs):
            r0 = rings[i]
            r1 = rings[(i + 1) % len(rings)]
            for j in range(minor_segs):
                jn = (j + 1) % minor_segs
                try:
                    faces.append(bm.faces.new([r0[j], r1[j], r1[jn], r0[jn]]))
                except ValueError:
                    pass
        if not closed:
            try:
                faces.append(bm.faces.new(list(reversed(rings[0]))))
                faces.append(bm.faces.new(list(rings[-1])))
            except ValueError:
                pass
        self._tag(faces, mat)

    def sculpted_draped_figure(
        self,
        base_z: float,
        height: float,
        body_mat: str = "cps_bronze_patina",
        fold_mat: str = "cps_bronze_verdigris",
        trim_mat: str = "cps_gilded_brass",
        arm_pose: str = "navigator",
    ) -> None:
        """Builds a heroic stylized robed bronze statue figure seated on `base_z`."""
        s = height / 2.65
        # Grounding bronze foot-plinth disc
        self.cylinder((0.0, 0.0, base_z + 0.06 * s), 0.46 * s, 0.12 * s, body_mat, segs=24, bucket="plate")

        # Sculpted fluted lower cloak / drapery column (lathed undulating radius profile)
        bm = self._bm("smooth")
        n_z = 22
        n_a = 28
        cloak_h = 1.48 * s
        grid: list[list[Any]] = []
        for iz in range(n_z + 1):
            t = iz / n_z
            z = base_z + 0.08 * s + t * cloak_h
            # Flared base tapering gracefully toward waist then widening slightly at ribcage
            r_base = (0.42 * (1.0 - t) ** 1.25 + 0.21 * t + 0.04 * math.sin(t * math.pi)) * s
            row = []
            for ia in range(n_a):
                a = 2.0 * math.pi * ia / n_a
                # 7 vertical drapery folds deepening toward the hem
                fold = (1.0 - 0.55 * t) * 0.036 * s * math.sin(7.0 * a + 0.6 * t)
                # Slight forward stride asymmetry
                stride_y = 0.05 * s * (1.0 - t) * math.cos(a)
                rx = (r_base + fold) * 1.06
                ry = (r_base + fold) * 0.86
                p = Vector((rx * math.cos(a), ry * math.sin(a) + stride_y, z))
                row.append(bm.verts.new(self.xform @ p))
            grid.append(row)

        cloak_faces = []
        for iz in range(n_z):
            for ia in range(n_a):
                ian = (ia + 1) % n_a
                try:
                    cloak_faces.append(bm.faces.new([grid[iz][ia], grid[iz][ian], grid[iz + 1][ian], grid[iz + 1][ia]]))
                except ValueError:
                    pass
        try:
            cloak_faces.append(bm.faces.new(list(reversed(grid[0]))))
            cloak_faces.append(bm.faces.new(list(grid[-1])))
        except ValueError:
            pass
        self._tag(cloak_faces, body_mat)

        # Gilded sash / waist belt
        self.torus_ring((0.0, 0.0, base_z + 1.38 * s), 0.24 * s, 0.034 * s, trim_mat, major_segs=28, minor_segs=10)

        # Sculpted heroic torso + armored mantle shoulders
        z_chest = base_z + 1.82 * s
        self.sphere((0.0, 0.0, z_chest), (0.31 * s, 0.22 * s, 0.36 * s), body_mat, u_segs=24, v_segs=16, bucket="smooth")
        self.sphere((-0.31 * s, 0.0, z_chest + 0.17 * s), (0.14 * s, 0.14 * s, 0.12 * s), trim_mat, u_segs=16, v_segs=12, bucket="smooth")
        self.sphere((+0.31 * s, 0.0, z_chest + 0.17 * s), (0.14 * s, 0.14 * s, 0.12 * s), trim_mat, u_segs=16, v_segs=12, bucket="smooth")

        # Draped shoulder cape sweeping behind the figure
        self.tapered_prism((0.0, -0.18 * s, base_z + 0.14 * s), 0.44 * s, 0.24 * s, 1.72 * s, fold_mat, segs=12, bucket="smooth")

        # Neck + stylized noble civic helm / head
        z_head = base_z + 2.34 * s
        self.cylinder((0.0, 0.0, z_head - 0.14 * s), 0.095 * s, 0.16 * s, body_mat, segs=16, bucket="smooth")
        self.sphere((0.0, 0.02 * s, z_head + 0.03 * s), (0.155 * s, 0.185 * s, 0.21 * s), body_mat, u_segs=20, v_segs=16, bucket="smooth")
        # Stylized gilded brow crest / crown band
        self.torus_ring((0.0, 0.02 * s, z_head + 0.08 * s), 0.165 * s, 0.022 * s, trim_mat, major_segs=24, minor_segs=8, rot=(0.12, 0.0, 0.0))

        # Sculpted arms
        if arm_pose == "navigator":
            # Both arms raised forward-upward cradling the orbital astrolabe rings
            for side in (-1.0, 1.0):
                sh = Vector((side * 0.32 * s, 0.02 * s, z_chest + 0.15 * s))
                el = Vector((side * 0.48 * s, 0.24 * s, z_chest + 0.34 * s))
                wr = Vector((side * 0.34 * s, 0.40 * s, z_chest + 0.68 * s))
                self.tube(tuple(sh), tuple(el), 0.078 * s, body_mat, segs=14, bucket="smooth", r1=0.064 * s)
                self.tube(tuple(el), tuple(wr), 0.064 * s, body_mat, segs=14, bucket="smooth", r1=0.048 * s)
                self.sphere(tuple(el), (0.072 * s, 0.072 * s, 0.072 * s), body_mat, u_segs=12, v_segs=8, bucket="smooth")
                self.sphere(tuple(wr), (0.062 * s, 0.062 * s, 0.062 * s), trim_mat, u_segs=12, v_segs=8, bucket="smooth")
        else:
            # Desert waterbearer: cradling tilted copper amphora at shoulder/chest height
            sh_l = Vector((-0.32 * s, 0.02 * s, z_chest + 0.14 * s))
            el_l = Vector((-0.44 * s, 0.20 * s, z_chest - 0.04 * s))
            wr_l = Vector((-0.18 * s, 0.38 * s, z_chest + 0.12 * s))
            sh_r = Vector((+0.32 * s, 0.02 * s, z_chest + 0.14 * s))
            el_r = Vector((+0.46 * s, 0.16 * s, z_chest + 0.24 * s))
            wr_r = Vector((+0.14 * s, 0.34 * s, z_chest + 0.34 * s))
            for a_p, b_p, c_p in ((sh_l, el_l, wr_l), (sh_r, el_r, wr_r)):
                self.tube(tuple(a_p), tuple(b_p), 0.076 * s, body_mat, segs=14, bucket="smooth", r1=0.062 * s)
                self.tube(tuple(b_p), tuple(c_p), 0.062 * s, body_mat, segs=14, bucket="smooth", r1=0.048 * s)
                self.sphere(tuple(b_p), (0.070 * s, 0.070 * s, 0.070 * s), body_mat, u_segs=12, v_segs=8, bucket="smooth")
                self.sphere(tuple(c_p), (0.056 * s, 0.056 * s, 0.056 * s), trim_mat, u_segs=12, v_segs=8, bucket="smooth")

    def build_and_finish(self, mats: dict[str, Any]) -> Any:
        """Evaluates bevel buckets, generates box UVs, joins into one Nanite-ready mesh."""
        objs: list[Any] = []
        for bucket, bm in self.buckets.items():
            if len(bm.verts) == 0:
                bm.free()
                continue
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            mesh = bpy.data.meshes.new(f"{self.name}_{bucket}")
            bm.to_mesh(mesh)
            bm.free()

            for slot_name in STATUE_SLOTS:
                mesh.materials.append(mats[slot_name])

            obj = bpy.data.objects.new(mesh.name, mesh)
            bpy.context.scene.collection.objects.link(obj)

            b_width, b_segs, angle_deg = STATUE_BUCKETS[bucket]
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
            if hasattr(eval_mesh, "set_sharp_from_angle"):
                eval_mesh.set_sharp_from_angle(angle=math.radians(max(angle_deg, 42.0)))

            out_obj = bpy.data.objects.new(f"{self.name}_{bucket}", eval_mesh)
            bpy.context.scene.collection.objects.link(out_obj)
            objs.append(out_obj)

        if not objs:
            raise RuntimeError(f"CivicStatueBuilder('{self.name}') produced 0 geometry")

        bpy.ops.object.select_all(action="DESELECT")
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        if len(objs) > 1:
            bpy.ops.object.join()
        final_obj = bpy.context.view_layer.objects.active
        final_mesh = final_obj.data

        # Seat flush at z_min == 0.0 and strip unused material slots
        z_min = min(v.co.z for v in final_mesh.vertices)
        if abs(z_min) > 1e-4:
            for v in final_mesh.vertices:
                v.co.z -= z_min
            final_mesh.update()

        old_indices = [p.material_index for p in final_mesh.polygons]
        used = sorted(set(old_indices))
        remap = {old: new for new, old in enumerate(used)}
        kept_keys = [STATUE_SLOTS[i] for i in used]
        final_mesh.materials.clear()
        for k in kept_keys:
            final_mesh.materials.append(mats[k])
        for p, old_idx in zip(final_mesh.polygons, old_indices):
            p.material_index = remap[old_idx]
        final_mesh["mk_slot_keys"] = json.dumps(kept_keys)
        final_mesh.name = self.name

        bpy.data.objects.remove(final_obj, do_unlink=True)
        return final_mesh


# ===========================================================================
# 3. Monument Builders (3 Canonical Hero Plaza Statues)
# ===========================================================================
def build_statue_meridian_navigator_monument_6m(b: CivicStatueBuilder) -> None:
    """6m Tiered stone plinth + bronze sci-fi Navigator holding interlocking orbital rings."""
    # 3-stepped octagonal civic stone base (flush z=0.0, wide seating rim)
    b.tapered_prism((0.0, 0.0, 0.00), 2.15, 2.08, 0.28, "cps_granite_dark", segs=8, bucket="heavy")
    b.tapered_prism((0.0, 0.0, 0.28), 1.76, 1.70, 0.26, "cps_limestone_carved", segs=8, bucket="heavy")
    b.tapered_prism((0.0, 0.0, 0.54), 1.38, 1.30, 0.24, "cps_travertine_cream", segs=8, bucket="heavy")

    # 8 perimeter bronze corner stanchions + warm uplight collar
    for i in range(8):
        ang = math.radians(22.5 + 45.0 * i)
        px, py = math.cos(ang) * 1.88, math.sin(ang) * 1.88
        b.cylinder((px, py, 0.28 + 0.26), 0.08, 0.52, "cps_bronze_patina", segs=12, bucket="plate")
        b.sphere((px, py, 0.84), (0.09, 0.09, 0.09), "cps_gilded_brass", u_segs=12, v_segs=8, bucket="smooth")

    # Fluted civic stone drum pedestal (z = 0.78 .. 2.18)
    b.tapered_prism((0.0, 0.0, 0.78), 1.06, 0.94, 1.30, "cps_limestone_carved", segs=16, bucket="heavy")
    # 16 vertical decorative flutes + 4 cardinal gilded inscription plaques
    for i in range(16):
        ang = 2.0 * math.pi * i / 16
        fx, fy = math.cos(ang) * 0.99, math.sin(ang) * 0.99
        b.cylinder((fx, fy, 1.43), 0.045, 1.08, "cps_travertine_cream", segs=8, bucket="plate")
    for i in range(4):
        ang = math.radians(90.0 * i)
        b.push_xform(Matrix.Translation(Vector((math.cos(ang) * 1.01, math.sin(ang) * 1.01, 1.42))) @ _rot_mat((0.0, 0.0, ang)))
        b.box((0.0, 0.0, 0.0), (0.08, 0.62, 0.44), "cps_granite_dark", bucket="plate")
        b.box((0.03, 0.0, 0.0), (0.04, 0.52, 0.34), "cps_gilded_brass", bucket="fine")
        b.pop_xform()

    # Pedestal cornice + warm architectural uplight ring (z = 2.08 .. 2.34)
    b.tapered_prism((0.0, 0.0, 2.08), 1.04, 1.12, 0.16, "cps_granite_dark", segs=16, bucket="heavy")
    b.torus_ring((0.0, 0.0, 2.25), 0.94, 0.036, "cps_warm_uplight_emi", major_segs=32, minor_segs=8)
    b.tapered_prism((0.0, 0.0, 2.24), 0.92, 0.86, 0.14, "cps_travertine_cream", segs=16, bucket="plate")

    # Heroic sculpted bronze Navigator figure (z = 2.38 .. 5.08)
    b.sculpted_draped_figure(
        base_z=2.38,
        height=2.65,
        body_mat="cps_bronze_patina",
        fold_mat="cps_bronze_verdigris",
        trim_mat="cps_gilded_brass",
        arm_pose="navigator",
    )

    # Interlocking gilded celestial orbital astrolabe rings cradled above the Navigator (center z=5.05)
    astro_c = (0.0, 0.36, 5.02)
    b.torus_ring(astro_c, 0.98, 0.042, "cps_gilded_brass", major_segs=56, minor_segs=12, rot=(math.radians(24), math.radians(18), 0.0))
    b.torus_ring(astro_c, 0.78, 0.034, "cps_bronze_patina", major_segs=48, minor_segs=10, rot=(math.radians(-42), math.radians(32), math.radians(20)))
    b.torus_ring(astro_c, 0.58, 0.028, "cps_gilded_brass", major_segs=44, minor_segs=10, rot=(math.radians(78), math.radians(-16), math.radians(45)))
    # Meridian spine axis rod & cardinal star nodes
    b.tube((0.0, 0.36, 4.02), (0.0, 0.36, 6.12), 0.026, "cps_gilded_brass", segs=12, bucket="mech")
    b.sphere(astro_c, (0.16, 0.16, 0.16), "cps_warm_uplight_emi", u_segs=20, v_segs=14, bucket="smooth")
    for k in range(8):
        a = 2.0 * math.pi * k / 8
        nx = astro_c[0] + 0.98 * math.cos(a)
        ny = astro_c[1] + 0.98 * math.sin(a) * math.cos(math.radians(24))
        nz = astro_c[2] + 0.98 * math.sin(a) * math.sin(math.radians(24))
        b.sphere((nx, ny, nz), (0.065, 0.065, 0.065), "cps_gilded_brass", u_segs=10, v_segs=8, bucket="smooth")

    b.collider.box((0.0, 0.0, 1.15), (3.6, 3.6, 2.30))
    b.collider.box((0.0, 0.0, 4.10), (1.8, 1.8, 3.80))


def build_statue_concord_founder_obelisk_7m(b: CivicStatueBuilder) -> None:
    """7m Stepped granite pedestal + fluted bronze-inlaid civic obelisk with sculpted wing crest."""
    # 3-tier square-chamfered granite & limestone pedestal (z = 0.0 .. 1.95)
    b.box((0.0, 0.0, 0.18), (3.70, 3.70, 0.36), "cps_granite_dark", bucket="heavy")
    b.box((0.0, 0.0, 0.52), (3.00, 3.00, 0.32), "cps_limestone_carved", bucket="heavy")
    b.box((0.0, 0.0, 0.84), (2.30, 2.30, 0.32), "cps_granite_dark", bucket="heavy")
    # Central dado cube with bronze cardinal inscription plaques & corner pilasters
    b.box((0.0, 0.0, 1.48), (1.76, 1.76, 0.96), "cps_travertine_cream", bucket="heavy")
    for sx in (-0.82, 0.82):
        for sy in (-0.82, 0.82):
            b.box((sx, sy, 1.48), (0.26, 0.26, 1.04), "cps_granite_dark", bucket="plate")
            b.box((sx, sy, 2.02), (0.30, 0.30, 0.08), "cps_gilded_brass", bucket="fine")
    for i in range(4):
        ang = math.radians(90.0 * i)
        b.push_xform(Matrix.Translation(Vector((math.cos(ang) * 0.90, math.sin(ang) * 0.90, 1.48))) @ _rot_mat((0.0, 0.0, ang)))
        b.box((0.0, 0.0, 0.0), (0.06, 0.94, 0.58), "cps_bronze_patina", bucket="plate")
        b.box((0.025, 0.0, 0.0), (0.03, 0.78, 0.44), "cps_gilded_brass", bucket="fine")
        b.pop_xform()

    # Pedestal cap + warm uplight channel
    b.box((0.0, 0.0, 2.06), (1.94, 1.94, 0.18), "cps_granite_dark", bucket="heavy")
    b.box((0.0, 0.0, 2.18), (1.46, 1.46, 0.06), "cps_warm_uplight_emi", bucket="plate")

    # Tapered fluted obelisk shaft (z = 2.20 .. 6.25, 4-sided chamfered rotated 45 deg)
    b.tapered_prism((0.0, 0.0, 2.20), 0.78, 0.42, 4.05, "cps_granite_dark", segs=4, bucket="heavy", rot_z=math.radians(45.0))
    # Recessed bronze vertical inlay channels on all 4 cardinal faces
    for i in range(4):
        ang = math.radians(90.0 * i)
        p0 = (math.cos(ang) * 0.56, math.sin(ang) * 0.56, 2.30)
        p1 = (math.cos(ang) * 0.30, math.sin(ang) * 0.30, 6.18)
        b.tube(p0, p1, 0.044, "cps_gilded_brass", segs=8, bucket="mech", r1=0.028)
        # Flanking bronze ribs
        tx, ty = -math.sin(ang) * 0.16, math.cos(ang) * 0.16
        for sgn in (-1.0, 1.0):
            b.tube(
                (p0[0] + sgn * tx, p0[1] + sgn * ty, 2.34),
                (p1[0] + sgn * tx * 0.55, p1[1] + sgn * ty * 0.55, 6.10),
                0.022, "cps_bronze_patina", segs=6, bucket="mech", r1=0.014,
            )

    # Horizontal bronze datum collars along shaft
    for zc, r_col in ((3.10, 0.54), (4.20, 0.46), (5.30, 0.38)):
        b.box((0.0, 0.0, zc), (r_col * 2.08, r_col * 2.08, 0.08), "cps_gilded_brass", bucket="plate")

    # Sculpted twin-wing Concord crest sweeping outward from upper shaft (z = 4.65 .. 6.55)
    for side in (-1.0, 1.0):
        for feather_i in range(6):
            ft = feather_i / 5.0
            zf0 = 4.65 + ft * 1.15
            span = 1.15 - 0.10 * abs(ft - 0.55)
            lift = 0.55 + 0.38 * ft
            p_root = (side * 0.34, 0.0, zf0)
            p_mid = (side * (0.34 + span * 0.55), -0.06, zf0 + lift * 0.48)
            p_tip = (side * (0.34 + span), -0.14, zf0 + lift)
            mat_f = "cps_gilded_brass" if feather_i % 2 == 0 else "cps_bronze_patina"
            b.tube(p_root, p_mid, 0.068 - 0.006 * feather_i, mat_f, segs=10, bucket="smooth", r1=0.048)
            b.tube(p_mid, p_tip, 0.048, mat_f, segs=10, bucket="smooth", r1=0.018)

    # Faceted gilded pyramidion crown & radiant apex finial (z = 6.25 .. 7.20)
    b.tapered_prism((0.0, 0.0, 6.25), 0.44, 0.03, 0.72, "cps_gilded_brass", segs=4, bucket="plate", rot_z=math.radians(45.0))
    b.torus_ring((0.0, 0.0, 6.28), 0.44, 0.032, "cps_warm_uplight_emi", major_segs=32, minor_segs=8)
    b.sphere((0.0, 0.0, 7.06), (0.11, 0.11, 0.16), "cps_warm_uplight_emi", u_segs=16, v_segs=12, bucket="smooth")

    b.collider.box((0.0, 0.0, 1.05), (3.4, 3.4, 2.10))
    b.collider.box((0.0, 0.0, 4.60), (1.8, 1.4, 5.00))


def build_statue_kharis_waterbearer_fountain_5m(b: CivicStatueBuilder) -> None:
    """5m Carved sandstone stepped basin + bronze desert waterbearer / sun-dial monument."""
    # Wide stepped octagonal desert sandstone basin platform (flush z = 0.0)
    b.tapered_prism((0.0, 0.0, 0.00), 2.32, 2.26, 0.24, "cps_sandstone_carved", segs=8, bucket="heavy")
    b.tapered_prism((0.0, 0.0, 0.24), 2.02, 1.96, 0.24, "cps_adobe_plaster", segs=8, bucket="heavy")

    # Outer carved sandstone basin wall ring (8 perimeter wall segments + 8 corner pilasters)
    wall_r = 1.72
    for i in range(8):
        a0 = math.radians(22.5 + 45.0 * i)
        a1 = math.radians(22.5 + 45.0 * (i + 1))
        am = 0.5 * (a0 + a1)
        mx, my = math.cos(am) * wall_r, math.sin(am) * wall_r
        seg_len = 2.0 * wall_r * math.sin(math.radians(22.5)) + 0.10
        b.push_xform(Matrix.Translation(Vector((mx, my, 0.78))) @ _rot_mat((0.0, 0.0, am)))
        b.box((0.0, 0.0, 0.0), (0.30, seg_len, 0.62), "cps_sandstone_carved", bucket="heavy")
        b.box((0.0, 0.0, 0.34), (0.36, seg_len + 0.04, 0.09), "cps_adobe_plaster", bucket="plate")
        b.pop_xform()
        # Corner sandstone pilaster capped with bronze finial
        px, py = math.cos(a0) * (wall_r + 0.04), math.sin(a0) * (wall_r + 0.04)
        b.box((px, py, 0.84), (0.36, 0.36, 0.76), "cps_sandstone_carved", bucket="heavy")
        b.sphere((px, py, 1.28), (0.10, 0.10, 0.09), "cps_copper_oxidized", u_segs=12, v_segs=8, bucket="smooth")

    # Opaque sunlit mineral-water basin floor + shallow concentric ripple rings (100% Nanite opaque!)
    b.cylinder((0.0, 0.0, 0.82), 1.62, 0.14, "cps_basin_mineral_teal", segs=24, bucket="smooth")
    for rr in (0.72, 1.12, 1.44):
        b.torus_ring((0.0, 0.0, 0.90), rr, 0.016, "cps_basin_mineral_teal", major_segs=36, minor_segs=6)

    # Central carved desert sandstone stepped altar column (z = 0.48 .. 2.24)
    b.tapered_prism((0.0, 0.0, 0.48), 0.94, 0.78, 0.76, "cps_sandstone_carved", segs=8, bucket="heavy")
    b.tapered_prism((0.0, 0.0, 1.24), 0.76, 0.68, 0.84, "cps_adobe_plaster", segs=8, bucket="heavy")
    b.tapered_prism((0.0, 0.0, 2.08), 0.78, 0.74, 0.18, "cps_sandstone_carved", segs=8, bucket="plate")
    # 4 cardinal copper water-spouts + scalloped sandstone catch bowls + warm amber alcove glow
    for i in range(4):
        ang = math.radians(90.0 * i)
        ca, sa = math.cos(ang), math.sin(ang)
        b.tube((ca * 0.64, sa * 0.64, 1.72), (ca * 1.02, sa * 1.02, 1.56), 0.048, "cps_copper_oxidized", segs=12, bucket="smooth", r1=0.036)
        b.tapered_prism((ca * 0.98, sa * 0.98, 1.18), 0.18, 0.30, 0.18, "cps_sandstone_carved", segs=12, bucket="plate")
        b.sphere((ca * 0.72, sa * 0.72, 1.42), (0.055, 0.055, 0.055), "cps_desert_amber_emi", u_segs=10, v_segs=8, bucket="smooth")

    # Sculpted bronze Desert Waterbearer figure (z = 2.26 .. 4.55)
    b.sculpted_draped_figure(
        base_z=2.26,
        height=2.25,
        body_mat="cps_bronze_patina",
        fold_mat="cps_copper_oxidized",
        trim_mat="cps_gilded_brass",
        arm_pose="waterbearer",
    )

    # Tilted hammered-copper desert amphora vessel cradled by the figure
    b.push_xform(Matrix.Translation(Vector((0.0, 0.42, 3.86))) @ _rot_mat((math.radians(58.0), math.radians(12.0), 0.0)))
    b.sphere((0.0, 0.0, 0.0), (0.20, 0.20, 0.30), "cps_copper_oxidized", u_segs=20, v_segs=14, bucket="smooth")
    b.tapered_prism((0.0, 0.0, 0.22), 0.10, 0.13, 0.22, "cps_gilded_brass", segs=16, bucket="smooth")
    b.torus_ring((0.0, 0.0, 0.43), 0.13, 0.024, "cps_gilded_brass", major_segs=20, minor_segs=8)
    b.pop_xform()

    # Sweeping equatorial bronze sun-dial arc & gnomon blade halo framing the Waterbearer (up to z = 5.18)
    dial_c = (0.0, -0.04, 3.65)
    b.torus_ring(dial_c, 1.38, 0.045, "cps_gilded_brass", major_segs=48, minor_segs=10, rot=(math.radians(90.0), 0.0, 0.0), arc_rad=math.pi * 1.15)
    b.torus_ring(dial_c, 1.24, 0.026, "cps_bronze_patina", major_segs=44, minor_segs=8, rot=(math.radians(90.0), 0.0, 0.0), arc_rad=math.pi * 1.15)
    # Sun-dial degree ticks + solar apex gnomon fin
    for k in range(9):
        a = math.radians(15.0 + k * 18.75)
        p_in = (math.cos(a) * 1.22, -0.04, dial_c[2] + math.sin(a) * 1.22)
        p_out = (math.cos(a) * 1.46, -0.04, dial_c[2] + math.sin(a) * 1.46)
        b.tube(p_in, p_out, 0.024, "cps_gilded_brass", segs=8, bucket="mech")
    b.sphere((0.0, -0.04, 5.10), (0.12, 0.12, 0.12), "cps_desert_amber_emi", u_segs=14, v_segs=10, bucket="smooth")

    b.collider.box((0.0, 0.0, 0.62), (4.2, 4.2, 1.24))
    b.collider.box((0.0, 0.0, 3.10), (1.8, 1.8, 3.80))


# ===========================================================================
# 4. Catalog, Manifest & Machine #1 GPU Export Entrypoint
# ===========================================================================
CIVIC_PLAZA_STATUES_CATALOG: list[dict[str, Any]] = [
    {
        "id": "statue_meridian_navigator_monument_6m",
        "builder": build_statue_meridian_navigator_monument_6m,
        "category": "Civic Statue",
        "tier_band": "hero",
        "biome": "arden_temperate",
        "has_collider": True,
        "pivot": "base_center",
        "approx_bounds_m": [4.3, 4.3, 6.2],
        "fallback_live_part_id": "mkhs_gilded_astrolabe_sculpture_4m",
        "desc": "6m tiered limestone/granite plinth + sculpted bronze sci-fi Navigator holding interlocking gilded orbital rings",
    },
    {
        "id": "statue_concord_founder_obelisk_7m",
        "builder": build_statue_concord_founder_obelisk_7m,
        "category": "Civic Monument",
        "tier_band": "hero",
        "biome": "arden_temperate",
        "has_collider": True,
        "pivot": "base_center",
        "approx_bounds_m": [3.8, 3.8, 7.2],
        "fallback_live_part_id": "mkst_kinetic_plaza_wind_sculpture_5m",
        "desc": "7m stepped granite pedestal + fluted bronze-inlaid civic obelisk crowned with sculpted twin-wing Concord crest",
    },
    {
        "id": "statue_kharis_waterbearer_fountain_5m",
        "builder": build_statue_kharis_waterbearer_fountain_5m,
        "category": "Desert Monument",
        "tier_band": "hero",
        "biome": "kharis_arid",
        "has_collider": True,
        "pivot": "base_center",
        "approx_bounds_m": [4.6, 4.6, 5.2],
        "fallback_live_part_id": "st2_civic_plaza_monument_16m",
        "desc": "5m carved sandstone stepped octagonal basin + sculpted bronze Desert Waterbearer & equatorial sun-dial monument",
    },
]
CIVIC_PLAZA_STATUES_BY_ID: dict[str, dict[str, Any]] = {
    s["id"]: s for s in CIVIC_PLAZA_STATUES_CATALOG
}


def build_civic_plaza_statues_cache(
    theme_mats: dict[str, Any] | None = None,
    *,
    part_ids: list[str] | None = None,
    export_dir: str | None = None,
    verbose: bool = True,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Builds all 3 Tier-3 plaza statue meshes + optional GLBs, `_c.glb` colliders & manifest."""
    if not _HAS_BLENDER:
        raise RuntimeError("build_civic_plaza_statues_cache() requires Blender (bpy).")
    mats = theme_mats if theme_mats is not None else build_statue_materials(twilight=False)
    cache: dict[str, Any] = {}
    manifest_parts: list[dict[str, Any]] = []
    total_tris = 0
    total_colliders = 0

    if export_dir:
        os.makedirs(export_dir, exist_ok=True)

    wanted = set(part_ids) if part_ids else None
    specs = [s for s in CIVIC_PLAZA_STATUES_CATALOG if wanted is None or s["id"] in wanted]
    t0 = time.time()

    for idx, spec in enumerate(specs, 1):
        pid = spec["id"]
        fn: Callable[[CivicStatueBuilder], None] = spec["builder"]
        sb = CivicStatueBuilder(pid)
        fn(sb)
        mesh = sb.build_and_finish(mats)
        cache[pid] = mesh

        tris = mk._mesh_tri_count(mesh)
        verts = len(mesh.vertices)
        bmin, bmax = mk._mesh_bounds(mesh)
        size = [round(bmax[i] - bmin[i], 3) for i in range(3)]
        slot_keys = json.loads(mesh.get("mk_slot_keys", "[]"))
        total_tris += tris

        col_glb_name: str | None = None
        col_tris = 0
        if spec.get("has_collider") and sb.collider.boxes:
            col_mesh = sb.collider.to_mesh()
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
                "category": spec["category"],
                "tier_band": spec["tier_band"],
                "biome": spec["biome"],
                "has_collider": bool(spec["has_collider"]),
                "pivot": spec["pivot"],
                "description": spec["desc"],
                "tris": tris,
                "verts": verts,
                "collision_tris": col_tris,
                "bounds_min": bmin,
                "bounds_max": bmax,
                "size_m": size,
                "materials": slot_keys,
                "glb": f"{pid}.glb" if export_dir else None,
                "collision_glb": col_glb_name,
            }
        )
        if verbose:
            print(
                f"[civic_plaza_statues_kit] ({idx}/{len(specs)}) {pid:40s} | "
                f"{tris:7,d} tris | {size[0]:.1f}x{size[1]:.1f}x{size[2]:.1f}m | z_min={bmin[2]:+.4f}",
                flush=True,
            )

    manifest = {
        "library": "SpaceGame_Civic_Plaza_Statues_Kit_v1",
        "version": "1.0",
        "ue_content_folder": STATUE_KIT_UE_FOLDER,
        "module_count": len(manifest_parts),
        "collider_count": total_colliders,
        "total_unique_tris": total_tris,
        "build_time_s": round(time.time() - t0, 2),
        "modules": manifest_parts,
    }
    if export_dir:
        mpath = os.path.join(export_dir, "civic_plaza_statues_kit_manifest.json")
        with open(mpath, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
    return cache, manifest


def main() -> None:
    if not _HAS_BLENDER:
        raise RuntimeError("Run civic_plaza_statues_kit.py inside Blender (`blender --background --python ...`).")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = build_statue_materials(twilight=False)
    build_civic_plaza_statues_cache(mats, export_dir=STATUE_KIT_OUT_DIR, verbose=True)


if __name__ == "__main__":
    main()
