r"""The deck plan of the Citadel: every measurement more than one builder needs.

Ship space, metres: F forward, R right (starboard), U up. The origin is on the HANGAR DECK
(deck A, U = 0), amidships, on the hull's centreline. She LANDS: on six legs that fold into wells in
the keel's flanks, with the ground at U = -GEAR (8.6 m under the hangar deck, 1.1 m under the keel).

The Citadel is a through-deck carrier. Her hangar is a nave on the centreline, open to space at
the BOW (the launch mouth) and at the STERN (the recovery mouth); amidships it widens into a hall
with four fighter bays each side behind a colonnade. Fighters come in through the stern, park in
the bays, and fly out down the runway through the bow. Ground vehicles come aboard on the
STARBOARD side: a ramp in three leaves folds down from a mouth in the hull side forward of the
bays, and a vehicle hall 12 m wide runs from that mouth straight in to the nave.

    section amidships, looking forward             plan of deck A (F to the right, port up)

                 bridge (deck D 16.8)                 ____________________________________________
                .-====-.                      sponson/  aft |  bay  bay  bay  bay |ready|stair|L|arm.\  cheek
           _____| hall |_____  deckhouse (C 13.2)  ====\ hall|_o____o____o____o___|=hall port=========\____
     _____/______________________\_____ roof 13.2   stern >  runway  >  >  >  >  >  >  >  >  >  >  >   bow
    / cor |  rooms |    | rooms | cor  \  deck B 9.6  mouth  ___________________   ___________________ mouth
   /______|________|____|_______|______ \          ====/ L   | o    o    o    o   |=hall stbd=========/
   |      |                     |      |  9.0          |hall |  bay  bay  bay  bay |stores|shop|sick /  cheek
   | bay  o      nave           o  bay |                ---------------------------|ramp|---------------
   |      |   (runway)          |      |  deck A 0     F -70  -55  -45.8                17 19  31    60 63   82
    \_____|_____________________|_____/
      \________________________/  keel -7.5

Deck A (U 0): hangar nave, the two bay aisles, hallways and rooms forward of the bays; on the
starboard side the vehicle hall (F 19 to 31) in place of the old deck stores, its floor sloping
down to the ramp's sill in the hull side.
Deck M (U 4.8): port side forward only: flight control (windows aft over the bays and inboard
over the runway), a gallery, the stair's half landing.
Deck B (U 9.6): over the hangar: two long corridors, quarters, mess, briefing, CIC, engineering aft.
Deck C (U 13.2): the tower's hall, in the deckhouse on the roof.  Deck D (U 16.8): the bridge.
"""

import math

NAME = "ship_citadel"
GEAR = 8.6                      # she lands: on her gear the ground is this far under the hangar deck (gear_m)
GROUND_U = -GEAR                # the ground, landed
BELLY_U = -8.3                  # gear down, nothing of her but the gear itself reaches below this
SLAB = 0.15                     # thickness of the walls, floors and ceilings that line a room
DECK_A, DECK_M, DECK_B, DECK_C, DECK_D = 0.0, 4.8, 9.6, 13.2, 16.8
ROOM_H = 2.8

# The hull's envelope.
KEEL_U, ROOF_U = -7.5, 13.2
KEEL_HALF, ROOF_HALF = 8.5, 17.3
BELT = (-0.8, 5.0)              # the vertical belt of the side, from - to (U)
WALL_IN = 18.3                  # inner face of the hull's side structure (below the tumblehome)
F_STERN, F_BOW = -70.0, 63.0    # the stern face over the recovery approach; the bow face round the launch mouth
F_CHEEK, F_NOZZLE = 82.5, -82.5 # the tips of the prow cheeks; the exit plane of the sponson engines
BEAM_KEYS = [(-70.0, 19.0), (-58.0, 20.2), (-40.0, 20.6), (-12.0, 19.4), (10.0, 19.4), (40.0, 20.6), (49.0, 20.365), (63.0, 20.0)]
CHINE = (0.7, 9.4)               # the tumblehome is in two facets: the lower runs in this far to this height
ROOF_IN_BY = 2.7                # ...and the upper on in to the roof's edge, this far inside the belt
F_GLACIS, BOW_ROOF_U = 49.0, 10.0   # forward of this the roof slopes down to the bow face


FLANK_IN_BY, FLANK_U = 0.8, -2.2   # the keel's V flank runs from the flat's edge out to here: this far inside the belt, at this height


def half_beam(f):
    """Half the beam of the main hull at F (the belt's outer face)."""
    keys = BEAM_KEYS
    if f <= keys[0][0]:
        return keys[0][1]
    for (f0, w0), (f1, w1) in zip(keys, keys[1:]):
        if f <= f1:
            return w0 + (w1 - w0) * (f - f0) / (f1 - f0)
    return keys[-1][1]


