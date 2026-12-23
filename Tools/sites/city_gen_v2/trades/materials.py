"""Room finishes and the two sources seen at the entrance.

The main task lamp has its own tint. Colour channels for the fascia and display
come from the installed Night Lane tube set. Wear is baked in the mesh export.
"""

from dataclasses import dataclass
from ..nightlane.catalogue import SOURCES
from ..nightlane.metal import Fit
from .catalogue import UNITS


@dataclass(frozen=True)
class Recipe:
    frame: str
    wall: str
    floor: str
    top: str
    trim: str
    tube: str
    lens: str
    task: tuple
    form: str
    sill: float
    counter: str


# Public reveals, internal returns, footwell, counter, edge band, marque,
# goods light, work light, front profile, finished window height and till type.
PALETTE = {
    "luthier": Recipe(
        "wood", "wood", "stone", "timber", "brass", "jade", "warm", (1.0, 0.79, 0.54), "lyre", 0.626, "reed"
    ),
    "courier": Recipe(
        "cobalt",
        "slate",
        "deck",
        "hull",
        "orange",
        "honey",
        "white",
        (0.64, 0.83, 1.0),
        "cradle",
        0.76,
        "vault",
    ),
    "kelp": Recipe(
        "blue",
        "plaster",
        "slip",
        "timber",
        "brass",
        "jade",
        "warm",
        (1.0, 0.86, 0.61),
        "spring",
        0.56,
        "drum",
    ),
    "pulse": Recipe(
        "graphite",
        "indigo",
        "slip",
        "cobalt",
        "steel",
        "rose",
        "arc",
        (0.47, 0.65, 1.0),
        "coil",
        0.69,
        "stereo",
    ),
    "armature": Recipe(
        "slate",
        "graphite",
        "deck",
        "tire",
        "orange",
        "honey",
        "arc",
        (0.73, 0.87, 1.0),
        "truss",
        0.63,
        "vault",
    ),
    "relic": Recipe(
        "adobe",
        "sand",
        "stone",
        "woodgrain",
        "bronze",
        "warm",
        "honey",
        (1.0, 0.73, 0.47),
        "petal",
        0.454,
        "reed",
    ),
    "orrery": Recipe(
        "hull", "slate", "stone", "wood", "brass", "honey", "white", (1.0, 0.91, 0.77), "orbit", 0.811, "drum"
    ),
    "pressure": Recipe(
        "cobalt",
        "slip",
        "deck",
        "graphite",
        "steel",
        "arc",
        "white",
        (0.68, 0.89, 1.0),
        "airlock",
        0.684,
        "vault",
    ),
    "brocade": Recipe(
        "wine",
        "plaster",
        "stone",
        "wood",
        "bronze",
        "warm",
        "white",
        (1.0, 0.79, 0.67),
        "fold",
        0.342,
        "reed",
    ),
    "steam": Recipe(
        "red",
        "enamel",
        "slip",
        "timber",
        "brass",
        "honey",
        "warm",
        (1.0, 0.67, 0.42),
        "lantern",
        0.798,
        "drum",
    ),
    "relay": Recipe(
        "blue", "slate", "deck", "slip", "steel", "arc", "jade", (0.71, 0.94, 1.0), "fork", 0.564, "stereo"
    ),
    "camera": Recipe(
        "wood",
        "wine",
        "slip",
        "graphite",
        "brass",
        "rose",
        "warm",
        (1.0, 0.72, 0.58),
        "theatre",
        0.78,
        "stereo",
    ),
    "aerator": Recipe(
        "slate", "graphite", "deck", "tire", "orange", "honey", "white", (0.68, 0.91, 1.0), "duct", 0.41, ""
    ),
    "locker": Recipe(
        "hull", "cobalt", "deck", "slate", "steel", "arc", "white", (0.63, 0.88, 1.0), "loop", 0.398, ""
    ),
    "bloom": Recipe(
        "timber", "wood", "slip", "slate", "brass", "jade", "warm", (1.0, 0.86, 0.71), "arbour", 0.48, ""
    ),
}


class Shop:
    def __init__(self, name):
        self.name = name
        self.i = list(UNITS).index(name)
        self.w, self.d, entry, self.width, self.reach = UNITS[name]
        self.x = -abs(entry or 0.0)
        self.p = PALETTE[name]
        self.m = f = Fit().moved(side=-1.0 if (entry or 0.0) > 0.0 else 1.0)
        self.frame, self.wall, self.floor, self.top, self.trim, self.tube, self.lens = (
            getattr(f, n)
            for n in (
                self.p.frame,
                self.p.wall,
                self.p.floor,
                self.p.top,
                self.p.trim,
                self.p.tube,
                self.p.lens,
            )
        )
        self.tint = SOURCES[self.p.tube][2]
        self.spill = SOURCES[self.p.lens][2]
