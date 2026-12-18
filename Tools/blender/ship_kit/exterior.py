"""Reusable Star Citizen-grade aerospace exterior modules for SpaceGame ships.

Every module builds in local ship space (F forward, R right, U up) using ship_kit.geom
so it can be mounted on any hull via `with placed(...):` or `with on_surface(...):`.
"""

import math
from mathutils import Vector

from .geom import (
    GEAR_POINTS,
    NOZZLES,
    STENCIL_U,
    V,
    ball,
    bar,
    box,
    chamfer_ring,
    cyl,
    fastener,
    handhold,
    hex_ring,
    hexa,
    lamp,
    lerp,
    loft_solid,
    louver_vent,
    mirrored,
    mix,
    moving,
    note_light,
    pipe,
    placed,
    prism,
    revolve,
    ring_frame,
    sgn,
    trim_collar_revolve,
    trim_plate,
    world,
)


# ----------------------------------------------------------------------------------------------
# Thrusters, Intakes, Service Trenches & RCS Verniers
# ----------------------------------------------------------------------------------------------

def rcs_vernier_pod(scale=1.0):
    """Low-profile recessed aerospace RCS vernier quad pocket with heat-scorch ring & micro-bolts."""
    with placed(scale=scale):
        outline = [
            V(0.20, 0.09, -0.025),
            V(0.20, -0.09, -0.025),
            V(0.11, -0.145, -0.025),
            V(-0.11, -0.145, -0.025),
            V(-0.20, -0.09, -0.025),
            V(-0.20, 0.09, -0.025),
            V(-0.11, 0.145, -0.025),
            V(0.11, 0.145, -0.025),
        ]
        # Subtle heat-scorch darkening collar flush around the vernier housing
        scorch = [V(p.x * 1.16, p.y * 1.18, -0.008) for p in outline]
        ring_frame(scorch, [V(p.x * 0.98, p.y * 0.98, -0.008) for p in outline], (0.0, 0.0, 0.011), "decal_dark", kind="raw")
        inner = [V(p.x * 0.78, p.y * 0.76, -0.025) for p in outline]
        ring_frame(outline, inner, (0.0, 0.0, 0.068), "hull_secondary", kind="plate")
        prism(inner, (0.0, 0.0, 0.032), "armor_dark", kind="raw")
        cone = [(0.0, 0.026), (0.062, 0.044), (0.062, 0.034), (0.012, 0.018)]
        for side in (-1, 1):
            revolve((0.088 * side, 0.0, 0.030), (side * 0.85, 0.0, 0.48), cone, "metal_dark", n=10, loop=True)
            revolve((0.0, 0.064 * side, 0.032), (0.0, side * 0.30, 0.95), cone, "metal_dark", n=10, loop=True)
        box((-0.036, -0.016, 0.034), (0.036, 0.016, 0.048), "metal_bare", kind="fine")
        for fx in (-0.15, 0.15):
            for ry in (-0.075, 0.075):
                fastener((fx, ry, 0.044), (0.0, 0.0, 1.0), radius=0.008, slot="metal_bare")


def hex_vectoring_thruster(width=1.28, height=0.86, depth=0.92, nozzle_name=None, pivot=None):
    """RSI-style sculpted hexagonal vectoring main thruster nozzle with heat-blued outer shroud,
    articulated hydraulic vectoring actuator arms & deep plasma chamber.

    Built at local origin facing aft (-F): front mounting collar at F = 0, nozzle exit at F = -depth.
    """
    hw, hh = width * 0.5, height * 0.5
    # Heavy machined titanium collar frame + heat-blued outer nozzle shroud ring (Band 6!)
    collar_out = hex_ring(0.06, 0.0, 0.0, hw * 1.04, hh * 1.06, 0.72, 0.72)
    collar_in = hex_ring(0.06, 0.0, 0.0, hw * 0.88, hh * 0.86, 0.70, 0.70)
    ring_frame(collar_out, collar_in, (-0.20, 0.0, 0.0), "metal_bare", kind="hard")
    # Heat-blued titanium thermal temper ring wrapping the thruster throat
    r_shroud = min(hw, hh) * 0.98
    trim_collar_revolve(
        (0.0, 0.0, 0.0),
        (-1.0, 0.0, 0.0),
        [(0.04, r_shroud * 1.02), (0.34, r_shroud * 0.96), (0.34, r_shroud * 0.88), (0.04, r_shroud * 0.92)],
        band="titanium_thruster_ring",
        n=24,
        loop=True,
        u_repeat=2.0,
    )

    # Articulated tapered vectoring shroud petals + hydraulic actuator cylinders, pistons & yokes
    exit_scale = 0.82
    r0 = hex_ring(-0.10, 0.0, 0.0, hw * 1.00, hh * 1.00, 0.72, 0.72)
    r1 = hex_ring(-depth, 0.0, 0.0, hw * exit_scale, hh * exit_scale, 0.72, 0.72)
    r0_in = hex_ring(-0.10, 0.0, 0.0, hw * 0.90, hh * 0.88, 0.72, 0.72)
    r1_in = hex_ring(-depth, 0.0, 0.0, hw * (exit_scale - 0.08), hh * (exit_scale - 0.09), 0.72, 0.72)
    for i in range(6):
        j = (i + 1) % 6
        a0, b0 = mix(r0[i], r0[j], 0.045), mix(r0[i], r0[j], 0.955)
        a1, b1 = mix(r1[i], r1[j], 0.045), mix(r1[i], r1[j], 0.955)
        ai0, bi0 = mix(r0_in[i], r0_in[j], 0.045), mix(r0_in[i], r0_in[j], 0.955)
        ai1, bi1 = mix(r1_in[i], r1_in[j], 0.045), mix(r1_in[i], r1_in[j], 0.955)
        hexa([a0, b0, bi0, ai0, a1, b1, bi1, ai1], "metal_dark", kind="hard")

        # Articulated thrust-vectoring actuator assembly (barrel + chrome piston + clevis yoke + spine rib)
        mid0 = (a0 + b0) * 0.5
        mid1 = (a1 + b1) * 0.5
        out_dir = Vector((0.0, mid0.y, mid0.z)).normalized()
        tan_dir = (b0 - a0).normalized()
        act_root = mid0 + out_dir * 0.092 + Vector((0.12, 0.0, 0.0))
        act_mid = mix(mid0, mid1, 0.44) + out_dir * 0.068
        act_tip = mix(mid0, mid1, 0.78) + out_dir * 0.036
        # Dark hydraulic cylinder barrel + mounting clevis + gleaming chrome piston rod
        cyl(act_root, act_mid, 0.028, "metal_dark", n=10, kind="raw")
        cyl(act_mid, act_tip, 0.015, "metal_bare", n=8, kind="raw")
        # Twin articulated linkage yoke arms connecting piston to petal lug
        for s_y in (-1.0, 1.0):
            bar(act_tip + tan_dir * (s_y * 0.034), act_tip - out_dir * 0.036 + tan_dir * (s_y * 0.034), 0.016, 0.024, "metal_bare", kind="raw", up=out_dir)
        cyl(act_tip - out_dir * 0.022 - tan_dir * 0.055, act_tip - out_dir * 0.022 + tan_dir * 0.055, 0.014, "metal_bare", n=8, kind="raw")
        # Outer thermal stiffening rib along petal back
        bar(mid0 + out_dir * 0.016, mid1 + out_dir * 0.012, 0.034, 0.024, "hull_trim", kind="fine", up=out_dir)

    # Deep charred ceramic inner liner
    liner_rings = [
        hex_ring(-0.02, 0.0, 0.0, hw * 0.86, hh * 0.84, 0.72, 0.72),
        hex_ring(-depth * 0.94, 0.0, 0.0, hw * (exit_scale - 0.11), hh * (exit_scale - 0.12), 0.72, 0.72),
    ]
    ring_frame(
        hex_ring(-0.04, 0.0, 0.0, hw * 0.88, hh * 0.86, 0.72, 0.72),
        liner_rings[0],
        (-depth * 0.88, 0.0, 0.0),
        "armor_dark",
        kind="raw",
    )

    # Vivid recessed cyan-blue plasma emitter chamber + glowing inner plasma ring
    glow_ring = hex_ring(-0.18, 0.0, 0.0, hw * 0.76, hh * 0.72, 0.72, 0.72)
    prism(glow_ring, (-0.16, 0.0, 0.0), "engine_glow", kind="raw")
    glow_frame_out = hex_ring(-0.46, 0.0, 0.0, hw * 0.66, hh * 0.62, 0.72, 0.72)
    glow_frame_in = hex_ring(-0.46, 0.0, 0.0, hw * 0.54, hh * 0.48, 0.72, 0.72)
    ring_frame(glow_frame_out, glow_frame_in, (-0.08, 0.0, 0.0), "engine_glow", kind="raw")

    # Central thrust splitter vane & vertical diffuser struts inside the glowing mouth
    box((-0.62, -hw * 0.68, -0.024), (-0.28, hw * 0.68, 0.024), "metal_dark", kind="hard")
    for ry in (-hw * 0.30, 0.0, hw * 0.30):
        box((-0.56, ry - 0.018, -hh * 0.62), (-0.30, ry + 0.018, hh * 0.62), "metal_dark", kind="fine")

    if nozzle_name is not None:
        exit_w = world((-depth, 0.0, 0.0))
        entry = {
            "name": nozzle_name,
            "point": [round(exit_w.x, 3), round(exit_w.y, 3), round(exit_w.z, 3)],
            "direction": [-1.0, 0.0, 0.0],
            "radius": round(0.5 * (hw + hh) * exit_scale, 3),
        }
        if pivot is not None:
            entry["pivot"] = [round(v, 3) for v in pivot]
            entry["pivot_axis"] = [0.0, 1.0, 0.0]
        NOZZLES.append(entry)


