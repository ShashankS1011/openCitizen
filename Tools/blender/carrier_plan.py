r"""The deck plan of the Bastion: every measurement more than one builder needs.

Ship space, metres: F forward, R right (starboard), U up. The origin is on the HANGAR DECK
(deck A, U = 0), amidships, on the hull's centreline. Landed, the feet stand on U = -GEAR.

The Bastion is a broadside carrier. Her port side is an armoured spine two decks high; her
starboard side is one long hangar, open to space through a single doorway 36 m wide in the
flank. Three fighters stand abreast in it, noses outboard, and fly straight out to starboard.

    plan (F up the page, port to the left)            section amidships, looking forward

            ______  prow (blunt, raked)                  bridge house
           /      \                                       ____
          /  bow   \                                 ____/    \__________________ roof 7.5
     ____/__________\____  F 18.6                   / B: flight ctl |              \ : shoulder
    | armoury |  bay 3   |                          |    gallery    |   hangar     |  : field
    |---------|          |=                         |---------------|   clear 5.9  |  :
    | lobby   |  bay 2   |= opening                 | A: ready room |              |  :__ apron
    |---------|          |= (starboard)             |____lobby______|______________|_____| U 0
    | carts   |  bay 1   |=                          \________________________________/  keel -1.3
    | ready   |          |                               gear                 gear
    |_________|__________|  F -18.2                 ============ ground U = -3.6 ===========
    |    engineering     |  quarterdeck (the roof slopes down to the transom)
    |__[E]___[E]___[E]___|  F -27, and a boat-tail round the engines to F -27.9
"""

NAME = "ship_bastion"
GEAR = 3.6                      # the hangar deck above the ground when landed
SLAB = 0.15                     # thickness of the walls, floors and ceilings that line a room
DECK_A, DECK_B, DECK_C = 0.0, 3.3, 7.6      # hangar deck; gallery deck; the island's deck (bridge)

# The hull's envelope.
HALF = 12.5                     # half the beam (the deck apron stands 0.9 m further out to starboard)
KEEL_U, ROOF_U = -1.3, 7.5
F_TRANSOM, F_SHOULDER, F_BOW = -27.0, 18.6, 31.0     # stern face; where the bow block starts; the tip of the prow
ENGINE_EXIT_F = -31.0
BILGE = (11.0, -0.2)            # the bilge chamfer runs from (BILGE[0], KEEL_U) out to (HALF, BILGE[1])
# The shoulder is two facets: from the sheer (HALF, SHOULDER[1]) a steep one leans in (LEAN metres per metre up:
# the tumblehome) to the KNUCKLE, and a shallow one runs from there in to the roof's edge (SHOULDER[0], ROOF_U).
SHOULDER = (10.7, 6.0)
LEAN = 0.30
KNUCKLE = (HALF - LEAN * 0.85, 6.85)
# The quarterdeck: aft of F_QUARTER the roof, the shoulders and the sheer come down together, QUARTER_DROP
# lower at the transom; aft of the transom a short boat-tail closes in round the engines to F_TAIL.
F_QUARTER, QUARTER_DROP, F_TAIL = -18.6, 1.2, -27.9
TAIL = dict(half=11.6, keel=-0.6, roof=5.75, sheer=4.45)        # the boat-tail's section at F_TAIL

# The hangar and its doorway to space.
HANGAR_F, HANGAR_R0, HANGAR_R1 = 18.2, -4.5, 10.6    # half length; the spine wall; the inner face of the doorway
HANGAR_SLAB_U = 6.5             # underside of the roof slab
HANGAR_CLEAR = 5.9              # clear height under the roof girders, the lights and the doorway's lintel
CRANE_U = 5.62                  # the lowest thing in the hangar: the underside of the overhead crane
OPEN_R = 11.1                   # the plane of the atmosphere field (middle of the door frame)
FRAME_R1 = 11.6                 # outer face of the door frame
APRON_R = 13.4                  # outer edge of the deck apron
BAY_F = (-12.0, 0.0, 12.0)      # the three parking bays (F of the fighter's origin)
BAY_R = 3.5                     # R of the fighter's origin when parked (nose to starboard)
FIGHTER = dict(f=(-6.52, 5.79), r=(-4.70, 4.70), u=(-1.25, 2.64), gear=1.25)   # the Shrike's bounds in its own space
BAY_CLEAR, BAY_OVER = 1.2, 1.5  # room all round a parked fighter, and over it

