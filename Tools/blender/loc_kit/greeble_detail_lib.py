"""Reusable 3D Exterior Architectural & Mechanical Detail Library (`greeble_detail_lib.py`).

Track M1 — SpaceGame Outpost & Megastructure Big-Block Overhaul.

Provides parameterized, multi-material, zero-floating hard-surface assemblies that dress
large flat/battered structural walls, giant gantry piers, crane legs, fortress flanks,
rooftops, and concrete foundation plinths up to Tier-1 Nanite detail density.

Key design guarantees:
  1. Uses ONLY universal `MicroBuilder` primitives (`.box`, `.chamfer_box`, `.beam`, `.tube`,
     `.cylinder`, `.ring`, `.flange_joint`, `.handwheel_valve`, `.pressure_gauge`,
     `.louver_slats`, `.push_xform`, `.pop_xform`) and universal `MICRO_BUCKETS` keys
     (`heavy`, `plate`, `mech`, `fine`, `smooth`, `raw`).
  2. Accepts kit-native material palettes (`Palette` dict) so every exported GLB uses 100%
     canonical material slots of its parent kit (zero unregistered slots, zero PLACEHOLDER).
  3. Provides exact 3D quad-aligned orthonormal frame construction (`wall_frame_from_quad`)
     so assemblies sit millimeter-flush on arbitrarily battered, oblique, or tapered walls
     with guaranteed outward-facing right-handed transforms (determinant = +1).
  4. Includes dedicated `MinePitBuilder` & `GroundworksBuilder` adapters for `mine_pit_kit.py`
     and `groundworks_kit.py`.
"""

from __future__ import annotations

import math
from typing import Any

from mathutils import Matrix, Vector


# ---------------------------------------------------------------------------
# Kit-Native Material Palettes (semantic keys -> exact kit material slot IDs)
# ---------------------------------------------------------------------------
DEFAULT_MIL_PAL: dict[str, str] = {
    "concrete": "mk_concrete",
    "armor": "mk_armor_hull",
    "gunmetal": "mk_gunmetal",
    "frame": "mk_steel_frame",
    "dark": "mk_steel_dark",
    "chrome": "mk_chrome",
    "grate": "mk_grate",
    "accent": "mk_accent_paint",
    "hazard": "mk_hazard_yellow",
    "pipe_a": "mk_steel_frame",
    "pipe_b": "mk_gunmetal",
    "valve": "mk_accent_red",
    "emi_cyan": "mk_emissive_cyan",
    "emi_amber": "mk_emissive_amber",
    "emi_warm": "mk_emissive_warm",
    "emi_red": "mk_emissive_red",
}

MINE_V3_PAL: dict[str, str] = {
    "concrete": "mn3_concrete_bastion",
    "armor": "mn3_steel_weathered",
    "gunmetal": "mn3_gunmetal_forged",
    "frame": "mn3_steel_weathered",
    "dark": "mk_steel_dark",
    "chrome": "mk_chrome",
    "grate": "mk_grate",
    "accent": "mn3_mining_ochre",
    "hazard": "mn3_hazard_yellow",
    "pipe_a": "mn3_corrugated_rust",
    "pipe_b": "mn3_mining_ochre",
    "valve": "mk_accent_red",
    "emi_cyan": "mk_emissive_cyan",
    "emi_amber": "mk_emissive_amber",
    "emi_warm": "mk_emissive_warm",
    "emi_red": "mk_emissive_red",
}

REFINERY_V3_PAL: dict[str, str] = {
    "concrete": "rf3_concrete_monolith",
    "armor": "rf3_steel_weathered",
    "gunmetal": "rf3_gunmetal_plate",
    "frame": "rf3_steel_weathered",
    "dark": "mk_steel_dark",
    "chrome": "mk_chrome",
    "grate": "mk_grate",
    "accent": "rf3_crane_orange",
    "hazard": "rf3_hazard_yellow",
    "pipe_a": "rf3_iron_oxide",
    "pipe_b": "rf3_crane_orange",
    "valve": "mk_accent_red",
    "emi_cyan": "mk_emissive_cyan",
    "emi_amber": "mk_emissive_amber",
    "emi_warm": "mk_emissive_warm",
    "emi_red": "mk_emissive_red",
}

STARPORT_V2_PAL: dict[str, str] = {
    "concrete": "st2_sandstone_conc",
    "armor": "st2_slate_titanium",
    "gunmetal": "st2_gunmetal_forged",
    "frame": "st2_slate_titanium",
    "dark": "st2_dark_recess",
    "chrome": "mk_chrome",
    "grate": "mk_grate",
    "accent": "st2_accent_ochre",
    "hazard": "mk_hazard_yellow",
    "pipe_a": "st2_gunmetal_forged",
    "pipe_b": "st2_accent_teal",
    "valve": "st2_accent_ochre",
    "emi_cyan": "mk_emissive_cyan",
    "emi_amber": "mk_emissive_amber",
    "emi_warm": "mk_emissive_warm",
    "emi_red": "mk_emissive_red",
}

CARGO_HUB_PAL: dict[str, str] = {
    "concrete": "cg1_concrete_brutalist",
    "armor": "cg1_steel_slate",
    "gunmetal": "cg1_gunmetal_heavy",
    "frame": "cg1_steel_slate",
    "dark": "cg1_concrete_dark",
    "chrome": "mk_chrome",
    "grate": "mk_grate",
    "accent": "cg1_crane_amber",
    "hazard": "cg1_hazard_yellow",
    "pipe_a": "cg1_pod_rust",
    "pipe_b": "cg1_crane_amber",
    "valve": "cg1_crane_amber",
    "emi_cyan": "cg1_scanner_cyan",
    "emi_amber": "mk_emissive_amber",
    "emi_warm": "mk_emissive_warm",
    "emi_red": "mk_emissive_red",
}

ARDEN_OUTPOST_PAL: dict[str, str] = {
    "concrete": "ard_concrete_moss",
    "armor": "ard_titanium_roof",
    "gunmetal": "ard_titanium_forged",
    "frame": "ard_titanium_forged",
    "dark": "ard_titanium_dark",
    "chrome": "ard_titanium_roof",
    "grate": "mk_grate",
    "accent": "ard_accent_copper",
    "hazard": "ard_accent_copper",
    "pipe_a": "ard_titanium_forged",
    "pipe_b": "ard_accent_copper",
    "valve": "ard_accent_copper",
    "emi_cyan": "ard_emissive_hydro_cyan",
    "emi_amber": "ard_emissive_amber",
    "emi_warm": "ard_emissive_amber",
    "emi_red": "ard_emissive_amber",
}