def round_aux_thruster(radius=0.26, depth=0.46, nozzle_name=None):
    """Compact sculpted circular auxiliary cruise thruster with heat-blued collar facing aft (-F)."""
    revolve(
        (0.0, 0.0, 0.0),
        (1.0, 0.0, 0.0),
        [
            (0.06, radius * 1.08),
            (-0.08, radius * 1.10),
            (-depth, radius * 0.86),
            (-depth - 0.02, radius * 0.72),
            (-0.10, radius * 0.80),
            (0.06, radius * 0.80),
        ],
        ["metal_bare", "metal_dark", "metal_dark", "armor_dark", "armor_dark", "armor_dark"],
        n=20,
        loop=True,
    )
    trim_collar_revolve(
        (0.0, 0.0, 0.0),
        (-1.0, 0.0, 0.0),
        [(0.06, radius * 1.13), (depth * 0.62, radius * 0.99), (depth * 0.62, radius * 0.91), (0.06, radius * 1.04)],
        band="titanium_thruster_ring",
        n=20,
        loop=True,
    )
    cyl((-0.02, 0.0, 0.0), (-0.16, 0.0, 0.0), radius * 0.78, "engine_glow", n=20, kind="raw")
    revolve((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), [(-0.15, radius * 0.28), (-0.28, radius * 0.22), (-depth * 0.85, 0.0)], "metal_dark", n=12)
    if nozzle_name is not None:
        exit_w = world((-depth, 0.0, 0.0))
        NOZZLES.append(
            {
                "name": nozzle_name,
                "point": [round(exit_w.x, 3), round(exit_w.y, 3), round(exit_w.z, 3)],
                "direction": [-1.0, 0.0, 0.0],
                "radius": round(radius * 0.76, 3),
            }
        )


def raked_nacelle_intake(width=1.42, height=0.92, depth=0.72, accent_lip=True):
    """Sharply raked RSI-style faceted engine intake cowl facing forward (+F) from local origin."""
    hw, hh = width * 0.5, height * 0.5
    # Forward outer raked hexagonal cowl (top lip projects further forward than bottom lip!)
    front_out = [
        V(depth * 0.82, -hw * 0.74, -hh),
        V(depth * 0.82, hw * 0.74, -hh),
        V(depth * 0.96, hw, 0.0),
        V(depth * 1.12, hw * 0.74, hh),
        V(depth * 1.12, -hw * 0.74, hh),
        V(depth * 0.96, -hw, 0.0),
    ]
    front_in = [V(p.x - 0.04, p.y * 0.82, p.z * 0.78) for p in front_out]
    back_out = hex_ring(-0.08, 0.0, 0.0, hw * 1.02, hh * 1.02, 0.74, 0.74)
    back_in = hex_ring(-0.08, 0.0, 0.0, hw * 0.80, hh * 0.76, 0.72, 0.72)

    # Outer & inner walls of cowl
    n = 6
    pts = back_out + front_out + front_in + back_in
    faces, slots = [], []
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
        slots.append("hull_secondary")
        faces.append((n + i, n + j, 2 * n + j, 2 * n + i))
        slots.append("metal_bare")
        faces.append((2 * n + i, 2 * n + j, 3 * n + j, 3 * n + i))
        slots.append("armor_dark")
        faces.append((3 * n + i, 3 * n + j, j, i))
        slots.append("armor_dark")
    from .geom import emit
    emit("plate", pts, faces, slots)

    # Recessed dark intake backplate + sculpted inner turbine fan hub, sensor cone & 12 angled stator blades!
    prism(back_in, (0.12, 0.0, 0.0), "armor_dark", kind="raw")
    hub_r = min(hw, hh) * 0.28
    blade_outer = min(hw, hh) * 0.72
    revolve(
        (0.08, 0.0, 0.0),
        (1.0, 0.0, 0.0),
        [(0.0, hub_r * 1.15), (0.18, hub_r), (0.42, hub_r * 0.45), (0.52, hub_r * 0.14), (0.68, 0.0)],
        ["metal_dark", "metal_bare", "metal_bare", "metal_dark"],
        n=16,
    )
    # Center intake sensor cone tip collar & static pressure ring
    revolve(
        (0.46, 0.0, 0.0),
        (1.0, 0.0, 0.0),
        [(0.0, hub_r * 0.34), (0.04, hub_r * 0.30), (0.04, hub_r * 0.20), (0.0, hub_r * 0.20)],
        "hull_accent" if accent_lip else "metal_bare",
        n=14,
        loop=True,
        kind="fine",
    )
    for k in range(12):
        ang = 2.0 * math.pi * k / 12.0
        ca, sa = math.cos(ang), math.sin(ang)
        rad = Vector((0.0, ca, sa))
        tan = Vector((0.0, -sa, ca))
        p_in = Vector((0.14, 0.0, 0.0)) + rad * (hub_r * 0.92)
        p_out = Vector((0.14, 0.0, 0.0)) + rad * blade_outer
        # Angled turbine stator blade pitch
        b_front = Vector((0.14, 0.0, 0.0)) + tan * 0.036
        b_back = Vector((-0.04, 0.0, 0.0)) - tan * 0.036
        blade_pts = [
            p_in + b_front * 0.7,
            p_out + b_front,
            p_out + b_back,
            p_in + b_back * 0.7,
            p_in + b_front * 0.7 + tan * 0.014,
            p_out + b_front + tan * 0.014,
            p_out + b_back + tan * 0.014,
            p_in + b_back * 0.7 + tan * 0.014,
        ]
        hexa(blade_pts, "metal_bare" if k % 2 == 0 else "metal_dark", kind="raw")
    # Forward angled internal intake guide vanes + horizontal central intake splitter ramp
    for ry in (-hw * 0.48, -hw * 0.20, hw * 0.20, hw * 0.48):
        box((0.28, ry - 0.013, -hh * 0.72), (depth * 0.64, ry + 0.013, hh * 0.72), "metal_bare" if abs(ry) > hw * 0.3 else "metal_dark", kind="fine")
    box((0.24, -hw * 0.78, -0.022), (depth * 0.78, hw * 0.78, 0.022), "metal_dark", kind="hard")
    if accent_lip:
        # Subtle accent safety stripe inside the upper intake cheek
        box((depth * 0.62, -hw * 0.66, hh * 0.72), (depth * 0.86, hw * 0.66, hh * 0.77), "hull_accent", kind="raw")


