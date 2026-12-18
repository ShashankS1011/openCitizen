#!/usr/bin/env python3
"""Export exact sculpted interior ceiling luminaires from Blender to GLB for UE 5.8 parity.

Exports the EXACT sculpted lathe meshes used in `render_interior_24_showcase.py`:
  1. `arch_hanging_lantern_kharis.glb`    — Ornate brass desert hanging lantern w/ warm 2400K glowing core
  2. `arch_pendant_dome_industrial.glb`   — Wide industrial steel lathe dome shade w/ warm glowing bulb & rod

Run headless on AWS Machine #1 (NEVER locally on Mac):
    flock /tmp/blender_gpu.lock /opt/blender/blender --background --python Tools/blender/export_interior_luminaires.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy  # type: ignore

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = REPO_ROOT / "SourceAssets" / "generated" / "arch_interior_furniture"
sys.path.insert(0, str(REPO_ROOT / "Tools" / "blender"))


def _clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _make_mat(name: str, rgba: tuple[float, float, float], metallic: float = 0.0, roughness: float = 0.4, emission: tuple[float, float, float] | None = None, emi_strength: float = 6.0):
    m = bpy.data.materials.new(name=name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*rgba, 1.0)
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
        if emission is not None:
            bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
            bsdf.inputs["Emission Strength"].default_value = emi_strength
    return m


def _add_lathe(name: str, origin: tuple[float, float, float], profile: list[tuple[float, float]], mat, segs: int = 20):
    verts: list[tuple[float, float, float]] = []
    faces: list[tuple[int, ...]] = []
    ox, oy, oz = origin
    for r, z in profile:
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            verts.append((ox + r * math.cos(a), oy + r * math.sin(a), oz + z))
    for ring in range(len(profile) - 1):
        base0 = ring * segs
        base1 = (ring + 1) * segs
        for i in range(segs):
            ni = (i + 1) % segs
            faces.append((base0 + i, base0 + ni, base1 + ni, base1 + i))
    # Cap bottom and top
    faces.append(tuple(range(segs - 1, -1, -1)))
    top_base = (len(profile) - 1) * segs
    faces.append(tuple(top_base + i for i in range(segs)))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def _add_box(name: str, center: tuple[float, float, float], size: tuple[float, float, float], mat):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=center)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    return obj


def _join_and_export(objs: list, out_glb: Path) -> None:
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    out_glb.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(out_glb),
        export_format="GLB",
        use_selection=True,
        export_materials="EXPORT",
        export_normals=True,
        export_texcoords=True,
    )
    print(f"[export_luminaires] Exported {out_glb.name} ({out_glb.stat().st_size:,} bytes)")


def export_kharis_lantern() -> None:
    _clear_scene()
    m_brass = _make_mat("ARCH_lantern_brass", (0.76, 0.54, 0.22), metallic=0.86, roughness=0.30)
    m_glow = _make_mat("ARCH_emi_warm_lantern", (1.0, 0.78, 0.40), metallic=0.0, roughness=0.18, emission=(1.0, 0.74, 0.32), emi_strength=8.0)

    objs = []
    # Ornate Kharis hammered-brass desert hanging lantern (centered at Z=0 matching Detail.LocalCenterM)
    objs.append(_add_lathe("Lantern_Finial", (0.0, 0.0, -0.22), [
        (0.015, 0.00), (0.045, 0.03), (0.095, 0.06), (0.125, 0.08),
    ], m_brass, segs=16))
    objs.append(_add_lathe("Lantern_Core", (0.0, 0.0, -0.14), [
        (0.095, 0.00), (0.115, 0.06), (0.115, 0.16), (0.095, 0.22),
    ], m_glow, segs=16))
    objs.append(_add_lathe("Lantern_Dome", (0.0, 0.0, 0.08), [
        (0.145, 0.00), (0.155, 0.025), (0.115, 0.085), (0.055, 0.13), (0.022, 0.16),
    ], m_brass, segs=16))
    # 4 vertical brass cage ribs around glowing core
    for i in range(4):
        a = i * math.pi * 0.5
        rx = 0.122 * math.cos(a)
        ry = 0.122 * math.sin(a)
        objs.append(_add_box(f"Lantern_Rib_{i}", (rx, ry, -0.03), (0.016, 0.016, 0.23), m_brass))
    # Top stem
    objs.append(_add_box("Lantern_Stem", (0.0, 0.0, 0.28), (0.022, 0.022, 0.12), m_brass))
    _join_and_export(objs, OUT_DIR / "arch_hanging_lantern_kharis.glb")


def export_industrial_pendant() -> None:
    _clear_scene()
    m_steel = _make_mat("ARCH_pendant_dark_steel", (0.22, 0.24, 0.27), metallic=0.72, roughness=0.38)
    m_bulb = _make_mat("ARCH_emi_warm_window", (1.0, 0.88, 0.66), metallic=0.0, roughness=0.15, emission=(1.0, 0.86, 0.58), emi_strength=8.5)

    objs = []
    # Exact wide industrial lathe dome shade from render_interior_24_showcase.py::add_pendant_lamp
    objs.append(_add_lathe("Pendant_Shade", (0.0, 0.0, 0.02), [
        (0.26, 0.00), (0.25, 0.03), (0.21, 0.10), (0.12, 0.19), (0.045, 0.24),
    ], m_steel, segs=24))
    objs.append(_add_lathe("Pendant_Bulb", (0.0, 0.0, -0.04), [
        (0.042, 0.00), (0.075, 0.045), (0.062, 0.10), (0.030, 0.13),
    ], m_bulb, segs=16))
    objs.append(_add_box("Pendant_Stem", (0.0, 0.0, 0.30), (0.024, 0.024, 0.12), m_steel))
    _join_and_export(objs, OUT_DIR / "arch_pendant_dome_industrial.glb")


if __name__ == "__main__":
    export_kharis_lantern()
    export_industrial_pendant()
