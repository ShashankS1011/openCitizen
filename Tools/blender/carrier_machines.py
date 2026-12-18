"""Machinery and furniture the Bastion shares with the Halcyon (the same navy yard built both):
copied from halcyon_engineering.py and halcyon_living.py so the two ships do not depend on each
other. Each is built in a local frame: origin on the floor at the wall, local F into the room.
The carrier's own machines (its reactor, engine couplings) are in carrier_engineering.py."""

from carrier_kit import *                                        # noqa: F401,F403
from carrier_plan import *                                       # noqa: F401,F403

E_H = ENG_H                  # the machines' risers reach the engine room's ceiling


def engine_coupling(rng):
    """Where a main engine joins the ship: a thrust ring bolted to the aft wall round the plasma
    throat, its injector, gimbal jacks and a status panel. Local origin on the floor at the wall;
    local F points into the room."""
    box((0.0, -0.86, 0.0), (0.95, 0.86, 0.14), "metal_dark", kind="hard")
    box((0.93, -0.84, 0.0), (0.96, 0.84, 0.14), "hazard", kind="raw")
    box((0.0, -0.86, 0.14), (0.14, 0.86, 2.26), "hull_secondary", kind="hard")
    c = (0.0, 0.0, 1.25)
    revolve(c, (1, 0, 0), [(0.12, 0.80), (0.52, 0.80), (0.62, 0.70), (0.62, 0.50), (0.12, 0.50)],
            ["metal_dark", "metal_bare", "metal_bare", "armor_dark", "armor_dark"], n=32, loop=True)
    bolt_circle((0.62, 0.0, 1.25), (1, 0, 0), 0.62, 12, size=0.026, slot="metal_dark")
    cyl((0.13, 0, 1.25), (0.40, 0, 1.25), 0.50, "armor_dark", n=24, kind="raw")
    cyl((0.40, 0, 1.25), (0.42, 0, 1.25), 0.44, "engine_glow", n=24, kind="raw")
    revolve(c, (1, 0, 0), [(0.42, 0.26), (0.60, 0.24), (0.86, 0.13), (0.96, 0.0)], ["metal_dark", "metal_bare", "metal_dark"], n=20)
    torus((0.74, 0, 1.25), (1, 0, 0), 0.185, 0.03, "hull_accent", n=20, m=6)
    for i in range(4):
        a = math.pi / 4 + math.pi / 2 * i
        radial = Vector((0.0, math.cos(a), math.sin(a)))
        pipe([Vector((0.56, 0, 1.25)) + radial * 0.66, Vector((0.80, 0, 1.25)) + radial * 0.50, Vector((0.80, 0, 1.25)) + radial * 0.19], 0.028, "metal_bare", n=6)
        hexa_lug = Vector((0.14, 0, 1.25)) + radial * 0.98
        box((0.14, hexa_lug[1] - 0.09, hexa_lug[2] - 0.09), (0.36, hexa_lug[1] + 0.09, hexa_lug[2] + 0.09), "metal_dark", kind="trim")
    # Gimbal jacks either side, floor to ring.
    for side in (-1, 1):
        cyl((0.48, side * 0.74, 0.14), (0.48, side * 0.74, 0.62), 0.07, "metal_dark", n=12)
        cyl((0.48, side * 0.74, 0.58), (0.44, side * 0.64, 0.92), 0.04, "metal_bare", n=10)
    # Status panel on the housing, and a stencilled number plate.
    box((0.14, 0.40, 1.92), (0.20, 0.80, 2.20), "metal_dark", kind="trim")
    box((0.20, 0.43, 2.02), (0.204, 0.66, 2.17), "screen", kind="raw")
    led_row((0.20, 0.70, 2.15), (0, 0, -0.05), 3, rng, depth_axis=0)
    box((0.14, -0.78, 1.98), (0.146, -0.42, 2.14), "hazard", kind="raw")
    prop((0.0, -0.86, 0.0), (0.96, 0.86, 2.26))