def greeble_service_trench(length=2.20, width=0.28, depth=0.055):
    """Recessed dark armored hull service channel with braided coolant hoses, pressure manifold,
    ribbed structural bulkheads, clamp bridges & partial flush protective louvre grilles.

    Local F along length, R across width, U out of hull surface.
    """
    hl, hw = length * 0.5, width * 0.5
    # Chamfered outer armored coaming ring
    outer = [V(-hl - 0.035, -hw - 0.035, -0.012), V(hl + 0.035, -hw - 0.035, -0.012),
             V(hl + 0.035, hw + 0.035, -0.012), V(-hl - 0.035, hw + 0.035, -0.012)]
    inner = [V(-hl, -hw, -0.012), V(hl, -hw, -0.012), V(hl, hw, -0.012), V(-hl, hw, -0.012)]
    ring_frame(outer, inner, (0.0, 0.0, 0.024), "hull_secondary", kind="hard")
    # Dark recessed armored channel floor
    box((-hl, -hw, -depth), (hl, hw, -depth + 0.014), "armor_dark", kind="raw")
    # Internal ribbed structural bulkheads dividing the channel
    n_ribs = max(4, int(length / 0.34))
    for i in range(n_ribs):
        fx = lerp(-hl + 0.14, hl - 0.14, i / max(n_ribs - 1, 1))
        box((fx - 0.016, -hw + 0.008, -depth + 0.012), (fx + 0.016, hw - 0.008, -0.004), "metal_dark", kind="fine")
    # 3 parallel braided coolant & hydraulic hoses running full length inside the trench
    hose_specs = [
        (-hw * 0.56, -depth * 0.44, 0.020, "metal_bare"),
        (0.0,        -depth * 0.38, 0.024, "machinery"),
        (hw * 0.56,  -depth * 0.46, 0.018, "rubber"),
    ]
    for ry, uz, rad, sl in hose_specs:
        pipe([V(-hl + 0.03, ry, uz), V(hl - 0.03, ry, uz)], rad, sl, n=8, kind="raw")
    # Central machined pressure manifold block + brass/titanium valve collars
    box((-0.18, -hw * 0.72, -depth + 0.014), (0.18, hw * 0.72, -0.004), "machinery", kind="fine")
    for fx in (-0.10, 0.10):
        cyl((fx, -hw * 0.35, -0.004), (fx, -hw * 0.35, 0.010), 0.022, "metal_bare", n=10, kind="raw")
        cyl((fx, hw * 0.35, -0.004), (fx, hw * 0.35, 0.010), 0.020, "hazard", n=10, kind="raw")
    # Protective flush louvre grille covers spanning the fore & aft thirds of the trench
    for g0, g1 in ((-hl + 0.04, -0.32), (0.32, hl - 0.04)):
        if g1 - g0 > 0.25:
            slats = max(4, int((g1 - g0) / 0.075))
            for k in range(slats):
                sf = lerp(g0 + 0.02, g1 - 0.02, k / max(slats - 1, 1))
                box((sf - 0.014, -hw + 0.010, 0.002), (sf + 0.014, hw - 0.010, 0.011), "metal_dark", kind="raw")
            # Securing bridge strap
            mid = 0.5 * (g0 + g1)
            box((mid - 0.022, -hw - 0.015, 0.006), (mid + 0.022, hw + 0.015, 0.016), "metal_bare", kind="fine")
    # Perimeter corner bolts
    for fx in (-hl - 0.016, 0.0, hl + 0.016):
        for ry in (-hw - 0.016, hw + 0.016):
            fastener((fx, ry, 0.012), (0.0, 0.0, 1.0), radius=0.007, slot="metal_bare")


def pitot_sensor_probe(scale=1.0):
    """Machined titanium aerodynamic pitot/static air-data probe. Local +F forward, +U out of hull."""
    with placed(scale=scale):
        # Chamfered oval-hex mounting base plate + fasteners
        box((-0.075, -0.036, -0.008), (0.075, 0.036, 0.012), "metal_dark", kind="fine")
        for fx in (-0.052, 0.052):
            for ry in (-0.020, 0.020):
                fastener((fx, ry, 0.012), (0.0, 0.0, 1.0), radius=0.005, slot="metal_bare")
        # Swept aerodynamic pylon stalk
        prism(
            [V(0.045, -0.010, 0.010), V(-0.045, -0.010, 0.010), V(-0.015, -0.007, 0.115), V(0.055, -0.007, 0.115)],
            (0.0, 0.020, 0.0),
            "hull_secondary",
            kind="fine",
        )
        # Forward tapered machined titanium pitot needle + static pressure collar rings
        revolve(
            (-0.02, 0.0, 0.115),
            (1.0, 0.0, 0.0),
            [(0.0, 0.014), (0.08, 0.014), (0.14, 0.011), (0.36, 0.007), (0.46, 0.003), (0.48, 0.0)],
            ["metal_dark", "metal_bare", "metal_bare", "metal_bare", "metal_bare"],
            n=10,
        )
        revolve((0.12, 0.0, 0.115), (1.0, 0.0, 0.0), [(0.0, 0.016), (0.024, 0.016), (0.024, 0.011), (0.0, 0.011)], "hull_accent", n=10, loop=True, kind="raw")


def whip_comms_antenna(height=0.52, sweep=0.22):
    """Low-profile swept whip/blade comms antenna with shock spring collar & mounting plinth."""
    box((-0.09, -0.042, -0.010), (0.09, 0.042, 0.014), "metal_dark", kind="fine")
    cyl((0.0, 0.0, 0.012), (-0.015, 0.0, 0.068), 0.022, "metal_bare", n=10, kind="raw")
    # Coiled shock spring collar + tapered whip rod
    for k in range(3):
        u0 = 0.022 + k * 0.014
        revolve((0.0, 0.0, u0), (0.0, 0.0, 1.0), [(0.0, 0.027), (0.008, 0.027), (0.008, 0.018), (0.0, 0.018)], "metal_dark", n=10, loop=True, kind="raw")
    cyl((-0.015, 0.0, 0.064), (-sweep, 0.0, height), 0.010, "metal_bare", n=8, radius1=0.003, kind="raw")
    ball((-sweep, 0.0, height), 0.008, "hull_accent", n=8, kind="raw")


def flap_hinge_fairing(length=1.08):
    """Sculpted aerodynamic under-wing aileron/flap hinge fairing with visible actuator rod."""
    rings = [
        hex_ring(length * 0.45, 0.0, 0.0, 0.038, 0.045, 0.65, 0.65),
        hex_ring(length * 0.10, 0.0, -0.045, 0.056, 0.062, 0.72, 0.72),
        hex_ring(-length * 0.35, 0.0, -0.036, 0.048, 0.052, 0.70, 0.70),
        hex_ring(-length * 0.55, 0.0, -0.008, 0.022, 0.024, 0.65, 0.65),
    ]
    loft_solid(rings, "hull_secondary", kind="plate")
    # Visible machined hydraulic actuator linkage rod tucked aft
    cyl((-length * 0.25, 0.0, -0.062), (-length * 0.52, 0.0, -0.018), 0.014, "metal_bare", n=8, kind="raw")
    box((-length * 0.32, -0.032, -0.072), (-length * 0.14, 0.032, -0.044), "metal_dark", kind="fine")


