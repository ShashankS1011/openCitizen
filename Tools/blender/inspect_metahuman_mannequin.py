#!/usr/bin/env python3
"""Measures exact bone joint coordinates & anatomical body slices of the exported UE 5.8 MetaHuman FBX in Blender.

Reads `SourceAssets/reference/metahuman_mannequin/SKM_MH_AverageMale_Body.fbx` (plus Face & any exported
CrowdSample cloth meshes), inspects exact coordinate axes, bone head/tail positions, foot/sole/toe bounds,
torso/leg/arm cross-sections, and writes `SourceAssets/reference/metahuman_mannequin/blender_mannequin_metrics.json`.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

REPO_ROOT = Path(__file__).resolve().parents[2]
REF_DIR = REPO_ROOT / "SourceAssets" / "reference" / "metahuman_mannequin"

KEY_BONES = (
    "root",
    "pelvis",
    "spine_01",
    "spine_02",
    "spine_03",
    "spine_04",
    "spine_05",
    "neck_01",
    "neck_02",
    "head",
    "clavicle_l",
    "upperarm_l",
    "lowerarm_l",
    "hand_l",
    "clavicle_r",
    "upperarm_r",
    "lowerarm_r",
    "hand_r",
    "thigh_l",
    "calf_l",
    "foot_l",
    "ball_l",
    "thigh_r",
    "calf_r",
    "foot_r",
    "ball_r",
)


def _world_verts(obj: Any) -> list[tuple[float, float, float]]:
    mat = obj.matrix_world
    out = []
    for v in obj.data.vertices:
        wp = mat @ v.co
        out.append((float(wp.x), float(wp.y), float(wp.z)))
    return out


def _bbox(pts: list[tuple[float, float, float]]) -> dict[str, Any]:
    if not pts:
        return {"count": 0}
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    zs = [p[2] for p in pts]
    return {
        "count": len(pts),
        "min": [round(min(xs), 5), round(min(ys), 5), round(min(zs), 5)],
        "max": [round(max(xs), 5), round(max(ys), 5), round(max(zs), 5)],
        "size": [round(max(xs) - min(xs), 5), round(max(ys) - min(ys), 5), round(max(zs) - min(zs), 5)],
    }


def main() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

    body_fbx = REF_DIR / "SKM_MH_AverageMale_Body.fbx"
    bpy.ops.import_scene.fbx(filepath=str(body_fbx))

    report: dict[str, Any] = {
        "body_fbx": str(body_fbx),
        "imported_objects": [],
        "armature_scale": None,
        "bones_world_m": {},
        "body_bbox_m": {},
        "torso_slices_m": {},
        "left_leg_slices_m": {},
        "left_foot_m": {},
        "face_bbox_m": {},
        "cloth_meshes": {},
    }

    arm_obj = None
    body_mesh_obj = None
    for obj in list(bpy.data.objects):
        report["imported_objects"].append({
            "name": obj.name,
            "type": obj.type,
            "location": [round(float(v), 5) for v in obj.location],
            "rotation_deg": [round(math.degrees(float(v)), 2) for v in obj.rotation_euler],
            "scale": [round(float(v), 5) for v in obj.scale],
        })
        if obj.type == "ARMATURE":
            arm_obj = obj
        elif obj.type == "MESH":
            body_mesh_obj = obj

    if arm_obj is not None:
        report["armature_scale"] = [round(float(v), 5) for v in arm_obj.scale]
        mw = arm_obj.matrix_world
        for bname in KEY_BONES:
            b = arm_obj.data.bones.get(bname)
            if b is not None:
                h = mw @ b.head_local
                t = mw @ b.tail_local
                report["bones_world_m"][bname] = {
                    "parent": b.parent.name if b.parent else None,
                    "head": [round(float(h.x), 5), round(float(h.y), 5), round(float(h.z), 5)],
                    "tail": [round(float(t.x), 5), round(float(t.y), 5), round(float(t.z), 5)],
                }

    if body_mesh_obj is not None:
        pts = _world_verts(body_mesh_obj)
        report["body_bbox_m"] = _bbox(pts)

        # Measure torso slices (exclude arms by limiting |x| < 0.24 for z < 1.36)
        for z_cm in (72, 78, 86, 94, 103, 110, 118, 128, 136, 141, 145):
            zm = z_cm * 0.01
            x_lim = 0.23 if z_cm < 134 else 0.26
            sl = [p for p in pts if abs(p[2] - zm) <= 0.014 and abs(p[0]) <= x_lim]
            if sl:
                xs = [p[0] for p in sl]
                ys = [p[1] for p in sl]
                report["torso_slices_m"][f"z_{z_cm}cm"] = {
                    "min_x": round(min(xs), 4),
                    "max_x": round(max(xs), 4),
                    "half_w_x": round(0.5 * (max(xs) - min(xs)), 4),
                    "min_y": round(min(ys), 4),
                    "max_y": round(max(ys), 4),
                    "y_center": round(0.5 * (min(ys) + max(ys)), 4),
                    "half_d_y": round(0.5 * (max(ys) - min(ys)), 4),
                }

        # Measure left leg slices (+X > 0.002)
        for z_cm in (5, 10, 15, 25, 35, 42, 50, 60, 70, 78, 85):
            zm = z_cm * 0.01
            sl = [p for p in pts if abs(p[2] - zm) <= 0.012 and p[0] > 0.002]
            if sl:
                xs = [p[0] for p in sl]
                ys = [p[1] for p in sl]
                report["left_leg_slices_m"][f"z_{z_cm}cm"] = {
                    "min_x": round(min(xs), 4),
                    "max_x": round(max(xs), 4),
                    "cx": round(0.5 * (min(xs) + max(xs)), 4),
                    "rx": round(0.5 * (max(xs) - min(xs)), 4),
                    "min_y": round(min(ys), 4),
                    "max_y": round(max(ys), 4),
                    "cy": round(0.5 * (min(ys) + max(ys)), 4),
                    "ry": round(0.5 * (max(ys) - min(ys)), 4),
                }

        # Measure left foot (x > 0, z < 0.12)
        foot_pts = [p for p in pts if p[0] > 0.0 and p[2] < 0.12]
        report["left_foot_m"] = _bbox(foot_pts)

    # Also measure face FBX if present
    face_fbx = REF_DIR / "SKM_MH_AverageMale_Face.fbx"
    if face_fbx.is_file():
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=str(face_fbx))
        face_pts: list[tuple[float, float, float]] = []
        for obj in set(bpy.data.objects) - before:
            if obj.type == "MESH":
                face_pts.extend(_world_verts(obj))
        report["face_bbox_m"] = _bbox(face_pts)

    # Measure any exported reference cloth files (.obj / .fbx / .glb)
    for ext in ("*.obj", "*.glb", "*.fbx"):
        for fpath in sorted(REF_DIR.glob(ext)):
            if fpath.name.startswith("SKM_MH_AverageMale_"):
                continue
            before = set(bpy.data.objects)
            try:
                if fpath.suffix.lower() == ".obj":
                    bpy.ops.wm.obj_import(filepath=str(fpath))
                elif fpath.suffix.lower() == ".glb":
                    bpy.ops.import_scene.gltf(filepath=str(fpath))
                elif fpath.suffix.lower() == ".fbx":
                    bpy.ops.import_scene.fbx(filepath=str(fpath))
                c_pts: list[tuple[float, float, float]] = []
                tris = 0
                for obj in set(bpy.data.objects) - before:
                    if obj.type == "MESH":
                        c_pts.extend(_world_verts(obj))
                        tris += sum(max(1, len(p.vertices) - 2) for p in obj.data.polygons)
                report["cloth_meshes"][fpath.name] = {
                    "bbox_m": _bbox(c_pts),
                    "tris": tris,
                }
            except Exception as exc:
                report["cloth_meshes"][fpath.name] = {"error": str(exc)}

    out_json = REF_DIR / "blender_mannequin_metrics.json"
    out_json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"[InspectMH] Wrote {out_json}")
    print(json.dumps({
        "body_bbox_m": report["body_bbox_m"],
        "face_bbox_m": report["face_bbox_m"],
        "left_foot_m": report["left_foot_m"],
        "bones_count": len(report["bones_world_m"]),
        "cloth_meshes": list(report["cloth_meshes"].keys()),
    }, indent=2))


if __name__ == "__main__":
    main()