def shield_generator(rng):
    """An emitter ring held between two capacitor towers on a cabinet. Local origin on the floor
    at the wall; local F points into the room."""
    box((0.0, -1.0, 0.0), (1.2, 1.0, 0.55), "hull_secondary", kind="hard")
    grille((1.2, -0.80, 0.12), (1.214, 0.30, 0.44), 2, pitch=0.06)
    box((1.2, 0.42, 0.14), (1.24, 0.86, 0.44), "metal_dark", kind="trim")
    box((1.24, 0.46, 0.24), (1.244, 0.82, 0.41), "screen", kind="raw")
    led_row((1.24, 0.50, 0.19), (0, 0.07, 0), 5, rng, depth_axis=0)
    box((1.18, -1.0, 0.50), (1.215, 1.0, 0.55), "hazard", kind="raw")
    for side in (-1, 1):
        box((0.10, side * 0.62, 0.55), (0.78, side * 0.98, 2.0), "interior_dark", kind="hard")
        for k in range(9):
            box((0.06, side * 0.58, 0.68 + k * 0.145), (0.82, side * 1.0, 0.72 + k * 0.145), "metal_bare", kind="raw")
        pipe([V(0.62, side * 0.60, 1.30), V(0.62, side * 0.52, 1.30)], 0.05, "metal_dark", n=8)
    torus((0.62, 0, 1.30), (1, 0, 0), 0.47, 0.085, "metal_bare", n=32, m=8)
    torus((0.62, 0, 1.30), (1, 0, 0), 0.30, 0.04, "hull_accent", n=24, m=6)
    ball((0.62, 0, 1.30), 0.15, "screen", n=16, kind="raw")
    for a in (math.pi / 2, math.pi * 7 / 6, math.pi * 11 / 6):
        radial = Vector((0, math.cos(a), math.sin(a)))
        pipe([Vector((0.62, 0, 1.30)) + radial * 0.15, Vector((0.62, 0, 1.30)) + radial * 0.40], 0.02, "metal_dark", n=6, kind="raw")
    box((0.10, -1.0, 2.0), (0.90, 1.0, 2.20), "hull_secondary", kind="hard")
    box((0.90, -0.5, 2.05), (0.906, 0.5, 2.15), "hazard", kind="raw")
    note_light("shield_glow", (0.62, 0, 1.30))
    prop((0.0, -1.0, 0.0), (1.2, 1.0, 2.2))


def jump_drive(rng):
    """A long drum in two saddles, wound with field coils, sight ports in its end caps. Local
    origin on the floor at the wall; local F points into the room, the drum lies along local R."""
    c = Vector((0.72, 0.0, 1.15))
    for r in (-0.95, 0.95):
        prism([V(0.12, r - 0.11, 0.0), V(1.32, r - 0.11, 0.0), V(1.32, r - 0.11, 0.42), V(1.12, r - 0.11, 0.80), V(0.32, r - 0.11, 0.80), V(0.12, r - 0.11, 0.42)],
              (0, 0.22, 0), "metal_dark", kind="hard")
    box((0.12, -1.20, 0.0), (1.32, 1.20, 0.10), "metal_dark", kind="trim")
    revolve(c, (0, 1, 0), [(-1.46, 0.0), (-1.46, 0.30), (-1.38, 0.52), (-1.22, 0.62), (1.22, 0.62), (1.38, 0.52), (1.46, 0.30), (1.46, 0.0)],
            ["metal_dark", "metal_dark", "hull_secondary", "hull_primary", "hull_secondary", "metal_dark", "metal_dark"], n=28, kind="curve")
    for k, r in enumerate((-1.0, -0.5, 0.0, 0.5, 1.0)):
        torus(c + Vector((0, r, 0)), (0, 1, 0), 0.665, 0.065, "hull_accent" if k % 2 else "metal_bare", n=28, m=8)
    for side in (-1, 1):
        cyl(c + Vector((0, side * 1.46, 0)), c + Vector((0, side * 1.475, 0)), 0.22, "screen", n=16, kind="raw")
        torus(c + Vector((0, side * 1.47, 0)), (0, 1, 0), 0.24, 0.03, "metal_bare", n=16, m=6)
    box((0.42, -0.62, 1.74), (1.02, 0.62, 1.98), "interior_dark", kind="hard")
    for r in (-0.4, 0.4):
        pipe([V(0.72, r, 1.98), V(0.72, r, E_H)], 0.06, "metal_bare", n=8)
    # Control panel on the front of the drum's cradle.
    box((1.32, -0.42, 0.34), (1.38, 0.42, 0.74), "metal_dark", kind="trim")
    box((1.38, -0.38, 0.50), (1.384, 0.05, 0.70), "screen", kind="raw")
    switch_bank((1.38, 0.10, 0.50), (1.38, 0.38, 0.70), 4, 3, rng, up=0)
    led_row((1.38, -0.34, 0.42), (0, 0.08, 0), 8, rng, depth_axis=0)
    note_light("jump_glow", c)
    prop((0.0, -1.48, 0.0), (1.38, 1.48, 2.0))