def vortex_generator_row(count=5, span=0.82, height=0.042, chord=0.11):
    """Row of crisp angled low-profile aerodynamic vortex generators / strake fences."""
    for i in range(count):
        ry = lerp(-span * 0.5, span * 0.5, i / max(count - 1, 1))
        prism(
            [V(chord * 0.5, ry - 0.004, -0.005), V(-chord * 0.5, ry - 0.004, -0.005),
             V(-chord * 0.55, ry + 0.014, height), V(-chord * 0.15, ry + 0.014, height)],
            (0.0, 0.008, 0.0),
            "metal_dark",
            kind="raw",
        )


def wingtip_light_guard(length=0.52, stand=0.075):
    """Protective machined titanium arch guard shielding wingtip formation/navigation lights."""
    pipe(
        [V(-length * 0.5, 0.0, 0.0), V(-length * 0.38, stand, 0.0),
         V(length * 0.38, stand, 0.0), V(length * 0.5, 0.0, 0.0)],
        0.011,
        "metal_bare",
        n=8,
        kind="raw",
    )
    for fx in (-length * 0.48, length * 0.48):
        box((fx - 0.025, -0.015, -0.022), (fx + 0.025, 0.018, 0.022), "metal_dark", kind="fine")


def tail_boom_collar(half_w=0.44, half_h=0.48, length=0.34):
    """Heavy riveted aerospace structural join collar wrapping a tail-boom or fin root."""
    outer = hex_ring(-length * 0.5, 0.0, 0.0, half_w * 1.11, half_h * 1.11, 0.72, 0.68)
    inner = hex_ring(-length * 0.5, 0.0, 0.0, half_w * 0.96, half_h * 0.96, 0.72, 0.68)
    ring_frame(outer, inner, (length, 0.0, 0.0), "hull_trim", kind="hard")
    for p in outer:
        n_out = Vector((0.0, p.y, p.z)).normalized()
        fastener(p + Vector((length * 0.25, 0.0, 0.0)), n_out, radius=0.012, slot="metal_bare")
        fastener(p + Vector((length * 0.75, 0.0, 0.0)), n_out, radius=0.012, slot="metal_bare")


def hull_stencil_plate(stencil="wyv04", length=0.72, height=0.22, lift=0.004, v_along_r=-1.0):
    """Flush UV-mapped aerospace stencil plate (`wyv04`, `no_step`, `rescue`, `dock`, `warning_thrust`)."""
    u0, u1 = STENCIL_U[stencil]
    trim_plate(length, height, u0, u1, band="aerospace_stencils", lift=lift, v_along_r=v_along_r)


def chevron_trim_strip(length=0.68, height=0.12, rescue_red=False, lift=0.004, v_along_r=-1.0):
    """Flush UV-mapped diagonal caution chevron strip (yellow/black or red/white rescue)."""
    u0, u1 = (0.52, 0.98) if rescue_red else (0.02, 0.48)
    trim_plate(length, height, u0, u1, band="caution_chevrons", lift=lift, v_along_r=v_along_r, keep_readable=False)


# ----------------------------------------------------------------------------------------------
# Modular Medivac / Search-and-Rescue Hardpoints (Swappable Role Modules!)
# ----------------------------------------------------------------------------------------------

def medivac_radar_dome(scale=1.0):
    """Dorsal long-range Search-and-Rescue multi-band radar dome & transponder pod."""
    with placed(scale=scale):
        # Armored circular mounting plinth & cooling louver ring
        revolve(
            (0.0, 0.0, 0.0),
            (0.0, 0.0, 1.0),
            [(-0.04, 0.62), (0.14, 0.58), (0.24, 0.46), (0.24, 0.0)],
            ["hull_secondary", "metal_dark", "metal_bare"],
            n=28,
        )
        # Sculpted faceted aerospace AWACS/SAR radome saucer with crimson-white livery ring
        revolve(
            (0.0, 0.0, 0.22),
            (0.0, 0.0, 1.0),
            [
                (0.0, 0.36), (0.10, 0.86), (0.18, 0.94), (0.26, 0.94),
                (0.36, 0.78), (0.44, 0.42), (0.48, 0.0),
            ],
            ["hull_secondary", "hull_primary", "hull_accent", "hull_primary", "hull_primary", "hull_primary"],
            n=32,
        )
        # Twin dorsal medical rescue cross bars on top of radome
        box((-0.26, -0.07, 0.68), (0.26, 0.07, 0.708), "hull_accent", kind="raw")
        box((-0.07, -0.26, 0.68), (0.07, 0.26, 0.708), "hull_accent", kind="raw")
        # Perimeter fasteners & rescue beacon strobe
        for i in range(8):
            a = 2.0 * math.pi * i / 8.0
            fastener((math.cos(a) * 0.56, math.sin(a) * 0.56, 0.14), (math.cos(a), math.sin(a), 0.3), radius=0.015, slot="metal_bare")
        cyl((0.0, 0.0, 0.69), (0.0, 0.0, 0.77), 0.055, "metal_dark", n=14)
        ball((0.0, 0.0, 0.80), 0.052, "light_red", n=12, kind="raw")
        # Trailing SAR transponder whip aerials
        for side in (-1, 1):
            cyl((-0.42, side * 0.24, 0.26), (-0.78, side * 0.34, 0.74), 0.008, "metal_bare", n=8, kind="raw")


def medivac_evac_pod(scale=1.0):
    """Under-wing pressurized medical evacuation & rescue winch pod (swaps with wing ordnance pylon!)."""
    with placed(scale=scale):
        # Swept mounting pylon
        prism(
            [V(0.82, -0.055, 0.06), V(-0.88, -0.055, 0.06), V(-0.66, -0.055, -0.24), V(0.54, -0.055, -0.24)],
            (0.0, 0.11, 0.0),
            "hull_secondary",
            kind="plate",
        )
        # Pressurized cylindrical-hexagonal Medivac rescue capsule
        pod_rings = [
            hex_ring(1.25, 0.0, -0.52, 0.16, 0.15, 0.72, 0.72),
            hex_ring(0.85, 0.0, -0.52, 0.30, 0.28, 0.74, 0.74),
            hex_ring(-0.85, 0.0, -0.52, 0.30, 0.28, 0.74, 0.74),
            hex_ring(-1.22, 0.0, -0.52, 0.18, 0.16, 0.72, 0.72),
        ]
        loft_solid(
            pod_rings,
            lambda st, ed: "hull_accent" if st == 1 and ed in (1, 5) else "armor_dark" if ed == 0 else "hull_primary",
            kind="plate",
        )
        # Forward search floodlight lens & medical cross emblem on flanks
        cyl((1.22, 0.0, -0.52), (1.30, 0.0, -0.52), 0.11, "metal_dark", n=16)
        cyl((1.29, 0.0, -0.52), (1.31, 0.0, -0.52), 0.088, "light_white", n=16, kind="raw")
        for side in (-1, 1):
            ry = side * 0.304
            box((-0.20, ry - 0.005, -0.56), (0.20, ry + 0.005, -0.48), "hull_accent", kind="raw")
            box((-0.04, ry - 0.005, -0.68), (0.04, ry + 0.005, -0.36), "hull_accent", kind="raw")
        # Red-white rescue chevron trim band wrapping pod nose & aft hoist winch hook
        with placed((0.55, 0.30, -0.52), forward=(1, 0, 0), up=(0, 1, 0)):
            chevron_trim_strip(length=0.42, height=0.10, rescue_red=True)
        cyl((-0.35, 0.0, -0.78), (-0.35, 0.0, -0.88), 0.055, "metal_bare", n=12)
        box((-0.55, -0.10, -0.84), (-0.15, 0.10, -0.78), "metal_dark", kind="fine")


