"""The Bastion's engine room, across the stern behind the hangar: the machines a crew walks up
to and repairs or swaps, each in its own place with standing room in front of it, and the
conduits that join them.

    aft wall:      engine coupling x3 (one behind each main engine), the fuel manifold between
                   the port pair, the weapons capacitor between the starboard pair
    middle:        the reactor (power plant): a spherical vessel in a cradle
    port wall:     shield generator          starboard wall:  jump drive
    forward wall:  workbench, cooler, [door to the hangar], switchboard, life support
"""

from carrier_kit import *                                        # noqa: F401,F403
from carrier_plan import *                                       # noqa: F401,F403
from carrier_machines import (engine_coupling, shield_generator, jump_drive, cooler, life_support, fuel_manifold, workbench, switchboard,
                              weapons_capacitor)

(E_F0, E_F1), (E_R0, E_R1), (_, E_H) = ROOMS["engineering"]
REACTOR_F = -22.3
COUPLING_R = {"engine_port": ENGINE_R[0], "engine_centre": ENGINE_R[1], "engine_starboard": ENGINE_R[2]}
RUN_U = 3.12                 # height of the ceiling conduit runs


def reactor(rng):
    """The power plant: a spherical pressure vessel held in an eight-sided cradle, an equatorial
    coil, glowing ports round its waist, a feed trunk up through the ceiling and a control
    pedestal toward the door. Local origin on the floor under its middle; local F is toward the door."""
    c = Vector((0.0, 0.0, 1.62))
    prism(ngon(1.62, 0.0, n=8), (0, 0, 0.22), "metal_dark", kind="hard")
    prism(ngon(1.70, 0.0, n=8), (0, 0, 0.012), "hazard", kind="raw")
    ball(c, 1.22, "hull_secondary", n=32)
    torus(c, (0, 0, 1), 1.27, 0.11, "metal_bare", n=40, m=8)
    for u, radius in ((0.62, 1.07), (-0.62, 1.07)):
        torus(c + Vector((0, 0, u)), (0, 0, 1), radius, 0.07, "hull_accent", n=36, m=8)
    for i in range(8):
        a = 2 * math.pi * (i + 0.5) / 8
        d = Vector((math.cos(a), math.sin(a), 0.0))
        # A leg of the cradle: a buttress from the plinth up to a pad on the vessel's shoulder.
        with placed((0, 0, 0), forward=d):
            hexa([V(1.50, -0.09, 0.22), V(1.50, 0.09, 0.22), V(1.05, 0.09, 0.22), V(1.05, -0.09, 0.22),
                  V(1.34, -0.09, 1.30), V(1.34, 0.09, 1.30), V(1.20, 0.09, 1.30), V(1.20, -0.09, 1.30)], "metal_dark", kind="hard")
            box((1.12, -0.16, 1.26), (1.40, 0.16, 1.44), "metal_dark", kind="hard")
        # A glowing inspection port between each pair of legs.
        a = 2 * math.pi * i / 8
        d = Vector((math.cos(a), math.sin(a), 0.0))
        cyl(c + d * 1.16 + Vector((0, 0, 0.30)), c + d * 1.25 + Vector((0, 0, 0.32)), 0.13, "metal_dark", n=12)
        cyl(c + d * 1.25 + Vector((0, 0, 0.32)), c + d * 1.26 + Vector((0, 0, 0.322)), 0.10, "engine_glow", n=12, kind="raw")
    revolve((0, 0, 0), (0, 0, 1), [(2.72, 0.58), (2.84, 0.58), (2.90, 0.44), (E_H + 0.02, 0.44)], ["metal_dark", "metal_bare", "interior_dark"], n=24, kind="curve")
    bolt_circle((0, 0, 2.84), (0, 0, 1), 0.52, 12, size=0.022, slot="metal_bare")
    note_light("reactor_glow", (0, 0, 1.9), both_sides=False)
    # Control pedestal, toward the door.
    hexa([V(1.80, -0.40, 0.0), V(1.80, 0.40, 0.0), V(1.80, 0.40, 1.12), V(1.80, -0.40, 1.12),
          V(2.18, -0.40, 0.0), V(2.18, 0.40, 0.0), V(2.18, 0.40, 0.92), V(2.18, -0.40, 0.92)], "interior_dark", kind="hard")
    with placed((1.99, 0.0, 1.035), forward=(0.0, 1.0, 0.0), up=(0.48, 0.0, 0.88)):
        box((-0.36, -0.20, -0.01), (0.36, 0.20, 0.012), "metal_dark", kind="trim")
        box((-0.31, -0.03, 0.012), (0.04, 0.17, 0.016), "screen", kind="raw")
        switch_bank((0.08, -0.02, 0.0), (0.33, 0.17, 0.012), 4, 5, rng)
        cyl((-0.22, -0.11, 0.012), (-0.22, -0.11, 0.045), 0.045, "light_red", n=12, kind="raw")
        box((-0.10, -0.16, 0.012), (0.30, -0.08, 0.02), "hazard", kind="raw")
    # A guard rail round the back and sides.
    ring = [V(1.75 * math.cos(a), 1.75 * math.sin(a), 1.0) for a in (math.radians(d) for d in range(40, 321, 20))]
    pipe([Vector((ring[0][0], ring[0][1], 0.0))] + ring + [Vector((ring[-1][0], ring[-1][1], 0.0))], 0.022, "hazard", n=8)
    for p in ring[2::3]:
        pipe([p, Vector((p[0], p[1], 0.0))], 0.016, "metal_dark", n=6, kind="raw")
    cprism(ngon(1.75, 0.0, n=8), (0, 0, E_H), "prop")
    prop((1.7, -0.42, 0.0), (2.2, 0.42, 1.12))