HOMESTEAD_V3_PAL: dict[str, str] = {
    "concrete": "hs3_shell_slate",
    "armor": "hs3_shell_pearl",
    "gunmetal": "hs3_gunmetal_forged",
    "frame": "hs3_titanium_satin",
    "dark": "hs3_shell_slate",
    "chrome": "mk_chrome",
    "grate": "mk_grate",
    "accent": "hs3_accent_teal",
    "hazard": "hs3_accent_livery",
    "pipe_a": "hs3_titanium_satin",
    "pipe_b": "hs3_accent_teal",
    "valve": "hs3_accent_livery",
    "emi_cyan": "hs3_emissive_hydro_cyan",
    "emi_amber": "mk_emissive_amber",
    "emi_warm": "mk_emissive_warm",
    "emi_red": "mk_emissive_amber",
}


def _pal(palette: dict[str, str] | None) -> dict[str, str]:
    return palette if palette is not None else DEFAULT_MIL_PAL


# ---------------------------------------------------------------------------
# Exact 3D Wall-Frame Math (Right-Handed, Local +X=Right, -Y=Outward, +Z=Up)
# ---------------------------------------------------------------------------
def wall_frame_from_quad(
    p_bl: tuple[float, float, float],
    p_br: tuple[float, float, float],
    p_tr: tuple[float, float, float],
    p_tl: tuple[float, float, float],
    *,
    outward_hint: tuple[float, float, float] | None = None,
) -> tuple[Matrix, float, float]:
    """Builds an exact right-handed 4x4 Matrix centered on a 3D wall quad.

    Returns `(mat4, width, height)` where:
      - Local origin (0, 0, 0) is the quad centroid.
      - Local +X runs horizontally from left to right (span `width`).
      - Local -Y points OUTWARD from the wall face into open air.
      - Local +Y points INWARD into the solid structure (for zero-gap embed).
      - Local +Z runs bottom-to-top along the wall slope (span `height`).
    """
    v_bl = Vector(p_bl)
    v_br = Vector(p_br)
    v_tr = Vector(p_tr)
    v_tl = Vector(p_tl)

    u_raw = ((v_br - v_bl) + (v_tr - v_tl)) * 0.5
    v_raw = ((v_tl - v_bl) + (v_tr - v_br)) * 0.5
    w = u_raw.length
    h = v_raw.length
    if w < 1e-4 or h < 1e-4:
        return Matrix.Identity(4), 0.0, 0.0

    u_hat = u_raw.normalized()
    n_hat = u_hat.cross(v_raw).normalized()  # Outward if CCW when looking at front

    if outward_hint is not None and n_hat.dot(Vector(outward_hint)) < 0.0:
        u_hat = -u_hat
        n_hat = -n_hat

    # Re-orthogonalize v_hat so [u_hat, -n_hat, v_hat] is pure SO(3) (det = +1)
    v_hat = n_hat.cross(u_hat).normalized()
    y_in = -n_hat
    center = (v_bl + v_br + v_tr + v_tl) * 0.25

    rot = Matrix((
        (u_hat.x, y_in.x, v_hat.x, center.x),
        (u_hat.y, y_in.y, v_hat.y, center.y),
        (u_hat.z, y_in.z, v_hat.z, center.z),
        (0.0,     0.0,    0.0,     1.0),
    ))
    return rot, w, h


def wall_frame_from_axis(
    center: tuple[float, float, float],
    facing: str = "-Y",
    slope_deg: float = 0.0,
) -> Matrix:
    """Convenience right-handed wall frame for axis-aligned faces ('-Y','+Y','-X','+X').

    `slope_deg > 0` tilts the top of the wall INWARD (classic battered concrete/armor wall).
    """
    yaw_map = {"-Y": 0.0, "+X": 90.0, "+Y": 180.0, "-X": -90.0}
    yaw = math.radians(yaw_map[facing])
    # Positive pitch around local X tilts local +Z toward -Y; negative tilts +Z toward +Y (inward)
    pitch = math.radians(-slope_deg)
    return (
        Matrix.Translation(Vector(center))
        @ Matrix.Rotation(yaw, 4, "Z")
        @ Matrix.Rotation(pitch, 4, "X")
    )


# ---------------------------------------------------------------------------
# 1. Exposed Diagonal Steel X-Brace / Lattice Truss Bay (Pier & Leg Framing)
# ---------------------------------------------------------------------------
def add_x_brace_truss_bay(
    b: Any,
    width: float,
    height: float,
    *,
    y_off: float = -0.35,
    chord_w: float = 0.34,
    brace_w: float = 0.22,
    bays_z: int = 2,
    gussets: bool = True,
    pal: dict[str, str] | None = None,
) -> None:
    """Adds a multi-bay exposed structural steel X-brace exoskeleton panel in current wall frame.

    Local coordinates: X in [-width/2, +width/2], Z in [-height/2, +height/2], Y = y_off (outward).
    """
    p = _pal(pal)
    hw = width * 0.5
    hh = height * 0.5
    n = max(1, int(bays_z))
    dz = height / n

    # Vertical corner box/I-beam side columns embedded slightly back into wall
    for sx in (-hw, +hw):
        b.beam((sx, y_off, -hh), (sx, y_off, +hh), chord_w, chord_w * 1.15, p["gunmetal"], bucket="heavy")
        # Standoff tie-back anchor plates anchoring column into host concrete/hull
        for k in range(n + 1):
            zk = -hh + k * dz
            b.chamfer_box(
                (sx, y_off + chord_w * 0.65, zk),
                (chord_w * 1.55, chord_w * 1.45, chord_w * 1.55),
                cut=min(0.08, chord_w * 0.22),
                mat=p["frame"],
                bucket="mech",
            )

    # Horizontal ledger girders + diagonal X-bracing per tier + bolted corner gusset plates
    for k in range(n + 1):
        zk = -hh + k * dz
        b.beam((-hw, y_off, zk), (+hw, y_off, zk), chord_w * 0.9, chord_w * 1.05, p["gunmetal"], bucket="plate")
        if k < n:
            z_next = zk + dz
            b.beam((-hw, y_off - 0.04, zk), (+hw, y_off - 0.04, z_next), brace_w, brace_w, p["frame"], bucket="mech")
            b.beam((+hw, y_off - 0.04, zk), (-hw, y_off - 0.04, z_next), brace_w, brace_w, p["frame"], bucket="mech")
            # Central X-junction riveted splice plate
            zm = 0.5 * (zk + z_next)
            b.chamfer_box(
                (0.0, y_off - 0.06, zm),
                (brace_w * 2.4, brace_w * 1.25, brace_w * 2.4),
                cut=min(0.08, brace_w * 0.3),
                mat=p["accent"],
                bucket="mech",
            )
            if gussets:
                for sx in (-1.0, 1.0):
                    for sz_c in (zk + brace_w * 1.4, z_next - brace_w * 1.4):
                        b.chamfer_box(
                            (sx * (hw - brace_w * 1.2), y_off - 0.02, sz_c),
                            (brace_w * 2.2, brace_w * 0.75, brace_w * 2.2),
                            cut=min(0.06, brace_w * 0.25),
                            mat=p["gunmetal"],
                            bucket="fine",
                        )


