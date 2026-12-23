"""Small, inhabited portions of a tenant's frontage for stacked urban blocks."""

from __future__ import annotations

from dataclasses import dataclass
from importlib import import_module


# A floor reservation extends outward along -Y in metres. Only the scooter
# has a plug that must meet the end post just inside the shop's 18 cm lip.
#             left, front, right, back, height
SPACE = {
    "roadster": (-1.617, -1.698, 1.617, -0.042, 1.67),
    "porcelain": (-0.765, -1.241, 0.765, -0.224, 2.179),
    "mender": (-0.775, -1.264, 0.775, -0.221, 2.218),
    "lathecart": (-0.749, -1.326, 0.749, -0.223, 1.923),
    "teabreak": (-0.976, -1.616, 0.976, -0.221, 1.542),
    "salvage": (-0.963, -1.222, 0.963, -0.219, 2.146),
}

# Origin displacement along each shop's own X axis. Never mirror one of
# these manually. The socket, hanging arm and pitched deck all have a hand.
MOUNTS = {
    "nl41_dye": (("mender", 0.981), ("porcelain", 0.948)),
    "nl41_splice": (("lathecart", -0.969),),
    "nl41_broth": (("teabreak", 1.466), ("porcelain", 0.289)),
    "nl41_optic": (("lathecart", -1.651),),
    "nl41_garden": (("porcelain", 1.54), ("mender", 1.891)),
    "nl41_overhaul": (("roadster", 2.27), ("salvage", 0.255), ("lathecart", 2.717)),
    "nl41_lung": (("salvage", -0.961),),
    "nl41_tap": (("teabreak", 0.951),),
    "nl41_ice": (("salvage", -1.792), ("teabreak", 1.64)),
    "nl41_iris": (("porcelain", 1.051), ("mender", -0.977)),
    "nl41_valve": (("lathecart", 0.98),),
    "nl41_hatch": (("mender", -1.075),),
    "nl41_drop": (("salvage", -0.93),),
    "tn50_luthier": (("mender", 1.012),),
    "tn50_courier": (("lathecart", 1.006),),
    "tn50_kelp": (("porcelain", 1.025),),
    "tn50_pulse": (("mender", 0.98),),
    "tn50_armature": (("lathecart", 1.029),),
    "tn50_relic": (("porcelain", 0.981),),
    "tn50_orrery": (("porcelain", -1.006),),
    "tn50_pressure": (("lathecart", -1.013),),
    "tn50_brocade": (("mender", -1.011),),
    "tn50_steam": (("porcelain", -1.015),),
    "tn50_relay": (("lathecart", -1.02),),
    "tn50_camera": (("mender", -0.992),),
    "tn50_aerator": (("salvage", -1.792),),
    "tn50_locker": (("lathecart", -1.84),),
    "tn50_bloom": (("teabreak", 1.64), ("porcelain", -1.673)),
    "tn50_apothecary": (("porcelain", 0.981), ("mender", 1.025)),
    "tn50_chart": (("lathecart", -0.981),),
    "tn50_oven": (("teabreak", 0.852), ("porcelain", 1.798)),
    "tn50_cast": (("lathecart", -1.364), ("salvage", -1.837)),
    "tn50_dive": (("roadster", 2.27), ("salvage", -0.231)),
    "tn50_chandler": (("salvage", -2.441), ("teabreak", 0.155), ("mender", -1.173)),
}


@dataclass(frozen=True)
class Spot:
    short: str
    x: float

    @property
    def key(self):
        return "ub49_" + self.short

    @property
    def box(self):
        """Reserved XY bounds in the parent shop frame, with lateral offset."""
        u, v, r, t, _ = SPACE[self.short]
        return round(self.x + u, 5), v, round(self.x + r, 5), t

    @property
    def high(self):
        return SPACE[self.short][-1]


def choices(host):
    """Fitted alternatives at this shop. Select at most one, excluding MK47."""
    return tuple(Spot(*p) for p in MOUNTS.get(host, ()))


def fittings():
    """Yield directly into urban_blocks.kit.fittings."""
    for short in SPACE:
        yield short, import_module("." + short, __name__).build
