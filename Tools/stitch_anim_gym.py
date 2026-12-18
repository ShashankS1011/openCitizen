#!/opt/homebrew/bin/python3
"""Post-processor for the UE 5.8 MetaHuman Animation Gym Showcase (-PlanetAnimGymShowcase).

Turns captured 36-frame @ 18 FPS PNG sequences (`anim_gym_<clip>_f00.png` .. `f35.png`) and
`Saved/Reports/anim_gym_telemetry.json` into:
  1. Smooth full-color animated `.webp` per clip (`anim_gym_<clip>.webp`, 18 FPS, infinite loop)
  2. Smooth animated `.gif` per clip (`anim_gym_<clip>.gif`, 18 FPS, infinite loop)
  3. Optional H.264 `.mp4` per clip (`anim_gym_<clip>.mp4`) when `ffmpeg` is on PATH
  4. High-resolution 4x3 filmstrip `.jpg` contact sheet per clip (`anim_gym_<clip>_filmstrip.jpg`)
     evenly spanning the full clip with per-frame timestamps and clip telemetry header
  5. Interactive grouped HTML gallery (`Saved/AnimGym/index.html`) organizing all 10 clips into
     Weapon Handling, Locomotion & Traversal, and Cover & RigLogic Facial Expressions with
     crisp titles and telemetry badges.

Usage:
    /opt/homebrew/bin/python3 Tools/stitch_anim_gym.py \
        --input-dir Saved/Screenshots/LinuxEditor \
        --telemetry Saved/Reports/anim_gym_telemetry.json \
        --output-dir Saved/AnimGym
"""

from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

try:
    from PIL import Image, ImageDraw, ImageFont

    HAS_PIL = True
except ImportError:
    Image = None  # type: ignore[assignment]
    ImageDraw = None  # type: ignore[assignment]
    ImageFont = None  # type: ignore[assignment]
    HAS_PIL = False

FRAME_FILE_RE = re.compile(r"^anim_gym_(?P<clip>[A-Za-z0-9_]+)_f(?P<frame>\d{2})\.(?:png|jpg|jpeg)$")

CANONICAL_CLIP_ORDER: tuple[str, ...] = (
    "walk_unarmed_profile",
    "walk_catwalk_profile",
    "rifle_ads_closeup",
    "rifle_walk_lowered",
    "rifle_reload_seq",
    "pistol_ads_closeup",
    "crate_carry_walk",
    "gasp_barricade_vault",
    "division_cover_peek_reload",
    "facial_mood_closeup",
)

KIMODO_CLIP_ORDER: tuple[str, ...] = (
    "kimodo_rifle_patrol_lowready",
    "kimodo_division_cover_peek",
    "kimodo_diner_seated_drink",
    "kimodo_workbench_wrench_repair",
    "kimodo_bunk_lie_sleep",
)

KIMODO_CLIP_GROUPS: tuple[dict[str, Any], ...] = (
    {
        "id": "kimodo-poc-showcase",
        "title": "NVIDIA Kimodo PoC (SOMA-77 -> MetaHuman)",
        "subtitle": "5 generative neural motion clips (Kimodo-SOMA-RP) retargeted directly onto SpaceGame MetaHumans at 18 FPS with calibrated ergonomic props.",
        "clips": KIMODO_CLIP_ORDER,
    },
)

CLIP_GROUPS: tuple[dict[str, Any], ...] = (
    {
        "id": "weapon-handling",
        "title": "Weapon Handling",
        "subtitle": "Lyra Rifle & Pistol ADS grips, low-ready patrol locomotion, and upper-body reload choreography.",
        "clips": (
            "rifle_ads_closeup",
            "rifle_walk_lowered",
            "rifle_reload_seq",
            "pistol_ads_closeup",
        ),
    },
    {
        "id": "locomotion-traversal",
        "title": "Locomotion & Traversal",
        "subtitle": "Unarmed locomotion, open-grate catwalk Foot-Lock IK, cargo carry, and GASP 1.05 m barricade vaulting.",
        "clips": (
            "walk_unarmed_profile",
            "walk_catwalk_profile",
            "crate_carry_walk",
            "gasp_barricade_vault",
        ),
    },
    {
        "id": "cover-facial",
        "title": "Cover & RigLogic Facial Expressions",
        "subtitle": "Division tactical cover peek-and-reload state machine and 40-curve RigLogic expressive facial portrait.",
        "clips": (
            "division_cover_peek_reload",
            "facial_mood_closeup",
        ),
    },
)

