"""The Halcyon's engine room: the machines a crew walks up to and repairs or swaps, each in its
own place with standing room in front of it, and the conduits that join them.

    aft wall:      engine coupling x4 (one behind each main engine), fuel manifold between the inner pair
    middle:        the reactor (power plant) on its plinth
    port wall:     shield generator          starboard wall:  jump drive
    forward wall:  cooler (port of the door), life support (starboard of it)
"""

from halcyon_kit import *                                        # noqa: F401,F403
from halcyon_plan import *                                       # noqa: F401,F403
from halcyon_props import *                                      # noqa: F401,F403

(E_F0, E_F1), (E_R0, E_R1), (_, E_H) = ROOMS["engineering"]
REACTOR_F = -12.9
COUPLING_R = {"engine_port_outer": -5.55, "engine_port_inner": -2.4, "engine_starboard_inner": 2.4, "engine_starboard_outer": 5.55}
RUN_U = 2.36                 # height of the ceiling conduit runs


def reactor(rng):
    """The power plant: a vessel standing on a plinth, wound with coils, a control pedestal in
    front. Local origin on the floor under its axis; local F is toward the door."""
    prism(ngon(1.30, 0.0, n=8), (0, 0, 0.26), "metal_dark", kind="hard")
    prism(ngon(1.36, 0.0, n=8), (0, 0, 0.012), "hazard", kind="raw")
    revolve((0, 0, 0), (0, 0, 1), [(0.26, 1.00), (0.40, 1.00), (0.48, 0.82), (2.02, 0.82), (2.10, 0.96), (2.24, 0.96), (2.32, 0.62), (E_H + 0.02, 0.62)],
            ["metal_dark", "metal_dark", "hull_secondary", "metal_dark", "metal_bare", "metal_dark", "interior_dark"], n=32, kind="curve")
    for u, slot in ((0.72, "metal_bare"), (1.05, "hull_accent"), (1.38, "metal_bare"), (1.71, "hull_accent")):
        torus((0, 0, u), (0, 0, 1), 0.86, 0.075, slot, n=32, m=8)
    for i in range(8):
        a = 2 * math.pi * (i + 0.5) / 8
        c, s = math.cos(a), math.sin(a)
        with placed((0.822 * c, 0.822 * s, 0.0), forward=(-s, c, 0.0)):
            box((-0.075, -0.012, 0.56), (0.075, 0.012, 1.92), "engine_glow", kind="raw")
        if i % 2 == 0:
            with placed((c, s, 0.0), forward=(c, s, 0.0)):
                hexa([V(-0.10, -0.05, 0.26), V(-0.10, 0.05, 0.26), V(0.26, 0.05, 0.26), V(0.26, -0.05, 0.26),
                      V(-0.14, -0.05, 1.00), V(-0.14, 0.05, 1.00), V(-0.08, 0.05, 1.00), V(-0.08, -0.05, 1.00)], "metal_dark", kind="trim")
    bolt_circle((0, 0, 2.24), (0, 0, 1), 0.90, 16, size=0.022, slot="metal_bare")
    note_light("reactor_glow", (0, 0, 1.25))
    # Control pedestal, toward the door.
    hexa([V(1.42, -0.34, 0.26), V(1.42, 0.34, 0.26), V(1.42, 0.34, 1.12), V(1.42, -0.34, 1.12),
          V(1.78, -0.34, 0.26), V(1.78, 0.34, 0.26), V(1.78, 0.34, 0.92), V(1.78, -0.34, 0.92)], "interior_dark", kind="hard")
    with placed((1.60, 0.0, 1.035), forward=(0.0, 1.0, 0.0), up=(0.48, 0.0, 0.88)):
        box((-0.30, -0.19, -0.01), (0.30, 0.19, 0.012), "metal_dark", kind="trim")
        box((-0.26, -0.03, 0.012), (0.02, 0.16, 0.016), "screen", kind="raw")
        switch_bank((0.06, -0.02, 0.0), (0.27, 0.16, 0.012), 4, 4, rng)
        cyl((-0.18, -0.11, 0.012), (-0.18, -0.11, 0.045), 0.045, "light_red", n=12, kind="raw")
        box((-0.08, -0.15, 0.012), (0.24, -0.08, 0.02), "hazard", kind="raw")
    # A guard rail round the back and sides.
    rail = [V(1.25 * math.cos(a), 1.25 * math.sin(a), 1.0) for a in (math.radians(d) for d in range(50, 311, 20))]
    pipe([Vector((rail[0][0], rail[0][1], 0.26))] + rail + [Vector((rail[-1][0], rail[-1][1], 0.26))], 0.022, "hazard", n=8)
    for p in rail[3::3]:
        pipe([p, Vector((p[0], p[1], 0.26))], 0.016, "metal_dark", n=6, kind="raw")
    cprism(ngon(1.30, 0.0, n=8), (0, 0, E_H), "prop")
    prop((1.3, -0.36, 0.0), (1.8, 0.36, 1.12))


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