def cooler(rng):
    """A radiator cabinet: two fans over a finned core, fat coolant pipes out of the top. Local
    origin on the floor at the wall; local F points into the room."""
    box((0.0, -1.2, 0.0), (0.85, 1.2, 2.10), "interior_panel", kind="hard")
    box((0.85, -1.2, 0.0), (0.875, 1.2, 0.10), "metal_dark", kind="raw")
    grille((0.85, -1.05, 0.18), (0.868, 1.05, 0.86), 1, pitch=0.07)
    for r in (-0.58, 0.58):
        c = Vector((0.85, r, 1.48))
        revolve(c, (1, 0, 0), [(0.0, 0.50), (0.07, 0.50), (0.07, 0.42), (0.0, 0.42)], "metal_dark", n=28, loop=True)
        cyl(c + Vector((-0.02, 0, 0)), c + Vector((0.005, 0, 0)), 0.42, "armor_dark", n=28, kind="raw")
        cyl(c, c + Vector((0.07, 0, 0)), 0.10, "metal_bare", n=14)
        for i in range(7):
            a = 2 * math.pi * i / 7
            radial = Vector((0, math.cos(a), math.sin(a)))
            tangent = Vector((0, -math.sin(a), math.cos(a)))
            bar(c + Vector((0.035, 0, 0)) + radial * 0.10, c + Vector((0.035, 0, 0)) + radial * 0.40, 0.012, 0.13, "metal_dark", up=tangent + Vector((0.6, 0, 0)), kind="raw")
        for a in (0.0, math.pi / 2):
            radial = Vector((0, math.cos(a), math.sin(a)))
            bar(c + Vector((0.075, 0, 0)) - radial * 0.46, c + Vector((0.075, 0, 0)) + radial * 0.46, 0.02, 0.03, "metal_dark", up=(1, 0, 0), kind="raw")
    box((0.85, -0.22, 1.20), (0.89, 0.22, 1.80), "metal_dark", kind="trim")
    box((0.89, -0.18, 1.48), (0.894, 0.18, 1.74), "screen", kind="raw")
    led_row((0.89, -0.15, 1.38), (0, 0.075, 0), 5, rng, depth_axis=0)
    box((0.89, -0.16, 1.24), (0.894, 0.16, 1.30), "hazard", kind="raw")
    for r, slot in ((-0.85, "metal_bare"), (0.85, "metal_bare")):
        pipe([V(0.42, r, 2.10), V(0.42, r, E_H)], 0.10, slot, n=10)
        torus((0.42, r, 2.22), (0, 0, 1), 0.105, 0.03, "hull_accent", n=14, m=6)
    box((0.10, -0.5, 2.10), (0.75, 0.5, 2.22), "metal_dark", kind="trim")
    prop((0.0, -1.2, 0.0), (0.88, 1.2, 2.10))