def roof_u(f):
    """The roof's height at F: flat, then a glacis sloping down to the bow face."""
    if f <= F_GLACIS:
        return ROOF_U
    return ROOF_U + (BOW_ROOF_U - ROOF_U) * min(1.0, (f - F_GLACIS) / (F_BOW - F_GLACIS))


def side_half(f, u):
    """Half the beam of the main hull at F and height u (from the belt's foot up: belt, lower and upper tumblehome)."""
    w = half_beam(f)
    if u <= BELT[1]:
        return w
    if u <= CHINE[1]:
        return w - CHINE[0] * (u - BELT[1]) / (CHINE[1] - BELT[1])
    return w - CHINE[0] - (ROOF_IN_BY - CHINE[0]) * (u - CHINE[1]) / (ROOF_U - CHINE[1])


def flank_out(f):
    """R of the outer edge of the keel's V flank at F (where it turns up to the belt's foot)."""
    return half_beam(f) - FLANK_IN_BY


def flank_u(f, r):
    """The height of the keel's V flank at (F, R) (R on either side)."""
    return KEEL_U + (abs(r) - KEEL_HALF) * (FLANK_U - KEEL_U) / (flank_out(f) - KEEL_HALF)


def flank_normal(f, s=1.0):
    """The way the V flank faces at F on side s (+1 starboard): out and down, a unit (f, r, u)."""
    run, rise = flank_out(f) - KEEL_HALF, FLANK_U - KEEL_U
    size = math.hypot(run, rise)
    return (0.0, s * rise / size, -run / size)


def bilge_r(f, u):
    """R of the hull's skin between the V flank's edge and the belt's foot at height u (FLANK_U to BELT[0])."""
    return flank_out(f) + FLANK_IN_BY * (u - FLANK_U) / (BELT[0] - FLANK_U)


def roof_half(f):
    """Half the width of the roof at F."""
    return side_half(f, roof_u(f))


def wall_in(u):
    """The inner face of the hull's side structure at height u."""
    return WALL_IN if u <= 7.9 else WALL_IN - (u - 7.9) * 1.7 / 4.85


# The hangar: a nave on the centreline from mouth to mouth, and a bay aisle each side amidships.
HANGAR_F0, HANGAR_F1, NAVE = -55.0, 60.0, 10.0
HALL_F0, HALL_F1, HALL_R = -45.8, 17.0, 17.4       # the bay aisles: from, to, outer wall
HANGAR_SLAB_U = 9.0             # underside of the roof slab
HANGAR_CLEAR = 8.0              # clear height under the girders, the lights, the lintels and the open doors
COLUMN = 0.8                    # the colonnade's columns (square), their inboard faces on R = +-NAVE
BAY_PITCH = 15.7
BAY_F = (-37.58, -21.88, -6.18, 9.52)          # F of the fighter's origin in each bay
BAY_R = 11.3                    # R of the fighter's origin (starboard bays; port bays are at -BAY_R); noses forward
RUNWAY_HALF = 5.3               # half the width of the runway lane kept clear down the middle
FIGHTER = dict(f=(-6.52, 5.79), r=(-4.70, 4.70), u=(-1.25, 2.64), gear=1.25)   # the Shrike's bounds in its own space
BAY_CLEAR, BAY_OVER = 1.2, 1.5  # room all round a parked fighter, and over it

# The two mouths. Each has a frame 3 m deep with a door in two leaves (the upper slides up into
# the brow, the lower down into the deck) and the atmosphere field's rim outboard of it.
MOUTH = {
    "bow": dict(way=1, f_in=HANGAR_F1, door_f=60.65, field_f=61.9, f_out=63.0),
    "stern": dict(way=-1, f_in=HANGAR_F0, door_f=-55.65, field_f=-56.9, f_out=-58.0),
}
DOOR_LEAF_T = 0.5               # thickness of a hangar door leaf
DOOR_LEAF_H = HANGAR_CLEAR / 2  # each leaf closes half the mouth
APPROACH_HALF, APPROACH_U = 10.5, 8.6      # the roofed approach astern of the stern mouth (F_STERN..-58)
APRON_F = 72.0                  # the launch apron runs out between the cheeks this far

ENG_H = 3.0                     # engineering's clear height