def build_engineering():
    rng = random.Random(61)
    with section("reactor"), placed((REACTOR_F, 0.0, 0.0)):
        reactor(rng)
    note_component("power_plant", "power_plant", (REACTOR_F, 0.0, 1.25), (REACTOR_F + 2.25, 0.0, 0.0), (-1, 0, 0), (2.6, 2.6, E_H))
    with section("couplings"):
        for name, r in COUPLING_R.items():
            with placed((E_F0, r, 0.0)):
                engine_coupling(rng)
            side = "port" if r < 0 else "starboard"
            which = "outer" if abs(r) > 4 else "inner"
            note_component(name, "engine", (E_F0 + 0.48, r, 1.25), (E_F0 + 1.62, r, 0.0), (-1, 0, 0), (0.96, 1.72, 2.26), nozzle=f"main_{side}_{which}")
    with section("machines"):
        with placed((E_F0, 0.0, 0.0)):
            fuel_manifold(rng)
        note_component("fuel_tank", "fuel_tank", (E_F0 + 0.33, 0.0, 1.0), (E_F0 + 1.32, 0.0, 0.0), (-1, 0, 0), (0.66, 2.6, 2.05))
        with placed((-12.7, E_R0, 0.0), forward=(0, 1, 0)):
            shield_generator(rng)
        note_component("shield_generator", "shield_generator", (-12.7, E_R0 + 0.6, 1.2), (-12.7, E_R0 + 1.95, 0.0), (0, -1, 0), (2.0, 1.2, 2.2))
        with placed((-12.7, E_R1, 0.0), forward=(0, -1, 0)):
            jump_drive(rng)
        note_component("jump_drive", "jump_drive", (-12.7, E_R1 - 0.72, 1.15), (-12.7, E_R1 - 2.1, 0.0), (0, 1, 0), (2.96, 1.38, 2.0))
        with placed((E_F1, -4.6, 0.0), forward=(-1, 0, 0)):
            cooler(rng)
        note_component("cooler", "cooler", (E_F1 - 0.43, -4.6, 1.05), (E_F1 - 1.62, -4.6, 0.0), (1, 0, 0), (0.88, 2.4, 2.1))
        with placed((E_F1, 4.6, 0.0), forward=(-1, 0, 0)):
            life_support(rng)
        note_component("life_support", "life_support", (E_F1 - 0.4, 4.6, 0.9), (E_F1 - 1.55, 4.6, 0.0), (1, 0, 0), (0.80, 2.4, 1.9))
        with placed((E_F1, -2.05, 0.0), forward=(-1, 0, 0)):
            workbench(rng)
        with placed((E_F1, 2.05, 0.0), forward=(-1, 0, 0)):
            switchboard(rng)
        # Spares in the forward corners, and a parts cage aft of the jump drive.
        crate((E_F1 - 0.75, E_R0 + 0.08, 0.0), (E_F1 - 0.08, E_R0 + 0.70, 0.62))
        crate((E_F1 - 0.70, E_R0 + 0.12, 0.62), (E_F1 - 0.12, E_R0 + 0.60, 1.10), slot="hull_accent")
        prop((E_F1 - 0.75, E_R0 + 0.08, 0.0), (E_F1 - 0.08, E_R0 + 0.70, 1.1))
        crate((E_F1 - 0.80, E_R1 - 0.72, 0.0), (E_F1 - 0.08, E_R1 - 0.08, 0.78), slot="interior_panel")
        prop((E_F1 - 0.80, E_R1 - 0.72, 0.0), (E_F1 - 0.08, E_R1 - 0.08, 0.78))
        for k in range(3):
            cyl((-10.9 - k * 0.42, E_R0 + 0.30, 0.0), (-10.9 - k * 0.42, E_R0 + 0.30, 1.0), 0.17, "hull_accent" if k == 1 else "hull_primary", n=14)
            torus((-10.9 - k * 0.42, E_R0 + 0.30, 0.70), (0, 0, 1), 0.175, 0.015, "metal_dark", n=14, m=4, kind="raw")
        prop((-11.95, E_R0 + 0.1, 0.0), (-10.7, E_R0 + 0.5, 1.0))
    with section("conduits"):
        build_conduits()


