"""Tessel Yards Group D — Exterior Manufacturer Design Philosophy Kit (12 Tier-3 AAA Nanite Parts).

Embodies Tessel Yards' Star-Citizen visual identity (Aegis Vanguard x Anvil Valkyrie x Crusader Spirit):
  - Razor-sharp compound chine lines, stepped layered ceramic-white & gunmetal composite armor
  - Heat-blued titanium vectoring exhaust petals with telescoping hydraulic actuators & ion cores
  - Supersonic diverterless intakes, cherry-glowing thermal radiator banks, heavy articulating
    oleo-pneumatic landing gear struts, stealth pylons, cowled autocannons & low-profile turrets
  - Powered by `loc_kit/tier3_detail_lib.py` (`Tier3Adapter` -> `TESSEL_SHIP_PALETTE`)
  - 100% opaque Nanite-safe geometry (ZERO translucent glass slots on exterior hull parts)
  - Exact outer bounding boxes (<= +-3% drift) & exact mounting origins preserved for all V7 ships
"""

from __future__ import annotations

import math
import os
import sys
from typing import Callable

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
_LOC_KIT_DIR = os.path.join(_BLENDER_DIR, "loc_kit")
for _p in (_BLENDER_DIR, _LOC_KIT_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import tier3_detail_lib as t3  # noqa: E402
from ship_kits.ship_geom import ShipKitBuilder  # noqa: E402


_TY_T3_PALETTE: dict[str, str] = dict(t3.TESSEL_SHIP_PALETTE)


def _ty_ad(b: ShipKitBuilder) -> t3.Tier3Adapter:
    return t3.Tier3Adapter(b, palette=_TY_T3_PALETTE)


def _hex_yz(x: float, ry: float, rz: float, cy: float = 0.0, cz: float = 0.0) -> list[tuple[float, float, float]]:
    """Chamfered 8-point octagonal/hex aerospace nacelle cross-section in YZ plane at X."""
    return [
        (x, cy - ry * 0.62, cz - rz),
        (x, cy + ry * 0.62, cz - rz),
        (x, cy + ry,        cz - rz * 0.36),
        (x, cy + ry,        cz + rz * 0.36),
        (x, cy + ry * 0.62, cz + rz),
        (x, cy - ry * 0.62, cz + rz),
        (x, cy - ry,        cz + rz * 0.36),
        (x, cy - ry,        cz - rz * 0.36),
    ]


def build_ty_ext_main_thruster_pod(b: ShipKitBuilder) -> None:
    """29. Sculpted vectoring twin-shroud main engine nacelle w/ articulated petals, Tier-3 actuators, manifolds & fins."""
    ad = _ty_ad(b)
    cz = 0.62
    body_secs = [
        _hex_yz(+1.58, 0.56, 0.44, 0.0, cz),
        _hex_yz(+1.05, 0.72, 0.56, 0.0, cz + 0.02),
        _hex_yz(+0.10, 0.74, 0.58, 0.0, cz + 0.03),
        _hex_yz(-0.82, 0.68, 0.52, 0.0, cz + 0.01),
        _hex_yz(-1.18, 0.58, 0.46, 0.0, cz),
    ]
    b.loft_sections(body_secs, mat="ty_hull_gunmetal", bucket="heavy", cap_start=False, cap_end=False)

    def _cowling_cap(x: float, ry: float, rz: float, zc: float, thick: float = 0.042) -> list[tuple[float, float, float]]:
        g = 0.014
        ro_y, ro_z = ry + g + thick, rz + g + thick
        ri_y, ri_z = ry + g, rz + g
        return [
            (x, -ro_y * 0.98, zc + ro_z * 0.30),
            (x, -ro_y * 0.62, zc + ro_z),
            (x, +ro_y * 0.62, zc + ro_z),
            (x, +ro_y * 0.98, zc + ro_z * 0.30),
            (x, +ri_y * 0.98, zc + ri_z * 0.30),
            (x, +ri_y * 0.62, zc + ri_z),
            (x, -ri_y * 0.62, zc + ri_z),
            (x, -ri_y * 0.98, zc + ri_z * 0.30),
        ]

    top_secs = [
        _cowling_cap(+1.22, 0.67, 0.52, cz + 0.015, 0.034),
        _cowling_cap(+0.98, 0.72, 0.56, cz + 0.020, 0.046),
        _cowling_cap(+0.10, 0.74, 0.58, cz + 0.030, 0.048),
        _cowling_cap(-0.76, 0.68, 0.52, cz + 0.010, 0.044),
        _cowling_cap(-1.02, 0.62, 0.48, cz + 0.004, 0.032),
    ]
    b.loft_sections(top_secs, mat="ty_hull_ceramic_white", bucket="plate", cap_start=True, cap_end=True, closed_ring=True)

    # Transverse titanium panel-seam rib bands + Tier-3 dorsal rivet seams & recessed hex inspection hatches
    for rx, rry, rrz, rzc in ((+0.55, 0.73, 0.57, cz + 0.025), (-0.34, 0.71, 0.55, cz + 0.020)):
        b.box((rx, 0.0, rzc + rrz + 0.066), (0.065, rry * 1.18, 0.016), "ty_hull_gunmetal", bucket="fine")
        t3.add_rivet_seam_strip(
            ad, p0=(rx, -rry * 0.56, rzc + rrz + 0.060), p1=(rx, +rry * 0.56, rzc + rrz + 0.060),
            width=0.048, thick=0.008, pitch=0.18, rivet_r=0.005, up=(0.0, 0.0, 1.0),
            strip_mat="frame", rivet_mat="chrome",
        )
    for sy in (-1.0, 1.0):
        t3.add_recessed_hex_bolt_plate(
            ad, center=(+0.12, sy * 0.30, cz + 0.660), width=0.42, height=0.20, thick=0.016,
            cols=3, rows=2, bolt_r=0.007, plate_mat="frame", bolt_mat="chrome",
        )

    # Flanks: amber livery stripes, Tier-3 recessed louver grilles, cooling fin heatsinks, braided propellant looms & stencils
    for sy in (-1.0, 1.0):
        rot_y = (0.0, 0.0, 0.0 if sy < 0 else math.pi)
        b.box((0.05, sy * 0.765, cz + 0.14), (1.76, 0.034, 0.095), "ty_hull_accent_amber", bucket="fine")
        t3.add_angled_louver_vent_grille(
            ad, center=(+0.36, sy * 0.720, cz - 0.14), width=0.72, height=0.22, depth=0.052,
            blade_count=7, angle_deg=30.0, rot=rot_y,
            frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark", bolt_mat="chrome",
        )
        t3.add_cooling_fin_heatsink_block(
            ad, center=(-0.48, sy * 0.680, cz + 0.02), width=0.46, depth=0.085, height=0.18,
            fin_count=10, rot=rot_y, fin_mat="gunmetal", base_mat="dark", pipe_mat="copper", clamp_mat="chrome",
        )
        t3.add_braided_hose_loom(
            ad,
            p0=(+0.96, sy * 0.65, cz - 0.34),
            p1=(+0.32, sy * 0.71, cz - 0.36),
            p2=(-0.38, sy * 0.68, cz - 0.34),
            p3=(-1.04, sy * 0.56, cz - 0.24),
            radius=0.018, strands=2, segs=16, ring_segs=8, n_clamps=2,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        )
        t3.add_flanged_pipe_elbow_manifold(
            ad, center=(-0.92, sy * 0.56, cz - 0.26), pipe_r=0.032, bend_r=0.095, angle_deg=90.0,
            bolt_count=6, rot=(sy * math.pi * 0.5, math.pi * 0.5, 0.0),
            pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        b.stencil_quad((-0.48, sy * 0.735, cz - 0.14), 0.54, 0.15, region="danger_exhaust", facing="+Y" if sy > 0 else "-Y")

    # Dorsal spine stabilizer fin + wing-root inboard mounting pylon pad + structural gussets
    b.chamfer_box((0.05, 0.0, cz + 0.69), (1.56, 0.22, 0.09), cut=0.03, mat="ty_hull_slate", bucket="mech")
    b.chamfer_box((0.0, 0.0, 0.10), (1.30, 0.64, 0.20), cut=0.04, mat="ty_int_frame_dark", bucket="heavy")
    for sy in (-1.0, 1.0):
        t3.add_gusset_bracket_rib(
            ad, center=(0.0, sy * 0.32, 0.18), length=0.18, height=0.16, thick=0.022,
            flange_w=0.060, lightening_holes=1,
            rot=(0.0, 0.0, math.pi * 0.5 if sy > 0 else -math.pi * 0.5),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )

    # FORWARD DIVERTERLESS INTAKE COWL (+X) + bolted intake flange + compressor rotor
    b.ring((+1.54, 0.0, cz), 0.54, 0.42, 0.26, "ty_titanium_bare", segs=28, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
    b.ring((+1.24, 0.0, cz), 0.45, 0.41, 0.56, "ty_armor_carbon", segs=28, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
    b.cylinder((+0.96, 0.0, cz), 0.42, 0.06, "ty_armor_carbon", segs=24, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))
    b.compressor_rotor((+1.36, 0.0, cz), radius=0.40, n_blades=16, rot=(0.0, math.pi * 0.5, 0.0))
    b.box((+1.52, 0.0, cz), (0.28, 0.84, 0.038), "ty_hull_gunmetal", bucket="mech")
    t3.add_machined_anchor_flange(
        ad, center=(+1.42, 0.0, cz), outer_r=0.52, inner_r=0.42, height=0.065,
        bolt_count=8, gusset_count=0, rot=(0.0, math.pi * 0.5, 0.0),
        mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )

    # AFT VECTORING EXHAUST ASSEMBLY (-X): HOLLOW heat-blued throat + ion core + 8 articulated petals
    b.ring((-1.16, 0.0, cz), 0.56, 0.44, 0.24, "ty_titanium_bare", segs=32, bucket="mech", rot=(0.0, math.pi * 0.5, 0.0))
    b.ring((-1.36, 0.0, cz), 0.46, 0.40, 0.56, "ty_titanium_heatblued", segs=32, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    b.cylinder((-1.08, 0.0, cz), 0.40, 0.08, "ty_emi_ion_blue", segs=32, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))
    b.ring((-1.26, 0.0, cz), 0.37, 0.31, 0.08, "ty_emi_ion_blue", segs=32, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))
    b.ring((-1.44, 0.0, cz), 0.33, 0.28, 0.07, "ty_emi_cyan", segs=32, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))
    b.lathe([(0.16, 0.0), (0.12, 0.16), (0.04, 0.34)], center=(-1.10, 0.0, cz), segs=24, mat="ty_titanium_heatblued", bucket="smooth", rot=(0.0, -math.pi * 0.5, 0.0), closed=False)
    for fi in range(6):
        fa = 2.0 * math.pi * fi / 6
        b.push_tr((-1.32, 0.0, cz), (fa, 0.0, 0.0))
        b.box((0.0, 0.23, 0.0), (0.18, 0.26, 0.022), "ty_hull_gunmetal", bucket="fine")
        b.pop_xform()

    n_petals = 8
    for i in range(n_petals):
        a = 2.0 * math.pi * i / n_petals + math.pi / 8
        b.push_tr((-1.18, 0.0, cz), (a, 0.0, 0.0))
        b.push_tr((0.0, 0.49, 0.0), (0.0, 0.0, -0.14))
        b.chamfer_box((-0.28, 0.015, 0.0), (0.58, 0.048, 0.30), cut=0.016, mat="ty_hull_gunmetal", bucket="plate")
        b.box((-0.26, -0.018, 0.0), (0.54, 0.020, 0.25), "ty_titanium_heatblued", bucket="fine")
        b.box((-0.26, 0.044, 0.0), (0.48, 0.018, 0.036), "ty_titanium_bare", bucket="fine")
        b.pop_xform()
        # Tier-3 multi-stage telescoping hydraulic vectoring actuator w/ clevis yokes & bleed nipple!
        t3.add_telescoping_hydraulic_piston(
            ad, p0=(0.12, 0.54, 0.0), p1=(-0.42, 0.47, 0.0), barrel_r=0.024, extend_frac=0.46, stages=1,
            barrel_mat="gunmetal", collar_mat="accent", rod_mat="chrome", seal_mat="rubber",
        )
        b.pop_xform()


def build_ty_ext_rcs_thruster_quad(b: ShipKitBuilder) -> None:
    """30. Flush recessed 4-axis maneuvering RCS thruster block w/ Tier-3 valve manifold, propellant looms & heatsink."""
    ad = _ty_ad(b)
    b.chamfer_box((0.0, 0.0, 0.04), (0.68, 0.58, 0.08), cut=0.14, mat="ty_armor_carbon", bucket="plate")
    b.chamfer_box((0.0, 0.0, 0.095), (0.60, 0.50, 0.09), cut=0.12, mat="ty_hull_gunmetal", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 0.11), (0.44, 0.36, 0.08), cut=0.08, mat="ty_armor_carbon", bucket="mech")

    # Perimeter Tier-3 aerospace rivet seam strips framing the recessed RCS collar
    for sy in (-1.0, 1.0):
        t3.add_rivet_seam_strip(
            ad, p0=(-0.21, sy * 0.225, 0.136), p1=(+0.21, sy * 0.225, 0.136),
            width=0.038, thick=0.006, pitch=0.068, rivet_r=0.0045, up=(0.0, 0.0, 1.0),
            strip_mat="frame", rivet_mat="chrome",
        )
    for sx in (-1.0, 1.0):
        t3.add_rivet_seam_strip(
            ad, p0=(sx * 0.265, -0.15, 0.136), p1=(sx * 0.265, +0.15, 0.136),
            width=0.038, thick=0.006, pitch=0.068, rivet_r=0.0045, up=(0.0, 0.0, 1.0),
            strip_mat="frame", rivet_mat="chrome",
        )

    # 4 lathe-turned conical maneuvering vernier burn nozzles + braided micro propellant feed hoses!
    nozzle_prof = [(0.022, 0.0), (0.042, 0.045), (0.056, 0.115), (0.046, 0.115), (0.028, 0.035), (0.014, 0.015)]
    nozzle_specs = [
        ((+0.15, 0.0, 0.10), (0.0, +0.62, 0.0)),
        ((-0.15, 0.0, 0.10), (0.0, -0.62, 0.0)),
        ((0.0, +0.11, 0.10), (-0.52, 0.0, 0.0)),
        ((0.0, -0.11, 0.10), (+0.52, 0.0, 0.0)),
    ]
    for npos, nrot in nozzle_specs:
        b.lathe(nozzle_prof, center=npos, segs=20, mat="ty_titanium_heatblued", bucket="smooth", rot=nrot, closed=True)
        b.push_tr(npos, nrot)
        b.cylinder((0.0, 0.0, 0.032), 0.024, 0.018, "ty_emi_cyan", segs=16, bucket="raw")
        b.pop_xform()
        # Braided propellant micro-hose from central manifold to each thruster valve
        t3.add_braided_hose_loom(
            ad,
            p0=(npos[0] * 0.28, npos[1] * 0.28, 0.125),
            p1=(npos[0] * 0.52, npos[1] * 0.52, 0.155),
            p2=(npos[0] * 0.78, npos[1] * 0.78, 0.145),
            p3=(npos[0] * 0.92, npos[1] * 0.92, 0.115),
            radius=0.008, strands=2, segs=12, ring_segs=8, n_clamps=1,
            hose_mat="rubber", braid_mat="copper", clamp_mat="chrome", accent_mat="brass",
        )

    # Central machined anchor valve manifold + twin recessed hex inspection plates + compact thermal fin sinks!
    t3.add_machined_anchor_flange(
        ad, center=(0.0, 0.0, 0.118), outer_r=0.088, inner_r=0.044, height=0.042,
        bolt_count=6, gusset_count=4, mat="frame", gasket_mat="dark", bolt_mat="chrome",
    )
    b.chamfer_box((0.0, 0.0, 0.14), (0.12, 0.10, 0.06), cut=0.015, mat="ty_titanium_bare", bucket="fine")
    b.box((0.0, 0.0, 0.172), (0.065, 0.022, 0.010), "ty_hull_accent_amber", bucket="fine")
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            t3.add_recessed_hex_bolt_plate(
                ad, center=(sx * 0.17, sy * 0.135, 0.136), width=0.11, height=0.085, thick=0.012,
                cols=2, rows=2, bolt_r=0.006, plate_mat="gunmetal", bolt_mat="chrome",
            )
    # Recessed miniature cooling fin blocks in diagonal corners of cavity
    for sx in (-1.0, 1.0):
        t3.add_cooling_fin_heatsink_block(
            ad, center=(sx * 0.16, 0.0, 0.118), width=0.08, depth=0.032, height=0.12,
            fin_count=7, rot=(math.pi * 0.5, 0.0, math.pi * 0.5),
            fin_mat="gunmetal", base_mat="dark", pipe_mat="copper", clamp_mat="chrome",
        )