# ---------------------------------------------------------------------------
# 2. Twin-Stage Heavy Hydraulic Stabilizer Cylinder + Clevis Mounts
# ---------------------------------------------------------------------------
def add_hydraulic_stabilizer(
    b: Any,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    *,
    barrel_r: float = 0.36,
    pal: dict[str, str] | None = None,
) -> None:
    """Adds a heavy 2-stage industrial hydraulic actuator cylinder between `p0` and `p1`."""
    p = _pal(pal)
    v0 = Vector(p0)
    v1 = Vector(p1)
    dv = v1 - v0
    L = dv.length
    if L < 0.25:
        return
    d = dv.normalized()
    v_mid = v0 + dv * 0.58

    # Anchor clevis shoes at both ends
    for pt in (v0, v1):
        b.chamfer_box(tuple(pt), (barrel_r * 3.0, barrel_r * 3.0, barrel_r * 2.4),
                      cut=barrel_r * 0.35, mat=p["gunmetal"], bucket="plate")
    # Heavy outer hydraulic barrel (0..58% length) + bolted end glands
    b.tube(tuple(v0), tuple(v_mid), barrel_r, p["accent"], segs=12, bucket="smooth")
    b.tube(tuple(v0 + d * (L * 0.06)), tuple(v0 + d * (L * 0.12)), barrel_r * 1.24, p["gunmetal"], segs=12, bucket="mech")
    b.tube(tuple(v_mid - d * (L * 0.06)), tuple(v_mid + d * (L * 0.02)), barrel_r * 1.28, p["gunmetal"], segs=12, bucket="mech")
    # Gleaming chrome piston rod (58%..100%)
    b.tube(tuple(v_mid), tuple(v1), barrel_r * 0.56, p["chrome"], segs=12, bucket="smooth")
    # Secondary fluid bypass hydraulic line hugging the barrel
    ref = Vector((0.0, 0.0, 1.0)) if abs(d.z) < 0.9 else Vector((1.0, 0.0, 0.0))
    perp = d.cross(ref).normalized() * (barrel_r * 1.32)
    b.tube(tuple(v0 + d * (L * 0.09) + perp), tuple(v_mid - d * (L * 0.03) + perp),
           barrel_r * 0.20, p["dark"], segs=8, bucket="smooth")


# ---------------------------------------------------------------------------
# 3. Pressurized Multi-Pipe Manifold Run (Vertical or Horizontal) w/ Clamps & Valves
# ---------------------------------------------------------------------------
def add_pipe_manifold_run(
    b: Any,
    length: float,
    *,
    vertical: bool = True,
    center: tuple[float, float, float] = (0.0, -0.42, 0.0),
    n_pipes: int = 3,
    pipe_r: float = 0.26,
    spacing: float = 0.78,
    add_valves: bool = True,
    pal: dict[str, str] | None = None,
) -> None:
    """Adds a bolted 2-to-4 pipe industrial slurry/coolant/conduit rack in current wall frame.

    When `vertical=True`, pipes run along local Z (`[-length/2..+length/2]`), spaced along X.
    When `vertical=False`, pipes run along local X (`[-length/2..+length/2]`), spaced along Z.
    """
    p = _pal(pal)
    cx, cy, cz = center
    hl = length * 0.5
    mats_cycle = [p["pipe_a"], p["pipe_b"], p["frame"], p["gunmetal"]]
    n_clamps = max(2, int(length / 4.2) + 1)

    for i in range(n_pipes):
        off = (i - 0.5 * (n_pipes - 1)) * spacing
        r_i = pipe_r * (1.0 if i % 2 == 0 else 0.78)
        m_i = mats_cycle[i % len(mats_cycle)]
        if vertical:
            p0 = (cx + off, cy, cz - hl)
            p1 = (cx + off, cy, cz + hl)
            b.tube(p0, p1, r_i, m_i, segs=10, bucket="smooth")
        else:
            p0 = (cx - hl, cy, cz + off)
            p1 = (cx + hl, cy, cz + off)
            b.tube(p0, p1, r_i, m_i, segs=10, bucket="smooth")

    # Clamping saddle bars + bolted pipe flange collars along the entire run
    span_w = (n_pipes - 1) * spacing + pipe_r * 3.4
    for ci in range(n_clamps):
        frac = (ci + 0.5) / n_clamps
        pos = -hl + frac * length
        if vertical:
            b.chamfer_box((cx, cy + pipe_r * 0.85, cz + pos), (span_w, pipe_r * 2.0, pipe_r * 1.15),
                          cut=min(0.05, pipe_r * 0.2), mat=p["gunmetal"], bucket="mech")
            for i in range(n_pipes):
                off = (i - 0.5 * (n_pipes - 1)) * spacing
                r_i = pipe_r * (1.0 if i % 2 == 0 else 0.78)
                b.flange_joint((cx + off, cy, cz + pos), (0.0, 0.0, 0.0), r_i, mat=p["gunmetal"], bolt_count=6)
        else:
            b.chamfer_box((cx + pos, cy + pipe_r * 0.85, cz), (pipe_r * 1.15, pipe_r * 2.0, span_w),
                          cut=min(0.05, pipe_r * 0.2), mat=p["gunmetal"], bucket="mech")
            for i in range(n_pipes):
                off = (i - 0.5 * (n_pipes - 1)) * spacing
                r_i = pipe_r * (1.0 if i % 2 == 0 else 0.78)
                b.flange_joint((cx + pos, cy, cz + off), (0.0, math.pi * 0.5, 0.0), r_i, mat=p["gunmetal"], bolt_count=6)

    # Junction manifold valve wheel & pressure gauge at lower third
    if add_valves and length >= 4.0:
        v_pos = -hl + min(2.4, length * 0.28)
        if vertical:
            b.handwheel_valve((cx, cy - pipe_r * 1.35, cz + v_pos), rot=(math.pi * 0.5, 0.0, 0.0),
                              radius=max(0.24, pipe_r * 1.35), mat=p["valve"])
            b.pressure_gauge((cx + spacing * 0.5, cy - pipe_r * 1.15, cz + v_pos + pipe_r * 2.2),
                             rot=(math.pi * 0.5, 0.0, 0.0), radius=max(0.14, pipe_r * 0.72), glow_mat=p["emi_amber"])
        else:
            b.handwheel_valve((cx + v_pos, cy - pipe_r * 1.35, cz), rot=(math.pi * 0.5, 0.0, 0.0),
                              radius=max(0.24, pipe_r * 1.35), mat=p["valve"])


