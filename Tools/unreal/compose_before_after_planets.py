#!/usr/bin/env python3
"""Compose 4 crisp 1:1 BEFORE vs AFTER panoramic planet comparison JPEGs (< 860 KB each).

Left column  = Saved/Shots/lidar_v2_after_clean/vista_*.png (BEFORE Quixel Megascans)
Right column = Saved/Shots/megascans_panoramic_after/vista_*.png (AFTER Quixel Megascans, exact same pinned camera!)

Outputs in Saved/Review/shots/
(and mirrors into the subagent artifact shots dir if requested).
"""

from __future__ import annotations

import io
import math
import shutil
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parents[2]
BEFORE_DIR = REPO_ROOT / "Saved" / "Shots" / "lidar_v2_after_clean"
AFTER_DIR = REPO_ROOT / "Saved" / "Shots" / "megascans_panoramic_after"
OUT_DIR = REPO_ROOT / "Saved" / "Review" / "shots"
MIRROR_DIR = REPO_ROOT / "Saved" / "Review" / "shots_mirror"

PLANET_SHEETS = [
    (
        "cmp_before_after_planet_arden.jpg",
        "Arden — Exact-Same-Camera BEFORE vs AFTER Quixel Megascans (UE 5.8 Vulkan SM6)",
        "Left: Baseline LiDAR v2 (Before Megascans)   |   Right: Live UE 5.8 After Megascans (2K Triplanar Surfaces, Black Alder, Ferns, Mossy Boulders)",
        [
            ("vista_arden_1_valley_mountains.png", "1. Valley Mountains"),
            ("vista_arden_2_forest_meadow_edge.png", "2. Forest Meadow Edge"),
            ("vista_arden_4_river_valley.png", "3. River Valley"),
            ("vista_arden_5_coast_cliffs.png", "4. Coast Cliffs"),
        ],
    ),
    (
        "cmp_before_after_planet_kharis.jpg",
        "Kharis — Exact-Same-Camera BEFORE vs AFTER Quixel Megascans (UE 5.8 Vulkan SM6)",
        "Left: Baseline LiDAR v2 (Before Megascans)   |   Right: Live UE 5.8 After Megascans (Harmonized 2K Desert Sand/Canyon Relief + Nanite Desert Rocks)",
        [
            ("vista_kharis_1_golden_dune_sea.png", "1. Golden Dune Sea"),
            ("vista_kharis_2_redrock_mesa_buttes.png", "2. Redrock Mesa Buttes"),
            ("vista_kharis_3_slot_canyon_rim.png", "3. Slot Canyon Rim"),
            ("vista_kharis_5_quiver_rocky_oasis.png", "4. Rocky Oasis"),
        ],
    ),
    (
        "cmp_before_after_planet_vesper.jpg",
        "Vesper — Exact-Same-Camera BEFORE vs AFTER Quixel Megascans (UE 5.8 Vulkan SM6)",
        "Left: Baseline LiDAR v2 (Before Megascans)   |   Right: Live UE 5.8 After Megascans (2K Windswept Snow & Tundra Relief + Nanite Frost Boulders)",
        [
            ("vista_vesper_1_snowy_alpine_peaks.png", "1. Snowy Alpine Peaks"),
            ("vista_vesper_2_boreal_conifer_valley.png", "2. Boreal Conifer Valley"),
            ("vista_vesper_4_glacial_river_gorge.png", "3. Glacial River Gorge"),
            ("vista_vesper_5_alpine_fjord_cliffs.png", "4. Alpine Fjord Cliffs"),
        ],
    ),
    (
        "cmp_before_after_planet_cinder.jpg",
        "Cinder — Exact-Same-Camera BEFORE vs AFTER Quixel Megascans (UE 5.8 Vulkan SM6)",
        "Left: Baseline LiDAR v2 (Before Megascans)   |   Right: Live UE 5.8 After Megascans (Obsidian-Harmonized 2K Pahoehoe Lava Relief + Nanite Basalt)",
        [
            ("vista_cinder_1_lava_rille_valley.png", "1. Lava Rille Valley"),
            ("vista_cinder_2_basalt_caldera_rim.png", "2. Basalt Caldera Rim"),
            ("vista_cinder_3_obsidian_boulder_plain.png", "3. Obsidian Boulder Plain"),
            ("vista_cinder_4_magma_canyon_overlook.png", "4. Magma Canyon Overlook"),
        ],
    ),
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


def compose_planet_sheet(
    out_name: str,
    title: str,
    subtitle: str,
    rows: list[tuple[str, str]],
    max_bytes: int = 860 * 1024,
) -> bool:
    tile_w, tile_h = 768, 432
    pad = 12
    header_h = 66
    col_bar_h = 28
    cap_h = 28
    row_h = tile_h + cap_h

    W = pad + 2 * tile_w + 2 * pad
    H = header_h + col_bar_h + pad + len(rows) * (row_h + pad)

    canvas = Image.new("RGB", (W, H), (14, 17, 22))
    draw = ImageDraw.Draw(canvas)
    f_title = load_font(22, bold=True)
    f_sub = load_font(13, bold=False)
    f_col = load_font(15, bold=True)
    f_cap = load_font(13, bold=True)

    draw.rectangle([0, 0, W, header_h], fill=(20, 25, 34))
    draw.text((pad + 4, 10), title, fill=(242, 246, 252), font=f_title)
    draw.text((pad + 4, 40), subtitle, fill=(168, 186, 208), font=f_sub)

    # Column header banners
    draw.rectangle([pad, header_h, pad + tile_w, header_h + col_bar_h], fill=(38, 44, 56))
    draw.text((pad + 12, header_h + 6), "BEFORE — Baseline LiDAR v2 (No Megascans)", fill=(215, 224, 238), font=f_col)
    x_right = pad + tile_w + pad
    draw.rectangle([x_right, header_h, x_right + tile_w, header_h + col_bar_h], fill=(24, 58, 46))
    draw.text((x_right + 12, header_h + 6), "AFTER — Live UE 5.8 + Quixel Megascans (Exact Same Camera)", fill=(195, 255, 220), font=f_col)

    missing = 0
    print(f"\n=== {out_name} ===")
    for idx, (fname, label) in enumerate(rows):
        y0 = header_h + col_bar_h + pad + idx * (row_h + pad)
        for col_idx, (base_dir, side_tag) in enumerate([(BEFORE_DIR, "BEFORE"), (AFTER_DIR, "AFTER")]):
            x0 = pad + col_idx * (tile_w + pad)
            src = base_dir / fname
            if src.is_file():
                im = Image.open(src).convert("RGB")
                mean_l, std_l = luma_stats(im)
                canvas.paste(im.resize((tile_w, tile_h), Image.Resampling.LANCZOS), (x0, y0))
                print(f"  [{side_tag:6s}] {fname:42s} luma={mean_l:5.1f} std={std_l:5.1f}")
            else:
                missing += 1
                draw.rectangle([x0, y0, x0 + tile_w, y0 + tile_h], fill=(50, 22, 22))
                draw.text((x0 + 24, y0 + tile_h // 2), f"MISSING {side_tag}: {fname}", fill=(255, 145, 145), font=f_col)
                print(f"  [MISSING {side_tag}] {fname}")
            draw.rectangle([x0, y0 + tile_h, x0 + tile_w, y0 + row_h], fill=(22, 27, 36))
            draw.text((x0 + 10, y0 + tile_h + 6), f"{label} ({side_tag})", fill=(230, 236, 245), font=f_cap)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    MIRROR_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUT_DIR / out_name
    chosen_q = 88
    best = b""
    for q in (90, 86, 82, 78, 74, 70, 66, 62):
        buf = io.BytesIO()
        canvas.save(buf, format="JPEG", quality=q, optimize=True, subsampling=1)
        data = buf.getvalue()
        best = data
        chosen_q = q
        if len(data) <= max_bytes:
            break
    out_path.write_bytes(best)
    shutil.copy2(out_path, MIRROR_DIR / out_name)
    print(f"[compose] Wrote {out_path} ({W}x{H}, q={chosen_q}, {len(best)/1024.0:.1f} KB, missing={missing})")
    return missing == 0


def main() -> int:
    ok_all = True
    for out_name, title, subtitle, rows in PLANET_SHEETS:
        ok_all = compose_planet_sheet(out_name, title, subtitle, rows) and ok_all
    return 0 if ok_all else 1


if __name__ == "__main__":
    raise SystemExit(main())
