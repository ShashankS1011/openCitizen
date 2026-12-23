"""A public arcade beneath the retained corporate ziggurat."""

from . import arcade, arches, exhibits, feet, furniture, halls, lantern, mantle, shaft
from .routes import Lobby, branches, desk_rays, portals

__all__ = ["Lobby", "branches", "build", "portals", "desk_rays"]


def build(m, path):
    shaft.retain(m, path)
    for support in shaft.supports(m):
        feet.fit(*support)
    for face in shaft.wings(m):
        mantle.face(*face)
    arcade.foundation(m)
    for q, i in arcade.sides(m):
        arcade.wing(q, i)
        arches.portal(q)
        arches.vault(q)
        chamber = halls.room(q, i)
        furniture.lounges(q, chamber, i)
        exhibits.exhibit(chamber, i)
    lantern.rotunda(m)
    lantern.iris(m)
