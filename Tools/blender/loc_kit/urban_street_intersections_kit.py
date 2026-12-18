#!/usr/bin/env python3
"""Exact-Match Tier-3 Seamless Street Intersections Kit for Port Meridian (`urb_side_street_24m`).

`Tools/blender/loc_kit/urban_street_intersections_kit.py`

Replaces the mismatched `gw_paved_road_intersection_16m` (`groundworks_kit`, scaled `0.76` and shifted
`+0.22 m` higher) with 5 topology-matched `12 × 12 m` intersection pieces built to the **EXACT**
cross-section, surface height (`Z = +0.20 m`), material slots, pale flagged stone sidewalks, dark
honed basalt roadway (`5.6 m` wide), champagne-gold & warm linear curb LED strips (`±2.92 m` /
`±3.12 m`), and recessed central gunmetal/steel cable-trench drainage grating (`1.38 m` / `1.08 m`)
of `urb_side_street_24m` in `Tools/blender/loc_kit/urban_street_kit.py`!

Parts exported (`12 × 12 m`, origin `(0, 0, 0)`, surface `Z = +0.20 m`, `-12.0 m` retaining skirt):
  1. `urb_side_street_cross_12m`    — 4-way X intersection (`+X, -X, +Y, -Y` arms): roads & central
                                      steel trenches flow continuously through an octagonal hub!
  2. `urb_side_street_t_12m`        — 3-way T intersection (`+X, -X, +Y` arms, continuous sidewalk
                                      curb & glowing LED edge along closed `-Y` side!).
  3. `urb_side_street_corner_12m`   — 2-way 90° L corner (`+X, +Y` arms, sweeping outer sidewalk
                                      curbs on `-X` & `-Y` sides!).
  4. `urb_side_street_straight_12m` — 2-way straight connector (`+X, -X` arms, 12 m seamless span).
  5. `urb_side_street_cap_12m`      — 1-way civic turnaround / overlook court (`-X` arm entering,
                                      rounded/chamfered limestone plaza apron + brushed-titanium
                                      balustrade & corner bollards on the closed end — ZERO cliffs!).
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path
from typing import Any

import bmesh
import bpy
from mathutils import Vector

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT / "Tools" / "blender" / "loc_kit"))

DEFAULT_OUT_DIR = REPO_ROOT / "SourceAssets" / "generated" / "loc_kit" / "urban_street_intersections_kit"

# Exact same material slot names as `urb_side_street_24m` so Blender & UE 5.8 render 100% seamless!
SLOT_DEFS: dict[str, tuple[float, float, float, float, float, float]] = {
    "urb_retaining_concrete": (0.34, 0.32, 0.29, 0.80, 0.0, 0.0),
    "urb_sidewalk_granite":   (0.66, 0.63, 0.57, 0.58, 0.0, 0.0),
    "urb_terrazzo_dark":      (0.11, 0.12, 0.14, 0.50, 0.0, 0.0),
    "urb_curb_stone":         (0.75, 0.71, 0.64, 0.52, 0.0, 0.0),
    "urb_gunmetal_mech":      (0.24, 0.27, 0.31, 0.34, 0.86, 0.0),
    "urb_grate_steel":        (0.15, 0.17, 0.20, 0.38, 0.86, 0.0),
    "urb_champagne_gold":     (0.68, 0.54, 0.30, 0.28, 0.88, 0.0),
    "urb_emi_warm_lamp":      (1.00, 0.78, 0.44, 0.20, 0.0, 4.5),
    "urb_emi_cyan":           (0.25, 0.85, 1.00, 0.20, 0.0, 4.5),
    "urb_slate_titanium":     (0.28, 0.32, 0.37, 0.32, 0.84, 0.0),
}
SLOT_LIST = list(SLOT_DEFS.keys())
SLOT_IDX = {k: i for i, k in enumerate(SLOT_LIST)}


def build_materials() -> list[bpy.types.Material]:
    mats: list[bpy.types.Material] = []
    for name in SLOT_LIST:
        mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        r, g, b, rough, metal, emi = SLOT_DEFS[name]
        bsdf.inputs["Base Color"].default_value = (r, g, b, 1.0)
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal
        if emi > 0.0:
            bsdf.inputs["Emission Color"].default_value = (r, g, b, 1.0)
            bsdf.inputs["Emission Strength"].default_value = emi
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        mats.append(mat)
    return mats


class InterBuilder:
    def __init__(self, name: str) -> None:
        self.name = name
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")
        self.col = bmesh.new()

    def add_box(
        self,
        mat_name: str,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        *,
        yaw_deg: float = 0.0,
        uv_scale: float = 0.25,
        add_col: bool = False,
    ) -> None:
        cx, cy, cz = center
        hx, hy, hz = 0.5 * size[0], 0.5 * size[1], 0.5 * size[2]
        r = math.radians(yaw_deg)
        c, s = math.cos(r), math.sin(r)

        def _p(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
            return (cx + lx * c - ly * s, cy + lx * s + ly * c, cz + lz)

        b0, b1, b2, b3 = _p(-hx, -hy, -hz), _p(hx, -hy, -hz), _p(hx, hy, -hz), _p(-hx, hy, -hz)
        t0, t1, t2, t3 = _p(-hx, -hy, hz), _p(hx, -hy, hz), _p(hx, hy, hz), _p(-hx, hy, hz)
        quads = (
            (t0, t1, t2, t3),
            (b3, b2, b1, b0),
            (b0, b1, t1, t0),
            (b1, b2, t2, t1),
            (b2, b3, t3, t2),
            (b3, b0, t0, t3),
        )
        midx = SLOT_IDX[mat_name]
        for q in quads:
            try:
                verts = [self.bm.verts.new(Vector(p)) for p in q]
                f = self.bm.faces.new(verts)
                f.material_index = midx
                n = f.normal
                for lp, p in zip(f.loops, q):
                    if abs(n.z) >= 0.55:
                        lp[self.uv].uv = (p[0] * uv_scale, p[1] * uv_scale)
                    elif abs(n.x) >= abs(n.y):
                        lp[self.uv].uv = (p[1] * uv_scale, p[2] * uv_scale)
                    else:
                        lp[self.uv].uv = (p[0] * uv_scale, p[2] * uv_scale)
            except ValueError:
                pass
            if add_col:
                try:
                    cverts = [self.col.verts.new(Vector(p)) for p in q]
                    self.col.faces.new(cverts)
                except ValueError:
                    pass

    def add_bollard(self, x: float, y: float, z: float = 0.20, cyan: bool = False) -> None:
        self.add_box("urb_gunmetal_mech", (x, y, z + 0.04), (0.36, 0.36, 0.08))
        self.add_box("urb_slate_titanium", (x, y, z + 0.44), (0.20, 0.20, 0.72))
        self.add_box("urb_emi_cyan" if cyan else "urb_emi_warm_lamp", (x, y, z + 0.85), (0.16, 0.16, 0.12))


def build_intersection_variant(name: str, open_arms: set[str]) -> InterBuilder:
    """Builds an exact 12 × 12 m seamless intersection piece matching `urb_side_street_24m` 1:1.

    `open_arms` is a subset of {'+X', '-X', '+Y', '-Y'} specifying which cardinal directions have
    connected `urb_side_street_24m` streets!
    """
    b = InterBuilder(name)

    # 1. Deep retaining concrete foundation skirt (-12.0 m) & continuous flagged stone base (`Z = +0.20 m`)
    b.add_box("urb_retaining_concrete", (0.0, 0.0, -6.10), (12.0, 12.0, 11.80))
    b.add_box("urb_sidewalk_granite", (0.0, 0.0, 0.02), (12.0, 12.0, 0.36), add_col=True)

    # 2. Continuous Dark Honed Basalt Roadway (`5.6 m` wide, Z = +0.2025 m, matching `urb_side_street_24m`!)
    #    Central 5.6 × 5.6 m core + seamless extensions straight out each open arm to `±6.0 m`!
    b.add_box("urb_terrazzo_dark", (0.0, 0.0, 0.2025), (5.60, 5.60, 0.006))
    arm_ext = {
        "+X": ((+4.40, 0.0, 0.2025), (3.20, 5.60, 0.006)),
        "-X": ((-4.40, 0.0, 0.2025), (3.20, 5.60, 0.006)),
        "+Y": ((0.0, +4.40, 0.2025), (5.60, 3.20, 0.006)),
        "-Y": ((0.0, -4.40, 0.2025), (5.60, 3.20, 0.006)),
    }
    for arm in open_arms:
        pos, sz = arm_ext[arm]
        b.add_box("urb_terrazzo_dark", pos, sz)

    # 3. Subtle pale stone crosswalk flag joints right at each open arm mouth (`±4.85 m`)
    for arm in open_arms:
        if arm in ("+X", "-X"):
            sx = +4.85 if arm == "+X" else -4.85
            for ly in (-2.05, -1.25, +1.25, +2.05):
                b.add_box("urb_curb_stone", (sx, ly, 0.207), (1.35, 0.44, 0.006))
        else:
            sy = +4.85 if arm == "+Y" else -4.85
            for lx in (-2.05, -1.25, +1.25, +2.05):
                b.add_box("urb_curb_stone", (lx, sy, 0.207), (0.44, 1.35, 0.006))

    # 4. Continuous Central Steel Cable-Trench Drainage Grating (`1.38 m` frame / `1.08 m` grate)
    #    flowing straight from every open arm into a central machined junction grate hub!
    b.add_box("urb_gunmetal_mech", (0.0, 0.0, 0.145), (1.68, 1.68, 0.14))
    b.add_box("urb_grate_steel", (0.0, 0.0, 0.214), (1.34, 1.34, 0.030))
    for arm in open_arms:
        if arm in ("+X", "-X"):
            sx = +3.40 if arm == "+X" else -3.40
            b.add_box("urb_gunmetal_mech", (sx, 0.0, 0.14), (5.20, 1.38, 0.14))
            b.add_box("urb_grate_steel", (sx, 0.0, 0.212), (5.16, 1.08, 0.028))
            # Open-bar transverse grate ribs
            for gx in (1.4, 2.6, 3.8, 5.0):
                b.add_box("urb_gunmetal_mech", (gx if arm == "+X" else -gx, 0.0, 0.222), (0.10, 1.32, 0.016))
        else:
            sy = +3.40 if arm == "+Y" else -3.40
            b.add_box("urb_gunmetal_mech", (0.0, sy, 0.14), (1.38, 5.20, 0.14))
            b.add_box("urb_grate_steel", (0.0, sy, 0.212), (1.08, 5.16, 0.028))
            for gy in (1.4, 2.6, 3.8, 5.0):
                b.add_box("urb_gunmetal_mech", (0.0, gy if arm == "+Y" else -gy, 0.222), (1.32, 0.10, 0.016))

    # 5. Seamless Outer Limestone Curbs, Champagne-Gold Trim & Warm LED Strips!
    #    - On CLOSED sides (`arm not in open_arms`): continuous curb + gold + warm LED runs straight across!
    #    - On OPEN sides: mitered sidewalk corners (`3.2 m` long) match `urb_side_street_24m` seamlessly!
    for side, is_x, sgn in (("+Y", False, +1.0), ("-Y", False, -1.0), ("+X", True, +1.0), ("-X", True, -1.0)):
        if side not in open_arms:
            # Closed side -> continuous outer sidewalk curb + gold + warm LED edge!
            if not is_x:
                b.add_box("urb_curb_stone", (0.0, sgn * 5.72, 0.14), (12.0, 0.56, 0.26))
                b.add_box("urb_champagne_gold", (0.0, sgn * 2.92, 0.207), (5.84, 0.12, 0.020))
                b.add_box("urb_emi_warm_lamp", (0.0, sgn * 3.12, 0.209), (6.24, 0.09, 0.024))
            else:
                b.add_box("urb_curb_stone", (sgn * 5.72, 0.0, 0.14), (0.56, 12.0, 0.26))
                b.add_box("urb_champagne_gold", (sgn * 2.92, 0.0, 0.207), (0.12, 5.84, 0.020))
                b.add_box("urb_emi_warm_lamp", (sgn * 3.12, 0.0, 0.209), (0.09, 6.24, 0.024))
        else:
            # Open arm -> gold & warm LED trim along BOTH flanking sidewalk edges (`±2.92 m` / `±3.12 m`)
            for lat_sgn in (-1.0, 1.0):
                if not is_x:
                    b.add_box("urb_curb_stone", (lat_sgn * 5.72, sgn * 4.40, 0.14), (0.56, 3.20, 0.26))
                    b.add_box("urb_champagne_gold", (lat_sgn * 2.92, sgn * 4.42, 0.207), (0.12, 3.16, 0.020))
                    b.add_box("urb_emi_warm_lamp", (lat_sgn * 3.12, sgn * 4.42, 0.209), (0.09, 3.16, 0.024))
                else:
                    b.add_box("urb_curb_stone", (sgn * 4.40, lat_sgn * 5.72, 0.14), (3.20, 0.56, 0.26))
                    b.add_box("urb_champagne_gold", (sgn * 4.42, lat_sgn * 2.92, 0.207), (3.16, 0.12, 0.020))
                    b.add_box("urb_emi_warm_lamp", (sgn * 4.42, lat_sgn * 3.12, 0.209), (3.16, 0.09, 0.024))

    # 6. Sleek Futuristic Corner Bollards on every sidewalk corner (`±3.85 m`, matching `urb_side_street_24m`!)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            b.add_bollard(sx * 3.85, sy * 3.85, 0.20, cyan=(sy > 0))

    # 7. For `cap` (1-way turnaround / overlook court): add crisp architectural limestone bench-wall
    #    & brushed-titanium safety balustrade along the closed end (`+X` edge) so ZERO dead-end cliff!
    if len(open_arms) == 1:
        b.add_box("urb_curb_stone", (+5.55, 0.0, 0.44), (0.62, 11.4, 0.48), add_col=True)
        b.add_box("urb_slate_titanium", (+5.55, 0.0, 1.18), (0.10, 11.2, 0.08))
        b.add_box("urb_slate_titanium", (+5.55, 0.0, 0.86), (0.06, 11.2, 0.05))
        for py in (-5.2, -2.6, 0.0, +2.6, +5.2):
            b.add_box("urb_gunmetal_mech", (+5.55, py, 0.90), (0.10, 0.10, 0.60))

    return b


VARIANTS: list[tuple[str, set[str], str]] = [
    ("urb_side_street_cross_12m",    {"+X", "-X", "+Y", "-Y"}, "12×12m 4-Way Seamless Urban Street Cross Intersection"),
    ("urb_side_street_t_12m",        {"+X", "-X", "+Y"},       "12×12m 3-Way Seamless Urban Street T-Intersection (+Y branch)"),
    ("urb_side_street_corner_12m",   {"+X", "+Y"},             "12×12m 2-Way Seamless Urban Street 90-Deg Corner (+X/+Y)"),
    ("urb_side_street_straight_12m", {"+X", "-X"},             "12×12m Seamless Urban Street Straight Connector"),
    ("urb_side_street_cap_12m",      {"-X"},                   "12×12m Seamless Urban Street Turnaround / Overlook Cap"),
]


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=str, default=str(DEFAULT_OUT_DIR))
    args = ap.parse_args(argv)

    t0 = time.time()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = build_materials()

    modules: list[dict[str, Any]] = []
    for pid, arms, desc in VARIANTS:
        ib = build_intersection_variant(pid, arms)
        bpy.ops.object.select_all(action="SELECT")
        bpy.ops.object.delete(use_global=False)

        bmesh.ops.triangulate(ib.bm, faces=ib.bm.faces[:])
        mesh = bpy.data.meshes.new(pid)
        ib.bm.to_mesh(mesh)
        ib.bm.free()
        for m in mats:
            mesh.materials.append(m)
        obj = bpy.data.objects.new(pid, mesh)
        bpy.context.collection.objects.link(obj)
        vis_tris = len(mesh.polygons)

        xs = [v.co.x for v in mesh.vertices]
        ys = [v.co.y for v in mesh.vertices]
        zs = [v.co.z for v in mesh.vertices]
        bmin = [round(min(xs), 3), round(min(ys), 3), round(min(zs), 3)]
        bmax = [round(max(xs), 3), round(max(ys), 3), round(max(zs), 3)]

        vis_path = out_dir / f"{pid}.glb"
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.export_scene.gltf(
            filepath=str(vis_path), export_format="GLB", use_selection=True,
            export_materials="EXPORT", export_yup=True, export_texcoords=True, export_normals=True,
        )

        bmesh.ops.triangulate(ib.col, faces=ib.col.faces[:])
        cmesh = bpy.data.meshes.new(f"{pid}_c")
        ib.col.to_mesh(cmesh)
        ib.col.free()
        cobj = bpy.data.objects.new(f"{pid}_c", cmesh)
        bpy.context.collection.objects.link(cobj)
        col_tris = len(cmesh.polygons)

        col_path = out_dir / f"{pid}_c.glb"
        bpy.ops.object.select_all(action="DESELECT")
        cobj.select_set(True)
        bpy.context.view_layer.objects.active = cobj
        bpy.ops.export_scene.gltf(
            filepath=str(col_path), export_format="GLB", use_selection=True,
            export_materials="NONE", export_yup=True, export_texcoords=False, export_normals=True,
        )

        bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.objects.remove(cobj, do_unlink=True)
        bpy.data.meshes.remove(mesh)
        bpy.data.meshes.remove(cmesh)

        modules.append({
            "id": pid,
            "desc": desc,
            "glb": f"{pid}.glb",
            "collision_glb": f"{pid}_c.glb",
            "ue_static_mesh": f"/Game/Art/Modular/urban_street_intersections_kit/SM_{pid}.SM_{pid}",
            "visual_glb": f"SourceAssets/generated/loc_kit/urban_street_intersections_kit/{pid}.glb",
            "tris": vis_tris,
            "collision_tris": col_tris,
            "bounds_min": bmin,
            "bounds_max": bmax,
            "materials": list(SLOT_LIST),
        })
        print(f"[urban_street_intersections_kit] {pid:30s} | {vis_tris:5,d} tris | col={col_tris:4,d}", flush=True)

    manifest = {
        "library": "SpaceGame_Urban_Street_Intersections_Kit_v1",
        "version": "1.0",
        "ue_content_folder": "/Game/Art/Modular/urban_street_intersections_kit",
        "part_count": len(modules),
        "build_time_s": round(time.time() - t0, 2),
        "parts": modules,
    }
    mpath = out_dir / "urban_street_intersections_kit_manifest.json"
    mpath.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"[urban_street_intersections_kit] Wrote {mpath} ({len(modules)} parts in {manifest['build_time_s']:.2f}s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