def rescue_searchlight_turret(scale=1.0):
    """Chin-mounted dual high-intensity SAR searchlight & FLIR thermal sensor turret."""
    with placed(scale=scale):
        revolve(
            (0.0, 0.0, 0.0),
            (0.0, 0.0, 1.0),
            [(0.08, 0.34), (-0.04, 0.36), (-0.10, 0.28), (-0.10, 0.0)],
            "metal_dark",
            n=24,
        )
        turret_rings = [
            hex_ring(-0.34, 0.0, -0.26, 0.28, 0.18, 0.75, 0.65),
            hex_ring(0.06, 0.0, -0.27, 0.32, 0.20, 0.75, 0.65),
            hex_ring(0.32, 0.0, -0.28, 0.24, 0.16, 0.72, 0.68),
        ]
        loft_solid(turret_rings, lambda st, ed: "hull_accent" if ed == 3 else "hull_primary", kind="plate")
        # Twin side high-intensity SAR searchlight pods
        for side in (-1, 1):
            ry = side * 0.34
            cyl((-0.18, ry, -0.28), (0.34, ry, -0.29), 0.105, "metal_dark", n=16)
            cyl((0.33, ry, -0.29), (0.36, ry, -0.29), 0.085, "light_white", n=16, kind="raw")
            box((-0.14, ry - 0.04, -0.19), (0.24, ry + 0.04, -0.16), "hull_accent", kind="fine")
        # Forward FLIR optical dome
        cyl((0.28, 0.0, -0.28), (0.38, 0.0, -0.285), 0.115, "metal_dark", n=20)
        cyl((0.37, 0.0, -0.285), (0.39, 0.0, -0.286), 0.090, "glass", n=20, kind="raw")


def rescue_flare_dispenser_pod():
    """Conformal cheek SAR flare/beacon dispenser & LIDAR pod (swaps with cheek blaster pod!)."""
    rings = [
        hex_ring(-0.85, 0.0, 0.0, 0.11, 0.09, 0.65, 0.65),
        hex_ring(-0.20, 0.0, 0.0, 0.21, 0.17, 0.72, 0.72),
        hex_ring(0.95, 0.0, 0.0, 0.20, 0.16, 0.72, 0.72),
        hex_ring(1.52, 0.0, 0.0, 0.14, 0.12, 0.70, 0.70),
    ]
    loft_solid(rings, "hull_primary", kind="plate")
    box((-0.10, -0.18, 0.12), (0.85, 0.18, 0.175), "hull_accent", kind="raw")
    # Forward rescue strobe & thermal LIDAR optical bank
    box((1.50, -0.09, -0.06), (1.58, 0.09, 0.06), "metal_dark", kind="fine")
    box((1.56, -0.065, -0.035), (1.60, 0.065, 0.035), "light_white", kind="raw")
    for i in range(4):
        cyl((0.10 + i * 0.22, 0.19, 0.0), (0.10 + i * 0.22, 0.23, 0.0), 0.032, "metal_bare", n=10, kind="raw")


def radiator_louver_bay(length=1.20, width=0.38, depth=0.045, slats=None):
    """Recessed aerospace thermal radiator louver bay with chamfered bezel, angled slats & bolts.

    Local F along length, R across width, U out of hull surface.
    """
    hl, hw = length * 0.5, width * 0.5
    outer = [V(-hl - 0.04, -hw - 0.04, -0.015), V(hl + 0.04, -hw - 0.04, -0.015),
             V(hl + 0.04, hw + 0.04, -0.015), V(-hl - 0.04, hw + 0.04, -0.015)]
    inner = [V(-hl, -hw, -0.015), V(hl, -hw, -0.015), V(hl, hw, -0.015), V(-hl, hw, -0.015)]
    ring_frame(outer, inner, (0.0, 0.0, depth + 0.015), "hull_secondary", kind="hard")
    box((-hl, -hw, -0.022), (hl, hw, 0.006), "armor_dark", kind="raw")
    count = slats or max(5, int(length / 0.085))
    for i in range(count):
        f0 = lerp(-hl + 0.025, hl - 0.025, i / count)
        f1 = lerp(-hl + 0.025, hl - 0.025, (i + 0.62) / count)
        hexa(
            [
                V(f0, -hw + 0.015, 0.004), V(f1, -hw + 0.015, depth * 0.88),
                V(f1, hw - 0.015, depth * 0.88), V(f0, hw - 0.015, 0.004),
                V(f0 + 0.014, -hw + 0.015, 0.004), V(f1 + 0.014, -hw + 0.015, depth * 0.88),
                V(f1 + 0.014, hw - 0.015, depth * 0.88), V(f0 + 0.014, hw - 0.015, 0.004),
            ],
            "metal_bare" if i % 3 == 0 else "metal_dark",
            kind="raw",
        )
    for fx in (-hl - 0.02, hl + 0.02):
        for ry in (-hw - 0.02, hw + 0.02):
            fastener((fx, ry, depth), (0.0, 0.0, 1.0), radius=0.009, slot="metal_bare")


def main_thruster_nacelle_pod(scale=1.0, accent_lip=True):
    """Reusable multi-vane sculpted aerospace main thruster nacelle pod.

    Includes faceted hexagonal hull, dorsal spine fairing with recessed radiator louvers,
    lateral cooling louver bays, ventral stabilizer strake, forward raked intake with inner
    turbine stator blades, RCS vernier pocket, and aft multi-petal vectoring plasma thruster.
    """
    with placed(scale=scale):
        stations = [
            (2.45, 0.80, 0.56, 0.72, 0.72),
            (1.90, 0.92, 0.68, 0.74, 0.72),
            (0.60, 0.96, 0.72, 0.74, 0.70),
            (-1.20, 0.94, 0.70, 0.74, 0.70),
            (-2.35, 0.86, 0.64, 0.72, 0.70),
            (-2.85, 0.78, 0.58, 0.72, 0.72),
        ]
        rings = [hex_ring(f, 0.0, 0.0, hw, hh, tt, bt) for f, hw, hh, tt, bt in stations]
        loft_solid(
            rings,
            lambda st, ed: (
                "hull_primary"
                if ed == 3
                else "hull_secondary"
                if ed in (2, 4)
                else "armor_dark"
                if ed == 0
                else "hull_trim"
            ),
            kind="plate",
        )
        # Dorsal spine ridge fairing + livery stripe + dorsal radiator louver bay
        ridge_rings = [
            hex_ring(1.85, 0.0, 0.74, 0.34, 0.14, 0.65, 0.90),
            hex_ring(0.50, 0.0, 0.80, 0.42, 0.18, 0.65, 0.90),
            hex_ring(-1.60, 0.0, 0.78, 0.40, 0.17, 0.65, 0.90),
            hex_ring(-2.45, 0.0, 0.70, 0.30, 0.12, 0.65, 0.90),
        ]
        loft_solid(ridge_rings, lambda st, ed: "hull_accent" if ed == 3 else "hull_secondary", kind="plate")
        with placed((-1.00, 0.0, 0.945)):
            radiator_louver_bay(length=1.18, width=0.40, depth=0.036, slats=12)
        # Lateral radiator louver bays on outboard flank
        with placed((-0.45, 0.90, 0.16), forward=(1, 0, 0), up=(0, 0.96, 0.28)):
            radiator_louver_bay(length=1.42, width=0.28, depth=0.032, slats=14)
        # Ventral stabilizing strake
        prism(
            [V(0.65, -0.045, -0.66), V(-2.35, -0.045, -0.60), V(-2.60, -0.045, -1.04), V(-1.45, -0.045, -1.08)],
            (0.0, 0.09, 0.0),
            "hull_secondary",
            kind="plate",
        )
        # Forward raked intake with inner turbine stator blades
        with placed((2.40, 0.0, 0.0)):
            raked_nacelle_intake(width=1.58, height=1.10, depth=0.78, accent_lip=accent_lip)
        # Aft multi-petal hexagonal vectoring plasma thruster
        with placed((-2.85, 0.0, 0.0)):
            hex_vectoring_thruster(width=1.42, height=1.02, depth=0.96)
        # Forward cheek RCS vernier quad pocket + intake warning chevron & aft thrust stencil
        with placed((1.10, 0.86, 0.26), forward=(1, 0, 0), up=(0, 0.86, 0.50)):
            rcs_vernier_pod(scale=0.82)
        with placed((2.12, 0.84, 0.22), forward=(1, 0, 0), up=(0, 0.90, 0.42)):
            chevron_trim_strip(length=0.52, height=0.11, rescue_red=False, v_along_r=-1.0)
        with placed((-2.15, 0.82, 0.20), forward=(1, 0, 0), up=(0, 0.90, 0.42)):
            hull_stencil_plate("warning_thrust", length=0.72, height=0.14, v_along_r=-1.0)