def life_support(rng):
    """Gas bottles in a rack beside an air scrubber with its duct. Local origin on the floor at
    the wall; local F points into the room."""
    box((0.0, -1.2, 0.0), (0.80, 1.2, 0.12), "metal_dark", kind="hard")
    for k, r in enumerate((-1.0, -0.6, -0.2)):
        slot = "hull_accent" if k == 2 else "hull_primary"
        cyl((0.34, r, 0.12), (0.34, r, 1.50), 0.185, slot, n=18)
        ball((0.34, r, 1.50), 0.185, slot, n=18, squash=0.7)
        cyl((0.34, r, 1.60), (0.34, r, 1.72), 0.045, "metal_bare", n=10)
        torus((0.34, r, 1.05), (0, 0, 1), 0.19, 0.018, "light_green" if k < 2 else "hazard", n=18, m=4, kind="raw")
        box((0.30, r - 0.03, 1.70), (0.38, r + 0.03, 1.78), "metal_dark", kind="fine")
    pipe([V(0.34, -1.0, 1.76), V(0.34, -0.2, 1.76), V(0.34, 0.05, 1.76), V(0.34, 0.12, 1.50)], 0.03, "metal_bare", n=8)
    for u in (0.55, 1.25):
        box((0.10, -1.22, u), (0.56, 0.02, u + 0.06), "metal_dark", kind="trim")
    box((0.0, -1.2, 0.12), (0.10, 0.02, 1.9), "interior_dark", kind="trim")
    # The scrubber.
    box((0.0, 0.08, 0.12), (0.76, 1.2, 1.62), "interior_panel", kind="hard")
    c = Vector((0.76, 0.64, 1.18))
    revolve(c, (1, 0, 0), [(0.0, 0.36), (0.05, 0.36), (0.05, 0.29), (0.0, 0.29)], "metal_dark", n=24, loop=True)
    cyl(c + Vector((-0.02, 0, 0)), c + Vector((0.004, 0, 0)), 0.29, "armor_dark", n=24, kind="raw")
    for k in range(5):
        box((0.76, 0.64 - 0.27, 0.98 + k * 0.10), (0.775, 0.64 + 0.27, 1.02 + k * 0.10), "metal_dark", kind="raw")
    for k in range(3):
        box((0.76, 0.16, 0.20 + k * 0.20), (0.79, 1.12, 0.37 + k * 0.20), "interior_dark", kind="trim")
        box((0.79, 0.50, 0.26 + k * 0.20), (0.81, 0.78, 0.30 + k * 0.20), "metal_bare", kind="fine")
    box((0.76, 0.14, 1.36), (0.79, 0.34, 1.56), "metal_dark", kind="trim")
    box((0.79, 0.16, 1.44), (0.794, 0.32, 1.54), "screen", kind="raw")
    led_row((0.79, 0.19, 1.40), (0, 0.05, 0), 3, rng, depth_axis=0)
    box((0.14, 0.30, 1.62), (0.62, 0.98, E_H), "interior_dark", kind="trim")
    for u in (1.9, 2.3):
        box((0.12, 0.28, u), (0.64, 1.0, u + 0.05), "metal_dark", kind="raw")
    prop((0.0, -1.2, 0.0), (0.80, 1.2, 1.8))


