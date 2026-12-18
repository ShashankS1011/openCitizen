"""The measurements of the Anchorage that more than one builder needs. Station space, metres:
F forward (out to space, the way ships come in; the giant is behind, at -F), R right, U up.
The origin is the middle of the concourse's floor. Walkable floors: U = 0 (the landing deck, the
apron, the works deck, the concourse) and U = GAL_U (the viewing gallery at the back of the
concourse, up two ramps)."""

NAME = "anchorage"
EYE = 1.7
SUBFLOOR = -0.012                      # top of the slab under the floor plates (the bottom of the joints between them)

# The concourse (inside faces). The gallery is the raised back third of the same room.
HALL_F0, HALL_F1 = -22.0, 22.0         # back (window) wall, front wall
HALL_R0, HALL_R1 = -24.0, 20.0         # left wall, right wall
GAL_F = -12.0                          # the gallery's edge (its balustrade)
GAL_U = 0.9                            # the gallery's floor
CEIL = 7.6                             # underside of the roof deck
TRUSS_U = 6.3                          # underside of the roof trusses
ROOF_U = 9.2                           # top of the roof
BACK_F, FACADE_F = -23.2, 23.5         # outer faces of the back wall and the front wall
LEFT_R, RIGHT_R = -25.2, 21.2          # outer faces of the side walls
DOOR_A = (4.0, 2.5, 3.6)               # the main airlock in the front wall: centre R, half width, height
DOOR_B = (-16.0, 1.6, 3.0)             # the second airlock in the front wall
DOOR_S = (6.0, 1.6, 3.0)               # the door to the works deck in the right wall: centre F, half width, height
RAMP_FOOT = -4.8                       # the two ramps rise from here to GAL_F: 0.9 m in 7.2 m (7.1 degrees)
RAMPS = ((-15.0, -11.5), (7.5, 11.0))  # their R ranges
TRUSS_R = (-14.0, -6.0, 2.0, 10.0)     # the roof trusses run front to back on these lines
COLUMNS = ((0.8, -6.0), (9.2, -6.0), (0.8, 2.0), (9.2, 2.0))     # four columns round the bar
BAR = (1.6, 8.4, -4.9, 0.9)            # the island bar's counter, outside faces: f0, f1, r0, r1

# The landing deck (U = 0).
PAD_F0 = 48.0                          # back edge of both pads
PADS = (
    {"name": "pad_1", "centre": (80.0, 16.0), "size": 64.0},
    {"name": "pad_2", "centre": (66.0, -44.0), "size": 36.0},
)
PAD_NOSE = (1.0, 0.0, 0.0)             # a landed ship points out to space, its tail ramp toward the concourse
SHIP_RAMP_FOOT = -8.3                  # where the courier's ramp comes down, along the nose from the pad's centre
DECK_RIGHT = (FACADE_F, 117.0, -22.0, 53.0)    # f0, f1, r0, r1: the big pad's part of the deck
DECK_LEFT = (FACADE_F, 89.0, -68.0, -22.0)     # the small pad's part
WORKS = (-30.0, FACADE_F, RIGHT_R, 36.5)       # the works deck along the concourse's right side
DECK_SLAB = 5.0
KERB_H, RAIL_H = 0.30, 1.10

# The body under the concourse, and the yard behind it.
BODY_R0, BODY_R1 = -30.0, 37.0
BODY_F0 = -52.0
BODY_U0 = -34.0
YARD_U = -10.0                         # the yard's floor (the roof of the body behind the concourse)

# The rock.
ROCK_C = (-185.0, -35.0, 5.0)
ROCK_AXES = (150.0, 130.0, 100.0)
QUARRY_F = -50.0                       # the quarried face behind the yard; it steps back as it rises
NOTCH = (-118.0, 4.0, -22.0)           # the bench quarried for the smelter: everything with f > , r > , u > these is cut away

# The smelter.
SMELTER_U = -14.0                      # the smelter platform's top
SMELTER = (-106.0, -36.0, 12.0, 84.0)  # f0, f1, r0, r1
FURNACE = (-72.0, 50.0)                # the blast furnace's axis
STACK_TOP = 132.0

# The ore hoppers and the docking arm.
HOPPER_R = 44.0
HOPPER_F = (-25.0, -13.0, -1.0)
ARM_F = (-26.0, -10.0)
ARM_U = (-8.0, 2.0)
ARM_R = (53.0, 330.0)

# The tank farm.
TANKS_U = -12.0

APPROACH = (2100.0, 120.0, 420.0)
SITE_RADIUS = 380.0
