"""The building blocks' own layer over the outpost's toolkit (outpost_kit.py).

Where the outpost, the station and the rest are each one big model made for one place, a BLOCK is a small model made
to be used hundreds of times: a wall panel, a roof tile, a stair, a tank, a lamp. Places are then put together from
blocks by rule (Tools/sites/sitegen.py), drawn by the game as many copies of few meshes, and can be made by the dozen.

* Block space, metres: F, R, U as everywhere. Blocks snap to a grid: M (4 m) across the ground, H (3.6 m) a storey.
    - a WALL block runs along F from -M/2 to +M/2 on the line R = 0 (it is T thick), its outside toward +R, from
      U = 0 up to H; walls that are two cells long run from -M to +M;
    - a FLOOR, ROOF or SLAB tile is centred on its cell, from -M/2 to +M/2 both ways, its walked-on top at U = 0
      (a roof's underside is at U = 0: it sits on top of the storey's walls);
    - an EDGE block (an eave, a parapet, a slab's chamfered edge) lies along F on the line R = 0 like a wall, its
      outside toward +R; a CORNER block has its corner at the origin, the building lying toward -F and -R;
    - a POST stands on a grid node, at the origin;
    - anything else stands with the middle of its footprint at the origin on the ground, its front toward +R
      unless it says otherwise.
* Surfaces are ROLES, not materials: "k_wall" is whatever this building's walls are made of. A PALETTE says what
  each role is for one building or one works (colour, metal, sheen, glow); so one wall block is rusted tin on a
  miner's shack and fresh white paint on a clinic. Glass is the ship's "glass".
* Each block is finished the way the outpost is (bevels, weighted normals, box-projected UVs at 1 unit = 1 m, the
  "Wear" vertex colours) and written out as <id>.glb with <id>_c.glb, the plain solids that are stood on and bumped
  into, alongside. blocks.json lists them all: size, kind, triangles, lamps, places for people, and the palettes.
"""

import outpost_kit as kit

M = 4.0      # the grid across the ground
H = 3.6      # a storey
T = 0.2      # a wall's thickness

