"""Generate a single Night Lane part, in metres at its placement pivot."""

from __future__ import annotations

from .metal import Fit, AMBER, BULB, COOL, DAY, MINT, PETAL
from .catalogue import UNITS, LOFTS, TOPS, SHADE_HOSTS, SPANS, CARTS, PREFIX
from . import (
    shell,
    front,
    wash,
    food,
    optic,
    nursery,
    service,
    works,
    rain,
    loft,
    crossing,
    rooftop,
    utility,
    street,
)

# The skin, local colour and overhead work light have separate surfaces.
THEMES = {
    "dye": ("blue", "rose", "white", PETAL),
    "splice": ("cobalt", "arc", "white", COOL),
    "broth": ("red", "honey", "warm", BULB),
    "optic": ("bronze", "arc", "white", COOL),
    "garden": ("cobalt", "jade", "warm", MINT),
    "overhaul": ("orange", "rose", "white", DAY),
    "dispatch": ("hull", "honey", "warm", AMBER),
    "lung": ("cobalt", "jade", "white", COOL),
    "tap": ("red", "rose", "warm", PETAL),
    "ice": ("blue", "arc", "white", COOL),
    "iris": ("hull", "honey", "white", DAY),
    "valve": ("graphite", "arc", "white", COOL),
    "hatch": ("orange", "honey", "white", DAY),
    "drop": ("cobalt", "jade", "warm", BULB),
}


def build(name):
    key = name.removeprefix(PREFIX)
    m = Fit()
    if key in UNITS:
        a, b, c, tint = THEMES[key]
        mode = list(UNITS).index(key)
        skin, hue, lamp = (getattr(m, k) for k in (a, b, c))
        w, d = shell.shell(m, key, skin, mode)
        shell.cornice(m, w, skin, mode)
        front.enter(m, key, skin, hue, mode)
        if UNITS[key][2] is not None:
            shell.ceiling(m, key, w, d, skin, lamp, tint, mode)
        if key in ("dye", "splice"):
            getattr(wash, key)(m, skin, hue)
        elif key == "broth":
            food.broth(m, skin, hue)
        elif key == "optic":
            optic.optic(m, skin, hue)
        elif key == "garden":
            nursery.garden(m, skin, hue)
        elif key in ("overhaul", "dispatch"):
            getattr(service, key)(m, skin, hue)
        elif key in utility.TRADES:
            utility.TRADES[key](m, skin, hue)
        else:
            getattr(works, key)(m, skin, hue)
    elif key.startswith(("bridge", "duct")) and int(key[-2:]) in SPANS:
        crossing.build(m, key)
    elif key in CARTS:
        street.CARTS[key](m)
    elif key in TOPS:
        rooftop.build(m, key)
    elif key in LOFTS:
        loft.build(m, key)
    elif key.startswith("word_"):
        _, host, variant = key.split("_")
        front.lettering(m, host, int(variant), getattr(m, THEMES[host][1]))
    elif key in SHADE_HOSTS:
        host = SHADE_HOSTS[key]
        rain.build(m, UNITS[host][0], host)
    else:
        raise ValueError(key)
    return m