def build_engineering():
    rng = random.Random(61)
    with mirrored(False):
        with section("reactor"), placed((REACTOR_F, 0.0, 0.0)):
            reactor(rng)
        note_component("power_plant", "power_plant", (REACTOR_F, 0.0, 1.62), (REACTOR_F + 2.85, 0.0, 0.0), (-1, 0, 0), (3.4, 3.4, E_H))
        with section("couplings"):
            for name, r in COUPLING_R.items():
                with placed((E_F0, r, 0.0)):
                    engine_coupling(rng)
                note_component(name, "engine", (E_F0 + 0.48, r, 1.25), (E_F0 + 1.62, r, 0.0), (-1, 0, 0), (0.96, 1.72, 2.26), nozzle=name.replace("engine_", "main_"))
        with section("machines"):
            with placed((E_F0, -3.8, 0.0)):
                fuel_manifold(rng)
            note_component("fuel_tank", "fuel_tank", (E_F0 + 0.33, -3.8, 1.0), (E_F0 + 1.32, -3.8, 0.0), (-1, 0, 0), (0.66, 2.6, 2.05))
            with placed((E_F0, 3.8, 0.0)):
                weapons_capacitor(rng)
            note_component("weapons_capacitor", "weapons_capacitor", (E_F0 + 0.37, 3.8, 0.95), (E_F0 + 1.45, 3.8, 0.0), (-1, 0, 0), (0.75, 2.8, 1.9))
            with placed((-22.5, E_R0, 0.0), forward=(0, 1, 0)):
                shield_generator(rng)
            note_component("shield_generator", "shield_generator", (-22.5, E_R0 + 0.6, 1.2), (-22.5, E_R0 + 1.95, 0.0), (0, -1, 0), (2.0, 1.2, 2.2))
            with placed((-22.5, E_R1, 0.0), forward=(0, -1, 0)):
                jump_drive(rng)
            note_component("jump_drive", "jump_drive", (-22.5, E_R1 - 0.72, 1.15), (-22.5, E_R1 - 2.1, 0.0), (0, 1, 0), (2.96, 1.38, 2.0))
            with placed((E_F1, -7.4, 0.0), forward=(-1, 0, 0)):
                cooler(rng)
            note_component("cooler", "cooler", (E_F1 - 0.43, -7.4, 1.05), (E_F1 - 1.62, -7.4, 0.0), (1, 0, 0), (0.88, 2.4, 2.1))
            with placed((E_F1, 7.4, 0.0), forward=(-1, 0, 0)):
                life_support(rng)
            note_component("life_support", "life_support", (E_F1 - 0.4, 7.4, 0.9), (E_F1 - 1.55, 7.4, 0.0), (1, 0, 0), (0.80, 2.4, 1.9))
            with placed((E_F1, -10.3, 0.0), forward=(-1, 0, 0)):
                workbench(rng)
            with placed((E_F1, 2.9, 0.0), forward=(-1, 0, 0)):
                switchboard(rng)
            # Spares and drums in the forward starboard corner.
            crate((E_F1 - 0.80, E_R1 - 0.85, 0.0), (E_F1 - 0.08, E_R1 - 0.08, 0.70))
            crate((E_F1 - 0.72, E_R1 - 0.78, 0.70), (E_F1 - 0.14, E_R1 - 0.16, 1.15), slot="hull_accent")
            prop((E_F1 - 0.80, E_R1 - 0.85, 0.0), (E_F1 - 0.08, E_R1 - 0.08, 1.15))
            for k in range(3):
                cyl((E_F1 - 0.4, 10.0 - k * 0.5, 0.0), (E_F1 - 0.4, 10.0 - k * 0.5, 1.0), 0.20, "hull_accent" if k == 1 else "hull_primary", n=14)
                torus((E_F1 - 0.4, 10.0 - k * 0.5, 0.70), (0, 0, 1), 0.205, 0.015, "metal_dark", n=14, m=4, kind="raw")
            prop((E_F1 - 0.62, 8.8, 0.0), (E_F1 - 0.18, 10.22, 1.0))
        with section("conduits"):
            build_conduits()