# The vehicle hall and the ramp, on the starboard side forward of the bays. The hall runs square
# to the hangar from the nave's starboard wall out through the hull side; its floor is level with
# the hangar deck by the nave, then slopes down to a level seat just inside the mouth, where the
# folded ramp stands. The ramp is three leaves of one length hinged on the sill: lowered, they lie
# in one straight line from the sill to the ground; raised, they fold in a Z and stand in the mouth
# as its door, the inner leaf outermost (its armoured underside flush in the recess in the hull's
# side), the middle and outer leaves inside it.
RAMP_F, RAMP_W = 25.0, 10.0     # the ramp's and the roadway's centreline, and their clear width
VHALL_F, VHALL_U = (19.0, 31.0), 5.0            # the hall, wall to wall along F; its ceiling
ROAD_F = (RAMP_F - RAMP_W / 2, RAMP_F + RAMP_W / 2)
VHALL_LEVEL_R = 12.7            # the floor is level with the hangar deck out to here
SILL_R, SILL_U = 19.55, -1.5    # the sill: the ramp's hinge line, at the outer edge of the hall's floor
LANDING_R = 18.5                # the level seat inside the sill runs in to here (the folded leaves stand on it)
RAMP_SLOPE = 20.0               # degrees, lowered
RAMP_T = 0.30                   # a leaf's depth, deck to underside
RAMP_KERB_W, RAMP_KERB_H = 0.25, 0.085          # a low kerb along each edge of every leaf, outside the clear width
RAMP_RISE, RAMP_DROP = 0.09, 0.04               # the inner hinge's pin stands this far over the deck, the outer's hangs this far under the leaf
RAMP_DOOR_T, RAMP_DOOR_LIP = 0.12, 0.20         # the inner leaf's armour slab under it, and how far it overlaps the mouth's frame at each side
RAMP_LEN = (SILL_U - GROUND_U) / math.sin(math.radians(RAMP_SLOPE))
RAMP_LEAF = RAMP_LEN / 3
RAMP_RUN = RAMP_LEN * math.cos(math.radians(RAMP_SLOPE))
RAMP_TOE_R = SILL_R + RAMP_RUN  # where the lowered ramp's deck would meet the ground
RAMP_OUT = (0.0, math.cos(math.radians(RAMP_SLOPE)), -math.sin(math.radians(RAMP_SLOPE)))      # down the lowered ramp
RAMP_UP = (0.0, math.sin(math.radians(RAMP_SLOPE)), math.cos(math.radians(RAMP_SLOPE)))         # square to its deck
# The mouth in the hull's side, and the armoured frame built out round it.
MOUTH_F = (ROAD_F[0] - 0.30, ROAD_F[1] + 0.30)  # the clear opening (the leaves, kerbs and all, are 0.05 m inside it each side)
MOUTH_HEAD = 5.65               # its head, inside the frame (the folded leaves swing under it)
SEAT_STEP_R = SILL_R + 0.28     # the frame's seat: the inner leaf's armour slab shuts against this face
RECESS_F = (MOUTH_F[0] - 0.25, MOUTH_F[1] + 0.25)   # the recess the slab stands in, outboard of the seat
RECESS_HEAD = 5.95
FRAME_R, FRAME_U = 20.45, (-2.9, 6.9)           # the frame's outer face, and its foot and top
FRAME_F = (17.9, 32.1)


def hall_floor_u(r):
    """The height of the vehicle hall's floor at R: level by the nave, an even slope, the level seat inside the sill."""
    if r <= VHALL_LEVEL_R:
        return 0.0
    if r >= LANDING_R:
        return SILL_U
    return SILL_U * (r - VHALL_LEVEL_R) / (LANDING_R - VHALL_LEVEL_R)


HALL_SLOPE = math.degrees(math.atan2(-SILL_U, LANDING_R - VHALL_LEVEL_R))


def ramp_point(along, above=0.0, f=RAMP_F):
    """A point of the lowered ramp: `along` its deck from the sill, `above` square to the deck, at F."""
    return (f, SILL_R + RAMP_OUT[1] * along + RAMP_UP[1] * above, SILL_U + RAMP_OUT[2] * along + RAMP_UP[2] * above)


def path_floor_u(r):
    """The height of the way in from the ground: the ground, the lowered ramp's deck, the hall's floor."""
    if r >= RAMP_TOE_R:
        return GROUND_U
    if r > SILL_R:
        return SILL_U + (GROUND_U - SILL_U) * (r - SILL_R) / RAMP_RUN
    return hall_floor_u(r)


# The landing gear: three pairs of legs in wells in the keel's V flanks. Each leg is a trailing
# pair of struts on a trunnion across the forward end of its well; it swings aft and up to lie
# along the well, its four-pad foot rolling over to lie flat against the flank, and two long doors
# close under it. (gear_legs() works every leg's measurements out.)
GEAR_R = 15.3                   # R of each foot's middle (the legs stand as wide as the flanks allow)
GEAR_FEET_F = (("fwd", 44.0), ("mid", 0.0), ("aft", -44.0))
GEAR_SCALE = 1.25               # the leg and the foot are drawn at a handy size and built this much bigger
GEAR_FOOT = dict(half_f=1.9 * GEAR_SCALE, half_r=1.31 * GEAR_SCALE, depth=0.7 * GEAR_SCALE)   # the foot: four pads on a rocker beam; `depth` from the ankle's ball down to the ground
GEAR_ANKLE_U = GROUND_U + GEAR_FOOT["depth"]    # the ankle's ball, landed
GEAR_TRAIL = 22.0               # degrees the leg leans aft of upright, landed
WELL_HALF = 2.0                 # half a well's width across (R)
GEAR_DOOR_OPEN = 100.0          # degrees below level the open inboard door hangs, leaning away from the leg
GEAR_DOOR_OUT = 8.0             # degrees below level the open outboard door stands out from the flank (it swings on past hanging)


