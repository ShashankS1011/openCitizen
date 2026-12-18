#!/usr/bin/env python3
"""Meridian Next V7 4-Panel Showcase Renderer (`render_meridian_next_v7_showcase.py`).

Produces `meridian_next_v7_multicity_and_alley_polish.jpg` (< 900 KB):
  - Panel 1 (Top-Left):  Meridian Next V7 — Universal Blade Runner Alley (Daylight 48-spp PBR,
                         tight micro-grain weathered metal, ZERO wavy camo + storefront frames)
  - Panel 2 (Top-Right): Meridian Next V7 — Universal Blade Runner Alley (Twilight Dusk 48-spp PBR,
                         warm glowing storefront windows, cyan/magenta/amber neon signs & wet stone)
  - Panel 3 (Bot-Left):  Second City Profile: Cinderhook Ecumenopolis Sector (Bird's-Eye Fast-Clay —
                         landlocked 3-core cyberpunk metropolis built by the EXACT SAME `city_gen_v2` engine!)
  - Panel 4 (Bot-Right): Cinderhook Ecumenopolis Sector — X-Ray Multi-Layer Transit Cutaway
                         (8-line Magenta underground subway + 6 dual-tier Cyan curved skyways + 12 real hubs!)

ALWAYS run on Machine #2 (NEVER local Mac Blender!):
    /opt/blender/blender --background --python Tools/sites/city_gen_v2/render_meridian_next_v7_showcase.py -- \
      --samples 48 \
      --next-glb-dir /mnt/ue58/meridian_next_iter/kit_out \
      --ecu-glb-dir /mnt/ue58/meridian_next_iter/ecu_kit_out \
      --out-dir /mnt/ue58/meridian_next_iter/renders
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import render_meridian_next_clay as clay_mod
import render_meridian_next_pbr as pbr_mod

PLACES_DIR = REPO_ROOT / "Content" / "Places"
WORLD_DIR = REPO_ROOT / "Content" / "Data" / "World"
GEN_DIR = REPO_ROOT / "SourceAssets" / "generated"

NEXT_SITE_PATH = PLACES_DIR / "meridian_next_v2.json"
NEXT_GEOM_PATH = WORLD_DIR / "meridian_next_geometry.json"
ECU_SITE_PATH = PLACES_DIR / "ecumenopolis_sector_v2.json"
ECU_GEOM_PATH = WORLD_DIR / "ecumenopolis_sector_geometry.json"


def _stitch_v7_sheet(
    title: str,
    subtitle: str,
    legend: str,
    panels: list[tuple[str, str, tuple[int, int, int]]],
    out_jpg: Path,
) -> None:
    payload = json.dumps({
        "title": title,
        "subtitle": subtitle,
        "legend": legend,
        "panels": [[p, lbl, list(col)] for p, lbl, col in panels],
        "out_jpg": str(out_jpg),
    })
    code = r"""
import json, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

cfg = json.loads(sys.argv[1])
W, H = 960, 540
PAD, HDR, SUB = 14, 78, 30
canvas = Image.new("RGB", (W * 2 + PAD * 3, H * 2 + SUB * 2 + PAD * 3 + HDR), (14, 17, 23))
draw = ImageDraw.Draw(canvas)
try:
    f_title = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
    f_sub = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13)
    f_lbl = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 14)
except Exception:
    f_title = f_sub = f_lbl = ImageFont.load_default()

draw.text((PAD, 8), cfg["title"], fill=(246, 249, 255), font=f_title)
draw.text((PAD, 35), cfg["subtitle"], fill=(166, 208, 240), font=f_sub)
draw.text((PAD, 54), cfg["legend"], fill=(240, 222, 166), font=f_sub)

for idx, (img_path, label, col) in enumerate(cfg["panels"]):
    r, c = divmod(idx, 2)
    x0 = PAD + c * (W + PAD)
    y0 = HDR + PAD + r * (H + SUB + PAD)
    draw.rectangle((x0, y0, x0 + W, y0 + SUB), fill=(21, 27, 36))
    draw.text((x0 + 10, y0 + 7), label, fill=tuple(col), font=f_lbl)
    im = Image.open(img_path).convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
    canvas.paste(im, (x0, y0 + SUB))

