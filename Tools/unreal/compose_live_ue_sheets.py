#!/usr/bin/env python3
"""Compose compact live UE 5.8 visual-QA JPEGs, labeled contact sheets, and luma telemetry.

Designed to run locally with Homebrew Python + Pillow:
    /opt/homebrew/bin/python3 Tools/unreal/compose_live_ue_sheets.py --suite city_int --pass-tag p3
    /opt/homebrew/bin/python3 Tools/unreal/compose_live_ue_sheets.py --suite all --pass-tag p3

Outputs per suite:
  1. Individual 1280x720 JPEGs (< 350 KB each, auto-tuned JPEG quality).
  2. Labeled 2x2 / 3x2 / 4x2 / 3x3 contact sheet JPEGs (<= 1400x1000, < 460 KB each,
     paginated automatically when a suite contains more than 9 shots).
  3. Per-shot visual sanity telemetry printed cleanly to stdout:
     - mean_luma  (< 18 -> TOO_DARK, > 235 -> BLOWN_OUT)
     - luma_std   (< 14 -> FLAT_WALL_OR_BLANK_SUSPECT)
     - p05 / p50 / p95 brightness percentiles + output file size in KB.
"""

from __future__ import annotations

import argparse
import io
import json
import math
import re
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError as exc:  # pragma: no cover
    sys.stderr.write(
        "ERROR: Pillow (PIL) is required. Run with /opt/homebrew/bin/python3 "
        f"(import failed: {exc}).\n"
    )
    sys.exit(2)


REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SHOTS_DIR = REPO_ROOT / "Saved" / "Shots"
DEFAULT_OUT_DIR = REPO_ROOT / "Saved" / "Review" / "shots"

INDIV_SIZE = (1280, 720)
INDIV_MAX_BYTES = 350 * 1024  # strictly < 350 KB
SHEET_MAX_W = 1400
SHEET_MAX_H = 1000
SHEET_MAX_BYTES = 460 * 1024  # strictly < 460 KB

LUMA_DARK_THRESH = 18.0
LUMA_BLOWN_THRESH = 235.0
LUMA_FLAT_STD_THRESH = 14.0

SUITES: Dict[str, Tuple[str, str]] = {
    "city_int": ("city_int_live_*.png", "Live UE 5.8 City Interiors"),
    "meridian": ("meridian_live_*.png", "Port Meridian V11 Live UE 5.8"),
    "mos_karran": ("mos_karran_live_*.png", "Mos Karran V4 Live UE 5.8"),
    "arden": ("arden_live_*.png", "Arden Outpost Archetypes Live UE 5.8"),
    "kharis_outposts": ("kharis_outpost_live_*.png", "Kharis Flagship Outposts Live UE 5.8"),
    "ship_int": ("ship_int_live_*.png", "V7 Ship Cockpits & Interiors Live UE 5.8"),
    "fleet": ("v6_fleet_*.png", "V7 Star-Citizen Fleet Lineup Live UE 5.8"),
    "diegetic_ui": ("diegetic_ui_live_*.png", "Star-Citizen Diegetic Screens & 8 MFDs Live UE 5.8"),
    "lighting": ("lighting_live_*.png", "Track L1 Day + Dusk/Night Lighting Audit Live UE 5.8"),
    "npc_living": ("npc_living_live_*.png", "Phase B Living MetaHuman NPCs & Smart Objects Live UE 5.8"),
    "combat": ("combat_live_*.png", "Phase B VS2 Combat, Tactical Cover & CQC Live UE 5.8"),
    "ship_systems": ("ship_sys_live_*.png", "Track S-FULL Articulated V7 Ship Systems & Crew Live UE 5.8"),
    "space_ops": ("space_ops_live_*.png", "Spaceflight, Orbital Stations & V7 Fleet Combat Live UE 5.8"),
    "world_life": ("world_life_*.png", "World-Wide MetaHumans, Interiors & AI Ship Traffic Live UE 5.8"),
}

