"""Two-storey rooms above the working lanes of Meridian."""

from .plan import KEY, NIGHT, KEYS, FOOTPRINT, PITCH, ROOF, ROUTES, DOORS, walk, through


def assemble(m, night):
    from . import (
        walls,
        flights,
        frontage,
        kitchen,
        cabins,
        laundry,
        loft,
        window,
        inlay,
        floatlights,
        ground,
        foyer,
        screen,
    )

    for builder in (
        walls,
        flights,
        frontage,
        kitchen,
        cabins,
        laundry,
        loft,
        window,
        inlay,
        floatlights,
        ground,
        foyer,
        screen,
    ):
        builder.build(m, night)


def build(m):
    assemble(m, False)


def build_night(m):
    assemble(m, True)


def fittings():
    yield "boarding", build
    yield "boarding_night", build_night


__all__ = (
    "KEY",
    "NIGHT",
    "KEYS",
    "FOOTPRINT",
    "PITCH",
    "ROOF",
    "ROUTES",
    "DOORS",
    "walk",
    "through",
    "build",
    "build_night",
    "fittings",
)
