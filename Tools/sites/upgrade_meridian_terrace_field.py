#!/usr/bin/env python3
"""Upgrade Port Meridian's `terrace_field` from coarse 80 m (121x61) to 20 m (481x241).

Eliminates ALL planet-terrain pokes through Port Meridian's flat stepped civic terraces,
roads, sidewalks, plazas, stairs/ramps, buildings, and all 27 `SM_meridian_seam_chunk_*`
decks, while preserving a clean, deep Harbour Bay seabed (`-16..-24 m`) seaward of the
curved `SM_urb_harbor_promenade_quay_48m` seawall so Arden's real ocean fills the entire
harbour bay when placed at sea-level datum (`datum_z_m = 0.0`).

Usage:
    python3 Tools/sites/upgrade_meridian_terrace_field.py
"""

from __future__ import annotations

import json
import math
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
MERIDIAN_JSON = PROJECT / "Content" / "Places" / "meridian_v2.json"
SEAM_GEOM_JSON = PROJECT / "Content" / "Data" / "World" / "meridian_seam_geometry.json"

TARGET_RES_M = 20.0
SURFACE_CLEARANCE_M = 0.60  # Strictly below roads, plazas, stairs, seam decks & building bases
SEAM_CHUNK_CALIBRATION_M = -0.18  # Matches SpaceSite.cpp:4381 (-18 cm calibration)


def _bilinear_sample(
    arr: list[float], gw: int, gh: int, ox: float, oy: float, res: float, x: float, y: float
) -> float:
    u = max(0.0, min(float(gw - 1), (x - ox) / res))
    v = max(0.0, min(float(gh - 1), (y - oy) / res))
    ix = min(int(u), gw - 2)
    iy = min(int(v), gh - 2)
    fx = u - ix
    fy = v - iy
    r0 = iy * gw
    r1 = (iy + 1) * gw
    return (
        (arr[r0 + ix] * (1.0 - fx) + arr[r0 + ix + 1] * fx) * (1.0 - fy)
        + (arr[r1 + ix] * (1.0 - fx) + arr[r1 + ix + 1] * fx) * fy
    )