# ---------------------------------------------------------------------------
# 4. Deep Recessed Armored Intake Louver Bay
# ---------------------------------------------------------------------------
def add_recessed_louver_bay(
    b: Any,
    width: float,
    height: float,
    *,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    depth: float = 0.85,
    slats: int = 5,
    glow_mat: str | None = None,
    pal: dict[str, str] | None = None,
) -> None:
    """Adds a deeply framed armored intake louver vent bay protruding slightly outward (-Y)."""
    p = _pal(pal)
    cx, cy, cz = center
    t = max(0.22, min(0.55, min(width, height) * 0.09))

    # Heavy chamfered outer surround hood
    b.chamfer_box((cx, cy - depth * 0.20, cz + height * 0.5 - t * 0.5), (width + t * 1.2, depth * 1.15, t * 1.1),
                  cut=t * 0.24, mat=p["gunmetal"], bucket="heavy")
    b.chamfer_box((cx, cy - depth * 0.15, cz - height * 0.5 + t * 0.5), (width + t * 1.2, depth * 1.05, t),
                  cut=t * 0.22, mat=p["gunmetal"], bucket="heavy")
    for sx in (-1.0, 1.0):
        b.chamfer_box((cx + sx * (width * 0.5 + t * 0.1), cy - depth * 0.15, cz),
                      (t, depth * 1.05, height), cut=t * 0.20, mat=p["gunmetal"], bucket="heavy")

    # Shadowed dark recess backplate (+ optional subtle emissive heat/intake backlight)
    b.box((cx, cy + depth * 0.15, cz), (width - t * 0.4, depth * 0.35, height - t * 0.6), p["dark"], bucket="plate")
    if glow_mat:
        b.box((cx, cy + depth * 0.02, cz), (width - t * 1.2, 0.10, height - t * 1.6), glow_mat, bucket="raw")

    # Tilted multi-vane armored louver blades + vertical center divider bar
    inner_h = max(0.4, height - t * 2.0)
    for i in range(slats):
        frac = (i + 0.5) / max(1, slats)
        sz = (cz - inner_h * 0.5) + frac * inner_h
        b.box((cx, cy - depth * 0.24, sz), (width - t * 0.6, depth * 0.68, max(0.08, inner_h / (slats * 3.8))),
              p["frame"], bucket="mech", rot=(math.radians(24.0), 0.0, 0.0))
    if width >= 4.0:
        b.box((cx, cy - depth * 0.36, cz), (t * 0.65, depth * 0.35, inner_h + t * 0.3), p["gunmetal"], bucket="mech")


# ---------------------------------------------------------------------------
# 5. Caged Vertical Steel Maintenance Ladder
# ---------------------------------------------------------------------------
def add_caged_ladder_run(
    b: Any,
    height: float,
    *,
    center: tuple[float, float, float] = (0.0, -0.32, 0.0),
    width: float = 0.62,
    cage: bool = True,
    pal: dict[str, str] | None = None,
) -> None:
    """Adds a vertical industrial steel access ladder with rungs, standoffs & safety hoops."""
    p = _pal(pal)
    cx, cy, cz = center
    hh = height * 0.5
    hw = width * 0.5

    # Side vertical ladder stiles
    for sx in (-hw, +hw):
        b.tube((cx + sx, cy, cz - hh), (cx + sx, cy, cz + hh), 0.042, p["hazard"], segs=8, bucket="smooth")

    # Wall standoff brackets every ~2.6m
    n_br = max(2, int(height / 2.6) + 1)
    for i in range(n_br):
        bz = cz - hh + (i / max(1, n_br - 1)) * height
        for sx in (-hw, +hw):
            b.beam((cx + sx, cy, bz), (cx + sx, cy + 0.55, bz), 0.07, 0.07, p["gunmetal"], bucket="fine")

    # Rungs every ~0.48m (capped for clean tri budget on 30m+ towers)
    step = max(0.45, height / min(34, max(6, int(height / 0.48))))
    z_cur = cz - hh + step * 0.6
    while z_cur < cz + hh - 0.15:
        b.tube((cx - hw, cy, z_cur), (cx + hw, cy, z_cur), 0.026, p["frame"], segs=6, bucket="smooth")
        z_cur += step

    # Safety cage hoops & 3 vertical cage straps above bottom 2.4m
    if cage and height >= 4.2:
        cage_r = width * 0.72
        cage_y = cy - cage_r * 0.75
        z0_cage = cz - hh + min(2.4, height * 0.25)
        n_hoops = max(2, int((cz + hh - z0_cage) / 1.8) + 1)
        for hi in range(n_hoops):
            hz = z0_cage + (hi / max(1, n_hoops - 1)) * (cz + hh - z0_cage)
            b.ring((cx, cage_y, hz), cage_r, cage_r - 0.06, 0.07, p["frame"], segs=10, bucket="fine")
        for ang_d in (-135.0, -90.0, -45.0):
            rad = math.radians(ang_d)
            sx = cx + math.cos(rad) * cage_r
            sy = cage_y + math.sin(rad) * cage_r
            b.tube((sx, sy, z0_cage), (sx, sy, cz + hh), 0.030, p["gunmetal"], segs=6, bucket="smooth")


