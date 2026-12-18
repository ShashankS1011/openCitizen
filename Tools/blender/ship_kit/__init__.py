"""Modular Blender Ship Kit for SpaceGame (Pillar 1).

Provides shared aerospace geometry primitives, Star Citizen-grade surface detailing
(flush seams, recessed louvers, livery stripes — NO raised blocky armor tiles!),
exterior hardware modules, and walk-in spacecraft interior rooms & consoles.

Submodules:
  - ship_kit.geom     : Ship-space coordinates, buckets, bevel/wear/UV/GLB pipeline & primitives
  - ship_kit.exterior : Thrusters, intakes, RCS vernier pods, turrets, pylons, landing gear & ramp
  - ship_kit.interior : Cockpit seat/HOTAS/3-MFD binnacle, bulkheads, deck trenches, lockers,
                        engineering manifolds, bunks, mess, armory, reactor, blast doors & lifts
"""

from . import exterior, geom, interior

__all__ = ["geom", "exterior", "interior"]
