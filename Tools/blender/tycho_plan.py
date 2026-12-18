"""Tycho Deep's plan, as data: where everything stands, in metres (f forward/north, r right/east, u up;
the moon's levelled ground is the plane u = 0). The builders place everything from these numbers and
the checks and the report read the same ones.

The base is half dug in. A glazed viewing dome stands over the central hall; a ring corridor runs round
it under a regolith mound, joined to the hall by four buried spokes; hab modules lie radially off the
ring like the spokes of a wheel. Ships land to the south: a glazed boarding tube runs from where each
pad's ramp comes down, north through the blast walls to the arrivals corridor, and one more tube (the
spine) runs from the middle of that to the ring. Everything a person walks in is pressurised; the way
out on to the surface is the airlock on the east arrivals node.
"""

import math

NAME = "tycho"
TOP = 0.06                  # every indoor floor and every paved slab (as at Meridian and the outpost)
EYE = 1.7
SITE_RADIUS = 150.0         # the game levels a disc this big
CONCORD = (0.35, 0.62, 1.0)

# --- the landing field --------------------------------------------------------------------------
PADS = [
    {"name": "pad_1", "label": "01", "centre": (-70.0, -37.0), "size": 64.0, "nose": (-1.0, 0.0, 0.0)},
    {"name": "pad_2", "label": "02", "centre": (-56.0, 37.0), "size": 36.0, "nose": (-1.0, 0.0, 0.0)},
]
SHIP_RAMP_FOOT = 8.3        # the courier's ramp comes down this far behind (north of) the pad's centre
PAD_NORTH = -38.0           # both pads' north edges
BLAST_F = -34.2             # the blast walls' centre line north of the pads
BLAST_H = 2.4
MOUTH_GAP = 0.55            # a boarding tube's open end stands this far north of the ramp foot

# --- tubes and nodes ----------------------------------------------------------------------------
TUBE_HALF = 1.5             # inside half width of every tube corridor
TUBE_OUT = 1.85             # outside half width
TUBE_H = 2.7                # inside height on the centre line (1.9 at the walls)
TUBE_TOP = 3.0              # outside height
ARRIVALS_F = -22.0          # the arrivals corridor's centre line
NODE_A = 3.6                # apothem of the octagonal arrivals nodes (inside)
NODE_H = 3.3
NODES = {"west": (ARRIVALS_F, -37.0), "mid": (ARRIVALS_F, 0.0), "east": (ARRIVALS_F, 37.0)}

# --- the hall and the ring ----------------------------------------------------------------------
HALL = (22.0, 0.0)          # the middle of the central hall
HALL_A = 14.0               # its inside apothem (a 24-sided drum)
HALL_N = 24
HALL_WALL = 0.6
DRUM_H = 3.4                # the drum wall's top: the dome springs from here
DOME_RISE = 8.0             # the dome's crown is DRUM_H + DOME_RISE above the ground
RING_N = 16
RING_IN, RING_OUT = 21.4, 24.6      # the ring corridor's inside apothems (3.2 m wide)
RING_MID = 23.0
RING_WALL = 0.3
RING_H = 2.7
DOOR_W = 3.2                # spokes, and the doors off the ring
DOOR_H = 2.5

# --- the modules off the ring (inside measurements; all lie radially) ----------------------------
MOD_START = 27.0            # where a module's room begins, from the hall's middle
MESS = {"az": 90.0, "length": 18.0, "half": 3.5, "wall_h": 1.6, "crown": 3.4}
HYDRO = {"az": 0.0, "length": 16.0, "half": 3.5, "wall_h": 1.6, "crown": 3.4}
WEST = {"az": 270.0, "length": 14.0, "half": 3.5, "wall_h": 1.6, "crown": 3.4}       # the garage overlook
HABS = [{"az": 45.0, "label": "CREW A"}, {"az": 135.0, "label": "MED BAY"}, {"az": 225.0, "label": "STORES"}, {"az": 315.0, "label": "CREW B"}]
HAB_LENGTH, HAB_HALF = 15.0, 3.0