CLIP_METADATA: dict[str, dict[str, str]] = {
    "rifle_ads_closeup": {
        "title": "Rifle ADS Close-Up",
        "subtitle": "SM_rifle v3 — Lyra ADS Finger Grip & Foregrip IK",
    },
    "rifle_walk_lowered": {
        "title": "Lowered Rifle Patrol Walk",
        "subtitle": "SM_rifle v3 — Muzzle-Down Low-Ready Locomotion",
    },
    "rifle_reload_seq": {
        "title": "Rifle Reload Sequence",
        "subtitle": "Lyra Upper-Body Mag-Out -> Mag-In -> Bolt Rack -> Foregrip",
    },
    "pistol_ads_closeup": {
        "title": "Pistol ADS Close-Up",
        "subtitle": "SM_pistol v3 — Two-Handed Weaver Grip & Trigger Discipline",
    },
    "walk_unarmed_profile": {
        "title": "Unarmed Walk Profile",
        "subtitle": "Flat Port Meridian Apron + Calibrated Metric Height Ruler",
    },
    "walk_catwalk_profile": {
        "title": "Open-Grate Catwalk Walk",
        "subtitle": "7.5 cm Foot-Sole Sphere-Sweep IK — Zero Bent-Knee Drop",
    },
    "crate_carry_walk": {
        "title": "Cargo Crate Carry Walk",
        "subtitle": "Two-Handed Dual-Handle Carry Locomotion",
    },
    "gasp_barricade_vault": {
        "title": "GASP Barricade Vault",
        "subtitle": "1.05 m Tier-3 Barricade — Motion-Warped GASP Vault",
    },
    "division_cover_peek_reload": {
        "title": "Division Cover Peek & Reload",
        "subtitle": "1.05 m Barricade — CoverIdle -> CoverPeekOverTop -> CoverReloading",
    },
    "facial_mood_closeup": {
        "title": "RigLogic Expressive Facial Close-Up",
        "subtitle": "RelaxedSmile + Blink/Speech -> FocusedCombat -> PainFlinch -> Neutral",
    },
    "kimodo_rifle_patrol_lowready": {
        "title": "Kimodo: Rifle Patrol Low-Ready Walk",
        "subtitle": "NVIDIA Kimodo-SOMA-RP -> MetaHuman — Muzzle-Down Tactical Patrol Loop (3.0 s)",
    },
    "kimodo_division_cover_peek": {
        "title": "Kimodo: Division Low-Cover Peek & Duck",
        "subtitle": "NVIDIA Kimodo-SOMA-RP -> MetaHuman — 1.05 m Barricade Crouch -> Peek ADS -> Duck (4.0 s)",
    },
    "kimodo_diner_seated_drink": {
        "title": "Kimodo: Diner Booth Seated Mug Drink",
        "subtitle": "NVIDIA Kimodo-SOMA-RP -> MetaHuman — 0.48 m Booth / 0.76 m Table Mug Sip (4.0 s)",
    },
    "kimodo_workbench_wrench_repair": {
        "title": "Kimodo: Workbench Wrench Repair",
        "subtitle": "NVIDIA Kimodo-SOMA-RP -> MetaHuman — 0.95 m Industrial Workbench Bolt Torque Loop (4.0 s)",
    },
    "kimodo_bunk_lie_sleep": {
        "title": "Kimodo: Crew Bunk Climb-In & Sleep",
        "subtitle": "NVIDIA Kimodo-SOMA-RP -> MetaHuman — 0.52 m Mattress / 0.62 m Pillow Climb-In & Lie Down (4.0 s)",
    },
}


def discover_clip_frames(
    input_dir: Path,
    allowed_clips: set[str] | None = None,
    mode: str = "core",
) -> dict[str, list[tuple[int, Path]]]:
    """Scan input_dir for anim_gym_<clip>_fNN.png files grouped and sorted by frame index."""
    grouped: dict[str, list[tuple[int, Path]]] = {}
    if not input_dir.exists():
        return grouped

    mode_norm = (mode or "core").strip().lower()
    mode_filter: set[str] | None = None
    if mode_norm in ("kimodo", "kimodo_poc"):
        mode_filter = set(KIMODO_CLIP_ORDER)

    for path in sorted(input_dir.iterdir()):
        if not path.is_file():
            continue
        match = FRAME_FILE_RE.match(path.name)
        if not match:
            continue
        clip_name = match.group("clip")
        if mode_filter is not None and clip_name not in mode_filter:
            continue
        if allowed_clips and clip_name not in allowed_clips:
            continue
        frame_idx = int(match.group("frame"))
        grouped.setdefault(clip_name, []).append((frame_idx, path))

    ordered: dict[str, list[tuple[int, Path]]] = {}
    order_seq: tuple[str, ...] = (
        KIMODO_CLIP_ORDER
        if mode_norm in ("kimodo", "kimodo_poc")
        else (CANONICAL_CLIP_ORDER + KIMODO_CLIP_ORDER)
    )
    for canonical in order_seq:
        if canonical in grouped:
            ordered[canonical] = sorted(grouped.pop(canonical), key=lambda pair: pair[0])
    for extra in sorted(grouped.keys()):
        ordered[extra] = sorted(grouped[extra], key=lambda pair: pair[0])
    return ordered


