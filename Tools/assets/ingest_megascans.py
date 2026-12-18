#!/usr/bin/env python3
"""Ingests Megascans / Fab surfaces, rocks, cliffs, and foliage into SpaceGame's planet pipeline.

Usage:
    python3 Tools/assets/ingest_megascans.py            scan SourceAssets/megascans/ and write manifest.json
    python3 Tools/assets/ingest_megascans.py --prepare  also run Blender prep on any new 3D meshes

How to add Megascans from Fab (or Quixel Bridge):
  1. Surfaces (terrain ground layers):
     Export a 2K/4K Megascans surface into SourceAssets/megascans/surfaces/<layer_or_id>/
     (e.g. SourceAssets/megascans/surfaces/Rock/ or map its id in Tools/assets/megascans.json).
     Standard Fab/Quixel filenames (*_Albedo.*, *_BaseColor.*, *_Normal.*, *_Roughness.*, *_AO.*, *_ORM.*)
     are discovered automatically, calibrated for SpaceGame's 100k lux daylight exposure (mean linear albedo
     measured automatically), and picked up by Tools/unreal/build_content.py (M_PlanetGround).
  2. 3D Assets (boulders, cliffs, crags, grass, bushes, trees):
     Export FBX/GLB/GLTF + textures into SourceAssets/megascans/assets/<kind>_<name>/
     where <kind> matches PlanetActor's cover kinds (rock, crag, shorerock, aridrock, bush, fern, plant,
     flower, grass, tree_broad, tree_conifer, tree_dry, or volcanic/desert/ice tags).
     Running this script prepares clean meter-scale +Z-up meshes + packed textures under
     SourceAssets/prepared/megascans/, and `python3 Tools/ue.py content` imports them into
     /Game/Megascans/Cover or /Game/Megascans/Trees (which PlanetActor.cpp loads with priority over
     Poly Haven stand-ins and build_cover() never deletes).
"""

import argparse
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
MEGA_DIR = PROJECT / "SourceAssets" / "megascans"
PREPARED_DIR = PROJECT / "SourceAssets" / "prepared" / "megascans"
CONFIG_PATH = PROJECT / "Tools" / "assets" / "megascans.json"
MANIFEST_PATH = MEGA_DIR / "manifest.json"

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".tga", ".exr"}
MESH_EXTS = {".glb", ".gltf", ".fbx", ".obj"}

SURFACE_LAYERS = ("Grass", "Forest", "Rock", "Sand", "Snow", "Dry", "Bare")
COVER_KINDS = (
    "rock", "crag", "shorerock", "aridrock", "aridbush", "aridplant", "aridtree",
    "bush", "thicket", "fern", "plant", "flower", "grass", "deadwood", "branch", "understory",
)


def srgb_to_linear(v):
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def measure_mean_linear(image_path):
    """Estimates the mean linear RGB of a diffuse/albedo map for 100k lux daylight calibration."""
    try:
        from PIL import Image
        with Image.open(image_path) as img:
            rgb = img.convert("RGB").resize((64, 64))
            pixels = list(rgb.getdata())
            r = sum(srgb_to_linear(p[0] / 255.0) for p in pixels) / len(pixels)
            g = sum(srgb_to_linear(p[1] / 255.0) for p in pixels) / len(pixels)
            b = sum(srgb_to_linear(p[2] / 255.0) for p in pixels) / len(pixels)
            return [round(max(r, 0.01), 4), round(max(g, 0.01), 4), round(max(b, 0.01), 4)]
    except Exception:
        return [0.22, 0.20, 0.16]


def find_texture(directory, patterns):
    files = [p for p in directory.rglob("*") if p.is_file() and p.suffix.lower() in IMAGE_EXTS]
    for pattern in patterns:
        rx = re.compile(pattern, re.IGNORECASE)
        for p in sorted(files):
            if rx.search(p.stem):
                return p
    return None


def scan_surface(directory):
    albedo = find_texture(directory, [r"(albedo|basecolor|base_color|diffuse|diff|col)$", r"(albedo|basecolor|diff)"])
    normal = find_texture(directory, [r"(normal_dx|nor_dx|normal)", r"(nor_gl|nrm)"])
    arm = find_texture(directory, [r"(arm|orm|ordp|packed)", r"roughness"])
    if not albedo:
        return None
    is_gl_normal = normal is not None and ("_gl" in normal.stem.lower() or "opengl" in normal.stem.lower())
    return {
        "albedo": str(albedo.relative_to(PROJECT)),
        "normal": str(normal.relative_to(PROJECT)) if normal else None,
        "normal_gl": is_gl_normal,
        "arm": str(arm.relative_to(PROJECT)) if arm else None,
        "mean_linear": measure_mean_linear(albedo),
    }


