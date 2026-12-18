#!/usr/bin/env python3
"""Downloads SpaceGame's canonical 15 real CC0 scanned PBR material sets from
Poly Haven's public REST API (https://api.polyhaven.com) and generates crisp
2048x2048 RGBA sci-fi decal sheets.

Outputs under SourceAssets/pbr_library/:
  - <mat_id>/{col,nor_gl,rough,ao,disp[,metal]}.jpg   (15 canonical CC0 scans)
  - decals/scifi_pad_markings.png                     (2048x2048 RGBA, ZERO 'H'!)
  - decals/decal_grime_leaks.png                      (2048x2048 RGBA)
  - decals/decal_stencils.png                         (2048x2048 RGBA)
  - manifest.json                                     (canonical lookup & metadata)
  - CREDITS_CC0.md                                    (Poly Haven CC0 attribution)

Usage:
  python3 Tools/assets/fetch_pbr_library.py                  # default 2k + decals
  python3 Tools/assets/fetch_pbr_library.py --res 4k         # 4k pull for UE5
  python3 Tools/assets/fetch_pbr_library.py --decals-only    # rebuild decals only
  python3 Tools/assets/fetch_pbr_library.py --dry-run        # show download plan
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
import urllib.request
from pathlib import Path
from typing import Any

PROJECT = Path(__file__).resolve().parents[2]
LIB_DIR = PROJECT / "SourceAssets" / "pbr_library"
DECALS_DIR = LIB_DIR / "decals"
MANIFEST_PATH = LIB_DIR / "manifest.json"
CREDITS_PATH = LIB_DIR / "CREDITS_CC0.md"

API = "https://api.polyhaven.com"
HEADERS = {"User-Agent": "SpaceGameAssetPipeline/1.0"}

# Map Poly Haven map keys -> canonical filename stems
MAP_SLOTS = [
    ("Diffuse", "col", True),
    ("nor_gl", "nor_gl", True),
    ("Rough", "rough", True),
    ("AO", "ao", False),
    ("Displacement", "disp", False),
    ("Metal", "metal", False),
]

# Exact 15 guaranteed canonical SpaceGame material IDs -> curated Poly Haven CC0 scans
CANONICAL_MATERIALS: list[dict[str, Any]] = [
    {
        "id": "adobe_plaster",
        "polyhaven_id": "clay_plaster",
        "category": "masonry",
        "description": "Weathered cracked adobe clay stucco/plaster wall (Frontier / Mos Espa domes & walls)",
        "is_metal": False,
        "default_metallic": 0.0,
        "rough_clamp": [0.68, 0.96],
        "physical_size_m": 2.0,
        "default_tint": [1.0, 1.0, 1.0],
        "bump_default": 0.9,
    },
    {
        "id": "corrugated_rust",
        "polyhaven_id": "rusty_corrugated_iron",
        "category": "metal",
        "description": "Rusted corrugated iron sheet metal (Shanty roofs, patches, shacks)",
        "is_metal": True,
        "default_metallic": 0.58,
        "rough_clamp": [0.42, 0.92],
        "physical_size_m": 2.0,
        "default_tint": [1.0, 1.0, 1.0],
        "bump_default": 1.0,
    },
    {
        "id": "sandstone_block",
        "polyhaven_id": "sandstone_blocks_05",
        "category": "masonry",
        "description": "Dusty weathered sandstone blocks / desert masonry",
        "is_metal": False,
        "default_metallic": 0.0,
        "rough_clamp": [0.72, 0.96],
        "physical_size_m": 3.0,
        "default_tint": [1.0, 1.0, 1.0],
        "bump_default": 1.0,
    },
    {
        "id": "weathered_wood",
        "polyhaven_id": "wood_planks",
        "category": "wood",
        "description": "Sun-bleached weathered timber planks / rafters",
        "is_metal": False,
        "default_metallic": 0.0,
        "rough_clamp": [0.65, 0.94],
        "physical_size_m": 1.5,
        "default_tint": [1.0, 1.0, 1.0],
        "bump_default": 0.95,
    },
    {
        "id": "canvas_tarp",
        "polyhaven_id": "hessian_230",
        "category": "fabric",
        "description": "Coarse woven burlap / canvas awning tarp cloth",
        "is_metal": False,
        "default_metallic": 0.0,
        "rough_clamp": [0.78, 0.97],
        "physical_size_m": 0.45,
        "default_tint": [1.0, 1.0, 1.0],
        "bump_default": 0.85,
    },
    {
        "id": "desert_dirt",
        "polyhaven_id": "dry_ground_01",
        "category": "terrain",
        "description": "Dry cracked sandy desert ground / dusty courtyard",
        "is_metal": False,
        "default_metallic": 0.0,
        "rough_clamp": [0.80, 0.98],
        "physical_size_m": 4.0,
        "default_tint": [1.0, 1.0, 1.0],
        "bump_default": 1.0,
    },
    {
        "id": "cliff_rock",
        "polyhaven_id": "dark_rock_02",
        "category": "rock",
        "description": "Rough fractured dark basalt / granite cliff rock (mines, caves, cliffs)",
        "is_metal": False,
        "default_metallic": 0.0,
        "rough_clamp": [0.70, 0.96],
        "physical_size_m": 2.5,
        "default_tint": [1.0, 1.0, 1.0],
        "bump_default": 1.15,
    },
    {
        "id": "red_cliff_rock",
        "polyhaven_id": "rock_boulder_cracked",
        "category": "rock",
        "description": "Stratified red/ochre canyon rock / sandstone cliff",
        "is_metal": False,
        "default_metallic": 0.0,
        "rough_clamp": [0.72, 0.96],
        "physical_size_m": 2.2,
        "default_tint": [1.0, 0.82, 0.68],
        "bump_default": 1.15,
    },
    {
        "id": "concrete_brutalist",
        "polyhaven_id": "concrete_wall_007",
        "category": "concrete",
        "description": "Rough poured weathered architectural concrete",
        "is_metal": False,
        "default_metallic": 0.0,
        "rough_clamp": [0.64, 0.94],
        "physical_size_m": 2.2,
        "default_tint": [1.0, 1.0, 1.0],
        "bump_default": 0.95,
    },
    {
        "id": "painted_steel",
        "polyhaven_id": "rusty_painted_metal",
        "category": "metal",
        "description": "Worn/scratched industrial painted steel plate",
        "is_metal": True,
        "default_metallic": 0.42,
        "rough_clamp": [0.38, 0.86],
        "physical_size_m": 2.2,
        "default_tint": [1.0, 1.0, 1.0],
        "bump_default": 0.9,
    },
    {
        "id": "dark_metal",
        "polyhaven_id": "metal_plate",
        "category": "metal",
        "description": "Dark cast iron / gunmetal / rusty bolted steel frame",
        "is_metal": True,
        "default_metallic": 0.82,
        "rough_clamp": [0.34, 0.78],
        "physical_size_m": 1.0,
        "default_tint": [0.58, 0.60, 0.64],
        "bump_default": 0.95,
    },
    {
        "id": "rusty_grate",
        "polyhaven_id": "metal_grate_rusty",
        "category": "metal",
        "description": "Industrial rusted metal grating / steel deck floor",
        "is_metal": True,
        "default_metallic": 0.72,
        "rough_clamp": [0.40, 0.88],
        "physical_size_m": 0.75,
        "default_tint": [1.0, 1.0, 1.0],
        "bump_default": 1.1,
    },
    {
        "id": "interior_plaster",
        "polyhaven_id": "painted_plaster_wall",
        "category": "interior",
        "description": "Warm worn interior plaster/concrete for navigable rooms",
        "is_metal": False,
        "default_metallic": 0.0,
        "rough_clamp": [0.62, 0.92],
        "physical_size_m": 2.0,
        "default_tint": [0.96, 0.94, 0.90],
        "bump_default": 0.75,
    },
    {
        "id": "brushed_titanium",
        "polyhaven_id": "metal_plate_02",
        "category": "metal",
        "description": "Clean satin brushed architectural metal / titanium cladding",
        "is_metal": True,
        "default_metallic": 0.88,
        "rough_clamp": [0.24, 0.56],
        "physical_size_m": 2.0,
        "default_tint": [0.84, 0.87, 0.91],
        "bump_default": 0.55,
    },
    {
        "id": "asphalt_pad",
        "polyhaven_id": "asphalt_02",
        "category": "terrain",
        "description": "Weathered cracked tarmac / concrete landing pad deck",
        "is_metal": False,
        "default_metallic": 0.0,
        "rough_clamp": [0.70, 0.96],
        "physical_size_m": 3.0,
        "default_tint": [1.0, 1.0, 1.0],
        "bump_default": 1.0,
    },
]


# ---------------------------------------------------------------------------
# Poly Haven REST API Helpers
# ---------------------------------------------------------------------------

def get_json(url: str) -> Any:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.load(resp)


def md5_of(path: Path) -> str:
    digest = hashlib.md5()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def download_file(url: str, target: Path, expected_md5: str | None = None) -> bool:
    """Downloads URL to target with atomic rename and optional MD5 verification."""
    if target.exists():
        if expected_md5 is None or md5_of(target) == expected_md5:
            return False
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(target.suffix + ".part")
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=180) as resp, partial.open("wb") as fh:
        for block in iter(lambda: resp.read(1 << 20), b""):
            fh.write(block)
    if expected_md5 and md5_of(partial) != expected_md5:
        partial.unlink(missing_ok=True)
        raise RuntimeError(f"MD5 mismatch for {target} from {url}")
    partial.replace(target)
    return True


def fetch_materials(
    resolution: str = "2k",
    only: set[str] | None = None,
    dry_run: bool = False,
) -> dict[str, dict[str, Any]]:
    """Fetches canonical scanned PBR materials from Poly Haven CC0 API."""
    print(f"[pbr_library] Querying Poly Haven CC0 catalog (target res={resolution})...", flush=True)
    catalog = get_json(f"{API}/assets?t=textures")

    existing_manifest: dict[str, Any] = {}
    if MANIFEST_PATH.exists():
        try:
            existing_manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        except Exception:
            existing_manifest = {}

    materials_out: dict[str, dict[str, Any]] = dict(existing_manifest.get("materials", {}))
    total_bytes = 0
    fetched_count = 0
    cached_count = 0

    for spec in CANONICAL_MATERIALS:
        mat_id = spec["id"]
        if only and mat_id not in only:
            continue
        ph_id = spec["polyhaven_id"]
        if ph_id not in catalog:
            raise RuntimeError(f"Poly Haven texture '{ph_id}' (for {mat_id}) not found in live catalog!")

        cat_info = catalog[ph_id]
        files_info = get_json(f"{API}/files/{ph_id}")

        # Pick requested resolution, falling back gracefully to 2k if 4k unavailable
        chosen_res = resolution
        mat_dir = LIB_DIR / mat_id
        maps_rel: dict[str, str] = {}
        map_meta: dict[str, dict[str, Any]] = {}

        for ph_key, canon_stem, required in MAP_SLOTS:
            if ph_key not in files_info:
                if required:
                    raise RuntimeError(f"Poly Haven '{ph_id}' missing required map '{ph_key}'")
                continue
            res_dict = files_info[ph_key].get(chosen_res) or files_info[ph_key].get("2k")
            if not res_dict:
                if required:
                    raise RuntimeError(f"Poly Haven '{ph_id}' map '{ph_key}' missing {chosen_res}/2k")
                continue

            # Prefer jpg for fast VRAM/rsync, fall back to png if jpg unavailable
            if "jpg" in res_dict:
                fmt = "jpg"
            elif "png" in res_dict:
                fmt = "png"
            else:
                fmt = next(iter(res_dict.keys()))

            entry = res_dict[fmt]
            rel_path = f"{mat_id}/{canon_stem}.{fmt}"
            target = LIB_DIR / rel_path
            size_b = int(entry.get("size", 0))
            total_bytes += size_b

            if dry_run:
                print(f"  [dry-run] {rel_path:34s} <- {ph_id}/{ph_key} ({chosen_res} {fmt}, {size_b/1e6:.2f} MB)")
            else:
                did_dl = download_file(entry["url"], target, entry.get("md5"))
                if did_dl:
                    fetched_count += 1
                    print(f"  fetched {rel_path:34s} ({size_b/1e6:.2f} MB) [{ph_id}]", flush=True)
                else:
                    cached_count += 1

            maps_rel[canon_stem] = rel_path
            map_meta[canon_stem] = {
                "source_key": ph_key,
                "url": entry["url"],
                "md5": entry.get("md5", ""),
                "size": size_b,
                "format": fmt,
            }

        authors = list(cat_info.get("authors", {}).keys())
        dims_mm = cat_info.get("dimensions")
        materials_out[mat_id] = {
            "id": mat_id,
            "polyhaven_id": ph_id,
            "polyhaven_name": cat_info.get("name", ph_id),
            "polyhaven_url": f"https://polyhaven.com/a/{ph_id}",
            "authors": authors,
            "license": "CC0 1.0 Universal",
            "resolution": chosen_res,
            "category": spec["category"],
            "description": spec["description"],
            "is_metal": spec["is_metal"],
            "default_metallic": spec["default_metallic"],
            "rough_clamp": spec["rough_clamp"],
            "physical_size_m": spec["physical_size_m"],
            "scan_dimensions_mm": dims_mm,
            "default_tint": spec["default_tint"],
            "bump_default": spec["bump_default"],
            "maps": maps_rel,
            "map_sources": map_meta,
        }

    print(
        f"[pbr_library] Material textures total={total_bytes/1e6:.1f} MB "
        f"(downloaded={fetched_count}, cached={cached_count})",
        flush=True,
    )
    return materials_out


# ---------------------------------------------------------------------------
# Crisp 2048x2048 High-Resolution Sci-Fi Decal Generator (PIL + NumPy)
# ---------------------------------------------------------------------------

def _draw_stencil_text(
    draw,
    text: str,
    cx: float,
    cy: float,
    height: float,
    color: tuple[int, int, int, int],
    stroke_ratio: float = 0.145,
    letter_spacing: float = 1.38,
    align: str = "center",
) -> None:
    """Use the same figures as cast deck plates, in image-space coordinates."""
    if (__package__ or "").startswith("Tools."):
        from Tools.site_letters.paint import coverage
    else:
        from pathlib import Path as _Path
        import sys as _sys
        _tools = str(_Path(__file__).resolve().parents[1])
        if _tools not in _sys.path:
            _sys.path.insert(0, _tools)
        from site_letters.paint import coverage
    from PIL import Image
    if not text.strip():
        return
    width = max(1,round((1. + (len(text)-1)*letter_spacing) * height*5./7.))
    style = "transit" if stroke_ratio >= .15 else "civic"
    mask = coverage(text, width, max(1,round(height)), style)
    left = cx - {"center": .5, "right": 1.}.get(align, .0)*width
    pos = (round(left), round(cy - mask.shape[0]*.5))
    draw.bitmap(pos, Image.fromarray((mask*255+.5).astype("uint8")), fill=color)


def _fbm_2d(h: int, w: int, seed: int, octaves: int = 4, base_grid: int = 8) -> "Any":
    import numpy as np
    from PIL import Image

    rng = np.random.default_rng(seed)
    acc = np.zeros((h, w), dtype=np.float32)
    amp = 0.5
    norm = 0.0
    for i in range(octaves):
        g = base_grid * (2 ** i)
        coarse = rng.random((g, g), dtype=np.float32)
        pil_c = Image.fromarray((coarse * 255.0).astype(np.uint8), mode="L")
        up = np.asarray(pil_c.resize((w, h), Image.Resampling.BICUBIC), dtype=np.float32) / 255.0
        acc += up * amp
        norm += amp
        amp *= 0.5
    return acc / max(norm, 1e-6)


def _apply_paint_wear(rgba_img, seed: int, strength: float = 0.28):
    """Chips and scuffs painted decal alpha so real underlying tarmac/steel grit shows through."""
    import numpy as np
    from PIL import Image

    arr = np.asarray(rgba_img, dtype=np.float32)
    h, w, _ = arr.shape
    noise_macro = _fbm_2d(h, w, seed=seed, octaves=4, base_grid=12)
    noise_fine = _fbm_2d(h, w, seed=seed + 71, octaves=3, base_grid=64)
    wear = np.clip((noise_macro * 0.65 + noise_fine * 0.35 - (0.58 - strength * 0.45)) * 2.8, 0.0, 1.0)
    # Erode alpha gently in chipped patches while keeping lettering super legible
    arr[:, :, 3] = np.clip(arr[:, :, 3] * (1.0 - wear * strength * 1.15), 0.0, 255.0)
    # Subtle dusty luminance breakup on painted strokes
    dust = (noise_fine - 0.5) * 18.0
    arr[:, :, 0] = np.clip(arr[:, :, 0] + dust, 0.0, 255.0)
    arr[:, :, 1] = np.clip(arr[:, :, 1] + dust * 0.9, 0.0, 255.0)
    arr[:, :, 2] = np.clip(arr[:, :, 2] + dust * 0.75, 0.0, 255.0)
    return Image.fromarray(arr.astype(np.uint8), mode="RGBA")


def _octagon_points(cx: float, cy: float, r: float, rot_deg: float = 22.5) -> list[tuple[float, float]]:
    pts = []
    for k in range(8):
        ang = math.radians(rot_deg + k * 45.0)
        pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    return pts


def generate_scifi_pad_markings(out_path: Path, size: int = 2048) -> None:
    """Generates a crisp 2048x2048 RGBA sci-fi starport landing pad decal.

    Features:
      - Chamfered perimeter safety frame + weathered yellow/charcoal hazard stripes
      - 4 heavy corner approach alignment brackets + range tick marks
      - Directional approach chevrons (>>>) on entry axis
      - Double concentric octagonal targeting reticle with 45-degree precision ticks
      - Central recessed dark metallic octagonal exhaust grate / blast deflector
      - Bold stenciled pad ID '01' and technical callouts ('PAD 01', 'MAG-LOCK')
      - STRICTLY ZERO HELICOPTER 'H' ANYWHERE!
    """
    import numpy as np
    from PIL import Image, ImageDraw

    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")
    cx = cy = size * 0.5

    amber = (224, 158, 34, 240)
    amber_dim = (196, 134, 28, 200)
    offwhite = (222, 224, 218, 228)
    charcoal = (24, 26, 28, 235)
    grate_dark = (18, 20, 23, 245)
    grate_rim = (76, 82, 88, 235)
    warn_red = (188, 52, 34, 225)

    # 1. Perimeter hazard caution frame (segmented bands on all 4 edges)
    margin = int(size * 0.055)
    band_w = int(size * 0.024)
    stripe_mask = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(stripe_mask, "RGBA")
    # Paint diagonal hazard stripes across full mask then clip to outer frame ring
    step = int(size * 0.028)
    for x in range(-size, size * 2, step * 2):
        poly = [(x, 0), (x + step, 0), (x + step + size, size), (x + size, size)]
        sdraw.polygon(poly, fill=amber)
        poly2 = [(x + step, 0), (x + step * 2, 0), (x + step * 2 + size, size), (x + step + size, size)]
        sdraw.polygon(poly2, fill=charcoal)

    frame_alpha = Image.new("L", (size, size), 0)
    fdraw = ImageDraw.Draw(frame_alpha)
    fdraw.rectangle([margin, margin, size - margin, size - margin], fill=235)
    fdraw.rectangle(
        [margin + band_w, margin + band_w, size - margin - band_w, size - margin - band_w],
        fill=0,
    )
    # Cut clean entry gaps on bottom/top/sides for aerospace deck look
    gap = int(size * 0.15)
    fdraw.rectangle([cx - gap, 0, cx + gap, size], fill=0)
    fdraw.rectangle([0, cy - gap, size, cy + gap], fill=0)

    stripe_arr = np.asarray(stripe_mask).copy()
    fa_arr = np.asarray(frame_alpha)
    stripe_arr[:, :, 3] = np.minimum(stripe_arr[:, :, 3], fa_arr)
    img.alpha_composite(Image.fromarray(stripe_arr, mode="RGBA"))

    # Crisp thin inner border line around landing deck
    ib = margin + band_w + int(size * 0.016)
    draw.rectangle([ib, ib, size - ib, size - ib], outline=offwhite, width=6)

    # 2. Heavy 4-corner aerospace approach brackets (L-shapes)
    br_in = margin + band_w + int(size * 0.048)
    br_len = int(size * 0.135)
    br_t = int(size * 0.022)
    for sx in (-1, 1):
        for sy in (-1, 1):
            x_c = cx + sx * (cx - br_in)
            y_c = cy + sy * (cy - br_in)
            # Horizontal arm
            x1 = x_c - sx * br_len
            draw.rectangle(
                [min(x_c, x1), min(y_c, y_c - sy * br_t), max(x_c, x1), max(y_c, y_c - sy * br_t)],
                fill=amber,
            )
            # Vertical arm
            y1 = y_c - sy * br_len
            draw.rectangle(
                [min(x_c, x_c - sx * br_t), min(y_c, y1), max(x_c, x_c - sx * br_t), max(y_c, y1)],
                fill=amber,
            )
            # Small inner alignment corner tick
            tx = x_c - sx * int(size * 0.042)
            ty = y_c - sy * int(size * 0.042)
            draw.rectangle([tx - 10, ty - 10, tx + 10, ty + 10], fill=offwhite)

    # 3. Directional approach chevrons (>>>) on bottom entry & top exit axes
    def draw_chevron(x_center: float, y_center: float, w: float, h: float, thick: float, direction: int, col):
        # direction = -1 points UP (toward center from bottom), +1 points DOWN (toward center from top)
        tip_y = y_center + direction * h * 0.5
        base_y = y_center - direction * h * 0.5
        pts = [
            (x_center - w * 0.5, base_y),
            (x_center, tip_y),
            (x_center + w * 0.5, base_y),
            (x_center + w * 0.5, base_y - direction * thick),
            (x_center, tip_y - direction * thick),
            (x_center - w * 0.5, base_y - direction * thick),
        ]
        draw.polygon(pts, fill=col)

    for k in range(3):
        # Bottom entry chevrons pointing UP into pad center
        draw_chevron(cx, size * (0.91 - k * 0.045), size * 0.145, size * 0.048, size * 0.017, -1, amber)
        # Top alignment chevrons pointing DOWN into pad center
        draw_chevron(cx, size * (0.09 + k * 0.045), size * 0.115, size * 0.040, size * 0.014, +1, amber_dim)

    # Left & right horizontal guide chevrons pointing inward
    def draw_chevron_horiz(x_center: float, y_center: float, w: float, h: float, thick: float, direction: int, col):
        tip_x = x_center + direction * w * 0.5
        base_x = x_center - direction * w * 0.5
        pts = [
            (base_x, y_center - h * 0.5),
            (tip_x, y_center),
            (base_x, y_center + h * 0.5),
            (base_x - direction * thick, y_center + h * 0.5),
            (tip_x - direction * thick, y_center),
            (base_x - direction * thick, y_center - h * 0.5),
        ]
        draw.polygon(pts, fill=col)

    for k in range(2):
        draw_chevron_horiz(size * (0.095 + k * 0.042), cy, size * 0.036, size * 0.11, size * 0.014, +1, offwhite)
        draw_chevron_horiz(size * (0.905 - k * 0.042), cy, size * 0.036, size * 0.11, size * 0.014, -1, offwhite)

    # 4. Double concentric octagonal targeting reticle
    r_outer = size * 0.305
    r_mid = size * 0.258
    r_inner = size * 0.185

    oct_outer = _octagon_points(cx, cy, r_outer)
    oct_mid = _octagon_points(cx, cy, r_mid)
    oct_inner = _octagon_points(cx, cy, r_inner)

    for pts, w_line, col in [
        (oct_outer, 22, amber),
        (oct_mid, 9, offwhite),
        (oct_inner, 14, amber_dim),
    ]:
        for i in range(8):
            p0 = pts[i]
            p1 = pts[(i + 1) % 8]
            draw.line([p0, p1], fill=col, width=w_line)
            rr = w_line * 0.48
            draw.ellipse([p0[0] - rr, p0[1] - rr, p0[0] + rr, p0[1] + rr], fill=col)

    # Precision radial azimuth ticks around outer octagon
    for deg in range(0, 360, 15):
        rad = math.radians(deg)
        is_card = (deg % 90 == 0)
        is_diag = (deg % 45 == 0)
        r0 = r_outer + (18 if not is_card else 12)
        r1 = r_outer + (72 if is_card else (48 if is_diag else 32))
        w_t = 16 if is_card else (10 if is_diag else 6)
        col = amber if is_card else offwhite
        draw.line(
            [(cx + r0 * math.cos(rad), cy + r0 * math.sin(rad)),
             (cx + r1 * math.cos(rad), cy + r1 * math.sin(rad))],
            fill=col,
            width=w_t,
        )

    # Cardinal targeting crosshair bars stopping cleanly outside exhaust ring
    for deg in (0, 180):
        rad = math.radians(deg)
        p0 = (cx + size * 0.145 * math.cos(rad), cy + size * 0.145 * math.sin(rad))
        p1 = (cx + size * 0.240 * math.cos(rad), cy + size * 0.240 * math.sin(rad))
        draw.line([p0, p1], fill=offwhite, width=14)
    for deg in (90, 270):
        rad = math.radians(deg)
        p0 = (cx + size * 0.145 * math.cos(rad), cy + size * 0.145 * math.sin(rad))
        p1 = (cx + size * 0.180 * math.cos(rad), cy + size * 0.180 * math.sin(rad))
        draw.line([p0, p1], fill=offwhite, width=14)

    # 5. Central recessed octagonal thruster exhaust grate (ZERO 'H'!)
    r_grate = size * 0.125
    oct_grate = _octagon_points(cx, cy, r_grate)
    draw.polygon(oct_grate, fill=grate_dark, outline=grate_rim)
    for i in range(8):
        draw.line([oct_grate[i], oct_grate[(i + 1) % 8]], fill=grate_rim, width=14)

    # Slotted radial/horizontal blast louvers inside center exhaust grate
    grate_mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(grate_mask).polygon(_octagon_points(cx, cy, r_grate - 14), fill=255)
    slots_layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    sldraw = ImageDraw.Draw(slots_layer, "RGBA")
    for sy_off in range(-int(r_grate), int(r_grate) + 1, 28):
        y_line = cy + sy_off
        sldraw.rectangle([cx - r_grate, y_line - 6, cx + r_grate, y_line + 6], fill=(56, 60, 66, 230))
        sldraw.rectangle([cx - r_grate, y_line + 6, cx + r_grate, y_line + 11], fill=(10, 12, 14, 240))
    # Cross structural struts over the exhaust grate (X-brace, NOT an H!)
    for deg in (45, 135):
        rad = math.radians(deg)
        sldraw.line(
            [(cx - r_grate * math.cos(rad), cy - r_grate * math.sin(rad)),
             (cx + r_grate * math.cos(rad), cy + r_grate * math.sin(rad))],
            fill=(70, 74, 80, 240),
            width=18,
        )
    # Center circular thermal sensor cap
    r_hub = int(size * 0.028)
    sldraw.ellipse([cx - r_hub, cy - r_hub, cx + r_hub, cy + r_hub], fill=(42, 46, 52, 245), outline=amber, width=6)

    sl_arr = np.asarray(slots_layer).copy()
    sl_arr[:, :, 3] = np.minimum(sl_arr[:, :, 3], np.asarray(grate_mask))
    img.alpha_composite(Image.fromarray(sl_arr, mode="RGBA"))

    # 6. Stenciled aerospace designations: large '01' in upper-left/lower-right quadrants + technical callouts
    # Keep both baselines off the octagon and corner stripes, including soft paint edges.
    _draw_stencil_text(draw, "01", size * 0.254, size * 0.219, size * 0.084, offwhite, stroke_ratio=0.16)
    _draw_stencil_text(draw, "01", size * 0.746, size * 0.781, size * 0.084, offwhite, stroke_ratio=0.16)
    _draw_stencil_text(draw, "PAD 01", cx, size * 0.706, size * 0.032, offwhite, stroke_ratio=0.15)
    _draw_stencil_text(draw, "MAG-LOCK", cx, size * 0.294, size * 0.025, amber, stroke_ratio=0.15)
    _draw_stencil_text(draw, "CLEAR 25M", size * 0.754, size * 0.240, size * 0.022, warn_red, stroke_ratio=0.15)
    _draw_stencil_text(draw, "SECTOR 04", size * 0.246, size * 0.760, size * 0.022, offwhite, stroke_ratio=0.15)

    # Apply subtle realistic weathered paint wear & scuffing
    img = _apply_paint_wear(img, seed=1042, strength=0.26)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "PNG")


def generate_grime_leaks(out_path: Path, size: int = 2048) -> None:
    """Generates a 2048x2048 RGBA sheet of vertical oil/rust/rain streak leaks & blast soot."""
    import numpy as np
    from PIL import Image

    rng = np.random.default_rng(2084)
    y_grid, x_grid = np.mgrid[0:size, 0:size].astype(np.float32) / float(size)

    # High-frequency horizontal variation stretched vertically for authentic drip streaks
    n_wide = _fbm_2d(size // 4, size, seed=301, octaves=4, base_grid=16)
    n_wide_full = np.asarray(
        Image.fromarray((n_wide * 255).astype(np.uint8), mode="L").resize((size, size), Image.Resampling.BILINEAR),
        dtype=np.float32,
    ) / 255.0
    n_fine = _fbm_2d(size, size, seed=309, octaves=4, base_grid=24)

    alpha = np.zeros((size, size), dtype=np.float32)
    rust_mix = np.zeros((size, size), dtype=np.float32)

    # Top half: vertical leak/rust drips from ledges, bolts, and window sills
    for _ in range(44):
        sx = float(rng.uniform(0.04, 0.96))
        sy = float(rng.uniform(0.02, 0.28))
        length = float(rng.uniform(0.14, 0.42))
        width = float(rng.uniform(0.006, 0.032))
        is_rust = float(rng.random() < 0.48)
        dx = np.abs(x_grid - sx)
        dy = y_grid - sy
        t = np.clip(dy / max(length, 1e-4), 0.0, 1.0)
        # Taper softly down the drip & modulate with vertical streak noise
        in_y = (dy >= 0.0) & (dy <= length)
        profile_x = np.exp(-((dx / (width * (1.0 - 0.35 * t + 0.25 * n_wide_full))) ** 2) * 3.0)
        profile_y = np.where(in_y, np.maximum(np.sin(np.clip(t, 0.0, 1.0) * math.pi), 0.0) ** 0.55 * (1.0 - 0.65 * t), 0.0)
        streak = profile_x * profile_y * (0.45 + 0.85 * n_fine)
        alpha = np.maximum(alpha, streak * float(rng.uniform(0.45, 0.92)))
        rust_mix = np.maximum(rust_mix, streak * is_rust)

    # Bottom half: circular exhaust vent soot plumes & thruster scorch stains
    for cx_s, cy_s, rad_s, inten, is_r in [
        (0.22, 0.74, 0.14, 0.85, 0.15),
        (0.52, 0.76, 0.16, 0.90, 0.25),
        (0.80, 0.72, 0.13, 0.80, 0.65),
    ]:
        dist = np.sqrt(((x_grid - cx_s) * 1.05) ** 2 + ((y_grid - cy_s) * 0.85) ** 2)
        plume = np.clip(1.0 - dist / rad_s, 0.0, 1.0) ** 1.7 * (0.45 + 0.75 * n_fine) * inten
        alpha = np.maximum(alpha, plume)
        rust_mix = np.maximum(rust_mix, plume * is_r)

    # Color: dark oil/soot charcoal blended with warm iron-oxide rust streaks
    soot_rgb = np.array([26.0, 23.0, 20.0], dtype=np.float32)
    rust_rgb = np.array([108.0, 44.0, 18.0], dtype=np.float32)
    rm = np.clip(rust_mix * 1.4, 0.0, 1.0)[:, :, None]
    rgb = soot_rgb * (1.0 - rm) + rust_rgb * rm + (n_fine[:, :, None] - 0.5) * 16.0

    rgba = np.zeros((size, size, 4), dtype=np.uint8)
    rgba[:, :, :3] = np.clip(rgb, 0.0, 255.0).astype(np.uint8)
    rgba[:, :, 3] = np.clip(alpha * 235.0, 0.0, 255.0).astype(np.uint8)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(rgba, mode="RGBA").save(out_path, "PNG")


def generate_stencils(out_path: Path, size: int = 2048) -> list[dict[str, Any]]:
    """Generates a 2048x2048 RGBA stencil sheet with 6 crisp weathered industrial signs."""
    from PIL import Image, ImageDraw

    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")

    offwhite = (228, 226, 218, 238)
    amber = (226, 156, 30, 240)
    warn_red = (196, 48, 32, 238)
    dark_plate = (22, 24, 26, 185)

    # 2 columns x 3 rows grid (each cell 1024 x 682)
    items = [
        ("SECTOR 04",    offwhite, amber,    "04-A"),
        ("AIRLOCK",      amber,    offwhite, "PRESSURIZED"),
        ("DANGER BLAST", warn_red, amber,    "STAND CLEAR"),
        ("PAD 01",       offwhite, amber,    "STARPORT DECK"),
        ("MINE SHAFT B", amber,    offwhite, "LEVEL 02"),
        ("CARGO BAY",    offwhite, amber,    "LOAD ZONE"),
    ]

    cell_w = size // 2
    cell_h = size // 3
    regions: list[dict[str, Any]] = []

    for idx, (label, primary_col, accent_col, sublabel) in enumerate(items):
        col = idx % 2
        row = idx // 2
        x0 = col * cell_w
        y0 = row * cell_h
        pad = 44
        bx0, by0, bx1, by1 = x0 + pad, y0 + pad, x0 + cell_w - pad, y0 + cell_h - pad
        cx = (bx0 + bx1) * 0.5
        cy = (by0 + by1) * 0.5

        # Subtle dark backing frame + corner ticks + top/bottom industrial rule bars
        draw.rectangle([bx0, by0, bx1, by1], fill=dark_plate, outline=accent_col, width=10)
        draw.rectangle([bx0 + 22, by0 + 22, bx1 - 22, by0 + 42], fill=accent_col)
        draw.rectangle([bx0 + 22, by1 - 42, bx1 - 22, by1 - 22], fill=accent_col)

        # Hazard accent strip for DANGER BLAST
        if "DANGER" in label:
            for sx in range(bx0 + 28, bx1 - 48, 56):
                draw.polygon(
                    [(sx, by0 + 22), (sx + 28, by0 + 22), (sx + 16, by0 + 42), (sx - 12, by0 + 42)],
                    fill=(20, 20, 22, 235),
                )

        # Fit main stencil text cleanly inside box width
        avail_w = (bx1 - bx0) - 90
        est_char_factor = (len(label) - 1) * 1.38 + 1.0
        max_h_from_w = (avail_w / max(est_char_factor, 1.0)) * (7.0 / 5.0)
        text_h = min(132.0, max_h_from_w)
        _draw_stencil_text(draw, label, cx, cy - 28, text_h, primary_col, stroke_ratio=0.155)
        _draw_stencil_text(draw, sublabel, cx, cy + 120, 44.0, accent_col, stroke_ratio=0.145)

        regions.append({
            "label": label,
            "uv_rect": [
                round(bx0 / size, 4),
                round(1.0 - by1 / size, 4),
                round(bx1 / size, 4),
                round(1.0 - by0 / size, 4),
            ],
        })

    img = _apply_paint_wear(img, seed=4096, strength=0.30)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "PNG")
    return regions


def build_decals() -> dict[str, Any]:
    """Generates all high-resolution 2048x2048 RGBA sci-fi decals."""
    DECALS_DIR.mkdir(parents=True, exist_ok=True)
    pad_path = DECALS_DIR / "scifi_pad_markings.png"
    grime_path = DECALS_DIR / "decal_grime_leaks.png"
    stencils_path = DECALS_DIR / "decal_stencils.png"

    print("[pbr_library] Generating 2048x2048 RGBA sci-fi decals...", flush=True)
    generate_scifi_pad_markings(pad_path, size=2048)
    print(f"  wrote {pad_path.relative_to(PROJECT)}", flush=True)
    generate_grime_leaks(grime_path, size=2048)
    print(f"  wrote {grime_path.relative_to(PROJECT)}", flush=True)
    stencil_regions = generate_stencils(stencils_path, size=2048)
    print(f"  wrote {stencils_path.relative_to(PROJECT)}", flush=True)

    return {
        "scifi_pad_markings": {
            "path": "decals/scifi_pad_markings.png",
            "resolution": [2048, 2048],
            "description": "Sci-fi starport landing pad graphic (octagonal reticle, chevrons, exhaust grate, PAD 01, zero helicopter H)",
        },
        "decal_grime_leaks": {
            "path": "decals/decal_grime_leaks.png",
            "resolution": [2048, 2048],
            "description": "Vertical rain/oil/rust streak leaks and exhaust vent soot smudges",
        },
        "decal_stencils": {
            "path": "decals/decal_stencils.png",
            "resolution": [2048, 2048],
            "description": "Weathered industrial stencil signage (SECTOR 04, AIRLOCK, DANGER BLAST, PAD 01, MINE SHAFT B, CARGO BAY)",
            "regions": stencil_regions,
        },
    }


def write_manifest_and_credits(materials: dict[str, dict[str, Any]], decals: dict[str, Any], resolution: str) -> None:
    LIB_DIR.mkdir(parents=True, exist_ok=True)
    manifest = {
        "schema_version": 1,
        "source": "Poly Haven Public CC0 REST API (https://api.polyhaven.com)",
        "license": "CC0 1.0 Universal",
        "default_resolution": resolution,
        "canonical_order": [s["id"] for s in CANONICAL_MATERIALS],
        "materials": materials,
        "decals": decals,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# SpaceGame Real Scanned PBR Material Library — CC0 Credits",
        "",
        "All photographic PBR material scans in `SourceAssets/pbr_library/` are sourced from",
        "[Poly Haven](https://polyhaven.com) via its public REST API and are released under the",
        "**CC0 1.0 Universal (Public Domain)** license.",
        "",
        "| Canonical ID | Poly Haven Asset | Authors | Resolution | Category |",
        "| --- | --- | --- | --- | --- |",
    ]
    for spec in CANONICAL_MATERIALS:
        mid = spec["id"]
        info = materials.get(mid)
        if not info:
            continue
        authors = ", ".join(info.get("authors", [])) or "Poly Haven"
        ph_id = info["polyhaven_id"]
        ph_name = info.get("polyhaven_name", ph_id)
        url = info.get("polyhaven_url", f"https://polyhaven.com/a/{ph_id}")
        lines.append(f"| `{mid}` | [{ph_name}]({url}) (`{ph_id}`) | {authors} | {info.get('resolution', resolution)} | {info.get('category', '')} |")

    lines.extend([
        "",
        "## Generated Decal Overlays",
        "",
        "Generated procedurally by `Tools/assets/fetch_pbr_library.py` in `SourceAssets/pbr_library/decals/`:",
        "- `scifi_pad_markings.png` — 2048×2048 RGBA sci-fi starport landing pad markings (octagonal reticle, directional chevrons, central exhaust grate, PAD 01).",
        "- `decal_grime_leaks.png` — 2048×2048 RGBA vertical grime/rust streak leaks and soot smudges.",
        "- `decal_stencils.png` — 2048×2048 RGBA weathered industrial stencil signage.",
        "",
    ])
    CREDITS_PATH.write_text("\n".join(lines), encoding="utf-8")
    print(f"[pbr_library] Wrote {MANIFEST_PATH.relative_to(PROJECT)} and {CREDITS_PATH.relative_to(PROJECT)}", flush=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Fetch real CC0 scanned PBR materials from Poly Haven + generate decals.")
    parser.add_argument("--res", default="2k", choices=["1k", "2k", "4k"], help="Texture resolution to download (default: 2k)")
    parser.add_argument("--only", nargs="*", help="Only fetch specific canonical material IDs")
    parser.add_argument("--decals-only", action="store_true", help="Only generate 2048x2048 decal sheets")
    parser.add_argument("--dry-run", action="store_true", help="List files and sizes without downloading")
    args = parser.parse_args()

    only_set = set(args.only) if args.only else None

    if args.decals_only:
        existing_mats = {}
        if MANIFEST_PATH.exists():
            existing_mats = json.loads(MANIFEST_PATH.read_text(encoding="utf-8")).get("materials", {})
        decals = build_decals()
        write_manifest_and_credits(existing_mats, decals, args.res)
        return 0

    materials = fetch_materials(resolution=args.res, only=only_set, dry_run=args.dry_run)
    if args.dry_run:
        return 0

    decals = build_decals()
    write_manifest_and_credits(materials, decals, args.res)
    print(f"[pbr_library] Done! {len(materials)} canonical PBR materials ready in {LIB_DIR}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