def build_ty_ext_intake_scoop_cowl(b: ShipKitBuilder) -> None:
    """31. Sharp supersonic diverterless dorsal/cheek intake scoop w/ Tier-3 louvers, intercoolers, hatches & seams."""
    ad = _ty_ad(b)
    outer_secs = [
        [(+1.05, -0.56, 0.12), (+1.05, +0.56, 0.12), (+1.05, +0.46, 0.78), (+1.05, -0.46, 0.78)],
        [(+0.50, -0.58, 0.00), (+0.50, +0.58, 0.00), (+0.50, +0.48, 0.86), (+0.50, -0.48, 0.86)],
        [(-0.35, -0.54, 0.00), (-0.35, +0.54, 0.00), (-0.35, +0.40, 0.70), (-0.35, -0.40, 0.70)],
        [(-1.05, -0.42, 0.00), (-1.05, +0.42, 0.00), (-1.05, +0.26, 0.24), (-1.05, -0.26, 0.24)],
    ]
    b.loft_sections(outer_secs, mat="ty_hull_ceramic_white", bucket="heavy", cap_start=False)
    mouth_out = [(-0.58, 0.06), (0.58, 0.06), (0.48, 0.84), (-0.48, 0.84)]
    mouth_in  = [(-0.46, 0.14), (0.46, 0.14), (0.39, 0.74), (-0.39, 0.74)]
    b.hollow_frame_extrude(mouth_out, mouth_in, 0.28, axis="X", center=(0.94, 0.0, 0.0), mat="ty_hull_gunmetal", bucket="heavy")
    b.box((0.46, 0.0, 0.44), (0.86, 0.86, 0.56), "ty_armor_carbon", bucket="mech")

    # Supersonic boundary-layer diverter splitter ramp + stator vanes + compressor rotor
    splitter_pts = [(+0.25, 0.14), (+1.18, 0.42), (+0.25, 0.74)]
    b.extrude_poly(splitter_pts, 0.09, axis="Y", center=(0.0, 0.0, 0.0), mat="ty_titanium_bare", bucket="mech")
    for sy in (-0.32, -0.18, 0.18, 0.32):
        b.box((0.76, sy, 0.44), (0.42, 0.018, 0.56), "ty_titanium_bare", bucket="fine", rot=(0.0, 0.0, 0.12 if sy > 0 else -0.12))
    b.compressor_rotor((0.44, 0.0, 0.44), radius=0.31, n_blades=16, rot=(0.0, math.pi * 0.5, 0.0))

    # Tier-3 Dorsal bypass bleed louver grille + hinged compressor inspection hatch + rivet seams!
    t3.add_angled_louver_vent_grille(
        ad, center=(-0.18, 0.0, 0.72), width=0.64, height=0.52, depth=0.055,
        blade_count=8, angle_deg=34.0, rot=(-math.pi * 0.5, 0.0, 0.0),
        frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark", bolt_mat="chrome",
    )
    t3.add_recessed_hex_bolt_plate(
        ad, center=(+0.48, 0.0, 0.830), width=0.52, height=0.46, thick=0.014,
        cols=3, rows=2, bolt_r=0.007, plate_mat="frame", bolt_mat="chrome",
    )
    t3.add_hinge_knuckle_pin(
        ad, center=(+0.48, +0.23, 0.840), length=0.28, leaf_w=0.045, leaf_t=0.008,
        knuckle_r=0.009, knuckles=5, rot=(math.pi * 0.5, 0.0, math.pi * 0.5),
        mat="gunmetal", pin_mat="chrome",
    )
    t3.add_compression_latch_handle(
        ad, center=(+0.48, -0.14, 0.822), width=0.12, height=0.14, depth=0.020,
        rot=(math.pi * 0.5, 0.0, 0.0), housing_mat="dark", paddle_mat="accent", pin_mat="chrome",
    )
    for sy in (-1.0, 1.0):
        rot_y = (0.0, 0.0, 0.0 if sy < 0 else math.pi)
        b.box((0.78, sy * 0.56, 0.46), (0.14, 0.032, 0.54), "ty_hull_accent_amber", bucket="fine")
        b.stencil_quad((0.12, sy * 0.57, 0.34), 0.52, 0.14, region="danger_exhaust", facing="+Y" if sy > 0 else "-Y")
        # Flank Tier-3 boundary-layer bleed louvers + cheek inspection plates + intercooler heatsinks + rivet seams
        t3.add_angled_louver_vent_grille(
            ad, center=(-0.44, sy * 0.49, 0.34), width=0.48, height=0.22, depth=0.048,
            blade_count=6, angle_deg=32.0, rot=rot_y,
            frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark", bolt_mat="chrome",
        )
        t3.add_recessed_hex_bolt_plate(
            ad, center=(+0.34, sy * 0.535, 0.52), width=0.34, height=0.24, thick=0.016,
            cols=3, rows=2, bolt_r=0.007, rot=(sy * -math.pi * 0.5, 0.0, 0.0),
            plate_mat="frame", bolt_mat="chrome",
        )
        t3.add_cooling_fin_heatsink_block(
            ad, center=(+0.02, sy * 0.515, 0.14), width=0.44, depth=0.068, height=0.16,
            fin_count=12, rot=rot_y, fin_mat="gunmetal", base_mat="dark", pipe_mat="copper", clamp_mat="chrome",
        )
        t3.add_rivet_seam_strip(
            ad, p0=(+0.88, sy * 0.44, 0.78), p1=(-0.32, sy * 0.38, 0.69),
            width=0.044, thick=0.008, pitch=0.11, rivet_r=0.005, up=(0.0, 0.0, 1.0),
            strip_mat="gunmetal", rivet_mat="chrome",
        )
        t3.add_braided_hose_loom(
            ad,
            p0=(+0.54, sy * 0.50, 0.14),
            p1=(+0.12, sy * 0.54, 0.16),
            p2=(-0.28, sy * 0.50, 0.18),
            p3=(-0.68, sy * 0.44, 0.14),
            radius=0.014, strands=2, segs=16, ring_segs=8, n_clamps=2,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        )
        t3.add_gusset_bracket_rib(
            ad, center=(-0.78, sy * 0.36, 0.06), length=0.24, height=0.20, thick=0.020,
            flange_w=0.056, lightening_holes=1, rot=(0.0, 0.0, math.pi if sy < 0 else math.pi),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )


def build_ty_ext_hull_armor_plate_panel(b: ShipKitBuilder) -> None:
    """32. Chamfered layered composite hull armor tile w/ Tier-3 recessed hatch, tie-down pans, louvers & rivet seams."""
    ad = _ty_ad(b)
    # Heavy carbon-composite structural sub-hull frame (2.20m x 1.45m, Z strictly in [0.00, 0.184]!)
    b.chamfer_box((0.0, 0.0, 0.045), (2.20, 1.45, 0.09), cut=0.06, mat="ty_armor_carbon", bucket="heavy")
    b.chamfer_box((-0.52, 0.18, 0.115), (1.06, 0.96, 0.065), cut=0.045, mat="ty_hull_ceramic_white", bucket="plate")
    b.chamfer_box((+0.55, 0.18, 0.115), (1.00, 0.96, 0.065), cut=0.045, mat="ty_hull_ceramic_white", bucket="plate")
    b.chamfer_box((0.0, -0.48, 0.110), (2.10, 0.34, 0.058), cut=0.035, mat="ty_hull_gunmetal", bucket="plate")
    b.chamfer_box((+0.54, 0.32, 0.155), (0.76, 0.48, 0.034), cut=0.040, mat="ty_hull_slate", bucket="mech")
    b.box((0.0, -0.34, 0.146), (2.06, 0.088, 0.016), "ty_hull_accent_amber", bucket="fine")
    b.box((0.0, -0.46, 0.144), (2.06, 0.026, 0.012), "ty_hull_accent_crimson", bucket="fine")

    # Tier-3 Recessed bolted maintenance hatch on left plate w/ knuckle hinges & flush compression paddle latches!
    b.chamfer_box((-0.52, 0.30, 0.136), (0.64, 0.50, 0.028), cut=0.035, mat="ty_hull_gunmetal", bucket="mech")
    t3.add_recessed_hex_bolt_plate(
        ad, center=(-0.52, 0.30, 0.140), width=0.56, height=0.42, thick=0.014,
        cols=4, rows=3, bolt_r=0.008, plate_mat="frame", bolt_mat="chrome",
    )
    for hx in (-0.66, -0.38):
        t3.add_hinge_knuckle_pin(
            ad, center=(hx, 0.52, 0.148), length=0.14, leaf_w=0.036, leaf_t=0.007,
            knuckle_r=0.008, knuckles=5, rot=(math.pi * 0.5, 0.0, math.pi * 0.5),
            mat="gunmetal", pin_mat="chrome",
        )
    for lx in (-0.68, -0.36):
        t3.add_compression_latch_handle(
            ad, center=(lx, 0.18, 0.142), width=0.11, height=0.13, depth=0.020,
            rot=(math.pi * 0.5, 0.0, 0.0), housing_mat="dark", paddle_mat="accent", pin_mat="chrome",
        )

    # Tier-3 Recessed thermal louver vent & cooling heatsink inset on right applique armor plate!
    t3.add_angled_louver_vent_grille(
        ad, center=(+0.54, 0.34, 0.166), width=0.44, height=0.28, depth=0.032,
        blade_count=7, angle_deg=30.0, rot=(-math.pi * 0.5, 0.0, 0.0),
        frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark", bolt_mat="chrome",
    )
    t3.add_recessed_hex_bolt_plate(
        ad, center=(+0.54, -0.48, 0.134), width=0.62, height=0.22, thick=0.014,
        cols=4, rows=2, bolt_r=0.007, plate_mat="gunmetal", bolt_mat="chrome",
    )
    t3.add_recessed_hex_bolt_plate(
        ad, center=(-0.54, -0.48, 0.134), width=0.62, height=0.22, thick=0.014,
        cols=4, rows=2, bolt_r=0.007, plate_mat="gunmetal", bolt_mat="chrome",
    )

    # 4 Flush aerospace tie-down / crane-hoist D-ring recess pans in panel corners!
    for dx in (-0.90, +0.90):
        for dy in (-0.52, +0.52):
            t3.add_tie_down_d_ring_recess(
                ad, center=(dx, dy, 0.146), size=0.18, depth=0.032, ring_r=0.048,
                pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
            )

    # Full perimeter + central splice Tier-3 aerospace rivet seam strips!
    t3.add_rivet_seam_strip(
        ad, p0=(+0.02, -0.26, 0.144), p1=(+0.02, +0.62, 0.144),
        width=0.048, thick=0.007, pitch=0.080, rivet_r=0.005, up=(0.0, 0.0, 1.0),
        strip_mat="gunmetal", rivet_mat="chrome",
    )
    for sy in (-0.26, +0.62):
        t3.add_rivet_seam_strip(
            ad, p0=(-0.98, sy, 0.144), p1=(+0.98, sy, 0.144),
            width=0.046, thick=0.007, pitch=0.10, rivet_r=0.005, up=(0.0, 0.0, 1.0),
            strip_mat="frame", rivet_mat="chrome",
        )
    for sx in (-1.00, +1.00):
        t3.add_rivet_seam_strip(
            ad, p0=(sx, -0.24, 0.144), p1=(sx, +0.60, 0.144),
            width=0.046, thick=0.007, pitch=0.095, rivet_r=0.005, up=(0.0, 0.0, 1.0),
            strip_mat="frame", rivet_mat="chrome",
        )
    b.stencil_quad((-0.52, -0.14, 0.152), 0.56, 0.16, region="no_step", facing="+Z")
    b.stencil_quad((+0.54, -0.14, 0.152), 0.62, 0.17, region="tessel_badge", facing="+Z")