def gear_legs():
    """Every leg's measurements: (position name, side name, side sign, dict). The dict is for the
    STARBOARD leg of the pair; the port leg is its mirror image."""
    legs = []
    for name, foot_f in GEAR_FEET_F:
        probe_f = [foot_f + 0.5 * k for k in range(-13, 8)]
        flank = max(flank_u(f, GEAR_R) for f in probe_f)             # the flank at the leg's own R, where it stands highest along the well
        hinge_u = flank + 1.6
        length = (hinge_u - GEAR_ANKLE_U) / math.cos(math.radians(GEAR_TRAIL))
        hinge_f = foot_f + length * math.sin(math.radians(GEAR_TRAIL))
        droop = math.degrees(math.asin(0.15 / length))               # stowed, the leg lies this far below level, its ankle 1.45 m over the flank
        swing = 90.0 - GEAR_TRAIL - droop
        ankle_stowed = (hinge_f - length * math.cos(math.radians(droop)), GEAR_R, hinge_u - 0.15)
        well_f = (round(ankle_stowed[0] - GEAR_FOOT["half_f"] - 0.35, 2), round(hinge_f + 0.9, 2))
        roll = math.degrees(math.atan2(FLANK_U - KEEL_U, flank_out(ankle_stowed[0]) - KEEL_HALF))
        spec = dict(name=name, foot_f=foot_f, hinge=(hinge_f, GEAR_R, hinge_u), ankle=(foot_f, GEAR_R, GEAR_ANKLE_U), length=length, swing=swing, droop=droop,
                    ankle_stowed=ankle_stowed, roll=roll, well_f=well_f, well_r=(GEAR_R - WELL_HALF, GEAR_R + WELL_HALF), well_top=round(hinge_u + 1.15, 3))
        for side, s in (("starboard", 1.0), ("port", -1.0)):
            legs.append((name, side, s, spec))
    return legs


GEAR_FEET = [[foot_f, s * GEAR_R, GROUND_U] for _, foot_f in GEAR_FEET_F for s in (1.0, -1.0)]

