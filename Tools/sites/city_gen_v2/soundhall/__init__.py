"""Calyx, a two-deck supper club and concert hall in Meridian.

The shell is centred on its front sill. The placement origin sits directly
on the lower pavement. Model and aisle coordinates are right-handed metres.
"""

from .plan import DOORS, ROUTES, FOOTPRINT, KEY, PITCH, ROOF, walk


def build(m):
    """Append the complete visual, low-cost body and lit surfaces to a Fit."""
    from . import (
        fabric,
        entrances,
        balcony,
        switchback,
        auditorium,
        crown,
        kitchen,
        gallery,
        lounge,
        acoustics,
    )

    for unit in (
        fabric,
        entrances,
        balcony,
        switchback,
        auditorium,
        crown,
        kitchen,
        gallery,
        lounge,
        acoustics,
    ):
        unit.build(m)


__all__ = ("DOORS", "ROUTES", "FOOTPRINT", "KEY", "PITCH", "ROOF", "walk", "build")