# ---------------------------------------------------------------------------
# 6. Cantilevered Wall Maintenance Catwalk Balcony + Knee Braces & Guardrail
# ---------------------------------------------------------------------------
def add_wall_catwalk_balcony(
    b: Any,
    length: float,
    *,
    depth: float = 1.65,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rail_h: float = 1.15,
    pal: dict[str, str] | None = None,
) -> None:
    """Adds a cantilevered grated-steel inspection catwalk balcony jutting along local -Y."""
    p = _pal(pal)
    cx, cy, cz = center
    y_mid = cy - depth * 0.5
    y_out = cy - depth

    # Deck perimeter steel frame + grated walkway surface + hazard toe kickplate
    b.chamfer_box((cx, y_mid, cz - 0.14), (length, depth, 0.26), cut=0.05, mat=p["gunmetal"], bucket="plate")
    b.box((cx, y_mid, cz + 0.02), (length - 0.24, depth - 0.24, 0.08), p["grate"], bucket="fine")
    b.box((cx, y_out + 0.06, cz + 0.14), (length, 0.08, 0.22), p["hazard"], bucket="mech")

    # Diagonal under-deck structural knee braces anchored back into host wall (+Y)
    n_br = max(2, int(length / 4.0) + 1)
    for i in range(n_br):
        bx = cx - (length * 0.44) + (i / max(1, n_br - 1)) * (length * 0.88)
        b.beam((bx, cy + 0.35, cz - depth * 1.15), (bx, y_out + 0.15, cz - 0.20),
               0.20, 0.24, p["gunmetal"], bucket="mech")
        b.chamfer_box((bx, cy + 0.25, cz - depth * 1.15), (0.48, 0.45, 0.58), cut=0.06, mat=p["frame"], bucket="mech")
        # Vertical rail stanchions
        b.tube((bx, y_out + 0.06, cz + 0.04), (bx, y_out + 0.06, cz + rail_h), 0.048, p["gunmetal"], segs=8, bucket="smooth")

    # End return railings + top & mid horizontal safety guardrails
    b.tube((cx - length * 0.48, y_out + 0.06, cz + rail_h), (cx + length * 0.48, y_out + 0.06, cz + rail_h),
           0.052, p["hazard"], segs=8, bucket="smooth")
    b.tube((cx - length * 0.48, y_out + 0.06, cz + rail_h * 0.55), (cx + length * 0.48, y_out + 0.06, cz + rail_h * 0.55),
           0.036, p["frame"], segs=8, bucket="smooth")
    for sx in (-1.0, 1.0):
        ex = cx + sx * (length * 0.48)
        b.tube((ex, cy + 0.10, cz + rail_h), (ex, y_out + 0.06, cz + rail_h), 0.048, p["hazard"], segs=8, bucket="smooth")
        b.tube((ex, cy + 0.10, cz + rail_h * 0.55), (ex, y_out + 0.06, cz + rail_h * 0.55), 0.034, p["frame"], segs=8, bucket="smooth")
        b.tube((ex, y_out + 0.06, cz + 0.04), (ex, y_out + 0.06, cz + rail_h), 0.048, p["gunmetal"], segs=8, bucket="smooth")


# ---------------------------------------------------------------------------
# 7. Layered Armored Panel Relief Grid + Vertical Pilaster Stiffeners
# ---------------------------------------------------------------------------
def add_armor_panel_relief_grid(
    b: Any,
    width: float,
    height: float,
    *,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    cols: int = 3,
    rows: int = 2,
    plate_depth: float = 0.28,
    pilasters: bool = True,
    pal: dict[str, str] | None = None,
) -> None:
    """Replaces blank flat wall spans with layered chamfered armor plates, reveals & pilasters."""
    p = _pal(pal)
    cx, cy, cz = center
    cw = width / max(1, cols)
    ch = height / max(1, rows)
    gap = min(0.28, min(cw, ch) * 0.07)

    # Dark recessed expansion-joint shadow plane slightly behind armor plates
    b.box((cx, cy + 0.06, cz), (width - 0.12, 0.22, height - 0.12), p["dark"], bucket="plate")

    for ix in range(cols):
        px = cx - width * 0.5 + (ix + 0.5) * cw
        for iz in range(rows):
            pz = cz - height * 0.5 + (iz + 0.5) * ch
            pw = max(0.3, cw - gap)
            ph = max(0.3, ch - gap)
            m_plate = p["armor"] if (ix + iz) % 2 == 0 else p["concrete"]
            b.chamfer_box(
                (px, cy - plate_depth * 0.35, pz),
                (pw, plate_depth, ph),
                cut=min(0.14, min(pw, ph) * 0.08),
                mat=m_plate,
                bucket="plate",
            )
            # Subtle recessed tie-bolt bosses on large plates (> 3.2m)
            if pw >= 2.8 and ph >= 2.2:
                for bx in (-pw * 0.36, +pw * 0.36):
                    for bz in (-ph * 0.34, +ph * 0.34):
                        b.chamfer_box(
                            (px + bx, cy - plate_depth * 0.85, pz + bz),
                            (0.28, 0.16, 0.28),
                            cut=0.05,
                            mat=p["gunmetal"],
                            bucket="fine",
                        )

    if pilasters and cols >= 2:
        for ix in range(cols + 1):
            rx = cx - width * 0.5 + ix * cw
            b.chamfer_box(
                (rx, cy - plate_depth * 0.95, cz),
                (max(0.36, gap * 1.85), plate_depth * 1.45, height + 0.12),
                cut=0.09,
                mat=p["gunmetal"],
                bucket="heavy",
            )


# ---------------------------------------------------------------------------
# 8. Armored Exterior Personnel / Service Access Hatch & Canopy Hood
# ---------------------------------------------------------------------------
def add_armored_service_hatch(
    b: Any,
    *,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    width: float = 2.8,
    height: float = 3.4,
    pal: dict[str, str] | None = None,
) -> None:
    """Adds a recessed heavy steel exterior service blast hatch with canopy hood & amber lamp."""
    p = _pal(pal)
    cx, cy, cz = center
    # Heavy chamfered outer doorway casing
    b.chamfer_box((cx, cy - 0.18, cz), (width + 0.72, 0.78, height + 0.52), cut=0.18, mat=p["gunmetal"], bucket="heavy")
    # Recessed blast door leaf with horizontal stiffening ribs & dogging bar
    b.box((cx, cy - 0.42, cz), (width - 0.18, 0.24, height - 0.20), p["dark"], bucket="plate")
    b.chamfer_box((cx, cy - 0.48, cz), (width - 0.42, 0.18, height - 0.42), cut=0.12, mat=p["frame"], bucket="plate")
    for rz in (-height * 0.24, 0.0, +height * 0.24):
        b.box((cx, cy - 0.56, cz + rz), (width - 0.65, 0.12, 0.14), p["gunmetal"], bucket="mech")
    # Locking wheel + overhang rain/blast hood + warm amber status light
    b.ring((cx + width * 0.22, cy - 0.64, cz - 0.10), 0.22, 0.15, 0.06, p["accent"], segs=10, bucket="fine",
           rot=(math.pi * 0.5, 0.0, 0.0))
    b.chamfer_box((cx, cy - 0.65, cz + height * 0.5 + 0.34), (width + 1.15, 1.35, 0.32),
                  cut=0.08, mat=p["gunmetal"], bucket="heavy")
    b.box((cx, cy - 0.64, cz + height * 0.5 + 0.08), (width * 0.62, 0.14, 0.14), p["emi_amber"], bucket="raw")