KNOWN_CAPTIONS: Dict[str, str] = {
    # World-Wide MetaHumans, Interiors & Ship Traffic showcase
    "world_life_1": "1. Meridian Civic Plaza & Naval Officer",
    "world_life_2": "2. Meridian Underworld & Smuggler Crew",
    "world_life_3": "3. Meridian Enterable Diner Interior",
    "world_life_4": "4. Mos Karran Desert Bazaar Crowd",
    "world_life_5": "5. Mos Karran Cantina Interior",
    "world_life_6": "6. Arden Outpost Guards & Mechanic",
    "world_life_7": "7. V7 Wyvern Live Cockpit & Crew",
    "world_life_8": "8. Live Moving AI Ship Traffic (Meridian)",
    # City interior showcase
    "city_int_live_1": "1. Luxury Tower 1F Lobby",
    "city_int_live_2": "2. Luxury Tower 2F Glass Conference",
    "city_int_live_3": "3. Underworld Tenement 1F Backroom",
    "city_int_live_4": "4. Underworld 2F Sleeper Unit",
    # Port Meridian live showcase
    "meridian_live_1": "1. Grand Boulevard Plaza (+2m)",
    "meridian_live_2": "2. Industrial Alley Catwalks",
    "meridian_live_3": "3. Streamed Tier-2 Lobby Interior",
    "meridian_live_4": "4. Elevated 3/4 City Overview",
    # Mos Karran live showcase
    "mos_karran_live_1": "1. Shaded Souk Lane (+1.7m)",
    "mos_karran_live_2": "2. Rooftop Adobe Terrace Trail",
    "mos_karran_live_3": "3. Streamed Domed Cantina Interior",
    "mos_karran_live_4": "4. Elevated 3/4 Medina & Dunes",
    # Kharis outposts showcase
    "kharis_outpost_live_1": "1. Citadel Red-Bastion Aerial 3/4",
    "kharis_outpost_live_2": "2. Red-Bastion Hangar & War-Room",
    "kharis_outpost_live_3": "3. Red-Slag 864m2 Smelter Hall",
    "kharis_outpost_live_4": "4. Sirocco Arch Adobe Courtyard",
    # V7 ship interior & cockpit showcase
    "ship_int_live_1": "1. Wyvern V7 Pilot Cockpit POV",
    "ship_int_live_2": "2. Sovereign V7 Bridge Pilot POV",
    "ship_int_live_3": "3. Halcyon V7 Quarters & Engine",
    "ship_int_live_4": "4. Bastion V7 Deck B Mess & Lobby",
    "ship_int_live_5": "5. Foundry V7 Ore Engineering Hall",
    "ship_int_live_6": "6. Sovereign V7 Mess & Naval Spine",
    # Diegetic screen UI & 8 interactive cockpit MFDs showcase
    "diegetic_ui_live_1": "1. Cockpit MFDs: Power Triangle & Shields",
    "diegetic_ui_live_2": "2. Cockpit MFDs: Weapons & Cryo-Heat",
    "diegetic_ui_live_3": "3. Cockpit MFDs: Self-Status & Nav Jump",
    "diegetic_ui_live_4": "4. World Panels: 8F Elevator & Airlock B2",
    "diegetic_ui_live_5": "5. World Panels: Pad Alpha & Engineering",
    "diegetic_ui_live_6": "6. Trade Kiosk Menu & Unpowered Blackout",
    # Track L1 Day + Dusk/Night lighting showcase
    "lighting_live_1": "1. Meridian Plaza (Day +28 deg)",
    "lighting_live_2": "2. Meridian Catwalk Alley (Dusk -3.5 deg)",
    "lighting_live_3": "3. Meridian Luxury Interior (EV 8.8)",
    "lighting_live_4": "4. Meridian Underworld Interior (EV 8.8)",
    "lighting_live_5": "5. Mos Karran Souk Lanterns (Dusk -4 deg)",
    "lighting_live_6": "6. Mos Karran Adobe Interior (EV 8.8)",
    "lighting_live_7": "7. Arden Deep Outpost / Mine (Dusk -6 deg)",
    "lighting_live_8": "8. V7 Ship Night Nav & 180m Searchlight",
    # Phase B Vertical Slice 1 living MetaHuman NPC & Smart-Object showcase
    "npc_living_live_1": "1. Meridian Plaza: Motion-Match & Cheerful/Neutral",
    "npc_living_live_2": "2. Meridian Catwalk: Planet-Up FBIK Foot-Lock",
    "npc_living_live_3": "3. Meridian Diner: Booth & Bar Stool Hand IK",
    "npc_living_live_4": "4. Meridian Intercom: Wall Button Right-Hand IK",
    "npc_living_live_5": "5. Meridian Docks: Two-Hand Crate Carry Gait",
    "npc_living_live_6": "6. Mos Karran Cantina: Cushions Defensive/Angry",
    "npc_living_live_7": "7. Arden Outpost: Workbench Repair (Zero Crouch)",
    "npc_living_live_8": "8. Wyvern V7: Pilot & Eng Crew (0% MFD Occl)",
    # Phase B Vertical Slice 2 combat, tactical cover, crate-carry & CQC showcase
    "combat_live_1": "1. Rifle Low-Ready Patrol (Meridian)",
    "combat_live_2": "2. Rifle ADS 8-Way Strafe & Recoil",
    "combat_live_3": "3. Pistol Ready & Weaver ADS (Kharis)",
    "combat_live_4": "4. Two-Handed Cargo Crate Carry",
    "combat_live_5": "5. Low Tactical Cover Pop-Up Fire",
    "combat_live_6": "6. High Cover Corner Shoulder Peek",
    "combat_live_7": "7. Hand-to-Hand CQC Cantina Brawl",
    "combat_live_8": "8. V7 Ship Bulkhead & Turret Combat",
    # Track S-FULL Articulated V7 ship systems, ramps, turrets, SharedDoors & crew showcase
    "ship_sys_live_1": "1. Wyvern V7 Ramp Deployed & Crew Boarding",
    "ship_sys_live_2": "2. Shrike V7 Open Canopy, Ladder & S1 Bay",
    "ship_sys_live_3": "3. Halcyon V7 Slewed Turrets & Stern Ramp",
    "ship_sys_live_4": "4. Bastion V7 Open Hangar & 6 Barbettes",
    "ship_sys_live_5": "5. Foundry V7 Articulated Ramp & CIWS",
    "ship_sys_live_6": "6. V7 Sliding SharedDoors & Glass Viewports",
    "ship_sys_live_7": "7. Night Ops Floods, Beams & Nav Strobes",
    "ship_sys_live_8": "8. Live Crew at Cockpit MFDs & Stations",
    # Spaceflight, Orbital Planet Vistas, Stations, Warp & V7 Fleet Space Combat showcase
    "space_ops_live_1": "1. Low Orbit Arden: Wyvern V7 Cruise",
    "space_ops_live_2": "2. Highport Orbital Station Approach",
    "space_ops_live_3": "3. Anchorage Deep-Space Refinery & Halcyon",
    "space_ops_live_4": "4. Orbital Cockpit Combat HUD & Live MFDs",
    "space_ops_live_5": "5. V7 Dogfight: Halcyon & Shrike vs Raiders",
    "space_ops_live_6": "6. Bastion 156m Carrier Orbital Broadside",
    "space_ops_live_7": "7. Hyperspace Jump Warp Star-Streak Tunnel",
    "space_ops_live_8": "8. Atmospheric Re-Entry Descent Over Arden",
}


