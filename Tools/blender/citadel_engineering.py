"""The Citadel's engine room, on deck B over the recovery approach: the machines a crew walks up
to and repairs or swaps, each in its own place with standing room in front of it, and the
conduits that join them.

    aft wall:      four engine couplings (port sponson, dorsal port, dorsal starboard, starboard
                   sponson), the fuel manifold and the weapons capacitor between them
    middle:        the reactor (power plant): a spherical vessel in a cradle
    port wall:     shield generator          starboard wall:  jump drive
    forward wall:  cooler, workbench, switchboard, life support
    doors:         one from each of deck B's corridors, in the side walls forward
"""

from citadel_kit import *                                        # noqa: F401,F403
from citadel_plan import *                                       # noqa: F401,F403
from citadel_machines import (engine_coupling, shield_generator, jump_drive, cooler, life_support, fuel_manifold, workbench, switchboard,
                              weapons_capacitor)

(E_F0, E_F1), (E_R0, E_R1), (E_U, _top) = ROOMS["engineering"]
E_H = _top - E_U
E_L = E_F1 - E_F0
REACTOR_X = 6.6
COUPLINGS = {   # name: (r, the nozzles it feeds)
    "engine_port": (-7.6, ["main_port_lower", "main_port_middle", "main_port_upper"]),
    "engine_dorsal_port": (-2.2, ["dorsal_port"]),
    "engine_dorsal_starboard": (2.2, ["dorsal_starboard"]),
    "engine_starboard": (7.6, ["main_starboard_lower", "main_starboard_middle", "main_starboard_upper"]),
}
RUN_U = E_H - 0.28           # height of the ceiling conduit runs


def P(x, y, z=0.0):
    """A point of the engine room's own frame (x forward from the aft wall, y to starboard, z above the floor) in ship space."""
    return (E_F0 + x, y, E_U + z)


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
    L, W = E_L, E_R1
    with mirrored(False), placed((E_F0, 0.0, E_U)):
        with section("reactor"), placed((REACTOR_X, 0.0, 0.0)):
            reactor(rng)
        note_component("power_plant", "power_plant", P(REACTOR_X, 0.0, 1.62), P(REACTOR_X + 2.85, 0.0), (-1, 0, 0), (3.4, 3.4, E_H))
        with section("couplings"):
            for name, (r, nozzles) in COUPLINGS.items():
                with placed((0.0, r, 0.0)):
                    engine_coupling(rng)
                note_component(name, "engine", P(0.48, r, 1.25), P(1.62, r), (-1, 0, 0), (0.96, 1.72, 2.26), nozzle=nozzles[0], nozzles=nozzles)
        with section("machines"):
            with placed((0.0, -4.9, 0.0)):
                fuel_manifold(rng)
            note_component("fuel_tank", "fuel_tank", P(0.33, -4.9, 1.0), P(1.32, -4.9), (-1, 0, 0), (0.66, 2.6, 2.05))
            with placed((0.0, 4.9, 0.0)):
                weapons_capacitor(rng)
            note_component("weapons_capacitor", "weapons_capacitor", P(0.37, 4.9, 0.95), P(1.45, 4.9), (-1, 0, 0), (0.75, 2.8, 1.9))
            with placed((5.0, -W, 0.0), forward=(0, 1, 0)):
                shield_generator(rng)
            note_component("shield_generator", "shield_generator", P(5.0, -W + 0.6, 1.2), P(5.0, -W + 1.95), (0, -1, 0), (2.0, 1.2, 2.2))
            with placed((5.0, W, 0.0), forward=(0, -1, 0)):
                jump_drive(rng)
            note_component("jump_drive", "jump_drive", P(5.0, W - 0.72, 1.15), P(5.0, W - 2.1), (0, 1, 0), (2.96, 1.38, 2.0))
            with placed((L, -6.0, 0.0), forward=(-1, 0, 0)):
                cooler(rng)
            note_component("cooler", "cooler", P(L - 0.43, -6.0, 1.05), P(L - 1.62, -6.0), (1, 0, 0), (0.88, 2.4, 2.1))
            with placed((L, 6.0, 0.0), forward=(-1, 0, 0)):
                life_support(rng)
            note_component("life_support", "life_support", P(L - 0.4, 6.0, 0.9), P(L - 1.55, 6.0), (1, 0, 0), (0.80, 2.4, 1.9))
            with placed((L, -2.4, 0.0), forward=(-1, 0, 0)):
                workbench(rng)
            with placed((L, 1.6, 0.0), forward=(-1, 0, 0)):
                switchboard(rng)
            crate((L - 0.85, 8.6, 0.0), (L - 0.08, 9.6, 0.75))
            prop((L - 0.85, 8.6, 0.0), (L - 0.08, 9.6, 0.75))
        with section("conduits"):
            build_conduits()
    note_post("engineer", "engineer", P(L - 1.6, 1.6), (1, 0, 0), note="stands at the engine room's switchboard")