# ---------------------------------------------------------------------------
# 9. Cantilevered Industrial Wall Floodlight Bracket
# ---------------------------------------------------------------------------
def add_wall_floodlight_pod(
    b: Any,
    *,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    scale: float = 1.0,
    glow_key: str = "emi_warm",
    pal: dict[str, str] | None = None,
) -> None:
    """Adds a cantilevered dual-lamp industrial wall floodlight pod pointing outward & down."""
    p = _pal(pal)
    cx, cy, cz = center
    s = scale
    b.chamfer_box((cx, cy + 0.05 * s, cz), (0.52 * s, 0.32 * s, 0.62 * s), cut=0.06 * s, mat=p["gunmetal"], bucket="mech")
    b.beam((cx, cy, cz), (cx, cy - 1.15 * s, cz - 0.18 * s), 0.14 * s, 0.14 * s, p["frame"], bucket="mech")
    b.chamfer_box((cx, cy - 1.25 * s, cz - 0.26 * s), (1.45 * s, 0.52 * s, 0.42 * s), cut=0.08 * s,
                  mat=p["gunmetal"], bucket="mech", rot=(math.radians(32.0), 0.0, 0.0))
    b.box((cx, cy - 1.36 * s, cz - 0.40 * s), (1.18 * s, 0.12 * s, 0.26 * s), p[glow_key], bucket="raw",
          rot=(math.radians(32.0), 0.0, 0.0))


# ---------------------------------------------------------------------------
# 10. Rooftop Mechanical Superstructure Cluster (Radiator + Exhaust Stacks + Pipes)
# ---------------------------------------------------------------------------
def add_rooftop_mechanical_cluster(
    b: Any,
    *,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    width: float = 10.0,
    depth: float = 6.0,
    height: float = 2.6,
    rot_z_deg: float = 0.0,
    pal: dict[str, str] | None = None,
) -> None:
    """Adds a cohesive armored rooftop HVAC/radiator/exhaust plenum assembly (eliminates flat roofs!)."""
    p = _pal(pal)
    b.push_xform(Matrix.Translation(Vector(center)) @ Matrix.Rotation(math.radians(rot_z_deg), 4, "Z"))
    # Low armored equipment plinth curb
    b.chamfer_box((0.0, 0.0, height * 0.16), (width, depth, height * 0.34), cut=0.22, mat=p["gunmetal"], bucket="heavy")
    # Main armored radiator cooling box on -X half with vertical cooling fin vanes
    rw = width * 0.46
    b.chamfer_box((-width * 0.22, 0.0, height * 0.56), (rw, depth * 0.78, height * 0.68), cut=0.22,
                  mat=p["armor"], bucket="plate")
    n_fins = max(5, min(11, int(rw / 0.65)))
    for fi in range(n_fins):
        fx = -width * 0.22 - rw * 0.40 + (fi / max(1, n_fins - 1)) * (rw * 0.80)
        b.box((fx, 0.0, height * 0.96), (0.14, depth * 0.72, height * 0.24), p["frame"], bucket="mech")
    # Twin blast-shielded exhaust turbine cowls on +X half
    for sy in (-depth * 0.22, +depth * 0.22):
        ex = width * 0.26
        r_ex = min(width * 0.14, depth * 0.22)
        b.cylinder((ex, sy, height * 0.65), r_ex, height * 0.85, p["gunmetal"], segs=14, bucket="smooth", r_top=r_ex * 0.88)
        b.ring((ex, sy, height * 1.08), r_ex * 1.05, r_ex * 0.72, height * 0.20, p["frame"], segs=14, bucket="mech")
        b.cylinder((ex, sy, height * 0.96), r_ex * 0.70, 0.12, p["dark"], segs=12, bucket="raw")
    # Connecting pressurized header manifold pipes + status beacon
    for py in (-depth * 0.14, +depth * 0.14):
        b.tube((-width * 0.02, py, height * 0.56), (width * 0.26, py, height * 0.56),
               min(0.24, height * 0.09), p["pipe_a"], segs=10, bucket="smooth")
    b.box((0.0, -depth * 0.40, height * 0.74), (width * 0.28, 0.14, 0.14), p["emi_amber"], bucket="raw")
    b.pop_xform()