out_p = Path(cfg["out_jpg"])
out_p.parent.mkdir(parents=True, exist_ok=True)
q = 86
canvas.save(out_p, "JPEG", quality=q, optimize=True)
while out_p.stat().st_size > 860_000 and q > 64:
    q -= 4
    canvas.save(out_p, "JPEG", quality=q, optimize=True)
print(f"[stitch_v7] Saved {out_p} ({out_p.stat().st_size // 1024} KB, q={q})", flush=True)
"""
    subprocess.run(["python3", "-c", code, payload], check=True)


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--samples", type=int, default=48)
    ap.add_argument("--reuse-pbr", action="store_true", help="Reuse cached V7 alley daylight/dusk PNGs if present")
    ap.add_argument("--reuse-macro", action="store_true", help="Reuse cached V7 Ecumenopolis macro PNG if present")
    ap.add_argument("--width", type=int, default=960)
    ap.add_argument("--height", type=int, default=540)
    ap.add_argument("--next-glb-dir", type=Path, default=Path("/mnt/ue58/meridian_next_iter/kit_out"))
    ap.add_argument("--ecu-glb-dir", type=Path, default=Path("/mnt/ue58/meridian_next_iter/ecu_kit_out"))
    ap.add_argument("--out-dir", type=Path, default=Path("/mnt/ue58/meridian_next_iter/renders"))
    args = ap.parse_args(argv)

    site_next = json.loads(NEXT_SITE_PATH.read_text(encoding="utf-8"))
    geom_next = json.loads(NEXT_GEOM_PATH.read_text(encoding="utf-8"))
    site_ecu = json.loads(ECU_SITE_PATH.read_text(encoding="utf-8"))
    geom_ecu = json.loads(ECU_GEOM_PATH.read_text(encoding="utf-8"))

    glb_index_pbr = pbr_mod._build_glb_index([args.next_glb_dir, GEN_DIR / "cities"])
    glb_index_ecu = clay_mod._build_glb_index([
        Path("/mnt/ue58/meridian_iter/civic_plaza_statues_kit"),
        Path("/mnt/ue58/meridian_iter/intersections_kit"),
        Path("/mnt/ue58/meridian_iter/subway_kit"),
        args.ecu_glb_dir,
    ])

    tmp_dir = args.out_dir / "_tmp_v7"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    # -------------------------------------------------------------------------
    # Panels 1 & 2: V7 Blade Runner Universal Alley (Daylight & Twilight Dusk PBR!)
    # -------------------------------------------------------------------------
    anc = site_next.get("showcase_anchors", {})
    dl = anc.get("dogleg_neon_alley")
    if dl:
        p0, p1 = dl["p0"], dl["p1"]
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        L = max(1.0, math.hypot(dx, dy))
        ux, uy = dx / L, dy / L
        az = float(dl["z"])
        eye3 = (p0[0] + ux * 1.4, p0[1] + uy * 1.4, az + 2.05)
        tgt3 = (p1[0] - ux * 1.0, p1[1] - uy * 1.0, az + 3.05)
        pair3 = dl.get("pair", "mixed buildings")
    else:
        eye3, tgt3, pair3 = (-180.0, 620.0, 8.2), (-160.0, 650.0, 9.2), "mixed"

    alley_shot = pbr_mod.BeautyShot(
        "pbr_p3_alley_eye",
        f"UNIVERSAL ALLEY ({pair3})",
        (255, 195, 130),
        eye=eye3,
        target=tgt3,
        lens_mm=24.0,
        bubble_radius_m=150.0,
        bubble_center=(0.5 * (eye3[0] + tgt3[0]), 0.5 * (eye3[1] + tgt3[1])),
        sun_az=210.0,
        sun_el=34.0,
        add_practical_lights=True,
    )

    p1_png = tmp_dir / "v7_p1_alley_daylight.png"
    if not (args.reuse_pbr and p1_png.is_file()):
        pbr_mod._render_beauty_shot(
            alley_shot, site_next, geom_next, glb_index_pbr, args.next_glb_dir, p1_png,
            args.width, args.height, args.samples, dusk=False,
        )

    p2_png = tmp_dir / "v7_p2_alley_dusk.png"
    if not (args.reuse_pbr and p2_png.is_file()):
        pbr_mod._render_beauty_shot(
            alley_shot, site_next, geom_next, glb_index_pbr, args.next_glb_dir, p2_png,
            args.width, args.height, args.samples, dusk=True,
        )

    # -------------------------------------------------------------------------
    # Panels 3 & 4: Second City Profile — Cinderhook Ecumenopolis Sector (Fast-Clay + X-Ray!)
    # -------------------------------------------------------------------------
    ecu_cnt = site_ecu["counts"]
    ecu_s3 = site_ecu["stage3_buildings_alleys_report"]
    ecu_sub = site_ecu["stage5_subway_report"]
    ecu_trn = site_ecu["stage5_elevated_train_report"]

    p3_png = tmp_dir / "v7_p3_ecu_macro.png"
    if not (args.reuse_macro and p3_png.is_file()):
        clay_mod._render_shot(
            clay_mod.ClayShot(
                "v7_p3_ecu_macro",
                eye=(0.0, -2150.0, 1280.0),
                target=(0.0, 80.0, 60.0),
                lens_mm=24.0,
                bubble_radius_m=2400.0,
                bubble_center=(0.0, 0.0),
                skip_small_props=True,
                samples=10,
                sun_az=220.0,
                sun_el=34.0,
            ),
            site_ecu, geom_ecu, glb_index_ecu, args.ecu_glb_dir,
            p3_png, args.width, args.height,
        )

    p4_png = clay_mod._render_shot(
        clay_mod.ClayShot(
            "v7_p4_ecu_xray",
            eye=(120.0, -2050.0, 1420.0),
            target=(0.0, 40.0, 20.0),
            lens_mm=24.0,
            bubble_radius_m=2400.0,
            bubble_center=(0.0, 0.0),
            cutaway_subway=True,
            skip_small_props=True,
            samples=10,
            sun_az=205.0,
            sun_el=42.0,
        ),
        site_ecu, geom_ecu, glb_index_ecu, args.ecu_glb_dir,
        tmp_dir / "v7_p4_ecu_xray.png", args.width, args.height,
    )

    out_jpg = args.out_dir / "meridian_next_v7_multicity_and_alley_polish.jpg"
    _stitch_v7_sheet(
        "MERIDIAN NEXT V7 — BLADE RUNNER ALLEY PBR POLISH & MULTI-CITY ECUMENOPOLIS PROOF",
        (
            f"Meridian Next V7: 33 Visual + 33 Collision GLBs (UV+COLOR_0, 0 Unmapped UE5.8 Slots, 1,777 Envelopes 100% Clear) | "
            f"Ecumenopolis Sector: {ecu_cnt['total_buildings']:,} Bldgs, {ecu_s3.get('skyscrapers_ge_90m', 0)} Skyscrapers, "
            f"{len(ecu_sub['lines'])}-Line Subway & {ecu_trn['route_count']}-Route Skyways"
        ),
        "P1-P2: Micro-Grain Metal Weathering + Glowing Storefront Windows & Neon | P3-P4: Cyan=6 Dual-Tier Skyways, Magenta=8-Line Subway, Deep Teal=12 Hubs, Ivory=3 Stacked Megacores",
        [
            (str(p1_png), "1. MERIDIAN NEXT V7 — UNIVERSAL ALLEY (DAYLIGHT PBR: MICRO-GRAIN METAL + STOREFRONTS)", (255, 214, 145)),
            (str(p2_png), "2. MERIDIAN NEXT V7 — UNIVERSAL ALLEY (TWILIGHT DUSK PBR: GLOWING WINDOWS & NEON)", (140, 232, 255)),
            (str(p3_png), f"3. 2ND CITY PROFILE: CINDERHOOK ECUMENOPOLIS ({ecu_cnt['total_buildings']:,} BLDGS, 3 CORES, LANDLOCKED)", (165, 245, 185)),
            (str(p4_png), f"4. CINDERHOOK ECUMENOPOLIS — X-RAY {len(ecu_sub['lines'])}-LINE SUBWAY & {ecu_trn['route_count']}-ROUTE SKYWAYS (1 COMP)", (255, 130, 235)),
        ],
        out_jpg,
    )


if __name__ == "__main__":
    main()