def _smoothstep(e0: float, e1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - e0) / max(1e-9, e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def upgrade_meridian_terrace_field() -> None:
    print(f"[terrace-20m] Loading {MERIDIAN_JSON} ...")
    with MERIDIAN_JSON.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    print(f"[terrace-20m] Loading {SEAM_GEOM_JSON} ...")
    with SEAM_GEOM_JSON.open("r", encoding="utf-8") as fh:
        seam_geom = json.load(fh)

    tf = data["terrace_field"]
    old_res = float(tf["grid_res_m"])
    old_gw = int(tf["grid_w"])
    old_gh = int(tf["grid_h"])
    ox = float(tf["origin_x_m"])
    oy = float(tf["origin_y_m"])
    old_hs = [float(v) for v in tf["heights_m"]]
    old_ws = [float(v) for v in tf.get("weights", [])]

    # Compute exact span from existing grid
    span_x = (old_gw - 1) * old_res
    span_y = (old_gh - 1) * old_res
    new_gw = int(round(span_x / TARGET_RES_M)) + 1
    new_gh = int(round(span_y / TARGET_RES_M)) + 1
    total = new_gw * new_gh
    print(
        f"[terrace-20m] Upsampling {old_gw}x{old_gh} @ {old_res:.0f}m -> "
        f"{new_gw}x{new_gh} @ {TARGET_RES_M:.0f}m ({total:,} cells)"
    )

    # Step 1: Bilinearly upsample existing heights & weights
    new_hs = [0.0] * total
    new_ws = [0] * total
    for iy in range(new_gh):
        wy = oy + iy * TARGET_RES_M
        row_off = iy * new_gw
        for ix in range(new_gw):
            wx = ox + ix * TARGET_RES_M
            new_hs[row_off + ix] = _bilinear_sample(old_hs, old_gw, old_gh, ox, oy, old_res, wx, wy)
            if old_ws:
                wv = _bilinear_sample(old_ws, old_gw, old_gh, ox, oy, old_res, wx, wy)
                new_ws[row_off + ix] = max(0, min(255, int(round(wv))))
            else:
                new_ws[row_off + ix] = 255

    # Step 2: Build piecewise-linear Harbor Promenade Quay curve y_quay(x) from actual quay instances
    blocks = data["blocks"]
    insts = data["instances"]
    quays = sorted(
        (float(r[2]), float(r[3]))
        for r in insts
        if "harbor_promenade_quay" in blocks[r[0]].lower()
    )

    def quay_y_at(x: float) -> float | None:
        if not quays or x < quays[0][0] - 40.0 or x > quays[-1][0] + 40.0:
            return None
        if x <= quays[0][0]:
            return quays[0][1]
        if x >= quays[-1][0]:
            return quays[-1][1]
        # Binary search
        lo, hi = 0, len(quays) - 1
        while lo + 1 < hi:
            mid = (lo + hi) // 2
            if quays[mid][0] <= x:
                lo = mid
            else:
                hi = mid
        x0, y0 = quays[lo]
        x1, y1 = quays[hi]
        # Skip huge bay gap between west cove (-3783) and west bluff (-1490) where quay does not bridge directly
        if x1 - x0 > 600.0:
            return None
        t = (x - x0) / max(1e-6, x1 - x0)
        return y0 + t * (y1 - y0)

    # Step 3: Compute strict urban surface ceiling per 20 m grid node from ALL ground-level
    # instances + ALL 158,369 meridian_seam_chunk deck faces!
    INF = 1.0e9
    urban_ceil = [INF] * total
    urban_touched = [False] * total

    def stamp_ceiling(cx: float, cy: float, z_surf: float, pad_r: float) -> None:
        # Clamp all grid nodes whose bilinear cell could influence [cx-pad_r, cx+pad_r] x [cy-pad_r, cy+pad_r]
        ix0 = max(0, int(math.floor((cx - pad_r - ox) / TARGET_RES_M)))
        ix1 = min(new_gw - 1, int(math.ceil((cx + pad_r - ox) / TARGET_RES_M)))
        iy0 = max(0, int(math.floor((cy - pad_r - oy) / TARGET_RES_M)))
        iy1 = min(new_gh - 1, int(math.ceil((cy + pad_r - oy) / TARGET_RES_M)))
        target = z_surf - SURFACE_CLEARANCE_M
        for iy in range(iy0, iy1 + 1):
            row_off = iy * new_gw
            for ix in range(ix0, ix1 + 1):
                idx = row_off + ix
                if target < urban_ceil[idx]:
                    urban_ceil[idx] = target
                urban_touched[idx] = True

    inst_clamped = 0
    for r in insts:
        b = blocks[r[0]].lower()
        if any(skip in b for skip in ("sub_", "tunnel", "seam_chunk", "conifer", "harbor_promenade_quay")):
            continue
        x, y, z = float(r[2]), float(r[3]), float(r[4])
        # Skip deeply subterranean pieces or elevated skybridges / high viaduct decks (> 8m above terrain)
        if z < 0.0:
            continue
        base_h = _bilinear_sample(old_hs, old_gw, old_gh, ox, oy, old_res, x, y)
        if z - base_h > 8.0:
            continue
        # Skip elevated highway viaducts/onramps/maglev decks whose piers sit on rising slopes
        if any(k in b for k in ("highway_viaduct", "highway_onramp", "maglev_viaduct", "skybridge", "catwalk")):
            continue
        # Footprint radius by category
        if any(k in b for k in ("apron", "pad_", "skyport", "starport")):
            pad_r = 20.0
        elif any(k in b for k in ("road", "street", "boulevard", "alley", "deckway", "boardwalk", "junction", "promenade", "intersection", "plaza", "courtyard", "terrace_pad")):
            pad_r = 10.0
        elif any(k in b for k in ("stair", "ramp", "escalator")):
            pad_r = 10.0
        elif any(k in b for k in ("mkst_", "mkf_", "mkhs_", "mkl_", "mkh_", "mk_", "mku_", "mkvm_")):
            pad_r = 4.0
        else:
            pad_r = 12.0
        stamp_ceiling(x, y, z, pad_r)
        inst_clamped += 1

    face_clamped = 0
    for ch in seam_geom.get("chunks", []):
        cx0, cy0, cz0 = [float(v) for v in ch["origin"]]
        verts = ch["verts"]
        for fa in ch["faces"]:
            v1, v2, v3 = verts[fa[1]], verts[fa[2]], verts[fa[3]]
            fx = (v1[0] + v2[0] + v3[0]) / 3.0 + cx0
            fy = (v1[1] + v2[1] + v3[1]) / 3.0 + cy0
            fz = min(v1[2], v2[2], v3[2]) + cz0 + SEAM_CHUNK_CALIBRATION_M
            if fz < 0.0:
                continue
            # Also include triangle span so large plaza polygons clamp every node beneath them
            tri_r = max(
                abs(v1[0] + cx0 - fx), abs(v2[0] + cx0 - fx), abs(v3[0] + cx0 - fx),
                abs(v1[1] + cy0 - fy), abs(v2[1] + cy0 - fy), abs(v3[1] + cy0 - fy),
                4.0,
            )
            stamp_ceiling(fx, fy, fz, min(tri_r, 32.0))
            face_clamped += 1

    print(f"[terrace-20m] Stamped {inst_clamped:,} ground instances + {face_clamped:,} seam-chunk deck faces")

    # Step 4: Apply strict ceiling clamp + full urban mask weight + clean Harbor Bay carve
    clamped_nodes = 0
    bay_carved_nodes = 0
    for iy in range(new_gh):
        wy = oy + iy * TARGET_RES_M
        row_off = iy * new_gw
        for ix in range(new_gw):
            idx = row_off + ix
            wx = ox + ix * TARGET_RES_M
            h = new_hs[idx]
            if urban_touched[idx]:
                if h > urban_ceil[idx]:
                    h = urban_ceil[idx]
                    clamped_nodes += 1
                # Ensure urban cells stay strictly above sea level (+1.5 m) so sea water never leaks inland
                if h < 1.5 and urban_ceil[idx] >= 1.5:
                    h = min(urban_ceil[idx], 1.5)
                new_ws[idx] = 255
            else:
                # Seaward of Harbor Promenade Quay -> carve deep clean seabed (-18..-24 m)
                # so Arden's real ocean (M_Sea at 0.0 m) laps cleanly right up against the quay seawall!
                qy = quay_y_at(wx)
                if qy is not None and wy < qy - 10.0:
                    dist_sea = (qy - 10.0) - wy
                    t_sea = _smoothstep(0.0, 90.0, dist_sea)
                    target_sea = -12.0 - 12.0 * t_sea  # -12 m right off quay seawall down to -24 m deep bay
                    if h > target_sea:
                        h = target_sea
                        bay_carved_nodes += 1
                    # Keep strong mask weight across the bay so ocean seabed stays cleanly carved
                    new_ws[idx] = max(new_ws[idx], int(round(255.0 * (1.0 - _smoothstep(800.0, 1200.0, dist_sea)))))
            new_hs[idx] = h

    # Step 5: Smooth 1-ring transition outside clamped urban cells (never raising any urban cell!)
    # Run 2 gentle passes ONLY on non-urban, non-bay cells to prevent sharp step cliffs at city perimeter.
    for _ in range(2):
        prev = new_hs[:]
        for iy in range(1, new_gh - 1):
            row_off = iy * new_gw
            for ix in range(1, new_gw - 1):
                idx = row_off + ix
                if urban_touched[idx] or prev[idx] <= -8.0:
                    continue
                avg = 0.25 * (
                    prev[idx - 1] + prev[idx + 1] + prev[idx - new_gw] + prev[idx + new_gw]
                )
                new_hs[idx] = 0.55 * prev[idx] + 0.45 * avg

    # Also update pad_plateaus to sit 0.35 m under pad deck with a tight 10 m blend skirt so
    # pad_plateaus NEVER lifts terrain back over adjacent lower-terrace streets or benches.
    for pp in tf.get("pad_plateaus", []):
        if "orig_z_m" not in pp:
            pp["orig_z_m"] = pp["z_m"]
        pp["z_m"] = round(float(pp["orig_z_m"]) - 0.35, 2)
        pp["blend_m"] = min(float(pp.get("blend_m", 42.0)), 10.0)

    # Write upgraded 20 m terrace_field back into meridian_v2.json
    tf["grid_res_m"] = TARGET_RES_M
    tf["grid_w"] = new_gw
    tf["grid_h"] = new_gh
    tf["heights_m"] = [round(v, 2) for v in new_hs]
    tf["weights"] = new_ws
    tf["stats"] = {
        **tf.get("stats", {}),
        "min_z_m": round(min(new_hs), 2),
        "max_z_m": round(max(new_hs), 2),
        "span_m": round(max(new_hs) - min(new_hs), 2),
        "upgraded_grid_res_m": TARGET_RES_M,
        "clamped_urban_nodes": clamped_nodes,
        "bay_carved_nodes": bay_carved_nodes,
    }

    print(
        f"[terrace-20m] Clamped {clamped_nodes:,} urban nodes, carved {bay_carved_nodes:,} harbour bay nodes. "
        f"Range=[{min(new_hs):.2f}, {max(new_hs):.2f}] m"
    )
    print(f"[terrace-20m] Writing updated {MERIDIAN_JSON} ...")
    with MERIDIAN_JSON.open("w", encoding="utf-8") as fh:
        json.dump(data, fh, separators=(",", ":"))
    print("[terrace-20m] Done! Running strict post-upgrade verification audit...")

    # --- Strict Verification Audit ---
    plateaus = tf.get("pad_plateaus", [])

    def eval_planet_z(x: float, y: float) -> float:
        h = _bilinear_sample(tf["heights_m"], new_gw, new_gh, ox, oy, TARGET_RES_M, x, y)
        max_w = 0.0
        sum_w = 0.0
        sum_wh = 0.0
        for p in plateaus:
            dx = x - p["x"]
            dy = y - p["y"]
            r_p = p["radius_m"] + 2.0
            bl = p["blend_m"]
            qx = abs(dx) - r_p
            qy = abs(dy) - r_p
            sd = math.hypot(max(qx, 0.0), max(qy, 0.0)) + min(max(qx, qy), 0.0)
            if sd < bl:
                w = 1.0 - _smoothstep(0.0, bl, sd)
                if w > max_w:
                    max_w = w
                pw = (w ** 4) + 1.0e-6 * w
                sum_w += pw
                sum_wh += pw * p["z_m"]
        if sum_w > 0.0 and max_w > 0.0:
            h = h * (1.0 - max_w) + (sum_wh / sum_w) * max_w
        return h

    cats = {"road": [0, 0], "plaza": [0, 0], "stair_ramp": [0, 0], "building": [0, 0], "prop": [0, 0]}
    for r in insts:
        b = blocks[r[0]].lower()
        if any(skip in b for skip in ("sub_", "tunnel", "seam_chunk", "conifer", "harbor_promenade_quay")):
            continue
        if any(k in b for k in ("highway_viaduct", "highway_onramp", "maglev_viaduct", "skybridge", "catwalk")):
            continue
        x, y, z = float(r[2]), float(r[3]), float(r[4])
        if z < 0.0:
            continue
        th = eval_planet_z(x, y)
        if z - th > 8.0:
            continue
        if any(k in b for k in ("road", "street", "boulevard", "alley", "deckway", "boardwalk", "track", "junction", "promenade", "intersection", "crosswalk")):
            cat = "road"
        elif any(k in b for k in ("plaza", "courtyard", "terrace_pad", "apron", "pad_")):
            cat = "plaza"
        elif any(k in b for k in ("stair", "ramp", "escalator")):
            cat = "stair_ramp"
        elif any(k in b for k in ("mkst_", "mkf_", "mkhs_", "mkl_", "mkh_", "mk_", "mku_", "mkvm_")):
            cat = "prop"
        else:
            cat = "building"
        cats[cat][0] += 1
        if th > z - 0.15:
            cats[cat][1] += 1

    print("[terrace-20m] Post-upgrade buried/poking ground instances (terrain > inst_z - 0.15m):")
    for cat, (tot, bad) in cats.items():
        print(f"  {cat:12s}: {bad:5d} / {tot:5d} ({100.0 * bad / max(1, tot):5.2f}%)")

    total_f = 0
    buried_f = 0
    max_poke = -999.0
    for ch in seam_geom.get("chunks", []):
        cx0, cy0, cz0 = [float(v) for v in ch["origin"]]
        verts = ch["verts"]
        for fa in ch["faces"]:
            v1, v2, v3 = verts[fa[1]], verts[fa[2]], verts[fa[3]]
            fx = (v1[0] + v2[0] + v3[0]) / 3.0 + cx0
            fy = (v1[1] + v2[1] + v3[1]) / 3.0 + cy0
            fz = (v1[2] + v2[2] + v3[2]) / 3.0 + cz0 + SEAM_CHUNK_CALIBRATION_M
            if fz < 0.0:
                continue
            th = eval_planet_z(fx, fy)
            total_f += 1
            poke = th - fz
            if poke > max_poke:
                max_poke = poke
            if th > fz - 0.10:
                buried_f += 1
    print(
        f"[terrace-20m] Post-upgrade seam chunk faces buried/poked: "
        f"{buried_f:,} / {total_f:,} ({100.0 * buried_f / max(1, total_f):.3f}%), max(terr-deck)={max_poke:+.2f}m"
    )
    h12 = eval_planet_z(-1246.0, 246.0)
    h10 = eval_planet_z(10.0, 345.0)
    hbay = eval_planet_z(0.0, 0.0)
    hbay_near = eval_planet_z(10.0, 210.0)
    print(
        f"[terrace-20m] Key spot checks: Shot#12(-1246,246)={h12:.2f}m (stair=15.44m, clr={15.44-h12:+.2f}m) | "
        f"CapitolPlaza(10,345)={h10:.2f}m (deck=3.33m, clr={3.33-h10:+.2f}m) | "
        f"HarborBay(0,0)={hbay:.2f}m | OffQuay(10,210)={hbay_near:.2f}m"
    )


if __name__ == "__main__":
    upgrade_meridian_terrace_field()
