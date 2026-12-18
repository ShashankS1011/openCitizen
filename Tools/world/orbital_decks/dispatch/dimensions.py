"""The door centre at the north edge of Rim Transfer is the hall datum."""

Y = 83.25
X = 6.5  # offset from the end of the guideway
LEFT,RIGHT = -32.,7.50
DEPTH = 22.
BAYS = (-25.,-14.,-3.)
READER_Y = 16.777
DOCK_Y = 29.681
CLOCK = (-.046,7.148)
COUNTER = (2.798,7.272)
MANAGER = (2.766,8.139)
HATCH = 3.024
WEST_CANTEEN = -74.
EAST_OFFSET = -12.
WAIT = 1.447


def cassette(x,end):
    """Return the eight-metre shops replacing two four-metre panels."""
    if x in (WEST_CANTEEN-2.,WEST_CANTEEN+2.):
        return "rim_tea"
    if x in (end+EAST_OFFSET-2.,end+EAST_OFFSET+2.):
        return "supply"
    return None

