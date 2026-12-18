"""Generate one occupied premise at its own front pivot."""

from importlib import import_module
from .catalogue import PREFIX, UNITS
from .shop import Room


def build(key):
    name = key.removeprefix(PREFIX)
    if name not in UNITS:
        raise ValueError("Unknown premise " + name)
    shop = Room(name)
    shop.make()
    import_module("." + name, __package__).fit(shop)
    return shop.m
