"""The two Aspire halls share the same original coordinate system."""
from __future__ import annotations

from .arch import refit
from .details import antennae, ground, terrace
from .navigation import Lobby, ascents, branches, mouths, portals, routes
from .source import DIGEST, KEY, retain
from .terminal import concourse, wing

__all__ = ("KEY", "DIGEST", "Lobby", "build", "routes", "portals", "mouths", "branches", "ascents")


def _public(m):
    for side in (-1., 1.):
        wing(m.moved(side*42., 0., side=side), 71+int(side)*5)
    concourse(m)
    ground(m)


def build(m, path):
    """Build a complete paired host. Pass m.mesh.bays to kit.export."""
    profiles = retain(m, path)
    _public(m)
    refit(m, profiles)
    antennae(m)
    terrace(m)
