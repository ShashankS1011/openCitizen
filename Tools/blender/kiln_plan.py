"""The Kiln's plan, as data: where everything stands, in metres (f forward/north, r right/east, u up;
Cinder's levelled ground is the plane u = 0). The builders place everything from these numbers and
the checks and the report read the same ones.

The Kiln is the Miners' Guild's lumenite claim on Cinder, a scorched airless inner world. Ships land
to the south on two pads behind blast walls; a paved walk runs north from each pad's edge (nothing
stands on the pads) under a mirrored covered way to the street, and from the street's middle a
forecourt leads to the airlock of the hall: one pressurised block, half buried, under a big tilted
sun-shade on trussed masts. The works lie north of the hall, seen from its window: the drill derrick
over the shaft head, the conveyor to the ore hopper, the smelter, the lumenite store, the tanks. The
west road joins the street to the works.
"""

NAME = "kiln"
TOP = 0.06                  # every indoor floor and every paved slab (as at Tycho, Meridian and the outpost)
EYE = 1.7
SITE_RADIUS = 110.0         # the game levels a disc this big
GUILD = (1.0, 0.55, 0.12)

# --- the landing field --------------------------------------------------------------------------
PADS = [
    {"name": "pad_1", "label": "01", "centre": (-52.0, -30.0), "size": 44.0, "nose": (-1.0, 0.0, 0.0)},
    {"name": "pad_2", "label": "02", "centre": (-45.0, 34.0), "size": 30.0, "nose": (-1.0, 0.0, 0.0)},
]
SHIP_RAMP_FOOT = 8.3        # the courier's ramp comes down this far behind (north of) the pad's centre
PAD_NORTH = -30.0           # both pads' north edges
PAD_KEEP_CLEAR = 5.0        # nothing taller than 1 m stands nearer than this to a pad's square
BLAST_F = -24.0             # the blast walls' centre line north of the pads (their toes are 5.1 m from the pads)
BLAST_H = 2.4
MID_WALL_R = 5.5            # the blast wall between the pads
WALK_HALF = 2.5             # half the width of the walk from each pad
WAY = (-22.4, -11.4)        # the covered ways' roofs, along f (they start north of the blast walls)
STREET = {"f": (-11.0, -5.0), "r": (-32.5, 36.5)}
FORECOURT = {"f": (-5.0, 0.9), "r": (-5.0, 5.0)}
FIELD_APRON = {"f": (-19.0, -11.0), "r": (7.0, 21.0)}
WEST_ROAD = {"f": (-5.0, 26.0), "r": (-32.5, -27.5)}

# --- the hall block (inside measurements) --------------------------------------------------------
HALL = {"f": (6.0, 18.0), "r": (-8.0, 8.0)}       # the one room: 12 m deep, 16 m wide
WALL = 0.5
HALL_H = 3.4                # the ceiling
ROOF_TOP = 3.9
PARAPET = 4.25
BLOCK = {"f": (5.5, 18.5), "r": (-13.0, 13.0)}    # the block's outside: the galley is west of the hall, the bunk room east
BUNKS = {"f": (6.0, 18.0), "r": (8.5, 12.5)}
GALLEY = {"f": (6.0, 18.0), "r": (-12.5, -8.5)}
DOOR_W = 2.5
DOOR_H = 2.5
LOCK = {"f": (1.4, 5.5), "r": (-1.7, 1.7)}        # the airlock's chamber; its outer wall is f 0.9..1.4
LOCK_OUT = 0.9
LOCK_H = 2.8
WINDOW = {"r": (-3.4, 3.4), "u": (0.95, 2.9)}     # in the north wall, on to the works
PARTITION = {"f": (9.0, 13.2), "u": (0.9, 2.7)}   # the glazed partition in the east wall, on to the bunks

# --- the fit-out ----------------------------------------------------------------------------------
BAR = {"f": (10.0, 15.2), "r": (-5.5, -4.8)}      # the canteen bar's counter (its return to the wall is at the south end)
BENCH = {"f": (7.9, 8.7), "r": (-8.0, -3.4)}      # the mechanic's bench
DESK = {"f": (7.9, 8.6), "r": (3.4, 8.0)}         # the dock desk
ASSAY = {"f": (14.2, 18.0), "r": (4.0, 4.7)}      # the assay and store counter
CASE = {"f": (13.3, 14.0), "r": (6.0, 8.0)}       # its display case
TABLE = {"f": (10.2, 13.8), "r": (-0.45, 0.45)}   # the mess table

# --- the habitat's surroundings -------------------------------------------------------------------
MODULES = [{"name": "LIFE SUPPORT", "r": 19.5, "f": (4.0, 17.0)}, {"name": "POWER", "r": 27.5, "f": (6.0, 17.0)}]
MODULE_HALF = 2.8
MODULE_CROWN = 3.7
RADIATORS = {"f": (6.0, 15.0), "r": (-24.5, -18.5), "count": 5, "h": 6.2}
SHADE_MAIN = {"low": (1.0, 0.0, 7.0), "length": 23.0, "width": 30.0, "tilt": 14.0, "masts": (-9.0, 9.0), "mast_h": 17.0}
SHADE_EAST = {"low": (2.0, 23.5, 6.0), "length": 17.0, "width": 15.0, "tilt": 17.0, "yaw": 8.0, "masts": (0.0,), "mast_h": 14.5}