def fuel_manifold(rng):
    """Where the tanks feed the engines: two tank heads through the wall, header pipes with a
    valve for each engine, gauges and a pump over a drip tray. Local origin on the floor at the
    wall; local F points into the room."""
    box((0.0, -1.3, 0.0), (0.66, 1.3, 0.09), "metal_dark", kind="hard")
    box((0.64, -1.3, 0.0), (0.67, 1.3, 0.09), "hazard", kind="raw")
    for r in (-0.72, 0.72):
        ball((0.02, r, 1.52), 0.52, "hull_secondary", n=24, squash=0.55, axis=(1, 0, 0))
        torus((0.06, r, 1.52), (1, 0, 0), 0.50, 0.03, "hazard", n=24, m=6)
        cyl((0.28, r, 1.52), (0.36, r, 1.52), 0.07, "metal_bare", n=10)
        pipe([V(0.34, r, 1.52), V(0.34, r, 1.02)], 0.05, "metal_bare", n=8)
    pipe([V(0.34, -1.24, 1.00), V(0.34, 1.24, 1.00)], 0.075, "hazard", n=10)
    pipe([V(0.46, -1.24, 0.74), V(0.46, 1.24, 0.74)], 0.06, "metal_bare", n=10)
    for r in (-0.98, -0.36, 0.36, 0.98):
        box((0.26, r - 0.09, 0.90), (0.44, r + 0.09, 1.10), "metal_dark", kind="trim")
        cyl((0.44, r, 1.00), (0.54, r, 1.00), 0.022, "metal_bare", n=8)
        torus((0.54, r, 1.00), (1, 0, 0), 0.105, 0.016, "hull_accent", n=16, m=6)
        for a in (0.0, math.pi / 3, 2 * math.pi / 3):
            radial = Vector((0, math.cos(a), math.sin(a)))
            bar(Vector((0.54, r, 1.00)) - radial * 0.10, Vector((0.54, r, 1.00)) + radial * 0.10, 0.012, 0.012, "hull_accent", kind="raw", up=(1, 0, 0))
        pipe([V(0.40, r, 0.90), V(0.40, r, 0.74)], 0.03, "metal_bare", n=6, kind="raw")
    box((0.0, -0.20, 1.18), (0.12, 0.20, 1.92), "metal_dark", kind="trim")
    for k in range(3):
        cyl((0.12, 0.0, 1.32 + k * 0.22), (0.135, 0.0, 1.32 + k * 0.22), 0.075, "screen", n=14, kind="raw")
        torus((0.13, 0.0, 1.32 + k * 0.22), (1, 0, 0), 0.08, 0.012, "metal_bare", n=14, m=4, kind="raw")
    box((0.10, -0.42, 0.09), (0.56, 0.42, 0.50), "interior_dark", kind="hard")
    cyl((0.33, -0.60, 0.30), (0.33, -0.42, 0.30), 0.14, "metal_bare", n=14)
    box((0.56, -0.30, 0.20), (0.565, 0.10, 0.28), "hazard", kind="raw")
    led_row((0.56, 0.18, 0.40), (0, 0.06, 0), 3, rng, depth_axis=0)
    prop((0.0, -1.3, 0.0), (0.66, 1.3, 2.05))


def workbench(rng):
    """A bench with a vice and a tool board over it. Local origin on the floor at the wall."""
    box((0.0, -0.9, 0.86), (0.62, 0.9, 0.92), "metal_bare", kind="hard")
    for r in (-0.84, 0.84):
        box((0.04, r - 0.04, 0.0), (0.58, r + 0.04, 0.86), "metal_dark", kind="trim")
    box((0.06, -0.80, 0.14), (0.56, 0.80, 0.20), "metal_dark", kind="trim")
    for k in range(3):
        box((0.56, -0.78 + k * 0.53, 0.46), (0.60, -0.30 + k * 0.53, 0.82), "interior_dark", kind="trim")
        box((0.60, -0.62 + k * 0.53, 0.66), (0.62, -0.46 + k * 0.53, 0.69), "metal_bare", kind="fine")
    box((0.0, -0.9, 1.10), (0.04, 0.9, 1.85), "interior_dark", kind="trim")
    for k in range(7):
        r = -0.74 + k * 0.24
        box((0.04, r - 0.025, 1.22 + (k % 3) * 0.08), (0.06, r + 0.025, 1.72 - (k % 2) * 0.12), "metal_bare" if k % 2 else "hull_accent", kind="raw")
    box((0.30, 0.50, 0.92), (0.50, 0.72, 1.04), "metal_dark", kind="trim")
    cyl((0.40, 0.42, 0.99), (0.40, 0.80, 0.99), 0.018, "metal_bare", n=8)
    crate((0.12, -0.70, 0.92), (0.46, -0.25, 1.14), slot="hull_accent")
    prop((0.0, -0.9, 0.0), (0.62, 0.9, 0.95))