# ----------------------------------------------------------------------------------------------
# Weapons & Sensor Hardware
# ----------------------------------------------------------------------------------------------

def chin_autocannon_turret(scale=1.0):
    """Low-profile faceted armored chin gimbal with dual perforated autocannons & optical pod."""
    with placed(scale=scale):
        # Armored mounting collar
        revolve(
            (0.0, 0.0, 0.0),
            (0.0, 0.0, 1.0),
            [(0.08, 0.34), (-0.04, 0.36), (-0.10, 0.28), (-0.10, 0.0)],
            "metal_dark",
            n=24,
        )
        # Sleek faceted hexagonal turret housing (not a primitive ball!)
        turret_rings = [
            hex_ring(-0.34, 0.0, -0.26, 0.26, 0.16, 0.75, 0.65),
            hex_ring(0.05, 0.0, -0.27, 0.30, 0.18, 0.75, 0.65),
            hex_ring(0.32, 0.0, -0.28, 0.22, 0.14, 0.72, 0.68),
        ]
        loft_solid(turret_rings, "hull_secondary", kind="plate")
        # Dual side weapon receivers + long barrels with cooling jackets & muzzle brakes
        for side in (-1, 1):
            ry = side * 0.31
            box((-0.24, ry - 0.065, -0.35), (0.30, ry + 0.065, -0.20), "armor_dark", kind="hard")
            box((-0.18, ry - 0.045, -0.21), (0.24, ry + 0.045, -0.175), "hull_secondary", kind="fine")
            # Main barrel & ventilated shroud
            cyl((0.28, ry, -0.285), (1.28, ry, -0.305), 0.028, "metal_dark", n=12)
            cyl((0.30, ry, -0.285), (0.76, ry, -0.295), 0.044, "metal_dark", n=12)
            for k in range(3):
                fx = 0.38 + k * 0.14
                revolve((fx, ry, -0.288), (1.0, 0.0, -0.02), [(0.0, 0.050), (0.04, 0.050), (0.04, 0.036), (0.0, 0.036)], "metal_bare", n=12, loop=True, kind="fine")
            # Muzzle brake
            revolve((1.16, ry, -0.303), (1.0, 0.0, -0.02), [(0.0, 0.044), (0.14, 0.044), (0.14, 0.024), (0.0, 0.024)], "metal_bare", n=12, loop=True, kind="fine")
        # Forward optical targeting aperture
        cyl((0.28, 0.0, -0.28), (0.37, 0.0, -0.285), 0.105, "metal_dark", n=20)
        cyl((0.365, 0.0, -0.285), (0.38, 0.0, -0.286), 0.082, "glass", n=20, kind="raw")
        box((0.24, -0.05, -0.17), (0.34, 0.05, -0.14), "metal_bare", kind="fine")


def cheek_blaster_pod():
    """Conformal sleek fuselage cheek cannon pod built along +F from local origin."""
    rings = [
        hex_ring(-0.85, 0.0, 0.0, 0.11, 0.09, 0.65, 0.65),
        hex_ring(-0.20, 0.0, 0.0, 0.21, 0.17, 0.72, 0.72),
        hex_ring(0.95, 0.0, 0.0, 0.20, 0.16, 0.72, 0.72),
        hex_ring(1.55, 0.0, 0.0, 0.14, 0.12, 0.70, 0.70),
    ]
    loft_solid(rings, "hull_secondary", kind="plate")
    box((-0.10, -0.18, 0.12), (0.85, 0.18, 0.175), "hull_accent", kind="raw")
    # Barrel assembly
    revolve((1.55, 0.0, 0.0), (1.0, 0.0, 0.0), [(-0.04, 0.092), (0.44, 0.078), (0.44, 0.052), (-0.04, 0.052)], "metal_dark", n=14, loop=True)
    for i in range(3):
        revolve((1.62 + i * 0.11, 0.0, 0.0), (1.0, 0.0, 0.0), [(0.0, 0.086), (0.045, 0.086), (0.045, 0.058), (0.0, 0.058)], "metal_bare", n=14, loop=True, kind="fine")
    cyl((1.55, 0.0, 0.0), (2.68, 0.0, 0.0), 0.038, "metal_dark", n=12)
    revolve((2.54, 0.0, 0.0), (1.0, 0.0, 0.0), [(0.0, 0.056), (0.16, 0.056), (0.16, 0.028), (0.0, 0.028)], "metal_bare", n=12, loop=True, kind="fine")


def wing_ordnance_pylon():
    """Sleek swept under-wing stores pylon carrying twin guided missiles."""
    prism(
        [V(0.85, -0.045, 0.06), V(-0.92, -0.045, 0.06), V(-0.68, -0.045, -0.28), V(0.50, -0.045, -0.28)],
        (0.0, 0.09, 0.0),
        "hull_secondary",
        kind="plate",
    )
    box((0.62, -0.26, -0.34), (-0.82, 0.26, -0.28), "metal_dark", kind="hard")
    for r in (-0.18, 0.18):
        box((0.56, r - 0.035, -0.39), (-0.76, r + 0.035, -0.34), "metal_bare", kind="fine")
        revolve(
            (0.0, r, -0.49),
            (1.0, 0.0, 0.0),
            [(-0.96, 0.0), (-0.94, 0.078), (0.74, 0.078), (0.98, 0.045), (1.08, 0.0)],
            ["metal_dark", "hull_primary", "hull_accent", "metal_dark"],
            n=14,
        )
        for a in range(4):
            angle = math.pi / 4 + a * math.pi / 2
            radial = Vector((0.0, math.cos(angle), math.sin(angle)))
            base = Vector((-0.72, r, -0.49))
            prism(
                [
                    base + radial * 0.065 + Vector((0.22, 0, 0)),
                    base + radial * 0.065 + Vector((-0.20, 0, 0)),
                    base + radial * 0.19 + Vector((-0.20, 0, 0)),
                    base + radial * 0.19 + Vector((-0.05, 0, 0)),
                ],
                radial.cross(Vector((1.0, 0.0, 0.0))) * 0.011,
                "hull_secondary",
                kind="raw",
            )