# --- the works -------------------------------------------------------------------------------------
WORKS_ROAD = {"f": (26.0, 32.0), "r": (-40.0, 42.0)}
DERRICK = (50.0, 0.0)
DERRICK_H = 27.0
DERRICK_HALF = 4.0
DRILL_FLOOR = {"f": (43.0, 57.0), "r": (-8.0, 8.0)}
DERRICK_LINK = {"f": (32.0, 43.0), "r": (-3.0, 3.0)}
WINCH = {"f": (47.0, 52.5), "r": (-14.5, -9.6)}
HOPPER = (50.0, 30.0)
CONVEYOR = ((50.0, 5.6, 2.2), (50.0, 27.2, 11.7))
SMELTER = {"f": (35.0, 43.0), "r": (26.0, 35.0), "h": 4.4}
SMELTER_APRON = {"f": (32.0, 44.0), "r": (18.0, 26.0)}
HOPPER_APRON = {"f": (44.0, 54.0), "r": (21.6, 26.5)}
SMELTER_RADIATORS = {"f": (35.0, 43.0), "r": (37.6, 43.0), "count": 4, "h": 6.0}
ROVER_PARK = {"f": (32.0, 39.5), "r": (8.0, 18.0)}
STORE = {"f": (34.0, 41.0), "r": (-22.0, -13.0), "h": 3.4}
STORE_APRON = {"f": (32.0, 34.0), "r": (-22.5, -10.0)}
TANKS = {"f": (36.5, 46.0), "r": (-40.0, -26.5)}
TANK_APRON = {"f": (32.0, 36.5), "r": (-40.0, -26.0)}
SHADE_TANKS = {"low": (41.2, -40.9, 6.2), "length": 14.5, "width": 11.5, "tilt": 15.0, "yaw": 90.0, "masts": (0.0,), "mast_h": 12.5}
SPOIL = [((70.0, -16.0), 9.0, 5.2, "regolith_lava"), ((74.0, 4.0), 7.0, 4.0, "regolith_lava"), ((66.0, 18.0), 6.5, 3.4, "regolith_cinder"),
         ((62.0, -30.0), 5.5, 2.8, "regolith_cinder")]
APPROACH = (-800.0, 0.0, 200.0)

# Everything that stands on the ground, as (f0, f1, r0, r1) boxes: stones and survey marks keep off them.
FOOTPRINTS = [
    (-77.0, -18.0, -56.0, 54.0),        # the field, its walls and their berms
    (-23.0, 2.0, -34.0, 38.0),          # the covered ways, the street, the forecourt, the field apron
    (-6.0, 27.0, -34.0, -15.0),         # the west road and the radiators
    (0.0, 26.0, -17.0, 33.0),           # the hall block, the modules and their berms
    (25.0, 33.0, -42.0, 44.0),          # the works road
    (31.0, 48.0, -42.0, -9.0),          # the tanks and the store
    (31.0, 60.0, -16.0, 20.0),          # the rover park, the derrick, the winch house
    (31.0, 56.0, 17.0, 46.0),           # the smelter, the hopper, the radiators
    (58.0, 82.0, -27.0, 26.0),          # the spoil heaps
    (55.0, 69.0, -37.0, -23.0),
]


def ramp_foot(pad):
    return (pad["centre"][0] + SHIP_RAMP_FOOT, pad["centre"][1])


def walk_mid(pad):
    """The centre line (r) of the walk that leaves the pad's north edge."""
    return pad["centre"][1]


def in_rect(f, r, rect, grow=0.0):
    (f0, f1), (r0, r1) = rect["f"], rect["r"]
    return f0 - grow < f < f1 + grow and r0 - grow < r < r1 + grow


def indoors(f, r):
    """Is (f, r) under the pressurised roof? (For the dust pass and the checks' tallies.)"""
    (f0, f1), (r0, r1) = BLOCK["f"], BLOCK["r"]
    if f0 < f < f1 and r0 < r < r1:
        return True
    return LOCK_OUT < f < BLOCK["f"][0] + 0.1 and LOCK["r"][0] - WALL < r < LOCK["r"][1] + WALL


def in_hall(f, r):
    """Is (f, r) on the floor a person can reach indoors: the hall or the airlock?"""
    if in_rect(f, r, HALL):
        return True
    return LOCK_OUT - 0.05 < f < HALL["f"][0] + 0.05 and LOCK["r"][0] < r < LOCK["r"][1]


def clear_ground(f, r, margin=0.0):
    """Is (f, r) out on the open ground, off every slab, building and berm?"""
    return not any(a - margin < f < b + margin and c - margin < r < d + margin for a, b, c, d in FOOTPRINTS)
