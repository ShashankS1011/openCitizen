#!/usr/bin/env python3
"""Compose the two live UE 5.8 Vulkan SM6 Quixel Megascans showcase sheets (< 900 KB JPEGs).

Outputs in Saved/Review/shots/ (or SPACEGAME_SHOTS_DIR):
  1. megascans_4planets_biomes_live_ue5.jpg   (4x2 = 8 panels across Arden, Kharis, Vesper, Cinder)
  2. megascans_assets_and_cloth_closeup_ue5.jpg (3x2 = 6 panels: 3D rocks/cliffs, Alder+foliage, 20 surfaces, 11 cloth/tarps)
"""

from __future__ import annotations

import io
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parents[2]
SHOTS_IN = REPO_ROOT / "Saved" / "Shots"
OUT_DIR = REPO_ROOT / "Saved" / "Review" / "shots"

BIOME_PANELS = [
    ("ms_biome_1_arden_conifer.png", "1. Arden — Conifer Highlands (Forest Floor, Mossy Boulders/Cliffs & Trees)"),
    ("ms_biome_2_arden_meadow.png", "2. Arden — River Valley Meadows (Black Alder Nanite Trees & Meadow Ground)"),
    ("ms_biome_3_kharis_dunes.png", "3. Kharis — Erg Sand Dunes (Quixel Desert Sand & Wind-Carved Rocks)"),
    ("ms_biome_4_kharis_badlands.png", "4. Kharis — Rocky Badlands Mesas (Layered Canyon Cliffs & Boulders)"),
    ("ms_biome_5_vesper_glacier.png", "5. Vesper — Glacier Ice Plains & Frost Basalt (Snow/Ice & Basalt Cliffs)"),
    ("ms_biome_6_vesper_tundra.png", "6. Vesper — Frozen Tundra (Lichened Tundra Rock, Snow & Frost Boulders)"),
    ("ms_biome_7_cinder_obsidian.png", "7. Cinder — Obsidian Lava Fields (Volcanic Lava Flow Rock & Dark Boulders)"),
    ("ms_biome_8_cinder_sulfur.png", "8. Cinder — Sulfurous Fissure Canyons (Volcanic Cliff & Sharp Basalt)"),
]

STUDIO_PANELS = [
    ("ms_studio_1_rocks_cliffs.png", "1. 4-Planet Quixel Nanite 3D Rocks & Cliffs (2m Close-Up Lineup)"),
    ("ms_studio_2_trees_foliage.png", "2. Black Alder Nanite Trees, Spruce, Ferns, Shrubs & Forest Debris"),
    ("ms_studio_3_surfaces_arden_kharis.png", "3. Arden (6) & Kharis (4) Quixel 2K Surface Materials (10 Swatches)"),
    ("ms_studio_4_surfaces_vesper_cinder.png", "4. Vesper (5) & Cinder (5) Quixel 2K Surface Materials (10 Swatches)"),
    ("ms_studio_5_uniform_fabrics_8.png", "5. All 8 Starred Quixel UniformFabrics (Cotton Twill, Plain Weave, Leather)"),
    ("ms_studio_6_jakku_tarps_3.png", "6. All 3 Starred Quixel JakkuTarps + Live Wired Jakku Tarp Pavilion & Sandbags"),
]


def load_font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    cands = (
        ["/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/System/Library/Fonts/Helvetica.ttc"]
        if bold
        else ["/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Helvetica.ttc"]
    )
    for fp in cands:
        if Path(fp).exists():
            try:
                return ImageFont.truetype(fp, size=size)
            except OSError:
                pass
    return ImageFont.load_default()


def luma_stats(img: Image.Image) -> tuple[float, float]:
    g = img.convert("L")
    hist = g.histogram()
    tot = sum(hist) or 1
    mean = sum(i * c for i, c in enumerate(hist)) / tot
    var = sum(((i - mean) ** 2) * c for i, c in enumerate(hist)) / tot
    return mean, math.sqrt(max(var, 0.0))


