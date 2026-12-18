"""Wave 1A-1 Meridian Interior Furniture Tier-3 AAA Nanite Builder (`arch_interior_furniture_meridian.py`).

Replaces 16 active Port Meridian / Residential / Office / Cafe / Restroom `arch_*` interior
furniture fallback cubes (representing 7,515+ placed indoor instances across Port Meridian &
Mos Karran) with genuine AAA Tier-3 Nanite Blender 5.2.1 meshes (`20,000–45,000 tris` each).

Owned 16 `arch_*` Part IDs (ZERO overlap with Wave 1A-2 Kharis / Retail / Kitchen / Industrial / Server):
  Office & Executive (5):
    1. `arch_exec_desk_walnut`         [2.05, 0.95, 0.78]  (SmartObject: 1 desk seat, desktop Z=0.78)
    2. `arch_cluttered_desk_gritty`    [1.35, 0.72, 0.85]  (SmartObject: 1 desk seat, desktop Z=0.75)
    3. `arch_bookshelf_tall`           [1.65, 0.42, 2.25]
    4. `arch_filing_cabinet`           [0.65, 0.55, 1.35]
    5. `arch_credenza_low`             [2.10, 0.52, 0.82]

  Residential, Bedroom & Storage (5):
    6. `arch_bed_double`               [1.95, 2.15, 1.05]  (SmartObject: 1 sleep slot, mattress top Z=0.56)
    7. `arch_bunk_metal_tenement`      [2.05, 0.98, 2.15]  (SmartObject: 1 sleep slot, lower mattress Z=0.56)
    8. `arch_nightstand_lamp`          [0.55, 0.50, 0.88]
    9. `arch_wardrobe_closet`          [1.45, 0.62, 2.20]
   10. `arch_locker_rusted`            [0.95, 0.55, 2.05]

  Cafe & Dining Ensembles (2):
   11. `arch_dining_table_set`         [1.85, 1.10, 0.76]  (SmartObject: 4 chairs, tabletop Z=0.76)
   12. `arch_cafe_bistro_table`        [1.10, 1.10, 0.76]  (SmartObject: 2 chairs, tabletop Z=0.76)

  Restroom & Bath Fixtures (4):
   13. `arch_bath_toilet_modern`       [0.65, 0.78, 0.90]
   14. `arch_bath_shower_glass`        [1.15, 1.15, 2.15]  (100% opaque ceramic/chrome louvers — ZERO glass!)
   15. `arch_restroom_vanity`          [1.50, 0.58, 1.95]  (100% opaque high-polish chrome mirror — ZERO glass!)
   16. `arch_restroom_stall`           [1.15, 1.35, 2.15]

Design Guarantees:
  - Pure-Python importable outside Blender (compatible with both live `MicroBuilder` in Blender 5.2.1
    and offline `MockMicroBuilder` unit tests via `tier3_detail_lib.Tier3Adapter`).
  - Exact ground contact (`z_min == 0.000 m`) and XY centering matching `PROP_CATALOG` and
    `Content/Animation/SmartObjects/prop_interaction_registry.json` within ±3%.
  - >= 4 distinct opaque PBR `MICRO_SLOTS` materials per prop; ZERO translucent glass slots (`mk_glass`).
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING, Any, Callable

try:
    from loc_kit import tier3_detail_lib as t3
except ImportError:
    import tier3_detail_lib as t3  # type: ignore[no-redef]

if TYPE_CHECKING:
    from loc_kit.micro_kit import MicroBuilder

Vector = t3.Vector

# ---------------------------------------------------------------------------
# Authoritative Footprints [W, D, H] (m) Matching interior_floorplan_grammar.py
# & Content/Animation/SmartObjects/prop_interaction_registry.json
# ---------------------------------------------------------------------------

ARCH_MERIDIAN_TARGET_BOUNDS_M: dict[str, tuple[float, float, float]] = {
    "arch_exec_desk_walnut":      (2.05, 0.95, 0.78),
    "arch_cluttered_desk_gritty": (1.35, 0.72, 0.85),
    "arch_bookshelf_tall":        (1.65, 0.42, 2.25),
    "arch_filing_cabinet":        (0.65, 0.55, 1.35),
    "arch_credenza_low":          (2.10, 0.52, 0.82),
    "arch_bed_double":            (1.95, 2.15, 1.05),
    "arch_bunk_metal_tenement":   (2.05, 0.98, 2.15),
    "arch_nightstand_lamp":       (0.55, 0.50, 0.88),
    "arch_wardrobe_closet":       (1.45, 0.62, 2.20),
    "arch_locker_rusted":         (0.95, 0.55, 2.05),
    "arch_dining_table_set":      (1.85, 1.10, 0.76),
    "arch_cafe_bistro_table":     (1.10, 1.10, 0.76),
    "arch_bath_toilet_modern":    (0.65, 0.78, 0.90),
    "arch_bath_shower_glass":     (1.15, 1.15, 2.15),
    "arch_restroom_vanity":       (1.50, 0.58, 1.95),
    "arch_restroom_stall":        (1.15, 1.35, 2.15),
}

# Canonical Semantic Material Palettes (100% Opaque `MICRO_SLOTS` — ZERO Glass!)
MERIDIAN_WARM_PALETTE: dict[str, str] = {
    **t3.MICRO_KIT_PALETTE,
    "wood": "mk_accent_paint",        # Rich warm walnut/amber architectural wood
    "wood_light": "mk_interior_wall", # Warm satin birch/plaster inlay
    "stone": "mk_concrete",           # Honed architectural travertine/stone top
    "porcelain": "mk_interior_wall",  # Satin architectural porcelain/ceramic
    "brass": "mk_hazard_yellow",      # Warm brushed champagne brass trim
    "fabric_warm": "mk_accent_red",   # Terracotta/burgundy woven textile
    "fabric_cool": "mk_accent_blue",  # Slate-cobalt woven upholstery
}

MERIDIAN_BATH_PALETTE: dict[str, str] = {
    **MERIDIAN_WARM_PALETTE,
    "porcelain": "mk_interior_wall",  # Bright satin porcelain ceramic
    "tile_dark": "mk_ceramic_tile",   # Matte architectural charcoal stone tile
    "mirror": "mk_chrome",            # 100% opaque high-polish mirror chrome (ZERO glass!)
}

MERIDIAN_GRITTY_PALETTE: dict[str, str] = {
    **MERIDIAN_WARM_PALETTE,
    "hull": "mk_steel_frame",
    "wood": "mk_gunmetal",
    "rust": "mk_accent_paint",
}


# ---------------------------------------------------------------------------
# Reusable Architectural Furniture Sub-Helpers (Built atop Tier3Adapter)
# ---------------------------------------------------------------------------

def _adapter(b: Any, palette: dict[str, str] | None = None) -> t3.Tier3Adapter:
    return t3.ensure_adapter(b, palette=palette or MERIDIAN_WARM_PALETTE)


def _add_leveling_feet(
    a: t3.Tier3Adapter,
    xs: tuple[float, ...],
    ys: tuple[float, ...],
    foot_h: float = 0.018,
    radius: float = 0.022,
    pad_mat: str = "rubber",
    collar_mat: str = "chrome",
) -> None:
    """Grounded leveling glide pads resting at exact Z=0.000 m."""
    pad_t = foot_h * 0.52
    col_t = foot_h - pad_t
    for x in xs:
        for y in ys:
            a.cylinder((x, y, pad_t * 0.5), radius, pad_t, mat=pad_mat, segs=14, bucket="smooth")
            a.cylinder((x, y, pad_t + col_t * 0.5), radius * 0.72, col_t, mat=collar_mat, segs=12, bucket="smooth")


def _add_fluted_slat_panel(
    a: t3.Tier3Adapter,
    center: tuple[float, float, float],
    width: float,
    height: float,
    depth: float,
    slats: int,
    *,
    facing: str = "-Y",
    slat_mat: str = "wood",
    back_mat: str = "dark",
    vertical: bool = True,
) -> None:
    """Architectural 3D fluted/reeded shadow-reveal panel (supports facing '-Y', '+Y', '-X', '+X')."""
    yaw_map = {
        "-Y": 0.0,
        "+Y": math.pi,
        "+X": math.pi * 0.5,
        "-X": -math.pi * 0.5,
    }
    yaw = yaw_map.get(facing, 0.0)
    a.push_tr(center, (0.0, 0.0, yaw))
    slats = max(3, int(slats))
    # Dark acoustic backing board (in local frame, outward face is -Y)
    a.box((0.0, +depth * 0.25, 0.0), (width, depth * 0.50, height), mat=back_mat, bucket="fine")
    if vertical:
        pitch = width / slats
        sw = pitch * 0.66
        for i in range(slats):
            sx = -width * 0.5 + (i + 0.5) * pitch
            a.chamfer_box(
                (sx, -depth * 0.18, 0.0),
                (sw, depth * 0.64, height - 0.006),
                cut=min(0.004, sw * 0.22),
                mat=slat_mat,
                bucket="fine",
                axis="Z",
            )
    else:
        pitch = height / slats
        sh = pitch * 0.64
        for i in range(slats):
            sz = -height * 0.5 + (i + 0.5) * pitch
            a.chamfer_box(
                (0.0, -depth * 0.18, sz),
                (width - 0.006, depth * 0.64, sh),
                cut=min(0.004, sh * 0.22),
                mat=slat_mat,
                bucket="fine",
                axis="X",
            )
    a.pop_xform()


def _add_book_row(
    a: t3.Tier3Adapter,
    x_start: float,
    x_end: float,
    y_center: float,
    z_shelf_top: float,
    *,
    max_h: float = 0.28,
    depth: float = 0.22,
    seed: int = 0,
    with_bookends: bool = True,
) -> None:
    """Varied hardcover book cluster with page blocks, cover boards, spine bands & brass bookends."""
    span = x_end - x_start
    if span < 0.10:
        return
    mats = ("fabric_warm", "fabric_cool", "wood", "ceramic", "hull", "gunmetal", "brass")
    if with_bookends:
        for sx, ex in ((-1.0, x_start + 0.008), (1.0, x_end - 0.008)):
            a.box((ex, y_center, z_shelf_top + 0.075), (0.012, depth * 0.68, 0.15), mat="brass", bucket="fine")
            a.box((ex - sx * 0.036, y_center, z_shelf_top + 0.004), (0.064, depth * 0.68, 0.008), mat="brass", bucket="fine")
        cur_x = x_start + 0.022
        limit_x = x_end - 0.022
    else:
        cur_x = x_start
        limit_x = x_end

    idx = 0
    while cur_x + 0.032 <= limit_x:
        h_frac = 0.72 + ((seed * 7 + idx * 13) % 5) * 0.065
        bh = min(max_h, max_h * h_frac)
        bw = 0.024 + ((seed * 3 + idx * 5) % 4) * 0.007
        bd = depth * (0.82 + ((seed + idx) % 3) * 0.07)
        if cur_x + bw > limit_x:
            break
        bx = cur_x + bw * 0.5
        bm = mats[(seed + idx * 2) % len(mats)]
        # Hardcover spine & boards + recessed cream page block
        a.chamfer_box((bx, y_center, z_shelf_top + bh * 0.5), (bw, bd, bh), cut=0.003, mat=bm, bucket="fine")
        a.box((bx, y_center + bd * 0.08, z_shelf_top + bh * 0.5), (bw * 0.74, bd * 0.82, bh * 0.94), mat="porcelain", bucket="fine")
        # Embossed spine foil bands (-Y facing)
        for rz in (0.24, 0.76):
            a.box((bx, y_center - bd * 0.505, z_shelf_top + bh * rz), (bw * 0.86, 0.004, 0.010), mat="brass", bucket="fine")
        cur_x += bw + 0.004
        idx += 1


def _add_turned_ceramic_vessel(
    a: t3.Tier3Adapter,
    pos: tuple[float, float, float],
    radius: float = 0.075,
    height: float = 0.22,
    mat: str = "porcelain",
    rim_mat: str = "brass",
    segs: int = 20,
) -> None:
    """Lathe-turned sculptural ceramic vase/vessel with brass lip collar."""
    prof = [
        (radius * 0.56, 0.000),
        (radius * 0.62, height * 0.08),
        (radius * 0.96, height * 0.34),
        (radius * 1.00, height * 0.54),
        (radius * 0.76, height * 0.76),
        (radius * 0.44, height * 0.88),
        (radius * 0.52, height * 0.98),
        (radius * 0.40, height * 1.00),
    ]
    a.lathe(prof, center=pos, segs=segs, mat=mat, bucket="smooth", closed=False)
    a.ring(
        (pos[0], pos[1], pos[2] + height * 0.985),
        radius * 0.54,
        radius * 0.40,
        height * 0.04,
        mat=rim_mat,
        segs=segs,
        bucket="fine",
    )


def _add_sculpted_table_lamp(
    a: t3.Tier3Adapter,
    base_pos: tuple[float, float, float],
    total_h: float = 0.315,
    base_r: float = 0.088,
    shade_r: float = 0.145,
    *,
    base_mat: str = "brass",
    column_mat: str = "ceramic",
    shade_mat: str = "emi_warm",
    trim_mat: str = "gunmetal",
) -> None:
    """Sculpted Meridian table lamp with lathe-turned base, fluted ceramic column, ribbed shade & pull chains."""
    bx, by, bz = base_pos
    stem_h = total_h * 0.52
    shade_h = total_h * 0.43
    finial_h = total_h * 0.05

    # Weighted turned brass foot & ceramic column
    base_prof = [
        (base_r, 0.000),
        (base_r * 0.96, total_h * 0.05),
        (base_r * 0.72, total_h * 0.10),
        (base_r * 0.42, total_h * 0.14),
    ]
    a.lathe(base_prof, center=(bx, by, bz), segs=22, mat=base_mat, bucket="smooth", closed=False)
    col_prof = [
        (base_r * 0.44, total_h * 0.14),
        (base_r * 0.62, total_h * 0.28),
        (base_r * 0.58, total_h * 0.42),
        (base_r * 0.30, stem_h),
    ]
    a.lathe(col_prof, center=(bx, by, bz), segs=22, mat=column_mat, bucket="smooth", closed=False)
    # Brass socket neck & twin pull chains
    a.cylinder((bx, by, bz + stem_h + 0.022), base_r * 0.26, 0.048, mat=base_mat, segs=16, bucket="smooth")
    for sx in (-1.0, 1.0):
        a.tube(
            (bx + sx * base_r * 0.24, by - base_r * 0.18, bz + stem_h + 0.024),
            (bx + sx * base_r * 0.32, by - base_r * 0.26, bz + stem_h - 0.045),
            0.003,
            mat=base_mat,
            segs=8,
        )
        a.sphere((bx + sx * base_r * 0.32, by - base_r * 0.26, bz + stem_h - 0.052), 0.008, mat=base_mat, u_segs=10, v_segs=6)
    # Ribbed tapered architectural drum shade + top/bottom brass trim rings + internal diffuser bulb
    z_sh0 = bz + stem_h
    z_sh1 = z_sh0 + shade_h
    a.cylinder((bx, by, z_sh0 + shade_h * 0.42), shade_r * 0.34, shade_h * 0.56, mat=shade_mat, segs=16, bucket="raw")
    shade_prof = [
        (shade_r, z_sh0),
        (shade_r * 0.94, z_sh0 + shade_h * 0.50),
        (shade_r * 0.84, z_sh1),
    ]
    a.lathe(shade_prof, center=(bx, by, 0.0), segs=28, mat=shade_mat, bucket="smooth", closed=False)
    a.ring((bx, by, z_sh0 + 0.005), shade_r * 1.02, shade_r * 0.92, 0.010, mat=trim_mat, segs=24, bucket="fine")
    a.ring((bx, by, z_sh1 - 0.005), shade_r * 0.86, shade_r * 0.76, 0.010, mat=trim_mat, segs=24, bucket="fine")
    # 4 internal wire spider spokes + top turned brass finial cap
    for i in range(4):
        ang = i * math.pi * 0.5
        a.tube(
            (bx, by, z_sh1 - 0.010),
            (bx + math.cos(ang) * shade_r * 0.80, by + math.sin(ang) * shade_r * 0.80, z_sh1 - 0.010),
            0.004,
            mat=base_mat,
            segs=8,
        )
    # 12 vertical sculpted porcelain flutes on lamp body + 16 fine shade pleats
    for i in range(12):
        ang = 2.0 * math.pi * i / 12.0
        fx = bx + math.cos(ang) * (base_r * 0.60)
        fy = by + math.sin(ang) * (base_r * 0.60)
        a.cylinder((fx, fy, bz + total_h * 0.34), 0.005, total_h * 0.28, mat=base_mat, segs=8, bucket="smooth")
    for i in range(16):
        ang = 2.0 * math.pi * i / 16.0
        ca, sa = math.cos(ang), math.sin(ang)
        a.tube(
            (bx + ca * shade_r * 0.99, by + sa * shade_r * 0.99, z_sh0 + 0.006),
            (bx + ca * shade_r * 0.85, by + sa * shade_r * 0.85, z_sh1 - 0.006),
            0.0035,
            mat=trim_mat,
            segs=6,
        )
    a.cylinder((bx, by, z_sh1 + finial_h * 0.42), 0.014, finial_h * 0.84, mat=base_mat, segs=12, bucket="smooth", r_top=0.005)


def _add_sculpted_chair(
    a: t3.Tier3Adapter,
    center_xy: tuple[float, float],
    yaw_z: float,
    *,
    seat_w: float = 0.42,
    seat_d: float = 0.38,
    seat_top_z: float = 0.455,
    back_top_z: float = 0.752,
    frame_mat: str = "gunmetal",
    cushion_mat: str = "fabric_warm",
    back_mat: str = "wood",
    brass_mat: str = "brass",
) -> None:
    """Ergonomic tucked Meridian dining/bistro chair (Z=0.000 grounded, facing local +Y, backrest at -Y)."""
    a.push_tr((center_xy[0], center_xy[1], 0.0), (0.0, 0.0, yaw_z))
    hw, hd = seat_w * 0.44, seat_d * 0.44
    seat_t = 0.058
    z_pan = seat_top_z - seat_t - 0.016
    # 4 tapered tubular steel legs resting at Z=0.000 with rubber glides & brass ferrules
    leg_pts = [
        ((-hw * 1.04, -hd * 1.06, 0.008), (-hw * 0.90, -hd * 0.86, z_pan)),
        ((+hw * 1.04, -hd * 1.06, 0.008), (+hw * 0.90, -hd * 0.86, z_pan)),
        ((-hw * 1.02, +hd * 1.00, 0.008), (-hw * 0.90, +hd * 0.86, z_pan)),
        ((+hw * 1.02, +hd * 1.00, 0.008), (+hw * 0.90, +hd * 0.86, z_pan)),
    ]
    for p0, p1 in leg_pts:
        a.cylinder((p0[0], p0[1], 0.006), 0.016, 0.012, mat="rubber", segs=12, bucket="smooth")
        a.cylinder((p0[0], p0[1], 0.026), 0.015, 0.028, mat=brass_mat, segs=12, bucket="smooth")
        a.tube(p0, p1, 0.013, mat=frame_mat, segs=12, r1=0.015)
    # H-pattern cross-stretchers + under-seat perimeter saddle frame
    z_str = seat_top_z * 0.36
    a.tube((-hw * 0.98, -hd * 0.96, z_str), (-hw * 0.96, +hd * 0.94, z_str), 0.009, mat=frame_mat, segs=10)
    a.tube((+hw * 0.98, -hd * 0.96, z_str), (+hw * 0.96, +hd * 0.94, z_str), 0.009, mat=frame_mat, segs=10)
    a.tube((-hw * 0.97, 0.0, z_str), (+hw * 0.97, 0.0, z_str), 0.009, mat=brass_mat, segs=10)
    a.chamfer_box((0.0, 0.0, z_pan), (seat_w * 0.92, seat_d * 0.90, 0.024), cut=0.008, mat=frame_mat, bucket="mech")
    # Tufted ergonomic upholstered seat cushion (top at seat_top_z)
    t3.add_tufted_bolster_cushion(
        a,
        center=(0.0, 0.01, seat_top_z - seat_t * 0.5),
        width=seat_w,
        depth=seat_d,
        thick=seat_t,
        bolster_h=0.014,
        tufts_x=2,
        tufts_y=1,
        cushion_mat=cushion_mat,
        welt_mat="dark",
        button_mat=brass_mat,
    )
    # Twin curved tubular backrest stiles rising from rear legs (-Y) to back_top_z
    back_y_bot = -hd * 0.88
    back_y_top = -seat_d * 0.50
    for sx in (-1.0, 1.0):
        stile_pts = [
            Vector((sx * hw * 0.90, back_y_bot, z_pan)),
            Vector((sx * hw * 0.94, back_y_bot - 0.020, (z_pan + back_top_z) * 0.5)),
            Vector((sx * hw * 0.96, back_y_top, back_top_z - 0.018)),
        ]
        a.sweep(stile_pts, radius=0.013, ring_segs=10, mat=frame_mat)
        a.sphere((sx * hw * 0.96, back_y_top, back_top_z - 0.014), 0.014, mat=brass_mat, u_segs=10, v_segs=6)
    # Curved wrap-around bullnose timber lumbar backrest + vertical spindles
    back_h = max(0.11, (back_top_z - seat_top_z) * 0.44)
    z_bk_mid = back_top_z - back_h * 0.5 - 0.006
    n_arc = 7
    for i in range(n_arc):
        t0 = i / n_arc
        t1 = (i + 1) / n_arc
        tm = 0.5 * (t0 + t1)
        ang = (tm - 0.5) * 1.10
        ax = math.sin(ang) * (seat_w * 0.50)
        ay = back_y_top + (1.0 - math.cos(ang)) * 0.065
        seg_w = (seat_w * 1.04) / n_arc + 0.008
        a.chamfer_box(
            (ax, ay, z_bk_mid),
            (seg_w, 0.024, back_h),
            cut=0.005,
            mat=back_mat,
            bucket="fine",
            rot=(0.0, 0.0, -ang * 0.85),
        )
    # 5 vertical brass-tipped backrest spindles
    for si in range(5):
        u = (si / 4.0 - 0.5) * 1.56
        sx = u * hw * 0.92
        a.tube((sx, back_y_bot - 0.006, z_pan + 0.010), (sx, back_y_top + 0.014, z_bk_mid - back_h * 0.42), 0.006, mat=frame_mat, segs=8)
    a.pop_xform()


def _add_sculpted_toilet_assembly(
    a: t3.Tier3Adapter,
    center_xy: tuple[float, float] = (0.0, 0.0),
    *,
    with_tank: bool = True,
    tank_top_z: float = 0.88,
    porcelain_mat: str = "porcelain",
    chrome_mat: str = "chrome",
    accent_mat: str = "gunmetal",
) -> None:
    """Sculpted one-piece modern porcelain toilet assembly (Z=0.000 grounded, rear at +Y, front bowl at -Y)."""
    a.push_tr((center_xy[0], center_xy[1], 0.0))
    # 1. Skirted porcelain pedestal base & flared bowl body (Z=0.000..0.415)
    ped_prof = [
        (0.165, 0.000),
        (0.168, 0.035),
        (0.152, 0.120),
        (0.164, 0.240),
        (0.192, 0.350),
        (0.205, 0.410),
    ]
    a.lathe(ped_prof, center=(0.0, -0.05, 0.0), segs=26, mat=porcelain_mat, bucket="smooth", closed=False)
    # Elongated front bowl extension & recessed inner basin well
    a.sphere((0.0, -0.14, 0.295), (0.185, 0.225, 0.125), mat=porcelain_mat, u_segs=22, v_segs=14)
    a.chamfer_box((0.0, +0.04, 0.205), (0.32, 0.36, 0.410), cut=0.055, mat=porcelain_mat, bucket="plate")
    # Dark sanitary interior water-seal trap recess + porcelain rim ring
    a.cylinder((0.0, -0.11, 0.398), 0.135, 0.026, mat="tile_dark", segs=22, bucket="smooth")
    a.ring((0.0, -0.11, 0.414), 0.196, 0.132, 0.024, mat=porcelain_mat, segs=24, bucket="smooth")
    # 2. Contoured ergonomic toilet seat ring + soft-close sculpted lid + dual chrome hinges
    seat_pts: list[Vector] = []
    for i in range(25):
        ang = 2.0 * math.pi * i / 24.0
        seat_pts.append(Vector((math.cos(ang) * 0.172, -0.115 + math.sin(ang) * 0.210, 0.435)))
    a.sweep(seat_pts, radius=0.022, ring_segs=10, mat=porcelain_mat, cap_ends=False)
    a.cylinder((0.0, -0.115, 0.456), 0.188, 0.020, mat=porcelain_mat, segs=24, bucket="smooth", r_top=0.176)
    for sx in (-0.095, 0.095):
        t3.add_hinge_knuckle_pin(
            a,
            center=(sx, +0.095, 0.448),
            length=0.055,
            leaf_w=0.024,
            leaf_t=0.006,
            knuckle_r=0.011,
            knuckles=3,
            rot=(0.0, math.pi * 0.5, 0.0),
            mat=chrome_mat,
            pin_mat=accent_mat,
        )
    # 3. Either modern ceramic cistern tank OR commercial chrome flushometer valve
    if with_tank:
        tank_h = tank_top_z - 0.38
        a.chamfer_box((0.0, +0.23, 0.38 + tank_h * 0.5), (0.42, 0.21, tank_h), cut=0.026, mat=porcelain_mat, bucket="plate")
        a.chamfer_box((0.0, +0.23, tank_top_z - 0.016), (0.44, 0.228, 0.032), cut=0.016, mat=porcelain_mat, bucket="plate")
        # Dual-flush recessed chrome oval button bezel on top lid
        a.cylinder((0.0, +0.22, tank_top_z + 0.004), 0.036, 0.010, mat=chrome_mat, segs=20, bucket="smooth")
        a.box((-0.012, +0.22, tank_top_z + 0.011), (0.018, 0.034, 0.008), mat=accent_mat, bucket="fine")
        a.box((+0.013, +0.22, tank_top_z + 0.011), (0.016, 0.034, 0.008), mat=chrome_mat, bucket="fine")
        # Braided chrome rear water supply hose + wall shutoff valve
        t3.add_braided_hose_loom(
            a,
            p0=(-0.18, +0.22, 0.39),
            p1=(-0.22, +0.34, 0.26),
            p2=(-0.24, +0.34, 0.16),
            p3=(-0.20, +0.35, 0.12),
            radius=0.010,
            strands=1,
            hose_mat=chrome_mat,
            clamp_mat=accent_mat,
        )
        t3.add_rotary_handwheel_valve(
            a,
            center=(-0.20, +0.35, 0.12),
            radius=0.032,
            stem_h=0.038,
            spokes=4,
            rot=(math.pi * 0.5, 0.0, 0.0),
            wheel_mat=chrome_mat,
            body_mat=accent_mat,
        )
    else:
        # Commercial chrome flushometer manifold rising from rear spud
        t3.add_flanged_pipe_elbow_manifold(
            a,
            center=(0.0, +0.23, 0.42),
            pipe_r=0.022,
            bend_r=0.09,
            rot=(0.0, 0.0, math.pi),
            pipe_mat=chrome_mat,
            flange_mat=accent_mat,
        )
        a.cylinder((0.0, +0.23, 0.72), 0.044, 0.12, mat=chrome_mat, segs=18, bucket="smooth")
        a.cylinder((-0.075, +0.23, 0.72), 0.012, 0.11, mat=chrome_mat, segs=12, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        a.sphere((-0.132, +0.23, 0.72), 0.016, mat=chrome_mat, u_segs=10, v_segs=6)
    a.pop_xform()


# ===========================================================================
# GROUP 1: OFFICE & EXECUTIVE FURNITURE (5)
# ===========================================================================

def build_arch_exec_desk_walnut(b: Any) -> None:
    """1. Executive Walnut Desk [2.05, 0.95, 0.78] — SmartObject desktop Z=0.780 m, clear knee-well (-Y)."""
    a = _adapter(b, MERIDIAN_WARM_PALETTE)
    W, D, H = 2.05, 0.95, 0.78

    # 1. Twin recessed plinth pedestals with brass reveal trim & grounded glides (Z=0.000..0.722)
    ped_w, ped_d, ped_h = 0.46, 0.82, 0.722
    for sx in (-1.0, 1.0):
        px = sx * 0.745
        _add_leveling_feet(a, (px - 0.18, px + 0.18), (-0.34, +0.34), foot_h=0.018, radius=0.020)
        # Recessed dark plinth + continuous brushed brass shadow reveal collar
        a.chamfer_box((px, 0.0, 0.048), (ped_w - 0.04, ped_d - 0.04, 0.060), cut=0.008, mat="dark", bucket="mech")
        a.chamfer_box((px, 0.0, 0.084), (ped_w - 0.02, ped_d - 0.02, 0.016), cut=0.004, mat="brass", bucket="fine")
        # Walnut pedestal carcass
        a.chamfer_box((px, 0.0, 0.405), (ped_w, ped_d, ped_h - 0.090), cut=0.012, mat="wood", bucket="plate")
        # Outer side fluted architectural wood paneling (faces outward along -X or +X!)
        _add_fluted_slat_panel(
            a,
            (px + sx * (ped_w * 0.5 + 0.008), 0.0, 0.405),
            ped_d - 0.08,
            ped_h - 0.16,
            0.018,
            slats=12,
            facing="-X" if sx < 0 else "+X",
            slat_mat="wood",
            back_mat="dark",
            vertical=True,
        )
        # Drawer banks facing user (-Y): 3 utility drawers on left, 2 deep file drawers on right
        if sx < 0:
            for di, dz in enumerate((0.20, 0.39, 0.58)):
                t3.add_recessed_drawer_pull_front(
                    a,
                    center=(px, -ped_d * 0.5 - 0.010, dz),
                    width=ped_w - 0.045,
                    height=0.172,
                    thick=0.026,
                    front_mat="wood",
                    recess_mat="dark",
                    pull_mat="brass",
                    trim_mat="gunmetal",
                )
        else:
            for di, dz in enumerate((0.25, 0.53)):
                t3.add_recessed_drawer_pull_front(
                    a,
                    center=(px, -ped_d * 0.5 - 0.010, dz),
                    width=ped_w - 0.045,
                    height=0.260,
                    thick=0.026,
                    front_mat="wood",
                    recess_mat="dark",
                    pull_mat="brass",
                    trim_mat="gunmetal",
                )

    # 2. Architectural fluted visitor modesty panel on +Y side (keeps -Y knee-well 100% open!)
    a.chamfer_box((0.0, +0.34, 0.40), (1.06, 0.06, 0.62), cut=0.008, mat="wood", bucket="plate")
    _add_fluted_slat_panel(
        a,
        (0.0, +0.376, 0.40),
        1.02,
        0.56,
        0.024,
        slats=18,
        facing="+Y",
        slat_mat="wood",
        back_mat="dark",
        vertical=True,
    )
    a.box((0.0, +0.392, 0.68), (1.04, 0.010, 0.018), mat="brass", bucket="fine")
    a.box((0.0, +0.392, 0.12), (1.04, 0.010, 0.018), mat="brass", bucket="fine")
    # Under-desk structural steel apron beam & knee-well cable management tray + junction box
    a.chamfer_box((0.0, +0.18, 0.695), (1.04, 0.14, 0.042), cut=0.006, mat="gunmetal", bucket="mech")
    t3.add_cable_gland_junction_box(
        a,
        center=(-0.34, +0.26, 0.58),
        width=0.22,
        height=0.14,
        depth=0.08,
        glands_bottom=2,
        glands_side=1,
        rot=(0.0, 0.0, math.pi),
    )
    t3.add_braided_hose_loom(
        a,
        p0=(-0.34, +0.26, 0.50),
        p1=(-0.44, +0.26, 0.34),
        p2=(-0.48, +0.22, 0.18),
        p3=(-0.50, +0.18, 0.09),
        radius=0.011,
        strands=2,
        hose_mat="rubber",
        clamp_mat="brass",
    )

    # 3. Bullnose-beveled walnut executive desktop (EXACT top Z = 0.780 m, footprint 2.05 x 0.95)
    # Shadow-gap floating brass apron collar
    a.chamfer_box((0.0, 0.0, 0.728), (W - 0.08, D - 0.08, 0.014), cut=0.014, mat="brass", bucket="fine")
    # Primary beveled slab (z=0.734..0.778)
    a.chamfer_box((0.0, 0.0, 0.756), (W, D, 0.044), cut=0.024, mat="wood", bucket="plate")
    # Perimeter brass inlay groove rails
    a.box((0.0, -D * 0.44, 0.7785), (W - 0.14, 0.012, 0.003), mat="brass", bucket="fine")
    a.box((0.0, +D * 0.44, 0.7785), (W - 0.14, 0.012, 0.003), mat="brass", bucket="fine")
    # Inlaid stitched leather executive desk blotter pad (flush at Z=0.780)
    a.chamfer_box((0.0, -0.14, 0.776), (0.86, 0.48, 0.008), cut=0.014, mat="fabric", bucket="fine")
    # Twin machined brass cable grommets + flush recessed desktop smart-console strip
    for sx in (-0.66, +0.66):
        a.ring((sx, +0.28, 0.777), 0.042, 0.026, 0.008, mat="brass", segs=20, bucket="fine")
        a.cylinder((sx, +0.28, 0.775), 0.025, 0.006, mat="dark", segs=16, bucket="fine")
    # Flush angled diegetic executive status screen embedded into rear-center desktop bezel (strictly Z <= 0.780)
    t3.add_recessed_mfd_bezel_screen(
        a,
        center=(0.0, +0.24, 0.752),
        width=0.50,
        height=0.20,
        depth=0.020,
        hood_depth=0.010,
        tile="nav_starchart",
        rot=(-math.pi * 0.5, 0.0, 0.0),
        bezel_mat="gunmetal",
        recess_mat="dark",
    )
    # Precision desk pen-tray + brass nameplate bar flush on desktop (Z <= 0.780)
    a.chamfer_box((+0.68, -0.16, 0.774), (0.24, 0.08, 0.012), cut=0.006, mat="gunmetal", bucket="fine")
    a.cylinder((+0.68, -0.16, 0.777), 0.005, 0.18, mat="brass", segs=10, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    a.chamfer_box((-0.68, +0.02, 0.774), (0.26, 0.18, 0.012), cut=0.006, mat="ceramic", bucket="fine")
    # Under-top fastening gussets + structural hex bolt plates
    for sx in (-0.48, +0.48):
        t3.add_recessed_hex_bolt_plate(
            a,
            center=(sx, +0.31, 0.60),
            width=0.14,
            height=0.12,
            thick=0.014,
            cols=2,
            rows=2,
            bolt_r=0.007,
            rot=(math.pi * 0.5, 0.0, 0.0),
            plate_mat="gunmetal",
            bolt_mat="brass",
        )


def build_arch_cluttered_desk_gritty(b: Any) -> None:
    """2. Gritty Tenement / Tech Desk [1.35, 0.72, 0.85] — SmartObject desktop Z=0.750 m, top console Z=0.850 m."""
    a = _adapter(b, MERIDIAN_GRITTY_PALETTE)
    W, D, H = 1.35, 0.72, 0.85

    # 1. Twin cantilevered industrial steel C-legs resting at exact Z=0.000
    for sx in (-1.0, 1.0):
        t3.add_cantilever_desk_leg_frame(
            a,
            center=(sx * 0.615, 0.0, 0.0),
            depth=0.68,
            height=0.715,
            width=0.062,
            foot_len=0.64,
            leg_mat="frame",
            gusset_mat="gunmetal",
            pad_mat="rubber",
            bolt_mat="chrome",
        )
    # Cross-frame tubular stretcher & perforated cable modesty baffle (+Y rear)
    a.beam((-0.60, +0.20, 0.24), (+0.60, +0.20, 0.24), 0.044, 0.044, mat="gunmetal", bucket="mech")
    a.chamfer_box((0.0, +0.26, 0.52), (1.18, 0.030, 0.34), cut=0.008, mat="frame", bucket="plate")
    t3.add_angled_louver_vent_grille(
        a,
        center=(-0.22, +0.28, 0.52),
        width=0.46,
        height=0.22,
        depth=0.028,
        blade_count=6,
        rot=(0.0, 0.0, math.pi),
        frame_mat="gunmetal",
        blade_mat="dark",
    )
    # Hanging 2-drawer steel caddy suspended under +X right side (leaves center/left knee-well clear!)
    a.chamfer_box((+0.42, -0.02, 0.50), (0.34, 0.56, 0.38), cut=0.010, mat="gunmetal", bucket="plate")
    for dz in (0.41, 0.59):
        t3.add_recessed_drawer_pull_front(
            a,
            center=(+0.42, -0.305, dz),
            width=0.30,
            height=0.16,
            thick=0.024,
            front_mat="rust",
            recess_mat="dark",
            pull_mat="chrome",
            trim_mat="gunmetal",
        )
    # Under-desk power strip + braided cable loom
    t3.add_industrial_toggle_breaker_panel(
        a,
        center=(-0.36, +0.24, 0.62),
        width=0.28,
        height=0.14,
        depth=0.048,
        cols=4,
        rows=1,
        rot=(0.0, 0.0, 0.0),
    )
    t3.add_braided_hose_loom(
        a,
        p0=(-0.36, +0.26, 0.56),
        p1=(-0.48, +0.28, 0.38),
        p2=(-0.54, +0.26, 0.20),
        p3=(-0.58, +0.22, 0.06),
        radius=0.012,
        strands=2,
        hose_mat="rubber",
        clamp_mat="chrome",
    )

    # 2. Bolted industrial composite worktop (Z=0.715..0.752, footprint 1.35 x 0.72)
    a.chamfer_box((0.0, 0.0, 0.733), (W, D, 0.036), cut=0.012, mat="rust", bucket="plate")
    a.chamfer_box((0.0, 0.0, 0.712), (W - 0.06, D - 0.06, 0.012), cut=0.008, mat="dark", bucket="fine")
    t3.add_rivet_seam_strip(
        a,
        p0=(-W * 0.46, -D * 0.500, 0.733),
        p1=(+W * 0.46, -D * 0.500, 0.733),
        width=0.024,
        thick=0.005,
        pitch=0.11,
        rivet_r=0.004,
        up=(0.0, -1.0, 0.0),
        strip_mat="gunmetal",
        rivet_mat="chrome",
    )
    # Corner hazard tape bumper guards
    for sx in (-1.0, 1.0):
        a.chamfer_box((sx * (W * 0.5 - 0.04), -D * 0.5 + 0.02, 0.735), (0.08, 0.04, 0.038), cut=0.005, mat="hazard", bucket="fine")

    # 3. Gritty lived-in desktop clutter (strictly Z <= 0.850 m!)
    # Low-profile tilted rugged cyberdeck terminal on rear-left (top at Z=0.848)
    a.chamfer_box((-0.24, +0.16, 0.780), (0.44, 0.24, 0.062), cut=0.012, mat="gunmetal", bucket="mech")
    t3.add_recessed_mfd_bezel_screen(
        a,
        center=(-0.24, +0.09, 0.790),
        width=0.38,
        height=0.11,
        depth=0.026,
        hood_depth=0.016,
        tile="hull_diag",
        rot=(-0.82, 0.0, 0.0),
        bezel_mat="frame",
        recess_mat="dark",
    )
    # Mechanical tactile keyboard in front of terminal (user hand IK at y=-0.14, z=0.78)
    a.chamfer_box((-0.14, -0.14, 0.762), (0.38, 0.14, 0.020), cut=0.004, mat="dark", bucket="fine")
    for r in range(3):
        for c in range(10):
            kx = -0.30 + c * 0.035
            ky = -0.18 + r * 0.036
            a.box((kx, ky, 0.774), (0.024, 0.024, 0.008), mat="ceramic" if (r + c) % 4 else "accent", bucket="fine")
    # Gritty ceramic coffee mug + stacked datapads + steel tool organizer tray on right
    _add_turned_ceramic_vessel(a, (+0.26, -0.12, 0.751), radius=0.044, height=0.095, mat="porcelain", rim_mat="chrome", segs=16)
    a.chamfer_box((+0.44, +0.10, 0.776), (0.28, 0.20, 0.048), cut=0.008, mat="gunmetal", bucket="fine")
    a.chamfer_box((+0.44, +0.10, 0.808), (0.22, 0.15, 0.016), cut=0.004, mat="accent_blue", bucket="fine", rot=(0.0, 0.0, 0.14))
    # Low-profile articulated work-bar LED lamp on +X rear corner (Z=0.75..0.850)
    a.cylinder((+0.54, +0.24, 0.766), 0.052, 0.030, mat="gunmetal", segs=16, bucket="smooth")
    a.tube((+0.54, +0.24, 0.780), (+0.44, +0.18, 0.836), 0.010, mat="chrome", segs=10)
    a.chamfer_box((+0.36, +0.14, 0.838), (0.18, 0.055, 0.024), cut=0.005, mat="gunmetal", bucket="fine")
    a.box((+0.36, +0.14, 0.824), (0.15, 0.038, 0.006), mat="emi_amber", bucket="raw")


def build_arch_bookshelf_tall(b: Any) -> None:
    """3. Tall Architectural Bookshelf [1.65, 0.42, 2.25] — Fluted back, 6 bullnose shelves, books, vessels & drawers."""
    a = _adapter(b, MERIDIAN_WARM_PALETTE)
    W, D, H = 1.65, 0.42, 2.25

    # 1. Grounded leveling feet + stepped architectural plinth base (Z=0.000..0.092)
    _add_leveling_feet(a, (-0.74, 0.0, +0.74), (-0.15, +0.15), foot_h=0.016, radius=0.020)
    a.chamfer_box((0.0, 0.0, 0.054), (W - 0.04, D - 0.03, 0.076), cut=0.010, mat="dark", bucket="mech")
    a.chamfer_box((0.0, 0.0, 0.098), (W - 0.02, D - 0.01, 0.014), cut=0.004, mat="brass", bucket="fine")

    # 2. Vertical side pilasters, central divider & fluted acoustic back panel (Z=0.105..2.19)
    body_h = 2.085
    z_mid = 0.105 + body_h * 0.5
    for sx in (-1.0, 1.0):
        a.chamfer_box((sx * (W * 0.5 - 0.026), 0.0, z_mid), (0.052, D, body_h), cut=0.008, mat="wood", bucket="plate")
        # Front vertical brushed-brass inlay trim strip
        a.box((sx * (W * 0.5 - 0.026), -D * 0.5 + 0.004, z_mid), (0.010, 0.010, body_h - 0.04), mat="brass", bucket="fine")
    # Central vertical mullion divider (from top of lower cabinet to crown)
    a.chamfer_box((0.0, +0.01, 1.32), (0.038, D - 0.04, 1.74), cut=0.006, mat="wood", bucket="plate")
    # Slatted acoustic back panel (+Y)
    _add_fluted_slat_panel(
        a,
        (0.0, +D * 0.5 - 0.024, z_mid),
        W - 0.10,
        body_h - 0.04,
        0.028,
        slats=24,
        facing="-Y",
        slat_mat="wood_light",
        back_mat="dark",
        vertical=True,
    )

    # 3. Lower enclosed credenza drawer base (Z=0.105..0.46) with 2 recessed drawer pulls (strictly within D=0.42)
    a.chamfer_box((0.0, +0.008, 0.28), (W - 0.08, D - 0.056, 0.35), cut=0.008, mat="wood", bucket="plate")
    for sx in (-0.39, +0.39):
        t3.add_recessed_drawer_pull_front(
            a,
            center=(sx, -D * 0.5 + 0.022, 0.28),
            width=0.72,
            height=0.29,
            thick=0.022,
            front_mat="wood",
            recess_mat="dark",
            pull_mat="brass",
            trim_mat="gunmetal",
        )

    # 4. Five bullnose shelves with under-shelf warm LED strips + curated books & turned vessels
    shelf_zs = (0.465, 0.815, 1.165, 1.515, 1.865)
    for si, sz in enumerate(shelf_zs):
        a.chamfer_box((0.0, -0.006, sz), (W - 0.09, D - 0.03, 0.032), cut=0.007, mat="wood", bucket="plate")
        a.box((0.0, -D * 0.5 + 0.014, sz), (W - 0.11, 0.008, 0.010), mat="brass", bucket="fine")
        if si > 0:
            # Recessed warm architectural library shelf LED light strip
            for sx in (-0.39, +0.39):
                a.box((sx, -D * 0.24, sz - 0.018), (0.64, 0.014, 0.006), mat="emi_warm", bucket="raw")
        z_top = sz + 0.016
        # Left bay books or sculptural vessels
        if si % 2 == 0:
            _add_book_row(a, -0.75, -0.05, -0.02, z_top, max_h=0.27, depth=0.24, seed=si * 5 + 1)
            _add_book_row(a, +0.06, +0.46, -0.02, z_top, max_h=0.26, depth=0.23, seed=si * 5 + 3)
            _add_turned_ceramic_vessel(a, (+0.62, -0.02, z_top), radius=0.072, height=0.24, mat="porcelain" if si == 0 else "ceramic")
        else:
            _add_turned_ceramic_vessel(a, (-0.58, -0.02, z_top), radius=0.068, height=0.22, mat="fabric_warm")
            a.chamfer_box((-0.26, -0.02, z_top + 0.065), (0.30, 0.24, 0.13), cut=0.008, mat="gunmetal", bucket="fine")
            a.box((-0.26, -0.142, z_top + 0.065), (0.08, 0.008, 0.032), mat="brass", bucket="fine")
            _add_book_row(a, +0.05, +0.75, -0.02, z_top, max_h=0.27, depth=0.24, seed=si * 7 + 2)

    # 5. Stepped architectural crown cornice molding (exact top Z=2.250)
    a.chamfer_box((0.0, 0.0, 2.205), (W - 0.02, D - 0.01, 0.032), cut=0.008, mat="wood", bucket="plate")
    a.chamfer_box((0.0, 0.0, 2.235), (W, D, 0.030), cut=0.010, mat="wood", bucket="heavy")
    a.box((0.0, -D * 0.5 + 0.005, 2.220), (W - 0.06, 0.008, 0.010), mat="brass", bucket="fine")


def build_arch_filing_cabinet(b: Any) -> None:
    """4. Commercial 4-Drawer Steel Filing Cabinet [0.65, 0.55, 1.35] — Recessed pulls, index tabs, lock & louvers."""
    a = _adapter(b, MERIDIAN_WARM_PALETTE)
    W, D, H = 0.65, 0.55, 1.35

    # 1. Grounded rubber leveling pads + recessed steel toe-kick plinth (Z=0.000..0.064)
    _add_leveling_feet(a, (-0.26, +0.26), (-0.21, +0.21), foot_h=0.016, radius=0.020)
    a.chamfer_box((0.0, +0.01, 0.040), (W - 0.04, D - 0.05, 0.048), cut=0.006, mat="dark", bucket="mech")

    # 2. Double-walled beveled commercial steel cabinet carcass (Z=0.064..1.255) + recessed top sorter tray to 1.350
    a.chamfer_box((0.0, +0.012, 0.660), (W - 0.010, D - 0.032, 1.192), cut=0.014, mat="frame", bucket="plate")
    # Recessed side architectural stiffening flutes, corner bolt plates & vertical seam rivets
    for sx in (-1.0, 1.0):
        _add_fluted_slat_panel(
            a,
            (sx * (W * 0.5 - 0.008), +0.012, 0.66),
            D - 0.14,
            1.04,
            0.014,
            slats=8,
            facing="-X" if sx < 0 else "+X",
            slat_mat="gunmetal",
            back_mat="dark",
            vertical=False,
        )
        t3.add_rivet_seam_strip(
            a,
            p0=(sx * (W * 0.5 - 0.006), +0.20, 0.14),
            p1=(sx * (W * 0.5 - 0.006), +0.20, 1.18),
            width=0.024,
            thick=0.005,
            pitch=0.13,
            rivet_r=0.004,
            up=(sx, 0.0, 0.0),
            strip_mat="gunmetal",
            rivet_mat="chrome",
        )
        t3.add_recessed_hex_bolt_plate(
            a,
            center=(sx * (W * 0.5 - 0.015), -0.16, 1.16),
            width=0.10,
            height=0.09,
            thick=0.008,
            cols=2,
            rows=2,
            bolt_r=0.005,
            rot=(0.0, sx * math.pi * 0.5, 0.0),
            plate_mat="gunmetal",
            bolt_mat="chrome",
        )
    # Rear cooling/moisture equalization louver vent grille (+Y) & power conduit anchor
    t3.add_angled_louver_vent_grille(
        a,
        center=(0.0, +D * 0.5 - 0.018, 0.92),
        width=0.40,
        height=0.22,
        depth=0.024,
        blade_count=6,
        rot=(0.0, 0.0, math.pi),
        frame_mat="gunmetal",
        blade_mat="dark",
    )
    t3.add_angled_louver_vent_grille(
        a,
        center=(0.0, +D * 0.5 - 0.018, 0.34),
        width=0.40,
        height=0.20,
        depth=0.024,
        blade_count=5,
        rot=(0.0, 0.0, math.pi),
        frame_mat="gunmetal",
        blade_mat="dark",
    )

    # 3. Four full Tier-3 recessed steel file drawers with label holders & bar pulls (-Y front)
    for di in range(4):
        dz = 0.210 + di * 0.278
        t3.add_recessed_drawer_pull_front(
            a,
            center=(0.0, -D * 0.5 + 0.018, dz),
            width=W - 0.072,
            height=0.252,
            thick=0.024,
            front_mat="hull",
            recess_mat="dark",
            pull_mat="chrome",
            trim_mat="gunmetal",
        )
        # Anti-tip interlock chrome status pin & brass slide-rail detent at outer stile
        for sx in (-1.0, 1.0):
            a.cylinder((sx * (W * 0.5 - 0.022), -D * 0.5 + 0.014, dz + 0.08), 0.006, 0.014, mat="chrome", segs=10, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))

    # 4. Top-right cylindrical master tumbler lock + top steel file-tray desk organizer (exact top Z=1.350!)
    a.cylinder((+W * 0.36, -D * 0.5 + 0.010, 1.215), 0.016, 0.018, mat="chrome", segs=16, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    a.box((+W * 0.36, -D * 0.5 + 0.002, 1.215), (0.004, 0.006, 0.014), mat="dark", bucket="fine")
    a.chamfer_box((0.0, +0.01, 1.268), (W - 0.008, D - 0.028, 0.026), cut=0.008, mat="gunmetal", bucket="mech")
    a.box((0.0, +0.01, 1.283), (W - 0.07, D - 0.09, 0.005), mat="rubber", bucket="fine")
    # Desktop wire-and-steel inbox file tray rack holding 4 color-coded archive dossiers (Z=1.285..1.350)
    for sx in (-0.22, +0.22):
        a.chamfer_box((sx, +0.01, 1.318), (0.018, 0.34, 0.064), cut=0.004, mat="gunmetal", bucket="fine")
    for fi in range(4):
        fy = -0.10 + fi * 0.075
        fm = ("fabric_warm", "fabric_cool", "brass", "porcelain")[fi]
        a.chamfer_box((0.0, fy, 1.318), (0.40, 0.044, 0.060), cut=0.004, mat=fm, bucket="fine")
        a.box((-0.10 + fi * 0.065, fy, 1.346), (0.075, 0.010, 0.008), mat="chrome", bucket="fine")


def build_arch_credenza_low(b: Any) -> None:
    """5. Executive Low Credenza Sideboard [2.10, 0.52, 0.82] — Fluted sliding doors, stone top & center drawers."""
    a = _adapter(b, MERIDIAN_WARM_PALETTE)
    W, D, H = 2.10, 0.52, 0.82

    # 1. Architectural twin sled-frame brushed brass/gunmetal legs resting at Z=0.000..0.165
    for sx in (-1.0, 1.0):
        lx = sx * 0.88
        _add_leveling_feet(a, (lx,), (-0.19, +0.19), foot_h=0.016, radius=0.018)
        a.chamfer_box((lx, 0.0, 0.030), (0.044, 0.44, 0.028), cut=0.006, mat="brass", bucket="mech")
        for sy in (-0.18, +0.18):
            a.beam((lx, sy, 0.042), (lx, sy, 0.165), 0.038, 0.038, mat="brass", bucket="mech")
        a.chamfer_box((lx, 0.0, 0.158), (0.056, 0.44, 0.024), cut=0.005, mat="gunmetal", bucket="mech")
    # Longitudinal center keel stretcher beam + central support leg
    a.beam((-0.88, 0.0, 0.095), (+0.88, 0.0, 0.095), 0.034, 0.034, mat="gunmetal", bucket="mech")
    _add_leveling_feet(a, (0.0,), (0.0,), foot_h=0.016, radius=0.018)
    a.cylinder((0.0, 0.0, 0.090), 0.016, 0.148, mat="brass", segs=14, bucket="smooth")

    # 2. Beveled walnut carcass (Z=0.165..0.750) with twin side sliding fluted doors & center drawers
    a.chamfer_box((0.0, +0.010, 0.458), (W - 0.04, D - 0.04, 0.585), cut=0.012, mat="wood", bucket="plate")
    # Top & bottom miniature sliding door tracks across full cabinet front (-Y)
    t3.add_sliding_door_track_and_seal(
        a,
        center=(0.0, -D * 0.5 + 0.040, 0.728),
        length=W - 0.12,
        track_w=0.042,
        track_h=0.024,
        is_overhead=True,
        track_mat="gunmetal",
        rail_mat="brass",
        seal_mat="rubber",
        carriage_mat="dark",
    )
    t3.add_sliding_door_track_and_seal(
        a,
        center=(0.0, -D * 0.5 + 0.040, 0.188),
        length=W - 0.12,
        track_w=0.042,
        track_h=0.022,
        is_overhead=False,
        track_mat="gunmetal",
        rail_mat="brass",
        seal_mat="rubber",
        carriage_mat="dark",
    )
    # Twin outer fluted architectural cabinet doors (left & right bays)
    for sx in (-1.0, 1.0):
        dx = sx * 0.66
        _add_fluted_slat_panel(
            a,
            (dx, -D * 0.5 + 0.022, 0.458),
            0.66,
            0.50,
            0.026,
            slats=14,
            facing="-Y",
            slat_mat="wood",
            back_mat="dark",
            vertical=True,
        )
        # Machined brass vertical door pull bar
        a.chamfer_box((dx - sx * 0.27, -D * 0.5 + 0.004, 0.458), (0.016, 0.022, 0.22), cut=0.003, mat="brass", bucket="fine")
    # Center 2-drawer stack with recessed drawer pulls
    for dz in (0.33, 0.585):
        t3.add_recessed_drawer_pull_front(
            a,
            center=(0.0, -D * 0.5 + 0.020, dz),
            width=0.60,
            height=0.235,
            thick=0.026,
            front_mat="wood",
            recess_mat="dark",
            pull_mat="brass",
            trim_mat="gunmetal",
        )
    # Rear louvered AV/electronics ventilation grilles (+Y)
    for sx in (-0.52, +0.52):
        t3.add_angled_louver_vent_grille(
            a,
            center=(sx, +D * 0.5 - 0.014, 0.46),
            width=0.44,
            height=0.26,
            depth=0.024,
            blade_count=6,
            rot=(0.0, 0.0, math.pi),
            frame_mat="gunmetal",
            blade_mat="dark",
        )

    # 3. Floating brass shadow reveal + bullnose travertine stone top (exact top Z=0.805 + low tray to 0.820)
    a.chamfer_box((0.0, 0.0, 0.758), (W - 0.08, D - 0.08, 0.014), cut=0.008, mat="brass", bucket="fine")
    a.chamfer_box((0.0, 0.0, 0.785), (W, D, 0.040), cut=0.014, mat="stone", bucket="heavy")
    # Low sculptural brass valet tray + brushed art book stack flush within Z <= 0.820
    a.chamfer_box((+0.64, 0.0, 0.812), (0.36, 0.24, 0.014), cut=0.006, mat="brass", bucket="fine")
    a.box((+0.64, 0.0, 0.816), (0.32, 0.20, 0.006), mat="fabric", bucket="fine")
    a.chamfer_box((-0.56, 0.0, 0.812), (0.34, 0.26, 0.015), cut=0.004, mat="fabric_cool", bucket="fine", rot=(0.0, 0.0, 0.08))


# ===========================================================================
# GROUP 2: RESIDENTIAL, BEDROOM & STORAGE FURNITURE (5)
# ===========================================================================

def build_arch_bed_double(b: Any) -> None:
    """6. Luxury Meridian Double Bed [1.95, 2.15, 1.05] — canonical SmartObject mattress top Z=0.520 m, headboard +Y."""
    a = _adapter(b, MERIDIAN_WARM_PALETTE)
    W, D, H = 1.95, 2.15, 1.05

    # 1. Recessed platform plinth + 6 tapered brass-tipped feet (Z=0.000..0.095) + under-bed warm cove LED
    _add_leveling_feet(a, (-0.82, 0.0, +0.82), (-0.92, +0.88), foot_h=0.020, radius=0.024)
    for lx in (-0.82, +0.82):
        for ly in (-0.92, +0.88):
            a.cylinder((lx, ly, 0.055), 0.026, 0.075, mat="brass", segs=14, bucket="smooth", r_top=0.036)
    a.chamfer_box((0.0, -0.02, 0.070), (1.72, 1.90, 0.070), cut=0.018, mat="dark", bucket="mech")
    # Warm floating under-bed architectural nightlight strips along both sides & foot
    for sx in (-1.0, 1.0):
        a.box((sx * 0.865, -0.04, 0.085), (0.010, 1.66, 0.012), mat="emi_warm", bucket="raw")
    a.box((0.0, -0.975, 0.085), (1.54, 0.010, 0.012), mat="emi_warm", bucket="raw")

    # 2. Beveled walnut platform bed surround (Z=0.095..0.305) with recessed under-bed side storage drawers
    a.chamfer_box((0.0, -0.035, 0.200), (W, 2.02, 0.210), cut=0.022, mat="wood", bucket="plate")
    a.box((0.0, -0.035, 0.308), (W - 0.06, 1.96, 0.010), mat="brass", bucket="fine")
    for sx in (-1.0, 1.0):
        for dy in (-0.48, +0.26):
            t3.add_recessed_drawer_pull_front(
                a,
                center=(sx * (W * 0.5 - 0.008), dy, 0.195),
                width=0.66,
                height=0.155,
                thick=0.022,
                rot=(0.0, 0.0, sx * math.pi * 0.5),
                front_mat="wood",
                recess_mat="dark",
                pull_mat="brass",
                trim_mat="gunmetal",
            )

    # 3. Sculpted contoured pocket-spring mattress (top surface at EXACT canonical Z=0.520 m for SmartObject sleep!)
    a.contoured_cushion(
        (0.0, -0.04, 0.412),
        1.82,
        1.94,
        0.216,
        bolster_h=0.012,
        curve_y=0.010,
        nx=14,
        ny=14,
        mat="porcelain",
    )
    # Continuous piped perimeter mattress welt tape
    mw, md = 0.89, 0.95
    welt_pts = [
        Vector((math.copysign(abs(math.cos(2 * math.pi * i / 36)) ** 0.45, math.cos(2 * math.pi * i / 36)) * mw,
                -0.04 + math.copysign(abs(math.sin(2 * math.pi * i / 36)) ** 0.45, math.sin(2 * math.pi * i / 36)) * md,
                0.502))
        for i in range(37)
    ]
    a.sweep(welt_pts, radius=0.008, ring_segs=8, mat="gunmetal", cap_ends=False)

    # 4. Folded layered terracotta duvet blanket over foot half (-Y) + turned-down top sheet cuff
    a.contoured_cushion(
        (0.0, -0.34, 0.508),
        1.86,
        1.28,
        0.048,
        bolster_h=0.010,
        curve_y=0.014,
        nx=12,
        ny=10,
        mat="fabric_warm",
    )
    # Soft side overhang drapes of duvet on -X/+X/-Y
    for sx in (-1.0, 1.0):
        a.chamfer_box((sx * 0.925, -0.34, 0.415), (0.045, 1.24, 0.195), cut=0.014, mat="fabric_warm", bucket="smooth")
    a.chamfer_box((0.0, -0.975, 0.415), (1.84, 0.045, 0.195), cut=0.014, mat="fabric_warm", bucket="smooth")
    # Turned-down crisp sheet fold-over bolster band
    a.contoured_cushion((0.0, +0.32, 0.522), 1.84, 0.24, 0.036, bolster_h=0.008, curve_y=0.010, nx=12, ny=6, mat="porcelain")

    # 5. Twin plush tufted sleeping pillows + 2 accent throw bolsters near headboard (+Y)
    for sx in (-0.46, +0.46):
        t3.add_tufted_bolster_cushion(
            a,
            center=(sx, +0.68, 0.580),
            width=0.72,
            depth=0.42,
            thick=0.125,
            bolster_h=0.022,
            tufts_x=2,
            tufts_y=1,
            rot=(0.14, 0.0, 0.0),
            cushion_mat="porcelain",
            welt_mat="brass",
            button_mat="porcelain",
        )
        t3.add_tufted_bolster_cushion(
            a,
            center=(sx * 0.88, +0.46, 0.565),
            width=0.46,
            depth=0.22,
            thick=0.105,
            bolster_h=0.018,
            tufts_x=2,
            tufts_y=1,
            rot=(0.32, 0.0, 0.0),
            cushion_mat="fabric_cool",
            welt_mat="dark",
            button_mat="brass",
        )

    # 6. Architectural slatted walnut & upholstered 3-panel headboard (+Y, exact top Z=1.050 m)
    hb_y = +1.015
    a.chamfer_box((0.0, hb_y, 0.575), (W, 0.115, 0.950), cut=0.018, mat="wood", bucket="plate")
    a.chamfer_box((0.0, hb_y, 1.038), (W, 0.120, 0.024), cut=0.008, mat="brass", bucket="fine")
    # 3 vertical tufted upholstered headboard cushions + fluted walnut end wings
    for hx in (-0.48, 0.0, +0.48):
        t3.add_tufted_bolster_cushion(
            a,
            center=(hx, hb_y - 0.064, 0.78),
            width=0.44,
            depth=0.44,
            thick=0.056,
            bolster_h=0.014,
            tufts_x=2,
            tufts_y=2,
            rot=(math.pi * 0.5, 0.0, 0.0),
            cushion_mat="fabric",
            welt_mat="brass",
            button_mat="brass",
        )
    for sx in (-1.0, 1.0):
        _add_fluted_slat_panel(
            a,
            (sx * 0.84, hb_y - 0.056, 0.78),
            0.22,
            0.46,
            0.022,
            slats=6,
            facing="-Y",
            slat_mat="wood",
            back_mat="dark",
            vertical=True,
        )
        # Integrated swivel brass reading sconce lamp on each headboard wing
        a.cylinder((sx * 0.84, hb_y - 0.072, 0.92), 0.032, 0.018, mat="brass", segs=14, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
        a.cylinder((sx * 0.84, hb_y - 0.105, 0.91), 0.024, 0.062, mat="gunmetal", segs=14, bucket="smooth", rot=(math.pi * 0.35, 0.0, 0.0))
        a.cylinder((sx * 0.84, hb_y - 0.118, 0.882), 0.020, 0.012, mat="emi_warm", segs=12, bucket="raw", rot=(math.pi * 0.35, 0.0, 0.0))


def build_arch_bunk_metal_tenement(b: Any) -> None:
    """7. Metal Tenement Bunk Bed [2.05, 0.98, 2.15] — canonical SmartObject lower mattress Z=0.520 m, offset ladder (-X)."""
    a = _adapter(b, MERIDIAN_GRITTY_PALETTE)
    W, D, H = 2.05, 0.98, 2.15
    post_x, post_y = 0.985, 0.450

    # 1. Four heavy tubular steel corner posts with bolted floor anchor flanges (Z=0.000..2.150)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            px, py = sx * post_x, sy * post_y
            t3.add_machined_anchor_flange(
                a,
                center=(px, py, 0.0),
                outer_r=0.044,
                inner_r=0.026,
                height=0.022,
                bolt_count=4,
                gusset_count=2,
                mat="gunmetal",
                bolt_mat="chrome",
                gasket_mat="rubber",
            )
            a.cylinder((px, py, H * 0.5), 0.028, H - 0.024, mat="rust", segs=16, bucket="smooth")
            # Top turned dome end-cap at exact Z=2.150
            a.sphere((px, py, H - 0.020), (0.032, 0.032, 0.020), mat="gunmetal", u_segs=14, v_segs=8)

    # 2. Bolted head/foot steel truss end-frames with vertical bars & corner gusset brackets
    for sx in (-1.0, 1.0):
        px = sx * post_x
        for rz in (0.32, 0.92, 1.40, 1.98):
            a.beam((px, -post_y, rz), (px, +post_y, rz), 0.036, 0.036, mat="frame", bucket="mech")
        for bi in range(5):
            by = -0.34 + bi * 0.17
            a.tube((px, by, 0.32), (px, by, 0.92), 0.011, mat="gunmetal", segs=10)
            a.tube((px, by, 1.40), (px, by, 1.98), 0.011, mat="gunmetal", segs=10)
        for rz in (0.32, 1.40):
            t3.add_gusset_bracket_rib(
                a,
                center=(px - sx * 0.03, -post_y + 0.03, rz - 0.02),
                length=0.14,
                height=0.12,
                thick=0.018,
                flange_w=0.036,
                rot=(0.0, 0.0, 0.0 if sx < 0 else math.pi),
                mat="gunmetal",
                bolt_mat="chrome",
            )

    # 3. Lower & Upper bunk C-channel spring decks + slatted bullnose supports + mattresses
    for tier_idx, (z_frame, z_matt_top) in enumerate(((0.335, 0.520), (1.415, 1.600))):
        # Perimeter steel angle frame rails
        for sy in (-1.0, 1.0):
            a.chamfer_box((0.0, sy * post_y, z_frame), (W - 0.04, 0.046, 0.072), cut=0.008, mat="frame", bucket="mech")
        # 10 transverse steel support slats under mattress
        for si in range(10):
            slx = -0.84 + si * (1.68 / 9.0)
            a.box((slx, 0.0, z_frame - 0.014), (0.042, D - 0.14, 0.016), mat="gunmetal", bucket="fine")
        # Sculpted tufted tenement mattress (lower top EXACT canonical Z=0.520 m!)
        matt_h = z_matt_top - (z_frame + 0.006)
        t3.add_tufted_bolster_cushion(
            a,
            center=(0.0, 0.0, z_frame + 0.006 + matt_h * 0.5),
            width=1.88,
            depth=0.86,
            thick=matt_h,
            bolster_h=0.014,
            tufts_x=5,
            tufts_y=2,
            cushion_mat="fabric" if tier_idx == 0 else "fabric_cool",
            welt_mat="dark",
            button_mat="gunmetal",
        )
        # Folded rumpled wool blanket at +X foot & pillow at -X head
        a.contoured_cushion(
            (+0.52, 0.0, z_matt_top - 0.014),
            0.76,
            0.84,
            0.036,
            bolster_h=0.008,
            curve_y=0.010,
            nx=8,
            ny=8,
            mat="fabric_warm" if tier_idx == 0 else "rust",
        )
        t3.add_tufted_bolster_cushion(
            a,
            center=(-0.68, 0.0, z_matt_top + 0.042),
            width=0.38,
            depth=0.64,
            thick=0.095,
            bolster_h=0.016,
            tufts_x=1,
            tufts_y=2,
            cushion_mat="porcelain",
            welt_mat="dark",
            button_mat="gunmetal",
        )

    # 4. Upper-bunk front & rear tubular safety guardrails (Z=1.44..1.98)
    for sy in (-1.0, 1.0):
        x0_rail = -0.34 if sy < 0 else -post_x
        x1_rail = +post_x
        for rz in (1.74, 1.96):
            a.tube((x0_rail, sy * post_y, rz), (x1_rail, sy * post_y, rz), 0.014, mat="rust", segs=12)
        for rx in (-0.34, +0.10, +0.54):
            a.tube((rx, sy * post_y, 1.44), (rx, sy * post_y, 1.96), 0.012, mat="gunmetal", segs=10)
    # High-vis hazard bunk ID plate on upper front rail
    a.chamfer_box((+0.42, -post_y - 0.016, 1.85), (0.30, 0.014, 0.085), cut=0.004, mat="hazard", bucket="fine")
    a.box((+0.42, -post_y - 0.024, 1.85), (0.24, 0.004, 0.045), mat="dark", bucket="fine")

    # 5. Offset heavy-duty tubular rung ladder at -X end (x=-0.84..-0.44, leaves center SmartObject entry 100% open!)
    lad_y = -post_y - 0.022
    for lx in (-0.82, -0.44):
        a.tube((lx, lad_y, 0.015), (lx, lad_y, 1.98), 0.016, mat="gunmetal", segs=12)
        a.cylinder((lx, lad_y, 0.008), 0.022, 0.016, mat="rubber", segs=12, bucket="smooth")
        # Standoff clamp brackets bolted to bunk frame
        for rz in (0.34, 1.42):
            a.chamfer_box((lx, -post_y - 0.010, rz), (0.044, 0.036, 0.044), cut=0.005, mat="frame", bucket="fine")
    for ri in range(5):
        rz = 0.28 + ri * 0.34
        a.tube((-0.82, lad_y, rz), (-0.44, lad_y, rz), 0.013, mat="chrome", segs=12)
        a.box((-0.63, lad_y, rz + 0.012), (0.28, 0.018, 0.006), mat="rubber", bucket="fine")

    # 6. Under-bunk sliding steel storage locker footlocker + personal power junction box & reading LEDs
    a.chamfer_box((+0.32, 0.0, 0.145), (0.86, 0.72, 0.24), cut=0.014, mat="frame", bucket="plate")
    t3.add_compression_latch_handle(
        a,
        center=(+0.32, -0.368, 0.145),
        width=0.14,
        height=0.075,
        depth=0.028,
        housing_mat="gunmetal",
        paddle_mat="chrome",
        pin_mat="dark",
    )
    t3.add_cable_gland_junction_box(
        a,
        center=(-post_x + 0.05, +0.24, 0.84),
        width=0.14,
        height=0.16,
        depth=0.06,
        glands_bottom=2,
        glands_side=0,
        rot=(0.0, 0.0, -math.pi * 0.5),
    )
    for lz in (0.90, 1.94):
        a.box((-0.78, +0.36, lz), (0.22, 0.04, 0.022), mat="gunmetal", bucket="fine")
        a.box((-0.78, +0.34, lz - 0.012), (0.18, 0.024, 0.008), mat="emi_amber", bucket="raw")


def build_arch_nightstand_lamp(b: Any) -> None:
    """8. Bedside Nightstand & Sculpted Table Lamp [0.55, 0.50, 0.88] — Drawer, open book cubby & turned lamp."""
    a = _adapter(b, MERIDIAN_WARM_PALETTE)
    W, D, H = 0.55, 0.50, 0.88

    # 1. Four tapered walnut/brass splayed architectural legs resting at Z=0.000..0.135
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            x0, y0 = sx * 0.235, sy * 0.205
            x1, y1 = sx * 0.215, sy * 0.185
            a.cylinder((x0, y0, 0.007), 0.016, 0.014, mat="rubber", segs=12, bucket="smooth")
            a.cylinder((x0, y0, 0.028), 0.015, 0.032, mat="brass", segs=14, bucket="smooth")
            a.tube((x0, y0, 0.036), (x1, y1, 0.135), 0.017, mat="wood", segs=14, r1=0.022)
    a.chamfer_box((0.0, 0.0, 0.130), (W - 0.06, D - 0.06, 0.022), cut=0.006, mat="gunmetal", bucket="mech")

    # 2. Nightstand hardwood carcass (Z=0.135..0.540): lower open display cubby + upper recessed drawer
    a.chamfer_box((0.0, +0.215, 0.338), (W - 0.02, 0.036, 0.405), cut=0.006, mat="wood", bucket="plate")
    for sx in (-1.0, 1.0):
        a.chamfer_box((sx * (W * 0.5 - 0.020), 0.0, 0.338), (0.034, D - 0.02, 0.405), cut=0.006, mat="wood", bucket="plate")
        _add_fluted_slat_panel(
            a,
            (sx * (W * 0.5 - 0.007), 0.0, 0.338),
            D - 0.10,
            0.34,
            0.014,
            slats=9,
            facing="-X" if sx < 0 else "+X",
            slat_mat="wood",
            back_mat="dark",
            vertical=True,
        )
    # Lower open-cubby perimeter brass gallery rail & balusters + rear braided fabric lamp cord
    for sy in (-0.19, +0.19):
        a.tube((-0.23, sy, 0.215), (+0.23, sy, 0.215), 0.005, mat="brass", segs=8)
    for bx in (-0.18, -0.06, +0.06, +0.18):
        a.tube((bx, -0.19, 0.164), (bx, -0.19, 0.215), 0.004, mat="brass", segs=8)
    t3.add_braided_hose_loom(
        a,
        p0=(+0.05, +0.14, 0.568),
        p1=(+0.08, +0.235, 0.44),
        p2=(+0.10, +0.235, 0.22),
        p3=(+0.06, +0.225, 0.03),
        radius=0.006,
        strands=1,
        hose_mat="rubber",
        clamp_mat="brass",
    )
    t3.add_recessed_hex_bolt_plate(
        a,
        center=(0.0, +0.232, 0.34),
        width=0.14,
        height=0.10,
        thick=0.010,
        cols=2,
        rows=2,
        bolt_r=0.005,
        rot=(math.pi * 0.5, 0.0, 0.0),
        plate_mat="gunmetal",
        bolt_mat="brass",
    )
    # Cubby floor, mid-shelf & stacked bedside books + charging pad inside cubby (Z=0.145..0.335)
    a.chamfer_box((0.0, 0.0, 0.152), (W - 0.04, D - 0.03, 0.028), cut=0.005, mat="wood", bucket="plate")
    a.chamfer_box((0.0, 0.0, 0.342), (W - 0.04, D - 0.03, 0.024), cut=0.005, mat="wood", bucket="plate")
    _add_book_row(a, -0.22, +0.06, +0.02, 0.166, max_h=0.155, depth=0.22, seed=11, with_bookends=False)
    a.chamfer_box((+0.14, -0.04, 0.178), (0.12, 0.14, 0.018), cut=0.004, mat="gunmetal", bucket="fine")
    a.box((+0.14, -0.04, 0.189), (0.08, 0.10, 0.004), mat="emi_cyan", bucket="raw")
    # Upper recessed drawer pull front (-Y face, Z=0.355..0.530)
    a.chamfer_box((0.0, +0.01, 0.442), (W - 0.06, D - 0.06, 0.172), cut=0.006, mat="dark", bucket="fine")
    t3.add_recessed_drawer_pull_front(
        a,
        center=(0.0, -D * 0.5 + 0.013, 0.442),
        width=W - 0.064,
        height=0.168,
        thick=0.024,
        front_mat="wood",
        recess_mat="dark",
        pull_mat="brass",
        trim_mat="gunmetal",
    )

    # 3. Honed stone bullnose top slab (Z=0.540..0.568, exact footprint 0.55 x 0.50)
    a.chamfer_box((0.0, 0.0, 0.554), (W, D, 0.028), cut=0.009, mat="stone", bucket="plate")

    # 4. Sculpted Meridian turned ceramic & brass table lamp (Z=0.568..0.880 EXACT!) + compact bedside clock
    _add_sculpted_table_lamp(
        a,
        base_pos=(+0.05, +0.04, 0.568),
        total_h=0.312,
        base_r=0.084,
        shade_r=0.142,
        base_mat="brass",
        column_mat="porcelain",
        shade_mat="emi_warm",
        trim_mat="gunmetal",
    )
    # Compact angled bedside chronometer display + coaster on front-left of tabletop
    t3.add_recessed_mfd_bezel_screen(
        a,
        center=(-0.15, -0.08, 0.608),
        width=0.13,
        height=0.075,
        depth=0.036,
        tile="weather_atmo",
        rot=(-0.22, 0.0, 0.24),
        bezel_mat="gunmetal",
        recess_mat="dark",
    )
    a.cylinder((-0.14, +0.12, 0.573), 0.052, 0.010, mat="brass", segs=18, bucket="smooth")
    _add_turned_ceramic_vessel(a, (-0.14, +0.12, 0.578), radius=0.036, height=0.082, mat="fabric_cool", rim_mat="brass", segs=16)


def build_arch_wardrobe_closet(b: Any) -> None:
    """9. Architectural Residential Wardrobe Closet [1.45, 0.62, 2.20] — Twin paneled doors, 6 hinges, lower drawers."""
    a = _adapter(b, MERIDIAN_WARM_PALETTE)
    W, D, H = 1.45, 0.62, 2.20

    # 1. Grounded leveling feet + recessed dark plinth with brass trim (Z=0.000..0.095)
    _add_leveling_feet(a, (-0.64, 0.0, +0.64), (-0.24, +0.24), foot_h=0.016, radius=0.022)
    a.chamfer_box((0.0, +0.01, 0.052), (W - 0.04, D - 0.04, 0.072), cut=0.010, mat="dark", bucket="mech")
    a.chamfer_box((0.0, +0.01, 0.092), (W - 0.02, D - 0.02, 0.014), cut=0.004, mat="brass", bucket="fine")

    # 2. Full-height wardrobe carcass with subtle chamfered corners & fluted side panels (Z=0.099..2.155)
    a.chamfer_box((0.0, +0.026, 1.127), (W - 0.016, D - 0.056, 2.056), cut=0.016, mat="wood", bucket="plate")
    for sx in (-1.0, 1.0):
        _add_fluted_slat_panel(
            a,
            (sx * (W * 0.5 - 0.008), +0.026, 1.16),
            D - 0.16,
            1.84,
            0.016,
            slats=10,
            facing="-X" if sx < 0 else "+X",
            slat_mat="wood",
            back_mat="dark",
            vertical=True,
        )

    # 3. Two wide lower storage drawers with recessed pulls (Z=0.11..0.55)
    for dz in (0.225, 0.445):
        t3.add_recessed_drawer_pull_front(
            a,
            center=(0.0, -D * 0.5 + 0.032, dz),
            width=W - 0.10,
            height=0.205,
            thick=0.024,
            front_mat="wood",
            recess_mat="dark",
            pull_mat="brass",
            trim_mat="gunmetal",
        )

    # 4. Upper twin shaker-paneled wardrobe doors (Z=0.57..2.12) + 6 brass barrel hinges + long chrome/brass pulls
    door_w = (W - 0.11) * 0.5
    door_h = 1.54
    z_door_mid = 0.57 + door_h * 0.5
    for sx in (-1.0, 1.0):
        dx = sx * (door_w * 0.5 + 0.006)
        dy = -D * 0.5 + 0.038
        # Door outer frame slab
        a.chamfer_box((dx, dy, z_door_mid), (door_w, 0.028, door_h), cut=0.007, mat="wood", bucket="plate", axis="Y")
        # Upper & lower recessed decorative fluted inset panels
        _add_fluted_slat_panel(
            a,
            (dx, dy - 0.010, z_door_mid + 0.28),
            door_w - 0.12,
            0.74,
            0.016,
            slats=9,
            facing="-Y",
            slat_mat="wood_light",
            back_mat="dark",
            vertical=True,
        )
        a.chamfer_box((dx, dy - 0.009, z_door_mid - 0.42), (door_w - 0.12, 0.014, 0.46), cut=0.006, mat="hull", bucket="fine", axis="Y")
        # Brushed-brass perimeter reveal fillet
        a.box((dx, dy - 0.015, z_door_mid - 0.14), (door_w - 0.10, 0.006, 0.014), mat="brass", bucket="fine")
        # Long sculpted vertical door pull bar with twin standoff mounts (flush within -D/2!)
        px = sx * 0.068
        a.cylinder((px, dy - 0.028, z_door_mid - 0.12), 0.009, 0.46, mat="brass", segs=14, bucket="smooth")
        for sz in (-0.20, +0.20):
            a.cylinder((px, dy - 0.016, z_door_mid - 0.12 + sz), 0.007, 0.024, mat="gunmetal", segs=10, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
        # 3 heavy exterior barrel knuckle hinges along outer stile
        for hz in (0.76, 1.34, 1.92):
            t3.add_hinge_knuckle_pin(
                a,
                center=(sx * (W * 0.5 - 0.028), dy - 0.006, hz),
                length=0.095,
                leaf_w=0.032,
                leaf_t=0.007,
                knuckle_r=0.010,
                knuckles=4,
                mat="brass",
                pin_mat="chrome",
            )

    # 5. Subtle smart-wardrobe keypad lock strip + top ventilation louver + stepped cornice (exact Z=2.200)
    t3.add_keypad_access_terminal(
        a,
        center=(+0.075, -D * 0.5 + 0.028, 1.18),
        width=0.085,
        height=0.14,
        depth=0.022,
        housing_mat="gunmetal",
        recess_mat="dark",
        key_mat="brass",
        scan_mat="emi_cyan",
    )
    t3.add_angled_louver_vent_grille(
        a,
        center=(0.0, +D * 0.5 - 0.014, 1.92),
        width=0.92,
        height=0.16,
        depth=0.024,
        blade_count=5,
        rot=(0.0, 0.0, math.pi),
        frame_mat="gunmetal",
        blade_mat="dark",
    )
    a.chamfer_box((0.0, 0.0, 2.178), (W, D, 0.044), cut=0.012, mat="wood", bucket="heavy")
    a.box((0.0, -D * 0.5 + 0.006, 2.162), (W - 0.06, 0.008, 0.010), mat="brass", bucket="fine")


def build_arch_locker_rusted(b: Any) -> None:
    """10. Industrial Dual-Bay Steel Locker [0.95, 0.55, 2.05] — Louver vents, compression latches, hinges & hood."""
    a = _adapter(b, MERIDIAN_GRITTY_PALETTE)
    W, D, H = 0.95, 0.55, 2.05

    # 1. Heavy bolted steel channel base feet resting at exact Z=0.000..0.085
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            fx, fy = sx * (W * 0.5 - 0.055), sy * (D * 0.5 - 0.055)
            a.chamfer_box((fx, fy, 0.010), (0.075, 0.075, 0.020), cut=0.008, mat="rubber", bucket="fine")
            a.chamfer_box((fx, fy, 0.050), (0.055, 0.055, 0.065), cut=0.006, mat="gunmetal", bucket="mech")
    a.chamfer_box((0.0, 0.0, 0.092), (W - 0.02, D - 0.02, 0.026), cut=0.006, mat="gunmetal", bucket="mech")

    # 2. Riveted steel dual-bay cabinet body (Z=0.105..1.965)
    a.chamfer_box((0.0, +0.012, 1.035), (W - 0.016, D - 0.028, 1.860), cut=0.014, mat="rust", bucket="plate")
    for sx in (-1.0, 1.0):
        t3.add_rivet_seam_strip(
            a,
            p0=(sx * (W * 0.5 - 0.010), -0.14, 0.16),
            p1=(sx * (W * 0.5 - 0.010), -0.14, 1.90),
            width=0.028,
            thick=0.005,
            pitch=0.18,
            rivet_r=0.004,
            up=(sx, 0.0, 0.0),
            strip_mat="gunmetal",
            rivet_mat="chrome",
        )
        t3.add_rivet_seam_strip(
            a,
            p0=(sx * (W * 0.5 - 0.010), +0.16, 0.16),
            p1=(sx * (W * 0.5 - 0.010), +0.16, 1.90),
            width=0.028,
            thick=0.005,
            pitch=0.18,
            rivet_r=0.004,
            up=(sx, 0.0, 0.0),
            strip_mat="gunmetal",
            rivet_mat="chrome",
        )
    # Central vertical steel divider mullion & corner hazard band
    a.chamfer_box((0.0, -D * 0.5 + 0.016, 1.035), (0.036, 0.034, 1.84), cut=0.005, mat="gunmetal", bucket="mech")

    # 3. Two full-height recessed steel locker doors with top/bottom 3D louver vents, latches & hinges
    door_w = 0.415
    for sx in (-1.0, 1.0):
        dx = sx * 0.232
        dy = -D * 0.5 + 0.014
        a.chamfer_box((dx, dy, 1.035), (door_w, 0.026, 1.80), cut=0.008, mat="frame", bucket="plate", axis="Y")
        # Upper & lower true 3D angled ventilation louver grilles
        t3.add_angled_louver_vent_grille(
            a,
            center=(dx, dy - 0.008, 1.72),
            width=0.28,
            height=0.22,
            depth=0.024,
            blade_count=6,
            frame_mat="gunmetal",
            blade_mat="dark",
        )
        t3.add_angled_louver_vent_grille(
            a,
            center=(dx, dy - 0.008, 0.34),
            width=0.28,
            height=0.22,
            depth=0.024,
            blade_count=6,
            frame_mat="gunmetal",
            blade_mat="dark",
        )
        # Stamped number badge + hazard identification stripe
        a.chamfer_box((dx, dy - 0.015, 1.52), (0.12, 0.010, 0.055), cut=0.004, mat="hazard", bucket="fine", axis="Y")
        a.box((dx, dy - 0.021, 1.52), (0.088, 0.004, 0.028), mat="dark", bucket="fine")
        # Recessed industrial compression latch + padlock hasp
        t3.add_compression_latch_handle(
            a,
            center=(dx - sx * 0.115, dy - 0.010, 1.04),
            width=0.11,
            height=0.16,
            depth=0.028,
            housing_mat="dark",
            paddle_mat="chrome",
            pin_mat="gunmetal",
        )
        # 3 heavy exterior steel knuckle hinges along outer door edge (tucked flush within W=0.95)
        for hz in (0.32, 1.04, 1.74):
            t3.add_hinge_knuckle_pin(
                a,
                center=(sx * (W * 0.5 - 0.036), dy - 0.006, hz),
                length=0.095,
                leaf_w=0.026,
                leaf_t=0.007,
                knuckle_r=0.010,
                knuckles=4,
                mat="gunmetal",
                pin_mat="chrome",
            )

    # 4. Rear recessed NEMA electrical conduit box + sloped anti-clutter steel roof hood (exact W=0.95, Z=2.050)
    t3.add_cable_gland_junction_box(
        a,
        center=(+0.22, +D * 0.5 - 0.032, 1.62),
        width=0.14,
        height=0.16,
        depth=0.042,
        glands_bottom=2,
        glands_side=0,
        rot=(0.0, 0.0, math.pi),
    )
    # Sloped top dust-cap hood in YZ extruded along X
    hood_yz = [
        (-D * 0.48, 1.965),
        (+D * 0.48, 1.965),
        (+D * 0.48, 2.050),
        (-D * 0.48, 1.998),
    ]
    a.extrude_poly(hood_yz, W - 0.012, axis="X", center=(0.0, 0.0, 0.0), mat="gunmetal", bucket="plate")
    a.box((0.0, -D * 0.48, 1.982), (W - 0.02, 0.014, 0.028), mat="hazard", bucket="fine")


# ===========================================================================
# GROUP 3: CAFE & DINING ENSEMBLES (2)
# ===========================================================================

def build_arch_dining_table_set(b: Any) -> None:
    """11. Dining Table & 4 Tucked Chairs [1.85, 1.10, 0.76] — SmartObject tabletop Z=0.760 m, 4 seats Z=0.455 m."""
    a = _adapter(b, MERIDIAN_WARM_PALETTE)
    W, D, H = 1.85, 1.10, 0.76
    tbl_d = 0.94

    # 1. Architectural splayed steel-and-walnut A-frame trestle legs resting at Z=0.000
    for sx in (-1.0, 1.0):
        tx = sx * 0.68
        _add_leveling_feet(a, (tx,), (-0.37, +0.37), foot_h=0.016, radius=0.022)
        # Floor runner shoe bar
        a.chamfer_box((tx, 0.0, 0.036), (0.068, 0.80, 0.038), cut=0.008, mat="gunmetal", bucket="mech")
        # Splayed A-frame twin struts rising to tabletop saddle
        for sy in (-1.0, 1.0):
            a.beam((tx, sy * 0.34, 0.052), (tx - sx * 0.06, sy * 0.24, 0.708), 0.058, 0.064, mat="wood", bucket="mech")
            a.beam((tx, sy * 0.34, 0.14), (tx, sy * 0.10, 0.44), 0.030, 0.032, mat="gunmetal", bucket="fine")
        # Top bolted saddle plate + brass recessed bolt plate
        a.chamfer_box((tx - sx * 0.05, 0.0, 0.698), (0.095, 0.76, 0.030), cut=0.007, mat="gunmetal", bucket="mech")
        t3.add_recessed_hex_bolt_plate(
            a,
            center=(tx + sx * 0.028, 0.0, 0.36),
            width=0.14,
            height=0.10,
            thick=0.014,
            cols=2,
            rows=2,
            bolt_r=0.007,
            rot=(0.0, sx * math.pi * 0.5, 0.0),
            plate_mat="gunmetal",
            bolt_mat="brass",
        )
    # Central architectural steel stretcher beam linking trestles + brass tie rods
    a.beam((-0.68, 0.0, 0.36), (+0.68, 0.0, 0.36), 0.056, 0.044, mat="gunmetal", bucket="mech")
    for sy in (-0.06, +0.06):
        a.tube((-0.66, sy, 0.36), (+0.66, sy, 0.36), 0.008, mat="brass", segs=10)

    # 2. Bullnose multi-plank inlaid dining tabletop (EXACT top Z=0.760 m, footprint 1.85 x 0.94)
    a.chamfer_box((0.0, 0.0, 0.712), (W - 0.12, tbl_d - 0.12, 0.022), cut=0.012, mat="dark", bucket="mech")
    t3.add_bullnose_slat_bench_deck(
        a,
        center=(0.0, 0.0, 0.736),
        length=W,
        depth=tbl_d,
        thick=0.048,
        slat_count=5,
        slat_mat="wood",
        rail_mat="gunmetal",
        bolt_mat="brass",
        spacer_mat="dark",
    )
    # Flush brushed brass perimeter end-caps & inlaid stone table runner strip (Z=0.760)
    for sx in (-1.0, 1.0):
        a.chamfer_box((sx * (W * 0.5 - 0.014), 0.0, 0.742), (0.028, tbl_d - 0.02, 0.032), cut=0.006, mat="brass", bucket="fine")
    a.box((0.0, 0.0, 0.758), (1.28, 0.24, 0.004), mat="stone", bucket="fine")
    for sx in (-0.42, +0.42):
        for sy in (-0.28, +0.28):
            # Subtle inlaid brass placemat frame rings flush at Z=0.760
            a.box((sx, sy, 0.7585), (0.34, 0.22, 0.003), mat="fabric", bucket="fine")

    # 3. Four sculpted Meridian dining chairs tucked cleanly inside 1.85 x 1.10 x 0.76 bounds!
    # SmartObject chairs at x=±0.46; tucked at y=±0.355 so backrest sits at y=±0.545 (total D=1.095 m, H=0.752 m!)
    chair_specs = (
        (-0.46, -0.355, 0.0, "fabric_warm"),
        (+0.46, -0.355, 0.0, "fabric_warm"),
        (-0.46, +0.355, math.pi, "fabric_cool"),
        (+0.46, +0.355, math.pi, "fabric_cool"),
    )
    for cx, cy, cyaw, cmat in chair_specs:
        _add_sculpted_chair(
            a,
            (cx, cy),
            cyaw,
            seat_w=0.41,
            seat_d=0.36,
            seat_top_z=0.455,
            back_top_z=0.752,
            frame_mat="gunmetal",
            cushion_mat=cmat,
            back_mat="wood",
            brass_mat="brass",
        )


def build_arch_cafe_bistro_table(b: Any) -> None:
    """12. Meridian Cafe Bistro Table & 2 Tucked Chairs [1.10, 1.10, 0.76] — SmartObject tabletop Z=0.760 m."""
    a = _adapter(b, MERIDIAN_WARM_PALETTE)
    W, D, H = 1.10, 1.10, 0.76

    # 1. Cast-iron fluted pedestal column with sculpted 4-claw base & brass glides (Z=0.000..0.718)
    for i in range(4):
        ang = i * math.pi * 0.5 + math.pi * 0.25
        ca, sa = math.cos(ang), math.sin(ang)
        fx, fy = ca * 0.28, sa * 0.28
        a.cylinder((fx, fy, 0.008), 0.022, 0.016, mat="rubber", segs=12, bucket="smooth")
        a.cylinder((fx, fy, 0.024), 0.020, 0.018, mat="brass", segs=12, bucket="smooth")
        claw_pts = [
            Vector((ca * 0.06, sa * 0.06, 0.14)),
            Vector((ca * 0.18, sa * 0.18, 0.08)),
            Vector((fx, fy, 0.032)),
        ]
        a.sweep(claw_pts, radius=0.022, ring_segs=10, mat="gunmetal")
    # Turned central fluted bistro column with brass mid-rings
    col_prof = [
        (0.115, 0.028),
        (0.105, 0.085),
        (0.068, 0.155),
        (0.044, 0.220),
        (0.042, 0.580),
        (0.062, 0.640),
        (0.092, 0.695),
    ]
    a.lathe(col_prof, center=(0.0, 0.0, 0.0), segs=26, mat="gunmetal", bucket="smooth", closed=False)
    for rz in (0.16, 0.42, 0.64):
        a.ring((0.0, 0.0, rz), 0.056, 0.040, 0.018, mat="brass", segs=20, bucket="fine")
    # 8 radial cast-iron decorative pedestal flutes + 4 under-table architectural bracket gussets
    for i in range(8):
        ang = 2.0 * math.pi * i / 8.0
        a.cylinder((math.cos(ang) * 0.044, math.sin(ang) * 0.044, 0.40), 0.007, 0.42, mat="brass", segs=8, bucket="smooth")
    for i in range(4):
        ang = i * math.pi * 0.5
        t3.add_gusset_bracket_rib(
            a,
            center=(math.cos(ang) * 0.06, math.sin(ang) * 0.06, 0.61),
            length=0.20,
            height=0.14,
            thick=0.016,
            flange_w=0.038,
            lightening_holes=1,
            rot=(0.0, 0.0, ang),
            mat="gunmetal",
            flange_mat="brass",
            bolt_mat="chrome",
        )
    # Footrest brass ring around pedestal base + 4 radial footrest spokes
    a.torus((0.0, 0.0, 0.18), 0.19, 0.010, mat="brass", major_segs=28, minor_segs=10)
    for i in range(4):
        ang = i * math.pi * 0.5
        a.tube((0.0, 0.0, 0.18), (math.cos(ang) * 0.19, math.sin(ang) * 0.19, 0.18), 0.008, mat="gunmetal", segs=10)
    # Bolted cast spider tabletop mounting plate
    a.chamfer_box((0.0, 0.0, 0.706), (0.38, 0.38, 0.022), cut=0.045, mat="gunmetal", bucket="mech")
    for sx in (-0.13, +0.13):
        for sy in (-0.13, +0.13):
            a.hex_bolt_raw((sx, sy, 0.695), rot=(math.pi, 0.0, 0.0), radius=0.009, height=0.008, mat="chrome", washer_mat="dark")

    # 2. Circular travertine/marble bistro tabletop with riveted brass perimeter band (EXACT Z=0.760 m)
    tbl_r = 0.43
    a.cylinder((0.0, 0.0, 0.736), tbl_r - 0.008, 0.042, mat="stone", segs=36, bucket="smooth")
    a.ring((0.0, 0.0, 0.736), tbl_r, tbl_r - 0.012, 0.040, mat="brass", segs=36, bucket="mech")
    # 12 micro brass rivets around outer perimeter band
    for i in range(12):
        ang = 2.0 * math.pi * i / 12.0
        a.sphere((math.cos(ang) * (tbl_r + 0.002), math.sin(ang) * (tbl_r + 0.002), 0.736), 0.005, mat="chrome", u_segs=8, v_segs=6)
    # Flush inlaid circular dark-wood centerpiece coaster disk + warm recessed micro-lantern glow ring + saucers (Z <= 0.760)
    a.cylinder((0.0, 0.0, 0.757), 0.14, 0.005, mat="wood", segs=24, bucket="smooth")
    a.ring((0.0, 0.0, 0.758), 0.068, 0.050, 0.004, mat="emi_warm", segs=20, bucket="raw")
    for sx in (-0.24, +0.24):
        a.ring((sx, +0.06, 0.758), 0.064, 0.046, 0.004, mat="porcelain", segs=20, bucket="fine")
        a.cylinder((sx, +0.06, 0.757), 0.046, 0.003, mat="brass", segs=18, bucket="smooth")
    # Plus 2 tucked bistro chairs along -X and +X (facing inward toward X=0, matching SmartObject chair_west / chair_east!)
    _add_sculpted_chair(
        a,
        (-0.355, 0.0),
        -math.pi * 0.5,  # faces +X
        seat_w=0.40,
        seat_d=0.35,
        seat_top_z=0.455,
        back_top_z=0.752,
        frame_mat="gunmetal",
        cushion_mat="fabric_warm",
        back_mat="wood",
        brass_mat="brass",
    )
    _add_sculpted_chair(
        a,
        (+0.355, 0.0),
        +math.pi * 0.5,  # faces -X
        seat_w=0.40,
        seat_d=0.35,
        seat_top_z=0.455,
        back_top_z=0.752,
        frame_mat="gunmetal",
        cushion_mat="fabric_warm",
        back_mat="wood",
        brass_mat="brass",
    )
    # Low curved perimeter cafe floor mat border disc (Z=0.000..0.008, R=0.548 -> exact 1.10 x 1.10 m footprint!)
    a.ring((0.0, 0.0, 0.004), 0.548, 0.520, 0.008, mat="brass", segs=40, bucket="fine")
    a.cylinder((0.0, 0.0, 0.003), 0.520, 0.006, mat="ceramic", segs=40, bucket="smooth")


# ===========================================================================
# GROUP 4: RESTROOM & BATH FIXTURES (4 — 100% OPAQUE NANITE-NATIVE!)
# ===========================================================================

def build_arch_bath_toilet_modern(b: Any) -> None:
    """13. Modern Meridian Ceramic Toilet + Tissue Stand [0.65, 0.78, 0.90] — Porcelain, chrome valve & hose."""
    a = _adapter(b, MERIDIAN_BATH_PALETTE)
    W, D, H = 0.65, 0.78, 0.90

    # 1. Sculpted one-piece porcelain toilet assembly centered slightly -X to balance side stand
    _add_sculpted_toilet_assembly(
        a,
        center_xy=(-0.055, +0.02),
        with_tank=True,
        tank_top_z=0.885,
        porcelain_mat="porcelain",
        chrome_mat="chrome",
        accent_mat="gunmetal",
    )
    # Rear architectural tile wet-wall backing plate & recessed chrome plumbing access plates (+Y back edge at +0.388)
    a.chamfer_box((-0.02, +0.374, 0.44), (0.58, 0.030, 0.88), cut=0.008, mat="tile_dark", bucket="plate")
    for sx in (-0.21, +0.18):
        t3.add_recessed_hex_bolt_plate(
            a,
            center=(sx, +0.354, 0.72),
            width=0.12,
            height=0.10,
            thick=0.012,
            cols=2,
            rows=2,
            bolt_r=0.006,
            rot=(math.pi * 0.5, 0.0, 0.0),
            plate_mat="chrome",
            bolt_mat="gunmetal",
        )
    # Rear chrome sanitary drain manifold + warm under-rim floor courtesy glow bar
    t3.add_flanged_pipe_elbow_manifold(
        a,
        center=(-0.055, +0.26, 0.14),
        pipe_r=0.036,
        bend_r=0.085,
        rot=(0.0, 0.0, math.pi),
        pipe_mat="chrome",
        flange_mat="gunmetal",
    )
    a.box((-0.02, +0.352, 0.045), (0.52, 0.012, 0.014), mat="emi_warm", bucket="raw")

    # 2. Free-standing brushed chrome tissue-roll holder & brush caddy on +X side (exact W=0.65, D=0.78, H=0.90)
    sx = +0.245
    sy = -0.06
    a.cylinder((sx, sy, 0.008), 0.080, 0.016, mat="rubber", segs=20, bucket="smooth")
    a.cylinder((sx, sy, 0.024), 0.076, 0.018, mat="chrome", segs=22, bucket="smooth", r_top=0.068)
    a.cylinder((sx, sy, 0.345), 0.014, 0.62, mat="chrome", segs=16, bucket="smooth")
    # Decorative top finial & curved chrome splash hood over tissue roll
    a.sphere((sx, sy, 0.665), 0.018, mat="chrome", u_segs=12, v_segs=8)
    a.chamfer_box((sx - 0.02, sy - 0.08, 0.702), (0.095, 0.125, 0.014), cut=0.005, mat="chrome", bucket="fine")
    # Horizontal cantilevered tissue spindle + porcelain tissue roll cylinder
    a.cylinder((sx - 0.02, sy - 0.07, 0.64), 0.010, 0.14, mat="chrome", segs=12, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    a.cylinder((sx - 0.02, sy - 0.08, 0.64), 0.052, 0.11, mat="porcelain", segs=20, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    a.cylinder((sx - 0.02, sy - 0.08, 0.64), 0.018, 0.114, mat="dark", segs=14, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    # Rear chrome sanitary brush canister on same base plate + spare roll ring
    a.cylinder((sx, sy + 0.03, 0.16), 0.048, 0.28, mat="gunmetal", segs=18, bucket="smooth")
    a.ring((sx, sy + 0.03, 0.302), 0.050, 0.036, 0.014, mat="chrome", segs=18, bucket="fine")
    a.cylinder((sx, sy + 0.03, 0.35), 0.010, 0.12, mat="chrome", segs=10, bucket="smooth")
    # Subtle front floor bath-mat bevel strip bringing -Y extent cleanly to -0.388 (total D=0.778 m)
    a.chamfer_box((-0.055, -0.355, 0.008), (0.50, 0.066, 0.016), cut=0.006, mat="fabric_cool", bucket="fine")


def build_arch_bath_shower_glass(b: Any) -> None:
    """14. Architectural Walk-In Rain Shower Enclosure [1.15, 1.15, 2.15] — 100% OPAQUE louvers & chrome (ZERO glass!)."""
    a = _adapter(b, MERIDIAN_BATH_PALETTE)
    W, D, H = 1.15, 1.15, 2.15

    # 1. Anti-slip porcelain shower tray pan (Z=0.000..0.118) with perimeter curb & linear stainless drain trench
    a.chamfer_box((0.0, 0.0, 0.056), (W, D, 0.112), cut=0.016, mat="porcelain", bucket="heavy")
    # Raised perimeter water-containment curb rim
    for sy in (-1.0, 1.0):
        a.chamfer_box((0.0, sy * (D * 0.5 - 0.036), 0.116), (W - 0.012, 0.072, 0.028), cut=0.008, mat="porcelain", bucket="plate")
    for sx in (-1.0, 1.0):
        a.chamfer_box((sx * (W * 0.5 - 0.036), 0.0, 0.116), (0.072, D - 0.14, 0.028), cut=0.008, mat="porcelain", bucket="plate")
    # Recessed dark anti-slip tile floor deck + linear 3D grated stainless trench drain
    a.box((0.0, 0.0, 0.112), (W - 0.16, D - 0.16, 0.008), mat="tile_dark", bucket="fine")
    t3.add_grated_trench_frame(
        a,
        center=(0.0, +0.34, 0.106),
        length=0.78,
        width=0.12,
        depth=0.028,
        bar_pitch=0.038,
        frame_mat="chrome",
        grate_mat="grate",
        trough_mat="dark",
        bolt_mat="chrome",
    )

    # 2. Brushed-chrome & gunmetal architectural corner frame posts + top header stabilization bar (Z=0.118..2.150)
    post_coords = ((-0.54, -0.54), (-0.54, +0.54), (+0.54, +0.54), (+0.54, -0.54))
    for px, py in post_coords:
        a.chamfer_box((px, py, 1.13), (0.052, 0.052, 2.01), cut=0.008, mat="gunmetal", bucket="mech")
        a.chamfer_box((px, py, 2.138), (0.058, 0.058, 0.024), cut=0.006, mat="chrome", bucket="fine")
    # Overhead perimeter stabilization header beams at Z=2.125
    a.chamfer_box((0.0, -0.54, 2.125), (W - 0.02, 0.054, 0.048), cut=0.008, mat="chrome", bucket="mech")
    a.chamfer_box((-0.54, 0.0, 2.125), (0.054, D - 0.02, 0.048), cut=0.008, mat="chrome", bucket="mech")
    a.chamfer_box((0.0, +0.54, 2.125), (W - 0.02, 0.054, 0.048), cut=0.008, mat="gunmetal", bucket="mech")
    a.chamfer_box((+0.54, 0.0, 2.125), (0.054, D - 0.02, 0.048), cut=0.008, mat="gunmetal", bucket="mech")

    # 3. 100% OPAQUE architectural fluted ceramic & brushed-chrome privacy screen walls (ZERO translucent glass!)
    # -X side privacy screen: vertical architectural slatted mullions + mid privacy band
    for i in range(9):
        ly = -0.44 + i * 0.11
        a.chamfer_box((-0.54, ly, 1.12), (0.026, 0.054, 1.94), cut=0.006, mat="porcelain" if i % 2 == 0 else "hull", bucket="plate")
    for rz in (0.48, 1.12, 1.76):
        a.box((-0.54, 0.0, rz), (0.036, D - 0.12, 0.024), mat="chrome", bucket="fine")
    # -Y front return screen on left half + pivoting open-frame chrome entry door on right half
    for i in range(4):
        lx = -0.44 + i * 0.11
        a.chamfer_box((lx, -0.54, 1.12), (0.054, 0.026, 1.94), cut=0.006, mat="porcelain" if i % 2 == 0 else "hull", bucket="plate")
    a.chamfer_box((-0.04, -0.54, 1.12), (0.042, 0.046, 1.96), cut=0.006, mat="chrome", bucket="mech")
    # Entry door towel bar handle + 3 heavy chrome shower hinges (NO glass pane — clean architectural spa threshold!)
    for hz in (0.42, 1.12, 1.82):
        t3.add_hinge_knuckle_pin(
            a,
            center=(+0.515, -0.54, hz),
            length=0.085,
            leaf_w=0.034,
            leaf_t=0.008,
            knuckle_r=0.011,
            knuckles=3,
            mat="chrome",
            pin_mat="gunmetal",
        )
    a.cylinder((+0.12, -0.562, 1.06), 0.011, 0.42, mat="chrome", segs=14, bucket="smooth")
    for sz in (-0.18, +0.18):
        a.cylinder((+0.12, -0.545, 1.06 + sz), 0.009, 0.036, mat="chrome", segs=10, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))

    # 4. Plumbing wet-wall column (+Y), thermostatic mixer, braided wand hose & overhead rainfall showerhead!
    # Vertical architectural dark-slate tile wet-wall backing panel (+Y)
    a.chamfer_box((0.0, +0.525, 1.12), (W - 0.12, 0.036, 1.96), cut=0.008, mat="tile_dark", bucket="plate")
    # Recessed tiled shampoo & amenity wall niche with warm LED wash
    a.chamfer_box((-0.30, +0.505, 1.24), (0.32, 0.068, 0.36), cut=0.008, mat="gunmetal", bucket="mech")
    a.box((-0.30, +0.492, 1.39), (0.28, 0.016, 0.010), mat="emi_warm", bucket="raw")
    _add_turned_ceramic_vessel(a, (-0.37, +0.485, 1.08), radius=0.032, height=0.16, mat="porcelain", rim_mat="chrome", segs=14)
    _add_turned_ceramic_vessel(a, (-0.23, +0.485, 1.08), radius=0.028, height=0.14, mat="fabric_cool", rim_mat="chrome", segs=14)
    # Exposed brushed-chrome shower riser column + thermostatic rotary valves
    a.cylinder((+0.10, +0.46, 1.44), 0.018, 1.22, mat="chrome", segs=16, bucket="smooth")
    t3.add_flanged_pipe_elbow_manifold(
        a,
        center=(+0.10, +0.46, 2.02),
        pipe_r=0.018,
        bend_r=0.09,
        rot=(0.0, 0.0, math.pi),
        pipe_mat="chrome",
        flange_mat="gunmetal",
    )
    # Overhead 0.28 m square rainfall showerhead with 25 micro-nozzles
    a.chamfer_box((+0.10, +0.20, 2.00), (0.28, 0.28, 0.026), cut=0.012, mat="chrome", bucket="mech")
    for nx in range(5):
        for ny in range(5):
            a.cylinder((+0.10 - 0.09 + nx * 0.045, +0.20 - 0.09 + ny * 0.045, 1.982), 0.005, 0.010, mat="rubber", segs=8, bucket="smooth")
    # Thermostatic mixer bar + twin rotary diverter knobs + braided chrome handheld wand
    a.chamfer_box((+0.10, +0.47, 1.06), (0.30, 0.068, 0.076), cut=0.012, mat="chrome", bucket="mech")
    for sx in (-0.11, +0.11):
        t3.add_rotary_handwheel_valve(
            a,
            center=(+0.10 + sx, +0.42, 1.06),
            radius=0.034,
            stem_h=0.032,
            spokes=4,
            rot=(math.pi * 0.5, 0.0, 0.0),
            wheel_mat="chrome",
            body_mat="gunmetal",
        )
    t3.add_braided_hose_loom(
        a,
        p0=(+0.20, +0.45, 1.02),
        p1=(+0.34, +0.42, 0.72),
        p2=(+0.38, +0.42, 0.96),
        p3=(+0.34, +0.45, 1.32),
        radius=0.009,
        strands=1,
        hose_mat="chrome",
        clamp_mat="gunmetal",
    )
    a.cylinder((+0.34, +0.44, 1.40), 0.016, 0.16, mat="chrome", segs=14, bucket="smooth", rot=(0.24, 0.0, 0.0))
    # Compact slatted teak fold-down spa shower bench along +X wall
    t3.add_bullnose_slat_bench_deck(
        a,
        center=(+0.38, +0.16, 0.46),
        length=0.52,
        depth=0.28,
        thick=0.044,
        slat_count=4,
        rot=(0.0, 0.0, math.pi * 0.5),
        slat_mat="wood",
        rail_mat="chrome",
        bolt_mat="chrome",
    )


def build_arch_restroom_vanity(b: Any) -> None:
    """15. Architectural Restroom Vanity, Basin & Mirror [1.50, 0.58, 1.95] — Opaque chrome mirror (ZERO glass!)."""
    a = _adapter(b, MERIDIAN_BATH_PALETTE)
    W, D, H = 1.50, 0.58, 1.95

    # 1. Four brushed-brass vanity legs with grounded leveling pads (Z=0.000..0.145) + lower slatted towel shelf
    _add_leveling_feet(a, (-0.68, +0.68), (-0.23, +0.23), foot_h=0.016, radius=0.020)
    for sx in (-0.68, +0.68):
        for sy in (-0.23, +0.23):
            a.cylinder((sx, sy, 0.080), 0.018, 0.130, mat="brass", segs=14, bucket="smooth")
    t3.add_bullnose_slat_bench_deck(
        a,
        center=(0.0, 0.0, 0.158),
        length=W - 0.10,
        depth=D - 0.10,
        thick=0.036,
        slat_count=4,
        slat_mat="wood",
        rail_mat="gunmetal",
        bolt_mat="brass",
    )

    # 2. Floating-look architectural vanity cabinet (Z=0.26..0.78) with fluted center doors & side recessed drawers
    a.chamfer_box((0.0, +0.012, 0.520), (W - 0.04, D - 0.04, 0.520), cut=0.012, mat="wood", bucket="plate")
    # Center twin fluted under-sink doors
    for sx in (-1.0, 1.0):
        _add_fluted_slat_panel(
            a,
            (sx * 0.165, -D * 0.5 + 0.018, 0.520),
            0.31,
            0.46,
            0.022,
            slats=7,
            facing="-Y",
            slat_mat="wood",
            back_mat="dark",
            vertical=True,
        )
        a.cylinder((sx * 0.04, -D * 0.5 - 0.002, 0.56), 0.008, 0.18, mat="brass", segs=10, bucket="smooth")
    # Left & right 2-drawer stacks with recessed pulls
    for sx in (-0.52, +0.52):
        for dz in (0.395, 0.640):
            t3.add_recessed_drawer_pull_front(
                a,
                center=(sx, -D * 0.5 + 0.016, dz),
                width=0.38,
                height=0.225,
                thick=0.024,
                front_mat="wood",
                recess_mat="dark",
                pull_mat="brass",
                trim_mat="gunmetal",
            )
    # Visible under-vanity chrome P-trap pipe & braided supply hoses (between shelf & cabinet)
    t3.add_flanged_pipe_elbow_manifold(
        a,
        center=(0.0, +0.10, 0.22),
        pipe_r=0.020,
        bend_r=0.065,
        rot=(0.0, 0.0, math.pi),
        pipe_mat="chrome",
        flange_mat="gunmetal",
    )
    t3.add_braided_hose_loom(
        a,
        p0=(-0.10, +0.16, 0.28),
        p1=(-0.12, +0.22, 0.21),
        p2=(-0.14, +0.24, 0.18),
        p3=(-0.12, +0.26, 0.18),
        radius=0.009,
        strands=2,
        hose_mat="chrome",
        clamp_mat="brass",
    )

    # 3. Beveled honed stone vanity countertop (1.50 x 0.58, Z=0.78..0.842) + backsplash + ceramic basin & faucet
    a.chamfer_box((0.0, 0.0, 0.810), (W, D, 0.060), cut=0.012, mat="stone", bucket="heavy")
    a.chamfer_box((0.0, +D * 0.5 - 0.018, 0.895), (W - 0.01, 0.034, 0.110), cut=0.006, mat="stone", bucket="plate")
    # Sculpted semi-recessed oval porcelain washbasin + chrome drain strainer
    basin_prof = [
        (0.18, 0.825),
        (0.24, 0.855),
        (0.26, 0.905),
        (0.24, 0.915),
        (0.21, 0.865),
        (0.14, 0.836),
    ]
    a.lathe(basin_prof, center=(0.0, -0.02, 0.0), segs=28, mat="porcelain", bucket="smooth", closed=False)
    a.ring((0.0, -0.02, 0.838), 0.034, 0.016, 0.010, mat="chrome", segs=18, bucket="fine")
    # Swept gooseneck brushed-chrome faucet + hot/cold knurled levers + soap pump + ceramic cup
    spout_pts = [
        Vector((0.0, +0.19, 0.84)),
        Vector((0.0, +0.19, 1.02)),
        Vector((0.0, +0.14, 1.08)),
        Vector((0.0, +0.06, 1.06)),
        Vector((0.0, +0.03, 1.00)),
    ]
    a.sweep(spout_pts, radius=0.014, ring_segs=12, mat="chrome")
    a.cylinder((0.0, +0.19, 0.852), 0.028, 0.024, mat="chrome", segs=16, bucket="smooth")
    for sx in (-0.10, +0.10):
        a.cylinder((sx, +0.19, 0.865), 0.022, 0.048, mat="chrome", segs=16, bucket="smooth")
        a.box((sx, +0.165, 0.885), (0.012, 0.056, 0.010), mat="brass", bucket="fine")
    _add_turned_ceramic_vessel(a, (+0.48, +0.04, 0.840), radius=0.046, height=0.14, mat="porcelain", rim_mat="brass", segs=16)
    _add_turned_ceramic_vessel(a, (-0.48, +0.04, 0.840), radius=0.042, height=0.11, mat="fabric_cool", rim_mat="chrome", segs=16)

    # 4. Wall-mounted backlit opaque chrome mirror & top architectural luminaire bar (Z=1.04..1.950 EXACT!)
    # Warm indirect wall-wash halo behind mirror
    a.box((0.0, +D * 0.5 - 0.022, 1.46), (1.38, 0.014, 0.82), mat="emi_warm", bucket="raw")
    # Chamfered anodized bronze/gunmetal mirror bezel frame + 100% OPAQUE mirror chrome plate (ZERO glass!)
    a.chamfer_box((0.0, +D * 0.5 - 0.042, 1.46), (1.36, 0.034, 0.80), cut=0.014, mat="gunmetal", bucket="mech", axis="Y")
    a.box((0.0, +D * 0.5 - 0.058, 1.46), (1.28, 0.008, 0.72), mat="mirror", bucket="smooth")
    # Top architectural vanity light bar at Z=1.92..1.950
    a.chamfer_box((0.0, +D * 0.5 - 0.055, 1.922), (1.24, 0.072, 0.056), cut=0.010, mat="gunmetal", bucket="mech")
    a.box((0.0, +D * 0.5 - 0.068, 1.894), (1.16, 0.042, 0.014), mat="emi_warm", bucket="raw")
    for sx in (-0.54, +0.54):
        a.hex_bolt_raw((sx, +D * 0.5 - 0.092, 1.922), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.008, height=0.007, mat="brass", washer_mat="dark")


def build_arch_restroom_stall(b: Any) -> None:
    """16. Commercial Meridian Restroom Partition Stall [1.15, 1.35, 2.15] — Partitions, door, latch & flushometer toilet."""
    a = _adapter(b, MERIDIAN_BATH_PALETTE)
    W, D, H = 1.15, 1.35, 2.15

    # 1. Six floor-anchored brushed chrome pedestal shoes (Z=0.000..0.22) supporting side pilasters
    pilaster_ys = (-0.64, 0.0, +0.62)
    for sx in (-1.0, 1.0):
        px = sx * (W * 0.5 - 0.032)
        for py in pilaster_ys:
            t3.add_machined_anchor_flange(
                a,
                center=(px, py, 0.0),
                outer_r=0.042,
                inner_r=0.022,
                height=0.020,
                bolt_count=4,
                gusset_count=2,
                mat="chrome",
                bolt_mat="gunmetal",
                gasket_mat="rubber",
            )
            a.cylinder((px, py, 0.115), 0.022, 0.21, mat="chrome", segs=14, bucket="smooth")
        # Privacy side partition panel (Z=0.22..2.04) with shadow reveals & stainless wall mounting brackets
        a.chamfer_box((px, 0.0, 1.13), (0.048, D - 0.04, 1.82), cut=0.010, mat="hull", bucket="plate")
        for rz in (0.48, 1.13, 1.78):
            a.box((px - sx * 0.025, 0.0, rz), (0.006, D - 0.12, 0.014), mat="dark", bucket="fine")
            # Rear wall U-bracket with hex bolts
            a.chamfer_box((px, +D * 0.5 - 0.022, rz), (0.068, 0.044, 0.072), cut=0.006, mat="chrome", bucket="fine")
        # Front vertical steel pilaster stile (Z=0.018..2.08)
        a.chamfer_box((px - sx * 0.085, -D * 0.5 + 0.028, 1.05), (0.145, 0.052, 2.06), cut=0.008, mat="gunmetal", bucket="mech")

    # 2. Continuous overhead anti-rack extruded steel headrail brace (exact top Z=2.150)
    a.chamfer_box((0.0, -D * 0.5 + 0.028, 2.118), (W, 0.064, 0.064), cut=0.010, mat="chrome", bucket="mech")
    for sx in (-1.0, 1.0):
        px = sx * (W * 0.5 - 0.032)
        a.chamfer_box((px, 0.0, 2.118), (0.062, D, 0.060), cut=0.010, mat="chrome", bucket="mech")
    a.chamfer_box((0.0, +D * 0.5 - 0.028, 2.118), (W - 0.08, 0.056, 0.056), cut=0.008, mat="gunmetal", bucket="mech")

    # 3. Front commercial stall privacy door (-Y) with 3 gravity knuckle hinges, slide-bolt latch & occupied indicator
    door_y = -D * 0.5 + 0.028
    door_w = W - 0.36
    a.chamfer_box((0.0, door_y, 1.13), (door_w, 0.040, 1.78), cut=0.010, mat="frame", bucket="plate", axis="Y")
    # Decorative recessed bevel face panel + kickplate
    a.chamfer_box((0.0, door_y - 0.020, 0.36), (door_w - 0.04, 0.008, 0.24), cut=0.004, mat="chrome", bucket="fine", axis="Y")
    for hz in (0.44, 1.13, 1.82):
        t3.add_hinge_knuckle_pin(
            a,
            center=(-door_w * 0.5 - 0.008, door_y - 0.016, hz),
            length=0.095,
            leaf_w=0.036,
            leaf_t=0.008,
            knuckle_r=0.012,
            knuckles=4,
            mat="chrome",
            pin_mat="gunmetal",
        )
    # Exterior occupied/vacant slide latch bezel + interior lock & coat hook
    t3.add_compression_latch_handle(
        a,
        center=(+door_w * 0.5 - 0.085, door_y - 0.018, 1.08),
        width=0.10,
        height=0.14,
        depth=0.026,
        housing_mat="dark",
        paddle_mat="chrome",
        pin_mat="gunmetal",
    )
    a.box((+door_w * 0.5 - 0.085, door_y - 0.032, 1.18), (0.044, 0.010, 0.022), mat="emi_cyan", bucket="raw")
    # Interior stainless coat hook & rubber door bumper
    a.cylinder((0.0, door_y + 0.045, 1.62), 0.014, 0.055, mat="chrome", segs=12, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    a.sphere((0.0, door_y + 0.075, 1.635), 0.016, mat="rubber", u_segs=10, v_segs=6)

    # 4. Complete commercial porcelain toilet with chrome flushometer + side dual-roll tissue dispenser inside stall!
    _add_sculpted_toilet_assembly(
        a,
        center_xy=(0.0, +0.34),
        with_tank=False,
        porcelain_mat="porcelain",
        chrome_mat="chrome",
        accent_mat="gunmetal",
    )
    # Interior wall-mounted dual-roll stainless tissue dispenser on +X side panel
    a.chamfer_box((+W * 0.5 - 0.11, +0.18, 0.72), (0.11, 0.34, 0.18), cut=0.014, mat="chrome", bucket="mech")
    a.box((+W * 0.5 - 0.166, +0.18, 0.72), (0.008, 0.24, 0.038), mat="dark", bucket="fine")
    # Horizontal stainless ADA grab rail mounted along -X interior partition
    a.tube((-W * 0.5 + 0.11, -0.14, 0.84), (-W * 0.5 + 0.11, +0.52, 0.84), 0.018, mat="chrome", segs=14)
    for gy in (-0.14, +0.52):
        a.cylinder((-W * 0.5 + 0.078, gy, 0.84), 0.032, 0.065, mat="chrome", segs=14, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))


# ---------------------------------------------------------------------------
# Public Builder Registry (`part_id -> builder_fn`)
# ---------------------------------------------------------------------------

ARCH_MERIDIAN_BUILDERS: dict[str, Callable[[Any], None]] = {
    "arch_exec_desk_walnut":      build_arch_exec_desk_walnut,
    "arch_cluttered_desk_gritty": build_arch_cluttered_desk_gritty,
    "arch_bookshelf_tall":        build_arch_bookshelf_tall,
    "arch_filing_cabinet":        build_arch_filing_cabinet,
    "arch_credenza_low":          build_arch_credenza_low,
    "arch_bed_double":            build_arch_bed_double,
    "arch_bunk_metal_tenement":   build_arch_bunk_metal_tenement,
    "arch_nightstand_lamp":       build_arch_nightstand_lamp,
    "arch_wardrobe_closet":       build_arch_wardrobe_closet,
    "arch_locker_rusted":         build_arch_locker_rusted,
    "arch_dining_table_set":      build_arch_dining_table_set,
    "arch_cafe_bistro_table":     build_arch_cafe_bistro_table,
    "arch_bath_toilet_modern":    build_arch_bath_toilet_modern,
    "arch_bath_shower_glass":     build_arch_bath_shower_glass,
    "arch_restroom_vanity":       build_arch_restroom_vanity,
    "arch_restroom_stall":        build_arch_restroom_stall,
}


def build_arch_meridian_part(
    part_id: str,
    builder: Any | None = None,
    *,
    theme: str = "interior_clean",
) -> Any:
    """Builds a single Meridian `arch_*` part on the supplied builder (or creates a live `MicroBuilder` in Blender)."""
    if part_id not in ARCH_MERIDIAN_BUILDERS:
        raise KeyError(f"Unknown Meridian arch_* part_id '{part_id}'. Valid: {sorted(ARCH_MERIDIAN_BUILDERS)}")
    fn = ARCH_MERIDIAN_BUILDERS[part_id]
    if builder is not None:
        fn(builder)
        return builder
    from loc_kit import micro_kit as mk

    mb = mk.MicroBuilder(part_id)
    fn(mb)
    mats = mk.build_theme_materials(theme)
    return mb.finish(mats)


__all__ = [
    "ARCH_MERIDIAN_BUILDERS",
    "ARCH_MERIDIAN_TARGET_BOUNDS_M",
    "MERIDIAN_BATH_PALETTE",
    "MERIDIAN_GRITTY_PALETTE",
    "MERIDIAN_WARM_PALETTE",
    "build_arch_meridian_part",
    *[fn.__name__ for fn in ARCH_MERIDIAN_BUILDERS.values()],
]