def switchboard(rng):
    """The engine room's own console: a standing desk of breakers and readouts. Local origin on the floor at the wall."""
    box((0.0, -0.9, 0.0), (0.30, 0.9, 2.0), "interior_dark", kind="hard")
    hexa([V(0.30, -0.9, 0.0), V(0.30, 0.9, 0.0), V(0.30, 0.9, 1.12), V(0.30, -0.9, 1.12),
          V(0.70, -0.9, 0.0), V(0.70, 0.9, 0.0), V(0.70, 0.9, 0.92), V(0.70, -0.9, 0.92)], "interior_dark", kind="hard")
    with placed((0.50, 0.0, 1.03), forward=(0.0, 1.0, 0.0), up=(0.45, 0.0, 0.9)):
        box((-0.84, -0.20, -0.01), (0.84, 0.20, 0.010), "metal_dark", kind="trim")
        switch_bank((-0.80, -0.16, 0.0), (-0.10, 0.16, 0.010), 5, 10, rng)
        box((0.0, -0.14, 0.010), (0.44, 0.16, 0.014), "screen", kind="raw")
        switch_bank((0.50, -0.16, 0.0), (0.80, 0.16, 0.010), 5, 4, rng)
    for k in range(3):
        box((0.30, -0.82 + k * 0.57, 1.28), (0.325, -0.34 + k * 0.57, 1.86), "metal_dark", kind="trim")
        box((0.325, -0.78 + k * 0.57, 1.50), (0.329, -0.38 + k * 0.57, 1.82), "screen", kind="raw")
        led_row((0.325, -0.76 + k * 0.57, 1.38), (0, 0.06, 0), 7, rng, depth_axis=0)
    prop((0.0, -0.9, 0.0), (0.70, 0.9, 2.0))


def rack_bank(count, rng, computer):
    """A bank of equipment racks. Local origin on the floor at the wall; local F runs along the
    wall, local R is out into the room."""
    width, depth, height = 1.0, 0.55, 2.05
    for k in range(count):
        x0 = k * width
        box((x0 + 0.008, 0.0, 0.0), (x0 + width - 0.008, depth - 0.03, height), "interior_dark", kind="hard")
        box((x0 + 0.04, depth - 0.03, 0.08), (x0 + width - 0.04, depth - 0.004, height - 0.05), "metal_dark", kind="trim")
        u = 0.14
        while u < height - 0.24:
            h = rng.choice((0.10, 0.14, 0.14, 0.20))
            if computer and k == count // 2 and 0.86 < u < 1.5:
                # A pull-out shelf with a keyboard, and a screen over it.
                box((x0 + 0.07, depth - 0.02, 0.96), (x0 + width - 0.07, depth + 0.30, 1.0), "metal_dark", kind="trim")
                switch_bank((x0 + 0.12, depth + 0.03, 0.99), (x0 + width - 0.12, depth + 0.26, 1.0), 4, 12, rng)
                with placed((x0 + width / 2, depth - 0.01, 1.30), forward=(0, 1, 0)):
                    mfd(0.70, 0.46, buttons=8)
                u = 1.56
                continue
            box((x0 + 0.07, depth - 0.01, u), (x0 + width - 0.07, depth + 0.012, u + h - 0.016), "interior_panel" if rng.random() < 0.55 else "interior_dark", kind="trim")
            for x in (x0 + 0.10, x0 + width - 0.10):
                box((x - 0.012, depth + 0.012, u + 0.02), (x + 0.012, depth + 0.032, u + h - 0.036), "metal_bare", kind="raw")
            style = rng.random()
            if style < 0.6:
                led_row((x0 + 0.18, depth + 0.012, u + h / 2 - 0.008), (0.045, 0, 0), rng.randint(4, 13), rng, size=0.016)
            elif style < 0.8:
                box((x0 + 0.18, depth + 0.012, u + 0.025), (x0 + 0.52, depth + 0.015, u + h - 0.04), "screen", kind="raw")
                led_row((x0 + 0.60, depth + 0.012, u + h / 2 - 0.008), (0.045, 0, 0), 4, rng, size=0.016)
            else:
                grille((x0 + 0.18, depth + 0.012, u + 0.02), (x0 + width - 0.18, depth + 0.02, u + h - 0.036), 0, pitch=0.035)
            u += h
        box((x0 + 0.28, 0.08, height), (x0 + 0.72, 0.40, height + 0.30), "metal_dark", kind="trim")
    for u in (0.03, height - 0.02):
        box((0.0, depth - 0.03, u - 0.03), (count * width, depth + 0.005, u + 0.02), "hull_accent" if u > 1 else "metal_dark", kind="raw")
    prop((0.0, 0.0, 0.0), (count * width, depth, height))


