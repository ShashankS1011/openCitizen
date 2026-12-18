"""The measurements of Highport that more than one builder needs. Station space, metres:
F forward, R right, U up. The station's axis (the core spindle) is F = 0, R = 0; every walkable
floor is U = 0 except the sunken observation lounge (U = LOUNGE_U)."""

NAME = "station_highport"
EYE = 1.7

# The arrivals hall (inside faces).
HALL_F0, HALL_F1 = 24.0, 43.0          # back wall, front wall
HALL_R = 25.0                          # side walls at R = -25 and +25
NAVE_F0, NAVE_F1 = 28.0, 39.0          # the high middle of the hall
AISLE_H, NAVE_H = 3.8, 6.4             # ceiling heights
ROOF_U = 7.4                           # top of the hall's roof
WALL_R = 26.5                          # outer face of the hall's side walls
FACADE_F = 44.5                        # outer face of the front wall = back edge of the landing deck
FACADE_TOP = 9.0
BACK_F = 20.5                          # outer face of the back wall (inside the core)
DOOR_R, DOOR_HALF, DOOR_H = 17.0, 2.0, 3.2     # two doorways through the front wall, at R = -17 and +17
COLUMN_R = (-22.5, -13.5, -4.5, 4.5, 13.5, 22.5)
COLUMN_F = (28.0, 39.0)             # the columns stand under the two edges of the nave
WELL_F, WELL_A = 33.5, 2.8             # the Well: an eight-sided opening in the floor, this far from centre to flat
WELL_DEPTH = 4.3
WELL_PLAZA = 5.0                       # the square of floor round the Well (half its side)
BAY_F0, BAY_F1 = 27.0, 40.0            # the window bays on the hall's two sides
BAY_R = 31.0                           # foot of the bay's leaning window wall (inside)
BAY_H = 4.4
BAY_LEAN = 0.36                        # how far the window wall leans out per metre of height
LOUNGE_U = -0.45                       # floor of the sunken lounge in the left-hand bay
RAMP_W = 2.6                           # its two ramps, at the bay's two ends
RAMP_R0, RAMP_R1 = 26.5, 28.8          # ramps run from |R| = 26.5 (U = 0) to 28.8 (U = LOUNGE_U): 11.1 degrees
SLAB_U = -4.5                          # underside of the hall

# The landing deck.
DECK_F0, DECK_F1 = 44.5, 104.0
DECK_R = 49.0                          # open deck out to here; the flank buildings stand beyond
FLANK_R = 59.0
FLANK_TOP = 11.0
DECK_SLAB = 4.0
PADS = ((80.0, -23.0), (80.0, 23.0))   # pad centres (F, R)
PAD_SIZE = 36.0
PAD_NOSE = (1.0, 0.0, 0.0)             # a landed ship points out to space, its tail ramp toward the hall
FRAME_TOP = 27.5                       # the atmosphere-field frame round the deck's openings
KERB_H, RAIL_H = 0.30, 1.15
DECK_RAIL = 1.10                       # height of the railing that stands on the deck's front kerb
SUBFLOOR = -0.012                      # top of the slab under the floor plates (the bottom of the joints between them)

# The rest of the station.
CORE_R = 22.0
ARM_U = 15.0
RING_R = 160.0
RING_GAP = 38.0                        # the ring is open this many degrees either side of forward
