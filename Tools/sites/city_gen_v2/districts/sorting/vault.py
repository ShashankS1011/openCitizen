"""A curved compressor house built over the existing truss centres."""

from . import apron, wall, barrel
from .craft import paints


def build(m, *, omit_corners=(), openings=()):
    p = paints(m, "vault")
    wall.build(m, p, omit_corners=omit_corners, openings=openings)
    apron.build(m, p)
    barrel.build(m, p)