def build_conduits():
    """The runs between the machines: power from the reactor (bare metal), fuel from the manifold
    (yellow), each with a junction box somebody can reach from the floor below it."""
    hang = E_H - RUN_U
    # Power to each engine coupling: out of the reactor's trunk, aft along the ceiling, down the wall.
    for name, r in COUPLING_R.items():
        side = 1 if r > 0 else -1 if r < 0 else 0
        off = -0.50                                                      # the run comes down beside the coupling, to port of it
        start = (REACTOR_F - 0.42, side * 0.30, RUN_U)
        mid_f = -24.75
        path = [start, (mid_f, side * 0.30 + (0.0 if side else off), RUN_U), (mid_f, r + off, RUN_U), (E_F0 + 0.30, r + off, RUN_U), (E_F0 + 0.30, r + off, 2.08)]
        if side == 0:
            path = [start, (mid_f, off, RUN_U), (E_F0 + 0.30, off, RUN_U), (E_F0 + 0.30, off, 2.08)]
        conduit("power_plant", name, path, (mid_f, r + off, RUN_U - 0.12), (mid_f, r + off, 0.0), hang=hang)
    # Power to the shield generator and the jump drive, straight out to each side.
    for name, side, edge, end_u in (("shield_generator", -1, E_R0 + 0.5, 2.2), ("jump_drive", 1, E_R1 - 0.72, 2.0)):
        path = [(REACTOR_F, side * 0.44, RUN_U), (REACTOR_F + 0.2, side * 6.0, RUN_U), (-22.5, edge, RUN_U), (-22.5, edge, end_u)]
        conduit("power_plant", name, path, (REACTOR_F + 0.2, side * 6.0, RUN_U - 0.12), (REACTOR_F + 0.2, side * 6.0, 0.0), hang=hang)
    # The coolant loop to the cooler, and power to life support, forward along the ceiling.
    for name, side, end_u in (("cooler", -1, 2.2), ("life_support", 1, 1.95)):
        path = [(REACTOR_F + 0.40, side * 0.30, RUN_U), (-20.1, side * 4.4, RUN_U), (-20.1, side * 7.4, RUN_U), (E_F1 - 0.45, side * 7.4, RUN_U), (E_F1 - 0.45, side * 7.4, end_u)]
        conduit("power_plant", name, path, (-20.1, side * 5.6, RUN_U - 0.12), (-20.1, side * 5.6, 0.0), slot="hull_secondary" if side < 0 else "metal_bare",
                radius=0.06 if side < 0 else 0.045, hang=hang)
    # Power to the weapons capacitor on the aft wall.
    path = [(REACTOR_F - 0.30, 0.42, RUN_U), (-24.2, 3.8, RUN_U), (E_F0 + 0.38, 3.8, RUN_U), (E_F0 + 0.38, 3.8, 1.92)]
    conduit("power_plant", "weapons_capacitor", path, (-24.2, 3.8, RUN_U - 0.12), (-24.2, 3.8, 0.0), slot="hull_accent", radius=0.05, hang=hang)
    # Fuel from the manifold to each coupling, along the aft wall above head height.
    for k, (name, r) in enumerate(COUPLING_R.items()):
        f = E_F0 + 0.20
        u = 2.62 - k * 0.14
        start_r = (-5.02, -2.58, -3.2)[k]                               # each leaves the manifold's header by its own riser
        end_r = r + (0.55 if r < -3.8 else -0.62)
        path = [(f, start_r, 1.06), (f, start_r, u), (f, end_r, u), (f, end_r, 2.10)]
        jr = (start_r + end_r) / 2
        conduit("fuel_tank", name, path, (f - 0.06, jr, u), (E_F0 + 1.35, jr, 0.0), slot="hazard", radius=0.035, out=(1, 0, 0), clamps=False)
    # Power forward and up to the avionics racks in flight control: along engineering's ceiling,
    # up through the deck inside the bulkhead, and across flight control's aft wall to the racks.
    (a0, a1), (b0, b1), (c0, c1) = ROOMS["flight_control"]
    low = RUN_U - 0.17
    path = [(REACTOR_F + 0.30, -0.44, low), (-20.4, -9.3, low), (E_F1 - 0.30, -9.3, low), (E_F1 - 0.30, -9.3, E_H + 0.05)]
    conduit("power_plant", "avionics", path, (-20.4, -9.3, low - 0.12), (-20.4, -9.3, 0.0), hang=E_H - low)
    pipe([V(a0 + 0.12, -9.3, c0 + 2.50), V(a0 + 0.12, -9.3, c0 + 2.12)], 0.045, "metal_bare", n=8)
