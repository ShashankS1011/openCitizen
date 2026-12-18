#!/usr/bin/env python3
"""Compose isolated close-up Tier 2 (TErosion) A/B proof sheets & side-by-side JPEGs.

Reads the 12 native 1600x900 Vulkan SM6 PNGs captured by `-VistaTier2Closeup`:
  Saved/Shots/tier2_{1_strata_cliff,2_talus_scree,3_flow_gully,4_wear_ridge}_{off,on,mask}.png

Produces 6 crisp, < 480 KB JPEGs in Saved/Shots/:
  1. tier2_closeup_sheet_1_strata_talus.jpg (1400x820, < 450 KB) — 2x3 OFF | ON | MASK
  2. tier2_closeup_sheet_2_flow_wear.jpg    (1400x820, < 450 KB) — 2x3 OFF | ON | MASK
  3. tier2_ab_1_strata_cliff.jpg            (1280x720, < 380 KB) — 1x2 OFF | ON
  4. tier2_ab_2_talus_scree.jpg             (1280x720, < 380 KB) — 1x2 OFF | ON
  5. tier2_ab_3_flow_gully.jpg              (1280x720, < 380 KB) — 1x2 OFF | ON
  6. tier2_ab_4_wear_ridge.jpg              (1280x720, < 380 KB) — 1x2 OFF | ON
"""

from __future__ import annotations

import argparse
import io
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SHOTS_DIR = REPO_ROOT / "Saved" / "Shots"