# role: (preview colour, a stand-in base colour (linear), metallic, roughness, glow in nits or None, paint 0..1, new)
ROLES = {
    "k_wall": ((0.62, 0.64, 0.64), (0.40, 0.42, 0.43), 0.5, 0.5, None, 1.0, True),      # a building's main cladding
    "k_wall2": ((0.36, 0.40, 0.44), (0.12, 0.14, 0.17), 0.3, 0.55, None, 1.0, True),    # its second: a lower band, panels let in
    "k_inner": ((0.55, 0.55, 0.52), (0.30, 0.30, 0.28), 0.0, 0.7, None, 0.6, True),     # the lining indoors, ceilings
    "k_frame": ((0.22, 0.24, 0.26), (0.06, 0.065, 0.07), 0.8, 0.45, None, 1.0, True),   # structural steel: posts, girts, trusses
    "k_trim": ((0.30, 0.31, 0.33), (0.10, 0.105, 0.11), 0.6, 0.4, None, 1.0, True),     # frames round openings, flashings, copings
    "k_roof": ((0.45, 0.46, 0.46), (0.22, 0.23, 0.23), 0.6, 0.5, None, 0.0, True),      # roofing
    "k_floor": ((0.40, 0.40, 0.39), (0.16, 0.16, 0.15), 0.0, 0.75, None, 0.0, True),    # floors indoors
    "k_base": ((0.52, 0.51, 0.48), (0.28, 0.27, 0.25), 0.0, 0.86, None, 0.0, True),     # plinths, slabs, kerbs: concrete
    "k_base2": ((0.24, 0.24, 0.23), (0.085, 0.085, 0.08), 0.0, 0.92, None, 0.0, True),  # joints, stains, tarmac
    "k_accent": ((0.85, 0.42, 0.08), (0.62, 0.20, 0.02), 0.1, 0.45, None, 1.0, True),   # doors, shutters, stripes: the building's colour
    "k_metal": ((0.52, 0.53, 0.55), (0.56, 0.57, 0.59), 1.0, 0.32, None, 0.0, True),    # bare bright metal: rails, fittings
    "k_dark": ((0.07, 0.07, 0.08), (0.03, 0.03, 0.034), 0.6, 0.5, None, 0.0, True),     # shadow gaps, grilles, rubber, tyres
    "k_tank": ((0.70, 0.70, 0.66), (0.50, 0.50, 0.46), 0.3, 0.5, None, 1.0, True),      # vessels and machinery
    "k_pipe": ((0.50, 0.44, 0.30), (0.28, 0.21, 0.09), 0.5, 0.5, None, 1.0, True),      # pipework
    "k_fabric": ((0.74, 0.31, 0.12), (0.50, 0.16, 0.05), 0.0, 0.92, None, 0.0, True),   # awnings, tarpaulins
    "k_wood": ((0.52, 0.35, 0.19), (0.30, 0.17, 0.08), 0.0, 0.76, None, 0.0, True),
    "k_paint": ((0.88, 0.87, 0.82), (0.68, 0.67, 0.62), 0.0, 0.62, None, 0.0, True),    # markings on the ground
    "k_hazard": ((0.92, 0.72, 0.05), (0.80, 0.56, 0.02), 0.0, 0.5, None, 1.0, True),
    "k_plant": ((0.14, 0.44, 0.10), (0.05, 0.17, 0.03), 0.0, 0.7, None, 0.0, True),
    "k_soil": ((0.24, 0.17, 0.11), (0.09, 0.055, 0.03), 0.0, 0.95, None, 0.0, True),
    "k_stock": ((0.42, 0.34, 0.25), (0.20, 0.14, 0.09), 0.0, 0.9, None, 0.0, True),     # what is heaped, binned and stacked: ore, goods
    # Glows (nits: the camera is exposed for daylight).
    "k_lamp": ((1.0, 0.95, 0.82), (0.9, 0.9, 0.9), 0.0, 0.5, (30000.0, 26000.0, 19000.0), 0.0, True),
    "k_panel": ((0.92, 0.94, 1.0), (0.5, 0.5, 0.5), 0.0, 0.5, (4200.0, 4400.0, 4800.0), 0.0, True),         # a wide field of light: a ceiling's, a canopy's
    "k_window": ((0.95, 0.80, 0.50), (0.3, 0.25, 0.15), 0.0, 0.4, (2600.0, 2000.0, 1100.0), 0.0, True),   # a lit room behind glass
    "k_sign": ((0.10, 0.85, 0.90), (0.0, 0.0, 0.0), 0.0, 0.3, (800.0, 9000.0, 10000.0), 0.0, True),      # lit signs: the place's colour
    "k_beacon": ((1.0, 0.10, 0.05), (0.4, 0.0, 0.0), 0.0, 0.5, (60000.0, 900.0, 300.0), 0.0, True),
    "k_flame": ((1.0, 0.60, 0.15), (0.0, 0.0, 0.0), 0.0, 0.5, (60000.0, 22000.0, 3000.0), 0.0, True),      # the glow of what a works holds
    "k_plasma": ((0.45, 0.75, 1.0), (0.0, 0.0, 0.0), 0.0, 0.5, (40000.0, 110000.0, 240000.0), 0.0, True),   # beams, fields, plasma
}

for _name, _entry in ROLES.items():
    if _name not in kit.SURFACES:
        kit.SURFACES[_name] = _entry
        kit.SLOTS.append(_name)

BLOCKS = {}   # id -> {"build": function, "family", "kind", "cells", "tags", "note"}
WALKS = []    # for the block being built: ways on foot it brings with it (each a run of points in block space)


def note_walk(points):
    """A way on foot that comes with a block: round the end of a counter to where its keeper stands, say. Three points
    or more, on the floor (or 3D points for stairs); the place the block is put in joins it to its own walks."""
    WALKS.append([[round(p[0], 3), round(p[1], 3), round(p[2], 3) if len(p) > 2 else 0.0] for p in points])


def block(family, kind, cells=1, tags=(), note=""):
    """Registers a block's builder. family: who uses it ("hab", "plaza", "tower", "deck", "any", "works", "ground", "prop", "room").
    kind: how it is placed ("wall", "tile", "edge", "corner", "post", "free"). cells: how many grid cells long."""
    def register(function):
        BLOCKS[function.__name__] = {"build": function, "family": family, "kind": kind, "cells": cells, "tags": list(tags), "note": note or (function.__doc__ or "").strip().split("\n")[0]}
        return function
    return register


def reset():
    """Before each block: nothing left over from the last."""
    kit.BUCKETS.clear()
    kit.TALLY.clear()
    kit.COLLIDERS.clear()
    kit.LIGHTS.clear()
    kit.NPC_SPOTS.clear()
    kit.SLABS.clear()
    WALKS.clear()
    kit.Context.matrix = kit.Matrix.Identity(4)
    kit.Context.mirror = False
    kit.Context.section = "misc"
