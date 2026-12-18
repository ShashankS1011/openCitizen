#!/usr/bin/env python3
"""Puts places together from the building blocks (Tools/blender/blocks_kit.py, blocks_parts.py).

    python3 Tools/sites/sitegen.py [--out DIR] [--only name,name] [--blocks DIR]

A place is not modelled: it is LAID OUT, by a template written by hand for a kind of place (a mining camp, a trade
post, a refinery), which says what stands where in broad strokes and leaves the particulars to dice thrown from the
place's own seed. So one template gives any number of places that are plainly of a kind and each its own: more or
fewer buildings, of other sizes, in other colours, with other things on their roofs and in their yards. How rich the
place is (wealth 0 to 3) chooses its architecture, its colours and its dressing.

Each place is written as <name>.json: every block it is made of (which block, in which palette, where, turned how),
and everything the game needs to bring it to life, in the same form the hand-built places' reports have: landing pads,
the approach, lamps, where people stand and sit, the walks between, what can be gone into.

Space: metres, F forward (north), R right (east), U up; the ground is U = 0. Blocks snap to a grid of 4 m; a storey is
3.6 m. A block's yaw is in degrees about U, turning its own F toward R.

    python3 Tools/sites/sitegen.py [--out folder] [--blocks folder] [--only name,name] [--batch kind:count[:wealth]]

Without --batch the twelve trial places are written; with it, a run of generated places of one kind (gen_<kind>_NNN),
each with a name and a seed of its own.
"""

import contextlib
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(HERE))
M = 4.0
H = 3.6
G = 0.06     # the top of all paving, above the natural ground

# ----------------------------------------------------------------------------------------------
# Palettes: what each role is made of, for one building or one works. Colours are linear.
# Only what differs from the roles' stand-ins (blocks.json) is given.
# ----------------------------------------------------------------------------------------------

def surf(colour, metallic=None, roughness=None, glow=None, paint=None):
    out = {"base_color": list(colour)}
    if metallic is not None:
        out["metallic"] = metallic
    if roughness is not None:
        out["roughness"] = roughness
    if glow is not None:
        out["glow_nits"] = list(glow)
    if paint is not None:
        out["paint"] = paint
    return out


CYAN = (800.0, 9000.0, 10000.0)
AMBER = (11000.0, 5200.0, 600.0)
GREEN = (900.0, 9500.0, 2400.0)
MAGENTA = (9500.0, 1200.0, 6000.0)
WHITE = (7000.0, 7400.0, 8000.0)

PALETTES = {
    # --- frontier prefab: worn to fresh ---
    "hab_dust": {"k_wall": surf((0.33, 0.27, 0.19), 0.2, 0.7), "k_wall2": surf((0.10, 0.085, 0.07), 0.3, 0.7), "k_frame": surf((0.07, 0.06, 0.05), 0.6, 0.6),
                 "k_trim": surf((0.13, 0.11, 0.09), 0.5, 0.55), "k_accent": surf((0.42, 0.14, 0.03), 0.1, 0.6), "k_sign": surf((0, 0, 0), glow=AMBER),
                 "k_roof": surf((0.20, 0.17, 0.13), 0.3, 0.7), "k_tank": surf((0.30, 0.26, 0.20), 0.3, 0.6)},
    "hab_rust": {"k_wall": surf((0.26, 0.13, 0.07), 0.3, 0.75), "k_wall2": surf((0.07, 0.06, 0.055), 0.4, 0.7), "k_frame": surf((0.05, 0.045, 0.04), 0.7, 0.6),
                 "k_trim": surf((0.10, 0.09, 0.08), 0.6, 0.55), "k_accent": surf((0.05, 0.18, 0.19), 0.1, 0.6), "k_sign": surf((0, 0, 0), glow=GREEN),
                 "k_roof": surf((0.15, 0.09, 0.06), 0.4, 0.7), "k_tank": surf((0.24, 0.20, 0.16), 0.4, 0.6)},
    "hab_grey": {"k_wall": surf((0.40, 0.42, 0.43), 0.4, 0.5), "k_wall2": surf((0.09, 0.10, 0.12), 0.4, 0.55), "k_accent": surf((0.62, 0.20, 0.02), 0.1, 0.45),
                 "k_sign": surf((0, 0, 0), glow=CYAN)},
    "hab_white": {"k_wall": surf((0.62, 0.63, 0.62), 0.2, 0.45), "k_wall2": surf((0.12, 0.14, 0.17), 0.4, 0.5), "k_frame": surf((0.08, 0.09, 0.10), 0.7, 0.45),
                  "k_accent": surf((0.04, 0.16, 0.45), 0.1, 0.4), "k_sign": surf((0, 0, 0), glow=CYAN), "k_roof": surf((0.45, 0.46, 0.46), 0.3, 0.5)},
    "hab_teal": {"k_wall": surf((0.06, 0.20, 0.21), 0.2, 0.5), "k_wall2": surf((0.05, 0.06, 0.07), 0.4, 0.55), "k_accent": surf((0.70, 0.45, 0.03), 0.1, 0.45),
                 "k_sign": surf((0, 0, 0), glow=AMBER), "k_roof": surf((0.16, 0.20, 0.21), 0.3, 0.55)},
    "hab_olive": {"k_wall": surf((0.17, 0.20, 0.11), 0.2, 0.6), "k_wall2": surf((0.06, 0.065, 0.05), 0.4, 0.6), "k_accent": surf((0.55, 0.42, 0.08), 0.1, 0.5),
                  "k_sign": surf((0, 0, 0), glow=GREEN)},
    # --- the port's own architecture ---
    "plaza_sand": {"k_wall": surf((0.50, 0.44, 0.33), 0.0, 0.6), "k_wall2": surf((0.10, 0.09, 0.075), 0.3, 0.5), "k_trim": surf((0.07, 0.06, 0.05), 0.7, 0.4),
                   "k_accent": surf((0.03, 0.22, 0.24), 0.2, 0.4), "k_sign": surf((0, 0, 0), glow=CYAN), "k_roof": surf((0.36, 0.33, 0.27), 0.0, 0.7)},
    "plaza_slate": {"k_wall": surf((0.17, 0.19, 0.22), 0.3, 0.45), "k_wall2": surf((0.04, 0.045, 0.05), 0.5, 0.45), "k_trim": surf((0.03, 0.033, 0.036), 0.8, 0.35),
                    "k_accent": surf((0.62, 0.20, 0.02), 0.2, 0.4), "k_sign": surf((0, 0, 0), glow=AMBER), "k_roof": surf((0.12, 0.13, 0.14), 0.3, 0.6)},
    "plaza_white": {"k_wall": surf((0.68, 0.68, 0.66), 0.1, 0.4), "k_wall2": surf((0.16, 0.17, 0.19), 0.4, 0.45), "k_trim": surf((0.42, 0.42, 0.43), 1.0, 0.3),
                    "k_accent": surf((0.04, 0.12, 0.42), 0.2, 0.35), "k_sign": surf((0, 0, 0), glow=WHITE), "k_roof": surf((0.52, 0.52, 0.50), 0.1, 0.5)},
    "plaza_bronze": {"k_wall": surf((0.23, 0.17, 0.11), 0.6, 0.4), "k_wall2": surf((0.045, 0.04, 0.035), 0.5, 0.45), "k_trim": surf((0.50, 0.34, 0.10), 1.0, 0.3),
                     "k_accent": surf((0.02, 0.12, 0.07), 0.2, 0.35), "k_sign": surf((0, 0, 0), glow=(10000.0, 7000.0, 2200.0)), "k_roof": surf((0.14, 0.11, 0.08), 0.4, 0.5)},
    # --- plant ---
    "works_grey": {"k_tank": surf((0.46, 0.47, 0.46), 0.4, 0.5), "k_accent": surf((0.62, 0.20, 0.02), 0.1, 0.45), "k_sign": surf((0, 0, 0), glow=CYAN)},
    "works_ochre": {"k_tank": surf((0.40, 0.28, 0.10), 0.3, 0.55), "k_pipe": surf((0.20, 0.20, 0.20), 0.6, 0.5), "k_accent": surf((0.45, 0.06, 0.03), 0.1, 0.5),
                    "k_wall": surf((0.36, 0.30, 0.20), 0.3, 0.6), "k_sign": surf((0, 0, 0), glow=AMBER)},
    "works_green": {"k_tank": surf((0.14, 0.24, 0.17), 0.3, 0.5), "k_pipe": surf((0.46, 0.46, 0.42), 0.6, 0.45), "k_accent": surf((0.70, 0.50, 0.03), 0.1, 0.45),
                    "k_wall": surf((0.22, 0.30, 0.24), 0.3, 0.55), "k_sign": surf((0, 0, 0), glow=GREEN)},
    "works_rust": {"k_tank": surf((0.24, 0.12, 0.06), 0.4, 0.75), "k_frame": surf((0.07, 0.05, 0.04), 0.6, 0.7), "k_pipe": surf((0.16, 0.10, 0.06), 0.5, 0.7),
                   "k_accent": surf((0.40, 0.30, 0.05), 0.1, 0.6), "k_wall": surf((0.22, 0.16, 0.11), 0.3, 0.7), "k_wall2": surf((0.07, 0.06, 0.05), 0.4, 0.7), "k_sign": surf((0, 0, 0), glow=AMBER)},
    "works_white": {"k_tank": surf((0.66, 0.67, 0.66), 0.2, 0.4), "k_pipe": surf((0.30, 0.32, 0.36), 0.7, 0.4), "k_accent": surf((0.04, 0.16, 0.45), 0.1, 0.4),
                    "k_wall": surf((0.56, 0.57, 0.56), 0.2, 0.45), "k_sign": surf((0, 0, 0), glow=CYAN)},
    # --- the ground, and what stands in the street ---
    # (Paving lies flat under the sun, the brightest thing in any view: it is kept well down.)
    "ground": {"k_base": surf((0.058, 0.058, 0.056), 0.0, 0.85), "k_base2": surf((0.022, 0.022, 0.022), 0.0, 0.9)},
    "ground_worn": {"k_base": surf((0.05, 0.045, 0.038), 0.0, 0.9), "k_base2": surf((0.02, 0.019, 0.017), 0.0, 0.95)},
    "ground_fine": {"k_base": surf((0.08, 0.08, 0.078), 0.0, 0.6), "k_base2": surf((0.028, 0.028, 0.028), 0.0, 0.8), "k_sign": surf((0, 0, 0), glow=WHITE)},
    "street": {"k_wall": surf((0.40, 0.42, 0.43), 0.4, 0.5), "k_sign": surf((0, 0, 0), glow=CYAN)},
    "street_worn": {"k_wall": surf((0.28, 0.24, 0.18), 0.3, 0.7), "k_wall2": surf((0.08, 0.07, 0.06), 0.4, 0.7), "k_frame": surf((0.06, 0.05, 0.045), 0.6, 0.6),
                    "k_tank": surf((0.26, 0.20, 0.14), 0.3, 0.65), "k_accent": surf((0.40, 0.13, 0.03), 0.1, 0.6), "k_sign": surf((0, 0, 0), glow=AMBER)},
    "street_fine": {"k_wall": surf((0.62, 0.62, 0.60), 0.2, 0.4), "k_wall2": surf((0.14, 0.15, 0.17), 0.4, 0.45), "k_sign": surf((0, 0, 0), glow=WHITE)},
    # --- monumental towers and orbital station hulls ---
    "tower_obsidian": {"k_wall": surf((0.14, 0.16, 0.20), 0.5, 0.35), "k_wall2": surf((0.04, 0.045, 0.055), 0.6, 0.4), "k_frame": surf((0.03, 0.035, 0.04), 0.85, 0.32),
                       "k_trim": surf((0.26, 0.28, 0.32), 0.9, 0.28), "k_accent": surf((0.04, 0.28, 0.34), 0.3, 0.35), "k_sign": surf((0, 0, 0), glow=CYAN), "k_roof": surf((0.10, 0.11, 0.13), 0.4, 0.5)},
    "tower_ivory": {"k_wall": surf((0.64, 0.62, 0.58), 0.15, 0.38), "k_wall2": surf((0.15, 0.15, 0.16), 0.45, 0.45), "k_frame": surf((0.12, 0.13, 0.15), 0.75, 0.36),
                    "k_trim": surf((0.46, 0.44, 0.40), 0.8, 0.32), "k_accent": surf((0.62, 0.36, 0.06), 0.3, 0.38), "k_sign": surf((0, 0, 0), glow=AMBER), "k_roof": surf((0.42, 0.41, 0.38), 0.2, 0.5)},
    "tower_cobalt": {"k_wall": surf((0.22, 0.28, 0.36), 0.35, 0.40), "k_wall2": surf((0.05, 0.07, 0.10), 0.55, 0.45), "k_frame": surf((0.05, 0.06, 0.08), 0.8, 0.35),
                     "k_trim": surf((0.40, 0.43, 0.48), 0.9, 0.30), "k_accent": surf((0.08, 0.22, 0.55), 0.25, 0.35), "k_sign": surf((0, 0, 0), glow=WHITE), "k_roof": surf((0.16, 0.19, 0.24), 0.3, 0.5)},
    "station_hull": {"k_wall": surf((0.34, 0.36, 0.39), 0.55, 0.42), "k_wall2": surf((0.09, 0.10, 0.12), 0.6, 0.45), "k_frame": surf((0.06, 0.065, 0.075), 0.85, 0.38),
                     "k_trim": surf((0.22, 0.24, 0.27), 0.75, 0.35), "k_accent": surf((0.62, 0.24, 0.04), 0.2, 0.42), "k_sign": surf((0, 0, 0), glow=CYAN), "k_roof": surf((0.20, 0.22, 0.24), 0.5, 0.48)},
}

# By how rich the place is: which architecture its buildings are (the chance each is "plaza"), and what colours.
WEALTH = [
    {"plaza": 0.0, "hab": ["hab_rust", "hab_dust", "hab_dust"], "plaza_set": ["plaza_slate"], "tower_set": ["tower_obsidian"], "works": ["works_rust", "works_ochre"], "ground": "ground_worn", "street": "street_worn"},
    {"plaza": 0.0, "hab": ["hab_grey", "hab_teal", "hab_olive", "hab_dust"], "plaza_set": ["plaza_slate"], "tower_set": ["tower_obsidian", "tower_cobalt"], "works": ["works_grey", "works_ochre", "works_green"], "ground": "ground", "street": "street"},
    {"plaza": 0.45, "hab": ["hab_grey", "hab_white", "hab_teal"], "plaza_set": ["plaza_sand", "plaza_slate"], "tower_set": ["tower_obsidian", "tower_cobalt", "tower_ivory"], "works": ["works_grey", "works_green", "works_white"], "ground": "ground", "street": "street"},
    {"plaza": 0.9, "hab": ["hab_white"], "plaza_set": ["plaza_white", "plaza_bronze", "plaza_sand"], "tower_set": ["tower_ivory", "tower_obsidian", "tower_cobalt"], "works": ["works_white", "works_grey"], "ground": "ground_fine", "street": "street_fine"},
]

