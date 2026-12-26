"""Street-facing arcades in the original Meridian tower shells."""

from .passages import Lobby, branches
from .plan import FAMILIES
from .source import SURVEY

__all__ = ("Lobby", "branches", "build", "FAMILIES", "SURVEY")


def build(m, path):
    from . import arches, galleries, plaza, source, trading

    source.retain(m, path)
    section = FAMILIES[path.stem]
    plaza.pave(m, section)
    plaza.ceiling(m, section)
    trading.rooms(m, section)
    galleries.galleries(m, section)
    trading.seating(m, section)
    arches.colonnade(m, section)
