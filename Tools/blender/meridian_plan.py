"""Meridian's plan, as data: where everything stands, in metres (f north, r east, u up; the ground is
u = 0). The builders (meridian_port, meridian_concourse, meridian_towers, meridian_plaza) place
everything from these numbers, and make_meridian.py writes the pads, routes and spots from them.

The district is a ring-walled disc about 410 m across. Ships come in from the south over the wall:
the spaceport's three terraces are nearest, the concourse stands behind the main pad, the plaza
opens north of the concourse, and the Combine's split tower closes the plaza with the lesser
towers either side of it, joined by skywalks; a transit tube runs up the west street and out
through the wall.
"""

TOP = 0.06                 # the top of all ground-level paving (as at the outpost)
SITE_RADIUS = 220.0        # the game levels a disc this big
WALL_RADIUS = 205.0        # the ring wall's centre line
STOREY = 4.0

# --- the spaceport ------------------------------------------------------------------------------
TERRACES = {
    "t1": {"f": (-138.0, -54.0), "r": (-40.0, 40.0), "top": 1.2},
    "t2": {"f": (-108.0, -54.0), "r": (-102.0, -50.0), "top": 3.6},
    "t3": {"f": (-108.0, -54.0), "r": (50.0, 102.0), "top": 2.4},
}
PADS = [
    {"name": "pad_1", "label": "01", "centre": (-97.0, 0.0), "size": 64.0, "nose": (-1.0, 0.0, 0.0), "terrace": "t1"},
    {"name": "pad_2", "label": "02", "centre": (-83.0, -76.0), "size": 36.0, "nose": (-1.0, 0.0, 0.0), "terrace": "t2"},
    {"name": "pad_3", "label": "03", "centre": (-83.0, 76.0), "size": 36.0, "nose": (-1.0, 0.0, 0.0), "terrace": "t3"},
]
SHIP_RAMP_FOOT = 8.3       # the courier's ramp comes down this far behind (north of) the pad's centre
RAMP_STRIP = (-54.0, -50.0)   # the ramps and stairs run along the terraces' north faces in this strip of f
RAMP_SLOPE = 0.1
# Each terrace's way down to the promenade: a landing level with the terrace, a ramp one way and stairs the other
# (t1 has stairs in the middle and a ramp at each end of them).  r ranges; "ramp_to" is where the ramp reaches the ground.
ACCESS = {
    "t1": {"stairs": (-12.0, 12.0), "landings": [(-16.0, -12.0), (12.0, 16.0)], "ramps": [(-16.0, -1), (16.0, 1)]},
    "t2": {"landing": (-94.0, -90.0), "ramp": (-90.0, 1), "stairs": (-94.0, -1)},
    "t3": {"landing": (84.0, 88.0), "ramp": (84.0, -1), "stairs": (88.0, 1)},
}
PROMENADE = {"f": (-54.0, -38.0), "r": (-104.0, 104.0)}
LANES = [{"name": "lane_west", "f": (-140.0, -54.0), "r": (-50.0, -40.0)}, {"name": "lane_east", "f": (-140.0, -54.0), "r": (40.0, 50.0)}]
HANGAR = {"f": (-140.0, -114.0), "r": (-100.0, -56.0), "h": 15.0}
TANKS = {"f": (-136.0, -116.0), "r": (58.0, 98.0)}

# --- the concourse ------------------------------------------------------------------------------
CONCOURSE = {"f": (-38.0, -13.0), "r": (-20.0, 20.0), "h": 11.0, "wall": 0.5}
SOUTH_DOORS = [(-9.0, -6.0), (6.0, 9.0)]      # r ranges of the two doors on to the promenade, 3.0 m wide
NORTH_DOOR = (-3.0, 3.0)                      # the portal on to the plaza, 6.0 m wide
STATION = {"f": (-36.0, -14.0), "r": (-62.0, -42.0), "h": 20.0}      # the transit terminal
CONTROL = {"centre": (-25.0, 52.0), "base": 9.0, "cab_u": 52.0}       # the port's control tower

# --- the city -----------------------------------------------------------------------------------
PLAZA = {"f": (-13.0, 50.0), "r": (-36.0, 36.0)}
POOL = {"centre": (20.0, 0.0), "radius": 9.0}
STREETS = [
    {"name": "west_street", "f": (-14.0, 140.0), "r": (-57.0, -47.0)},
    {"name": "east_street", "f": (-14.0, 140.0), "r": (47.0, 57.0)},
    {"name": "avenue", "f": (50.0, 60.0), "r": (-196.0, 196.0)},
    {"name": "north_street", "f": (130.0, 140.0), "r": (-47.0, 47.0)},
]
TUBE = {"r": -52.0, "u": 13.0, "f": (-14.0, 186.0), "radius": 2.7}
GATE = {"f": 55.0, "r": 198.0}
HQ = {"centre": (96.0, 0.0), "podium_f": (72.0, 120.0), "podium_r": (-32.0, 32.0), "podium_h": 16.0}
# The Combine's lobby (enterable): a glass pavilion in front of the podium (f 64..72) and an atrium cut out of the podium behind it
# (f 72..92), one room 28 m square and 10.9 m high. A doorway on to the forecourt, a mezzanine one storey up across the back and
# along the west wall, one straight stair up the east wall.
LOBBY = {"f": (64.0, 92.0), "r": (-14.0, 14.0), "h": 10.9, "podium_face": 72.0, "door": (-3.5, 3.5), "door_h": 3.8,
         "mezzanine_u": 4.0, "mezzanine_f": 83.0, "gallery_r": -10.0, "stair_r": (10.4, 14.0), "stair_tread": 0.38, "stair_risers": 25}
TOWERS = {
    "exchange": {"centre": (20.0, -84.0), "h": 118.0},
    "spindle": {"centre": (20.0, 84.0), "h": 96.0},
    "slab": {"centre": (96.0, -88.0), "h": 76.0},
    "twins": {"centre": (96.0, 88.0), "h": 64.0},
    "terraces": {"centre": (165.0, -26.0), "h": 52.0},
    "vault": {"centre": (163.0, 34.0), "h": 44.0},
}