def guess_kind(name):
    low = name.lower()
    if any(tok in low for tok in ("tree", "pine", "fir", "oak", "birch", "spruce")):
        return "tree"
    for kind in COVER_KINDS:
        if low.startswith(kind + "_") or f"_{kind}" in low or kind in low:
            return kind
    if any(tok in low for tok in ("cliff", "outcrop", "mesa", "spire", "basalt")):
        return "crag"
    if any(tok in low for tok in ("boulder", "stone", "pebble", "lava", "ice")):
        return "rock"
    if any(tok in low for tok in ("shrub", "scrub", "hedge")):
        return "bush"
    return "rock"


def scan_asset(directory, prepare=False):
    meshes = [p for p in sorted(directory.rglob("*")) if p.is_file() and p.suffix.lower() in MESH_EXTS and "lod" not in p.stem.lower()]
    if not meshes:
        meshes = [p for p in sorted(directory.rglob("*")) if p.is_file() and p.suffix.lower() in MESH_EXTS]
    if not meshes:
        return None
    albedo = find_texture(directory, [r"(albedo|basecolor|base_color|diffuse|diff)$", r"(albedo|basecolor|diff)"])
    normal = find_texture(directory, [r"(normal|nor_gl|nor_dx|nrm)"])
    opacity = find_texture(directory, [r"(opacity|alpha|mask)"])
    arm = find_texture(directory, [r"(arm|orm|ordp|roughness)"])
    if not albedo:
        return None

    kind = guess_kind(directory.name)
    mesh_file = meshes[0]
    prepared_mesh = None
    if prepare and mesh_file.suffix.lower() in {".glb", ".gltf", ".fbx"}:
        out_dir = PREPARED_DIR / directory.name
        out_dir.mkdir(parents=True, exist_ok=True)
        prep_script = PROJECT / "Tools" / "blender" / "prepare_model.py"
        if prep_script.exists() and mesh_file.suffix.lower() in {".glb", ".gltf"}:
            cmd = ["blender", "-b", "--factory-startup", "--python-exit-code", "1", "-P", str(prep_script), "--", str(mesh_file), str(out_dir)]
            res = subprocess.run(cmd, capture_output=True, text=True)
            if res.returncode == 0 and (out_dir / "report.json").exists():
                prepared_mesh = str(out_dir.relative_to(PROJECT))

    is_gl_normal = normal is not None and ("_gl" in normal.stem.lower() or "opengl" in normal.stem.lower())
    return {
        "id": directory.name,
        "kind": kind,
        "mesh": str(mesh_file.relative_to(PROJECT)),
        "prepared_dir": prepared_mesh,
        "albedo": str(albedo.relative_to(PROJECT)),
        "normal": str(normal.relative_to(PROJECT)) if normal else None,
        "normal_gl": is_gl_normal,
        "opacity": str(opacity.relative_to(PROJECT)) if opacity else None,
        "arm": str(arm.relative_to(PROJECT)) if arm else None,
        "mean_linear": measure_mean_linear(albedo),
    }


def main():
    parser = argparse.ArgumentParser(description="Scan and prepare Megascans/Fab assets for SpaceGame.")
    parser.add_argument("--prepare", action="store_true", help="Run Blender prep on 3D meshes")
    args = parser.parse_args()

    (MEGA_DIR / "surfaces").mkdir(parents=True, exist_ok=True)
    (MEGA_DIR / "assets").mkdir(parents=True, exist_ok=True)

    config = {"surfaces": {}, "assets": []}
    if CONFIG_PATH.exists():
        config = json.loads(CONFIG_PATH.read_text())

    surfaces = {}
    surfaces_root = MEGA_DIR / "surfaces"
    # Direct layer folders (e.g. SourceAssets/megascans/surfaces/Rock/) or explicit config mappings
    for layer in SURFACE_LAYERS:
        mapped = config.get("surfaces", {}).get(layer)
        candidate = surfaces_root / mapped if mapped else surfaces_root / layer
        if not candidate.exists():
            candidate = surfaces_root / layer.lower()
        if candidate.is_dir():
            found = scan_surface(candidate)
            if found:
                surfaces[layer] = found

    assets = []
    assets_root = MEGA_DIR / "assets"
    if assets_root.is_dir():
        for entry in sorted(assets_root.iterdir()):
            if entry.is_dir():
                found = scan_asset(entry, prepare=args.prepare)
                if found:
                    assets.append(found)

    manifest = {
        "surfaces": surfaces,
        "assets": assets,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"[megascans] manifest written: {len(surfaces)} surface overrides, {len(assets)} 3D assets -> {MANIFEST_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