def bunk_bay(length, rng, number):
    """Two berths, one over the other, between partitions. Local origin on the floor at the wall;
    local F runs along the wall, local R is out into the room."""
    depth = 0.95
    for f in (0.0, length):
        box((f - 0.03, 0.0, 0.0), (f + 0.03, depth, 2.25), "interior_panel", kind="hard")
    box((0.0, 0.0, 2.19), (length, depth, 2.25), "interior_panel", kind="trim")
    for level, u in enumerate((0.32, 1.30)):
        box((0.03, 0.0, u), (length - 0.03, depth, u + 0.09), "metal_dark", kind="trim")
        box((0.03, depth - 0.03, u + 0.09), (length - 0.03, depth, u + 0.21), "metal_dark", kind="trim")
        box((0.08, 0.05, u + 0.09), (length - 0.08, depth - 0.06, u + 0.22), "seat_fabric", kind="soft")
        box((0.13, 0.14, u + 0.22), (0.52, depth - 0.18, u + 0.31), "interior_panel", kind="soft")
        box((length * 0.52, 0.06, u + 0.215), (length - 0.10, depth - 0.07, u + 0.265), "hull_secondary", kind="soft")
        box((length * 0.52, 0.06, u + 0.265), (length * 0.52 + 0.22, depth - 0.07, u + 0.285), "hull_accent", kind="soft")
        # Reading light, a shelf and a small screen at the head; a curtain on its rail.
        box((0.06, 0.012, u + 0.66), (0.44, 0.13, u + 0.70), "metal_dark", kind="trim")
        lamp("bunk", "light_white", (0.10, 0.03, u + 0.652), (0.40, 0.11, u + 0.66))
        box((length - 0.62, 0.012, u + 0.42), (length - 0.20, 0.035, u + 0.72), "metal_dark", kind="trim")
        box((length - 0.59, 0.035, u + 0.50), (length - 0.23, 0.038, u + 0.70), "screen", kind="raw")
        pipe([V(0.04, depth - 0.015, u + 0.86), V(length - 0.04, depth - 0.015, u + 0.86)], 0.012, "metal_bare", n=6, kind="raw")
        folds = 5
        for k in range(folds):
            x = 0.05 + k * 0.075
            box((x, depth - 0.035 - (k % 2) * 0.02, u + 0.20), (x + 0.07, depth + 0.005 - (k % 2) * 0.02, u + 0.86), "hull_secondary", kind="soft")
        BUNKS.append({"name": f"bunk_{number}_{'upper' if level else 'lower'}", "point": point_dict(world((length / 2, depth + 0.35, 0.0))),
                      "bed": rounded(world((length / 2, depth / 2, u + 0.22))), "faces": rounded(world_dir((0, -1, 0)))})
    for k in range(2):
        x0 = 0.06 + k * (length / 2 - 0.03)
        box((x0, depth - 0.02, 0.04), (x0 + length / 2 - 0.09, depth + 0.004, 0.29), "interior_panel", kind="trim")
        box((x0 + length / 4 - 0.14, depth + 0.004, 0.19), (x0 + length / 4 + 0.05, depth + 0.024, 0.22), "metal_bare", kind="fine")
    # A ladder up to the top berth, on the far partition.
    for x in (length - 0.40, length - 0.09):
        pipe([V(x, depth + 0.035, 0.05), V(x, depth + 0.035, 1.72)], 0.016, "metal_bare", n=6, kind="raw")
    for k in range(5):
        pipe([V(length - 0.40, depth + 0.035, 0.30 + k * 0.30), V(length - 0.09, depth + 0.035, 0.30 + k * 0.30)], 0.013, "metal_bare", n=6, kind="raw")
    prop((-0.03, 0.0, 0.0), (length + 0.03, depth + 0.04, 2.25))