FAMILY = {
    "hab": {"solid": ["hab_wall", "hab_wall", "hab_wall_tech", "hab_wall_vent"], "window": "hab_wall_port", "window_open": "hab_wall_port_open",
            "door": "hab_wall_door", "door_shut": "hab_wall_door_shut", "front": "hab_wall_front", "garage": "hab_wall_bay", "post": "hab_rib",
            "corner": "hab_corner", "roof": "hab_roof", "roof_edge": "hab_cap", "roof_corner": "hab_cap_corner", "awning": "hab_canopy", "roof_top": 0.23},
    "plaza": {"solid": ["plaza_wall", "plaza_wall", "plaza_wall_fins"], "window": "plaza_wall_slits", "window_open": "plaza_wall_glazed",
              "door": "plaza_wall_door", "door_shut": "plaza_wall_door_shut", "front": "plaza_wall_front", "garage": "plaza_wall_bay", "post": "plaza_pier",
              "corner": "plaza_corner", "roof": "plaza_roof", "roof_edge": "plaza_parapet", "roof_corner": "plaza_parapet_corner", "awning": "plaza_canopy", "roof_top": 0.25},
    "tower": {"solid": ["tower_wall", "tower_wall_fins"], "window": "tower_wall_glazed", "window_open": "tower_lobby_wall",
              "door": "tower_lobby_door", "door_shut": "plaza_wall_door_shut", "front": "tower_lobby_wall", "garage": "plaza_wall_bay", "post": "tower_buttress",
              "corner": "tower_corner", "roof": "plaza_roof", "roof_edge": "tower_crown", "roof_corner": "tower_crown_corner", "awning": "plaza_canopy", "roof_top": 0.25},
}

# A side of a building: the way it faces (f, r), and the yaw that turns a wall block's outside that way.
SIDES = {"n": ((1.0, 0.0), -90.0), "s": ((-1.0, 0.0), 90.0), "e": ((0.0, 1.0), 0.0), "w": ((0.0, -1.0), 180.0)}
OPPOSITE = {"n": "s", "s": "n", "e": "w", "w": "e"}
# What a building of each use shows the street, and what it is fitted out with: against its back wall, down its
# flanks, and out on its floor. The plain list is a poor place's (wealth 0 and 1), the fine a rich one's.
USES = {
    "bar": {"front": "front", "sign": True,
            "plain": {"back": ["bar_counter"], "flank": ["vending", "terminal", "lockers"], "floor": ["table_set", "table_set", "cargo_cases"]},
            "fine": {"back": ["bar_counter"], "flank": ["lounge", "wall_screen", "lounge", "display_case"], "floor": ["holo_table", "table_set", "pillar_light"]}},
    "shop": {"front": "front", "sign": True,
             "plain": {"back": ["shop_counter"], "flank": ["shelving", "vending", "shelving"], "floor": ["cargo_cases", "canisters"]},
             "fine": {"back": ["shop_counter"], "flank": ["display_case", "wall_screen", "shelving", "display_case"], "floor": ["display_case", "pillar_light"]}},
    "office": {"front": "window", "sign": False,
               "plain": {"back": ["desk"], "flank": ["terminal", "lockers", "vending"], "floor": []},
               "fine": {"back": ["reception"], "flank": ["lounge", "wall_screen", "terminal", "display_case"], "floor": ["holo_table", "pillar_light"]}},
    "workshop": {"front": "garage", "sign": True,
                 "plain": {"back": ["workbench"], "flank": ["shelving", "lockers"], "floor": ["cargo_cases", "canisters"]},
                 "fine": {"back": ["workbench"], "flank": ["shelving", "terminal"], "floor": ["cargo_cases"]}},
    "warehouse": {"front": "garage", "sign": False,
                  "plain": {"back": ["shelving", "shelving", "shelving"], "flank": ["shelving", "shelving"], "floor": ["cargo_cases", "cargo_cases", "canisters"]},
                  "fine": {"back": ["shelving", "shelving", "shelving"], "flank": ["shelving", "terminal"], "floor": ["cargo_cases", "cargo_cases"]}},
    "hab": {"front": "window", "sign": False,
            "plain": {"back": ["bunks", "bunks"], "flank": ["lockers", "galley", "vending"], "floor": ["table_set"]},
            "fine": {"back": ["bunks"], "flank": ["lounge", "galley", "wall_screen"], "floor": ["table_set"]}},
    "control": {"front": "window", "sign": False,
                "plain": {"back": ["desk", "terminal"], "flank": ["terminal", "shelving"], "floor": []},
                "fine": {"back": ["desk", "terminal"], "flank": ["terminal", "wall_screen", "terminal"], "floor": ["holo_table"]}},
    "clinic": {"front": "window", "sign": True,
               "plain": {"back": ["med_bed", "desk"], "flank": ["lockers", "shelving"], "floor": []},
               "fine": {"back": ["med_bed", "med_bed"], "flank": ["reception", "wall_screen", "terminal"], "floor": []}},
    "canteen": {"front": "front", "sign": True,
                "plain": {"back": ["galley", "galley"], "flank": ["vending", "lockers", "vending"], "floor": ["table_set", "table_set", "table_set", "table_set"]},
                "fine": {"back": ["galley", "bar_counter"], "flank": ["lounge", "wall_screen"], "floor": ["table_set", "table_set", "table_set"]}},
}


def turn(yaw, lf, lr):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return lf * c - lr * s, lf * s + lr * c