A, M, B, C, D = DECK_A, DECK_M, DECK_B, DECK_C, DECK_D
_h = ROOM_H
# The rooms: the clear space inside each lining, (f0, f1), (r0, r1), (u0, u1).
ROOMS = {
    "hangar": ((HANGAR_F0, HANGAR_F1), (-NAVE, NAVE), (0.0, HANGAR_SLAB_U)),
    "bay_port": ((HALL_F0, HALL_F1), (-HALL_R, -NAVE), (0.0, HANGAR_SLAB_U)),
    "bay_stbd": ((HALL_F0, HALL_F1), (NAVE, HALL_R), (0.0, HANGAR_SLAB_U)),
    # Deck A, forward of the bays.
    "hall_port": ((17.3, 57.0), (-12.7, -10.3), (A, A + _h)),
    "ready_room": ((17.3, 29.0), (-18.0, -13.0), (A, A + _h)),
    "stair_a": ((30.0, 42.0), (-18.0, -13.0), (A, A + _h)),
    "armoury": ((48.0, 57.0), (-18.0, -13.0), (A, A + _h)),
    "ramp_hall": (VHALL_F, (NAVE + SLAB, SILL_R), (SILL_U, VHALL_U)),    # the vehicle hall: its floor slopes (see hall_floor_u)
    "hall_stbd": ((VHALL_F[1] + 0.3, 57.0), (10.3, 12.7), (A, A + _h)),
    "workshop": ((VHALL_F[1] + 0.3, 43.0), (13.0, 18.0), (A, A + _h)),
    "sick_bay": ((44.5, 57.0), (13.0, 18.0), (A, A + _h)),
    "hall_aft": ((-54.7, -46.1), (10.3, 12.7), (A, A + _h)),
    # Deck M: port side, forward.
    "flight_control": ((17.3, 29.0), (-18.0, -10.3), (M, M + _h)),
    "gallery": ((29.3, 47.5), (-12.7, -10.3), (M, M + _h)),
    "stair_m": ((30.0, 42.0), (-18.0, -13.0), (M, M + _h)),
    # Deck B: over the hangar.
    "corridor_port": ((-56.0, 47.5), (-12.7, -10.3), (B, B + _h)),
    "corridor_stbd": ((-56.0, 14.0), (10.3, 12.7), (B, B + _h)),
    "stair_b": ((30.0, 42.0), (-16.3, -13.0), (B, B + _h)),
    "quarters_port": ((-46.0, -26.0), (-10.0, -4.0), (B, B + _h)),
    "quarters_stbd": ((-46.0, -26.0), (4.0, 10.0), (B, B + _h)),
    "mess": ((-8.0, 12.0), (-10.0, -4.0), (B, B + _h)),
    "cic": ((-8.0, 12.0), (4.0, 10.0), (B, B + _h)),
    "briefing": ((14.0, 28.0), (-10.0, -4.0), (B, B + _h)),
    "cross_port": ((-22.6, -19.4), (-10.0, -4.6), (B, B + _h)),
    "cross_stbd": ((-18.6, -15.4), (4.6, 10.0), (B, B + _h)),
    "lobby_b": ((-23.5, -11.0), (-4.3, 4.3), (B, B + _h)),
    "engineering": ((-66.0, -50.3), (-10.0, 10.0), (B, B + ENG_H)),
    # The tower.
    "tower_hall": ((-23.5, -11.0), (-4.3, 4.3), (C, C + _h)),
    "tower_landing": ((-23.5, -12.5), (-4.3, 4.3), (D, D + _h)),
    "bridge": ((-12.2, -7.3), (-4.5, 4.5), (D, D + _h)),
}
ROOM_ORDER = list(ROOMS)
LABELS = {"hangar": "FLIGHT DECK", "bay_port": "PORT BAYS", "bay_stbd": "STARBOARD BAYS", "hall_port": "PORT HALL", "ready_room": "READY ROOM",
          "stair_a": "STAIRS", "armoury": "ARMOURY", "ramp_hall": "VEHICLE DECK", "hall_stbd": "STARBOARD HALL", "workshop": "WORKSHOP",
          "sick_bay": "SICK BAY", "hall_aft": "AFT HALL", "flight_control": "FLIGHT CONTROL", "gallery": "GALLERY", "stair_m": "STAIRS",
          "corridor_port": "PORT CORRIDOR", "corridor_stbd": "STARBOARD CORRIDOR", "stair_b": "STAIRS", "quarters_port": "CREW", "quarters_stbd": "PILOTS",
          "mess": "MESS", "cic": "COMBAT INFORMATION", "briefing": "BRIEFING", "cross_port": "TOWER", "cross_stbd": "TOWER", "lobby_b": "TOWER LOBBY",
          "engineering": "ENGINEERING", "tower_hall": "TOWER HALL", "tower_landing": "BRIDGE DECK", "bridge": "BRIDGE"}

# Doors: open doorways through a bulkhead. `at` is the middle of the bulkhead on the floor,
# `through` the way one walks through it (from rooms[0] to rooms[1]).
DOOR_W, DOOR_H = 1.20, 2.14
_P, _S = -10.15, 10.15          # the bulkheads between the nave and the hallways / corridors
_PO, _SO = -12.85, 12.85        # the bulkheads between the hallways and the outboard rooms


def _d(at, through, rooms, width=DOOR_W, **more):
    return dict(at=at, through=through, rooms=rooms, width=width, **more)