# --- the observation gallery (off the west arrivals node, looking south over pad 1) ---------------
GAL = {"f": (-30.0, -18.0), "r": (-62.0, -41.4)}      # inside faces
GAL_U = 1.56                                           # the gallery deck (1.5 m above the floor)
GAL_RAMP = {"f": (-21.4, -18.0), "r": (-56.6, -44.6)}  # the ramp along the north wall, rising westward (7.1 degrees)
GAL_DECK_F = -21.4                                     # the deck's north edge (its balustrade)
GAL_DECK_R = -44.6                                     # the deck's east edge, above the entry landing
GAL_H = 5.2                                            # the roof's underside

# --- the airlock (off the east arrivals node, going east) ----------------------------------------
LOCK = {"f": (ARRIVALS_F - 1.5, ARRIVALS_F + 1.5), "r": (40.6, 47.0)}
APRON = {"f": (-28.0, -14.0), "r": (47.0, 56.0)}

# --- outside ------------------------------------------------------------------------------------
GARAGE = {"f": (12.0, 32.0), "r": (-66.0, -44.4), "h": 7.5}
MAST = (60.0, 24.0)
SOLAR = [(58.0, -44.0), (58.0, -70.0), (82.0, -34.0), (82.0, -60.0), (82.0, -86.0), (106.0, -48.0), (106.0, -74.0)]
TANKS = {"f": (-10.0, 16.0), "r": (67.5, 104.0)}
SHED = {"f": (28.0, 54.0), "r": (72.0, 98.0), "h": 11.0}
HOPPER = (92.0, 86.0)       # the regolith hopper the conveyor climbs from, north of the shed
WEST_ROAD = {"f": (-62.0, 34.0), "r": (-82.0, -76.0)}
EAST_ROAD = {"f": (-80.5, 56.0), "r": (61.5, 67.0)}
APPROACH = (-950.0, 0.0, 230.0)


def polar(centre, az_deg, radius, u=0.0):
    """A point `radius` from `centre` (f, r) at an azimuth: 0 is north (+f), 90 is east (+r)."""
    a = math.radians(az_deg)
    return (centre[0] + radius * math.cos(a), centre[1] + radius * math.sin(a), u)


def ramp_foot(pad):
    return (pad["centre"][0] + SHIP_RAMP_FOOT, pad["centre"][1])


def tube_mouth(pad):
    return (pad["centre"][0] + SHIP_RAMP_FOOT + MOUTH_GAP, pad["centre"][1])


def indoors(f, r):
    """Roughly: is (f, r) under a pressurised roof? (For the dust pass and the checks' tallies.)"""
    hf, hr = HALL
    if math.hypot(f - hf, r - hr) < RING_OUT + 1.2:
        return True
    for spec in (MESS, HYDRO, WEST):
        a = math.radians(spec["az"])
        along = (f - hf) * math.cos(a) + (r - hr) * math.sin(a)
        across = -(f - hf) * math.sin(a) + (r - hr) * math.cos(a)
        if RING_OUT < along < MOD_START + spec["length"] + 0.4 and abs(across) < spec["half"] + 0.4:
            return True
    for pad in PADS:
        mouth = tube_mouth(pad)
        if mouth[0] < f < ARRIVALS_F and abs(r - mouth[1]) < TUBE_OUT:
            return True
    if abs(f - ARRIVALS_F) < TUBE_OUT + 2.2 and -41.5 < r < LOCK["r"][1]:
        return True
    if ARRIVALS_F < f < HALL[0] - RING_OUT + 1.0 and abs(r) < TUBE_OUT:
        return True
    if GAL["f"][0] - 0.4 < f < GAL["f"][1] + 0.4 and GAL["r"][0] - 0.4 < r < GAL["r"][1] + 0.5:
        return True
    return False