@dataclass
class ShotTelemetry:
    suite: str
    source_name: str
    caption: str
    src_width: int
    src_height: int
    mean_luma: float
    luma_std: float
    p05: int
    p50: int
    p95: int
    flags: List[str]
    out_jpeg: str
    out_kb: float
    jpeg_quality: int


def natural_sort_key(path: Path) -> List[object]:
    parts = re.split(r"(\d+)", path.name.lower())
    return [int(p) if p.isdigit() else p for p in parts]


def load_font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    candidates = (
        [
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
            "/System/Library/Fonts/SFNS.ttf",
            "/System/Library/Fonts/Menlo.ttc",
        ]
        if bold
        else [
            "/System/Library/Fonts/Menlo.ttc",
            "/System/Library/Fonts/Helvetica.ttc",
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/System/Library/Fonts/SFNS.ttf",
        ]
    )
    for fp in candidates:
        if Path(fp).exists():
            try:
                return ImageFont.truetype(fp, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def friendly_caption(stem: str) -> str:
    if stem in KNOWN_CAPTIONS:
        return KNOWN_CAPTIONS[stem]
    cleaned = stem
    for prefix in (
        "arden_live_",
        "v6_fleet_",
        "city_int_live_",
        "meridian_live_",
        "mos_karran_live_",
        "kharis_outpost_live_",
        "ship_int_live_",
        "diegetic_ui_live_",
        "lighting_live_",
        "npc_living_live_",
        "combat_live_",
    ):
        if cleaned.startswith(prefix):
            cleaned = cleaned[len(prefix) :]
            break
    return cleaned.replace("_", " ").strip()


def compute_luma_stats(img_rgb: Image.Image) -> Tuple[float, float, int, int, int, List[str]]:
    gray = img_rgb.convert("L")
    hist = gray.histogram()
    total = sum(hist)
    if total <= 0:
        return 0.0, 0.0, 0, 0, 0, ["TOO_DARK", "FLAT_WALL_OR_BLANK_SUSPECT"]

    mean = sum(i * c for i, c in enumerate(hist)) / total
    var = sum(((i - mean) ** 2) * c for i, c in enumerate(hist)) / total
    std = math.sqrt(max(var, 0.0))

    def percentile(frac: float) -> int:
        target = frac * total
        acc = 0
        for level, count in enumerate(hist):
            acc += count
            if acc >= target:
                return level
        return 255

    p05 = percentile(0.05)
    p50 = percentile(0.50)
    p95 = percentile(0.95)

    flags: List[str] = []
    if mean < LUMA_DARK_THRESH:
        flags.append("TOO_DARK")
    if mean > LUMA_BLOWN_THRESH:
        flags.append("BLOWN_OUT")
    if std < LUMA_FLAT_STD_THRESH:
        flags.append("FLAT_WALL_OR_BLANK_SUSPECT")
    return mean, std, p05, p50, p95, flags


def fit_image(img: Image.Image, target_w: int, target_h: int) -> Image.Image:
    """Resize preserving aspect ratio; exact resize when aspect ratios match closely."""
    src_w, src_h = img.size
    if src_w == target_w and src_h == target_h:
        return img
    src_ar = src_w / max(src_h, 1)
    dst_ar = target_w / max(target_h, 1)
    if abs(src_ar - dst_ar) <= 0.02:
        return img.resize((target_w, target_h), Image.Resampling.LANCZOS)

    scale = min(target_w / max(src_w, 1), target_h / max(src_h, 1))
    nw = max(1, int(round(src_w * scale)))
    nh = max(1, int(round(src_h * scale)))
    resized = img.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (target_w, target_h), (14, 17, 22))
    canvas.paste(resized, ((target_w - nw) // 2, (target_h - nh) // 2))
    return canvas


def encode_jpeg_under_limit(
    img: Image.Image,
    max_bytes: int,
    qualities: Sequence[int] = (88, 84, 80, 76, 72, 68, 62, 56, 50, 44, 38, 32, 26),
) -> Tuple[bytes, int]:
    """Encode RGB image as optimized progressive JPEG strictly below max_bytes."""
    rgb = img.convert("RGB") if img.mode != "RGB" else img
    best_data: Optional[bytes] = None
    best_q = qualities[-1]
    for q in qualities:
        buf = io.BytesIO()
        rgb.save(
            buf,
            format="JPEG",
            quality=q,
            optimize=True,
            progressive=True,
            subsampling="4:2:0",
        )
        data = buf.getvalue()
        best_data, best_q = data, q
        if len(data) < max_bytes:
            return data, q

    # Fallback: gently downscale if even lowest quality exceeded max_bytes
    cur = rgb
    for _ in range(4):
        nw = max(320, int(cur.width * 0.88))
        nh = max(180, int(cur.height * 0.88))
        cur = cur.resize((nw, nh), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        cur.save(
            buf,
            format="JPEG",
            quality=32,
            optimize=True,
            progressive=True,
            subsampling="4:2:0",
        )
        data = buf.getvalue()
        best_data, best_q = data, 32
        if len(data) < max_bytes:
            return data, 32
    assert best_data is not None
    return best_data, best_q


def choose_grid(count: int) -> Tuple[int, int]:
    if count <= 1:
        return (1, 1)
    if count <= 2:
        return (2, 1)
    if count <= 4:
        return (2, 2)
    if count <= 6:
        return (3, 2)
    if count <= 8:
        return (4, 2)
    return (3, 3)


def truncate_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_px: int) -> str:
    if draw.textlength(text, font=font) <= max_px:
        return text
    ellipsis = "..."
    lo, hi = 0, len(text)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if draw.textlength(text[:mid] + ellipsis, font=font) <= max_px:
            lo = mid
        else:
            hi = mid - 1
    return text[:lo] + ellipsis if lo > 0 else ellipsis


def render_contact_sheet(
    suite_key: str,
    suite_title: str,
    pass_tag: str,
    items: Sequence[Tuple[Image.Image, ShotTelemetry]],
    page_idx: int,
    page_count: int,
) -> Image.Image:
    cols, rows = choose_grid(len(items))
    header_h = 40
    pad = 10
    gutter = 10
    caption_h = 24

    avail_w = SHEET_MAX_W - 2 * pad - (cols - 1) * gutter
    tile_w = avail_w // cols
    tile_h = int(round(tile_w * 9.0 / 16.0))

    total_h = header_h + pad + rows * (tile_h + caption_h) + (rows - 1) * gutter + pad
    if total_h > SHEET_MAX_H:
        avail_h = SHEET_MAX_H - header_h - 2 * pad - (rows - 1) * gutter - rows * caption_h
        tile_h = max(120, avail_h // rows)
        tile_w = int(round(tile_h * 16.0 / 9.0))
        total_h = header_h + pad + rows * (tile_h + caption_h) + (rows - 1) * gutter + pad

    total_w = min(SHEET_MAX_W, 2 * pad + cols * tile_w + (cols - 1) * gutter)

    sheet = Image.new("RGB", (total_w, total_h), (16, 19, 25))
    draw = ImageDraw.Draw(sheet)

    title_font = load_font(17, bold=True)
    meta_font = load_font(13, bold=False)
    cap_font = load_font(12, bold=True)
    badge_font = load_font(11, bold=True)

    # Header bar
    draw.rectangle([0, 0, total_w, header_h], fill=(24, 29, 39))
    draw.line([(0, header_h - 1), (total_w, header_h - 1)], fill=(54, 66, 86), width=1)

    tag_str = f" [{pass_tag}]" if pass_tag else ""
    page_str = f"  (Page {page_idx}/{page_count})" if page_count > 1 else ""
    header_left = f"{suite_title}{tag_str}{page_str}"
    draw.text((pad + 2, 10), header_left, fill=(238, 243, 250), font=title_font)

    flagged = sum(1 for _, t in items if t.flags)
    summary_text = f"{len(items)} shots | {flagged} flagged" if flagged else f"{len(items)} shots | ALL OK"
    summary_color = (255, 184, 77) if flagged else (106, 224, 146)
    sw = draw.textlength(summary_text, font=meta_font)
    draw.text((total_w - pad - sw - 2, 13), summary_text, fill=summary_color, font=meta_font)

    for idx, (img_rgb, tel) in enumerate(items):
        r = idx // cols
        c = idx % cols
        x0 = pad + c * (tile_w + gutter)
        y0 = header_h + pad + r * (tile_h + caption_h + gutter)

        # Frame border
        border_col = (232, 92, 74) if tel.flags else (58, 70, 88)
        draw.rectangle(
            [x0 - 1, y0 - 1, x0 + tile_w, y0 + tile_h + caption_h],
            outline=border_col,
            width=1,
        )

        tile_img = fit_image(img_rgb, tile_w, tile_h)
        sheet.paste(tile_img, (x0, y0))

        # Caption bar below tile
        cy0 = y0 + tile_h
        draw.rectangle([x0, cy0, x0 + tile_w - 1, cy0 + caption_h - 1], fill=(24, 29, 38))

        if tel.flags:
            short_flag = "+".join(
                "FLAT" if f == "FLAT_WALL_OR_BLANK_SUSPECT" else f for f in tel.flags
            )
            badge_bg = (196, 52, 44) if ("TOO_DARK" in tel.flags or "FLAT_WALL_OR_BLANK_SUSPECT" in tel.flags) else (204, 132, 32)
            badge_txt = f" {short_flag} "
        else:
            badge_bg = (34, 126, 68)
            badge_txt = " OK "

        stats_txt = f"m={tel.mean_luma:.0f} s={tel.luma_std:.0f}"
        badge_w = int(math.ceil(draw.textlength(badge_txt, font=badge_font))) + 4
        stats_w = int(math.ceil(draw.textlength(stats_txt, font=badge_font))) + 8

        bx1 = x0 + tile_w - 4
        bx0 = bx1 - badge_w
        draw.rectangle([bx0, cy0 + 4, bx1, cy0 + caption_h - 4], fill=badge_bg)
        draw.text((bx0 + 2, cy0 + 5), badge_txt, fill=(250, 252, 255), font=badge_font)

        sx0 = bx0 - stats_w
        draw.text((sx0, cy0 + 5), stats_txt, fill=(176, 190, 210), font=badge_font)

        cap_max_w = max(40, sx0 - (x0 + 6) - 4)
        cap_label = truncate_text(draw, tel.caption, cap_font, cap_max_w)
        draw.text((x0 + 6, cy0 + 5), cap_label, fill=(235, 240, 248), font=cap_font)

    return sheet


def format_tagged_name(base: str, pass_tag: str, suffix: str = ".jpg") -> str:
    tag = pass_tag.strip()
    if tag:
        return f"{base}_{tag}{suffix}"
    return f"{base}{suffix}"


def process_suite(
    suite_key: str,
    shots_dir: Path,
    out_dir: Path,
    pass_tag: str,
    name_filters: Sequence[str],
    recent_minutes: Optional[float],
) -> Tuple[List[ShotTelemetry], List[Tuple[Path, Tuple[int, int], float, int]]]:
    glob_pat, suite_title = SUITES[suite_key]
    pngs = sorted(shots_dir.glob(glob_pat), key=natural_sort_key)

    if name_filters:
        lowered = [f.lower() for f in name_filters]
        pngs = [p for p in pngs if any(tok in p.name.lower() for tok in lowered)]

    if recent_minutes is not None:
        cutoff = time.time() - recent_minutes * 60.0
        pngs = [p for p in pngs if p.stat().st_mtime >= cutoff]

    print(f"\n=== Suite: {suite_key} ({suite_title}) | pattern={glob_pat} | matched={len(pngs)} ===")
    if not pngs:
        print(f"  [skip] No PNG files matching {shots_dir / glob_pat}")
        return [], []

    out_dir.mkdir(parents=True, exist_ok=True)
    telemetries: List[ShotTelemetry] = []
    loaded: List[Tuple[Image.Image, ShotTelemetry]] = []

    print(
        f"  {'Shot':<42s} {'SrcRes':>10s} {'Mean':>6s} {'Std':>6s} "
        f"{'p05/p50/p95':>13s} {'OutKB':>7s} {'Q':>3s}  Status"
    )
    print("  " + "-" * 108)

    for png_path in pngs:
        with Image.open(png_path) as raw:
            src_w, src_h = raw.size
            rgb = raw.convert("RGB")

        mean, std, p05, p50, p95, flags = compute_luma_stats(rgb)
        indiv_img = fit_image(rgb, INDIV_SIZE[0], INDIV_SIZE[1])
        jpg_bytes, jpg_q = encode_jpeg_under_limit(indiv_img, INDIV_MAX_BYTES)

        out_name = format_tagged_name(png_path.stem, pass_tag, ".jpg")
        out_path = out_dir / out_name
        out_path.write_bytes(jpg_bytes)
        out_kb = len(jpg_bytes) / 1024.0

        tel = ShotTelemetry(
            suite=suite_key,
            source_name=png_path.name,
            caption=friendly_caption(png_path.stem),
            src_width=src_w,
            src_height=src_h,
            mean_luma=round(mean, 2),
            luma_std=round(std, 2),
            p05=p05,
            p50=p50,
            p95=p95,
            flags=flags,
            out_jpeg=str(out_path),
            out_kb=round(out_kb, 1),
            jpeg_quality=jpg_q,
        )
        telemetries.append(tel)
        loaded.append((indiv_img, tel))

        status_str = ",".join(flags) if flags else "OK"
        pct_str = f"{p05:3d}/{p50:3d}/{p95:3d}"
        res_str = f"{src_w}x{src_h}"
        disp_name = png_path.name if len(png_path.name) <= 42 else ("..." + png_path.name[-39:])
        print(
            f"  {disp_name:<42s} {res_str:>10s} {mean:6.1f} {std:6.1f} "
            f"{pct_str:>13s} {out_kb:6.1f}K {jpg_q:3d}  {status_str}"
        )

    # Compose labeled contact sheet(s), max 9 shots per 3x3 page
    per_page = 9
    pages = [loaded[i : i + per_page] for i in range(0, len(loaded), per_page)]
    sheet_outputs: List[Tuple[Path, Tuple[int, int], float, int]] = []
    for pidx, page_items in enumerate(pages, 1):
        sheet_img = render_contact_sheet(
            suite_key=suite_key,
            suite_title=suite_title,
            pass_tag=pass_tag,
            items=page_items,
            page_idx=pidx,
            page_count=len(pages),
        )
        sheet_bytes, sheet_q = encode_jpeg_under_limit(sheet_img, SHEET_MAX_BYTES)
        page_suffix = f"_{pidx}of{len(pages)}" if len(pages) > 1 else ""
        sheet_name = format_tagged_name(f"{suite_key}_sheet", pass_tag, f"{page_suffix}.jpg")
        sheet_path = out_dir / sheet_name
        sheet_path.write_bytes(sheet_bytes)
        sheet_kb = len(sheet_bytes) / 1024.0
        sheet_outputs.append((sheet_path, sheet_img.size, sheet_kb, sheet_q))
        print(
            f"  [sheet] {sheet_path.name} ({sheet_img.width}x{sheet_img.height}, "
            f"{sheet_kb:.1f} KB, Q={sheet_q}, {len(page_items)} tiles)"
        )

    return telemetries, sheet_outputs


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Compose compact live UE 5.8 JPEGs, contact sheets, and luma telemetry."
    )
    parser.add_argument(
        "--suite",
        choices=[*SUITES.keys(), "all"],
        default="all",
        help="Showcase suite to compose (default: all).",
    )
    parser.add_argument(
        "--pass-tag",
        default="p3",
        help="Pass tag appended to output JPEGs and contact sheets (default: p3).",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=DEFAULT_OUT_DIR,
        help=f"Output directory for JPEGs and sheets (default: {DEFAULT_OUT_DIR}).",
    )
    parser.add_argument(
        "--shots-dir",
        type=Path,
        default=DEFAULT_SHOTS_DIR,
        help=f"Input Saved/Shots directory (default: {DEFAULT_SHOTS_DIR}).",
    )
    parser.add_argument(
        "--filter",
        default="",
        help="Optional comma-separated substring filter on PNG filenames (e.g. inside,obsidian).",
    )
    parser.add_argument(
        "--recent-minutes",
        type=float,
        default=None,
        help="Optional mtime cutoff in minutes to include only freshly captured PNGs.",
    )
    parser.add_argument(
        "--json-out",
        type=Path,
        default=None,
        help="Optional path to write full structured telemetry JSON.",
    )
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = build_arg_parser().parse_args(argv)
    target_suites = list(SUITES.keys()) if args.suite == "all" else [args.suite]
    filters = [tok.strip() for tok in args.filter.split(",") if tok.strip()]

    all_telemetry: List[ShotTelemetry] = []
    all_sheets: List[Tuple[Path, Tuple[int, int], float, int]] = []

    for skey in target_suites:
        tels, sheets = process_suite(
            suite_key=skey,
            shots_dir=args.shots_dir,
            out_dir=args.out_dir,
            pass_tag=args.pass_tag,
            name_filters=filters,
            recent_minutes=args.recent_minutes,
        )
        all_telemetry.extend(tels)
        all_sheets.extend(sheets)

    flagged = [t for t in all_telemetry if t.flags]
    print("\n=== Visual QA Summary ===")
    print(
        f"  Suites processed : {', '.join(target_suites)}\n"
        f"  Individual JPEGs : {len(all_telemetry)} (all 1280x720, < 350 KB)\n"
        f"  Contact sheets   : {len(all_sheets)} (all <= 1400x1000, < 460 KB)\n"
        f"  Flagged shots    : {len(flagged)}"
    )
    if flagged:
        for t in flagged:
            print(
                f"    [WARN] {t.suite}/{t.source_name}: {','.join(t.flags)} "
                f"(mean={t.mean_luma:.1f}, std={t.luma_std:.1f}, "
                f"p05/p50/p95={t.p05}/{t.p50}/{t.p95})"
            )

    if args.json_out is not None:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "pass_tag": args.pass_tag,
            "out_dir": str(args.out_dir),
            "shots": [asdict(t) for t in all_telemetry],
            "sheets": [
                {"path": str(p), "width": sz[0], "height": sz[1], "kb": round(kb, 1), "quality": q}
                for p, sz, kb, q in all_sheets
            ],
        }
        args.json_out.write_text(json.dumps(payload, indent=2) + "\n")
        print(f"  Telemetry JSON   : {args.json_out}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