DOORS = {
    # Deck A, port.
    "hall_port_aft": _d((17.15, -11.5, A), (1, 0, 0), ("bay_port", "hall_port"), 1.6),
    "ready_room_bay": _d((17.15, -15.5, A), (1, 0, 0), ("bay_port", "ready_room"), 1.6),
    "hall_port_mid": _d((36.0, _P, A), (0, 1, 0), ("hall_port", "hangar"), 1.6),
    "hall_port_fwd": _d((54.0, _P, A), (0, 1, 0), ("hall_port", "hangar"), 1.6),
    "ready_room": _d((24.0, _PO, A), (0, 1, 0), ("ready_room", "hall_port")),
    "stair_a": _d((31.0, _PO, A), (0, 1, 0), ("stair_a", "hall_port"), 1.4),
    "armoury": _d((52.0, _PO, A), (0, 1, 0), ("armoury", "hall_port")),
    # Deck A, starboard.
    # (The vehicle hall crosses the old starboard hallway: the bays reach it by a doorway through the
    # 2 m of structure between them, the hallway forward of it by a door in its forward wall.)
    "ramp_hall_aft": _d(((HALL_F1 + VHALL_F[0]) / 2, 11.5, A), (1, 0, 0), ("bay_stbd", "ramp_hall"), 1.6, depth=(VHALL_F[0] - HALL_F1) / 2),
    "ramp_hall_fwd": _d((VHALL_F[1] + 0.15, 11.5, A), (1, 0, 0), ("ramp_hall", "hall_stbd"), 1.6),
    "hall_stbd_mid": _d((36.0, _S, A), (0, 1, 0), ("hangar", "hall_stbd"), 1.6),
    "hall_stbd_fwd": _d((54.0, _S, A), (0, 1, 0), ("hangar", "hall_stbd"), 1.6),
    "workshop": _d((36.0, _SO, A), (0, 1, 0), ("hall_stbd", "workshop"), 1.4),
    "sick_bay": _d((50.0, _SO, A), (0, 1, 0), ("hall_stbd", "sick_bay"), 1.4),
    "hall_aft": _d((-45.95, 11.5, A), (1, 0, 0), ("hall_aft", "bay_stbd"), 1.4),
    # Deck M.
    "flight_control": _d((29.15, -11.5, M), (1, 0, 0), ("flight_control", "gallery")),
    "stair_m": _d((40.6, _PO, M), (0, 1, 0), ("stair_m", "gallery"), 1.4),
    # Deck B.
    "stair_b": _d((31.0, _PO, B), (0, 1, 0), ("stair_b", "corridor_port"), 1.4),
    "quarters_port": _d((-36.0, _P, B), (0, 1, 0), ("corridor_port", "quarters_port")),
    "mess": _d((2.0, _P, B), (0, 1, 0), ("corridor_port", "mess"), 1.6),
    "briefing": _d((21.0, _P, B), (0, 1, 0), ("corridor_port", "briefing")),
    "cross_port": _d((-21.0, _P, B), (0, 1, 0), ("corridor_port", "cross_port"), 1.6),
    "lobby_port": _d((-21.0, -4.45, B), (0, 1, 0), ("cross_port", "lobby_b"), 1.6),
    "lobby_stbd": _d((-17.0, 4.45, B), (0, 1, 0), ("lobby_b", "cross_stbd"), 1.6),
    "cross_stbd": _d((-17.0, _S, B), (0, 1, 0), ("cross_stbd", "corridor_stbd"), 1.6),
    "quarters_stbd": _d((-36.0, _S, B), (0, 1, 0), ("quarters_stbd", "corridor_stbd")),
    "cic": _d((2.0, _S, B), (0, 1, 0), ("cic", "corridor_stbd"), 1.4),
    "engineering_port": _d((-53.5, _P, B), (0, 1, 0), ("corridor_port", "engineering"), 1.4),
    "engineering_stbd": _d((-53.5, _S, B), (0, 1, 0), ("engineering", "corridor_stbd"), 1.4),
    # The tower.
    "bridge": _d((-12.35, 0.0, D), (1, 0, 0), ("tower_landing", "bridge"), 1.4),
}

# The two great openings of the vehicle hall: no leaf, no frame of the ordinary kind (citadel_landing builds them). They
# are listed with the doors in the report: the mouth is the way in from outside (the game's entry), shut by the folded ramp.
OPENINGS = {
    "ramp_hall_mouth": dict(at=(RAMP_F, SILL_R, SILL_U), through=(0, -1, 0), rooms=("outside", "ramp_hall"), width=RAMP_W, height=round(MOUTH_HEAD - SILL_U, 2),
                            note="the mouth in the starboard side at the head of the ramp, on the sill; the ramp's three leaves, folded, are its door (drive ramp: 0 shut)"),
    "ramp_hall_nave": dict(at=(RAMP_F, NAVE + SLAB / 2, A), through=(0, -1, 0), rooms=("ramp_hall", "hangar"), width=RAMP_W, height=VHALL_U,
                           note="the archway from the vehicle hall into the hangar's nave: the roadway's width, the hall's height, no door"),
}

# Stairs (straight flights: see citadel_rooms.build_stair). S1 and S2 are the main stair, a
# dog-leg in the port side forward: deck A up to the half landing on deck M, and on up to deck B.
# T1 and T2 climb the tower: deck B to the hall on deck C, and on to the bridge deck.
STAIR_GOING = 0.27
S1 = dict(foot_f=32.2, way=1, r0=-14.5, r1=-13.1, u0=A, u1=M, risers=26)
S2 = dict(foot_f=38.95, way=-1, r0=-16.3, r1=-14.9, u0=M, u1=B, risers=26)
T1 = dict(foot_f=-13.0, way=-1, r0=-3.9, r1=-2.5, u0=B, u1=C, risers=20)
T2 = dict(foot_f=-19.2, way=1, r0=-2.3, r1=-0.9, u0=C, u1=D, risers=20)
STAIRS = {"main_lower": S1, "main_upper": S2, "tower_lower": T1, "tower_upper": T2}
for _s in STAIRS.values():
    _s["head_f"] = _s["foot_f"] + _s["way"] * (_s["risers"] - 1) * STAIR_GOING
    _s["rise"] = (_s["u1"] - _s["u0"]) / _s["risers"]