def note_post(name, role, stand, faces, note=""):
    entry = {"name": name, "role": role, "stand": point_dict(stand), "faces": rounded(faces)}
    if note:
        entry["note"] = note
    STATIONS.append(entry)


def build_conduits():
    """The runs between the machines (in the engine room's own frame): power from the reactor
    (bare metal), fuel from the manifold (yellow), each with a junction box somebody can reach
    from the floor below it."""
    hang = E_H - RUN_U
    L, W = E_L, E_R1
    X = REACTOR_X
    # Power to each engine coupling: out of the reactor's trunk, aft along the ceiling, down the wall.
    for name, (r, _) in COUPLINGS.items():
        off = 1.05 if r < 0 else -1.05                                   # the run comes down beside the coupling, on its inboard side
        side = 1 if r > 0 else -1
        path = [(X - 0.42, side * 0.30, RUN_U), (2.4, side * 0.30, RUN_U), (2.4, r + off, RUN_U), (0.30, r + off, RUN_U), (0.30, r + off, 2.08)]
        conduit("power_plant", name, path, (2.4, r + off, RUN_U - 0.12), (2.4, r + off, 0.0), hang=hang)
    # Power to the shield generator and the jump drive, straight out to each side.
    for name, side, edge, end_u in (("shield_generator", -1, -W + 0.5, 2.2), ("jump_drive", 1, W - 0.72, 2.0)):
        path = [(X, side * 0.44, RUN_U), (X - 0.4, side * 5.0, RUN_U), (5.0, edge, RUN_U), (5.0, edge, end_u)]
        conduit("power_plant", name, path, (X - 0.4, side * 5.0, RUN_U - 0.12), (X - 0.4, side * 5.0, 0.0), hang=hang)
    # The coolant loop to the cooler, and power to life support, forward along the ceiling.
    for name, side, end_u in (("cooler", -1, 2.2), ("life_support", 1, 1.95)):
        path = [(X + 0.40, side * 0.30, RUN_U), (10.6, side * 4.0, RUN_U), (10.6, side * 6.0, RUN_U), (L - 0.45, side * 6.0, RUN_U), (L - 0.45, side * 6.0, end_u)]
        conduit("power_plant", name, path, (10.6, side * 5.0, RUN_U - 0.12), (10.6, side * 5.0, 0.0), slot="hull_secondary" if side < 0 else "metal_bare",
                radius=0.06 if side < 0 else 0.045, hang=hang)
    # Power to the weapons capacitor on the aft wall.
    path = [(X - 0.30, 0.42, RUN_U), (3.4, 4.9, RUN_U), (0.38, 4.9, RUN_U), (0.38, 4.9, 1.92)]
    conduit("power_plant", "weapons_capacitor", path, (3.4, 4.9, RUN_U - 0.12), (3.4, 4.9, 0.0), slot="hull_accent", radius=0.05, hang=hang)
    # Fuel from the manifold to each coupling, along the aft wall above head height.
    for k, (name, (r, _)) in enumerate(COUPLINGS.items()):
        f = 0.20
        u = 2.62 - k * 0.11
        start_r = (-5.9, -5.3, -4.5, -3.9)[k]                           # each leaves the manifold's header by its own riser
        end_r = r + (0.62 if r < -4.9 else -0.62)
        path = [(f, start_r, 1.06), (f, start_r, u), (f, end_r, u), (f, end_r, 2.10)]
        jr = (start_r + end_r) / 2
        conduit("fuel_tank", name, path, (f - 0.06, jr, u), (1.35, jr, 0.0), slot="hazard", radius=0.035, out=(1, 0, 0), clamps=False)