def build_conduits():
    """The runs between the machines: power from the reactor (bare metal), fuel from the manifold
    (yellow), each with a junction box somebody can reach."""
    top = (REACTOR_F, 0.0, RUN_U)
    wall_u = 2.30
    # Power to each engine coupling: out of the reactor's crown, aft along the ceiling, down the wall.
    for name, r in COUPLING_R.items():
        side = 1 if r > 0 else -1
        start = (REACTOR_F - 0.45, side * 0.45, RUN_U)
        path = [start, (-14.75, side * 0.45, RUN_U), (-14.75, r - side * 0.45, RUN_U), (E_F0 + 0.30, r - side * 0.45, RUN_U), (E_F0 + 0.30, r - side * 0.45, 2.05)]
        if abs(r) < 4:
            path = [start, (-14.75, r - side * 0.45, RUN_U), (E_F0 + 0.30, r - side * 0.45, RUN_U), (E_F0 + 0.30, r - side * 0.45, 2.05)]
        conduit("power_plant", name, path, (-14.75, r - side * 0.45, RUN_U - 0.12), (-14.75, r - side * 0.45, 0.0), hang=E_H - RUN_U)
    # Power to the shield generator and the jump drive, straight out to each side.
    for name, side, edge in (("shield_generator", -1, E_R0 + 0.5), ("jump_drive", 1, E_R1 - 0.72)):
        path = [(REACTOR_F, side * 0.62, RUN_U), (REACTOR_F + 0.2, side * 3.6, RUN_U), (-12.7, edge, RUN_U), (-12.7, edge, 2.2 if side < 0 else 2.0)]
        conduit("power_plant", name, path, (REACTOR_F + 0.2, side * 3.6, RUN_U - 0.12), (REACTOR_F + 0.2, side * 3.6, 0.0), hang=E_H - RUN_U)
    # The coolant loop to the cooler, and power to life support, forward along the ceiling.
    for name, side, u_end in (("cooler", -1, 2.2), ("life_support", 1, 1.95)):
        path = [(REACTOR_F + 0.45, side * 0.45, RUN_U), (-10.75, side * 2.0, RUN_U), (-10.75, side * 4.6, RUN_U), (E_F1 - 0.45, side * 4.6, RUN_U), (E_F1 - 0.45, side * 4.6, u_end)]
        conduit("power_plant", name, path, (-10.75, side * 3.3, RUN_U - 0.12), (-10.75, side * 3.3, 0.0), slot="hull_secondary" if side < 0 else "metal_bare", radius=0.06 if side < 0 else 0.045, hang=E_H - RUN_U)
    # Fuel from the manifold to each coupling, along the aft wall above head height.
    for name, r in COUPLING_R.items():
        side = 1 if r > 0 else -1
        f = E_F0 + 0.20
        u = wall_u if abs(r) > 4 else wall_u - 0.14
        jr = side * 4.0 if abs(r) > 4 else side * 1.42
        path = [(f, side * 1.22, 1.06), (f, side * 1.22, u), (f, r + side * 0.3, u), (f, r + side * 0.3, 2.08)]
        conduit("fuel_tank", name, path, (f - 0.06, jr, u), (E_F0 + 1.35, jr, 0.0), slot="hazard", radius=0.035, out=(1, 0, 0), clamps=False)
    # Power forward to the avionics racks in the neck: along the ceiling of the hall and the crew deck.
    r = 1.12
    path = [(REACTOR_F + 0.62, 0.3, RUN_U), (-10.2, r, RUN_U), (E_F1 + 0.5, r, 2.33), (1.0, r, 2.33), (8.0, r, 2.33), (8.9, r, 2.19), (9.45, r, 2.19), (9.45, -1.05, 2.19), (10.3, -1.12, 2.10)]
    conduit("power_plant", "avionics", path, (-7.0, r, 2.245), (-7.0, r, 0.0))
    # Power down through the deck to the weapons capacitor in the gunnery, along the cargo bay's ceiling.
    low = LOWER_CEIL - 0.16
    path = [(REACTOR_F + 0.90, 0.90, 0.24), (REACTOR_F + 0.90, 0.90, low), (REACTOR_F + 0.90, 2.30, low), (-1.0, 2.30, low), (0.6, 2.30, low), (0.6, 2.38, LOWER_CEIL - 0.75)]
    conduit("power_plant", "weapons_capacitor", path, (-8.4, 2.30, low - 0.12), (-8.4, 1.0, DECK_LOWER), slot="hull_accent", radius=0.05)