def weapons_capacitor(rng):
    """A bank of capacitors under a breaker box. Local origin on the floor at the wall; local F
    points into the room."""
    box((0.0, -1.4, 0.0), (0.74, 1.4, 0.14), "metal_dark", kind="hard")
    box((0.72, -1.4, 0.0), (0.75, 1.4, 0.14), "hazard", kind="raw")
    box((0.0, -1.4, 0.14), (0.08, 1.4, 1.62), "interior_dark", kind="trim")
    for k in range(6):
        r = -1.14 + k * 0.456
        cyl((0.38, r, 0.14), (0.38, r, 1.30), 0.195, "hull_secondary", n=18)
        ball((0.38, r, 1.30), 0.195, "hull_secondary", n=18, squash=0.5)
        for u in (0.45, 0.95):
            torus((0.38, r, u), (0, 0, 1), 0.20, 0.022, "hull_accent", n=18, m=4, kind="raw")
        cyl((0.38, r, 1.38), (0.38, r, 1.52), 0.04, "metal_bare", n=8)
        box((0.56, r - 0.06, 0.62), (0.585, r + 0.06, 0.74), "light_green" if rng.random() < 0.8 else "light_red", kind="raw")
    box((0.30, -1.30, 1.50), (0.46, 1.30, 1.56), "hull_accent", kind="trim")
    box((0.05, -1.4, 1.62), (0.70, 1.4, 1.90), "hull_secondary", kind="hard")
    for k in range(7):
        box((0.70, -1.3 + k * 0.4, 1.64), (0.704, -1.1 + k * 0.4, 1.70), "hazard", kind="raw")
    box((0.70, -0.30, 1.72), (0.76, 0.30, 1.87), "metal_dark", kind="trim")
    box((0.76, -0.26, 1.75), (0.764, 0.02, 1.85), "screen", kind="raw")
    cyl((0.76, 0.16, 1.80), (0.86, 0.16, 1.80), 0.02, "metal_bare", n=8)
    cyl((0.86, 0.12, 1.80), (0.86, 0.20, 1.80), 0.03, "light_red", n=10)
    prop((0.0, -1.4, 0.0), (0.75, 1.4, 1.90))


def strapped(lo, hi, slot="hull_secondary", straps=1):
    crate(lo, hi, slot)
    prop(lo, hi)
    for k in range(straps):
        f = lerp(lo[0], hi[0], (k + 1) / (straps + 1))
        box((f - 0.035, lo[1] - 0.012, lo[2]), (f + 0.035, hi[1] + 0.012, hi[2] + 0.012), "rubber", kind="raw")