def build_ty_ext_radiator_fin_bank(b: ShipKitBuilder) -> None:
    """33. Recessed fold-out thermal heat-sink radiator louvers w/ Tier-3 fin blocks, flanged manifolds & telescoping rams."""
    ad = _ty_ad(b)
    outer = [(-0.95, -0.52), (0.95, -0.52), (0.95, 0.52), (-0.95, 0.52)]
    inner = [(-0.82, -0.40), (0.82, -0.40), (0.82, 0.40), (-0.82, 0.40)]
    b.hollow_frame_extrude(outer, inner, 0.20, axis="Z", center=(0.0, 0.0, 0.10), mat="ty_hull_gunmetal", bucket="heavy")
    b.box((0.0, 0.0, 0.025), (1.84, 0.98, 0.05), "ty_armor_carbon", bucket="heavy")
    b.box((0.0, 0.0, 0.068), (1.54, 0.72, 0.025), "ty_emi_radiator_cherry", bucket="raw")
    for my in (-0.28, 0.28):
        b.tube((-0.80, my, 0.11), (0.80, my, 0.11), 0.026, "ty_copper_coil", segs=14)

    # Flanged coolant header manifolds + braided thermal transfer looms + shutoff handwheel inside recess bay!
    for sx in (-1.0, 1.0):
        t3.add_flanged_pipe_elbow_manifold(
            ad, center=(sx * 0.72, -0.26, 0.125), pipe_r=0.024, bend_r=0.068, angle_deg=90.0,
            bolt_count=6, rot=(0.0, sx * math.pi * 0.5, 0.0),
            pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
        )
        t3.add_braided_hose_loom(
            ad,
            p0=(sx * 0.76, +0.26, 0.11),
            p1=(sx * 0.78, +0.08, 0.14),
            p2=(sx * 0.78, -0.10, 0.14),
            p3=(sx * 0.76, -0.26, 0.11),
            radius=0.014, strands=2, segs=14, ring_segs=8, n_clamps=2,
            hose_mat="rubber", braid_mat="copper", clamp_mat="chrome", accent_mat="brass",
        )
        t3.add_recessed_hex_bolt_plate(
            ad, center=(sx * 0.885, 0.0, 0.195), width=0.11, height=0.72, thick=0.014,
            cols=2, rows=4, bolt_r=0.007, plate_mat="frame", bolt_mat="chrome",
        )
    t3.add_rotary_handwheel_valve(
        ad, center=(-0.74, 0.0, 0.085), radius=0.068, spokes=4, stem_h=0.085,
        wheel_mat="accent_red", body_mat="gunmetal", stem_mat="chrome", nut_mat="brass",
    )

    # Fold-out hinged thermal louver bank deployed 12 deg open w/ 3 Tier-3 dense heatsink fin matrices!
    b.push_tr((0.0, 0.36, 0.18), (math.radians(-12.0), 0.0, 0.0))
    b.hollow_frame_extrude(
        [(-0.80, -0.74), (0.80, -0.74), (0.80, 0.04), (-0.80, 0.04)],
        [(-0.74, -0.68), (0.74, -0.68), (0.74, -0.02), (-0.74, -0.02)],
        0.055, axis="Z", center=(0.0, 0.0, 0.0), mat="ty_hull_slate", bucket="mech",
    )
    for bx in (-0.48, 0.0, +0.48):
        t3.add_cooling_fin_heatsink_block(
            ad, center=(bx, -0.35, -0.022), width=0.44, depth=0.044, height=0.52,
            fin_count=12, rot=(math.pi * 0.5, 0.0, 0.0),
            fin_mat="gunmetal", base_mat="dark", pipe_mat="copper", clamp_mat="chrome",
        )
    for sy in (-0.54, -0.35, -0.16):
        b.tube((-0.74, sy, 0.0), (0.74, sy, 0.0), 0.010, "ty_titanium_bare", segs=10)
    b.pop_xform()

    # Heavy Tier-3 knuckle hinges + telescoping hydraulic deployment actuators + perimeter rivet seams!
    for sx in (-0.64, 0.64):
        t3.add_hinge_knuckle_pin(
            ad, center=(sx, 0.42, 0.19), length=0.20, leaf_w=0.055, leaf_t=0.012,
            knuckle_r=0.016, knuckles=5, rot=(math.pi * 0.5, 0.0, math.pi * 0.5),
            mat="gunmetal", pin_mat="chrome",
        )
        t3.add_telescoping_hydraulic_piston(
            ad, p0=(sx, -0.36, 0.08), p1=(sx, -0.32, 0.285), barrel_r=0.020, extend_frac=0.48, stages=2,
            barrel_mat="gunmetal", collar_mat="accent", rod_mat="chrome", seal_mat="rubber",
        )
    for sy in (-0.46, +0.46):
        t3.add_rivet_seam_strip(
            ad, p0=(-0.86, sy, 0.198), p1=(+0.86, sy, 0.198),
            width=0.048, thick=0.007, pitch=0.11, rivet_r=0.005, up=(0.0, 0.0, 1.0),
            strip_mat="frame", rivet_mat="chrome",
        )
    b.stencil_quad((0.0, -0.46, 0.204), 0.56, 0.095, region="danger_exhaust", facing="+Z")