FONT_CANDIDATES = [
    "/System/Library/Fonts/SFNS.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]
FONT_REG_CANDIDATES = [
    "/System/Library/Fonts/SFNS.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = FONT_CANDIDATES if bold else FONT_REG_CANDIDATES
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                pass
    return ImageFont.load_default()


def fit_center_crop(img: Image.Image, target_w: int, target_h: int) -> Image.Image:
    """Aspect-preserving center crop + Lanczos resize + gentle sharpening for crisp micro-detail."""
    sw, sh = img.size
    target_ar = target_w / target_h
    src_ar = sw / sh
    if src_ar > target_ar:
        crop_w = int(round(sh * target_ar))
        x0 = (sw - crop_w) // 2
        cropped = img.crop((x0, 0, x0 + crop_w, sh))
    else:
        crop_h = int(round(sw / target_ar))
        y0 = (sh - crop_h) // 2
        cropped = img.crop((0, y0, sw, y0 + crop_h))
    resized = cropped.resize((target_w, target_h), Image.Resampling.LANCZOS)
    return resized.filter(ImageFilter.UnsharpMask(radius=0.8, percent=45, threshold=2))


def save_jpeg_under_kb(img: Image.Image, out_path: Path, max_kb: int) -> int:
    """Saves high-quality progressive JPEG strictly below max_kb and returns exact byte size."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    rgb = img.convert("RGB")
    for quality in (92, 90, 88, 86, 84, 82, 79, 76, 72, 68):
        buf = io.BytesIO()
        rgb.save(buf, format="JPEG", quality=quality, optimize=True, progressive=True, subsampling="4:2:0")
        data = buf.getvalue()
        if len(data) <= max_kb * 1024:
            out_path.write_bytes(data)
            return len(data)
    # Last resort
    buf = io.BytesIO()
    rgb.save(buf, format="JPEG", quality=64, optimize=True, progressive=True)
    data = buf.getvalue()
    out_path.write_bytes(data)
    return len(data)


def draw_legend(draw: ImageDraw.ImageDraw, x: int, y: int, font: ImageFont.ImageFont) -> None:
    items = [
        ((245, 45, 40), "RED = Strata [A]"),
        ((38, 224, 65), "GREEN = Talus [G]"),
        ((35, 138, 255), "BLUE = Flow/Wet Gully [R]"),
        ((252, 220, 35), "YELLOW = Ridge Wear [B]"),
    ]
    cur_x = x
    for rgb, label in items:
        draw.rectangle([cur_x, y + 2, cur_x + 12, y + 14], fill=rgb, outline=(220, 220, 220))
        cur_x += 17
        draw.text((cur_x, y), label, fill=(225, 232, 240), font=font)
        bbox = draw.textbbox((cur_x, y), label, font=font)
        cur_x = bbox[2] + 18


def build_2x3_sheet(
    shots_dir: Path,
    out_path: Path,
    title: str,
    rows: list[tuple[str, str, str]],
    max_kb: int = 440,
) -> tuple[Path, int]:
    """Build 1400x820 2-row x 3-column sheet: OFF | ON | MASK."""
    W, H = 1400, 820
    canvas = Image.new("RGB", (W, H), (14, 17, 22))
    draw = ImageDraw.Draw(canvas)

    f_title = load_font(18, bold=True)
    f_sub = load_font(13, bold=False)
    f_row = load_font(14, bold=True)
    f_col = load_font(13, bold=True)

    # Top banner (0..58)
    draw.rectangle([0, 0, W, 58], fill=(20, 25, 33))
    draw.line([(0, 58), (W, 58)], fill=(52, 62, 78), width=1)
    draw.text((16, 8), title, fill=(242, 246, 252), font=f_title)
    draw.text((16, 33), "Arden Live UE 5.8 Vulkan SM6  •  Identical Tier 1 Real-Lidar Geometry & Camera  •  TErosion Heatmap:", fill=(168, 182, 200), font=f_sub)
    draw_legend(draw, 632, 33, f_sub)

    pad_x = 12
    gap_x = 10
    col_w = (W - 2 * pad_x - 2 * gap_x) // 3  # 452 px
    row_top_ys = [66, 444]
    row_hdr_h = 26
    col_hdr_h = 22
    img_h = 320

    col_specs = [
        ("off", "TIER 2 OFF (Tier 1 Geo Only)", (58, 30, 32), (242, 182, 182)),
        ("on", "TIER 2 ON (Tier 1 + TErosion PBR)", (22, 54, 38), (156, 242, 194)),
        ("mask", "TErosion 4-Ch Mask Heatmap", (24, 42, 68), (168, 214, 255)),
    ]

    for row_idx, (shot_key, row_label, row_desc) in enumerate(rows):
        ry = row_top_ys[row_idx]
        draw.rectangle([pad_x, ry, W - pad_x, ry + row_hdr_h], fill=(24, 30, 40))
        draw.text((pad_x + 10, ry + 5), f"{row_label}   —   {row_desc}", fill=(235, 242, 250), font=f_row)

        cy = ry + row_hdr_h + 2
        iy = cy + col_hdr_h
        for col_idx, (suffix, col_title, bg_rgb, fg_rgb) in enumerate(col_specs):
            cx = pad_x + col_idx * (col_w + gap_x)
            draw.rectangle([cx, cy, cx + col_w, cy + col_hdr_h], fill=bg_rgb)
            draw.text((cx + 8, cy + 4), col_title, fill=fg_rgb, font=f_col)
            src_path = shots_dir / f"tier2_{shot_key}_{suffix}.png"
            if src_path.exists():
                with Image.open(src_path) as im:
                    tile = fit_center_crop(im.convert("RGB"), col_w, img_h)
                canvas.paste(tile, (cx, iy))
                draw.rectangle([cx, cy, cx + col_w - 1, iy + img_h - 1], outline=(55, 65, 80), width=1)
            else:
                draw.rectangle([cx, iy, cx + col_w - 1, iy + img_h - 1], fill=(40, 20, 20), outline=(200, 60, 60))
                draw.text((cx + 12, iy + 20), f"MISSING: {src_path.name}", fill=(255, 160, 160), font=f_col)

    nbytes = save_jpeg_under_kb(canvas, out_path, max_kb=max_kb)
    return out_path, nbytes


def build_1x2_ab(
    shots_dir: Path,
    out_path: Path,
    shot_key: str,
    title: str,
    subtitle: str,
    max_kb: int = 370,
) -> tuple[Path, int]:
    """Build 1280x720 crisp 2-panel side-by-side OFF | ON close-up."""
    W, H = 1280, 720
    canvas = Image.new("RGB", (W, H), (14, 17, 22))
    draw = ImageDraw.Draw(canvas)

    f_title = load_font(17, bold=True)
    f_sub = load_font(13, bold=False)
    f_col = load_font(14, bold=True)

    # Header (0..52)
    draw.rectangle([0, 0, W, 52], fill=(20, 25, 33))
    draw.line([(0, 52), (W, 52)], fill=(55, 66, 82), width=1)
    draw.text((14, 7), title, fill=(242, 246, 252), font=f_title)
    draw.text((14, 30), subtitle, fill=(176, 190, 208), font=f_sub)

    pad_x = 10
    gap_x = 8
    col_w = (W - 2 * pad_x - gap_x) // 2  # 626 px
    col_hdr_y = 58
    col_hdr_h = 26
    img_y = col_hdr_y + col_hdr_h
    img_h = H - img_y - 10  # 626 px (1:1 clean center crop from 1600x900!)

    panels = [
        ("off", "TIER 2 OFF  —  Tier 1 Real-Lidar Geometry Only (Zero TErosion)", (58, 30, 32), (245, 186, 186)),
        ("on", "TIER 2 ON  —  Tier 1 Geometry + TErosion Multi-Layer PBR", (22, 54, 38), (156, 244, 196)),
    ]
    for idx, (suffix, label, bg_rgb, fg_rgb) in enumerate(panels):
        cx = pad_x + idx * (col_w + gap_x)
        draw.rectangle([cx, col_hdr_y, cx + col_w, col_hdr_y + col_hdr_h], fill=bg_rgb)
        draw.text((cx + 10, col_hdr_y + 5), label, fill=fg_rgb, font=f_col)
        src_path = shots_dir / f"tier2_{shot_key}_{suffix}.png"
        if src_path.exists():
            with Image.open(src_path) as im:
                tile = fit_center_crop(im.convert("RGB"), col_w, img_h)
            canvas.paste(tile, (cx, img_y))
            draw.rectangle([cx, col_hdr_y, cx + col_w - 1, img_y + img_h - 1], outline=(58, 68, 84), width=1)
        else:
            draw.rectangle([cx, img_y, cx + col_w - 1, img_y + img_h - 1], fill=(40, 20, 20), outline=(200, 60, 60))
            draw.text((cx + 14, img_y + 24), f"MISSING: {src_path.name}", fill=(255, 160, 160), font=f_col)

    nbytes = save_jpeg_under_kb(canvas, out_path, max_kb=max_kb)
    return out_path, nbytes


def main() -> int:
    parser = argparse.ArgumentParser(description="Compose close-up Tier 2 (TErosion) A/B proof JPEGs.")
    parser.add_argument("--shots-dir", type=Path, default=DEFAULT_SHOTS_DIR)
    parser.add_argument("--tag", default="", help="Optional filename suffix tag for diagnostic passes (e.g. _diag).")
    args = parser.parse_args()

    shots_dir = args.shots_dir
    tag = args.tag

    outputs: list[tuple[Path, int]] = []
    outputs.append(
        build_2x3_sheet(
            shots_dir,
            shots_dir / f"tier2_closeup_sheet_1_strata_talus{tag}.jpg",
            "ISOLATED TIER 2 (TErosion) SUPER-CLOSE-UP PROOF  —  Strata Cliff Wall & Talus Scree Apron",
            [
                ("1_strata_cliff", "ROW 1: Stratified Alpine Cliff Wall (eStrata — TErosion.A)", "Dipped rock bedding ledges, fracture crevices & overhang AO on sheer Real-Lidar wall"),
                ("2_talus_scree", "ROW 2: Cliff-Base Talus Scree Apron (eTalus — TErosion.G)", "Loose fractured pale granite rubble/scree spilling from cliff foot onto alpine meadow turf"),
            ],
            max_kb=440,
        )
    )
    outputs.append(
        build_2x3_sheet(
            shots_dir,
            shots_dir / f"tier2_closeup_sheet_2_flow_wear{tag}.jpg",
            "ISOLATED TIER 2 (TErosion) SUPER-CLOSE-UP PROOF  —  Wet Drainage Gully & Wind-Scoured Ridge",
            [
                ("3_flow_gully", "ROW 1: Incised Wet Drainage Couloir / Gully (eFlow — TErosion.R)", "Dark damp slate-cobble runoff channel, wet low-roughness sheen & mossy channel edges"),
                ("4_wear_ridge", "ROW 2: Wind-Scoured Granite Ridge Crest (eWear — TErosion.B)", "Turf stripped off convex alpine spine exposing pale bleached bedrock & weathered granite"),
            ],
            max_kb=440,
        )
    )
    outputs.append(
        build_1x2_ab(
            shots_dir,
            shots_dir / f"tier2_ab_1_strata_cliff{tag}.jpg",
            "1_strata_cliff",
            "CLOSE-UP A/B #1: STRATIFIED ALPINE CLIFF WALL (eStrata — TErosion.A)",
            "Bit-for-bit identical Tier 1 Real-Lidar mesh & camera  •  Isolating ONLY Tier 2 geological rock-bedding strata PBR",
            max_kb=370,
        )
    )
    outputs.append(
        build_1x2_ab(
            shots_dir,
            shots_dir / f"tier2_ab_2_talus_scree{tag}.jpg",
            "2_talus_scree",
            "CLOSE-UP A/B #2: CLIFF-BASE TALUS SCREE APRON (eTalus — TErosion.G)",
            "Bit-for-bit identical Tier 1 Real-Lidar mesh & camera  •  Isolating ONLY Tier 2 loose angular talus scree debris PBR",
            max_kb=370,
        )
    )
    outputs.append(
        build_1x2_ab(
            shots_dir,
            shots_dir / f"tier2_ab_3_flow_gully{tag}.jpg",
            "3_flow_gully",
            "CLOSE-UP A/B #3: INCISED WET DRAINAGE COULOIR / GULLY (eFlow — TErosion.R)",
            "Bit-for-bit identical Tier 1 Real-Lidar mesh & camera  •  Isolating ONLY Tier 2 hydraulic wet gully darkening, moss & roughness",
            max_kb=370,
        )
    )
    outputs.append(
        build_1x2_ab(
            shots_dir,
            shots_dir / f"tier2_ab_4_wear_ridge{tag}.jpg",
            "4_wear_ridge",
            "CLOSE-UP A/B #4: WIND-SCOURED GRANITE RIDGE CREST (eWear — TErosion.B)",
            "Bit-for-bit identical Tier 1 Real-Lidar mesh & camera  •  Isolating ONLY Tier 2 wind-scoured convex ridge crest rock PBR",
            max_kb=370,
        )
    )

    for path, nbytes in outputs:
        print(f"[compose_tier2_proof] {path.name:44s}  {nbytes / 1024:6.1f} KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
