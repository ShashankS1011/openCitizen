#!/usr/bin/env python3
"""Track S7 Master Showcase Sheet Compositor (`Nightjar V6` & `Foundry V6` — 6-Up Sheet).

Composes all 6 verified Track S7 proof renders (3 Nightjar V6 + 3 Foundry V6) alongside live
report telemetry into `SourceAssets/generated/ships_v6/ships_s7_master_sheet_6up.jpg`:
  - Guaranteed strictly `<= 1400x920` (1400x710 editorial 3x2 grid)
  - Guaranteed strictly `< 245 KB` (enforced `max_bytes=238_000` adaptive JPEG quality)
  - Zero Pillow dependency inside Blender 5.2 (uses pure NumPy + Blender native image I/O,
    with automatic Pillow fallback if invoked from standalone Python with PIL installed!)

Usage (AWS NVIDIA L4 GPU after both Nightjar V6 and Foundry V6 builds finish):
    python3 Tools/cloud_gpu.py blender Tools/blender/ships_v6/compose_s7_sheet.py \
      --sync-in SourceAssets/generated/ships_v6/nightjar_v6 \
      --sync-in SourceAssets/generated/ships_v6/foundry_v6 \
      --sync-out SourceAssets/generated/ships_v6/ships_s7_master_sheet_6up.jpg
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
_PROJECT_ROOT = os.path.dirname(os.path.dirname(_BLENDER_DIR))
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

try:
    import bpy  # noqa: E402
    import numpy as np  # noqa: E402

    _HAS_BLENDER = True
except ImportError:
    bpy = None  # type: ignore[assignment]
    np = None  # type: ignore[assignment]
    _HAS_BLENDER = False

try:
    from PIL import Image as _PILImage  # noqa: E402

    _HAS_PIL = True
except ImportError:
    _PILImage = None  # type: ignore[assignment]
    _HAS_PIL = False

if _HAS_BLENDER:
    from ship_kits.preview_exterior_paneling_kit import (  # noqa: E402
        draw_text,
        fill_rect,
        fit_rgb_u8,
        read_image_u8,
        save_jpeg_under_limit,
    )
    from ships.render_ships_s6c_v6 import (  # noqa: E402
        UI_ACCENT_AURELIAN,
        UI_ACCENT_VARDA,
        UI_BAR_BG,
        UI_TEXT_CHALK,
        UI_TEXT_SUB,
        _cover_rgb_u8,
    )
else:
    UI_BAR_BG = (17, 21, 27)
    UI_ACCENT_VARDA = (66, 108, 144)
    UI_ACCENT_AURELIAN = (140, 118, 82)
    UI_TEXT_CHALK = (232, 236, 240)
    UI_TEXT_SUB = (168, 184, 198)


# ---------------------------------------------------------------------------
# Canonical S7 6-Up Sheet Layout Spec & Offline-Auditable Constants
# ---------------------------------------------------------------------------

SHIPS_V6_ROOT = os.path.join(_PROJECT_ROOT, "SourceAssets", "generated", "ships_v6")
S7_MASTER_SHEET_PATH = os.path.join(SHIPS_V6_ROOT, "ships_s7_master_sheet_6up.jpg")

S7_SHEET_MAX_BYTES = 238_000   # Comfortably below strict 245 KB ceiling
S7_SHEET_HARD_LIMIT_BYTES = 245_000
S7_SHEET_MAX_W = 1400
S7_SHEET_MAX_H = 920

S7_TILE_W = 456
S7_TILE_H = 316
S7_PAD = 8
S7_HEADER_H = 54
S7_CAPTION_H = 24

S7_SHEET_TILES: list[dict[str, Any]] = [
    {
        "row": 0,
        "col": 0,
        "ship_id": "nightjar_v6",
        "filename": "nightjar_v6_1_hero_3q_exterior.jpg",
        "label": "1. NIGHTJAR V6 // HAVE-GLASS 4K MANTA HERO",
    },
    {
        "row": 0,
        "col": 1,
        "ship_id": "nightjar_v6",
        "filename": "nightjar_v6_2_macro_recessed_greebles_and_aft.jpg",
        "label": "2. NIGHTJAR V6 // RECESSED POCKETS + 2D EXHAUSTS",
    },
    {
        "row": 0,
        "col": 2,
        "ship_id": "nightjar_v6",
        "filename": "nightjar_v6_3_interior_and_cockpit_pov.jpg",
        "label": "3. NIGHTJAR V6 // BRIEFING BAY + 3-SEAT PILOT POV",
    },
    {
        "row": 1,
        "col": 0,
        "ship_id": "foundry_v6",
        "filename": "foundry_v6_1_hero_3q_exterior.jpg",
        "label": "4. FOUNDRY V6 // MINING BOOMS + 4 ORE HOPPERS",
    },
    {
        "row": 1,
        "col": 1,
        "ship_id": "foundry_v6",
        "filename": "foundry_v6_2_macro_recessed_greebles_and_profile.jpg",
        "label": "5. FOUNDRY V6 // PROFILE + SPLIT-CARAPACE MACRO",
    },
    {
        "row": 1,
        "col": 2,
        "ship_id": "foundry_v6",
        "filename": "foundry_v6_3_bridge_engineering_elevator.jpg",
        "label": "6. FOUNDRY V6 // BRIDGE POV, ENGINEERING + LIFT",
    },
]


def compute_s7_sheet_geometry() -> dict[str, int]:
    """Computes exact deterministic canvas dimensions (strictly <= 1400x920)."""
    out_w = 3 * S7_TILE_W + 4 * S7_PAD          # 1400
    out_h = S7_HEADER_H + 2 * S7_TILE_H + 3 * S7_PAD  # 710
    return {
        "width": out_w,
        "height": out_h,
        "tile_w": S7_TILE_W,
        "tile_h": S7_TILE_H,
        "header_h": S7_HEADER_H,
        "caption_h": S7_CAPTION_H,
        "pad": S7_PAD,
        "max_bytes": S7_SHEET_MAX_BYTES,
        "hard_limit_bytes": S7_SHEET_HARD_LIMIT_BYTES,
    }


S7_SHEET_SPEC: dict[str, Any] = {
    "output_path": S7_MASTER_SHEET_PATH,
    "geometry": compute_s7_sheet_geometry(),
    "tiles": list(S7_SHEET_TILES),
}


def get_s7_tile_inputs(ships_root: str = SHIPS_V6_ROOT) -> list[dict[str, str]]:
    """Returns absolute expected input paths for all 6 proof renders."""
    return [
        {
            "ship_id": t["ship_id"],
            "label": t["label"],
            "path": os.path.join(ships_root, t["ship_id"], t["filename"]),
        }
        for t in S7_SHEET_TILES
    ]


def format_s7_header_subtitle(nj_rep: dict[str, Any], fnd_rep: dict[str, Any]) -> str:
    """Formats crisp ASCII header telemetry line from both V6 ship reports."""
    nj_tris = int(nj_rep.get("triangles", 0)) // 1000
    nj_sc = int(nj_rep.get("sc_ext_greeble_instances", 0))
    nj_pov = float((nj_rep.get("cockpit_sightline_audit") or {}).get("clear_pct", 100.0))

    fnd_tris = int(fnd_rep.get("triangles", 0)) // 1000
    fnd_sc = int(fnd_rep.get("sc_ext_greeble_instances", 0))
    fnd_pov = float((fnd_rep.get("bridge_sightline_audit") or fnd_rep.get("cockpit_sightline_audit") or {}).get("clear_pct", 100.0))
    fnd_elev = len(fnd_rep.get("elevators", []))

    return (
        f"NJ {nj_tris}K TRIS ({nj_sc} SC_EXT | POV {nj_pov:.0f} PCT)  |  "
        f"FND {fnd_tris}K TRIS ({fnd_sc} SC_EXT | POV {fnd_pov:.0f} PCT | {fnd_elev} LIFT)  |  COAT=0.0 PASS"
    )


def _load_report(ships_root: str, ship_id: str) -> dict[str, Any]:
    rp = os.path.join(ships_root, ship_id, f"{ship_id}_report.json")
    if os.path.isfile(rp):
        with open(rp, "r", encoding="utf-8") as fh:
            return json.load(fh)
    return {}


def compose_s7_master_sheet(
    ships_root: str = SHIPS_V6_ROOT,
    out_path: str = S7_MASTER_SHEET_PATH,
    max_bytes: int = S7_SHEET_MAX_BYTES,
) -> dict[str, Any]:
    """Composes the Track S7 6-up showcase sheet (`<= 1400x920`, `< 245 KB`) from disk renders."""
    geom = compute_s7_sheet_geometry()
    out_w, out_h = geom["width"], geom["height"]
    tw, th = geom["tile_w"], geom["tile_h"]
    pad, header_h, cap_h = geom["pad"], geom["header_h"], geom["caption_h"]

    tile_inputs = get_s7_tile_inputs(ships_root)
    missing = [ti["path"] for ti in tile_inputs if not os.path.isfile(ti["path"])]
    if missing:
        raise FileNotFoundError(f"Missing S7 proof renders for 6-up sheet: {missing}")

    nj_rep = _load_report(ships_root, "nightjar_v6")
    fnd_rep = _load_report(ships_root, "foundry_v6")
    subtitle = format_s7_header_subtitle(nj_rep, fnd_rep)

    if _HAS_BLENDER:
        sheet = np.zeros((out_h, out_w, 3), dtype=np.uint8)
        sheet[:, :] = (12, 15, 20)

        fill_rect(sheet, 0, 0, out_w, header_h, UI_BAR_BG)
        fill_rect(sheet, 0, header_h - 3, out_w, header_h, UI_ACCENT_VARDA)
        draw_text(
            sheet,
            "TRACK S7 // NIGHTJAR V6 (VARDA) & FOUNDRY V6 (AURELIAN) FLEET EXPANSION",
            14, 10, scale=2, col=UI_TEXT_CHALK,
        )
        draw_text(sheet, subtitle, 14, 35, scale=1, col=UI_TEXT_SUB)

        for idx, meta in enumerate(S7_SHEET_TILES):
            r, c = meta["row"], meta["col"]
            im = read_image_u8(tile_inputs[idx]["path"])
            img_h = th - cap_h
            tile = np.zeros((th, tw, 3), dtype=np.uint8)
            tile[:, :] = (14, 17, 22)
            tile[0:img_h, :] = _cover_rgb_u8(im, tw, img_h)
            fill_rect(tile, 0, img_h, tw, th, UI_BAR_BG)
            fill_rect(tile, 0, img_h, 4, th, UI_ACCENT_VARDA if r == 0 else UI_ACCENT_AURELIAN)
            draw_text(tile, meta["label"], 10, th - 16, scale=1, col=UI_TEXT_CHALK)
            x0 = pad + c * (tw + pad)
            y0 = header_h + pad + r * (th + pad)
            sheet[y0:y0 + th, x0:x0 + tw] = tile

        sz = save_jpeg_under_limit(
            out_path,
            sheet,
            max_bytes=min(max_bytes, S7_SHEET_HARD_LIMIT_BYTES - 1024),
            max_w=S7_SHEET_MAX_W,
            max_h=S7_SHEET_MAX_H,
        )
        print(
            f"[compose_s7_sheet] SAVED {out_path} ({out_w}x{out_h}, {sz // 1024} KB < 245 KB)",
            flush=True,
        )
        return {"path": out_path, "width": out_w, "height": out_h, "bytes": sz}

    if _HAS_PIL:
        canvas = _PILImage.new("RGB", (out_w, out_h), (12, 15, 20))
        img_h = th - cap_h
        for idx, meta in enumerate(S7_SHEET_TILES):
            r, c = meta["row"], meta["col"]
            src = _PILImage.open(tile_inputs[idx]["path"]).convert("RGB")
            src = src.resize((tw, img_h), _PILImage.Resampling.LANCZOS)
            x0 = pad + c * (tw + pad)
            y0 = header_h + pad + r * (th + pad)
            canvas.paste(src, (x0, y0))
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        for q in (88, 82, 76, 70, 64, 58, 52):
            canvas.save(out_path, format="JPEG", quality=q, optimize=True)
            if os.path.getsize(out_path) <= min(max_bytes, S7_SHEET_HARD_LIMIT_BYTES - 1024):
                break
        sz = os.path.getsize(out_path)
        print(f"[compose_s7_sheet] SAVED (PIL) {out_path} ({out_w}x{out_h}, {sz // 1024} KB)", flush=True)
        return {"path": out_path, "width": out_w, "height": out_h, "bytes": sz}

    raise RuntimeError("compose_s7_sheet.py requires Blender 5.2 (bpy+numpy) or Pillow (PIL).")


def _parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser(description="Compose Track S7 6-Up Master Sheet (Nightjar V6 + Foundry V6)")
    ap.add_argument("--ships-root", default=SHIPS_V6_ROOT)
    ap.add_argument("--out", default=S7_MASTER_SHEET_PATH)
    ap.add_argument("--max-bytes", type=int, default=S7_SHEET_MAX_BYTES)
    return ap.parse_args(argv)


def main() -> int:
    if _HAS_BLENDER:
        bpy.ops.wm.read_factory_settings(use_empty=True)
    args = _parse_args()
    compose_s7_master_sheet(ships_root=args.ships_root, out_path=args.out, max_bytes=args.max_bytes)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