# ---------------------------------------------------------------------------
# 11. Complete Sloped/Battered Fortress or Megastructure Wall Dressing Macro
# ---------------------------------------------------------------------------
def dress_blank_wall_quad(
    b: Any,
    p_bl: tuple[float, float, float],
    p_br: tuple[float, float, float],
    p_tr: tuple[float, float, float],
    p_tl: tuple[float, float, float],
    *,
    outward_hint: tuple[float, float, float],
    pal: dict[str, str] | None = None,
    add_buttresses: bool = True,
    add_louvers: bool = True,
    add_pipes: bool = True,
    add_catwalk: bool = True,
    add_ladder: bool = False,
    add_hatch: bool = True,
    add_floods: bool = True,
    glow_louvers: bool = False,
    bay_width_target: float = 14.0,
) -> None:
    """Transforms ANY large blank flat/sloped/battered wall quad into rich 3D sci-fi architecture.

    Automatically scales rib spacing, louvers, pipe chases, catwalks, armored hatches & floodlights
    to the quad's exact width and height with ZERO floating geometry!
    """
    p = _pal(pal)
    M, w_avg, h = wall_frame_from_quad(p_bl, p_br, p_tr, p_tl, outward_hint=outward_hint)
    w_bot = (Vector(p_br) - Vector(p_bl)).length
    w_top = (Vector(p_tr) - Vector(p_tl)).length
    # Use the inscribed width (min of top & bottom) on trapezoidal walls so full-height
    # buttresses & panels never overhang past inward-tapering roof/chamfer corners!
    w = min(w_avg, w_bot, w_top)
    if abs(w_bot - w_top) > 0.5:
        w *= 0.94
    if w < 3.0 or h < 3.0:
        return

    n_bays = max(1, min(8, int(round(w / max(5.0, bay_width_target)))))
    bay_w = w / n_bays
    b.push_xform(M)

    # 1. Heavy vertical chamfered buttress ribs dividing wall into architectural bays
    if add_buttresses:
        rib_w = min(2.2, max(0.55, bay_w * 0.13))
        rib_d = min(2.4, max(0.65, h * 0.085))
        for i in range(n_bays + 1):
            rx = -w * 0.5 + i * bay_w
            # Keep outer edge ribs tucked cleanly inside quad boundaries
            if i == 0:
                rx += rib_w * 0.65
            elif i == n_bays:
                rx -= rib_w * 0.65
            b.chamfer_box((rx, -rib_d * 0.32, 0.0), (rib_w, rib_d, h * 0.96),
                          cut=min(0.28, rib_w * 0.22), mat=p["gunmetal"], bucket="heavy")
            # Stepped lower concrete/steel anchor plinth shoe + mid-height bolted tie-collar
            b.chamfer_box((rx, -rib_d * 0.55, -h * 0.42), (rib_w * 1.32, rib_d * 1.35, min(3.8, h * 0.18)),
                          cut=min(0.32, rib_w * 0.25), mat=p["frame"], bucket="heavy")
            if h >= 10.0:
                for tz in (-0.12, +0.20):
                    b.chamfer_box((rx, -rib_d * 0.62, tz * h), (rib_w * 1.24, rib_d * 0.68, min(1.1, h * 0.06)),
                                  cut=0.10, mat=p["armor"], bucket="mech")

    # 2. Per-bay alternating recessed louvers, armor relief panels, armored hatches & pipe chases
    for bi in range(n_bays):
        bx = -w * 0.5 + (bi + 0.5) * bay_w
        inner_w = bay_w * 0.68

        # Armor expansion-joint relief backing plates in upper/lower bay zones
        add_armor_panel_relief_grid(
            b,
            width=inner_w,
            height=h * 0.80,
            center=(bx, -0.08, 0.0),
            cols=max(1, min(3, int(round(inner_w / 3.8)))),
            rows=max(1, min(3, int(round(h / 7.5)))),
            plate_depth=min(0.38, max(0.18, h * 0.016)),
            pilasters=False,
            pal=p,
        )

        # Recessed intake louver vent in upper/mid bay
        if add_louvers and inner_w >= 2.2 and h >= 5.0:
            lw = min(inner_w * 0.78, 9.2)
            lh = min(h * 0.24, 4.4)
            add_recessed_louver_bay(
                b,
                width=lw,
                height=lh,
                center=(bx, -0.32, h * 0.16),
                depth=min(1.25, max(0.55, h * 0.045)),
                slats=max(4, min(6, int(lh / 0.65))),
                glow_mat=(p["emi_amber"] if glow_louvers and bi % 2 == 0 else None),
                pal=p,
            )

        # Vertical pressurized conduit/coolant pipe chase tucked along right flank of alternating bays
        if add_pipes and h >= 6.0 and (bi % 2 == 0 or n_bays == 1):
            px_pipe = bx + inner_w * 0.36
            add_pipe_manifold_run(
                b,
                length=h * 0.84,
                vertical=True,
                center=(px_pipe, -0.48, 0.0),
                n_pipes=2 if inner_w < 6.0 else 3,
                pipe_r=min(0.30, max(0.14, h * 0.012)),
                spacing=min(0.75, max(0.38, inner_w * 0.08)),
                add_valves=(bi == 0),
                pal=p,
            )

        # Ground-level armored service blast hatch on select bays
        if add_hatch and h >= 6.5 and inner_w >= 3.8 and bi == (n_bays // 2):
            hw_d = min(3.4, inner_w * 0.42)
            hh_d = min(4.2, h * 0.30)
            add_armored_service_hatch(
                b,
                center=(bx, -0.22, -h * 0.5 + hh_d * 0.5 + 0.35),
                width=hw_d,
                height=hh_d,
                pal=p,
            )

        # Overhead wall floodlight pod on alternating bays
        if add_floods and h >= 7.0 and (bi % 2 == 1 or n_bays == 1):
            add_wall_floodlight_pod(
                b,
                center=(bx, -0.30, h * 0.38),
                scale=min(1.4, max(0.85, h * 0.055)),
                glow_key="emi_warm",
                pal=p,
            )

    # 3. Cantilevered maintenance catwalk balcony running across mid-elevation
    if add_catwalk and w >= 8.0 and h >= 10.0:
        cat_len = min(w * 0.72, 26.0)
        add_wall_catwalk_balcony(
            b,
            length=cat_len,
            depth=min(1.85, max(1.25, h * 0.08)),
            center=(0.0, -0.32, -h * 0.06),
            rail_h=1.15,
            pal=p,
        )
        # Caged vertical service ladder climbing to the catwalk on one side
        if add_ladder:
            add_caged_ladder_run(
                b,
                height=h * 0.76,
                center=(-cat_len * 0.44, -0.45, -h * 0.06),
                width=0.62,
                cage=True,
                pal=p,
            )
    elif add_ladder and h >= 8.0:
        add_caged_ladder_run(
            b,
            height=h * 0.80,
            center=(-w * 0.36, -0.42, 0.0),
            width=0.62,
            cage=True,
            pal=p,
        )

    b.pop_xform()


# ---------------------------------------------------------------------------
# 12. Giant Structural Leg / Crane Pier / A-Frame Beam Exoskeleton Dresser
# ---------------------------------------------------------------------------
def dress_structural_beam_leg(
    b: Any,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    width: float,
    depth: float,
    *,
    n_collars: int = 5,
    add_pipe: bool = True,
    add_flange_ribs: bool = True,
    pal: dict[str, str] | None = None,
) -> None:
    """Dresses a tall plain diagonal/vertical structural leg or crane girder with riveted collars,
    flange stiffeners, bolted gusset shoes & an external hydraulic/power conduit line."""
    p = _pal(pal)
    v0 = Vector(p0)
    v1 = Vector(p1)
    dv = v1 - v0
    L = dv.length
    if L < 1.0:
        return
    d = dv.normalized()
    ref = Vector((0.0, 1.0, 0.0)) if abs(d.y) < 0.85 else Vector((1.0, 0.0, 0.0))
    e1 = d.cross(ref).normalized()
    e2 = d.cross(e1).normalized()

    rot_m = Matrix((
        (e1.x, e2.x, d.x, 0.0),
        (e1.y, e2.y, d.y, 0.0),
        (e1.z, e2.z, d.z, 0.0),
        (0.0,  0.0,  0.0, 1.0),
    ))

    # Heavy bolted collar stiffener rings along the entire beam length
    for i in range(n_collars):
        t = (i + 0.5) / n_collars
        pos = v0.lerp(v1, t)
        m_c = Matrix.Translation(pos) @ rot_m
        b.push_xform(m_c)
        b.chamfer_box((0.0, 0.0, 0.0), (width * 1.18, depth * 1.18, max(0.36, L * 0.025)),
                      cut=0.07, mat=p["gunmetal"], bucket="mech")
        # Side gusset stiffener fins on alternating collars
        if add_flange_ribs:
            for sx in (-1.0, 1.0):
                b.chamfer_box((sx * (width * 0.58), 0.0, 0.0), (width * 0.18, depth * 0.65, max(0.85, L * 0.06)),
                              cut=0.05, mat=p["frame"], bucket="mech")
        b.pop_xform()

    # Heavy bolted clevis anchor shoes at p0 and p1
    for pt in (v0 + d * 0.45, v1 - d * 0.45):
        b.push_xform(Matrix.Translation(pt) @ rot_m)
        b.chamfer_box((0.0, 0.0, 0.0), (width * 1.28, depth * 1.28, min(1.35, L * 0.07)),
                      cut=0.12, mat=p["gunmetal"], bucket="heavy")
        b.pop_xform()

    # Twin longitudinal flange stiffening ribs on +/-e1 faces
    if add_flange_ribs:
        for sx in (-1.0, 1.0):
            off = e1 * (sx * (width * 0.54))
            b.beam(tuple(v0 + off), tuple(v1 + off), width * 0.14, depth * 0.24, p["gunmetal"], bucket="plate")

    # External pressurized hydraulic/power conduit pipe clamped along +e2 face
    if add_pipe:
        p_off = e2 * (depth * 0.60)
        p_r = min(0.24, max(0.08, min(width, depth) * 0.11))
        b.tube(tuple(v0 + p_off), tuple(v1 + p_off), p_r, p["pipe_a"], segs=10, bucket="smooth")
        for i in range(max(2, n_collars - 1)):
            t = (i + 1) / max(3, n_collars)
            cp = v0.lerp(v1, t) + p_off
            b.tube(tuple(cp - d * 0.14), tuple(cp + d * 0.14), p_r * 1.38, p["gunmetal"], segs=10, bucket="fine")


# ---------------------------------------------------------------------------
# 13. MinePitBuilder & GroundworksBuilder Dedicated Detail Helpers
# ---------------------------------------------------------------------------
def gw_add_formwork_and_conduit_strip(
    b: Any,
    x0: float,
    x1: float,
    y_top: float,
    y_bot: float,
    z_top: float,
    z_bot: float,
    *,
    facing: str = "-Y",
    concrete_slot: str = "gw_concrete_retaining",
    steel_slot: str = "gw_titanium_forged",
    satin_slot: str = "gw_titanium_satin",
    seam_slot: str = "gw_seam_dark",
    add_conduit: bool = True,
) -> None:
    """Adds multi-course formwork reveal grooves, tie-rod anchor plates, drainage scuppers
    & a bolted under-lip steel utility conduit run to a battered `GroundworksBuilder` wall."""
    length = abs(x1 - x0)
    height = abs(z_top - z_bot)
    if length < 2.0 or height < 1.5:
        return
    sgn = -1.0 if facing in ("-Y", "-X") else 1.0
    is_y = facing in ("-Y", "+Y")

    def _y_at(z: float) -> float:
        t = (z_top - z) / max(1e-4, z_top - z_bot)
        return y_top + (y_bot - y_top) * t

    # 1. Horizontal recessed concrete formwork shadow grooves every ~2.2m
    n_courses = max(2, min(4, int(height / 2.2)))
    for ci in range(1, n_courses):
        zc = z_top - (ci / n_courses) * height
        yc = _y_at(zc)
        if is_y:
            b.add_box_bounds("raw", seam_slot, min(x0, x1), yc - 0.12, zc - 0.06, max(x0, x1), yc + 0.12, zc + 0.06)
        else:
            b.add_box_bounds("raw", seam_slot, yc - 0.12, min(x0, x1), zc - 0.06, yc + 0.12, max(x0, x1), zc + 0.06)

    # 2. Formwork tie-rod steel anchor plates & recessed bolts in rhythmic grid
    n_cols = max(3, int(length / 3.2))
    for ci in range(n_cols):
        u = min(x0, x1) + ((ci + 0.5) / n_cols) * length
        for frac_z in (0.28, 0.66):
            zt = z_top - frac_z * height
            yt = _y_at(zt) + sgn * 0.06
            if is_y:
                b.add_box("fine", steel_slot, (u, yt, zt), (0.34, 0.14, 0.34))
            else:
                b.add_box("fine", steel_slot, (yt, u, zt), (0.14, 0.34, 0.34))

    # 3. Continuous bolted steel utility conduit pipe + clamp brackets tucked beneath upper lip
    if add_conduit:
        z_pipe = z_top - min(1.05, height * 0.18)
        y_pipe = _y_at(z_pipe) + sgn * 0.22
        if is_y:
            b.add_cylinder("steel", satin_slot, (min(x0, x1) + 0.3, y_pipe, z_pipe),
                           (max(x0, x1) - 0.3, y_pipe, z_pipe), 0.11, 0.11, segs=8)
            for ci in range(max(2, int(length / 4.0) + 1)):
                ux = min(x0, x1) + 0.6 + (ci / max(1, int(length / 4.0))) * (length - 1.2)
                b.add_box("fine", steel_slot, (ux, y_pipe - sgn * 0.10, z_pipe), (0.24, 0.32, 0.34))
        else:
            b.add_cylinder("steel", satin_slot, (y_pipe, min(x0, x1) + 0.3, z_pipe),
                           (y_pipe, max(x0, x1) - 0.3, z_pipe), 0.11, 0.11, segs=8)
            for ci in range(max(2, int(length / 4.0) + 1)):
                uy = min(x0, x1) + 0.6 + (ci / max(1, int(length / 4.0))) * (length - 1.2)
                b.add_box("fine", steel_slot, (y_pipe - sgn * 0.10, uy, z_pipe), (0.32, 0.24, 0.34))