class Site:
    def __init__(self, name, title, seed, catalogue, wealth, kind):
        self.name, self.title, self.seed, self.wealth, self.kind = name, title, seed, wealth, kind
        self.cat = catalogue["blocks"]
        self.rng = random.Random(seed)
        self.look = WEALTH[wealth]
        self.instances = []
        self.lights = []
        self.spots = []
        self.paths = []
        self.pads = []
        self.paved = {}          # cell (i, j) -> palette
        self.yard_cells = set()  # cells paved with dark industrial yard_tile
        self.in_orbit = False
        self.enterable = {}
        self.player_spots = {}
        self.views = []
        self.inside = []         # a view indoors for the first building of each use
        self.approach = None
        self.notes = []
        self.squares = []
        self.plan = {"pad": "south", "works": "ahead"}
        self.marks = {}

    # --- putting blocks down ---

    def put(self, block, f, r, u=0.0, yaw=0.0, palette=None):
        if block not in self.cat:
            raise KeyError(f"no block called {block}")
        palette = palette or self.look["street"]
        self.instances.append({"block": block, "palette": palette, "at": [round(f, 3), round(r, 3), round(u, 3)], "yaw": round(yaw % 360.0, 2)})
        entry = self.cat[block]
        for light in entry["lights"]:
            lf, lr = turn(yaw, light["point"][0], light["point"][1])
            self.lights.append({"kind": light["kind"], "point": [round(f + lf, 3), round(r + lr, 3), round(u + light["point"][2], 3)], "colour": light["colour"],
                                "lumens_suggested": light["lumens_suggested"], "radius_m": light["radius_m"]})
        for walk in entry.get("walks", []):
            points = []
            for point in walk:
                lf, lr = turn(yaw, point[0], point[1])
                lu = point[2] if len(point) > 2 else 0.0
                points.append([round(f + lf, 3), round(r + lr, 3), round(u + lu, 3)])
            self.paths.append({"name": f"at_{block}_{len(self.paths)}", "closed": False, "points": points})
        for spot in entry["spots"]:
            lf, lr = turn(yaw, spot["point"][0], spot["point"][1])
            ff, fr = turn(yaw, spot["facing"][0], spot["facing"][1])
            self.spots.append({"role": spot["role"], "point": [round(f + lf, 3), round(r + lr, 3), round(u + spot["point"][2], 3)],
                               "facing": [round(ff, 3), round(fr, 3), 0.0], "pose": spot["pose"], "note": spot["note"]})

    @contextlib.contextmanager
    def turned(self, pivot, to, quarter):
        """Everything put down inside is afterwards turned `quarter` quarter-turns about `pivot` (its F toward R) and
        moved so that the pivot lies at `to`: a part of a place written to lie one way, laid another. (Both points
        on the grid, so paving stays on it.)"""
        before = (len(self.instances), len(self.lights), len(self.spots), len(self.paths), len(self.pads), set(self.paved), set(self.enterable), len(self.inside),
                  set(self.player_spots), set(self.marks), set(self.yard_cells))
        yield
        q = quarter % 4

        def way(v):
            f, r = v[0], v[1]
            for _ in range(q):
                f, r = -r, f
            return [round(f, 3), round(r, 3)] + list(v[2:])

        def point(p):
            moved = way([p[0] - pivot[0], p[1] - pivot[1]])
            return [round(to[0] + moved[0], 3), round(to[1] + moved[1], 3)] + list(p[2:])

        for instance in self.instances[before[0]:]:
            instance["at"] = point(instance["at"])
            instance["yaw"] = round((instance["yaw"] + 90.0 * q) % 360.0, 2)
        for light in self.lights[before[1]:]:
            light["point"] = point(light["point"])
        for spot in self.spots[before[2]:]:
            spot["point"] = point(spot["point"])
            spot["facing"] = way(spot["facing"])
        for path in self.paths[before[3]:]:
            path["points"] = [point(each) for each in path["points"]]
        for pad in self.pads[before[4]:]:
            pad["centre"], pad["nose"], pad["ramp_foot"] = point(pad["centre"]), way(pad["nose"]), point(pad["ramp_foot"])
        fresh = {cell: self.paved.pop(cell) for cell in list(self.paved) if cell not in before[5]}
        fresh_yard = {cell for cell in list(self.yard_cells) if cell not in before[10]}
        self.yard_cells -= fresh_yard
        for (i, j), palette in fresh.items():
            middle = point([(i + 0.5) * M, (j + 0.5) * M])
            ncell = (int(math.floor(middle[0] / M)), int(math.floor(middle[1] / M)))
            self.paved.setdefault(ncell, palette)
            if (i, j) in fresh_yard:
                self.yard_cells.add(ncell)
        for name in self.enterable:
            if name in before[6]:
                continue
            room = self.enterable[name]
            a, b = point([room["f"][0], room["r"][0]]), point([room["f"][1], room["r"][1]])
            room["f"], room["r"] = sorted((a[0], b[0])), sorted((a[1], b[1]))
            room["front"] = "nesw"[("nesw".index(room["front"]) + q) % 4]
        for view in self.inside[before[7]:]:
            view["eye"], view["target"] = point(view["eye"]), point(view["target"])
        for name in self.player_spots:
            if name not in before[8]:
                self.player_spots[name]["point"] = point(self.player_spots[name]["point"])
                self.player_spots[name]["facing"] = way(self.player_spots[name]["facing"])
        for name in self.marks:
            if name not in before[9]:
                self.marks[name] = point(self.marks[name])

    def spot(self, role, f, r, facing, pose="stand", note="", u=G):
        length = math.hypot(facing[0], facing[1]) or 1.0
        self.spots.append({"role": role, "point": [round(f, 3), round(r, 3), round(u, 3)], "facing": [round(facing[0] / length, 3), round(facing[1] / length, 3), 0.0], "pose": pose, "note": note})

    def pave(self, i0, i1, j0, j1, palette=None, yard=False):
        """Paving over the cells i0..i1-1 by j0..j1-1. Set yard=True for industrial yard_tile."""
        for i in range(i0, i1):
            for j in range(j0, j1):
                self.paved.setdefault((i, j), palette or self.look["ground"])
                if yard:
                    self.yard_cells.add((i, j))

    def finish_paving(self):
        for (i, j), palette in sorted(self.paved.items()):
            f, r = (i + 0.5) * M, (j + 0.5) * M
            tile = "yard_tile" if (i, j) in self.yard_cells else "slab_tile"
            self.put(tile, f, r, G, 0.0, palette)
            for side, (di, dj) in (("n", (1, 0)), ("s", (-1, 0)), ("e", (0, 1)), ("w", (0, -1))):
                if (i + di, j + dj) not in self.paved:
                    way, yaw = SIDES[side]
                    self.put("slab_edge", f + way[0] * M / 2, r + way[1] * M / 2, G, yaw, palette)
            for (di, dj), yaw in (((1, 1), 0.0), ((-1, 1), 90.0), ((-1, -1), 180.0), ((1, -1), -90.0)):
                if (i + di, j) not in self.paved and (i, j + dj) not in self.paved:
                    self.put("slab_corner", f + di * M / 2, r + dj * M / 2, G, yaw, palette)

    # --- a building ---

    def building(self, name, i0, j0, ni, nj, front, use, storeys=1, family=None, palette=None, enter=True, dress=True, base=None, crown=False,
                 vault=False, cantilever=False, chamfer=False, allow_enter=False):
        """A building over the cells i0..i0+ni-1 by j0..j0+nj-1, its front toward `front` (n, s, e or w).
        Returns where its door is: the point on the ground just outside it, and the point inside.
        `crown` gives it one more storey over part of it, set back from its front (and from one end, if it is long):
        a terrace before it. `base` is the height it stands at (for crowns or elevated terraces)."""
        rng = self.rng
        if family is None:
            plaza_chance = self.look["plaza"] if use not in ("workshop", "warehouse") else (0.35 if self.wealth >= 2 else 0.0)
            family = "plaza" if rng.random() < plaza_chance else "hab"
        fam = FAMILY[family]
        if palette is None:
            palette = rng.choice(self.look["hab"] if family == "hab" else self.look["tower_set"] if family == "tower" else self.look["plaza_set"])
        raised = base is not None
        if not raised:
            self.pave(i0, i0 + ni, j0, j0 + nj)
            base = G
        elif not allow_enter:
            enter = False
        f0, f1, r0, r1 = i0 * M, (i0 + ni) * M, j0 * M, (j0 + nj) * M
        use_chamfer = family == "plaza" and (chamfer or (self.wealth >= 2 and storeys >= 2 and rng.random() < 0.35))
        use_vault = vault and not crown
        # The cells its crown stands over, if it has one.
        over = set()
        crown_at = None
        if crown and not raised and ni >= 2 and nj >= 2:
            ci0, cj0, cni, cnj = i0, j0, ni, nj
            if front == "e":
                cnj -= 1
            elif front == "w":
                cj0, cnj = cj0 + 1, cnj - 1
            elif front == "n":
                cni -= 1
            else:
                ci0, cni = ci0 + 1, cni - 1
            if front in "ew" and cni >= 3:
                ci0, cni = (ci0 + 1, cni - 1) if rng.random() < 0.5 else (ci0, cni - 1)
            elif front in "ns" and cnj >= 3:
                cj0, cnj = (cj0 + 1, cnj - 1) if rng.random() < 0.5 else (cj0, cnj - 1)
            crown_at = (ci0, cj0, cni, cnj)
            over = {(i, j) for i in range(ci0, ci0 + cni) for j in range(cj0, cj0 + cnj)}
        shows = USES[use]["front"]
        length = {"n": nj, "s": nj, "e": ni, "w": ni}
        door_at = length[front] // 2 if length[front] > 1 else 0
        if shows == "garage" and length[front] > 1:
            door_at = length[front] - 1
        door_out = door_in = None
        # Indoor walkable staircase cell for enterable 2+ storey buildings (keeps upper floors walkable!)
        in_stair_cell = None
        if enter and storeys >= 2 and ni >= 2 and nj >= 2 and ni * nj >= 6:
            # Pick a corner cell away from the back counter and front door center
            si = 0 if front in ("n", "e", "w") else ni - 1
            sj = 0 if front in ("e", "n", "s") else nj - 1
            if front == "n":
                si, sj = ni - 1, 0
            elif front == "s":
                si, sj = 0, nj - 1
            elif front == "e":
                si, sj = 0, nj - 1
            else:
                si, sj = ni - 1, 0
            in_stair_cell = (si, sj)
        # Some buildings of two storeys have an outside stair up one flank to a door on the floor above.
        stair = None
        flanks = [side for side in "nsew" if side not in (front, OPPOSITE[front]) and length[side] >= 2]
        if storeys >= 2 and flanks and dress and not raised and rng.random() < 0.5:
            side = rng.choice(flanks)
            k = rng.randrange(length[side] - 1)
            stair = (side, k, k + 1 if side in "es" else k)

        def edge_point(side, k):
            if side == "n":
                return f1, r0 + (k + 0.5) * M
            if side == "s":
                return f0, r0 + (k + 0.5) * M
            if side == "e":
                return f0 + (k + 0.5) * M, r1
            return f0 + (k + 0.5) * M, r0

        for storey in range(storeys):
            u = base + storey * H
            for side in "nsew":
                way, yaw = SIDES[side]
                for k in range(length[side]):
                    f, r = edge_point(side, k)
                    use_cantilever = False
                    if storey == 0 and side == front:
                        if k == door_at and (shows != "front" or length[side] == 1 and not enter):
                            what = "door" if enter else "door_shut"
                        elif k == door_at and shows == "front":
                            what = "front" if enter else "door_shut"
                        elif shows == "garage":
                            what = "garage" if enter else "solid"
                        elif shows == "front":
                            what = "front" if enter else "window"
                        else:
                            what = ("window_open" if enter else "window") if rng.random() < 0.75 else "solid"
                        if k == door_at:
                            door_out = (f + way[0] * 1.6, r + way[1] * 1.6)
                            door_in = (f - way[0] * 1.8, r - way[1] * 1.8)
                    elif storey == 0:
                        roll = rng.random()
                        what = ("window_open" if enter else "window") if roll < 0.3 else "solid"
                        if side == OPPOSITE[front] and k == 0 and roll > 0.7 and length[side] > 1:
                            what = "door_shut"
                    else:
                        what = "window" if rng.random() < 0.65 else "solid"
                        if (family == "plaza" and side == front and storey >= 1
                                and (cantilever or (self.wealth >= 2 and rng.random() < 0.35))):
                            use_cantilever = True
                    if stair and side == stair[0]:
                        if storey == 1 and k == stair[2]:
                            what = "door_shut"
                            use_cantilever = False
                        elif storey == 0 and k in (stair[1], stair[1] + 1):
                            what = "solid"
                    block = "cantilever_bay" if use_cantilever else (rng.choice(fam["solid"]) if what == "solid" else fam[what])
                    self.put(block, f, r, u, yaw, palette)
                    if not raised:
                        if storey == 0 and side == front and dress and what in ("front", "door") and rng.random() < 0.2 + 0.12 * self.wealth:
                            self.put(fam["awning"], f, r, u, yaw, palette)
                        elif storey == 0 and side == front and dress and USES[use]["sign"] and k == door_at:
                            self.put("sign_blade", f + turn(yaw, 1.9, 0.0)[0], r + turn(yaw, 1.9, 0.0)[1], u, yaw, palette)
                    # Balconies on upper-storey front windows (when not cantilevered)
                    if (storey == 1 and side == front and dress and not use_cantilever and what == "window"
                            and self.wealth >= 1 and rng.random() < 0.45):
                        self.put("balcony", f, r, u, yaw, palette)
                # Ribs where bay meets bay along this side.
                for k in range(1, length[side]):
                    f, r = edge_point(side, k)
                    back = turn(yaw, -M / 2, 0.0)
                    self.put(fam["post"], f + back[0], r + back[1], u, yaw, palette)
            corner_block = "chamfer_corner" if use_chamfer else fam["corner"]
            for (f, r), yaw in (((f1, r1), 0.0), ((f0, r1), 90.0), ((f0, r0), 180.0), ((f1, r0), -90.0)):
                self.put(corner_block, f, r, u, yaw, palette)
            if stair and storey == 0:
                side, k, _ = stair
                (fa, ra), (fb, rb) = edge_point(side, k), edge_point(side, k + 1)
                self.put("stair", (fa + fb) / 2, (ra + rb) / 2, u, SIDES[side][1], palette)
                way = SIDES[side][0]
                self.pave(int(math.floor((min(fa, fb) + way[0] * 3.0) / M)), int(math.floor((max(fa, fb) + way[0] * 3.0) / M)) + 1,
                          int(math.floor((min(ra, rb) + way[1] * 3.0) / M)), int(math.floor((max(ra, rb) + way[1] * 3.0) / M)) + 1)
            for i in range(ni):
                for j in range(nj):
                    if storey == 1 and in_stair_cell == (i, j):
                        continue             # open stairwell cutout for interior_stair
                    if (storey > 0 or enter) and not (raised and not allow_enter and storey == 0):
                        self.put("floor_tile", f0 + (i + 0.5) * M, r0 + (j + 0.5) * M, u + (0.03 if storey == 0 else 0.0), 0.0, palette)
        # The roof, its edge and its corners, and what stands on it.
        top = base + storeys * H
        roof_block = "vault_roof" if use_vault else fam["roof"]
        roof_yaw = 0.0 if front in "ns" else 90.0
        for i in range(ni):
            for j in range(nj):
                self.put(roof_block, f0 + (i + 0.5) * M, r0 + (j + 0.5) * M, top, roof_yaw if use_vault else 0.0, palette)

        def edge_cell(side, k):
            return {"n": (i0 + ni - 1, j0 + k), "s": (i0, j0 + k), "e": (i0 + k, j0 + nj - 1), "w": (i0 + k, j0)}[side]

        for side in "nsew":
            way, yaw = SIDES[side]
            for k in range(length[side]):
                if edge_cell(side, k) in over:
                    continue                 # (the crown's own wall goes on up from here)
                f, r = edge_point(side, k)
                self.put(fam["roof_edge"], f, r, top, yaw, palette)
        for ((f, r), yaw), cell in zip((((f1, r1), 0.0), ((f0, r1), 90.0), ((f0, r0), 180.0), ((f1, r0), -90.0)),
                                       ((i0 + ni - 1, j0 + nj - 1), (i0, j0 + nj - 1), (i0, j0), (i0 + ni - 1, j0))):
            if cell not in over:
                self.put(fam["roof_corner"], f, r, top, yaw, palette)
        if crown_at:
            self.building(f"{name}_crown", crown_at[0], crown_at[1], crown_at[2], crown_at[3], front, use, storeys=1, family=family, palette=palette,
                          enter=False, dress=dress, base=top)
        if dress and not use_vault:
            cells = [(i, j) for i in range(ni) for j in range(nj) if (i0 + i, j0 + j) not in over]
            rng.shuffle(cells)
            kit = ["roof_unit", "roof_stack", "roof_cell", "collector", "roof_unit", "sensor_dome"]
            for i, j in cells[:rng.randint(1, max(1, min(len(cells) // 2, 3)))]:
                self.put(rng.choice(kit), f0 + (i + 0.5) * M + rng.uniform(-0.4, 0.4), r0 + (j + 0.5) * M + rng.uniform(-0.4, 0.4), top + fam["roof_top"],
                         rng.choice((0.0, 90.0, 180.0, 270.0)), palette)
        # Indoors: what stands against the back wall, what down the two flanks, what out on the floor, partitions & indoor stair.
        if enter:
            way, yaw = SIDES[front]
            back_side = OPPOSITE[front]
            depth = {"n": ni, "s": ni, "e": nj, "w": nj}[front] * M
            run = length[front]
            fit = USES[use]["fine" if self.wealth >= 2 else "plain"]
            slots = list(range(run))
            rng.shuffle(slots)
            for k, what in zip(slots, fit["back"]):
                f, r = edge_point(back_side, k)
                self.put(what, f + way[0] * 1.2, r + way[1] * 1.2, base + 0.03, yaw, palette)
            # (Down each flank, clear of the back wall's own things and of the front wall's doors.)
            flank_sides = [side for side in "nsew" if side not in (front, back_side)]
            flank_slots = [(side, k) for side in flank_sides for k in range(length[side])]
            rng.shuffle(flank_slots)
            placed_flank = 0
            for side, k in flank_slots:
                if placed_flank >= len(fit["flank"]) or depth < 2 * M:
                    break
                f, r = edge_point(side, k)
                from_back = abs((f - (f0 if back_side == "s" else f1)) if back_side in "ns" else (r - (r0 if back_side == "w" else r1)))
                if from_back < M or from_back > depth - M * 0.9 and depth > 2 * M:
                    continue
                inward, inward_yaw = SIDES[OPPOSITE[side]]
                self.put(fit["flank"][placed_flank], f + inward[0] * 1.2, r + inward[1] * 1.2, base + 0.03, inward_yaw, palette)
                placed_flank += 1
            # Interior doorway partition in larger enterable buildings (divides back zone from front lobby)
            if ni >= 3 and nj >= 3 and in_stair_cell is None and use in ("office", "clinic", "bar", "shop"):
                if front in "ns":
                    part_f = f0 + (ni // 2) * M
                    self.put("interior_partition", part_f, r0 + 0.5 * M, base + 0.03, 90.0, palette)
                else:
                    part_r = r0 + (nj // 2) * M
                    self.put("interior_partition", f0 + 0.5 * M, part_r, base + 0.03, 0.0, palette)
            # Indoor walkable staircase to 2nd floor
            if in_stair_cell is not None:
                si, sj = in_stair_cell
                sf, sr = f0 + (si + 0.5) * M, r0 + (sj + 0.5) * M
                st_yaw = 90.0 if front in "ew" else 0.0
                self.put("interior_stair", sf, sr, base + 0.03, st_yaw, palette)
                # Furnish 2nd floor lightly and light it
                u2 = base + H
                self.put("holo_table" if self.wealth >= 2 else "table_set", (f0 + f1) / 2, (r0 + r1) / 2, u2, yaw, palette)
                for i in range(ni):
                    for j in range(nj):
                        if (i + j) % 2 == 0:
                            self.put("lamp_strip", f0 + (i + 0.5) * M, r0 + (j + 0.5) * M, u2 + H - 0.05, 0.0, palette)
            # Out on the floor: only where there is floor to spare.
            if depth >= 3 * M and run >= 2:
                spots = [(k, t) for k in range(run) for t in ((0.5,) if depth < 4 * M else (0.42, 0.68))]
                rng.shuffle(spots)
                for (k, t), what in zip(spots, fit["floor"]):
                    f, r = edge_point(back_side, k)
                    px, py = f + way[0] * depth * t, r + way[1] * depth * t
                    if in_stair_cell is not None:
                        ci = int(math.floor((px - f0) / M))
                        cj = int(math.floor((py - r0) / M))
                        if (ci, cj) == in_stair_cell:
                            continue
                    self.put(what, px, py, base + 0.03, yaw + rng.choice((0.0, 90.0)), palette)
            for i in range(ni):
                for j in range(nj):
                    if in_stair_cell == (i, j):
                        continue
                    lit = (i + j) % 2 == 0 or ni * nj <= 2
                    self.put("lamp_strip" if lit else "ceiling_coffer" if self.wealth >= 2 else "ceiling_duct", f0 + (i + 0.5) * M, r0 + (j + 0.5) * M,
                             base + H - (0.22 if storeys > 1 else 0.0), 0.0 if front in "ew" else 90.0, palette)
            self.enterable[name] = {"f": [f0, f1], "r": [r0, r1], "floor_u": base + 0.03, "ceiling_u": base + H, "use": use, "front": front}
            if door_in and len(self.inside) < 5 and not any(view["name"] == f"in_{use}" for view in self.inside):
                side_way = turn(yaw, 1.0, 0.0)
                eye = [door_in[0] + side_way[0] * 1.2 - way[0] * 0.2, door_in[1] + side_way[1] * 1.2 - way[1] * 0.2, base + 1.65]
                target = [door_in[0] - side_way[0] * 2.5 - way[0] * (depth - 3.0), door_in[1] - side_way[1] * 2.5 - way[1] * (depth - 3.0), base + 1.1]
                self.inside.append({"name": f"in_{use}", "eye": [round(v, 2) for v in eye], "target": [round(v, 2) for v in target], "lens": 15.0})
            if door_out and door_in:
                middle = ((f0 + f1) / 2, (r0 + r1) / 2)
                self.paths.append({"name": f"into_{name}", "closed": False,
                                   "points": [[round(door_out[0], 2), round(door_out[1], 2), round(base, 2)],
                                              [round(door_in[0], 2), round(door_in[1], 2), round(base + 0.03, 2)],
                                              [round(middle[0], 2), round(middle[1], 2), round(base + 0.03, 2)]]})
        return door_out, door_in

    # --- a high-rise sci-fi tower (4 to 9 storeys) ---

    def tower(self, name, i0, j0, ni, nj, front, storeys=5, palette=None, spire=True, enter=True, base=None):
        """A monumental sci-fi skyscraper (4 to 9 storeys): glazed lobby, sweeping vertical fin & curtain-wall facade,
        optional upper setback tier, dramatic crown parapet, and rooftop spire."""
        rng = self.rng
        palette = palette or rng.choice(self.look["tower_set"])
        raised = base is not None
        if not raised:
            self.pave(i0, i0 + ni, j0, j0 + nj)
            base = G
        f0, f1, r0, r1 = i0 * M, (i0 + ni) * M, j0 * M, (j0 + nj) * M
        length = {"n": nj, "s": nj, "e": ni, "w": ni}
        door_at = length[front] // 2
        door_out = door_in = None

        # Optional upper setback on tall wide towers (storeys >= 6, footprint >= 3x3)
        split_at = storeys - 2 if (storeys >= 6 and ni >= 3 and nj >= 3) else storeys

        def edge_point_box(bf0, bf1, br0, br1, side, k):
            if side == "n":
                return bf1, br0 + (k + 0.5) * M
            if side == "s":
                return bf0, br0 + (k + 0.5) * M
            if side == "e":
                return bf0 + (k + 0.5) * M, br1
            return bf0 + (k + 0.5) * M, br0

        def build_tier(ti0, tj0, tni, tnj, s0, s1, is_base, is_top):
            nonlocal door_out, door_in
            tf0, tf1, tr0, tr1 = ti0 * M, (ti0 + tni) * M, tj0 * M, (tj0 + tnj) * M
            tlen = {"n": tnj, "s": tnj, "e": tni, "w": tni}
            for storey in range(s0, s1):
                u = base + storey * H
                for side in "nsew":
                    way, yaw = SIDES[side]
                    for k in range(tlen[side]):
                        f, r = edge_point_box(tf0, tf1, tr0, tr1, side, k)
                        if storey == 0 and is_base:
                            if side == front and k == door_at:
                                block = "tower_lobby_door" if enter else "plaza_wall_door_shut"
                                door_out = (f + way[0] * 1.8, r + way[1] * 1.8)
                                door_in = (f - way[0] * 1.8, r - way[1] * 1.8)
                            elif side == front or k == tlen[side] // 2:
                                block = "tower_lobby_wall"
                            else:
                                block = "tower_wall"
                        else:
                            # Rhythmic skyscraper facade: glazed curtain center bays, fin/armor shoulder bays
                            if k == 0 or k == tlen[side] - 1:
                                block = "tower_wall_fins" if (storey % 2 == 1) else "tower_wall"
                            else:
                                block = "tower_wall_glazed" if (storey % 3 != 0) else "tower_wall_fins"
                        self.put(block, f, r, u, yaw, palette)
                    for k in range(1, tlen[side]):
                        f, r = edge_point_box(tf0, tf1, tr0, tr1, side, k)
                        back = turn(yaw, -M / 2, 0.0)
                        self.put("tower_buttress", f + back[0], r + back[1], u, yaw, palette)
                for (f, r), yaw in (((tf1, tr1), 0.0), ((tf0, tr1), 90.0), ((tf0, tr0), 180.0), ((tf1, tr0), -90.0)):
                    self.put("tower_corner", f, r, u, yaw, palette)
                if storey == 0 and is_base and enter:
                    for i in range(tni):
                        for j in range(tnj):
                            self.put("floor_tile", tf0 + (i + 0.5) * M, tr0 + (j + 0.5) * M, u + 0.03, 0.0, palette)
                            self.put("lamp_strip" if (i + j) % 2 == 0 else "ceiling_coffer", tf0 + (i + 0.5) * M, tr0 + (j + 0.5) * M, u + H - 0.18, 0.0, palette)
                elif storey == 1 and is_base and enter:
                    for i in range(tni):
                        for j in range(tnj):
                            self.put("floor_tile", tf0 + (i + 0.5) * M, tr0 + (j + 0.5) * M, u, 0.0, palette)
            # Roof / crown of this tier
            top_u = base + s1 * H
            for i in range(tni):
                for j in range(tnj):
                    self.put("plaza_roof", tf0 + (i + 0.5) * M, tr0 + (j + 0.5) * M, top_u, 0.0, palette)
            if is_top:
                for side in "nsew":
                    _, yaw = SIDES[side]
                    for k in range(tlen[side]):
                        f, r = edge_point_box(tf0, tf1, tr0, tr1, side, k)
                        self.put("tower_crown", f, r, top_u, yaw, palette)
                for (f, r), yaw in (((tf1, tr1), 0.0), ((tf0, tr1), 90.0), ((tf0, tr0), 180.0), ((tf1, tr0), -90.0)):
                    self.put("tower_crown_corner", f, r, top_u, yaw, palette)
                if spire:
                    self.put("tower_spire", (tf0 + tf1) / 2, (tr0 + tr1) / 2, top_u + 0.25, 0.0, palette)
                else:
                    self.put("sensor_dome", (tf0 + tf1) / 2, (tr0 + tr1) / 2, top_u + 0.25, 0.0, palette)
            else:
                for side in "nsew":
                    _, yaw = SIDES[side]
                    for k in range(tlen[side]):
                        f, r = edge_point_box(tf0, tf1, tr0, tr1, side, k)
                        self.put("plaza_parapet", f, r, top_u, yaw, palette)

        if split_at < storeys:
            build_tier(i0, j0, ni, nj, 0, split_at, is_base=True, is_top=False)
            # Step upper tier inward by 1 cell along the larger dimension(s)
            ui0 = i0 + (1 if ni >= 4 else 0)
            uni = max(2, ni - (2 if ni >= 4 else 1))
            uj0 = j0 + (1 if nj >= 4 else 0)
            unj = max(2, nj - (2 if nj >= 4 else 1))
            build_tier(ui0, uj0, uni, unj, split_at, storeys, is_base=False, is_top=True)
        else:
            build_tier(i0, j0, ni, nj, 0, storeys, is_base=True, is_top=True)

        # Grand lobby interior
        if enter:
            way, yaw = SIDES[front]
            back_side = OPPOSITE[front]
            bf, br = edge_point_box(f0, f1, r0, r1, back_side, length[front] // 2)
            self.put("reception", bf + way[0] * 1.4, br + way[1] * 1.4, base + 0.03, yaw, palette)
            self.put("holo_table", (f0 + f1) / 2, (r0 + r1) / 2, base + 0.03, yaw, palette)
            if ni >= 3 and nj >= 3:
                for f_p, r_p in ((f0 + 1.8, r0 + 1.8), (f1 - 1.8, r1 - 1.8)):
                    self.put("pillar_light", f_p, r_p, base + 0.03, 0.0, palette)
            self.enterable[name] = {"f": [f0, f1], "r": [r0, r1], "floor_u": base + 0.03, "ceiling_u": base + H, "use": "office", "front": front}
            if door_out and door_in:
                middle = ((f0 + f1) / 2, (r0 + r1) / 2)
                self.paths.append({"name": f"into_{name}", "closed": False,
                                   "points": [[round(door_out[0], 2), round(door_out[1], 2), round(base, 2)],
                                              [round(door_in[0], 2), round(door_in[1], 2), round(base + 0.03, 2)],
                                              [round(middle[0], 2), round(middle[1], 2), round(base + 0.03, 2)]]})
        return door_out, door_in

    # --- an elevated multi-level civic terrace (U = G + H) ---

    def terrace(self, i0, i1, j0, j1, stairs=(), palette=None):
        """An elevated plaza terrace one storey up (U = G + H) over cells i0..i1-1 by j0..j1-1, framed by
        terrace_wall retaining walls, terrace_corner bastions, and grand_stair access ramps."""
        palette = palette or self.look["ground"]
        ni, nj = i1 - i0, j1 - j0
        f0, f1, r0, r1 = i0 * M, i1 * M, j0 * M, j1 * M
        top_u = G + H
        stair_set = set(stairs)
        for i in range(i0, i1):
            for j in range(j0, j1):
                self.put("slab_tile", (i + 0.5) * M, (j + 0.5) * M, top_u, 0.0, palette)
        length = {"n": nj, "s": nj, "e": ni, "w": ni}

        def edge_point(side, k):
            if side == "n":
                return f1, r0 + (k + 0.5) * M
            if side == "s":
                return f0, r0 + (k + 0.5) * M
            if side == "e":
                return f0 + (k + 0.5) * M, r1
            return f0 + (k + 0.5) * M, r0

        for side in "nsew":
            way, yaw = SIDES[side]
            for k in range(length[side]):
                f, r = edge_point(side, k)
                if (side, k) in stair_set:
                    self.put("grand_stair", f, r, G, yaw, palette)
                    # Ensure paved landing apron outside the stair foot
                    gi = int(math.floor((f + way[0] * 4.5) / M))
                    gj = int(math.floor((r + way[1] * 4.5) / M))
                    self.pave(min(gi, gi - int(way[0])), max(gi, gi - int(way[0])) + 1,
                              min(gj, gj - int(way[1])), max(gj, gj - int(way[1])) + 1)
                else:
                    self.put("terrace_wall", f, r, G, yaw, palette)
        for (f, r), yaw in (((f1, r1), 0.0), ((f0, r1), 90.0), ((f0, r0), 180.0), ((f1, r0), -90.0)):
            self.put("terrace_corner", f, r, G, yaw, palette)
        # Walk loop on the elevated terrace deck
        inset = 2.0
        self.paths.append({"name": f"terrace_{len(self.paths)}", "closed": True,
                           "points": [[f0 + inset, r0 + inset, top_u], [f1 - inset, r0 + inset, top_u],
                                      [f1 - inset, r1 - inset, top_u], [f0 + inset, r1 - inset, top_u]]})
        return top_u

    # --- writing it out ---

    def report(self):
        self.finish_paving()
        # Prioritize up to 96 lights: interiors (room/bar/hall), landmarks, and streets warmly illuminated.
        order = {"flood": 0, "street_lamp": 1, "hall": 1, "room": 2, "bar": 2, "bench": 2, "glow": 3, "flare": 3, "canopy": 4, "gate_lamp": 4, "door_lamp": 5, "bay_lamp": 6, "sign": 7, "beacon": 8}
        most = {"hall": 28, "room": 26, "street_lamp": 18, "flood": 12, "door_lamp": 12, "canopy": 10, "gate_lamp": 8, "glow": 8, "sign": 8, "beacon": 6}
        lights, seen = [], {}
        for light in sorted(self.lights, key=lambda light: (order.get(light["kind"], 9), -light["lumens_suggested"], light["point"][0] * 7.0 % 5.0)):
            seen[light["kind"]] = seen.get(light["kind"], 0) + 1
            if seen[light["kind"]] <= most.get(light["kind"], 14) and len(lights) < 96:
                lights.append(light)
        used = sorted({instance["block"] for instance in self.instances})
        palettes = sorted({instance["palette"] for instance in self.instances})
        triangles = sum(self.cat[instance["block"]]["triangles"] for instance in self.instances)
        fs = [instance["at"][0] for instance in self.instances]
        rs = [instance["at"][1] for instance in self.instances]
        return {
            "name": self.name, "title": self.title, "kind": self.kind, "wealth": self.wealth, "seed": self.seed, "built_from": "blocks",
            "in_orbit": self.in_orbit, "plan": self.plan,
            "comment": "Site space, metres: f forward (north), r right (east), u up; the ground is u = 0, paving's top u = 0.06. "
                       "Each instance is a block (SourceAssets/generated/blocks) in a palette, at a place, turned yaw degrees about u (its own f toward r).",
            "bounds": {"f": [min(fs) - 6.0, max(fs) + 6.0], "r": [min(rs) - 6.0, max(rs) + 6.0]},
            "blocks": used, "palette_names": palettes, "palettes": {name: PALETTES[name] for name in palettes},
            "instances": [[used.index(i["block"]), palettes.index(i["palette"]), *i["at"], i["yaw"]] for i in self.instances],
            "instances_note": "each: block index, palette index, f, r, u, yaw",
            "counts": {"instances": len(self.instances), "kinds_of_block": len(used), "triangles_if_all_drawn": triangles, "lights_noted": len(self.lights)},
            "pads": self.pads, "approach": self.approach, "lights": lights, "npc_spots": self.spots, "walk_paths": self.paths,
            "player_spots": self.player_spots, "enterable": self.enterable, "views": self.views + self.inside, "notes": self.notes,
        }


# ----------------------------------------------------------------------------------------------
# What the templates share.
# ----------------------------------------------------------------------------------------------

def yaw_for_r(vf, vr):
    """Yaw in degrees so a block's local +R faces (vf, vr)."""
    return math.degrees(math.atan2(-vf, vr))


def landing_pad(site, name, f, r, size=40, nose=(-1.0, 0.0), gantry=True, blast=True):
    """A pad with its centre at (f, r), flood pylons at two corners, optional docking gantry and blast deflectors
    framing the flanks (strictly clear of the pad and ramp), and the walk from where a ramp comes down."""
    block = "pad_40" if size >= 40 else "pad_24"
    yaw = math.degrees(math.atan2(-nose[1], -nose[0]))     # the pad's own -F is where the nose points
    site.put(block, f, r, G + 0.04, yaw, site.look["ground"])
    half = size / 2
    for sf, sr in ((1, 1), (1, -1)):
        site.put("flood_pylon", f + sf * (half + 2.5), r + sr * (half + 2.5), 0.0, math.degrees(math.atan2(-sr, -sf)) - 90.0)
    fwd = (-nose[0], -nose[1])                             # direction off the ramp toward the street
    side = (-fwd[1], fwd[0])                               # right flank as seen leaving the ramp
    if gantry and size >= 40:
        works_pal = site.look["works"][0]
        gf = f + side[0] * (half + 8.5) + fwd[0] * 2.0
        gr = r + side[1] * (half + 8.5) + fwd[1] * 2.0
        site.put("pad_gantry", gf, gr, G, yaw_for_r(-side[0], -side[1]), works_pal)
    if blast:
        for along in ((-6.0, 6.0) if size >= 40 else (0.0,)):
            bf = f - side[0] * (half + 3.6) + fwd[0] * along
            br = r - side[1] * (half + 3.6) + fwd[1] * along
            site.put("blast_wall", bf, br, G, yaw_for_r(side[0], side[1]), site.look["street"])
    foot = [round(f - nose[0] * (half * 0.55), 2), round(r - nose[1] * (half * 0.55), 2), G]
    site.pads.append({"name": name, "centre": [f, r, G], "nose": [nose[0], nose[1], 0.0], "size_m": [float(size), float(size)], "clear_height_m": 200.0,
                      "ramp_foot": foot, "note": "an eight-sided pad; nothing stands on it or hangs over it"})
    return foot


def street(site, i0, i1, j0, j1, lamps=True):
    """A paved street over cells i0..i1-1 by j0..j1-1 (running along F), with its lights, and a walk round it."""
    site.pave(i0, i1, j0, j1)
    f0, f1, r0, r1 = i0 * M, i1 * M, j0 * M, j1 * M
    if lamps:
        k = 0
        f = f0 + 6.0
        while f < f1 - 2.0:
            side = 1.0 if k % 2 == 0 else -1.0
            site.put("light_pylon", f, (r1 - 3.0) if side > 0 else (r0 + 3.0), G, 180.0 if side > 0 else 0.0)
            f += 12.0
            k += 1
    inset = 1.4
    site.paths.append({"name": f"street_{len(site.paths)}", "closed": True,
                       "points": [[f0 + inset, r0 + inset, G], [f1 - inset, r0 + inset, G], [f1 - inset, r1 - inset, G], [f0 + inset, r1 - inset, G]]})


def dress_street(site, f0, f1, r_left, r_right):
    """Benches, growing beds, markers, a kiosk or two along a street's two kerbs, by how rich the place is."""
    rng = site.rng
    wealth = site.wealth
    f = f0 + 3.0
    while f < f1 - 3.0:
        for r, yaw in ((r_left, 0.0), (r_right, 180.0)):
            roll = rng.random()
            if roll < 0.10 + 0.07 * wealth:
                site.put("bench", f, r, G, yaw)
            elif roll < 0.16 + 0.14 * wealth:
                site.put("planter", f, r, G, yaw)
            elif roll < 0.30 + 0.10 * wealth:
                site.put("bollard", f, r, G, yaw)
            elif roll < 0.42 and wealth < 2:
                site.put(rng.choice(("cargo_cases", "canisters")), f, r, G, yaw + rng.choice((0.0, 90.0)))
        f += rng.choice((4.0, 4.0, 6.0))


def gateway(site, f, half):
    """A gateway over a street `half` metres to each side, at f: two pylons leaning in, a beam between with the
    place's name alight on it."""
    site.put("arch_pylon", f, -half, G, 0.0)
    site.put("arch_pylon", f, half, G, 180.0)
    r = -half + 4.0
    while r < half - 3.9:
        site.put("arch_beam", f, r, G, 90.0)
        r += 4.0


def town_square(site, i0, j_street0, j_street1, doors):
    """A square opening off both sides of a street at row i0, four cells long and three deep to each side: what the
    place is proud of in the middle of it, a building closing each side, seats, stalls. Returns the row it ends at."""
    rng = site.rng
    wealth = site.wealth
    deep, long = 3, 4
    site.pave(i0, i0 + long, j_street0 - deep, j_street1 + deep)
    f_mid = (i0 + long / 2) * M
    site.squares.append((i0 * M, (i0 + long) * M))
    site.put("monument" if wealth >= 2 else "comm_tower" if wealth == 1 else "sensor_dome", f_mid, 0.0, G, 22.5 if wealth >= 2 else 0.0)
    closing = ["canteen", "clinic"] if rng.random() < 0.5 else ["clinic", "canteen"]
    for use, side in zip(closing, "we"):
        j0 = j_street0 - deep - 2 if side == "w" else j_street1 + deep
        door = site.building(f"{use}_square", i0, j0, long, 2, "e" if side == "w" else "w", use, storeys=2 if wealth >= 1 else 1, crown=wealth >= 2)
        doors.append((use, door[0]))
    r_w, r_e = (j_street0 - deep) * M, (j_street1 + deep) * M
    for r, yaw in ((r_w + 3.2, 0.0), (r_e - 3.2, 180.0)):
        for f in (i0 * M + 3.0, (i0 + long) * M - 3.0):
            site.put("planter" if wealth >= 1 else "canisters", f, r, G, yaw)
        site.put("bench" if wealth >= 1 else "cargo_cases", f_mid, r, G, yaw)
    for r in (r_w + 7.0, r_e - 7.0):
        if rng.random() < 0.4 + 0.2 * wealth:
            site.put("kiosk", f_mid + rng.choice((-4.0, 4.0)), r, G, 90.0 if r < 0 else 270.0)
        site.put("light_pylon", i0 * M + 1.0, r, G, 90.0)
        site.put("light_pylon", (i0 + long) * M - 1.0, r, G, -90.0)
    site.paths.append({"name": f"square_{len(site.paths)}", "closed": True,
                       "points": [[i0 * M + 2.0, r_w + 5.0, G], [(i0 + long) * M - 2.0, r_w + 5.0, G], [(i0 + long) * M - 2.0, r_e - 5.0, G], [i0 * M + 2.0, r_e - 5.0, G]]})
    for k in range(2 + wealth):
        site.spot("traveller", f_mid + rng.uniform(-6.0, 6.0), rng.choice((-1.0, 1.0)) * rng.uniform(5.0, (j_street1 + deep) * M - 6.0), (rng.uniform(-1, 1), rng.uniform(-1, 1)),
                  note="in the square")
    return i0 + long


def lots(site, uses, i_start, j_street0, j_street1, storeys_of=None, square=None, starts=(0, 0)):
    """Buildings down both sides of a street that runs along F from cell row i_start: each faces the street.
    Returns the row the last of them ends at, and where their doors are."""
    rng = site.rng
    doors = []
    built = []
    rows = {"w": i_start + starts[0], "e": i_start + starts[1]}
    # Some places have a square half way up the street (a town always; others by the luck of who laid them out).
    if square is None:
        square = len(uses) >= 6 and rng.random() < 0.35 + 0.1 * site.wealth
    square_at = len(uses) // 2 if square else -1
    for index, use in enumerate(uses):
        if index == square_at:
            after = town_square(site, max(rows.values()) + 1, j_street0, j_street1, doors) + 1
            rows = {"w": after, "e": after}
        side = "w" if rows["w"] <= rows["e"] else "e"
        ni = {"bar": 3, "shop": 2, "office": 2, "workshop": 3, "warehouse": 4, "hab": 2, "control": 2}[use] + (1 if rng.random() < 0.3 else 0)
        nj = {"bar": 3, "shop": 2, "office": 2, "workshop": 3, "warehouse": 3, "hab": 2, "control": 2}[use]
        storeys = (storeys_of or {}).get(use, 1)
        if use in ("office", "hab", "control") and rng.random() < 0.3 + 0.1 * site.wealth:
            storeys = 2
        i0 = rows[side]
        j0 = j_street0 - nj if side == "w" else j_street1
        crown = rng.random() < 0.22 + 0.08 * site.wealth
        door_out, door_in = site.building(f"{use}_{index}", i0, j0, ni, nj, "e" if side == "w" else "w", use, storeys=storeys, crown=crown)
        doors.append((use, door_out))
        built.append((side, i0, ni, storeys))
        rows[side] = i0 + ni + rng.choice((1, 1, 2))
    # A covered way over the street, a floor up, where two buildings of two storeys face each other (not in a poor place).
    if site.wealth >= 1:
        ways = 0
        for side_w, iw, nw, sw in built:
            for side_e, ie, ne, se in built:
                shared = sorted(set(range(iw, iw + nw)) & set(range(ie, ie + ne)))
                if side_w != "w" or side_e != "e" or sw < 2 or se < 2 or not shared or ways >= 1 + site.wealth // 2 or rng.random() > 0.7:
                    continue
                f = (shared[len(shared) // 2] + 0.5) * M
                for j in range(j_street0, j_street1):
                    site.put("skybridge", f, (j + 0.5) * M, G + H, 90.0)
                ways += 1
    return max(rows.values()), doors


def people(site, doors, pad_foot):
    """Those who are about in the open: guards, hands, travellers."""
    rng = site.rng
    site.spot("guard", pad_foot[0] + 3.0, pad_foot[1] + 2.5, (-1.0, 0.0), note="by the pad, watching who comes down the ramp")
    for use, door in doors:
        if door is None:
            continue
        if use in ("warehouse", "workshop"):
            site.spot("worker", door[0] + rng.uniform(-1.0, 1.0), door[1] + rng.uniform(-1.0, 1.0), (rng.uniform(-1, 1), rng.uniform(-1, 1)), note=f"outside the {use}")
        elif use == "bar":
            site.spot("traveller", door[0], door[1] + 1.2, (0.0, -1.0), pose="lean", note="outside the bar")
        elif use == "office":
            site.spot("guard", door[0] + 0.9, door[1], (0.0, 1.0 if door[1] < 0 else -1.0), note="at the office door")


# ----------------------------------------------------------------------------------------------
# Templates: a kind of place each, written by hand.
# ----------------------------------------------------------------------------------------------

def base_plan(site, uses, pad_size=40):
    """What the templates on the ground share: a pad, an apron, a street running north between two rows of
    buildings. Where the pad lies is the luck of the place: at the street's foot (to the south), or beside its
    first stretch to the west or the east, those who come down the ramp walking straight in among the buildings.
    Returns the row the buildings end at, and where the pad's middle is along F."""
    rng = site.rng
    half = pad_size / 2
    site.plan["pad"] = rng.choice(("south", "south", "south", "west", "east"))
    site.plan["works"] = rng.choice(("ahead", "ahead", "west", "east"))
    if site.plan["works"] == site.plan["pad"]:
        site.plan["works"] = "ahead"
    if site.plan["pad"] == "south":
        pad_f = -half - 8.0
        foot = landing_pad(site, "pad_main", pad_f, 0.0, pad_size)
        site.pave(-2, 1, -4, 4)                        # the apron between the pad and the street
        end, doors = lots(site, uses, 1, -2, 2)
        site.put("sign_pylon", 1.0, -9.5, G, -90.0)
        if rng.random() < 0.45 + 0.15 * site.wealth:
            gateway(site, 2.0, 8.0)
        site.put("kiosk", -4.0, 11.0, G, 180.0) if rng.random() < 0.6 + 0.1 * site.wealth else None
        site.paths.append({"name": "from_the_pad", "closed": False, "points": [foot, [-4.0, 0.0, G], [6.0, 0.0, G]]})
        site.player_spots["arrivals"] = {"point": [-3.0, 0.0, G], "facing": [1.0, 0.0, 0.0], "note": "at the head of the street, coming up from the pad"}
        site.player_spots["bike_parking"] = {"point": [-5.0, -9.0, G], "facing": [1.0, 0.0, 0.0], "note": "on the apron's west side"}
        site.approach = {"point": [pad_f - 900.0, 0.0, 230.0], "facing": [0.97, 0.0, -0.242], "note": "from the south: the pad nearest, the street running away behind it"}
    else:
        side = -1.0 if site.plan["pad"] == "west" else 1.0
        cells = int(pad_size // M)
        pad_f = 8.0 + half
        pad_r = side * (12.0 + half)
        foot = landing_pad(site, "pad_main", pad_f, pad_r, pad_size, nose=(0.0, side))
        # (An apron along the pad's street side; the buildings on that side begin beyond the pad.)
        site.pave(1, 4 + cells, -3 if side < 0 else 2, -2 if side < 0 else 3)
        skip = cells + 4
        end, doors = lots(site, uses, 1, -2, 2, starts=(skip, 0) if side < 0 else (0, skip))
        site.pave(-2, 1, -2, 2)
        gateway(site, 2.0, 8.0)
        site.put("sign_pylon", pad_f + half + 3.0, side * 9.5, G, 90.0 if side < 0 else -90.0)
        site.put("kiosk", pad_f - half - 2.0, side * 10.4, G, 90.0 if side > 0 else 270.0) if rng.random() < 0.6 + 0.1 * site.wealth else None
        site.paths.append({"name": "from_the_pad", "closed": False, "points": [foot, [pad_f, side * 9.0, G], [pad_f + 4.0, 0.0, G]]})
        site.player_spots["arrivals"] = {"point": [pad_f, side * 9.0, G], "facing": [0.0, -side, 0.0], "note": "at the pad's edge, the street before you"}
        site.player_spots["bike_parking"] = {"point": [pad_f - half + 2.0, side * 10.0, G], "facing": [1.0, 0.0, 0.0], "note": "on the apron between the pad and the street"}
        site.approach = {"point": [pad_f, pad_r + side * 900.0, 230.0], "facing": [0.0, -side * 0.97, -0.242], "note": f"from the {site.plan['pad']}: the pad nearest, the street across behind it"}
    street(site, -2, end + 1, -2, 2)
    dress_street(site, 4.0, end * M, -2 * M + 3.4, 2 * M - 3.4)
    people(site, doors, foot)
    site.doors = doors
    return end, pad_f


@contextlib.contextmanager
def works_yard(site, end, head="canteen"):
    """Where a place's works lie: written as if straight on from the head of the street (the yard beginning at row
    end + 2, the street's line down its middle), and laid there, or turned to lie off a cross street to the west or
    the east of the street's head, a building closing the street in their place."""
    where = site.plan["works"]
    yard_f = (end + 2) * M
    if where == "ahead":
        site.marks["works"] = [yard_f + 26.0, 0.0]
        yield
        return
    side = 1.0 if where == "east" else -1.0
    site.pave(end + 1, end + 4, -2, 2)
    site.pave(end + 2, end + 4, 2 if side > 0 else -6, 6 if side > 0 else -2)
    door = site.building("head", end + 4, -2, 3, 4, "s", head, storeys=2 if site.wealth > 0 else 1, crown=site.wealth > 1)
    site.doors.append((head, door[0]))
    for r in (-10.0, 10.0):
        site.put("light_pylon", (end + 3) * M, r, G, 90.0 if r < 0 else -90.0)
    with site.turned((yard_f, 0.0), ((end + 3) * M, side * 24.0), 1 if side > 0 else 3):
        site.marks["works"] = [yard_f + 26.0, 0.0]
        yield


def views_for(site, end, pad_f, works_f=None):
    """Where a place is looked at from: over it from two corners, along its street, across its pad, into its works."""
    fs = [instance["at"][0] for instance in site.instances]
    rs = [instance["at"][1] for instance in site.instances]
    cf, cr = (min(fs) + max(fs)) / 2, (min(rs) + max(rs)) / 2
    reach = max(max(fs) - min(fs), max(rs) - min(rs), 120.0)
    pad = site.pads[0]
    nose = pad["nose"]
    half = pad["size_m"][0] / 2
    works = site.marks.get("works", [end * M + 30.0, 0.0])
    toward = [works[0] - end * M, works[1]]
    length = math.hypot(toward[0], toward[1]) or 1.0
    toward = [toward[0] / length, toward[1] / length]
    site.views = [
        {"name": "aerial_sw", "eye": [cf - reach * 0.6, cr - reach * 0.5, reach * 0.38], "target": [cf, cr, 4.0], "lens": 32.0},
        {"name": "aerial_ne", "eye": [cf + reach * 0.6, cr + reach * 0.5, reach * 0.38], "target": [cf, cr, 4.0], "lens": 32.0},
        {"name": "street", "eye": [-9.0, 1.5, 1.7], "target": [30.0, -1.0, 4.4], "lens": 24.0},
        {"name": "corner", "eye": [2.0, 4.5, 2.6], "target": [14.0, -8.0, 2.4], "lens": 24.0},
        {"name": "street_back", "eye": [end * M - 2.0, -1.5, 1.7], "target": [0.0, 1.0, 3.0], "lens": 22.0},
        {"name": "pad", "eye": [pad["centre"][0] + nose[0] * (half + 6.0) - nose[1] * 22.0, pad["centre"][1] + nose[1] * (half + 6.0) + nose[0] * 22.0, 7.0],
         "target": [pad["centre"][0] - nose[0] * 36.0, pad["centre"][1] - nose[1] * 36.0, 5.0], "lens": 28.0},
        {"name": "works", "eye": [works[0] - toward[0] * 34.0 - toward[1] * 26.0, works[1] - toward[1] * 34.0 + toward[0] * 26.0, 5.0], "target": [works[0], works[1], 8.0], "lens": 24.0},
        {"name": "top", "eye": [cf, cr, reach * 1.2], "target": [cf, cr + 0.01, 0.0], "lens": 36.0},
    ]


def mining_camp(site):
    """A mine and the camp that works it: the cutting rig over its shaft at the head of the street, the tube that
    carries the ore to the processor, level conveyor tubes feeding the silos, power, and the lifter that loads pods."""
    rng = site.rng
    uses = ["bar", "shop", "office", "workshop"] + ["hab"] * rng.randint(3, 6)
    end, pad_f = base_plan(site, uses)
    # Control tower overlooking the main pad
    if site.plan["pad"] == "south":
        site.put("control_tower", -12.0, -26.0, G, 0.0)
    else:
        side_p = -1.0 if site.plan["pad"] == "west" else 1.0
        site.put("control_tower", pad_f + 26.0, side_p * 18.0, G, 90.0 if side_p < 0 else -90.0)
    works = rng.choice(site.look["works"])
    with works_yard(site, end, "canteen"):
        yard_i = end + 2
        site.pave(yard_i, yard_i + 13, -10, 10, site.look["ground"], yard=True)
        f0 = yard_i * M
        # Armoured barricades flanking the works yard entry
        for r_b in (-10.0, -6.0, 6.0, 10.0):
            site.put("barricade", f0 - 1.5, r_b, G, 90.0)
        rig_f = f0 + 38.0
        side = rng.choice((-1.0, 1.0))
        site.put("beam_rig", rig_f, 0.0, G, 45.0, works)
        site.put("tube_conveyor_rise", rig_f - 13.0, 0.0, G, 180.0, works)
        site.put("ore_processor", rig_f - 20.5, 0.0, G, 0.0, works)
        for k in range(rng.randint(2, 4)):
            site.put("hopper_silo", rig_f - 20.5, side * (11.0 + k * 7.0), G, 0.0, works)
        # Level sealed conveyor tube linking ore processor toward the hopper silo line
        site.put("tube_conveyor", rig_f - 20.5, side * 6.0, G, 90.0, works)
        site.put("power_cell", f0 + 8.0, -side * 14.0, G, 0.0, works)
        site.put("radiator_array", f0 + 8.0, -side * 21.0, G, 0.0, works)
        site.put("cell_bank", f0 + 20.0, -side * 18.0, G, 0.0, works)
        site.put("cargo_lifter", rig_f - 6.0, -side * 24.0, G, 0.0, works)
        for k in range(rng.randint(3, 6)):
            site.put("cargo_pod", rig_f - 8.0 + (k % 2) * 7.0, -side * (30.0 + (k // 2) * 3.2), G, 0.0 if k % 2 else 180.0, works)
        site.building("mine_office", yard_i, (3 if side < 0 else -6), 2, 3, "w" if side < 0 else "e", "control", storeys=2)
        for f, r in ((f0 + 2.0, -38.0), (f0 + 2.0, 38.0), (f0 + 50.0, -38.0), (f0 + 50.0, 38.0)):
            site.put("flood_pylon", f, r, G, 90.0 if r < 0 else -90.0)
        site.put("comm_tower", f0 + 3.0, side * 30.0, G, 0.0)
        for k in range(4):
            site.spot("worker", f0 + 10.0 + k * 6.0, side * (6.0 + 3.0 * (k % 2)), (rng.uniform(-1, 1), rng.uniform(-1, 1)), note="in the works yard")
        site.paths.append({"name": "works_round", "closed": True, "points": [[f0 + 3.0, -6.0, G], [f0 + 12.0, -6.0, G], [f0 + 12.0, 6.0, G], [f0 + 3.0, 6.0, G]]})
    views_for(site, end, pad_f, rig_f)


def refinery(site):
    """A refinery: two or three cores and the containment they feed, a farm of cryogenic capsules, radiators, the vent
    that burns off what cannot be kept, all joined by conduit bridges and tube conveyors; a control tower and street."""
    rng = site.rng
    uses = ["office", "bar", "shop", "workshop"] + ["hab"] * rng.randint(2, 4)
    end, pad_f = base_plan(site, uses)
    # Control tower overlooking landing pad and plant approach
    if site.plan["pad"] == "south":
        site.put("control_tower", -12.0, -26.0, G, 0.0)
    else:
        side_p = -1.0 if site.plan["pad"] == "west" else 1.0
        site.put("control_tower", pad_f + 26.0, side_p * 18.0, G, 90.0 if side_p < 0 else -90.0)
    works = rng.choice(site.look["works"])
    with works_yard(site, end, "office"):
        yard_i = end + 2
        site.pave(yard_i, yard_i + 16, -11, 11, site.look["ground"], yard=True)
        f0 = yard_i * M
        cores = rng.randint(2, 3)
        for k in range(cores):
            site.put("refinery_core", f0 + 14.0 + k * 16.0, -14.0, G, 0.0, works)
        site.put("containment", f0 + 14.0, 14.0, G, 0.0, works)
        if cores > 2 or rng.random() < 0.5:
            site.put("containment", f0 + 34.0, 14.0, G, 45.0, works)
        # The conduit bridge down the middle of the yard, with drops at each plant.
        k = 0
        f = f0 + 8.0
        while f < f0 + 14.0 + cores * 16.0:
            site.put("conduit_bridge", f, 0.0, G, 0.0, works)
            if k % 2 == 0:
                site.put("conduit_drop", f, -5.0, G, -90.0, works)
            f += 8.0
            k += 1
        # Sealed material transfer conveyor linking storage & containment
        site.put("tube_conveyor", f0 + 24.0, 22.0, G, 0.0, works)
        for k in range(rng.randint(4, 7)):
            site.put("cryo_tank", f0 + 8.0 + (k % 4) * 9.0, 30.0 + (k // 4) * 9.0, G, rng.choice((0.0, 90.0, 180.0)), works)
        site.put("cell_bank", f0 + 8.0, -32.0, G, 0.0, works)
        site.put("cell_bank", f0 + 20.0, -32.0, G, 0.0, works)
        for k in range(2):
            site.put("radiator_array", f0 + 36.0 + k * 10.0, -32.0, G, 90.0, works)
        site.put("power_cell", f0 + 50.0, 30.0, G, 90.0, works)
        site.put("plasma_vent", f0 + 58.0, -rng.choice((0.0, 20.0)), G, 0.0, works)
        site.building("control_room", yard_i + 1, -2, 2, 4, "s", "control", storeys=2, cantilever=site.wealth >= 1)
        for f, r in ((f0 + 2.0, -42.0), (f0 + 2.0, 42.0), (f0 + 60.0, -42.0), (f0 + 60.0, 42.0), (f0 + 30.0, 42.0), (f0 + 30.0, -42.0)):
            site.put("flood_pylon", f, r, G, 90.0 if r < 0 else -90.0)
        # Perimeter fence + checkpoint barricades + gateway on the street's line.
        for k in range(-11, 11):
            if k in (-1, 0):
                continue
            site.put("fence", f0 - 2.0, (k + 0.5) * M, G, 90.0)
        site.put("fence_gate", f0 - 2.0, 0.0, G, 90.0)
        for r_b in (-6.5, 6.5):
            site.put("barricade", f0 - 4.2, r_b, G, 90.0)
        for k in range(4):
            site.spot("worker", f0 + 6.0 + k * 9.0, rng.choice((-6.0, 6.0)), (rng.uniform(-1, 1), rng.uniform(-1, 1)), note="in the plant")
        site.spot("guard", f0 - 4.0, 3.0, (-1.0, 0.0), note="at the plant's gate")
        site.paths.append({"name": "works_round", "closed": True, "points": [[f0 + 3.0, -7.0, G], [f0 + 40.0, -7.0, G], [f0 + 40.0, 7.0, G], [f0 + 3.0, 7.0, G]]})
    views_for(site, end, pad_f, f0 + 24.0)


def trade_post(site):
    """A trading post: twin pads overlooked by a control tower, a trade exchange tower landmark, a bustling market
    street of shops and stalls, warehouses and a yard of pods under a lifter."""
    rng = site.rng
    uses = ["bar", "shop", "shop", "office", "shop" if site.wealth > 1 else "hab", "workshop", "warehouse", "warehouse"] + ["hab"] * rng.randint(2, 4)
    end, pad_f = base_plan(site, uses)
    if site.plan["pad"] == "south":
        site.pave(-9, -3, 5, 11)
        landing_pad(site, "pad_small", -24.0, 34.0, 24, gantry=False, blast=True)
        site.put("control_tower", -10.0, 20.0, G, 180.0)
    else:
        landing_pad(site, "pad_small", -22.0, 0.0, 24, gantry=False, blast=True)
        site.put("control_tower", -10.0, -18.0, G, 0.0)
    # Trade Exchange Tower landmark giving the post a vertical skyline anchor
    t_storeys = 4 + site.wealth
    t_side = -1 if site.plan["pad"] != "west" else 1
    tj0 = -9 if t_side < 0 else 6
    site.tower("exchange_tower", 3, tj0, 3, 3, "e" if t_side < 0 else "w", storeys=t_storeys, spire=site.wealth >= 2)
    works = rng.choice(site.look["works"])
    for k in range(rng.randint(2, 4) + site.wealth):
        site.put("kiosk", 6.0 + k * 9.0, rng.choice((-6.6, 6.6)), G, 0.0)
        site.instances[-1]["yaw"] = 90.0 if site.instances[-1]["at"][1] < 0 else 270.0
    with works_yard(site, end, "office"):
        yard_i = end + 2
        site.pave(yard_i, yard_i + 9, -8, 8, site.look["ground"], yard=True)
        f0 = yard_i * M
        for r_b in (-10.0, 10.0):
            site.put("barricade", f0 - 1.5, r_b, G, 90.0)
        site.put("cargo_lifter", f0 + 16.0, 0.0, G, 90.0, works)
        for k in range(rng.randint(8, 14)):
            row, col = k // 4, k % 4
            site.put("cargo_pod", f0 + 6.0 + col * 7.0, -24.0 + row * 3.2 + (30.0 if k % 2 else 0.0), G, 0.0 if rng.random() < 0.5 else 180.0, rng.choice(site.look["works"]))
            if rng.random() < 0.3:
                site.put("cargo_pod", f0 + 6.0 + col * 7.0, -24.0 + row * 3.2 + (30.0 if k % 2 else 0.0), G + 2.6, 0.0, rng.choice(site.look["works"]))
        site.put("cell_bank", f0 + 30.0, -22.0, G, 90.0, works)
        site.put("power_cell", f0 + 30.0, 22.0, G, 90.0, works)
        site.put("comm_tower", f0 + 2.0, -28.0, G, 0.0)
        for f, r in ((f0 + 2.0, -30.0), (f0 + 2.0, 30.0), (f0 + 34.0, -30.0), (f0 + 34.0, 30.0)):
            site.put("flood_pylon", f, r, G, 90.0 if r < 0 else -90.0)
        for k in range(3):
            site.spot("worker", f0 + 8.0 + k * 7.0, rng.uniform(-8.0, 8.0), (rng.uniform(-1, 1), rng.uniform(-1, 1)), note="in the cargo yard")
    views_for(site, end, pad_f, f0 + 16.0)


def outpost(site):
    """An outpost: compact frontier hub with a defended landing pad, a cantilevered command block overlooking
    the central square, a watch/control tower on wealthier sites, and a utility apron behind."""
    rng = site.rng
    foot = landing_pad(site, "pad_main", -22.0, 0.0, 24, gantry=False, blast=True)
    site.pave(-2, 6, -3, 3)
    site.paths.append({"name": "square", "closed": True, "points": [[-4.0, -8.0, G], [20.0, -8.0, G], [20.0, 8.0, G], [-4.0, 8.0, G]]})
    # Security barricades flanking the apron entrance from the pad
    for r_b in (-8.5, 8.5):
        site.put("barricade", -7.5, r_b, G, 90.0)
    doors = []
    doors.append(("bar", site.building("bar", 1, -6, 3, 3, "e", "bar", storeys=2 if site.wealth >= 1 else 1)[0]))
    doors.append(("office", site.building("office", 6, -2, 2, 4, "s", "office", storeys=2, cantilever=site.wealth >= 1, crown=True)[0]))
    doors.append(("shop", site.building("shop", 0, 3, 2, 2, "w", "shop")[0]))
    doors.append(("workshop", site.building("workshop", 3, 3, 3, 3, "w", "workshop")[0]))
    for k in range(rng.randint(2, 4)):
        doors.append(("hab", site.building(f"hab_{k}", 9 + (k // 2) * 3, -5 + (k % 2) * 6, 2, 2, "e" if k % 2 == 0 else "w", "hab")[0]))
    site.pave(8, 9 + ((rng.randint(2, 4) + 1) // 2) * 3, -1, 1)
    # Industrial utility apron on the west flank
    site.pave(-2, 6, -9, -6, site.look["ground"], yard=True)
    works = rng.choice(site.look["works"])
    if site.wealth >= 1:
        site.put("control_tower", -6.0, 18.0, G, 180.0)
    site.put("comm_tower", 30.0, -14.0, G, 0.0)
    site.put("power_cell", -4.0, -24.0, G, 0.0, works)
    site.put("cryo_tank", 8.0, -30.0, G, 0.0, works)
    if rng.random() < 0.6:
        site.put("cryo_tank", 17.0, -30.0, G, 90.0, works)
    site.put("sensor_dome", 24.0, 22.0, G, 0.0)
    site.put("kiosk", 10.0, 0.0, G, rng.choice((0.0, 180.0))) if site.wealth > 0 else site.put("cargo_cases", 10.0, 0.5, G, 20.0)
    for f, r, yaw in ((-1.0, -11.0, 0.0), (-1.0, 11.0, 180.0), (23.0, -11.0, 0.0), (23.0, 11.0, 180.0)):
        site.put("light_pylon", f, r, G, yaw)
    for f in (4.0, 16.0):
        site.put("bench" if site.wealth > 0 else "canisters", f, -10.6, G, 0.0)
        site.put("planter" if site.wealth > 1 else "bollard", f, 10.6, G, 180.0)
    site.paths.append({"name": "from_the_pad", "closed": False, "points": [foot, [-4.0, 0.0, G], [6.0, 0.0, G]]})
    site.player_spots["arrivals"] = {"point": [-3.0, 0.0, G], "facing": [1.0, 0.0, 0.0], "note": "coming up from the pad into the square"}
    site.player_spots["bike_parking"] = {"point": [-5.0, 9.0, G], "facing": [1.0, 0.0, 0.0], "note": "at the square's south-east corner"}
    site.approach = {"point": [-22.0 - 900.0, 0.0, 230.0], "facing": [0.97, 0.0, -0.242], "note": "from the south: the pad nearest, the square behind it"}
    people(site, doors, foot)
    site.views = [
        {"name": "aerial_sw", "eye": [-55.0, -60.0, 45.0], "target": [14.0, 0.0, 4.0], "lens": 32.0},
        {"name": "aerial_ne", "eye": [75.0, 60.0, 45.0], "target": [12.0, 0.0, 4.0], "lens": 32.0},
        {"name": "street", "eye": [-8.0, 2.0, 1.7], "target": [20.0, -1.0, 3.6], "lens": 22.0},
        {"name": "corner", "eye": [18.0, 8.0, 2.4], "target": [4.0, -9.0, 2.6], "lens": 24.0},
        {"name": "works", "eye": [-10.0, -44.0, 6.0], "target": [14.0, -18.0, 5.0], "lens": 28.0},
    ]


def town(site):
    """A town: a grand sci-fi port settlement with a control tower overlooking the pad, a triumphal boulevard arch,
    2-3 storey canted buildings with balconies and skybridges, high-rise landmark towers (4-7 storeys) anchoring the
    skyline, an elevated civic terrace climbed by grand stairs to a vaulted town hall, and a cargo yard."""
    rng = site.rng
    foot = landing_pad(site, "pad_main", -28.0, 0.0, 40, gantry=True, blast=True)
    site.pave(-2, 1, -5, 5)
    # Air-traffic control tower overlooking the landing pad
    site.put("control_tower", -12.0, -26.0, G, 0.0)
    uses = ["bar", "shop", "shop", "office", "shop", "hab", "hab", "shop", "office", "hab"]
    rng.shuffle(uses)
    uses = ["bar", "shop"] + uses[:rng.randint(5, 8)]
    high = {"office": 3 if site.wealth > 2 else 2, "hab": 3 if site.wealth > 1 else 2, "shop": 2, "bar": 2 if site.wealth > 1 else 1}
    end, doors = lots(site, uses, 1, -3, 3, storeys_of=high, square=True)
    street(site, -2, end + 3, -3, 3)
    dress_street(site, 4.0, end * M, -3 * M + 3.4, 3 * M - 3.4)
    # The green promenade down the middle: terraced planters, benches, signs.
    f = 6.0
    while f < end * M - 4.0:
        if not any(a - 6.0 < f < b + 2.0 for a, b in site.squares):
            site.put("planter", f, 0.0, G, 90.0)
            site.put("bench", f + 2.4, 0.0, G, rng.choice((0.0, 180.0)))
            if int(f) % 3 == 0:
                site.put("sign_pylon", f + 4.6, 0.0, G, 90.0)
        f += rng.choice((7.0, 9.0))
    # Grand entrance arch at the foot of the boulevard
    if site.wealth >= 2:
        site.put("monument_arch", 2.0, 0.0, G, 0.0)
    else:
        gateway(site, 2.0, 12.0)
    # Elevated civic terrace at the head of the boulevard, climbed via twin grand_stairs
    t_i0 = end + 3
    t_u = site.terrace(t_i0, t_i0 + 6, -5, 5, stairs=[("s", 3), ("s", 6)])
    # Grand vaulted Town Hall standing on the elevated terrace, enterable!
    hall = site.building("hall", t_i0 + 2, -3, 3, 6, "s", "office", storeys=3 if site.wealth > 1 else 2,
                         family="plaza" if site.wealth > 0 else "hab", base=t_u, allow_enter=True,
                         vault=site.wealth >= 1, chamfer=True, cantilever=True)
    doors.append(("office", hall[0]))
    # Monumental 5-7 storey sci-fi towers framing the civic skyline!
    h_main = 5 + site.wealth
    site.tower("civic_tower_w", t_i0 + 1, -9, 3, 3, "e", storeys=h_main, spire=True)
    site.tower("civic_tower_e", t_i0 + 1, 6, 3, 3, "w", storeys=max(4, h_main - 1), spire=site.wealth >= 2)
    if site.wealth >= 2:
        # Mid-boulevard landmark tower behind the east side
        site.tower("mid_tower_e", max(4, end // 2), 9, 3, 3, "w", storeys=max(4, h_main - 2), spire=False)
    site.put("comm_tower", (t_i0 + 4) * M, 32.0, G, 0.0)
    # Cross-street east residential/commercial wing
    cross_i = max(3, end // 3)
    site.pave(cross_i, cross_i + 2, 3, 12)
    doors.append(("shop", site.building("east_wing_shop", cross_i - 2, 7, 2, 3, "n", "shop", storeys=2, cantilever=True)[0]))
    doors.append(("clinic", site.building("east_wing_clinic", cross_i + 2, 7, 2, 3, "s", "clinic", storeys=2)[0]))
    # Behind the west side: industrial cargo yard (yard_tile), warehouses, lifter and pods.
    yard = rng.choice(site.look["works"])
    site.pave(2, 12, -16, -10, site.look["ground"], yard=True)
    for k in range(2):
        doors.append(("warehouse", site.building(f"warehouse_{k}", 2 + k * 5, -20, 4, 3, "e", "warehouse", family="plaza" if site.wealth >= 2 else "hab")[0]))
    site.put("cargo_lifter", 26.0, -56.0, G, 0.0, yard)
    for k in range(rng.randint(4, 8)):
        site.put("cargo_pod", 12.0 + (k % 4) * 7.0, -48.0 - (k // 4) * 3.2, G, 0.0 if k % 2 else 180.0, yard)
    site.put("power_cell", 44.0, -52.0, G, 0.0, yard)
    site.put("kiosk", -4.0, 14.0, G, 180.0)
    site.put("kiosk", -4.0, -14.0, G, 0.0)
    site.paths.append({"name": "from_the_pad", "closed": False, "points": [foot, [-4.0, 0.0, G], [6.0, 3.0, G]]})
    site.player_spots["arrivals"] = {"point": [-3.0, 3.0, G], "facing": [1.0, 0.0, 0.0], "note": "at the foot of the street, coming up from the pad"}
    site.player_spots["bike_parking"] = {"point": [-5.0, -12.0, G], "facing": [1.0, 0.0, 0.0], "note": "on the apron's west side"}
    site.approach = {"point": [-28.0 - 900.0, 0.0, 230.0], "facing": [0.97, 0.0, -0.242], "note": "from the south: the pad nearest, the towered boulevard running away behind it"}
    people(site, doors, foot)
    views_for(site, t_i0 + 4, -28.0, (t_i0 + 2) * M)


def station(site):
    """A true orbital station in space (`in_orbit = True`): two-storey ribbed interior concourse with side airlock
    doors and upper observation balconies, surrounded by monumental orbital superstructure — deep under-deck keel
    spine, armored flight-deck hull skirt, sweeping thermal radiator wings, twin solar collector arrays, extended
    orbital docking arms, external fusion reactor pods, dorsal sensor spire, and a 20m hooded hangar approach arch."""
    rng = site.rng
    site.in_orbit = True
    ni, half = rng.choice((12, 14, 16)), 4
    f1, r0, r1 = ni * M, -half * M, half * M
    site.pave(0, ni, -half, half, site.look["ground"])
    shell = "station_hull" if site.wealth >= 1 else rng.choice(site.look["hab"])
    works_look = rng.choice(site.look["works"])
    top = G + 2 * H
    dock_i = ni // 2

    def bulkhead(side, k, count, f, r):
        yaw = SIDES[OPPOSITE[side]][1]
        for storey in range(2):
            u = G + storey * H
            gate = side == "s" and k in (count // 2 - 1, count // 2)
            if gate and storey == 0:
                if k == count // 2 - 1:
                    site.put("deck_wall_gate", f, r + M / 2, u, yaw, shell)
                continue
            if side == "n" and 0 < k < count - 1:
                block = "deck_wall_port"
            elif storey == 0 and side in "ew" and k == dock_i:
                block = "deck_wall_door"                     # pressure airlock doorway leading to orbital docking arm
            elif storey == 1:
                block = "deck_wall_port" if rng.random() < 0.30 else "deck_wall_upper"
            else:
                block = rng.choice(("deck_wall", "deck_wall", "deck_wall_tech"))
            site.put(block, f, r, u, yaw, shell)
            if k > 0 and not (gate and storey == 0) and not (side == "s" and k == count // 2 + 1 and storey == 0):
                back = turn(yaw, -M / 2, 0.0) if side in "ne" else turn(yaw, M / 2, 0.0)
                site.put("deck_rib", f + back[0], r + back[1], u, yaw, shell)

    for j in range(2 * half):
        bulkhead("n", j, 2 * half, f1, r0 + (j + 0.5) * M)
        bulkhead("s", j, 2 * half, 0.0, r0 + (j + 0.5) * M)
    for i in range(ni):
        bulkhead("e", i, ni, (i + 0.5) * M, r1)
        bulkhead("w", i, ni, (i + 0.5) * M, r0)
    for i in range(ni):
        for j in range(-half, half):
            site.put("deck_ceiling", (i + 0.5) * M, (j + 0.5) * M, top, 0.0, shell)

    # Exterior hall cladding: buttresses, corner towers, cornice, hangar mouth portal
    for j in range(1, 2 * half):
        r = r0 + j * M
        site.put("hull_buttress", f1, r, G, SIDES["n"][1], shell)
        if abs(r) > 6.0:
            site.put("hull_buttress", 0.0, r, G, SIDES["s"][1], shell)
    for i in range(1, ni):
        if i == dock_i:
            continue                                         # clear for hull_dock_arm root
        site.put("hull_buttress", i * M, r1, G, SIDES["e"][1], shell)
        site.put("hull_buttress", i * M, r0, G, SIDES["w"][1], shell)
    for (f, r), yaw in (((f1, r1), 0.0), ((0.0, r1), 90.0), ((0.0, r0), 180.0), ((f1, r0), -90.0)):
        site.put("hull_corner", f, r, G, yaw, shell)
    for j in range(2 * half):
        site.put("hull_cornice", f1, r0 + (j + 0.5) * M, top, SIDES["n"][1], shell)
        site.put("hull_cornice", 0.0, r0 + (j + 0.5) * M, top, SIDES["s"][1], shell)
    for i in range(ni):
        site.put("hull_cornice", (i + 0.5) * M, r1, top, SIDES["e"][1], shell)
        site.put("hull_cornice", (i + 0.5) * M, r0, top, SIDES["w"][1], shell)
    site.put("hull_portal", 0.0, 0.0, G, SIDES["s"][1], shell)

    # --- MONUMENTAL ORBITAL SUPERSTRUCTURE ---
    # 1. Deep under-deck keel spine running the full length of flight deck + concourse, with prow/stern caps
    f_k = -52.0
    while f_k <= f1 - 4.0:
        site.put("hull_keel", f_k, 0.0, G, 0.0, shell)
        f_k += 8.0
    site.put("hull_keel_cap", -60.0, 0.0, G, 180.0, shell)
    site.put("hull_keel_cap", f1 + 4.0, 0.0, G, 0.0, shell)
    # Parallel outboard keel spines under concourse & flight deck
    for side in (-1.0, 1.0):
        for f_ok in range(4, int(f1), 8):
            site.put("hull_keel", float(f_ok), side * 12.0, G, 0.0, shell)
        for f_dk in (-52.0, -44.0, -36.0, -28.0, -20.0, -12.0):
            site.put("hull_keel", f_dk, side * 24.0, G, 0.0, shell)

    # 2. Thick armored flight-deck hull skirt & corner bastions wrapping the pad deck (-64..0, -36..36)
    for f_s in (-60.0, -52.0, -44.0, -36.0, -28.0, -20.0, -12.0, -4.0):
        site.put("hull_deck_skirt", f_s, 36.0, G, 0.0, shell)
        site.put("hull_deck_skirt", f_s, -36.0, G, 180.0, shell)
    for r_s in (-32.0, -24.0, -16.0, -8.0, 0.0, 8.0, 16.0, 24.0, 32.0):
        site.put("hull_deck_skirt", -64.0, r_s, G, 90.0, shell)
    for r_s in (-32.0, -24.0, 24.0, 32.0):
        site.put("hull_deck_skirt", 0.0, r_s, G, -90.0, shell)
    for (fc, rc), yaw in (((0.0, 36.0), 0.0), ((-64.0, 36.0), 90.0), ((-64.0, -36.0), 180.0), ((0.0, -36.0), -90.0)):
        site.put("hull_deck_corner", fc, rc, G, yaw, shell)

    # 3. Sweeping thermal radiator wings on port & starboard aft flanks
    for side, yaw in ((1.0, 0.0), (-1.0, 180.0)):
        site.put("hull_radiator", f1 - 8.0, side * r1, G + 3.6, yaw, works_look)
        site.put("hull_radiator", f1 - 18.0, side * r1, G + 3.6, yaw, works_look)
        # 4. Sweeping solar/energy collector wing arrays on mid/forward flanks & outboard flight deck
        site.put("hull_solar_wing", 12.0, side * r1, G + 5.2, yaw, shell)
        site.put("hull_solar_wing", -44.0, side * 36.0, G - 0.8, yaw, shell)
        # 5. Extended orbital docking arms aligned with interior deck_wall_door airlocks
        site.put("hull_dock_arm", (dock_i + 0.5) * M, side * r1, G, yaw, shell)

    # 6. External fusion reactor pods mounted aft of the concourse + dorsal stern
    for r_p in (-10.0, 10.0):
        site.put("hull_reactor_pod", f1 + 4.5, r_p, G, 0.0, works_look)
    site.put("hull_reactor_pod", f1 - 6.0, 0.0, top + 0.34, 0.0, works_look)

    # 7. Monumental dorsal orbital comms/sensor spire mast
    site.put("hull_spire", 12.0, 0.0, top + 0.34, 0.0, shell)

    # 8. Monumental 20m hooded hangar approach arch framing the landing pad mouth
    site.put("hull_hangar_arch", -10.0, 0.0, G, 0.0, shell)

    # Dorsal roof plant around the spire
    roof_cells = [(i, j) for i in range(1, ni - 1) for j in range(-half + 1, half - 1) if not (1 <= i <= 5 and -1 <= j <= 1) and i < ni - 3]
    rng.shuffle(roof_cells)
    for index, (i, j) in enumerate(roof_cells[:ni // 2]):
        what = ("sensor_dome", "collector", "roof_unit", "roof_cell", "roof_stack", "collector")[index % 6]
        site.put(what, (i + 0.5) * M, (j + 0.5) * M, top + 0.34, rng.choice((0.0, 90.0)), shell)

    # Rich multi-bay interior concourse: shops down both sides, bar across head, mezzanine balconies, holo centerpiece
    doors = []
    uses = ["shop", "office", "shop", "workshop" if site.wealth < 2 else "shop", "shop", "hab", "shop", "office"]
    rows = {"w": 1, "e": 1}
    for index, use in enumerate(uses):
        side = "w" if rows["w"] <= rows["e"] else "e"
        n = 2 if use != "workshop" else 3
        if rows[side] + n > ni - 4:
            continue
        if rows[side] <= dock_i < rows[side] + n:
            rows[side] = dock_i + 1                          # keep docking-arm airlock clear!
            if rows[side] + n > ni - 4:
                continue
        doors.append((use, site.building(f"{use}_{index}", rows[side], -half if side == "w" else half - 2, n, 2, "e" if side == "w" else "w", use, dress=False)[0]))
        rows[side] += n + rng.choice((0, 1))
    doors.append(("bar", site.building("bar", ni - 3, -2, 2, 4, "s", "bar", dress=False)[0]))
    # Central concourse navigation holo_table + terraced planters + seating
    site.put("holo_table", (dock_i + 0.5) * M, 0.0, G, 0.0, shell)
    f = 5.0
    while f < f1 - 16.0:
        if abs(f - (dock_i + 0.5) * M) > 4.0:
            site.put("planter", f, 0.0, G, 90.0)
            site.put("bench", f + 2.4, 0.0, G, rng.choice((0.0, 180.0)))
            if rng.random() < 0.4:
                site.put("kiosk", f + 5.4, rng.choice((-2.5, 2.5)), G, 90.0)
            elif rng.random() < 0.5:
                site.put("table_set", f + 5.2, 0.0, G, 0.0)
        f += 8.0
    site.put("sign_pylon", 3.0, -5.0, G, -90.0)
    site.put("sign_pylon", 3.0, 5.0, G, -90.0)

    # Exterior armored flight deck & landing pad
    site.pave(-16, 0, -9, 9, site.look["ground"], yard=True)
    foot = landing_pad(site, "pad_1", -34.0, 0.0, 40, nose=(-1.0, 0.0), gantry=True, blast=True)
    site.put("control_tower", -8.0, 26.0, G, 180.0, shell)
    for r in (-24.0, 24.0):
        site.put("cargo_pod", -8.0, r if r < 0 else -24.0, G, 90.0, works_look) if r < 0 else None
        site.put("cargo_cases", -5.0, r * 0.6, G, 0.0)
    site.spot("dock_master", 4.0, 3.0, (-1.0, 0.0), note="inside the hangar mouth, watching the deck")
    site.spot("guard", 3.0, -3.0, (-1.0, 0.0), note="at the hangar mouth")
    people(site, doors, foot)
    site.paths.append({"name": "concourse", "closed": True, "points": [[4.0, -4.0, G], [f1 - 14.0, -4.0, G], [f1 - 14.0, 4.0, G], [4.0, 4.0, G]]})
    site.paths.append({"name": "from_the_pad", "closed": False, "points": [foot, [-6.0, 0.0, G], [5.0, 0.0, G]]})
    site.player_spots["arrivals"] = {"point": [3.0, 0.0, G], "facing": [1.0, 0.0, 0.0], "note": "just inside the hangar mouth"}
    site.player_spots["bike_parking"] = {"point": [-6.0, 12.0, G], "facing": [1.0, 0.0, 0.0], "note": "on the pad deck by the mouth"}
    site.approach = {"point": [-34.0 - 900.0, 0.0, 230.0], "facing": [0.97, 0.0, -0.242], "note": "approaching the orbital station flight deck"}
    site.views = [
        {"name": "hall", "eye": [2.5, 1.0, 1.7], "target": [f1, -1.0, 4.0], "lens": 20.0},
        {"name": "hall_back", "eye": [f1 - 14.0, -2.0, 1.7], "target": [0.0, 1.0, 3.0], "lens": 20.0},
        {"name": "hall_high", "eye": [6.0, r1 - 3.0, 6.2], "target": [f1 - 8.0, r0 + 6.0, 1.0], "lens": 20.0},
        {"name": "deck", "eye": [-62.0, 28.0, 12.0], "target": [4.0, 0.0, 6.0], "lens": 26.0},
        {"name": "aerial_sw", "eye": [-115.0, -105.0, 68.0], "target": [0.0, 0.0, 4.0], "lens": 30.0},
        {"name": "aerial_ne", "eye": [f1 + 85.0, 95.0, 62.0], "target": [0.0, 0.0, 4.0], "lens": 30.0},
    ]


def starport(site):
    """A grand regional starport hub: twin 40m heavy landing pads and a 24m courier pad overlooked by a central
    control tower, framed by gantries and blast deflectors; a triumphal arch opening onto a wide boulevard flanked
    by 5-9 storey skyscrapers, cross-street commercial plazas, and an elevated grand concourse terrace climbed by
    twin grand staircases to the vaulted Starport Terminal Hall."""
    rng = site.rng
    # --- Landing Apron: Twin 40m heavy pads (west & east) + central 24m courier pad ---
    foot_w = landing_pad(site, "pad_west", -32.0, -32.0, 40, nose=(-1.0, 0.0), gantry=True, blast=True)
    foot_e = landing_pad(site, "pad_east", -32.0, 32.0, 40, nose=(-1.0, 0.0), gantry=True, blast=True)
    foot_c = landing_pad(site, "pad_courier", -24.0, 0.0, 24, nose=(-1.0, 0.0), gantry=False, blast=False)
    # Broad paved arrival apron joining all three pads
    site.pave(-3, 2, -12, 12)
    site.pave(-13, -3, -13, 13, site.look["ground"], yard=True)
    # Central landmark Air-Traffic Control Tower overlooking the entire flight line
    site.put("control_tower", -6.0, -24.0, G, 0.0)
    site.put("control_tower", -6.0, 24.0, G, 180.0)
    # Security barricades along outer flight-line flanks
    for r_b in (-42.0, -38.0, 38.0, 42.0):
        site.put("barricade", -8.0, r_b, G, 90.0)

    # --- Grand Triumphal Boulevard Arch ---
    site.put("monument_arch", 4.0, 0.0, G, 0.0)
    site.put("kiosk", -4.0, -14.0, G, 0.0)
    site.put("kiosk", -4.0, 14.0, G, 180.0)

    # --- Main Commercial Boulevard + Cross-Street Plazas ---
    uses = ["bar", "shop", "office", "shop", "bar", "shop", "office", "hab"]
    high = {"office": 3, "hab": 3, "shop": 2, "bar": 2}
    end, doors = lots(site, uses, 2, -3, 3, storeys_of=high, square=True)
    street(site, -2, end + 3, -3, 3)
    dress_street(site, 6.0, end * M, -3 * M + 3.4, 3 * M - 3.4)
    # Promenade planters, benches & sign pylons down boulevard center
    f = 10.0
    while f < end * M - 4.0:
        if not any(a - 6.0 < f < b + 2.0 for a, b in site.squares):
            site.put("planter", f, 0.0, G, 90.0)
            site.put("bench", f + 2.6, 0.0, G, rng.choice((0.0, 180.0)))
            if int(f) % 2 == 0:
                site.put("sign_pylon", f + 5.0, 0.0, G, 90.0)
        f += 8.0

    # --- Elevated Upper Concourse Terrace + Vaulted Grand Starport Terminal Hall ---
    t_i0 = end + 3
    t_u = site.terrace(t_i0, t_i0 + 8, -6, 6, stairs=[("s", 3), ("s", 8), ("w", 2), ("e", 2)])
    # Grand vaulted Starport Terminal Hall standing on the elevated terrace (enterable!)
    term = site.building("terminal_hall", t_i0 + 2, -4, 4, 8, "s", "office", storeys=3, family="plaza",
                         base=t_u, allow_enter=True, vault=True, cantilever=True, chamfer=True)
    doors.append(("office", term[0]))
    # Monument & planters on the elevated terrace forecourt
    site.put("monument", (t_i0 + 1) * M, 0.0, t_u, 22.5)
    for r_p in (-16.0, -8.0, 8.0, 16.0):
        site.put("planter", (t_i0 + 1) * M, r_p, t_u, 90.0)

    # --- Monumental Starport Skyline: 5 to 9 Storey Sci-Fi Towers! ---
    t_pal = site.look["tower_set"]
    # Twin flagship spires framing the elevated terminal concourse
    site.tower("spire_nw", t_i0 + 2, -11, 4, 4, "e", storeys=8 if site.wealth >= 3 else 6, palette=t_pal[0], spire=True)
    site.tower("spire_ne", t_i0 + 2, 7, 4, 4, "w", storeys=9 if site.wealth >= 3 else 7, palette=t_pal[-1], spire=True)
    # Mid-skyline corporate/hotel towers flanking the boulevard
    mid_i = max(4, end // 2 - 2)
    site.tower("tower_sw", 3, -11, 3, 3, "e", storeys=5 + (site.wealth >= 3), palette=t_pal[-1], spire=False)
    site.tower("tower_se", 3, 8, 3, 3, "w", storeys=6 + (site.wealth >= 3), palette=t_pal[0], spire=True)
    site.tower("tower_mw", mid_i, -12, 3, 3, "e", storeys=5, palette=t_pal[0], spire=False)
    site.tower("tower_me", mid_i, 9, 3, 3, "w", storeys=6, palette=t_pal[-1], spire=False)

    # --- Cargo & Logistics Annex off West Flank ---
    yard_pal = rng.choice(site.look["works"])
    site.pave(4, 14, -22, -14, site.look["ground"], yard=True)
    for k in range(2):
        doors.append(("warehouse", site.building(f"cargo_bay_{k}", 4 + k * 5, -26, 4, 3, "e", "warehouse", family="plaza")[0]))
    site.put("cargo_lifter", 32.0, -72.0, G, 0.0, yard_pal)
    for k in range(8):
        site.put("cargo_pod", 18.0 + (k % 4) * 7.0, -64.0 - (k // 4) * 3.4, G, 0.0 if k % 2 else 180.0, yard_pal)
    site.put("power_cell", 50.0, -68.0, G, 0.0, yard_pal)
    site.put("radiator_array", 50.0, -76.0, G, 0.0, yard_pal)

    # Walkways connecting all 3 pads to the boulevard
    site.paths.append({"name": "from_pad_courier", "closed": False, "points": [foot_c, [-4.0, 0.0, G], [8.0, 0.0, G]]})
    site.paths.append({"name": "from_pad_west", "closed": False, "points": [foot_w, [-6.0, -24.0, G], [-4.0, 0.0, G]]})
    site.paths.append({"name": "from_pad_east", "closed": False, "points": [foot_e, [-6.0, 24.0, G], [-4.0, 0.0, G]]})
    site.player_spots["arrivals"] = {"point": [-3.0, 0.0, G], "facing": [1.0, 0.0, 0.0], "note": "at the starport arrival concourse looking through the grand arch"}
    site.player_spots["bike_parking"] = {"point": [-6.0, -14.0, G], "facing": [1.0, 0.0, 0.0], "note": "on the west arrival apron"}
    site.approach = {"point": [-32.0 - 900.0, 0.0, 260.0], "facing": [0.96, 0.0, -0.28], "note": "approaching the regional starport: twin pads and towering skyline ahead"}
    people(site, doors, foot_c)
    views_for(site, t_i0 + 5, -32.0, (t_i0 + 2) * M)


TEMPLATES = {"mining_camp": mining_camp, "refinery": refinery, "trade_post": trade_post, "outpost": outpost, "town": town, "station": station, "starport": starport}

# The trial places: one of each kind at different wealth, and the same kind twice from different dice.
TRIALS = [
    ("trial_mine_poor", "Scree", "mining_camp", 0, 11),
    ("trial_mine_plain", "Harrow Deep", "mining_camp", 1, 12),
    ("trial_mining_camp", "Vane Deep", "mining_camp", 2, 13),
    ("trial_refinery", "Calder Works", "refinery", 2, 21),
    ("trial_refinery_poor", "Ash Run", "refinery", 0, 22),
    ("trial_trade", "Wend", "trade_post", 2, 31),
    ("trial_trade_rich", "Solace", "trade_post", 3, 32),
    ("trial_outpost", "Tern", "outpost", 1, 41),
    ("trial_outpost_poor", "Gall", "outpost", 0, 42),
    ("trial_town", "Verity", "town", 3, 51),
    ("trial_town_plain", "Ostler", "town", 1, 52),
    ("trial_station", "Tallow Reach", "station", 2, 61),
    ("trial_station_poor", "Cinderhook", "station", 0, 62),
    ("trial_starport", "Meridian Gate", "starport", 3, 71),
]


NAME_HEADS = ["Har", "Cal", "Ost", "Ver", "Tal", "Cin", "Wen", "Sol", "Gal", "Ter", "Ash", "Scree", "Mor", "Kes", "Bryn", "Dun", "Ful", "Hale", "Ith", "Jor", "Lan", "Nev", "Orm", "Pell", "Quar", "Rook",
              "Sable", "Thorn", "Ul", "Vane", "Wick", "Yar", "Zeb", "Ald", "Bex", "Corr", "Dray", "Esk", "Fenn", "Grist"]
NAME_TAILS = ["row", "der", "ler", "ity", "low", "hook", "d", "ace", "l", "n", "wick", "stead", "mouth", "ford", "holt", "gate", "by", "ham", "more", "field", "wall", "reach", "fall", "hope", "end"]
NAME_AFTER = {"mining_camp": ["Deep", "Cut", "Shaft", "Diggings", "Lode", ""], "refinery": ["Works", "Run", "Stills", "Crackers", ""], "trade_post": ["Market", "Cross", "Exchange", "", ""],
              "outpost": ["", "", "Post", "Watch", "Light"], "town": ["", "", "", "Landing", "Rise"], "station": ["Reach", "Station", "Ring", "Anchorage", "Dock"],
              "starport": ["Starport", "Hub", "Port", "Concourse", "Gate"]}


def place_name(kind, rng):
    """A name for a place, of the sort the trial places have."""
    name = rng.choice(NAME_HEADS) + rng.choice(NAME_TAILS)
    after = rng.choice(NAME_AFTER[kind])
    return f"{name} {after}".strip()


def batch(kind, count, wealth=None, first_seed=1000):
    """A run of places of one kind: (name, title, kind, wealth, seed) each, the wealth spread as such places' is
    unless one is asked for (most mining camps are poor, most towns are not)."""
    usual = {"mining_camp": (0, 0, 1, 1, 1, 2), "refinery": (0, 1, 1, 2, 2), "trade_post": (1, 2, 2, 2, 3), "outpost": (0, 0, 1, 1),
             "town": (1, 2, 2, 3, 3), "station": (0, 1, 2, 2, 3), "starport": (2, 3, 3, 3)}[kind]
    made = []
    for index in range(count):
        seed = first_seed + index * 7919 % 100003
        rng = random.Random(seed * 31 + len(kind))
        made.append((f"gen_{kind}_{index:03d}", place_name(kind, rng), kind, usual[rng.randrange(len(usual))] if wealth is None else wealth, seed))
    return made


def generate(name, title, kind, wealth, seed, catalogue):
    site = Site(name, title, seed, catalogue, wealth, kind)
    TEMPLATES[kind](site)
    return site.report()


def main():
    arguments = sys.argv[1:]
    out = arguments[arguments.index("--out") + 1] if "--out" in arguments else os.path.join(PROJECT, "SourceAssets", "generated", "sites")
    only = arguments[arguments.index("--only") + 1].split(",") if "--only" in arguments else None
    blocks = arguments[arguments.index("--blocks") + 1] if "--blocks" in arguments else os.path.join(PROJECT, "SourceAssets", "generated", "blocks")
    with open(os.path.join(blocks, "blocks.json")) as handle:
        catalogue = json.load(handle)
    os.makedirs(out, exist_ok=True)
    wanted = TRIALS
    if "--batch" in arguments:
        # --batch mining_camp:12 (or mining_camp:12:0 for all of wealth 0): a run of generated places in place of the trials.
        parts = arguments[arguments.index("--batch") + 1].split(":")
        wanted = batch(parts[0], int(parts[1]), int(parts[2]) if len(parts) > 2 else None)
    for name, title, kind, wealth, seed in wanted:
        if only and name not in only:
            continue
        report = generate(name, title, kind, wealth, seed, catalogue)
        with open(os.path.join(out, name + ".json"), "w") as handle:
            json.dump(report, handle)
        counts = report["counts"]
        print(f"{name}: {title}, a {kind} of wealth {wealth} (pad {report['plan']['pad']}, works {report['plan']['works']}): {counts['instances']} blocks of {counts['kinds_of_block']} kinds, "
              f"{counts['triangles_if_all_drawn']} triangles, {len(report['npc_spots'])} places for people, {len(report['lights'])} lamps, "
              f"{len(report['enterable'])} buildings to go into")


if __name__ == "__main__":
    main()