# The lifts. `shaft` is the clear well (f0, f1), (r0, r1); `door` the way a rider walks OUT of
# the car on to a landing; `stops` are (deck name, floor U). The car is 0.12 m inside the shaft all round.
LIFT_WALL = 0.12
LIFT_DOOR_W, LIFT_DOOR_H = 1.3, 2.14
LIFT_CAR_H = 2.45
SHAFT_T = 0.15                  # thickness of a shaft's walls (outside the clear well)
LIFTS = {
    "lift_fwd": dict(shaft=((43.5, 46.5), (-15.9, -13.0)), door=(0, 1, 0), stops=(("A", A), ("M", M), ("B", B)), wall=0.30, top=B + 3.0,
                     rooms=("hall_port", "gallery", "corridor_port"), note="port side forward: hangar-deck hall, flight control's gallery, deck B"),
    "lift_aft": dict(shaft=((-52.0, -49.0), (13.0, 15.9)), door=(0, -1, 0), stops=(("A", A), ("B", B)), wall=0.30, top=B + 3.0,
                     rooms=("hall_aft", "corridor_stbd"), note="starboard side aft: the aft hall off the starboard bays, deck B by engineering"),
    "lift_bridge": dict(shaft=((-23.3, -20.6), (1.3, 4.1)), door=(1, 0, 0), stops=(("B", B), ("C", C), ("D", D)), wall=0.15, top=D + ROOM_H,
                        rooms=("lobby_b", "tower_hall", "tower_landing"), note="the tower: deck B's lobby, the tower hall, the bridge deck"),
}


def lift_frame(name):
    """A lift's own frame: (centre f, centre r), half its length along the door's way, half its
    width across, and the ship-space direction of local +R (across the door)."""
    (f0, f1), (r0, r1) = LIFTS[name]["shaft"]
    df, dr, _ = LIFTS[name]["door"]
    along, across = ((f1 - f0) / 2, (r1 - r0) / 2) if abs(df) > 0.5 else ((r1 - r0) / 2, (f1 - f0) / 2)
    return ((f0 + f1) / 2, (r0 + r1) / 2), along, across, (-dr, df, 0.0)


def lift_door_offset(name):
    """The landing door is off-centre (its one leaf slides into the wall beside it): the middle
    of the doorway, measured along local +R from the shaft's middle."""
    _, _, across, _ = lift_frame(name)
    return -(across - 0.15 - LIFT_DOOR_W / 2)


def lift_door_centre(name):
    """(f, r) of the middle of a lift's doorway, on the shaft's clear face."""
    (cf, cr), along, across, side = lift_frame(name)
    df, dr, _ = LIFTS[name]["door"]
    off = lift_door_offset(name)
    return (cf + df * along + side[0] * off, cr + dr * along + side[1] * off)


def lift_stand(name, u):
    """The floor point outside a lift's door at a stop, where someone stands to call it."""
    f, r = lift_door_centre(name)
    df, dr, _ = LIFTS[name]["door"]
    out = LIFTS[name]["wall"] + 1.0
    return (round(f + df * out, 3), round(r + dr * out, 3), u)


# The superstructure: a long deckhouse on the roof and the bridge tower rising from it.
DECKHOUSE_F, DECKHOUSE_HALF, DECKHOUSE_TOP = (-56.0, 11.0), (4.4, 3.5), 14.9      # a low spine: (aft, fwd); half width at foot and at top
TOWER_F, TOWER_HALF, TOWER_TOP = (-24.3, -7.3), 5.0, 20.25                      # the tower's box; the bridge's nose stands forward of it
CROWN_F, CROWN_TOP = (-22.6, -11.4), 23.1                                    # the sensor house on the tower's roof
NOSE_F, NOSE_HALF = -4.9, 2.4                                                 # the bridge's windscreen: the middle pane's sill
SEAT_F, SEAT_R = -8.0, 0.0      # the helm, on the centreline
SEAT_RISE = 0.09
EYE = (SEAT_F - 0.10, SEAT_R, DECK_D + 1.37)
CAPTAIN_F = -10.6
BRIDGE_WIN_U = (0.92, 2.32)     # sill and head of the bridge windows above deck D
BRIDGE_SIDE = [(-11.2, -9.4), (-9.2, -7.5)]                                    # panes down each side of the bridge: (f0, f1)

