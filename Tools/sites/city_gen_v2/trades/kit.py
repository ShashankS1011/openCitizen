"""Build a complete fitted room in the common front-pivot frame."""

from importlib import import_module
from .catalogue import PREFIX, UNITS
from .materials import Shop


def build(key):
    name = key.removeprefix(PREFIX)
    if name not in UNITS:
        raise ValueError("Unknown trade " + name)
    room = Shop(name)
    if room.width:
        from . import interior, heads

        interior.build(room)
        heads.reveal(room)
        import_module("." + name, __package__).fit(room)
    else:
        from . import services

        services.fit(room)
    return room.m