ENG_H = 3.4                     # engineering's clear height

# The rooms: the clear space inside each lining, (f0, f1), (r0, r1), (u0, u1).
ROOMS = {
    "hangar": ((-HANGAR_F, HANGAR_F), (HANGAR_R0, HANGAR_R1), (0.0, HANGAR_SLAB_U)),
    "ready_room": ((-17.9, -9.2), (-11.8, -4.8), (0.0, 2.8)),
    "cart_bay": ((-8.9, -1.8), (-11.8, -4.8), (0.0, 2.8)),
    "lobby": ((-1.5, 9.5), (-11.8, -4.8), (0.0, 2.8)),
    "armoury": ((9.8, 17.9), (-11.8, -4.8), (0.0, 2.8)),
    "engineering": ((-26.6, -18.5), (-11.5, 11.5), (0.0, ENG_H)),
    "flight_control": ((-17.9, -1.8), (-11.8, -4.8), (DECK_B, 6.0)),
    "gallery": ((-1.5, 9.5), (-11.8, -4.8), (DECK_B, 6.0)),
    "quarters": ((9.8, 17.9), (-11.8, -4.8), (DECK_B, 6.0)),
    "island_hall": ((0.7, 9.1), (-10.75, -5.7), (DECK_C, 10.2)),
    "bridge": ((9.4, 17.2), (-10.75, -5.7), (DECK_C, 10.2)),
}
ROOM_ORDER = ["hangar", "ready_room", "cart_bay", "lobby", "armoury", "engineering", "flight_control", "gallery", "quarters", "island_hall", "bridge"]
LABELS = {"hangar": "FLIGHT DECK", "ready_room": "READY ROOM", "cart_bay": "DECK STORES", "lobby": "LOBBY", "armoury": "ARMOURY",
          "engineering": "ENGINEERING", "flight_control": "FLIGHT CONTROL", "gallery": "GALLERY", "quarters": "CREW", "island_hall": "ISLAND",
          "bridge": "BRIDGE", "outside": "GANGWAY"}

# Doors: open doorways through a bulkhead. `at` is the middle of the bulkhead on the floor,
# `through` the way one walks through it (from rooms[0] to rooms[1]).
DOOR_W, DOOR_H = 1.20, 2.14
DOORS = {
    "ready_room": dict(at=(-13.5, -4.65, 0.0), through=(0, 1, 0), rooms=("ready_room", "hangar"), width=1.2),
    "cart_bay": dict(at=(-5.35, -4.65, 0.0), through=(0, 1, 0), rooms=("cart_bay", "hangar"), width=5.0, height=2.4),
    "lobby": dict(at=(4.0, -4.65, 0.0), through=(0, 1, 0), rooms=("lobby", "hangar"), width=1.8),
    "armoury": dict(at=(9.65, -6.5, 0.0), through=(1, 0, 0), rooms=("lobby", "armoury"), width=1.2),
    "engineering": dict(at=(-18.35, -2.5, 0.0), through=(1, 0, 0), rooms=("engineering", "hangar"), width=1.4),
    "gangway": dict(at=(0.3, -12.15, 0.0), through=(0, 1, 0), rooms=("outside", "lobby"), width=1.2, depth=0.35),
    "flight_control": dict(at=(-1.65, -6.5, DECK_B), through=(1, 0, 0), rooms=("flight_control", "gallery"), width=1.2),
    "quarters": dict(at=(9.65, -6.5, DECK_B), through=(1, 0, 0), rooms=("gallery", "quarters"), width=1.2),
    "bridge": dict(at=(9.25, -7.0, DECK_C), through=(1, 0, 0), rooms=("island_hall", "bridge"), width=1.2),
}

# The two stairs, one beside the other against the spine's outboard wall (a dog-leg): S1 from the
# lobby up to the gallery (it climbs aft), S2 from the gallery up to the island (it climbs forward).
STAIR_GOING = 0.27
S1 = dict(foot_f=6.3, way=-1, r0=-11.8, r1=-10.4, u0=DECK_A, u1=DECK_B, risers=18)
S2 = dict(foot_f=1.7, way=1, r0=-10.25, r1=-8.85, u0=DECK_B, u1=DECK_C, risers=23)
for _s in (S1, S2):
    _s["head_f"] = _s["foot_f"] + _s["way"] * (_s["risers"] - 1) * STAIR_GOING
    _s["rise"] = (_s["u1"] - _s["u0"]) / _s["risers"]

