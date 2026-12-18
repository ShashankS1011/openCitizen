"""A curved compressor house built over the existing truss centres."""

from . import apron, wall, barrel
from .craft import paints


def build(m):
    p = paints(m, "vault")
    wall.build(m, p)
    apron.build(m, p)
    barrel.build(m, p)
