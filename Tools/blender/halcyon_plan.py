r"""The deck plan of the Halcyon: every measurement more than one builder needs.

Ship space, metres: F forward, R right, U up. The origin is on the centreline on the MAIN DECK
(the upper of the two decks) amidships; the main deck's floor is U = 0 from the bridge to the
engine room. The lower deck (gunnery and cargo bay) is U = DECK_LOWER. Landed, the feet stand on
U = -GEAR and the cargo ramp reaches the ground behind the ship, under the engine house.

    side view (F to the right)                                   plan of the main deck

                    spine, dorsal turret                           engine house
        ___________[==]________________                         ______________
       |  ENGINE  |  MIDSHIPS  | CREW  |__ neck __  bridge     | ENGINEERING |____________________ ____
    ===|  ROOM    |  HALL      | MESS  |_AVIONICS_|[____]==>   |             | HALL | CREW |AVION.|BRDG>
       '--.-------+------------+-------'          '--'chin     |_____________|______|______|______|____
           \  CARGO BAY        |GUNNERY|  breast                 4 engines     stairs down (port)
            \_ramp_____________|_______/
             \         sponsons, gear
"""

NAME = "ship_halcyon"
GEAR = 5.2                      # the main deck's floor above the ground when landed
DECK_LOWER = -3.1               # the lower deck's floor
LOWER_CEIL = -0.45              # and its ceiling
SLAB = 0.15                     # thickness of the walls, floors and ceilings that line a room

SEAT_F = 18.2                   # the pilot sits on the centreline, this far forward
SEAT_RISE = 0.09                # on a low plinth
EYE = (SEAT_F - 0.10, 0.0, 1.37)

# The rooms: the clear space inside each lining, (f0, f1), (r0, r1), (u0, u1).
ROOMS = {
    "bridge": ((13.0, 20.2), (-2.85, 2.85), (0.0, 2.6)),            # not a box: it is the inside of the head
    "avionics": ((8.6, 12.7), (-1.5, 1.5), (0.0, 2.3)),             # the passage through the neck
    "quarters": ((1.3, 8.3), (-2.9, 2.9), (0.0, 2.45)),
    "hall": ((-8.9, 1.0), (-3.0, 3.0), (0.0, 2.45)),
    "engineering": ((-16.2, -9.2), (-6.6, 6.6), (0.0, 2.6)),
    "gunnery": ((-1.2, 4.5), (-2.7, 2.7), (DECK_LOWER, LOWER_CEIL)),
    "cargo": ((-17.6, -1.5), (-2.7, 2.7), (DECK_LOWER, LOWER_CEIL)),
}
ROOM_ORDER = ["bridge", "avionics", "quarters", "hall", "engineering", "gunnery", "cargo"]

# Doors: every one is in a bulkhead square to F and is walked through fore and aft. `f` is the
# middle of the bulkhead, `r` the middle of the doorway, `u` its floor.
DOOR_W, DOOR_H = 1.20, 2.14
DOORS = {
    "bridge": dict(f=12.85, r=0.0, u=0.0, rooms=("avionics", "bridge"), sign="BRIDGE"),
    "avionics": dict(f=8.45, r=0.0, u=0.0, rooms=("quarters", "avionics"), sign="AVIONICS"),
    "quarters": dict(f=1.15, r=0.0, u=0.0, rooms=("hall", "quarters"), sign="CREW"),
    "engineering": dict(f=-9.05, r=0.0, u=0.0, rooms=("engineering", "hall"), sign="ENGINEERING"),
    "gunnery": dict(f=-1.35, r=0.0, u=DECK_LOWER, rooms=("cargo", "gunnery"), sign="GUNNERY"),
}

# The cargo ramp: hinged at the back edge of the cargo floor, lowered to the ground. When it is
# closed it lies along the upswept underside of the tail, which is the opening you walk in through.
RAMP_HINGE_F = -11.2
RAMP_RUN = 7.5
RAMP_HALF = 2.45
RAMP_WELL_END = -17.6           # the opening in the underside runs from the hinge back to here
TAIL_END = -18.5                # the back face of the engine house
TAIL_UNDER = -0.70              # underside of the engine house on the centreline

# The stairs from the cargo bay up to the midships hall, against the port wall of the bay.
STAIR_F0, STAIR_F1 = -6.8, -2.5          # foot (lower deck) and head (main deck)
STAIR_R0, STAIR_R1 = -2.62, -1.10
STAIR_HOLE_F0 = -6.25                    # the opening in the main deck's floor: from here to the head

# Turret mounts, engines, gear, guns.
TURRET_DORSAL = dict(name="dorsal", f=-4.5, r=0.0, u=4.42, up=(0.0, 0.0, 1.0))
TURRET_VENTRAL = dict(name="ventral", f=1.4, r=0.0, u=-3.92, up=(0.0, 0.0, -1.0))
ENGINE_R = (-6.3, -2.4, 2.4, 6.3)
ENGINE_U = 1.35
ENGINE_EXIT_F = TAIL_END - 3.65
MAIN_GEAR = ((-11.6, 5.7), (-4.4, 5.7))   # (F, R) of the right-hand main legs; mirrored to port
NOSE_GEAR_F = 6.4
GUN_R, GUN_U, GUN_MUZZLE_F = 3.35, -1.45, 12.4

# Hull key stations (F): see halcyon_hull.HULL_KEYS.
F_STERN, F_HINGE, F_HOUSE, F_SHOULDER_AFT = TAIL_END, RAMP_HINGE_F, -9.4, -3.6
F_BREAST, F_BODY_FWD, F_NECK, F_NECK_FWD, F_HEAD = 5.2, 8.5, 10.3, 12.8, 14.6
F_BOW, F_COWL, F_TIP = 17.6, 20.4, 20.82      # (the head once ran on to a needle at 25.6: see halcyon_hull.WAS_KEYS)


def room_box(name):
    (f0, f1), (r0, r1), (u0, u1) = ROOMS[name]
    return {"f": [f0, f1], "r": [r0, r1], "u": [u0, u1]}