# The gangway: a door in the port side of the lobby, a platform outside it, and an accommodation
# ladder down the ship's side to the ground (it descends aft).
GANG_F = 0.3                    # middle of the door
GANG_PLAT = ((-0.55, 1.15), (-14.0, -12.5))          # the platform outside the door: (f0, f1), (r0, r1)
GANG_R = (-13.95, -12.7)        # the ladder's width
GANG_RISERS = 19
GANG_FOOT_F = GANG_PLAT[0][0] - (GANG_RISERS - 1) * 0.28

# The bridge house on the roof of the spine (carrier_hull.build_island). Its port flank is the hull's own
# tumblehome carried on up from the knuckle; its starboard flank leans in from the roof (HOUSE_LEAN). Aft of the
# house a spine fairing runs down to the quarterdeck's break; forward of it the windscreen rakes down to a hood
# on the forecastle.
ISLAND_F, ISLAND_R, ISLAND_TOP = (0.2, 17.45), (-KNUCKLE[0], -4.45), 10.62     # the house at full height: F; R at its foot; top of its roof
HOUSE_LEAN = 0.30
HOUSE_U = (8.33, 10.07, 10.45)         # the side windows' band (sill, head) and the eave
SPINE_END = dict(f=F_QUARTER, r=-6.8, top=8.45)                # the aft end of the spine fairing: F, R of its starboard foot, its top
SCREEN = dict(head_f=17.8, sill_f=19.2, sill_u=8.18)           # the windscreen: F of its head (at HOUSE_U[1]) and of its sill, and the sill's height
HOOD_TIP = dict(f=22.6, r=(-9.6, -6.0), u=6.75)                # the hood's blunt forward end, let into the forecastle
SEAT_F, SEAT_R = 15.25, -8.225   # the pilot sits on the bridge's own centreline
SEAT_RISE = 0.09
EYE = (SEAT_F - 0.10, SEAT_R, DECK_C + 1.37)

# The house's windows. The glass is in the outer skin (raked across the front, leaning down the sides); the
# rooms' own walls have plain framed openings behind it.
BRIDGE_WIN_U = (0.92, 2.32)           # sill and head of the bridge windows above the island's deck
BRIDGE_FRONT = [(-10.45, -6.00)]                                                       # the opening across the front, behind the raked windscreen: (r0, r1)
BRIDGE_SIDE = [(10.1, 12.3), (12.5, 14.7), (14.9, 16.9)]                               # panes down each side: (f0, f1)
HALL_SIDE = [(2.4, 4.6), (5.0, 7.2)]                                                   # the island hall's windows (starboard side)

# Engines, turrets, gear, guns.
ENGINE_R, ENGINE_U, ENGINE_RADIUS = (-7.6, 0.0, 7.6), 3.0, 2.15
TURRET_DORSAL = dict(name="dorsal", f=-6.0, r=3.0, u=8.12, up=(0.0, 0.0, 1.0))
TURRET_VENTRAL = dict(name="ventral", f=4.0, r=0.0, u=-1.72, up=(0.0, 0.0, -1.0))
MAIN_GEAR = ((-21.0, 11.3), (9.5, 11.3))               # (F, R) of the starboard main legs; mirrored to port
NOSE_GEAR_F = 25.0
GUN_R, GUN_U, GUN_MUZZLE_F = 2.7, 2.2, 31.6


def room_box(name):
    (f0, f1), (r0, r1), (u0, u1) = ROOMS[name]
    return {"f": [f0, f1], "r": [r0, r1], "u": [u0, u1]}


def bow_section(f):
    """The bow block's outline at F: (half width, keel, roof), from the shoulder to the prow."""
    keys = [(F_SHOULDER, HALF, KEEL_U, ROOF_U), (22.6, 11.2, KEEL_U, 6.95), (27.4, 8.6, -0.80, 5.25), (30.3, 6.3, -0.05, 3.95)]
    for (f0, w0, k0, t0), (f1, w1, k1, t1) in zip(keys, keys[1:]):
        if f <= f1:
            t = min(max((f - f0) / (f1 - f0), 0.0), 1.0)
            return w0 + (w1 - w0) * t, k0 + (k1 - k0) * t, t0 + (t1 - t0) * t
    return keys[-1][1:]
