"""SpaceGame Pillar 2A — Modular Location Architectural Kit (Tier 0 PBR + Tier 1 Atomic Parts).

Snap grid:
  - GRID_M = 4.0 m horizontal module (X, Y)
  - GRID_H = 3.6 m floor-to-floor storey height (Z)
  - WALL_T = 0.28 m standard wall bay thickness

Coordinate convention (Blender / glTF meters, right-handed):
  - +X: right (wall width runs X in [-2.0, +2.0])
  - +Y: front / exterior normal (wall bays centered on Y = 0, facing +Y)
  - +Z: up (storey runs Z in [0.0, 3.6]; foundation plinths extend Z <= 0.0)
"""

from .geom import (
    GRID_M,
    GRID_H,
    WALL_T,
    KitBuilder,
    MATERIAL_SPECS,
    load_trim_bands,
    ensure_material,
    clear_scene,
)

__all__ = [
    "GRID_M",
    "GRID_H",
    "WALL_T",
    "KitBuilder",
    "MATERIAL_SPECS",
    "load_trim_bands",
    "ensure_material",
    "clear_scene",
]