def load_telemetry_map(
    telemetry_path: Path | None,
    input_dir: Path | None = None,
    mode: str = "core",
) -> dict[str, dict[str, Any]]:
    """Load anim_gym_telemetry.json (and/or kimodo_anim_gym_telemetry.json) into clip_name -> telemetry dict."""
    mode_norm = (mode or "core").strip().lower()
    candidates: list[Path] = []
    if telemetry_path is not None:
        candidates.append(telemetry_path)
    if mode_norm in ("kimodo", "kimodo_poc"):
        if input_dir is not None:
            candidates.append(input_dir / "kimodo_anim_gym_telemetry.json")
        candidates.append(Path("Saved/Reports/kimodo_anim_gym_telemetry.json"))
    if input_dir is not None:
        candidates.append(input_dir / "anim_gym_telemetry.json")
    candidates.append(Path("Saved/Reports/anim_gym_telemetry.json"))
    if mode_norm not in ("kimodo", "kimodo_poc"):
        if input_dir is not None:
            candidates.append(input_dir / "kimodo_anim_gym_telemetry.json")
        candidates.append(Path("Saved/Reports/kimodo_anim_gym_telemetry.json"))

    merged: dict[str, dict[str, Any]] = {}
    seen_paths: set[Path] = set()
    for cand in candidates:
        try:
            resolved = cand.resolve()
        except OSError:
            resolved = cand
        if resolved in seen_paths:
            continue
        seen_paths.add(resolved)
        if cand.exists() and cand.is_file():
            try:
                raw = json.loads(cand.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            clips = raw.get("clips", [])
            if isinstance(clips, list):
                for entry in clips:
                    if isinstance(entry, dict) and isinstance(entry.get("clip_name"), str):
                        merged.setdefault(entry["clip_name"], entry)
    return merged


def format_telemetry_header(clip_name: str, telemetry: dict[str, Any] | None, frame_count: int, fps: float) -> tuple[str, str]:
    """Return (title_line, metrics_line) for the 4x3 filmstrip contact sheet header."""
    duration_sec = (frame_count / fps) if fps > 0.0 else 0.0
    if not telemetry:
        title = f"ANIM GYM  |  {clip_name}  ({frame_count} frames @ {fps:.1f} FPS, {duration_sec:.2f}s)"
        metrics = "telemetry: not attached"
        return title, metrics

    label = str(telemetry.get("label", clip_name))
    passed = telemetry.get("passed", None)
    status = "PASS" if passed is True else ("FAIL" if passed is False else "INFO")
    pelvis_min = float(telemetry.get("pelvis_z_min_cm", 0.0))
    pelvis_max = float(telemetry.get("pelvis_z_max_cm", 0.0))
    foot_l = float(telemetry.get("left_foot_offset_cm", 0.0))
    foot_r = float(telemetry.get("right_foot_offset_cm", 0.0))
    hand_err = float(telemetry.get("left_hand_grip_err_cm", 0.0))
    mm_hits = int(telemetry.get("mm_hit_count", 0))

    title = f"[{status}]  {clip_name}  —  {label}"
    parts = [
        f"frames={frame_count} @ {fps:.1f}fps ({duration_sec:.2f}s)",
        f"pelvis_z=[{pelvis_min:.1f}, {pelvis_max:.1f}] cm (d={pelvis_max - pelvis_min:.1f} cm)",
        f"foot_off=(L:{foot_l:+.1f}, R:{foot_r:+.1f}) cm",
        f"hand_err={hand_err:.1f} cm",
        f"mm_hits={mm_hits}",
    ]
    traversal_clip = telemetry.get("traversal_clip")
    if isinstance(traversal_clip, str) and traversal_clip:
        clip_leaf = traversal_clip.rsplit("/", 1)[-1]
        apex_z = float(telemetry.get("traversal_apex_z_cm", 0.0))
        parts.append(f"vault={clip_leaf} (apex={apex_z:.1f}cm)")
    cover_states = telemetry.get("cover_states_visited")
    if isinstance(cover_states, list) and cover_states:
        parts.append("cover=" + "->".join(str(s) for s in cover_states))
    facial_moods = telemetry.get("facial_moods_visited")
    if isinstance(facial_moods, list) and facial_moods:
        curve_n = int(telemetry.get("facial_curve_count", 0))
        parts.append(f"riglogic={curve_n}c ({len(facial_moods)} moods)")
    metrics = "  |  ".join(parts)
    return title, metrics


def format_frame_badge(frame_idx: int, fps: float, frame_telemetry: dict[str, Any] | None = None) -> str:
    """Format crisp per-frame timestamp & optional state/pelvis readout badge."""
    t_sec = (frame_idx / fps) if fps > 0.0 else 0.0
    base = f"f{frame_idx:02d}  {t_sec:.2f}s"
    if not frame_telemetry:
        return base
    facial_mood = frame_telemetry.get("facial_mood")
    if isinstance(facial_mood, str) and facial_mood:
        blink = float(frame_telemetry.get("facial_blink_alpha", 0.0))
        jaw = float(frame_telemetry.get("facial_jaw_open_alpha", 0.0))
        return f"{base}  |  {facial_mood} (b:{blink:.2f} j:{jaw:.2f})"
    cover_state = frame_telemetry.get("cover_state")
    if isinstance(cover_state, str) and cover_state:
        return f"{base}  |  {cover_state}"
    pelvis_z = frame_telemetry.get("pelvis_z_cm")
    if isinstance(pelvis_z, (int, float)) and pelvis_z > 0.1:
        return f"{base}  |  pelvis {pelvis_z:.1f}cm"
    return base


def _select_filmstrip_frames(
    frame_pairs: list[tuple[int, Path]],
    max_slots: int,
) -> list[tuple[int, Path]]:
    """Select up to max_slots frames evenly spanning the entire clip."""
    if len(frame_pairs) <= max_slots or max_slots <= 1:
        return frame_pairs[:max_slots]
    n = len(frame_pairs)
    chosen: list[tuple[int, Path]] = []
    seen: set[int] = set()
    for slot_idx in range(max_slots):
        idx = int(round(slot_idx * (n - 1) / (max_slots - 1)))
        idx = max(0, min(n - 1, idx))
        if idx not in seen:
            seen.add(idx)
            chosen.append(frame_pairs[idx])
    return chosen


def _load_font(size: int) -> Any:
    """Load a crisp TrueType font on macOS/Linux with safe Pillow default fallback."""
    if not HAS_PIL:
        return None
    font_candidates = (
        "/System/Library/Fonts/Menlo.ttc",
        "/System/Library/Fonts/Supplemental/Menlo.ttc",
        "/System/Library/Fonts/Helvetica.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    )
    for font_path in font_candidates:
        if Path(font_path).exists():
            try:
                return ImageFont.truetype(font_path, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def build_contact_sheet_jpg(
    clip_name: str,
    frame_pairs: list[tuple[int, Path]],
    out_jpg: Path,
    telemetry: dict[str, Any] | None = None,
    fps: float = 18.0,
    cols: int = 4,
    rows: int = 3,
    tile_width: int = 640,
    jpg_quality: int = 92,
) -> Path:
    """Render a crisp 4x3 filmstrip JPG contact sheet evenly spanning the clip with telemetry header."""
    if not HAS_PIL:
        raise RuntimeError("Pillow (PIL) is required to build contact sheets. Run with /opt/homebrew/bin/python3.")
    if not frame_pairs:
        raise ValueError(f"No frames supplied for clip '{clip_name}'")

    with Image.open(frame_pairs[0][1]) as first_img:
        src_w, src_h = first_img.size

    tile_w = max(160, int(tile_width))
    tile_h = max(90, int(round(tile_w * (src_h / max(src_w, 1)))))
    pad = 10
    header_h = 84

    sheet_w = cols * tile_w + (cols + 1) * pad
    sheet_h = header_h + rows * tile_h + (rows + 1) * pad
    sheet = Image.new("RGB", (sheet_w, sheet_h), (18, 22, 28))
    draw = ImageDraw.Draw(sheet)

    title_font = _load_font(22)
    meta_font = _load_font(15)
    badge_font = _load_font(15)

    # Header bar
    draw.rectangle([(0, 0), (sheet_w, header_h)], fill=(26, 32, 42))
    draw.line([(0, header_h - 1), (sheet_w, header_h - 1)], fill=(70, 145, 210), width=2)
    title_line, metrics_line = format_telemetry_header(clip_name, telemetry, len(frame_pairs), fps)
    status_color = (110, 235, 150) if (telemetry and telemetry.get("passed") is True) else (240, 244, 248)
    draw.text((pad + 6, 14), title_line, fill=status_color, font=title_font)
    draw.text((pad + 6, 48), metrics_line, fill=(195, 208, 222), font=meta_font)

    frame_meta_by_idx: dict[int, dict[str, Any]] = {}
    if telemetry and isinstance(telemetry.get("frames"), list):
        for f_rec in telemetry["frames"]:
            if isinstance(f_rec, dict) and isinstance(f_rec.get("frame"), int):
                frame_meta_by_idx[f_rec["frame"]] = f_rec

    max_slots = cols * rows
    selected_pairs = _select_filmstrip_frames(frame_pairs, max_slots)
    resample_filter = getattr(Image, "Resampling", Image).LANCZOS

    for slot_idx, (frame_idx, frame_path) in enumerate(selected_pairs):
        row_i = slot_idx // cols
        col_i = slot_idx % cols
        x0 = pad + col_i * (tile_w + pad)
        y0 = header_h + pad + row_i * (tile_h + pad)

        with Image.open(frame_path) as raw_frame:
            tile_img = raw_frame.convert("RGB").resize((tile_w, tile_h), resample_filter)
        sheet.paste(tile_img, (x0, y0))
        draw.rectangle([(x0, y0), (x0 + tile_w - 1, y0 + tile_h - 1)], outline=(58, 68, 82), width=1)

        badge_text = format_frame_badge(frame_idx, fps, frame_meta_by_idx.get(frame_idx))
        bbox = draw.textbbox((0, 0), badge_text, font=badge_font)
        bw = (bbox[2] - bbox[0]) + 16
        bh = (bbox[3] - bbox[1]) + 10
        draw.rectangle([(x0 + 8, y0 + 8), (x0 + 8 + bw, y0 + 8 + bh)], fill=(14, 18, 24))
        draw.rectangle([(x0 + 8, y0 + 8), (x0 + 8 + bw, y0 + 8 + bh)], outline=(82, 160, 224), width=1)
        draw.text((x0 + 16, y0 + 12), badge_text, fill=(242, 246, 250), font=badge_font)

    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_jpg, format="JPEG", quality=jpg_quality, optimize=True)
    return out_jpg


def build_animated_gif(
    frame_pairs: list[tuple[int, Path]],
    out_gif: Path,
    fps: float = 18.0,
    gif_width: int = 768,
) -> Path:
    """Stitch ordered frames into a smooth looping animated GIF."""
    if not HAS_PIL:
        raise RuntimeError("Pillow (PIL) is required to build animated GIFs. Run with /opt/homebrew/bin/python3.")
    if not frame_pairs:
        raise ValueError("No frames supplied for GIF generation")

    resample_filter = getattr(Image, "Resampling", Image).LANCZOS
    duration_ms = max(20, int(round(1000.0 / max(fps, 1.0))))
    badge_font = _load_font(16)

    pil_frames: list[Any] = []
    for frame_idx, frame_path in frame_pairs:
        with Image.open(frame_path) as raw_frame:
            rgb = raw_frame.convert("RGB")
            if gif_width > 0 and rgb.width > gif_width:
                target_h = max(90, int(round(rgb.height * (gif_width / rgb.width))))
                rgb = rgb.resize((gif_width, target_h), resample_filter)
            draw = ImageDraw.Draw(rgb)
            badge = format_frame_badge(frame_idx, fps)
            bbox = draw.textbbox((0, 0), badge, font=badge_font)
            bw = (bbox[2] - bbox[0]) + 14
            bh = (bbox[3] - bbox[1]) + 8
            draw.rectangle([(10, 10), (10 + bw, 10 + bh)], fill=(14, 18, 24))
            draw.text((17, 13), badge, fill=(245, 248, 252), font=badge_font)
            pil_frames.append(rgb.quantize(colors=256, method=Image.Quantize.MEDIANCUT))

    out_gif.parent.mkdir(parents=True, exist_ok=True)
    pil_frames[0].save(
        out_gif,
        format="GIF",
        save_all=True,
        append_images=pil_frames[1:],
        duration=duration_ms,
        loop=0,
        optimize=True,
    )
    return out_gif


def build_animated_webp(
    frame_pairs: list[tuple[int, Path]],
    out_webp: Path,
    fps: float = 18.0,
    webp_width: int = 960,
    quality: int = 86,
) -> Path | None:
    """Stitch ordered frames into a full-color 24-bit looping animated WebP (smooth video quality without ffmpeg)."""
    if not HAS_PIL or not frame_pairs:
        return None
    resample_filter = getattr(Image, "Resampling", Image).LANCZOS
    duration_ms = max(16, int(round(1000.0 / max(fps, 1.0))))
    badge_font = _load_font(18)

    rgb_frames: list[Any] = []
    for frame_idx, frame_path in frame_pairs:
        with Image.open(frame_path) as raw_frame:
            rgb = raw_frame.convert("RGB")
            if webp_width > 0 and rgb.width > webp_width:
                target_h = max(90, int(round(rgb.height * (webp_width / rgb.width))))
                rgb = rgb.resize((webp_width, target_h), resample_filter)
            draw = ImageDraw.Draw(rgb)
            badge = format_frame_badge(frame_idx, fps)
            bbox = draw.textbbox((0, 0), badge, font=badge_font)
            bw = (bbox[2] - bbox[0]) + 14
            bh = (bbox[3] - bbox[1]) + 8
            draw.rectangle([(10, 10), (10 + bw, 10 + bh)], fill=(14, 18, 24))
            draw.text((17, 13), badge, fill=(245, 248, 252), font=badge_font)
            rgb_frames.append(rgb)

    out_webp.parent.mkdir(parents=True, exist_ok=True)
    try:
        rgb_frames[0].save(
            out_webp,
            format="WEBP",
            save_all=True,
            append_images=rgb_frames[1:],
            duration=duration_ms,
            loop=0,
            quality=quality,
            method=4,
        )
        return out_webp
    except Exception:
        return None


def build_mp4_if_ffmpeg(
    clip_name: str,
    input_dir: Path,
    out_mp4: Path,
    fps: float = 18.0,
) -> Path | None:
    """Encode an H.264 MP4 from anim_gym_<clip>_f%02d.png if ffmpeg is installed."""
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        return None
    pattern = str(input_dir / f"anim_gym_{clip_name}_f%02d.png")
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        ffmpeg_bin,
        "-y",
        "-framerate",
        f"{fps:.4f}",
        "-i",
        pattern,
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-crf",
        "18",
        "-vf",
        "pad=ceil(iw/2)*2:ceil(ih/2)*2",
        str(out_mp4),
    ]
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if proc.returncode == 0 and out_mp4.exists() and out_mp4.stat().st_size > 0:
        return out_mp4
    return None


def build_clip_badges(
    clip_name: str,
    telemetry: dict[str, Any] | None,
    frame_count: int,
    fps: float,
) -> list[tuple[str, str]]:
    """Build crisp (label, tone) telemetry badges for an HTML gallery card."""
    badges: list[tuple[str, str]] = []
    duration_sec = (frame_count / fps) if fps > 0.0 else 0.0
    if telemetry:
        passed = telemetry.get("passed", None)
        if passed is True:
            badges.append(("PASS", "pass"))
        elif passed is False:
            badges.append(("FAIL", "fail"))
        else:
            badges.append(("INFO", "info"))
    else:
        badges.append(("STAGED", "info"))

    if frame_count > 0:
        badges.append((f"{frame_count}f @ {fps:.0f} FPS ({duration_sec:.2f}s)", "info"))

    if not telemetry:
        return badges

    pelvis_min = float(telemetry.get("pelvis_z_min_cm", 0.0))
    pelvis_max = float(telemetry.get("pelvis_z_max_cm", 0.0))
    if pelvis_max > 0.1:
        badges.append((f"pelvis {pelvis_min:.1f}–{pelvis_max:.1f} cm", "info"))

    max_foot = float(telemetry.get("max_abs_foot_offset_cm", 0.0))
    if max_foot == 0.0:
        foot_l = abs(float(telemetry.get("left_foot_offset_cm", 0.0)))
        foot_r = abs(float(telemetry.get("right_foot_offset_cm", 0.0)))
        max_foot = max(foot_l, foot_r)
    if clip_name in ("walk_unarmed_profile", "walk_catwalk_profile", "rifle_walk_lowered", "crate_carry_walk") or max_foot > 0.05:
        badges.append((f"foot max {max_foot:.1f} cm", "info"))

    hand_err = float(telemetry.get("left_hand_grip_err_cm", 0.0))
    if hand_err > 0.05:
        badges.append((f"grip err {hand_err:.1f} cm", "info"))

    mm_hits = int(telemetry.get("mm_hit_count", 0))
    if mm_hits > 0:
        badges.append((f"MM {mm_hits} hits", "accent"))

    traversal_clip = telemetry.get("traversal_clip")
    if isinstance(traversal_clip, str) and traversal_clip:
        clip_leaf = traversal_clip.rsplit("/", 1)[-1]
        apex_z = float(telemetry.get("traversal_apex_z_cm", 0.0))
        badges.append((f"vault: {clip_leaf}", "accent"))
        if apex_z > 0.1:
            badges.append((f"apex {apex_z:.1f} cm", "pass"))

    cover_states = telemetry.get("cover_states_visited")
    if isinstance(cover_states, list) and cover_states:
        badges.append((" -> ".join(str(s) for s in cover_states), "accent"))

    facial_moods = telemetry.get("facial_moods_visited")
    if isinstance(facial_moods, list) and facial_moods:
        curve_n = int(telemetry.get("facial_curve_count", 0))
        max_blink = float(telemetry.get("facial_max_blink_alpha", 0.0))
        max_jaw = float(telemetry.get("facial_max_jaw_open_alpha", 0.0))
        badges.append((f"RigLogic {curve_n} DNA curves", "accent"))
        badges.append((" -> ".join(str(m) for m in facial_moods), "info"))
        badges.append((f"blink {max_blink:.2f} · jaw {max_jaw:.2f}", "pass"))

    if "kimodo_sequence_loaded" in telemetry or "kimodo_sequence_path" in telemetry:
        kimodo_loaded = bool(telemetry.get("kimodo_sequence_loaded", False))
        kimodo_seq = str(telemetry.get("kimodo_sequence_path") or "")
        if kimodo_loaded:
            badges.append(("Kimodo SOMA-77", "pass"))
            if kimodo_seq:
                seq_leaf = kimodo_seq.rsplit("/", 1)[-1].split(".", 1)[0]
                badges.append((seq_leaf, "accent"))
        else:
            badges.append(("Fallback Pose (Pending Import)", "info"))

    return badges


def build_index_html(
    output_dir: Path,
    stitched_results: list[dict[str, Any]],
    telemetry_map: dict[str, dict[str, Any]] | None = None,
    fps: float = 18.0,
    *,
    mode: str = "core",
    html_filename: str | None = None,
) -> Path:
    """Render Saved/AnimGym/index.html (or kimodo_index.html) grouping clips with telemetry badges."""
    mode_norm = (mode or "core").strip().lower()
    is_kimodo_only = mode_norm in ("kimodo", "kimodo_poc")
    tmap = telemetry_map or {}
    results_by_clip: dict[str, dict[str, Any]] = {
        str(rec["clip_name"]): rec
        for rec in stitched_results
        if isinstance(rec, dict) and isinstance(rec.get("clip_name"), str)
    }

    # Include any existing rendered clips already on disk in output_dir when doing partial updates.
    scan_order = KIMODO_CLIP_ORDER if is_kimodo_only else (CANONICAL_CLIP_ORDER + KIMODO_CLIP_ORDER)
    for canonical in scan_order:
        if canonical in results_by_clip:
            continue
        webp_cand = output_dir / f"anim_gym_{canonical}.webp"
        gif_cand = output_dir / f"anim_gym_{canonical}.gif"
        jpg_cand = output_dir / f"anim_gym_{canonical}_filmstrip.jpg"
        mp4_cand = output_dir / f"anim_gym_{canonical}.mp4"
        if webp_cand.exists() or gif_cand.exists() or jpg_cand.exists():
            telem_entry = tmap.get(canonical, {})
            inferred_frames = int(telem_entry.get("frames_captured", telem_entry.get("frames_expected", 36)))
            results_by_clip[canonical] = {
                "clip_name": canonical,
                "frames": inferred_frames,
                "webp": str(webp_cand) if webp_cand.exists() else None,
                "gif": str(gif_cand) if gif_cand.exists() else None,
                "filmstrip_jpg": str(jpg_cand) if jpg_cand.exists() else None,
                "mp4": str(mp4_cand) if mp4_cand.exists() else None,
            }

    if is_kimodo_only:
        base_groups: list[dict[str, Any]] = list(KIMODO_CLIP_GROUPS)
    else:
        base_groups = list(CLIP_GROUPS)
        has_any_kimodo = any(c in results_by_clip for c in KIMODO_CLIP_ORDER) or mode_norm == "all"
        if has_any_kimodo:
            base_groups.extend(KIMODO_CLIP_GROUPS)

    known_grouped = {c for grp in base_groups for c in grp["clips"]}
    extra_clips = sorted(
        c for c in results_by_clip.keys()
        if c not in known_grouped and (not is_kimodo_only or c in KIMODO_CLIP_ORDER)
    )

    sections: list[dict[str, Any]] = [
        {
            "id": grp["id"],
            "title": grp["title"],
            "subtitle": grp["subtitle"],
            "clips": list(grp["clips"]),
        }
        for grp in base_groups
    ]
    if extra_clips:
        sections.append(
            {
                "id": "additional-clips",
                "title": "Additional Clips",
                "subtitle": "Custom or filtered Animation Gym captures.",
                "clips": extra_clips,
            }
        )

    section_clip_set = {c for sec in sections for c in sec["clips"]}
    visible_present = [c for c in results_by_clip if c in section_clip_set]
    total_clips_present = len(visible_present)
    passed_count = sum(1 for c in visible_present if tmap.get(c, {}).get("passed") is True)
    failed_count = sum(1 for c in visible_present if tmap.get(c, {}).get("passed") is False)
    if failed_count > 0:
        overall_badge_text = f"{failed_count} FAILED / {total_clips_present} CLIPS"
        overall_badge_cls = "fail"
    elif passed_count == total_clips_present and total_clips_present > 0:
        overall_badge_text = f"ALL {passed_count}/{total_clips_present} PASS"
        overall_badge_cls = "pass"
    else:
        overall_badge_text = f"{total_clips_present} CLIPS STAGED"
        overall_badge_cls = "info"

    nav_links_html = "\n".join(
        f'      <a class="nav-pill" href="#{html.escape(sec["id"])}">{html.escape(sec["title"])}</a>'
        for sec in sections
    )

    sections_html_parts: list[str] = []
    card_num = 0
    for sec in sections:
        cards_html: list[str] = []
        for clip_name in sec["clips"]:
            card_num += 1
            rec = results_by_clip.get(clip_name)
            telem = tmap.get(clip_name)
            meta = CLIP_METADATA.get(clip_name, {})
            title = meta.get("title") or clip_name.replace("_", " ").title()
            subtitle = meta.get("subtitle") or (str(telem.get("label")) if telem and telem.get("label") else clip_name)
            frame_count = int(rec["frames"]) if rec else int((telem or {}).get("frames_captured", 0))
            badges = build_clip_badges(clip_name, telem, frame_count, fps)
            badges_html = "".join(
                f'<span class="badge badge-{html.escape(tone)}">{html.escape(text)}</span>'
                for text, tone in badges
            )

            webp_name = f"anim_gym_{clip_name}.webp"
            gif_name = f"anim_gym_{clip_name}.gif"
            jpg_name = f"anim_gym_{clip_name}_filmstrip.jpg"
            mp4_name = f"anim_gym_{clip_name}.mp4"

            has_webp = bool(rec and rec.get("webp"))
            has_gif = bool(rec and rec.get("gif"))
            has_jpg = bool(rec and rec.get("filmstrip_jpg"))
            has_mp4 = bool(rec and rec.get("mp4"))

            if has_webp:
                media_html = f'<img src="{html.escape(webp_name)}" alt="{html.escape(clip_name)}" loading="lazy" />'
            elif has_gif:
                media_html = f'<img src="{html.escape(gif_name)}" alt="{html.escape(clip_name)}" loading="lazy" />'
            elif has_jpg:
                media_html = f'<img src="{html.escape(jpg_name)}" alt="{html.escape(clip_name)}" loading="lazy" />'
            else:
                media_html = (
                    f'<div class="placeholder">Awaiting capture frames for <code>{html.escape(clip_name)}</code></div>'
                )

            link_items: list[str] = []
            if has_webp:
                link_items.append(f'<a href="{html.escape(webp_name)}">Open {fps:.0f}fps WebP</a>')
            if has_gif:
                link_items.append(f'<a href="{html.escape(gif_name)}">Open GIF</a>')
            if has_jpg:
                link_items.append(f'<a href="{html.escape(jpg_name)}">Open Filmstrip</a>')
            if has_mp4:
                link_items.append(f'<a href="{html.escape(mp4_name)}">Open MP4</a>')
            links_html = "".join(link_items) if link_items else '<span class="muted">Pending live capture</span>'

            cards_html.append(
                f"""      <article class="card" data-clip="{html.escape(clip_name)}">
        <div class="card-head">
          <h3>{card_num}. {html.escape(title)}</h3>
          <p class="card-sub">{html.escape(subtitle)}</p>
          <div class="badges">{badges_html}</div>
        </div>
        {media_html}
        <div class="links">{links_html}</div>
      </article>"""
            )

        sections_html_parts.append(
            f"""  <section class="group" id="{html.escape(sec["id"])}">
    <div class="group-header">
      <h2>{html.escape(sec["title"])}</h2>
      <p>{html.escape(sec["subtitle"])}</p>
    </div>
    <div class="grid">
{chr(10).join(cards_html)}
    </div>
  </section>"""
        )

    if is_kimodo_only:
        page_title = f"SpaceGame — NVIDIA Kimodo PoC MetaHuman Showcase (5 Clips · 36 Frames @ {fps:.0f} FPS)"
        hero_heading = f"SpaceGame — NVIDIA Kimodo PoC MetaHuman Showcase (5 Clips · 36 Frames @ {fps:.0f} FPS)"
        hero_subtitle = "5 NVIDIA Kimodo-SOMA-RP generative animations retargeted directly onto SpaceGame MetaHumans with calibrated ergonomic props."
        hero_count_badge = f"5 Kimodo PoC Clips · {fps:.0f} FPS"
    else:
        canonical_count = sum(len(sec["clips"]) for sec in sections)
        page_title = f"SpaceGame — MetaHuman Animation Gym Viewer ({canonical_count} Clips · 36 Frames @ {fps:.0f} FPS)"
        hero_heading = f"SpaceGame — MetaHuman Animation Gym ({canonical_count} Showcase Clips · 36 Frames @ {fps:.0f} FPS)"
        hero_subtitle = "Smooth 24-bit full-color animated WebP/GIF clips, 4x3 filmstrips, and live UE 5.8 telemetry organized by subsystem."
        hero_count_badge = f"{canonical_count} Canonical Clips · {fps:.0f} FPS"

    doc_html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>{html.escape(page_title)}</title>
  <style>
    :root {{
      --bg: #0d1117;
      --surface: #161b22;
      --border: #30363d;
      --text: #e6edf3;
      --muted: #8b949e;
      --blue: #58a6ff;
      --link: #79c0ff;
      --pass-bg: #122b1e;
      --pass-fg: #56d364;
      --pass-bd: #2ea043;
      --fail-bg: #321619;
      --fail-fg: #ff7b72;
      --fail-bd: #f85149;
      --accent-bg: #152438;
      --accent-fg: #79c0ff;
      --accent-bd: #388bfd;
      --info-bg: #1c2128;
      --info-fg: #c9d1d9;
      --info-bd: #3b434d;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      background: var(--bg);
      color: var(--text);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      margin: 0;
      padding: 24px 28px 48px;
    }}
    header.hero {{
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: flex-end;
      gap: 16px;
      border-bottom: 1px solid var(--border);
      padding-bottom: 18px;
      margin-bottom: 24px;
    }}
    header.hero h1 {{ margin: 0 0 6px 0; font-size: 24px; }}
    header.hero p.sub {{ color: var(--muted); margin: 0; font-size: 14px; }}
    .hero-meta {{ display: flex; flex-wrap: wrap; align-items: center; gap: 10px; }}
    nav.section-nav {{ display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 26px; }}
    .nav-pill {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 999px;
      color: var(--link);
      font-size: 13px;
      font-weight: 600;
      padding: 6px 14px;
      text-decoration: none;
    }}
    .nav-pill:hover {{ border-color: var(--blue); color: #fff; }}
    section.group {{ margin-bottom: 34px; }}
    .group-header {{ margin-bottom: 14px; }}
    .group-header h2 {{
      margin: 0 0 4px 0;
      font-size: 19px;
      color: #f0f6fc;
      border-left: 4px solid var(--blue);
      padding-left: 10px;
    }}
    .group-header p {{ margin: 0 0 0 14px; color: var(--muted); font-size: 13px; }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(520px, 1fr));
      gap: 20px;
    }}
    .card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 14px;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }}
    .card h3 {{ margin: 0; font-size: 16px; color: var(--blue); }}
    .card-sub {{ margin: 3px 0 0 0; font-size: 12.5px; color: var(--muted); }}
    .badges {{ display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }}
    .badge {{
      display: inline-block;
      font-size: 11.5px;
      font-weight: 600;
      padding: 2px 8px;
      border-radius: 999px;
      border: 1px solid transparent;
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    }}
    .badge-pass {{ background: var(--pass-bg); color: var(--pass-fg); border-color: var(--pass-bd); }}
    .badge-fail {{ background: var(--fail-bg); color: var(--fail-fg); border-color: var(--fail-bd); }}
    .badge-accent {{ background: var(--accent-bg); color: var(--accent-fg); border-color: var(--accent-bd); }}
    .badge-info {{ background: var(--info-bg); color: var(--info-fg); border-color: var(--info-bd); }}
    .card img {{ width: 100%; border-radius: 6px; display: block; background: #000; }}
    .placeholder {{
      min-height: 240px;
      display: flex;
      align-items: center;
      justify-content: center;
      border: 1px dashed var(--border);
      border-radius: 6px;
      color: var(--muted);
      font-size: 13px;
      background: #0b0e13;
    }}
    .links {{ font-size: 13px; display: flex; flex-wrap: wrap; gap: 14px; }}
    .links a {{ color: var(--link); text-decoration: none; }}
    .links a:hover {{ text-decoration: underline; }}
    .muted {{ color: var(--muted); }}
  </style>
</head>
<body>
  <header class="hero">
    <div>
      <h1>{html.escape(hero_heading)}</h1>
      <p class="sub">{html.escape(hero_subtitle)}</p>
    </div>
    <div class="hero-meta">
      <span class="badge badge-{html.escape(overall_badge_cls)}">{html.escape(overall_badge_text)}</span>
      <span class="badge badge-info">{html.escape(hero_count_badge)}</span>
    </div>
  </header>
  <nav class="section-nav">
{nav_links_html}
  </nav>
{chr(10).join(sections_html_parts)}
</body>
</html>
"""

    output_dir.mkdir(parents=True, exist_ok=True)
    target_filename = html_filename or ("kimodo_index.html" if is_kimodo_only else "index.html")
    out_html = output_dir / target_filename
    out_html.write_text(doc_html, encoding="utf-8")
    return out_html


def stitch_clip(
    clip_name: str,
    frame_pairs: list[tuple[int, Path]],
    output_dir: Path,
    telemetry: dict[str, Any] | None = None,
    fps: float = 18.0,
    tile_width: int = 640,
    gif_width: int = 768,
    enable_mp4: bool = True,
) -> dict[str, Any]:
    """Generate GIF, animated WebP, optional MP4, and 4x3 JPG filmstrip for one animation gym clip."""
    out_gif = build_animated_gif(
        frame_pairs=frame_pairs,
        out_gif=output_dir / f"anim_gym_{clip_name}.gif",
        fps=fps,
        gif_width=gif_width,
    )
    out_webp = build_animated_webp(
        frame_pairs=frame_pairs,
        out_webp=output_dir / f"anim_gym_{clip_name}.webp",
        fps=fps,
        webp_width=max(gif_width, 960),
    )
    out_jpg = build_contact_sheet_jpg(
        clip_name=clip_name,
        frame_pairs=frame_pairs,
        out_jpg=output_dir / f"anim_gym_{clip_name}_filmstrip.jpg",
        telemetry=telemetry,
        fps=fps,
        tile_width=tile_width,
    )
    out_mp4: Path | None = None
    if enable_mp4 and frame_pairs:
        out_mp4 = build_mp4_if_ffmpeg(
            clip_name=clip_name,
            input_dir=frame_pairs[0][1].parent,
            out_mp4=output_dir / f"anim_gym_{clip_name}.mp4",
            fps=fps,
        )

    return {
        "clip_name": clip_name,
        "frames": len(frame_pairs),
        "gif": str(out_gif),
        "webp": str(out_webp) if out_webp else None,
        "filmstrip_jpg": str(out_jpg),
        "mp4": str(out_mp4) if out_mp4 else None,
    }


def stitch_directory(
    input_dir: Path,
    output_dir: Path,
    telemetry_path: Path | None = None,
    allowed_clips: set[str] | None = None,
    fps: float = 18.0,
    tile_width: int = 640,
    gif_width: int = 768,
    enable_mp4: bool = True,
    enable_html: bool = True,
    mode: str = "core",
) -> dict[str, Any]:
    """Discover and stitch animation gym clips in input_dir and generate index.html (+ kimodo_index.html in kimodo mode)."""
    mode_norm = (mode or "core").strip().lower()
    grouped = discover_clip_frames(input_dir, allowed_clips=allowed_clips, mode=mode_norm)
    telemetry_map = load_telemetry_map(telemetry_path, input_dir=input_dir, mode=mode_norm)

    results: list[dict[str, Any]] = []
    for clip_name, frame_pairs in grouped.items():
        results.append(
            stitch_clip(
                clip_name=clip_name,
                frame_pairs=frame_pairs,
                output_dir=output_dir,
                telemetry=telemetry_map.get(clip_name),
                fps=fps,
                tile_width=tile_width,
                gif_width=gif_width,
                enable_mp4=enable_mp4,
            )
        )

    out_html: Path | None = None
    kimodo_html: Path | None = None
    if enable_html:
        if mode_norm in ("kimodo", "kimodo_poc"):
            kimodo_html = build_index_html(
                output_dir=output_dir,
                stitched_results=results,
                telemetry_map=telemetry_map,
                fps=fps,
                mode="kimodo",
                html_filename="kimodo_index.html",
            )
            # Also refresh main index.html so the 5 Kimodo clips are embedded in the unified viewer.
            out_html = build_index_html(
                output_dir=output_dir,
                stitched_results=results,
                telemetry_map=telemetry_map,
                fps=fps,
                mode="all",
                html_filename="index.html",
            )
        else:
            out_html = build_index_html(
                output_dir=output_dir,
                stitched_results=results,
                telemetry_map=telemetry_map,
                fps=fps,
                mode=mode_norm,
                html_filename="index.html",
            )

    return {
        "mode": mode_norm,
        "input_dir": str(input_dir),
        "output_dir": str(output_dir),
        "clips_stitched": len(results),
        "ffmpeg_available": shutil.which("ffmpeg") is not None,
        "index_html": str(out_html) if out_html else None,
        "kimodo_index_html": str(kimodo_html) if kimodo_html else None,
        "results": results,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Stitch Animation Gym 36-frame @ 18 FPS PNG strips into animated WebP/GIFs, optional MP4s, 4x3 JPG filmstrips, and grouped index.html."
    )
    parser.add_argument(
        "--mode",
        choices=("core", "kimodo", "kimodo_poc", "all"),
        default="core",
        help="Stitch mode: 'core' (default 10 clips + any embedded kimodo clips), 'kimodo'/'kimodo_poc' (5 NVIDIA Kimodo PoC clips + kimodo_index.html), or 'all'.",
    )
    parser.add_argument(
        "--input-dir",
        type=Path,
        default=Path("Saved/Screenshots/LinuxEditor"),
        help="Directory containing anim_gym_<clip>_f00.png .. f35.png frames.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("Saved/AnimGym"),
        help="Destination directory for .webp, .gif, .mp4, _filmstrip.jpg, and index.html outputs.",
    )
    parser.add_argument(
        "--telemetry",
        type=Path,
        default=Path("Saved/Reports/anim_gym_telemetry.json"),
        help="Path to anim_gym_telemetry.json (optional).",
    )
    parser.add_argument(
        "--clips",
        type=str,
        default="",
        help="Optional comma-separated subset of clip names to stitch.",
    )
    parser.add_argument("--fps", type=float, default=18.0, help="Playback FPS (default: 18.0).")
    parser.add_argument("--tile-width", type=int, default=640, help="Filmstrip tile width in px (default: 640).")
    parser.add_argument("--gif-width", type=int, default=768, help="Animated GIF width in px (default: 768).")
    parser.add_argument("--no-mp4", action="store_true", help="Skip MP4 encoding even if ffmpeg is available.")
    parser.add_argument("--no-html", action="store_true", help="Skip index.html viewer generation.")
    parser.add_argument("--summary-json", type=Path, default=None, help="Optional JSON manifest output path.")
    args = parser.parse_args(argv)

    if not HAS_PIL:
        print("ERROR: Pillow (PIL) is not installed for this Python interpreter. Run with /opt/homebrew/bin/python3.", file=sys.stderr)
        return 2

    allowed = {c.strip() for c in args.clips.split(",") if c.strip()} if args.clips else None
    summary = stitch_directory(
        input_dir=args.input_dir,
        output_dir=args.output_dir,
        telemetry_path=args.telemetry,
        allowed_clips=allowed,
        fps=args.fps,
        tile_width=args.tile_width,
        gif_width=args.gif_width,
        enable_mp4=not args.no_mp4,
        enable_html=not args.no_html,
        mode=args.mode,
    )

    if args.summary_json is not None:
        args.summary_json.parent.mkdir(parents=True, exist_ok=True)
        args.summary_json.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