# Flight control's windows: aft over the port bays (R spans) and inboard over the runway (F spans).
FC_AFT_WINDOWS = [(-17.4, -15.3), (-15.0, -12.9), (-12.6, -10.6)]
FC_SIDE_WINDOWS = [(17.9 + k * 2.75, 20.2 + k * 2.75) for k in range(4)]
GALLERY_WINDOWS = [(30.0 + k * 2.9, 32.4 + k * 2.9) for k in range(6)]
FC_WINDOW_U = (0.95, 2.30)
HALL_WINDOWS = [(21.0, 23.4), (26.0, 28.4), (30.6, 33.0), (39.0, 41.4), (44.0, 46.4), (48.6, 51.0)]   # deck A hallways, on to the nave (port)
HALL_WINDOWS_STBD = [(32.2, 34.6), (39.0, 41.4), (44.0, 46.4), (48.6, 51.0)]                         # starboard: forward of the vehicle hall
HALL_WINDOW_U = (1.0, 2.15)

# Engines: three stacked nozzles in each sponson (port and starboard) and a dorsal pair.
SPONSON = dict(r=17.2, u=2.6, half_w=4.4, half_h=7.6)       # the sponson's section (a chamfered rectangle) about its own axis
SPONSON_NOZZLE_U = (-2.3, 2.6, 7.5)
SPONSON_NOZZLE = (3.2, 1.75)                                # half width, half height of each nozzle's mouth
DORSAL = dict(r=11.6, u=15.5, half_w=3.1, half_h=2.3, f0=-48.0, f1=-76.0)
DORSAL_NOZZLE = (2.3, 1.5)

# Turret mounts. The flank mounts stand on gun tubs built out from the belt at the waist.
TUB_U = 3.2
VENTRAL_R, TURRET_RISE = 15.0, 0.9      # where the ventral mounts stand on the V flanks; how far a mount stands off its seat


def _flank_mount(name, f, s):
    """A turret mount on the keel's V flank at F, side s: `at` is the ring's foot on the flank, `up` the flank's normal."""
    up = flank_normal(f, s)
    at = (f, s * VENTRAL_R, flank_u(f, VENTRAL_R))
    mount = [round(a + TURRET_RISE * n, 3) for a, n in zip(at, up)]
    return dict(name=name, f=mount[0], r=mount[1], u=mount[2], up=tuple(round(n, 5) for n in up), at=at, base=at[2])


TURRETS = [
    dict(name="dorsal_fwd_port", f=46.0, r=-11.5, u=ROOF_U + 0.9, up=(0.0, 0.0, 1.0), base=ROOF_U),
    dict(name="dorsal_fwd_starboard", f=46.0, r=11.5, u=ROOF_U + 0.9, up=(0.0, 0.0, 1.0), base=ROOF_U),
    dict(name="dorsal_mid_port", f=18.0, r=-12.5, u=ROOF_U + 0.9, up=(0.0, 0.0, 1.0), base=ROOF_U),
    dict(name="dorsal_mid_starboard", f=18.0, r=12.5, u=ROOF_U + 0.9, up=(0.0, 0.0, 1.0), base=ROOF_U),
    dict(name="dorsal_centre_fwd", f=14.0, r=0.0, u=ROOF_U + 0.9, up=(0.0, 0.0, 1.0), base=ROOF_U),
    dict(name="dorsal_deckhouse_aft", f=-40.0, r=0.0, u=DECKHOUSE_TOP + 0.9, up=(0.0, 0.0, 1.0), base=DECKHOUSE_TOP),
    # The two ventral mounts stand on the keel's V flanks (she lands on her keel's gear: nothing may hang under
    # the flat): one forward to port, one aft to starboard, each facing out and down, square to its flank.
    _flank_mount("ventral_fwd", 28.0, -1.0),
    _flank_mount("ventral_aft", -24.0, 1.0),
    dict(name="flank_fwd_port", f=8.0, r=-20.5, u=TUB_U + 0.9, up=(0.0, 0.0, 1.0), base=TUB_U),
    dict(name="flank_fwd_starboard", f=8.0, r=20.5, u=TUB_U + 0.9, up=(0.0, 0.0, 1.0), base=TUB_U),
    dict(name="flank_aft_port", f=-10.0, r=-20.5, u=TUB_U + 0.9, up=(0.0, 0.0, 1.0), base=TUB_U),
    dict(name="flank_aft_starboard", f=-10.0, r=20.5, u=TUB_U + 0.9, up=(0.0, 0.0, 1.0), base=TUB_U),
]
GUN_MUZZLE_F = F_CHEEK + 0.9    # the fixed guns in the tips of the prow cheeks
GUN_R, GUN_U = 14.6, 1.4


def room_box(name):
    (f0, f1), (r0, r1), (u0, u1) = ROOMS[name]
    return {"f": [f0, f1], "r": [r0, r1], "u": [u0, u1]}


def bay_list():
    """Every fighter bay: (name, F, R) of the fighter's origin on the deck. Starboard bays are odd."""
    out = []
    for k, f in enumerate(BAY_F):
        out.append((f"bay_{2 * k + 1}", f, BAY_R))
        out.append((f"bay_{2 * k + 2}", f, -BAY_R))
    return out