def dorsal_docking_collar():
    """Flush aerospace dorsal docking ring with hatch, bolts & safety latches."""
    revolve(
        (0.0, 0.0, 0.0),
        (0.0, 0.0, 1.0),
        [(-0.03, 0.56), (0.04, 0.56), (0.095, 0.50), (0.095, 0.40), (-0.03, 0.40)],
        ["metal_dark", "metal_bare", "metal_bare", "metal_dark", "metal_dark"],
        n=36,
        loop=True,
    )
    revolve(
        (0.0, 0.0, 0.0),
        (0.0, 0.0, 1.0),
        [(-0.03, 0.40), (0.05, 0.40), (0.065, 0.36), (0.065, 0.0)],
        "hull_secondary",
        n=36,
    )
    box((-0.28, -0.03, 0.06), (0.28, 0.03, 0.085), "metal_dark", kind="fine")
    cyl((0.0, 0.0, 0.06), (0.0, 0.0, 0.105), 0.08, "metal_bare", n=16)
    for i in range(12):
        a = 2.0 * math.pi * i / 12
        fastener((math.cos(a) * 0.525, math.sin(a) * 0.525, 0.04), (0.0, 0.0, 1.0), radius=0.018)
    for i in range(4):
        a = math.pi / 4 + math.pi / 2 * i
        cx, cy = math.cos(a) * 0.45, math.sin(a) * 0.45
        box((cx - 0.045, cy - 0.045, 0.085), (cx + 0.045, cy + 0.045, 0.115), "hazard", kind="fine")


def sensor_blade_mast(height=0.36, slot="hull_secondary"):
    """Swept stealth aerospace blade antenna."""
    prism(
        [V(0.16, -0.012, -0.02), V(-0.14, -0.012, -0.02), V(-0.26, -0.012, height), V(-0.10, -0.012, height)],
        (0.0, 0.024, 0.0),
        slot,
        kind="plate",
    )
    box((-0.18, -0.042, -0.02), (0.20, 0.042, 0.014), "metal_dark", kind="hard")


def faceted_comms_mast(height=0.48, slot="hull_secondary"):
    """Faceted aerospace sensor & comms mast with transponder pod, dual whip aerials & strobe tip."""
    # Chamfered mounting plinth
    plinth_rings = [
        hex_ring(-0.26, 0.0, 0.02, 0.16, 0.04, 0.70, 0.80),
        hex_ring(0.24, 0.0, 0.02, 0.14, 0.04, 0.70, 0.80),
    ]
    loft_solid(plinth_rings, "metal_dark", kind="hard")
    # Main swept faceted vertical fin
    prism(
        [V(0.18, -0.022, 0.02), V(-0.18, -0.022, 0.02), V(-0.30, -0.016, height), V(-0.08, -0.016, height)],
        (0.0, 0.044, 0.0),
        slot,
        kind="plate",
    )
    # Forward-facing faceted microwave/LIDAR pod at top of mast
    pod_rings = [
        hex_ring(-0.32, 0.0, height * 0.78, 0.055, 0.042, 0.70, 0.70),
        hex_ring(0.06, 0.0, height * 0.78, 0.062, 0.048, 0.70, 0.70),
        hex_ring(0.16, 0.0, height * 0.78, 0.036, 0.030, 0.70, 0.70),
    ]
    loft_solid(pod_rings, "metal_bare", kind="fine")
    # Forward cyan sensor eye + twin trailing comms rods
    box((0.155, -0.022, height * 0.78 - 0.016), (0.175, 0.022, height * 0.78 + 0.016), "screen", kind="raw")
    for side in (-1, 1):
        cyl((-0.18, side * 0.055, height * 0.55), (-0.42, side * 0.085, height * 0.96), 0.006, "metal_bare", n=6, kind="raw")
    box((-0.24, -0.014, height), (-0.12, 0.014, height + 0.024), "hull_accent", kind="raw")


# ----------------------------------------------------------------------------------------------
# Articulated Landing Gear & Two-Leaf Rear Boarding Ramp (100% compatible with SpaceShipParts.cpp)
# ----------------------------------------------------------------------------------------------

def landing_gear_leg(top, twin=False, parts=None):
    """Articulated heavy aerospace landing gear leg built upward from ground (local U = 0)."""
    parts = parts or {}
    part = lambda piece: moving(parts.get(piece, parts.get("leg", "")))

    pads = ((-0.37, 0.37),) if not twin else ((-0.64, -0.10), (0.10, 0.64))
    with part("foot"):
        for r0, r1 in pads:
            box((-0.52, r0, 0.035), (0.52, r1, 0.13), "armor_dark")
            for way, reach, lift in ((1, 0.74, 0.14), (-1, 0.70, 0.12)):
                hexa(
                    [
                        V(way * 0.52, r0, 0.035),
                        V(way * 0.52, r1, 0.035),
                        V(way * 0.52, r1, 0.13),
                        V(way * 0.52, r0, 0.13),
                        V(way * reach, r0 + 0.07, lift),
                        V(way * reach, r1 - 0.07, lift),
                        V(way * (reach - 0.02), r1 - 0.07, lift + 0.05),
                        V(way * (reach - 0.02), r0 + 0.07, lift + 0.05),
                    ],
                    "armor_dark",
                )
            box((-0.50, r0 + 0.03, 0.0), (0.50, r1 - 0.03, 0.04), "rubber", kind="raw")
            for r in (r0, r1):
                box((-0.47, r - 0.018, 0.06), (0.47, r + 0.018, 0.155), "metal_dark")
                for f in (-0.36, -0.12, 0.12, 0.36):
                    side_s = sgn(r - (r0 + r1) / 2.0)
                    fastener((f, r + 0.018 * side_s, 0.11), (0.0, side_s, 0.0), radius=0.013, slot="metal_bare")
            box((0.40, r0 + 0.03, 0.128), (0.50, r1 - 0.03, 0.136), "hazard", kind="raw")
            mid = (r0 + r1) * 0.5
            for r in (r0 + 0.12, r1 - 0.12):
                box((-0.38, r - 0.025, 0.13), (0.38, r + 0.025, 0.16), "metal_dark")
            hexa(
                [
                    V(0.34, mid - 0.13, 0.13),
                    V(0.34, mid + 0.13, 0.13),
                    V(-0.34, mid + 0.13, 0.13),
                    V(-0.34, mid - 0.13, 0.13),
                    V(0.13, mid - 0.10, 0.27),
                    V(0.13, mid + 0.10, 0.27),
                    V(-0.13, mid + 0.10, 0.27),
                    V(-0.13, mid - 0.10, 0.27),
                ],
                "metal_dark",
            )
        span = 0.25 if not twin else 0.62
        axle = 0.27
        cyl((0.0, -span, axle), (0.0, span, axle), 0.095, "metal_bare", n=18)
        for r in (-span, span):
            cyl((0.0, r - 0.02 * sgn(r), axle), (0.0, r + 0.035 * sgn(r), axle), 0.125, "metal_dark", n=18)

    with part("leg"):
        sleeve = axle + (top - axle) * 0.45
        cyl((0.0, 0.0, axle), (0.0, 0.0, sleeve + 0.12), 0.088, "metal_bare", n=20)
        cyl((0.0, 0.0, sleeve), (0.0, 0.0, top + 0.25), 0.15, "metal_dark", n=20)
        for u in (sleeve - 0.01, top - 0.09):
            revolve((0.0, 0.0, u), (0.0, 0.0, 1.0), [(0.0, 0.185), (0.07, 0.185), (0.07, 0.13), (0.0, 0.13)], "metal_bare", n=20, loop=True)
        for i in range(8):
            a = 2.0 * math.pi * i / 8
            fastener((math.cos(a) * 0.16, math.sin(a) * 0.16, sleeve + 0.06), (0.0, 0.0, 1.0), radius=0.015, slot="metal_dark")
        boot, profile = axle + 0.085, []
        for k in range(5):
            profile += [(boot + k * 0.034, 0.100), (boot + k * 0.034 + 0.017, 0.128)]
        revolve((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), [(boot - 0.01, 0.0)] + profile + [(boot + 0.17, 0.100), (boot + 0.18, 0.0)], "rubber", n=16)

        elbow = V(0.46, 0.0, (sleeve + axle) * 0.5 + 0.06)
        with part("links"):
            for r in (-0.08, 0.08):
                bar(V(0.13, r, sleeve + 0.04), elbow + Vector((0, r, 0)), 0.035, 0.085, "metal_dark", up=(0, 1, 0))
                bar(elbow + Vector((0, r, 0)), V(0.09, r, axle + 0.03), 0.035, 0.085, "metal_dark", up=(0, 1, 0))
            cyl(elbow + Vector((0, -0.12, 0)), elbow + Vector((0, 0.12, 0)), 0.036, "metal_bare", n=10)

        foot_end, hull_end = V(-0.10, 0.0, sleeve + 0.14), V(-0.98, 0.0, top + 0.08)
        with part("brace"):
            cyl(foot_end, mix(foot_end, hull_end, 0.5), 0.04, "metal_bare", n=12)
            cyl(mix(foot_end, hull_end, 0.42), hull_end, 0.065, "metal_dark", n=14)
        ball(foot_end, 0.075, "metal_dark", n=10)
        if parts.get("brace"):
            GEAR_POINTS[parts["brace"]] = (world(hull_end), world(foot_end))
        if not twin:
            side_end = V(0.0, -0.66, top + 0.06)
            cyl(V(0.0, -0.11, sleeve + 0.16), side_end, 0.045, "metal_dark", n=12)

        pipe([V(-0.17, 0.06, top + 0.1), V(-0.17, 0.06, sleeve + 0.05), V(-0.12, 0.09, axle + 0.12), V(-0.06, 0.13, axle + 0.02)], 0.016, "rubber", n=6, kind="raw")
        pipe([V(-0.17, -0.06, top + 0.1), V(-0.17, -0.06, sleeve + 0.2), V(-0.14, -0.08, sleeve + 0.02)], 0.013, "metal_bare", n=6, kind="raw")
        # Secondary braided hydraulic brake hose + strain-relief manifold block on lower strut
        pipe([V(-0.15, 0.12, top + 0.05), V(-0.19, 0.15, sleeve + 0.12), V(-0.15, 0.16, axle + 0.16), V(-0.04, 0.18, axle + 0.05)], 0.012, "machinery", n=6, kind="raw")
        box((-0.18, -0.08, sleeve + 0.18), (-0.11, 0.08, sleeve + 0.28), "metal_dark", kind="fine")
        # Tow-bar clevis lugs + cross-pin on nose gear front axle (twin=True)
        if twin:
            for ry in (-0.13, 0.13):
                box((0.06, ry - 0.022, axle - 0.045), (0.28, ry + 0.022, axle + 0.045), "metal_bare", kind="fine")
            cyl((0.23, -0.17, axle), (0.23, 0.17, axle), 0.020, "metal_dark", n=10, kind="raw")
        cyl((0.13, 0.0, top - 0.22), (0.25, 0.0, top - 0.22), 0.075, "metal_dark", n=14)
        cyl((0.25, 0.0, top - 0.22), (0.257, 0.0, top - 0.22), 0.06, "light_white", n=14, kind="raw")
        note_light("landing", (0.26, 0.0, top - 0.22))