def compose_sheet(
    panels: list[tuple[str, str]],
    cols: int,
    rows: int,
    title: str,
    subtitle: str,
    out_path: Path,
    max_bytes: int = 860 * 1024,
) -> bool:
    tile_w, tile_h = (640, 360) if cols == 4 else (640, 360)
    pad = 12
    header_h = 62
    cap_h = 30
    cell_h = tile_h + cap_h
    W = pad + cols * (tile_w + pad)
    H = header_h + pad + rows * (cell_h + pad)

    canvas = Image.new("RGB", (W, H), (14, 17, 22))
    draw = ImageDraw.Draw(canvas)
    f_title = load_font(22, bold=True)
    f_sub = load_font(13, bold=False)
    f_cap = load_font(12, bold=True)

    draw.rectangle([0, 0, W, header_h], fill=(20, 25, 34))
    draw.text((pad + 4, 10), title, fill=(240, 245, 252), font=f_title)
    draw.text((pad + 4, 38), subtitle, fill=(165, 182, 204), font=f_sub)

    missing = 0
    for idx, (fname, caption) in enumerate(panels):
        r = idx // cols
        c = idx % cols
        x0 = pad + c * (tile_w + pad)
        y0 = header_h + pad + r * (cell_h + pad)
        src = SHOTS_IN / fname
        if src.is_file():
            im = Image.open(src).convert("RGB")
            mean_l, std_l = luma_stats(im)
            im_rs = im.resize((tile_w, tile_h), Image.Resampling.LANCZOS)
            canvas.paste(im_rs, (x0, y0))
            flag = ""
            if mean_l < 18.0:
                flag = " [TOO_DARK]"
            elif mean_l > 235.0:
                flag = " [BLOWN_OUT]"
            elif std_l < 14.0:
                flag = " [LOW_CONTRAST]"
            print(f"  {fname:38s} luma={mean_l:5.1f} std={std_l:5.1f}{flag}")
        else:
            missing += 1
            draw.rectangle([x0, y0, x0 + tile_w, y0 + tile_h], fill=(45, 22, 22))
            draw.text((x0 + 20, y0 + tile_h // 2), f"MISSING: {fname}", fill=(255, 140, 140), font=f_title)
            print(f"  MISSING: {fname}")

        draw.rectangle([x0, y0 + tile_h, x0 + tile_w, y0 + cell_h], fill=(22, 27, 36))
        draw.text((x0 + 8, y0 + tile_h + 7), caption, fill=(230, 236, 245), font=f_cap)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    # Auto-tune JPEG quality to stay strictly under max_bytes while keeping maximum sharpness
    chosen_q = 88
    best_bytes = b""
    for q in (90, 86, 82, 78, 74, 70, 65):
        buf = io.BytesIO()
        canvas.save(buf, format="JPEG", quality=q, optimize=True, subsampling=1)
        data = buf.getvalue()
        best_bytes = data
        chosen_q = q
        if len(data) <= max_bytes:
            break
    out_path.write_bytes(best_bytes)
    print(f"[compose] Wrote {out_path} ({W}x{H}, q={chosen_q}, {len(best_bytes)/1024.0:.1f} KB, missing={missing})")
    return missing == 0


def main() -> int:
    ok1 = compose_sheet(
        BIOME_PANELS,
        cols=4,
        rows=2,
        title="Quixel Megascans 4-Planet Live Biome Showcase — UE 5.8 Vulkan SM6 (Lumen + Nanite)",
        subtitle="Triplanar 2K Quixel biome surfaces + Nanite photogrammetry rocks, cliffs & trees across Arden, Kharis, Vesper & Cinder",
        out_path=OUT_DIR / "megascans_4planets_biomes_live_ue5.jpg",
    )
    ok2 = compose_sheet(
        STUDIO_PANELS,
        cols=3,
        rows=2,
        title="Quixel Megascans Photogrammetry Assets, 20 Surfaces & 11 Starred Cloth Fabrics — UE 5.8 Live",
        subtitle="2m close-up inspection: 4-planet Nanite rocks/cliffs, Black Alder + foliage, all 20 surface MIs, 8 UniformFabrics & 3 JakkuTarps",
        out_path=OUT_DIR / "megascans_assets_and_cloth_closeup_ue5.jpg",
    )
    return 0 if (ok1 and ok2) else 1


if __name__ == "__main__":
    raise SystemExit(main())