def build_ty_ext_landing_gear_strut(b: ShipKitBuilder) -> None:
    """34. Articulating heavy oleo-pneumatic landing leg w/ Tier-3 telescoping actuators, braided looms, gussets & optics."""
    ad = _ty_ad(b)
    # 1. WIDE ARTICULATED NON-SLIP LANDING SKID PAD (Z = 0.00..0.16)
    skid_pts = [(-0.56, 0.06), (-0.42, 0.0), (+0.42, 0.0), (+0.56, 0.06), (+0.50, 0.14), (-0.50, 0.14)]
    b.extrude_poly(skid_pts, 0.66, axis="Y", center=(0.0, 0.0, 0.0), mat="ty_hull_gunmetal", bucket="heavy")
    for sx in (-0.24, 0.0, 0.24):
        b.box((sx, 0.0, 0.012), (0.18, 0.60, 0.024), "ty_hose_rubber", bucket="fine")
    for sy in (-0.33, 0.33):
        b.box((0.0, sy, 0.085), (0.82, 0.035, 0.045), "ty_hazard_yellow", bucket="fine")
    b.clevis_yoke((0.0, 0.0, 0.14), width=0.28, depth=0.26, pin_r=0.042, mat="ty_hull_slate")
    # Tier-3 Tie-down D-ring pans + structural web gussets on skid pad shoulders
    for sx in (-0.34, +0.34):
        t3.add_tie_down_d_ring_recess(
            ad, center=(sx, 0.0, 0.142), size=0.18, depth=0.034, ring_r=0.048,
            pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
        )
        t3.add_gusset_bracket_rib(
            ad, center=(sx * 0.42, 0.0, 0.14), length=0.18, height=0.14, thick=0.022,
            flange_w=0.065, lightening_holes=1, rot=(0.0, 0.0, 0.0 if sx > 0 else math.pi),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )

    # 2. MAIN OLEO-PNEUMATIC SHOCK STRUT + machined anchor collar flanges + twin flanking damper rams!
    b.cylinder((0.0, 0.0, 0.60), 0.072, 0.62, "ty_chrome_rod", segs=22, bucket="smooth")
    b.cylinder((0.0, 0.0, 1.18), 0.115, 0.72, "ty_hull_gunmetal", segs=22, bucket="heavy")
    b.ring((0.0, 0.0, 0.84), 0.132, 0.080, 0.085, "ty_hull_accent_amber", segs=22, bucket="mech")
    b.helical_coil((0.0, 0.0, 0.64), coil_r=0.112, height=0.40, turns=5.5, tube_r=0.020, mat="ty_hull_slate")
    t3.add_machined_anchor_flange(
        ad, center=(0.0, 0.0, 1.42), outer_r=0.17, inner_r=0.11, height=0.062,
        bolt_count=8, gusset_count=4, rot=(math.pi, 0.0, 0.0),
        mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    for sx in (-1.0, 1.0):
        t3.add_telescoping_hydraulic_piston(
            ad, p0=(sx * 0.165, -0.02, 1.38), p1=(sx * 0.150, -0.02, 0.42),
            barrel_r=0.026, extend_frac=0.45, stages=2,
            barrel_mat="frame", collar_mat="accent", rod_mat="chrome", seal_mat="rubber",
        )

    # 3. ARTICULATED SCISSOR TORQUE LINK + bolted knee clamp plates
    b.beam((0.0, -0.10, 0.90), (0.0, -0.32, 0.64), 0.068, 0.042, "ty_titanium_bare", bucket="mech")
    b.beam((0.0, -0.32, 0.64), (0.0, -0.10, 0.36), 0.068, 0.042, "ty_titanium_bare", bucket="mech")
    b.cylinder((0.0, -0.32, 0.64), 0.032, 0.11, "ty_chrome_rod", segs=14, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))

    # 4. UPPER RETRACT TRUNNION + Tier-3 TELESCOPING DRAG BRACE + BRAIDED HYDRAULIC LOOMS + TAXI LIGHTS!
    b.chamfer_box((0.0, 0.0, 1.56), (0.46, 0.42, 0.20), cut=0.04, mat="ty_int_frame_dark", bucket="heavy")
    b.cylinder((0.0, 0.0, 1.56), 0.056, 0.56, "ty_chrome_rod", segs=18, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    t3.add_telescoping_hydraulic_piston(
        ad, p0=(0.0, 0.44, 1.54), p1=(0.0, 0.10, 0.88), barrel_r=0.042, extend_frac=0.46, stages=2,
        barrel_mat="gunmetal", collar_mat="accent", rod_mat="chrome", seal_mat="rubber",
    )
    b.chamfer_box((0.0, 0.44, 1.56), (0.24, 0.24, 0.16), cut=0.03, mat="ty_hull_gunmetal", bucket="mech")
    for sx in (-1.0, 1.0):
        t3.add_braided_hose_loom(
            ad,
            p0=(sx * 0.12, 0.08, 1.46),
            p1=(sx * 0.22, 0.18, 1.05),
            p2=(sx * 0.18, 0.12, 0.62),
            p3=(sx * 0.11, 0.04, 0.28),
            radius=0.015, strands=2, segs=18, ring_segs=10, n_clamps=3,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        )
        t3.add_gusset_bracket_rib(
            ad, center=(sx * 0.14, 0.18, 1.46), length=0.22, height=0.14, thick=0.020,
            flange_w=0.054, lightening_holes=1, rot=(math.pi, 0.0, math.pi * 0.5),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
    # Weight-on-wheels avionics junction box + opaque baffled taxi spotlight lenses!
    t3.add_cable_gland_junction_box(
        ad, center=(0.0, 0.13, 1.18), width=0.18, height=0.20, depth=0.070,
        glands_bottom=2, glands_side=1, rot=(0.0, 0.0, math.pi),
        box_mat="frame", lid_mat="gunmetal", gland_mat="brass", led_mat="emi_amber",
    )
    b.box((0.0, -0.14, 1.12), (0.28, 0.10, 0.11), "ty_hull_gunmetal", bucket="mech")
    for lx in (-0.075, 0.075):
        t3.add_holo_projector_emitter_lens(
            ad, center=(lx, -0.18, 1.12), radius=0.042, height=0.044,
            rot=(math.pi * 0.5, 0.0, 0.0),
            housing_mat="gunmetal", baffle_mat="dark", ring_mat="chrome", emitter_mat="emi_warm",
        )


def build_ty_ext_wing_weapon_pylon(b: ShipKitBuilder) -> None:
    """35. Low-drag stealth underwing hardpoint pylon w/ Tier-3 sway braces, braided umbilical, junction box & hatches."""
    ad = _ty_ad(b)
    pylon_secs = [
        [(+0.88, -0.02, 0.50), (+0.88, +0.02, 0.50), (+0.62, +0.06, 0.06), (+0.62, -0.06, 0.06)],
        [(+0.34, -0.12, 0.50), (+0.34, +0.12, 0.50), (+0.26, +0.10, 0.04), (+0.26, -0.10, 0.04)],
        [(-0.44, -0.12, 0.50), (-0.44, +0.12, 0.50), (-0.42, +0.10, 0.04), (-0.42, -0.10, 0.04)],
        [(-0.88, -0.03, 0.50), (-0.88, +0.03, 0.50), (-0.72, +0.04, 0.14), (-0.72, -0.04, 0.14)],
    ]
    b.loft_sections(pylon_secs, mat="ty_hull_gunmetal", bucket="heavy")
    b.chamfer_box((0.0, 0.0, 0.49), (1.66, 0.30, 0.065), cut=0.04, mat="ty_hull_ceramic_white", bucket="plate")

    for sy in (-1.0, 1.0):
        rot_y = (0.0, 0.0, 0.0 if sy < 0 else math.pi)
        b.box((-0.06, sy * 0.118, 0.30), (0.86, 0.018, 0.055), "ty_hull_accent_amber", bucket="fine")
        b.stencil_quad((-0.06, sy * 0.124, 0.18), 0.38, 0.095, region="no_step", facing="+Y" if sy > 0 else "-Y")
        # Tier-3 flank arming access plates, rivet seams, cooling louvers & latch handles!
        t3.add_rivet_seam_strip(
            ad, p0=(+0.44, sy * 0.115, 0.42), p1=(-0.48, sy * 0.115, 0.42),
            width=0.040, thick=0.007, pitch=0.085, rivet_r=0.0045, up=(0.0, sy, 0.0),
            strip_mat="frame", rivet_mat="chrome",
        )
        t3.add_recessed_hex_bolt_plate(
            ad, center=(-0.22, sy * 0.112, 0.24), width=0.34, height=0.16, thick=0.014,
            cols=3, rows=2, bolt_r=0.0065, rot=(sy * -math.pi * 0.5, 0.0, 0.0),
            plate_mat="frame", bolt_mat="chrome",
        )
        t3.add_angled_louver_vent_grille(
            ad, center=(+0.24, sy * 0.112, 0.24), width=0.28, height=0.14, depth=0.032,
            blade_count=5, angle_deg=30.0, rot=rot_y,
            frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark", bolt_mat="chrome",
        )
        t3.add_compression_latch_handle(
            ad, center=(-0.44, sy * 0.116, 0.24), width=0.085, height=0.11, depth=0.022,
            rot=rot_y, housing_mat="dark", paddle_mat="accent", pin_mat="chrome",
        )

    # Underside machined ordnance ejector rail + forged sway braces + Tier-3 hydraulic sway tensioners!
    b.chamfer_box((-0.06, 0.0, 0.045), (1.32, 0.16, 0.075), cut=0.02, mat="ty_titanium_bare", bucket="mech")
    for sx in (-0.36, +0.26):
        b.clevis_yoke((sx, 0.0, 0.04), rot=(math.pi, 0.0, 0.0), width=0.14, depth=0.12, pin_r=0.020, mat="ty_hull_slate")
        for sy in (-1.0, 1.0):
            b.beam((sx, sy * 0.06, 0.10), (sx, sy * 0.17, -0.02), 0.032, 0.028, "ty_titanium_bare", bucket="mech")
            b.cylinder((sx, sy * 0.17, -0.03), 0.026, 0.020, "ty_hose_rubber", segs=12, bucket="fine")
            t3.add_gusset_bracket_rib(
                ad, center=(sx, sy * 0.08, 0.10), length=0.11, height=0.10, thick=0.016,
                flange_w=0.040, lightening_holes=1, rot=(math.pi, 0.0, math.pi * 0.5 if sy > 0 else -math.pi * 0.5),
                mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
            )
    # Tier-3 braided umbilical ordnance bus + stores-management junction box + pneumatic manifold elbow!
    t3.add_braided_hose_loom(
        ad,
        p0=(-0.46, 0.09, 0.42),
        p1=(-0.54, 0.14, 0.24),
        p2=(-0.50, 0.13, 0.09),
        p3=(-0.36, 0.06, 0.04),
        radius=0.018, strands=2, segs=16, ring_segs=10, n_clamps=2,
        hose_mat="accent", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
    )
    t3.add_cable_gland_junction_box(
        ad, center=(-0.60, 0.0, 0.30), width=0.14, height=0.14, depth=0.075,
        glands_bottom=2, glands_side=1, rot=(0.0, 0.0, math.pi * 0.5),
        box_mat="frame", lid_mat="gunmetal", gland_mat="brass", led_mat="emi_amber",
    )
    t3.add_flanged_pipe_elbow_manifold(
        ad, center=(+0.44, -0.06, 0.16), pipe_r=0.020, bend_r=0.062, angle_deg=90.0,
        bolt_count=6, rot=(0.0, -math.pi * 0.5, 0.0),
        pipe_mat="copper", flange_mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    b.box((+0.52, 0.0, 0.08), (0.04, 0.08, 0.022), "ty_emi_amber", bucket="raw")


def build_ty_ext_gimbal_autocannon(b: ShipKitBuilder) -> None:
    """36. Sleek cowled twin-barrel aerospace autocannon w/ Tier-3 recoil pistons, fin jackets, manifolds & louvers."""
    ad = _ty_ad(b)
    cz = 0.28
    b.cylinder((-0.68, 0.0, 0.05), 0.20, 0.10, "ty_hull_gunmetal", segs=22, bucket="heavy")
    t3.add_machined_anchor_flange(
        ad, center=(-0.68, 0.0, 0.002), outer_r=0.20, inner_r=0.11, height=0.085,
        bolt_count=8, gusset_count=4, mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    b.clevis_yoke((-0.68, 0.0, 0.10), width=0.38, depth=0.26, pin_r=0.038, mat="ty_hull_slate")

    b.chamfer_box((-0.34, 0.0, cz), (0.98, 0.42, 0.34), cut=0.06, mat="ty_hull_gunmetal", bucket="heavy", axis="X")
    b.chamfer_box((-0.32, 0.0, cz + 0.14), (0.86, 0.34, 0.12), cut=0.04, mat="ty_hull_ceramic_white", bucket="plate", axis="X")
    # Dorsal receiver hex inspection plate + rivet seam strips + fire-control junction box
    t3.add_recessed_hex_bolt_plate(
        ad, center=(-0.34, 0.0, cz + 0.185), width=0.46, height=0.22, thick=0.014,
        cols=4, rows=2, bolt_r=0.007, plate_mat="frame", bolt_mat="chrome",
    )
    for sy in (-1.0, 1.0):
        rot_y = (0.0, 0.0, 0.0 if sy < 0 else math.pi)
        b.box((-0.34, sy * 0.215, cz), (0.76, 0.020, 0.055), "ty_hull_accent_amber", bucket="fine")
        t3.add_telescoping_hydraulic_piston(
            ad, p0=(-0.72, sy * 0.225, cz - 0.08), p1=(+0.18, sy * 0.195, cz - 0.08),
            barrel_r=0.024, extend_frac=0.44, stages=2,
            barrel_mat="gunmetal", collar_mat="accent", rod_mat="chrome", seal_mat="rubber",
        )
        t3.add_angled_louver_vent_grille(
            ad, center=(-0.18, sy * 0.202, cz + 0.07), width=0.40, height=0.11, depth=0.036,
            blade_count=5, angle_deg=32.0, rot=rot_y,
            frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark", bolt_mat="chrome",
        )
        t3.add_cooling_fin_heatsink_block(
            ad, center=(+0.42, sy * 0.165, cz), width=0.44, depth=0.055, height=0.14,
            fin_count=12, rot=rot_y, fin_mat="gunmetal", base_mat="dark", pipe_mat="copper", clamp_mat="chrome",
        )
        t3.add_braided_hose_loom(
            ad,
            p0=(-0.74, sy * 0.18, cz + 0.08),
            p1=(-0.48, sy * 0.23, cz + 0.10),
            p2=(-0.16, sy * 0.22, cz + 0.08),
            p3=(+0.16, sy * 0.17, cz + 0.06),
            radius=0.012, strands=2, segs=14, ring_segs=8, n_clamps=2,
            hose_mat="rubber", braid_mat="copper", clamp_mat="chrome", accent_mat="brass",
        )
        t3.add_rivet_seam_strip(
            ad, p0=(-0.72, sy * 0.14, cz + 0.190), p1=(+0.06, sy * 0.14, cz + 0.190),
            width=0.034, thick=0.006, pitch=0.095, rivet_r=0.0045, up=(0.0, 0.0, 1.0),
            strip_mat="gunmetal", rivet_mat="chrome",
        )

    shroud_secs = [
        [(+0.12, -0.20, cz - 0.14), (+0.12, +0.20, cz - 0.14), (+0.12, +0.16, cz + 0.16), (+0.12, -0.16, cz + 0.16)],
        [(+0.78, -0.17, cz - 0.10), (+0.78, +0.17, cz - 0.10), (+0.78, +0.13, cz + 0.11), (+0.78, -0.13, cz + 0.11)],
    ]
    b.loft_sections(shroud_secs, mat="ty_hull_slate", bucket="plate")

    for sy in (-0.095, +0.095):
        b.cylinder((+0.74, sy, cz), 0.044, 1.28, "ty_hull_gunmetal", segs=20, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        b.cylinder((+1.06, sy, cz), 0.036, 0.64, "ty_titanium_heatblued", segs=20, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        for bx in (0.34, 0.48, 0.62, 0.76, 0.90, 1.04):
            b.ring((bx, sy, cz), 0.062, 0.045, 0.055, "ty_titanium_bare", segs=18, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
        b.chamfer_box((+1.36, sy, cz), (0.20, 0.105, 0.105), cut=0.022, mat="ty_titanium_bare", bucket="mech", axis="X")
        b.cylinder((+1.46, sy, cz), 0.032, 0.04, "ty_armor_carbon", segs=16, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))
    b.box((+0.68, 0.0, cz), (0.98, 0.024, 0.030), "ty_emi_cyan", bucket="raw")
    b.box((+0.68, 0.0, cz + 0.048), (0.86, 0.036, 0.020), "ty_copper_coil", bucket="fine")


def build_ty_ext_dorsal_turret_housing(b: ShipKitBuilder) -> None:
    """37. Low-profile dual-barrel dorsal turret w/ Tier-3 ERA cheek armor, elevation rams, optics (ZERO glass!) & hatch."""
    ad = _ty_ad(b)
    b.ring((0.0, 0.0, 0.10), 0.86, 0.66, 0.20, "ty_int_frame_dark", segs=32, bucket="heavy")
    b.ring((0.0, 0.0, 0.21), 0.78, 0.68, 0.045, "ty_titanium_bare", segs=32, bucket="mech")
    for i in range(12):
        a = 2.0 * math.pi * i / 12
        b.fastener_bolt((math.cos(a) * 0.80, math.sin(a) * 0.80, 0.202), radius=0.015, height=0.012, mat="ty_chrome_rod")

    cupola_secs = [
        [(-0.66, -0.54, 0.20), (+0.52, -0.50, 0.20), (+0.64, 0.0, 0.20), (+0.52, +0.50, 0.20), (-0.66, +0.54, 0.20), (-0.78, 0.0, 0.20)],
        [(-0.56, -0.46, 0.56), (+0.38, -0.38, 0.56), (+0.48, 0.0, 0.56), (+0.38, +0.38, 0.56), (-0.56, +0.46, 0.56), (-0.64, 0.0, 0.56)],
        [(-0.36, -0.30, 0.78), (+0.18, -0.22, 0.78), (+0.26, 0.0, 0.78), (+0.18, +0.22, 0.78), (-0.36, +0.30, 0.78), (-0.42, 0.0, 0.78)],
    ]
    b.loft_sections(cupola_secs, mat="ty_hull_ceramic_white", bucket="heavy")
    b.chamfer_box((-0.12, 0.0, 0.79), (0.56, 0.44, 0.055), cut=0.05, mat="ty_hull_gunmetal", bucket="plate")
    # Tier-3 Dorsal gunner access hatch w/ hex bolt plate, knuckle hinges & compression latch
    t3.add_recessed_hex_bolt_plate(
        ad, center=(-0.18, 0.0, 0.812), width=0.40, height=0.34, thick=0.016,
        cols=3, rows=2, bolt_r=0.008, plate_mat="frame", bolt_mat="chrome",
    )
    t3.add_hinge_knuckle_pin(
        ad, center=(-0.38, 0.0, 0.818), length=0.22, leaf_w=0.044, leaf_t=0.008,
        knuckle_r=0.010, knuckles=5, rot=(math.pi * 0.5, 0.0, 0.0),
        mat="gunmetal", pin_mat="chrome",
    )
    t3.add_compression_latch_handle(
        ad, center=(-0.02, 0.0, 0.822), width=0.10, height=0.12, depth=0.022,
        rot=(math.pi * 0.5, 0.0, math.pi * 0.5), housing_mat="dark", paddle_mat="accent", pin_mat="chrome",
    )

    # Flanks: cheek ammo drums, Tier-3 reactive armor tiles, cooling sinks, braided ammo/power looms & louvers!
    for sy in (-1.0, 1.0):
        rot_y = (0.0, 0.0, 0.0 if sy < 0 else math.pi)
        b.chamfer_box((-0.18, sy * 0.56, 0.42), (0.64, 0.26, 0.34), cut=0.05, mat="ty_hull_gunmetal", bucket="plate")
        b.box((-0.18, sy * 0.695, 0.42), (0.52, 0.018, 0.065), "ty_hull_accent_amber", bucket="fine")
        t3.add_ballistic_reactive_armor_tile(
            ad, center=(-0.18, sy * 0.675, 0.42), width=0.46, height=0.26, thick=0.048,
            rot=rot_y, tile_mat="hull", frame_mat="gunmetal", backing_mat="dark", bolt_mat="chrome", stripe_mat="accent",
        )
        t3.add_cooling_fin_heatsink_block(
            ad, center=(-0.54, sy * 0.42, 0.42), width=0.26, depth=0.065, height=0.22,
            fin_count=9, rot=(0.0, 0.0, sy * -math.pi * 0.35),
            fin_mat="gunmetal", base_mat="dark", pipe_mat="copper", clamp_mat="chrome",
        )
        t3.add_braided_hose_loom(
            ad,
            p0=(-0.44, sy * 0.58, 0.50),
            p1=(-0.10, sy * 0.68, 0.56),
            p2=(+0.20, sy * 0.56, 0.54),
            p3=(+0.34, sy * 0.32, 0.48),
            radius=0.018, strands=2, segs=16, ring_segs=10, n_clamps=2,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        )
        t3.add_telescoping_hydraulic_piston(
            ad, p0=(+0.02, sy * 0.40, 0.26), p1=(+0.36, sy * 0.34, 0.46),
            barrel_r=0.024, extend_frac=0.45, stages=2,
            barrel_mat="gunmetal", collar_mat="accent", rod_mat="chrome", seal_mat="rubber",
        )
    # Rear exhaust louver grille + rivet seams
    t3.add_angled_louver_vent_grille(
        ad, center=(-0.66, 0.0, 0.44), width=0.46, height=0.24, depth=0.048,
        blade_count=6, angle_deg=32.0, rot=(0.0, 0.0, -math.pi * 0.5),
        frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark", bolt_mat="chrome",
    )

    # Armored forward elevation mantlet + DUAL HEAVY AUTOCANNON BARRELS elevated +8 deg!
    b.push_tr((+0.34, 0.0, 0.48), (0.0, math.radians(-8.0), 0.0))
    b.chamfer_box((0.0, 0.0, 0.0), (0.42, 0.58, 0.30), cut=0.04, mat="ty_hull_slate", bucket="heavy")
    t3.add_recessed_hex_bolt_plate(
        ad, center=(0.0, 0.0, 0.145), width=0.28, height=0.38, thick=0.016,
        cols=2, rows=3, bolt_r=0.007, plate_mat="gunmetal", bolt_mat="chrome",
    )
    for sy in (-0.17, +0.17):
        b.cylinder((+0.68, sy, 0.0), 0.048, 1.24, "ty_hull_gunmetal", segs=20, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        b.cylinder((+1.04, sy, 0.0), 0.038, 0.56, "ty_titanium_heatblued", segs=20, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        for bx in (0.32, 0.50, 0.68, 0.86):
            b.ring((bx, sy, 0.0), 0.068, 0.050, 0.055, "ty_titanium_bare", segs=18, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
        b.chamfer_box((+1.30, sy, 0.0), (0.18, 0.11, 0.11), cut=0.022, mat="ty_titanium_bare", bucket="mech", axis="X")
    b.pop_xform()

    # Dorsal electro-optical targeting sensor blister — 100% OPAQUE Nanite-safe baffled lenses (ZERO glass!)
    b.chamfer_box((+0.02, 0.0, 0.86), (0.34, 0.30, 0.16), cut=0.04, mat="ty_hull_gunmetal", bucket="mech")
    t3.add_holo_projector_emitter_lens(
        ad, center=(+0.15, -0.06, 0.87), radius=0.054, height=0.060,
        rot=(0.0, math.pi * 0.5, 0.0),
        housing_mat="gunmetal", baffle_mat="dark", ring_mat="chrome", emitter_mat="emi_cyan",
    )
    t3.add_holo_projector_emitter_lens(
        ad, center=(+0.15, +0.06, 0.87), radius=0.038, height=0.055,
        rot=(0.0, math.pi * 0.5, 0.0),
        housing_mat="frame", baffle_mat="dark", ring_mat="brass", emitter_mat="emi_red",
    )


def build_ty_ext_sensor_nose_array(b: ShipKitBuilder) -> None:
    """38. Razor-tapered radar/lidar chin sensor pod w/ 100% opaque Tier-3 EO/IR optics (ZERO glass!), louvers & SAR bays."""
    ad = _ty_ad(b)
    cz = 0.24
    nose_secs = [
        [(+0.95, -0.05, cz - 0.04), (+0.95, +0.05, cz - 0.04), (+0.95, +0.03, cz + 0.03), (+0.95, -0.03, cz + 0.03)],
        [(+0.48, -0.26, cz - 0.12), (+0.48, +0.26, cz - 0.12), (+0.48, +0.18, cz + 0.14), (+0.48, -0.18, cz + 0.14)],
        [(-0.18, -0.36, cz - 0.16), (-0.18, +0.36, cz - 0.16), (-0.18, +0.28, cz + 0.22), (-0.18, -0.28, cz + 0.22)],
        [(-0.90, -0.34, cz - 0.14), (-0.90, +0.34, cz - 0.14), (-0.90, +0.26, cz + 0.20), (-0.90, -0.26, cz + 0.20)],
    ]
    b.loft_sections(nose_secs, mat="ty_hull_gunmetal", bucket="heavy")
    b.loft_sections([
        [(+0.42, -0.18, cz + 0.14), (+0.42, +0.18, cz + 0.14), (+0.42, +0.14, cz + 0.18), (+0.42, -0.14, cz + 0.18)],
        [(-0.84, -0.28, cz + 0.22), (-0.84, +0.28, cz + 0.22), (-0.84, +0.22, cz + 0.26), (-0.84, -0.22, cz + 0.26)],
    ], mat="ty_hull_ceramic_white", bucket="plate")

    # Dorsal avionics hex access plate + twin rivet seam strips + louver vent
    t3.add_recessed_hex_bolt_plate(
        ad, center=(-0.28, 0.0, cz + 0.232), width=0.58, height=0.28, thick=0.016,
        cols=4, rows=2, bolt_r=0.007, plate_mat="frame", bolt_mat="chrome",
    )
    t3.add_angled_louver_vent_grille(
        ad, center=(-0.72, 0.0, cz + 0.230), width=0.24, height=0.28, depth=0.036,
        blade_count=6, angle_deg=30.0, rot=(-math.pi * 0.5, 0.0, 0.0),
        frame_mat="gunmetal", blade_mat="frame", plenum_mat="dark", bolt_mat="chrome",
    )
    for sy in (-1.0, 1.0):
        rot_y = (0.0, 0.0, 0.0 if sy < 0 else math.pi)
        b.box((-0.26, sy * 0.345, cz + 0.02), (0.88, 0.022, 0.048), "ty_hull_accent_amber", bucket="fine")
        b.chamfer_box((-0.44, sy * 0.35, cz - 0.04), (0.48, 0.030, 0.12), cut=0.015, mat="ty_armor_carbon", bucket="fine")
        # Tier-3 recessed SAR phased-array hex plates + cooling fin sinks + avionics rivet seams + pitot probes!
        t3.add_recessed_hex_bolt_plate(
            ad, center=(-0.44, sy * 0.342, cz - 0.04), width=0.44, height=0.11, thick=0.014,
            cols=4, rows=2, bolt_r=0.006, rot=(sy * -math.pi * 0.5, 0.0, 0.0),
            plate_mat="ceramic", bolt_mat="brass",
        )
        t3.add_cooling_fin_heatsink_block(
            ad, center=(+0.08, sy * 0.305, cz - 0.04), width=0.28, depth=0.046, height=0.12,
            fin_count=10, rot=rot_y, fin_mat="gunmetal", base_mat="dark", pipe_mat="copper", clamp_mat="chrome",
        )
        t3.add_rivet_seam_strip(
            ad, p0=(+0.38, sy * 0.16, cz + 0.172), p1=(-0.82, sy * 0.22, cz + 0.242),
            width=0.038, thick=0.007, pitch=0.095, rivet_r=0.0045, up=(0.0, 0.0, 1.0),
            strip_mat="gunmetal", rivet_mat="chrome",
        )
        t3.add_braided_hose_loom(
            ad,
            p0=(-0.74, sy * 0.26, cz - 0.11),
            p1=(-0.42, sy * 0.28, cz - 0.13),
            p2=(-0.10, sy * 0.24, cz - 0.13),
            p3=(+0.14, sy * 0.14, cz - 0.12),
            radius=0.012, strands=2, segs=14, ring_segs=8, n_clamps=2,
            hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
        )
        b.tube((+0.36, sy * 0.24, cz - 0.04), (+0.96, sy * 0.28, cz - 0.04), 0.012, "ty_chrome_rod", segs=12, r1=0.004)
        b.box((+0.36, sy * 0.22, cz - 0.04), (0.12, 0.06, 0.028), "ty_titanium_bare", bucket="fine")

    # Recessed multi-spectrum EO/IR gimbal turret under chin — 100% OPAQUE Nanite-safe baffled lens (ZERO glass!)
    b.sphere((+0.18, 0.0, cz - 0.12), 0.165, "ty_hull_slate", u_segs=26, v_segs=18)
    t3.add_machined_anchor_flange(
        ad, center=(+0.18, 0.0, cz - 0.01), outer_r=0.17, inner_r=0.12, height=0.045,
        bolt_count=8, gusset_count=0, rot=(math.pi, 0.0, 0.0),
        mat="gunmetal", gasket_mat="dark", bolt_mat="chrome",
    )
    t3.add_holo_projector_emitter_lens(
        ad, center=(+0.27, 0.0, cz - 0.14), radius=0.092, height=0.088,
        rot=(0.0, math.pi * 0.5, 0.0),
        housing_mat="gunmetal", baffle_mat="dark", ring_mat="brass", emitter_mat="emi_cyan",
    )
    # Forward chin laser lidar emitter + avionics junction box at rear bulkhead
    b.cylinder((+0.96, 0.0, cz), 0.026, 0.03, "ty_emi_cyan", segs=14, bucket="raw", rot=(0.0, math.pi * 0.5, 0.0))
    t3.add_cable_gland_junction_box(
        ad, center=(-0.86, 0.0, cz + 0.02), width=0.24, height=0.18, depth=0.065,
        glands_bottom=2, glands_side=1, rot=(0.0, 0.0, -math.pi * 0.5),
        box_mat="frame", lid_mat="gunmetal", gland_mat="brass", led_mat="emi_cyan",
    )


def build_ty_ext_airlock_docking_collar(b: ShipKitBuilder) -> None:
    """39. Standardized circular docking ring w/ Tier-3 petal actuators, capture flanges, keypads, valve & strobes."""
    ad = _ty_ad(b)
    b.ring((0.0, 0.0, 0.16), 1.06, 0.72, 0.32, "ty_hull_gunmetal", segs=36, bucket="heavy")
    b.ring((0.0, 0.0, 0.34), 0.96, 0.76, 0.09, "ty_titanium_bare", segs=36, bucket="mech")
    b.torus((0.0, 0.0, 0.40), 0.86, 0.044, "ty_hose_rubber", major_segs=36, minor_segs=14)
    # Inner pressure airlock hatch lid w/ octagonal armor ribs, Tier-3 rotary handwheel valve, bolt plates & D-rings!
    b.cylinder((0.0, 0.0, 0.14), 0.73, 0.09, "ty_hull_ceramic_white", segs=32, bucket="plate")
    b.ring((0.0, 0.0, 0.20), 0.62, 0.52, 0.04, "ty_hull_slate", segs=8, bucket="mech")
    t3.add_rotary_handwheel_valve(
        ad, center=(0.0, 0.0, 0.185), radius=0.18, spokes=5, stem_h=0.14,
        wheel_mat="accent", body_mat="gunmetal", stem_mat="chrome", nut_mat="brass",
    )
    b.stencil_quad((0.0, -0.36, 0.19), 0.52, 0.13, region="airlock_sign", facing="+Z")
    for sx in (-0.38, +0.38):
        t3.add_recessed_hex_bolt_plate(
            ad, center=(sx, 0.0, 0.184), width=0.20, height=0.28, thick=0.014,
            cols=2, rows=3, bolt_r=0.007, plate_mat="frame", bolt_mat="chrome",
        )
    for sy in (-0.36, +0.36):
        t3.add_tie_down_d_ring_recess(
            ad, center=(0.0, sy, 0.188), size=0.16, depth=0.028, ring_r=0.044,
            pan_mat="dark", bezel_mat="gunmetal", ring_mat="chrome", hazard_mat="hazard",
        )

    # 4 canted alignment guide petals w/ Tier-3 structural gussets, telescoping hydraulic rams & capture flanges!
    for i in range(4):
        a = i * math.pi * 0.5 + math.pi * 0.25
        b.push_tr((0.0, 0.0, 0.36), (0.0, 0.0, a))
        b.push_tr((0.92, 0.0, 0.10), (0.0, math.radians(-26.0), 0.0))
        b.chamfer_box((0.0, 0.0, 0.0), (0.085, 0.42, 0.30), cut=0.025, mat="ty_hull_slate", bucket="heavy")
        b.box((-0.032, 0.0, 0.11), (0.04, 0.36, 0.065), "ty_hazard_yellow", bucket="fine")
        b.pop_xform()
        t3.add_telescoping_hydraulic_piston(
            ad, p0=(0.98, 0.0, -0.18), p1=(0.92, 0.0, 0.16), barrel_r=0.024, extend_frac=0.45, stages=2,
            barrel_mat="gunmetal", collar_mat="accent", rod_mat="chrome", seal_mat="rubber",
        )
        t3.add_gusset_bracket_rib(
            ad, center=(0.82, 0.0, -0.02), length=0.18, height=0.16, thick=0.022,
            flange_w=0.065, lightening_holes=1, mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
        b.pop_xform()

    # 12 radial forged locking clamp dogs + 4 Tier-3 armored Fresnel docking strobes + 2 exterior airlock keypads!
    for i in range(12):
        a = 2.0 * math.pi * i / 12
        b.push_tr((math.cos(a) * 0.99, math.sin(a) * 0.99, 0.32), (0.0, 0.0, a))
        b.chamfer_box((0.0, 0.0, 0.0), (0.14, 0.08, 0.12), cut=0.015, mat="ty_titanium_bare", bucket="mech")
        b.pop_xform()
    for i in range(4):
        a = i * math.pi * 0.5
        b.push_tr((math.cos(a) * 0.86, math.sin(a) * 0.86, 0.38), (0.0, 0.0, a))
        b.chamfer_box((0.12, 0.0, 0.0), (0.14, 0.18, 0.08), cut=0.02, mat="ty_hull_gunmetal", bucket="mech")
        b.box((0.12, 0.0, 0.044), (0.075, 0.12, 0.012), "ty_emi_warm", bucket="raw")
        t3.add_fresnel_strobe_beacon(
            ad, center=(0.10, 0.0, 0.042), radius=0.048, height=0.14, guard_posts=4,
            base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome",
            emitter_mat="emi_amber" if i % 2 == 0 else "emi_cyan",
        )
        b.pop_xform()
        if i % 2 == 0:
            a_next = a + math.pi * 0.5
            t3.add_braided_hose_loom(
                ad,
                p0=(math.cos(a + 0.14) * 1.00, math.sin(a + 0.14) * 1.00, 0.18),
                p1=(math.cos(a + 0.48) * 1.02, math.sin(a + 0.48) * 1.02, 0.16),
                p2=(math.cos(a_next - 0.48) * 1.02, math.sin(a_next - 0.48) * 1.02, 0.16),
                p3=(math.cos(a_next - 0.14) * 1.00, math.sin(a_next - 0.14) * 1.00, 0.18),
                radius=0.015, strands=2, segs=12, ring_segs=8, n_clamps=2,
                hose_mat="rubber", braid_mat="gunmetal", clamp_mat="chrome", accent_mat="brass",
            )
    # Dual exterior airlock cycle keypads mounted neatly on +/-Y docking skirt
    for sy in (-1.0, 1.0):
        t3.add_keypad_access_terminal(
            ad, center=(0.0, sy * 1.03, 0.18), width=0.18, height=0.22, depth=0.048,
            rot=(0.0, 0.0, 0.0 if sy < 0 else math.pi),
            housing_mat="gunmetal", recess_mat="dark", key_mat="hull", scan_mat="emi_cyan", status_mat="emi_green",
        )


def build_ty_ext_nav_strobe_and_antenna(b: ShipKitBuilder) -> None:
    """40. Aerodynamic swept dorsal blade antenna + wingtip nav strobe w/ Tier-3 Fresnel beacon, RF box & waveguide looms."""
    ad = _ty_ad(b)
    b.chamfer_box((0.0, 0.0, 0.035), (1.18, 0.38, 0.070), cut=0.05, mat="ty_hull_gunmetal", bucket="heavy")
    # Tier-3 perimeter rivet seams & bolted RF base access plates
    for sy in (-0.14, +0.14):
        t3.add_rivet_seam_strip(
            ad, p0=(-0.50, sy, 0.068), p1=(+0.50, sy, 0.068),
            width=0.034, thick=0.006, pitch=0.085, rivet_r=0.0045, up=(0.0, 0.0, 1.0),
            strip_mat="frame", rivet_mat="chrome",
        )
    for rx in (-0.42, +0.42):
        t3.add_recessed_hex_bolt_plate(
            ad, center=(rx, 0.0, 0.068), width=0.22, height=0.20, thick=0.012,
            cols=2, rows=2, bolt_r=0.006, plate_mat="frame", bolt_mat="chrome",
        )

    # Primary razor-swept dorsal comms airfoil blade + root anchor flange + gussets
    blade_secs = [
        [(+0.26, -0.024, 0.06), (+0.26, +0.024, 0.06), (-0.28, +0.018, 0.06), (-0.28, -0.018, 0.06)],
        [(+0.02, -0.020, 0.34), (+0.02, +0.020, 0.34), (-0.44, +0.014, 0.34), (-0.44, -0.014, 0.34)],
        [(-0.24, -0.012, 0.62), (-0.24, +0.012, 0.62), (-0.56, +0.008, 0.62), (-0.56, -0.008, 0.62)],
    ]
    b.loft_sections(blade_secs, mat="ty_hull_ceramic_white", bucket="plate")
    b.beam((+0.26, 0.0, 0.08), (-0.24, 0.0, 0.61), 0.032, 0.038, "ty_armor_carbon", bucket="mech")
    b.box((-0.38, 0.0, 0.56), (0.30, 0.026, 0.065), "ty_hull_accent_amber", bucket="fine")
    b.cylinder((-0.40, 0.0, 0.63), 0.020, 0.035, "ty_emi_red", segs=14, bucket="raw")
    for sy in (-1.0, 1.0):
        t3.add_gusset_bracket_rib(
            ad, center=(-0.02, sy * 0.026, 0.068), length=0.12, height=0.14, thick=0.016,
            flange_w=0.044, lightening_holes=1, rot=(0.0, 0.0, math.pi * 0.5 if sy > 0 else -math.pi * 0.5),
            mat="frame", flange_mat="gunmetal", bolt_mat="chrome",
        )
        t3.add_rivet_seam_strip(
            ad, p0=(+0.12, sy * 0.024, 0.10), p1=(-0.28, sy * 0.016, 0.50),
            width=0.026, thick=0.005, pitch=0.075, rivet_r=0.0035, up=(0.0, sy, 0.0),
            strip_mat="gunmetal", rivet_mat="chrome",
        )

    # Compact armored Fresnel anti-collision strobe beacon mounted on aft base deck!
    t3.add_fresnel_strobe_beacon(
        ad, center=(-0.44, 0.0, 0.072), radius=0.072, height=0.22, guard_posts=4,
        base_mat="gunmetal", cage_mat="dark", reflector_mat="chrome", emitter_mat="emi_red",
    )
    # Transponder heatsink + RF coax junction box + braided waveguide jumper looms
    t3.add_cooling_fin_heatsink_block(
        ad, center=(-0.14, -0.11, 0.11), width=0.28, depth=0.068, height=0.072,
        fin_count=10, fin_mat="gunmetal", base_mat="dark", pipe_mat="copper", clamp_mat="chrome",
    )
    t3.add_cable_gland_junction_box(
        ad, center=(-0.14, +0.11, 0.12), width=0.18, height=0.10, depth=0.068,
        glands_bottom=0, glands_side=2, rot=(0.0, 0.0, math.pi),
        box_mat="frame", lid_mat="gunmetal", gland_mat="brass", led_mat="emi_cyan",
    )
    t3.add_braided_hose_loom(
        ad,
        p0=(-0.04, +0.11, 0.12),
        p1=(+0.08, +0.14, 0.14),
        p2=(+0.20, +0.12, 0.15),
        p3=(+0.28, +0.08, 0.14),
        radius=0.010, strands=2, segs=12, ring_segs=8, n_clamps=2,
        hose_mat="rubber", braid_mat="copper", clamp_mat="chrome", accent_mat="brass",
    )

    # Secondary forward sleek aerodynamic teardrop navigation strobe pod (100% opaque Nanite-safe optics!)
    pod_secs = [
        [(+0.62, -0.04, 0.12), (+0.62, +0.04, 0.12), (+0.62, +0.03, 0.22), (+0.62, -0.03, 0.22)],
        [(+0.40, -0.11, 0.08), (+0.40, +0.11, 0.08), (+0.40, +0.09, 0.26), (+0.40, -0.09, 0.26)],
        [(+0.08, -0.07, 0.08), (+0.08, +0.07, 0.08), (+0.08, +0.06, 0.22), (+0.08, -0.06, 0.22)],
    ]
    b.loft_sections(pod_secs, mat="ty_hull_slate", bucket="plate")
    b.box((+0.44, -0.105, 0.17), (0.18, 0.032, 0.068), "ty_emi_red", bucket="raw")
    b.box((+0.44, +0.105, 0.17), (0.18, 0.032, 0.068), "ty_emi_green", bucket="raw")
    t3.add_holo_projector_emitter_lens(
        ad, center=(+0.58, 0.0, 0.17), radius=0.038, height=0.048,
        rot=(0.0, math.pi * 0.5, 0.0),
        housing_mat="gunmetal", baffle_mat="dark", ring_mat="chrome", emitter_mat="emi_warm",
    )
    b.beam((+0.32, 0.14, 0.06), (+0.32, 0.14, 0.24), 0.016, 0.016, "ty_titanium_bare", bucket="fine")
    b.tube((+0.32, 0.14, 0.24), (+0.58, 0.14, 0.24), 0.008, "ty_chrome_rod", segs=10, r1=0.003)


EXTERIOR_BUILDERS: dict[str, tuple[Callable[[ShipKitBuilder], None], dict]] = {
    "ty_ext_main_thruster_pod": (build_ty_ext_main_thruster_pod, {"category": "4_exterior", "size_m": [3.40, 1.48, 1.24], "espace_bay": "Engine"}),
    "ty_ext_rcs_thruster_quad": (build_ty_ext_rcs_thruster_quad, {"category": "4_exterior", "size_m": [0.68, 0.58, 0.24], "role": "rcs_thruster"}),
    "ty_ext_intake_scoop_cowl": (build_ty_ext_intake_scoop_cowl, {"category": "4_exterior", "size_m": [2.10, 1.16, 0.88], "role": "supersonic_intake"}),
    "ty_ext_hull_armor_plate_panel": (build_ty_ext_hull_armor_plate_panel, {"category": "4_exterior", "size_m": [2.20, 1.45, 0.20], "role": "hull_armor"}),
    "ty_ext_radiator_fin_bank": (build_ty_ext_radiator_fin_bank, {"category": "4_exterior", "size_m": [1.90, 1.05, 0.34], "role": "thermal_radiator"}),
    "ty_ext_landing_gear_strut": (build_ty_ext_landing_gear_strut, {"category": "4_exterior", "size_m": [1.12, 0.96, 1.66], "role": "landing_gear"}),
    "ty_ext_wing_weapon_pylon": (build_ty_ext_wing_weapon_pylon, {"category": "4_exterior", "size_m": [1.76, 0.34, 0.54], "role": "weapon_pylon"}),
    "ty_ext_gimbal_autocannon": (build_ty_ext_gimbal_autocannon, {"category": "4_exterior", "size_m": [2.36, 0.56, 0.52], "espace_bay": "Gun"}),
    "ty_ext_dorsal_turret_housing": (build_ty_ext_dorsal_turret_housing, {"category": "4_exterior", "size_m": [2.12, 1.72, 0.96], "espace_bay": "Turret"}),
    "ty_ext_sensor_nose_array": (build_ty_ext_sensor_nose_array, {"category": "4_exterior", "size_m": [1.86, 0.74, 0.50], "espace_bay": "Utility"}),
    "ty_ext_airlock_docking_collar": (build_ty_ext_airlock_docking_collar, {"category": "4_exterior", "size_m": [2.20, 2.20, 0.58], "role": "docking_collar"}),
    "ty_ext_nav_strobe_and_antenna": (build_ty_ext_nav_strobe_and_antenna, {"category": "4_exterior", "size_m": [1.24, 0.44, 0.64], "role": "nav_antenna"}),
}