def articulated_boarding_ramp(hinge_f, ramp_run, gear_h, half_w, split_m, fold_lift, rear_rake):
    """Two-leaf heavy articulated boarding ramp (`ramp_inner`, `ramp_outer`), modelled lowered."""
    drop = gear_h - 0.03
    angle = math.atan2(drop, ramp_run)
    length = math.hypot(drop, ramp_run)
    frame = placed(
        (hinge_f, 0.0, 0.0),
        forward=(-math.cos(angle), 0.0, -math.sin(angle)),
        up=(-math.sin(angle), 0.0, math.cos(angle)),
    )
    bottom = lambda f: lerp(-0.20, -0.03, f / length)
    rib = lambda f: (
        lerp(-0.26, -0.08, (f - 0.15) / (length * 0.8 - 0.15)),
        lerp(-0.19, -0.05, (f - 0.15) / (length * 0.8 - 0.15)),
    )
    leaves = (("ramp_inner", 0.0, split_m - 0.003), ("ramp_outer", split_m + 0.003, length))
    for name, f0, f1 in leaves:
        with moving(name), frame, mirrored(False):
            hexa(
                [
                    V(f0, -half_w, bottom(f0)),
                    V(f0, half_w, bottom(f0)),
                    V(f0, half_w, -0.02),
                    V(f0, -half_w, -0.02),
                    V(f1, -half_w, bottom(f1)),
                    V(f1, half_w, bottom(f1)),
                    V(f1, half_w, -0.02),
                    V(f1, -half_w, -0.02),
                ],
                "armor_dark",
            )
            f = f0
            while f < f1 - 0.01:
                g = min(f + 0.9, f1)
                box((f + 0.004, -half_w + 0.18, -0.025), (g - 0.004, half_w - 0.18, 0.0), "floor_grate")
                for side in (-1, 1):
                    box((f + 0.004, side * (half_w - 0.172), -0.025), (g - 0.004, side * half_w, 0.0), "hazard")
                f = g
            a, b = max(f0 + 0.15, 0.15), min(f1 - 0.08, length * 0.8)
            if b > a + 0.2:
                for r in (-1.15, -0.45, 0.45, 1.15):
                    (a0, a1), (b0, b1) = rib(a), rib(b)
                    hexa(
                        [
                            V(a, r - 0.05, a0),
                            V(a, r + 0.05, a0),
                            V(a, r + 0.05, a1),
                            V(a, r - 0.05, a1),
                            V(b, r - 0.05, b0),
                            V(b, r + 0.05, b0),
                            V(b, r + 0.05, b1),
                            V(b, r - 0.05, b1),
                        ],
                        "metal_dark",
                    )
            for side in (-1, 1):
                box((max(f0, 0.25), side * half_w, -0.04), (min(f1, length - 0.1), side * (half_w + 0.06), 0.06), "metal_dark")
            if name == "ramp_inner":
                for r in (-1.25, -0.42, 0.42, 1.25):
                    cyl((0.02, r - 0.16, -0.10), (0.02, r + 0.16, -0.10), 0.075, "metal_bare", n=14)
            reach = (half_w + 0.06, half_w + 0.11) if name == "ramp_inner" else (half_w + 0.11, half_w + 0.16)
            for side in (-1, 1):
                cyl((split_m, side * reach[0], fold_lift), (split_m, side * reach[1], fold_lift), 0.05, "metal_bare", n=12)
                lug = (split_m - 0.16, split_m - 0.003) if name == "ramp_inner" else (split_m + 0.003, split_m + 0.16)
                box((lug[0], side * reach[0], -0.06), (lug[1], side * reach[1], fold_lift), "metal_dark")

    foot = hinge_f - ramp_run
    with moving("ramp_outer"), mirrored(False):
        hexa(
            [
                V(foot + 0.01, -half_w, -gear_h),
                V(foot + 0.01, half_w, -gear_h),
                V(foot + 0.01, half_w, -gear_h + 0.031),
                V(foot + 0.01, -half_w, -gear_h + 0.031),
                V(foot - 0.14, -half_w, -gear_h),
                V(foot - 0.14, half_w, -gear_h),
                V(foot - 0.14, half_w, -gear_h + 0.006),
                V(foot - 0.14, -half_w, -gear_h + 0.006),
            ],
            "metal_bare",
        )
    rake = lambda u: hinge_f - rear_rake * u - 0.02
    handhold((rake(0.75), 1.86, 0.75), (rake(1.25), 1.86, 1.25), (-1.0, 0.0, rear_rake), slot="hazard")
    return frame, length, angle
