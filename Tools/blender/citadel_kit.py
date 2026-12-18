"""The toolkit make_citadel.py builds with (the Bastion's citadel_kit.py, copied so the two ships do not depend on each other).

It is the Halcyon's toolkit (halcyon_kit.py, copied here so the two ships do not depend on each
other): the station's solids, buckets, lettering, colliders, UVs, wear and ray probes
(station_kit.py) with the ship's material slots, plus the ship helpers lifted out of
make_ship_v3.py by name (see `borrow`). After it come the small things the Halcyon's fit-out
shares (copied from halcyon_props.py, halcyon_rooms.py and halcyon_outside.py): the report's
registers, junction boxes, conduits, lockers, consoles, wall-bay details and the landing gear leg.

* Ship space, metres: F forward, R right, U up. In Blender the nose points along -Y and up is +Z:
  ship (f, r, u) is Blender (-r, -f, u), as for the Wyvern.
* Three slots are added to the Wyvern's: deck_plate, pad_paint and field_glow, with the values
  the station gives them (station_kit.SURFACES).
"""

import ast
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import station_kit as _sk                                       # noqa: E402
from station_kit import *                                       # noqa: E402,F401,F403
from station_kit import SURFACES, SLOTS, KINDS, TRI_FACTOR, BUCKETS, TALLY, COLLIDERS, Context, BOX_FACES   # noqa: E402
from citadel_plan import EYE, GEAR, NAME, SLAB                        # noqa: E402,F401

# Material slots: the Wyvern's, in the Wyvern's order, with the colour used in the previews.
SLOT_COLOURS = {
    "hull_primary": (0.60, 0.62, 0.62), "hull_secondary": (0.19, 0.23, 0.27), "hull_accent": (0.85, 0.30, 0.04),
    "armor_dark": (0.055, 0.06, 0.065), "metal_bare": (0.48, 0.48, 0.50), "metal_dark": (0.12, 0.12, 0.13),
    "glass": (0.10, 0.22, 0.26), "interior_panel": (0.42, 0.44, 0.45), "interior_dark": (0.10, 0.105, 0.115),
    "floor_grate": (0.16, 0.165, 0.17), "seat_fabric": (0.09, 0.10, 0.13), "screen": (0.05, 0.75, 0.85),
    "light_white": (1.0, 0.96, 0.86), "light_red": (1.0, 0.08, 0.05), "light_green": (0.1, 1.0, 0.25),
    "engine_glow": (0.35, 0.75, 1.0), "hazard": (0.92, 0.72, 0.05), "decal_dark": (0.03, 0.03, 0.035),
    "rubber": (0.025, 0.025, 0.028),
    "display_left": (0.04, 0.42, 0.50), "display_centre": (0.04, 0.42, 0.50), "display_right": (0.04, 0.42, 0.50),
    # New for the carrier (the station's values): the hangar deck, painted deck markings, the atmosphere field's rim.
    "deck_plate": (0.25, 0.26, 0.28), "pad_paint": (0.86, 0.86, 0.82), "field_glow": (0.30, 0.85, 1.0),
}
NEW_SLOTS = ("deck_plate", "pad_paint", "field_glow")
GLOWING = ("screen", "light_white", "light_red", "light_green", "engine_glow", "display_left", "display_centre", "display_right", "field_glow")
for _name in list(SURFACES):
    if _name not in SLOT_COLOURS:
        del SURFACES[_name]
for _name, _colour in SLOT_COLOURS.items():
    if _name not in SURFACES:
        SURFACES[_name] = (_colour, _colour, 0.0, 0.5, (1.0, 1.0, 1.0) if _name in GLOWING else None, 0.0, False)
SLOTS[:] = list(SLOT_COLOURS)

# How each bucket's edges are finished: bevel width (m), bevel segments, the angle (degrees) an
# edge must turn through before it is bevelled and shaded hard, and the width of the wear loop set
# into its big faces (0 = none).
KINDS.clear()
KINDS.update({
    "shell": (0.0, 0, 28.0, 0.0),     # the hull shell under the plating (mirrored and welded on the centreline)
    "mass": (0.03, 1, 24.0, 0.0),     # big plain bodies
    "plate": (0.010, 1, 16.0, 0.035),  # flat armour plates
    "curve": (0.009, 1, 32.0, 0.0),   # plates and bodies that wrap round curved forms
    "hard": (0.008, 1, 24.0, 0.03),   # boxes, brackets, frames a person stands next to
    "trim": (0.006, 1, 24.0, 0.0),    # the same without a wear loop: wall panels, furniture, machine casings
    "floor": (0.003, 1, 24.0, 0.04),  # floor and deck plates
    "round": (0.005, 1, 32.0, 0.0),   # turned parts: struts, nozzles, pipes
    "fine": (0.0025, 1, 30.0, 0.0),   # small fittings
    "soft": (0.018, 2, 24.0, 0.0),    # cushions
    "raw": (0.0, 0, 30.0, 0.0),       # no bevel: glass, screens, decals, lettering, tiny fasteners, hidden cores
})
TRI_FACTOR.update({"shell": 2.0, "mass": 3.7, "plate": 7.7, "curve": 5.0, "hard": 7.7, "trim": 5.5, "floor": 7.7,
                   "round": 4.0, "fine": 3.7, "soft": 7.0, "raw": 2.0})

Context.group = ""              # "dash" while the pilot's binnacle is built (see `grouped`)
Context.discard = False         # True while building for nothing (see `discarded`)
GROUPS = ["", "dash"]
SCRAP = {}


def bucket(kind):
    key = (kind, Context.mirror, Context.group)
    buckets = SCRAP if Context.discard else BUCKETS
    if key not in buckets:
        buckets[key] = bmesh.new()
    return buckets[key]


class discarded:
    """`with discarded():` goes through every motion of building but keeps nothing. For a stretch
    of plating that is laid again another way: the random numbers its plates draw are still drawn,
    so every plate that comes after falls exactly where it would have."""

    def __init__(self, on=True):
        self.on = on

    def __enter__(self):
        self.saved, self.tally = Context.discard, dict(TALLY)
        Context.discard = Context.discard or self.on

    def __exit__(self, *exc):
        Context.discard = self.saved
        if self.on and not self.saved:
            for bm in SCRAP.values():
                bm.free()
            SCRAP.clear()
            TALLY.clear()
            TALLY.update(self.tally)


_sk.bucket = bucket             # station_kit.emit looks its bucket up by this name

# The flight displays (see make_ship_v3.py: DISPLAY_SPECS, Facet, flight_display).
DISPLAY_ASPECT = 1.6
BEZEL_OUT = 0.006
DISPLAY_PROUD = 0.0025
DISPLAYS = []
GAME_FOV = 84.0
GAME_LENS = 18.0 / math.tan(math.radians(GAME_FOV / 2.0))
GLYPHS = {"L": "10000 10000 10000 10000 10000 10000 11111", "C": "01110 10001 10000 10000 10000 10001 01110",
          "R": "11110 10001 10001 11110 10100 10010 10001", "T": "11111 00100 00100 00100 00100 00100 00100",
          "O": "01110 10001 10001 10001 10001 10001 01110", "P": "11110 10001 10001 11110 10000 10000 10000"}

# What the report needs, filled in as the ship is built.
LIGHTS = []
NOZZLES = []
STATIONS = []
COMPONENTS = []
CONDUITS = []
BUNKS = []
NOTES = {}


class reflected:
    """`with reflected():` builds what follows on the PORT side instead: everything is mirrored in
    the centreline (R -> -R). For parts that are wanted on one side only, or differ from side to
    side (the buckets' own mirror copies both sides alike). Faces' winding does not matter (see
    emit), so mirrored solids come out right; lettering would read backwards."""

    def __init__(self, on=True):
        self.on = on

    def __enter__(self):
        self.saved = Context.matrix
        if self.on:
            Context.matrix = Matrix.Diagonal((1.0, -1.0, 1.0, 1.0)) @ self.saved

    def __exit__(self, *exc):
        Context.matrix = self.saved


def about(pivot, axis, deg):
    """The 4x4 that turns ship space `deg` degrees about an axis through `pivot` (the right-hand rule), as the game turns a moving part."""
    pivot = Vector(pivot)
    return Matrix.Translation(pivot) @ Matrix.Rotation(math.radians(deg), 4, Vector(axis).normalized()) @ Matrix.Translation(-pivot)


class turned:
    """`with turned(pivot, axis, deg):` builds what follows turned about an axis through `pivot` (in the frame being built in)."""

    def __init__(self, pivot, axis, deg):
        self.local = about(pivot, axis, deg)

    def __enter__(self):
        self.saved = Context.matrix
        Context.matrix = self.saved @ self.local

    def __exit__(self, *exc):
        Context.matrix = self.saved


def note_light(kind, point, both_sides=None):
    """Records a light for the report (and its mirror image, for parts built in pairs)."""
    p = world(point)
    LIGHTS.append({"kind": kind, "point": [round(p[0], 3), round(p[1], 3), round(p[2], 3)]})
    if Context.mirror if both_sides is None else both_sides:
        LIGHTS.append({"kind": kind, "point": [round(p[0], 3), round(-p[1], 3), round(p[2], 3)]})


def lamp(kind, slot, lo, hi):
    """A glowing block, recorded as a light."""
    box(lo, hi, slot, kind="raw")
    note_light(kind, [(a + b) / 2 for a, b in zip(lo, hi)])


def borrow(names):
    """Lifts functions and classes out of make_ship_v3.py by name and defines them here, so they
    build with this module's solids and buckets."""
    path = os.path.join(HERE, "make_ship_v3.py")
    with open(path) as handle:
        tree = ast.parse(handle.read(), path)
    found = {node.name: node for node in tree.body if isinstance(node, (ast.FunctionDef, ast.ClassDef))}
    missing = [name for name in names if name not in found]
    if missing:
        raise RuntimeError("make_ship_v3.py no longer defines " + ", ".join(missing))
    module = ast.Module(body=[found[name] for name in names], type_ignores=[])
    exec(compile(module, path, "exec"), globals())


borrow(["sgn", "Loft", "grid_values", "panelize", "fastener", "slats", "surface_detail", "armor", "chamfer_ring",
        "super_ring", "grid_solid", "step_a", "step_b", "slab_on", "on_surface", "rcs_block", "handhold", "blade_antenna",
        "pilot_seat", "crash_seat", "crate", "mfd", "switch_bank", "eye_ray", "eye_angles", "Facet", "spread",
        "flight_display", "display_uvs", "describe_display", "test_card", "grouped"])


class HullLoft(Loft):                                            # noqa: F405
    """The right-hand half of a hull: every ring runs from the keel centreline up the side to the
    roof centreline, stations run aft to forward. Which way is out follows from that order alone,
    so sections that are far from round (the engine house on its narrow keel) come out right."""

    def __init__(self, rings, inward=False):
        super().__init__(rings, closed=False)
        self.inward = inward

    def quad_normal(self, i, j):
        if (i, j) not in self.normals:
            p00, p10, p01, p11 = self.corner(i, j), self.corner(i + 1, j), self.corner(i, j + 1), self.corner(i + 1, j + 1)
            normal = (p01 - p10).cross(p11 - p00)
            if normal.length < 1e-9:
                normal = (p01 - p00).cross(p10 - p00) + (p11 - p10).cross(p11 - p01)
            normal = normal.normalized() if normal.length > 1e-12 else Vector((0.0, 0.0, 1.0))
            self.normals[(i, j)] = -normal if self.inward else normal
        return self.normals[(i, j)]


def _rows(lo, hi, metres, rim):
    """Where a plate's vertices go along one direction: its two ends, the loft's creases between
    them, and (for plates on curved forms) a rim row 5 cm in from each end. Nothing closer than
    3 cm to anything else: slivers and doubled rows would stop the bevel from working."""
    scale = metres / max(hi - lo, 1e-9)
    values = [lo, hi]
    for value in grid_values(lo, hi)[1:-1] + ([lo + 0.05 / scale, hi - 0.05 / scale] if rim and metres > 0.25 else []):
        if all(abs(value - other) * scale > 0.03 for other in values):
            values.append(value)
    return sorted(values)


def plate(loft, rect, slot, height=0.03, gap=0.012, sink=0.02, kind="plate", chamfer=None, lift=0.0):
    """One armour plate on a loft, as on the Wyvern (make_ship_v3.plate), but safe on a loft whose
    creases can fall anywhere: the patch `rect` = (a0, a1, b0, b1), pulled in by `gap` on every
    side, standing `height` proud of the surface and sunk a little into it."""
    a0, a1, b0, b1 = rect
    size_a, size_b = loft.size(rect)
    if size_a < 2.5 * gap + 0.02 or size_b < 2.5 * gap + 0.02:
        return
    a_values, b_values = _rows(a0, a1, size_a, kind == "curve"), _rows(b0, b1, size_b, kind == "curve")
    rows, cols = len(a_values), len(b_values)
    base = [[loft.point(a, b) for b in b_values] for a in a_values]
    normal = [[loft.normal(a, b, rect) for b in b_values] for a in a_values]
    moved = [[Vector(p) for p in row] for row in base]
    for i in range(rows):
        for j in range(cols):
            if i == 0:
                moved[i][j] += (base[1][j] - base[0][j]).normalized() * gap
            if i == rows - 1:
                moved[i][j] += (base[-2][j] - base[-1][j]).normalized() * gap
            if j == 0:
                moved[i][j] += (base[i][1] - base[i][0]).normalized() * gap
            if j == cols - 1:
                moved[i][j] += (base[i][-2] - base[i][-1]).normalized() * gap
    points = [moved[i][j] + normal[i][j] * (height + lift) for i in range(rows) for j in range(cols)]
    points += [moved[i][j] - normal[i][j] * (sink - lift) for i in range(rows) for j in range(cols)]
    half = rows * cols
    faces = []
    for i in range(rows - 1):
        for j in range(cols - 1):
            quad = (i * cols + j, i * cols + j + 1, (i + 1) * cols + j + 1, (i + 1) * cols + j)
            faces.append(quad)
            faces.append(tuple(half + q for q in reversed(quad)))
    edge = ([(0, j) for j in range(cols)] + [(i, cols - 1) for i in range(1, rows)] +
            [(rows - 1, j) for j in range(cols - 2, -1, -1)] + [(i, 0) for i in range(rows - 2, 0, -1)])
    for n in range(len(edge)):
        (i0, j0), (i1, j1) = edge[n], edge[(n + 1) % len(edge)]
        faces.append((i0 * cols + j0, i1 * cols + j1, half + i1 * cols + j1, half + i0 * cols + j0))
    emit(kind, points, faces, slot)                                                   # noqa: F405


def torus(centre, axis, major, minor, slot, n=24, m=8, kind="round"):
    """A ring of round section."""
    profile = [(math.sin(2 * math.pi * k / m) * minor, major + math.cos(2 * math.pi * k / m) * minor) for k in range(m)]
    revolve(centre, axis, profile, slot, n=n, kind=kind, loop=True)                    # noqa: F405


def bolt_circle(centre, axis, radius, count, size=0.02, slot="metal_dark", phase=0.0):
    axis = Vector(axis).normalized()
    e1, e2 = perpendiculars(axis)                                                     # noqa: F405
    for i in range(count):
        a = phase + 2 * math.pi * i / count
        fastener(Vector(centre) + (e1 * math.cos(a) + e2 * math.sin(a)) * radius, axis, radius=size, slot=slot)   # noqa: F405


def cmesh(points, faces, tag="solid"):
    """A collider from loose points and faces."""
    _sk._collide(points, faces, tag)


def reset():
    """Forgets everything built so far (the turret models are built before the ship)."""
    for bm in BUCKETS.values():
        bm.free()
    BUCKETS.clear()
    COLLIDERS.clear()
    TALLY.clear()
    LIGHTS.clear()


def bevel_levels(bm, width):
    """Sorts a bucket's solids by how wide a bevel each can take. Blender's own overlap clamp is
    one limit for the whole mesh, so a single thin part would leave every other part with no bevel
    at all; instead each solid gets the full width, a half or a quarter of it, or none, according
    to its own shortest edge. Returns {width: [faces]}."""
    bm.faces.ensure_lookup_table()
    levels = {}
    seen = set()
    for start in bm.faces:
        if start.index in seen:
            continue
        island, stack, shortest = [start], [start], 1e9
        seen.add(start.index)
        while stack:
            face = stack.pop()
            for edge in face.edges:
                length = edge.calc_length()
                if length < shortest:
                    shortest = length
                for other in edge.link_faces:
                    if other.index not in seen:
                        seen.add(other.index)
                        island.append(other)
                        stack.append(other)
        level = next((w for w in (width, width / 2, width / 4) if shortest >= 2.4 * w), 0.0)
        levels.setdefault(level, []).extend(island)
    return levels


def finish_buckets(name):
    """Turns every bucket into mesh objects: mirror, bevel, shade, weighted normals. Then joins them."""
    objects = []
    counts = {}
    for (kind, mirror, group), whole in sorted(BUCKETS.items()):
        width, segments, angle, loop = KINDS[kind]
        if kind == "shell":
            bmesh.ops.remove_doubles(whole, verts=whole.verts, dist=1e-5)
        bmesh.ops.recalc_face_normals(whole, faces=whole.faces)
        if kind == "shell":
            # The half shell is open along the centreline: make sure "out" came out as out.
            top = max(whole.faces, key=lambda face: face.calc_center_median().z)
            if top.normal.z < 0.0:
                bmesh.ops.reverse_faces(whole, faces=whole.faces)
        parts = [(width, whole)]
        if width > 0.0:
            levels = bevel_levels(whole, width)
            if len(levels) > 1:
                parts = []
                for level, faces in sorted(levels.items()):
                    keep = {face.index for face in faces}
                    part = whole.copy()
                    part.faces.ensure_lookup_table()
                    bmesh.ops.delete(part, geom=[face for face in part.faces if face.index not in keep], context="FACES")
                    parts.append((level, part))
                whole.free()
            else:
                parts = [(next(iter(levels)), whole)]
        tag_name = f"{kind}_{'pair' if mirror else 'single'}{'_' + group if group else ''}"
        for level, bm in parts:
            mesh = bpy.data.meshes.new(tag_name)
            bm.to_mesh(mesh)
            bm.free()
            for slot in SLOTS:
                mesh.materials.append(material(slot))                                     # noqa: F405
            obj = bpy.data.objects.new(mesh.name, mesh)
            bpy.context.scene.collection.objects.link(obj)
            if mirror:
                apply_modifier(obj, "MIRROR", use_axis=(True, False, False), use_mirror_merge=(kind == "shell"), merge_threshold=1e-4)   # noqa: F405
            if level > 0.0:
                apply_modifier(obj, "BEVEL", width=level, segments=segments, limit_method="ANGLE",                                     # noqa: F405
                               angle_limit=math.radians(angle), use_clamp_overlap=False, harden_normals=False)
            if loop > 0.0:
                add_wear_loops(obj.data, loop)                                            # noqa: F405
            obj.data.shade_smooth()
            obj.data.set_sharp_from_angle(angle=math.radians(angle if level == 0.0 else max(angle, 40.0)))
            apply_modifier(obj, "WEIGHTED_NORMAL", keep_sharp=True, weight=60, mode="FACE_AREA")                                        # noqa: F405
            obj.data.calc_loop_triangles()
            counts[tag_name] = counts.get(tag_name, 0) + len(obj.data.loop_triangles)
            fine = obj.data.attributes.new("wear_fine", "FLOAT", "POINT")
            fine.data.foreach_set("value", np.full(len(obj.data.vertices), 1.0 if (width > 0.0 and kind != "mass") else 0.0, dtype=np.float32))
            tag = obj.data.attributes.new("group", "INT", "FACE")
            tag.data.foreach_set("value", [GROUPS.index(group)] * len(obj.data.polygons))
            objects.append(obj)
    BUCKETS.clear()
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    if len(objects) > 1:
        bpy.ops.object.join()
    result = bpy.context.view_layer.objects.active
    result.name = name
    result.data.name = name
    bpy.ops.object.material_slot_remove_unused()
    return result, counts


class Probe:
    """Ray casts against a finished mesh, in ship space. `plugs` are extra outlines to treat as
    solid; `without_group` leaves the faces of one group out (the pilot's binnacle)."""

    def __init__(self, obj, plugs=(), without_group=None, skip_slots=()):
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        names = [slot.name for slot in obj.material_slots]
        tag = bm.faces.layers.int.get("group")
        doomed = []
        if without_group and tag:
            doomed += [f for f in bm.faces if f[tag] == GROUPS.index(without_group)]
        if skip_slots:
            skip = [i for i, n in enumerate(names) if n in skip_slots]
            doomed += [f for f in bm.faces if f.material_index in skip]
        if doomed:
            bmesh.ops.delete(bm, geom=list(set(doomed)), context="FACES")
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.faces.ensure_lookup_table()
        self.slots = [names[f.material_index] if names and f.material_index < len(names) else "collision" for f in bm.faces]
        tag = bm.faces.layers.int.get("group")
        self.group = [GROUPS[f[tag]] for f in bm.faces] if tag else [""] * len(bm.faces)
        for plug in plugs:
            centre = bm.verts.new(to_blender(sum((Vector(p) for p in plug), Vector()) / len(plug)))    # noqa: F405
            verts = [bm.verts.new(to_blender(p)) for p in plug]                                          # noqa: F405
            for i in range(len(verts)):
                bm.faces.new((centre, verts[i], verts[(i + 1) % len(verts)]))
                self.slots.append("plug")
                self.group.append("")
            bm.faces.ensure_lookup_table()
        self.tree = BVHTree.FromBMesh(bm)
        bm.free()
        self.hit_group = ""
        self.last_hit = None

    def cast(self, origin, direction, reach=200.0):
        """Returns (distance, slot name) of the first thing hit, or (None, None)."""
        hit = self.tree.ray_cast(to_blender(origin), to_blender(direction).normalized(), reach)        # noqa: F405
        if hit[0] is None:
            self.hit_group = ""
            return None, None
        self.hit_group = self.group[hit[2]]
        return hit[3], self.slots[hit[2]]

    def floor(self, f, r, u, above=1.0, below=1.5):
        """The height of the first surface under (f, r, u + above), or None within `below` under u."""
        distance, _ = self.cast((f, r, u + above), (0, 0, -1), above + below)
        return None if distance is None else u + above - distance

    def see(self, origin, direction):
        """What a line of sight ends on, looking through any glass: 'sky' or a slot name, and
        whether it passed through glass on the way."""
        origin, direction = Vector(origin), Vector(direction).normalized()
        through_glass = False
        self.last_hit = None
        for _ in range(12):
            distance, slot = self.cast(origin, direction)
            if distance is None:
                return "sky", through_glass
            if slot != "glass":
                self.last_hit = origin + direction * distance
                return slot, through_glass
            through_glass = True
            origin = origin + direction * (distance + 0.002)
        return "glass", through_glass



# ----------------------------------------------------------------------------------------------
# Copied from halcyon_props.py: the report's registers and the small things rooms share.
# ----------------------------------------------------------------------------------------------

def rounded(values):
    return [round(float(v), 3) + 0.0 for v in values]


def point_dict(p):
    return {"f": round(float(p[0]), 3), "r": round(float(p[1]), 3) + 0.0, "u": round(float(p[2]), 3)}


def prop(lo, hi):
    """A collider for a piece of furniture or machinery (in the frame being built in)."""
    cbox(lo, hi, "prop")


def note_station(name, role, seat, faces, stand, note=""):
    """A crew station: `seat` is the floor point under the seat (or where a guard stands), `stand`
    the floor point beside it."""
    entry = {"name": name, "role": role, "seat": point_dict(seat), "faces": rounded(faces), "stand": point_dict(stand)}
    if note:
        entry["note"] = note
    STATIONS.append(entry)


def note_component(name, kind, point, stand, faces, size, **extra):
    """A machine somebody can walk up to: `point` is its middle, `stand` the floor point to work
    on it from, `faces` the way a person standing there looks, `size` its extent along F, R, U."""
    COMPONENTS.append({"name": name, "kind": kind, "point": rounded(point), "stand": point_dict(stand), "faces": rounded(faces),
                       "size": rounded(size), **extra})


def junction_box(point, out=(0.0, 0.0, -1.0), slot="hull_secondary"):
    """A junction box on a conduit: a lidded box with a status light and a warning label. `out`
    is the way its lid faces (down for one hung under a ceiling run)."""
    out = Vector(out).normalized()
    forward = Vector((1.0, 0.0, 0.0)) if abs(out[0]) < 0.9 else Vector((0.0, 1.0, 0.0))
    with placed(point, forward=forward, up=out):
        box((-0.20, -0.14, -0.10), (0.20, 0.14, 0.09), slot, kind="hard")
        box((-0.17, -0.11, 0.09), (0.17, 0.11, 0.105), "metal_dark", kind="trim")
        for x in (-0.14, 0.14):
            for y in (-0.08, 0.08):
                fastener((x, y, 0.105), (0, 0, 1), radius=0.010, slot="metal_bare")
        box((-0.10, -0.035, 0.105), (0.02, 0.035, 0.108), "hazard", kind="raw")
        box((0.06, -0.02, 0.105), (0.10, 0.02, 0.112), "light_green", kind="raw")


def conduit(start, end, path, junction, stand, slot="metal_bare", radius=0.045, out=(0.0, 0.0, -1.0), clamps=True, hang=0.09):
    """A conduit between two components, with its junction box. `path` is the line it follows,
    `junction` the point on it where the box sits, `stand` the floor point to reach the box from."""
    points = [Vector(p) for p in path]
    pipe(points, radius, slot, n=8)
    for p in points[1:-1]:
        ball(p, radius * 1.3, "metal_dark", n=8, kind="raw")
    for p in (points[0], points[-1]):
        ball(p, radius * 1.35, "metal_dark", n=8, kind="raw")
    if clamps:
        for a, b in zip(points, points[1:]):
            length = (b - a).length
            if abs((b - a).normalized()[2]) > 0.5 or length < 1.6:
                continue
            for i in range(1, int(length / 1.3) + 1):
                p = a.lerp(b, i / (int(length / 1.3) + 1))
                box((p[0] - 0.035, p[1] - radius - 0.02, p[2] - radius - 0.015), (p[0] + 0.035, p[1] + radius + 0.02, p[2] + radius + hang), "metal_dark", kind="raw")
    junction_box(junction, out)
    CONDUITS.append({"from": start, "to": end, "path": [rounded(world(p)) for p in points],
                     "junction": {"point": rounded(world(junction)), "stand": point_dict(world(stand))}})


def readout(lo, hi, axis, sign=1.0, lights=True):
    """A small screen let into a face: `lo`..`hi` is its rectangle, `axis` the direction it faces."""
    a, b = list(lo), list(hi)
    a[axis] = b[axis] = lo[axis]
    b[axis] = lo[axis] + sign * 0.004
    box(a, b, "screen", kind="raw")


def led_row(start, step, count, rng, size=0.022, depth_axis=1, sign=1.0):
    """A row of indicator lights starting at `start`, `step` apart."""
    for i in range(count):
        p = Vector(start) + Vector(step) * i
        roll = rng.random()
        slot = "light_green" if roll < 0.55 else "light_red" if roll < 0.65 else "hazard" if roll < 0.8 else "screen"
        lo = [p[0] - size / 2, p[1] - size / 2, p[2] - size / 2]
        hi = [p[0] + size / 2, p[1] + size / 2, p[2] + size / 2]
        lo[depth_axis], hi[depth_axis] = p[depth_axis], p[depth_axis] + sign * 0.006
        box(lo, hi, slot, kind="raw")


def locker(lo, hi, front_axis, front_sign, slot="interior_panel", label=True):
    """A tall locker filling the box lo..hi: carcass, door with louvres and a handle. The door is
    on the face whose normal is `front_sign` along `front_axis` (0 = F, 1 = R)."""
    box(lo, hi, "interior_dark", kind="trim")
    lo, hi = [min(a, b) for a, b in zip(lo, hi)], [max(a, b) for a, b in zip(lo, hi)]
    face = hi[front_axis] if front_sign > 0 else lo[front_axis]
    other = 1 - front_axis
    a, b = lo[other] + 0.025, hi[other] - 0.025

    def slab(x0, x1, u0, u1, out0, out1, name, kind="trim"):
        p, q = [0.0, 0.0, u0], [0.0, 0.0, u1]
        p[other], q[other] = x0, x1
        p[front_axis], q[front_axis] = face + front_sign * out0, face + front_sign * out1
        box(p, q, name, kind=kind)

    slab(a, b, lo[2] + 0.06, hi[2] - 0.04, -0.01, 0.022, slot)
    for u in (lo[2] + 0.22, hi[2] - 0.34):
        for k in range(4):
            slab(a + 0.07, b - 0.07, u + k * 0.04, u + k * 0.04 + 0.02, 0.02, 0.028, "metal_dark", kind="raw")
    slab(b - 0.09, b - 0.06, (lo[2] + hi[2]) / 2 - 0.10, (lo[2] + hi[2]) / 2 + 0.12, 0.02, 0.05, "metal_bare", kind="fine")
    if label:
        slab(a + 0.07, a + 0.24, hi[2] - 0.58, hi[2] - 0.52, 0.02, 0.025, "decal_dark", kind="raw")


def gunner_console(rng):
    """A turret gunner's console: a desk with a sloped panel, twin screens on a riser, a hooded
    sight between them and a pair of hand grips. Local origin on the floor at the wall; local F
    points into the room, at the gunner."""
    box((0.0, -0.80, 0.0), (0.16, 0.80, 1.62), "interior_dark", kind="hard")
    hexa([V(0.16, -0.80, 0.0), V(0.16, 0.80, 0.0), V(0.16, 0.80, 0.90), V(0.16, -0.80, 0.90),
          V(0.58, -0.80, 0.0), V(0.58, 0.80, 0.0), V(0.58, 0.80, 0.72), V(0.58, -0.80, 0.72)], "interior_dark", kind="hard")
    with placed((0.37, 0.0, 0.815), forward=(0.0, 1.0, 0.0), up=(0.40, 0.0, 0.92)):
        box((-0.74, -0.21, -0.01), (0.74, 0.21, 0.010), "metal_dark", kind="trim")
        switch_bank((-0.70, -0.17, 0.0), (-0.26, 0.17, 0.010), 5, 6, rng)
        switch_bank((0.26, -0.17, 0.0), (0.70, 0.17, 0.010), 5, 6, rng)
        for side in (-1, 1):                                            # the grips
            cyl((side * 0.13, 0.0, 0.010), (side * 0.13, 0.0, 0.05), 0.04, "metal_dark", n=10)
            cyl((side * 0.13, 0.0, 0.05), (side * 0.13, -0.05, 0.19), 0.024, "rubber", n=10)
            box((side * 0.13 - 0.02, -0.075, 0.18), (side * 0.13 + 0.02, -0.035, 0.21), "light_red", kind="raw")
    for side in (-1, 1):
        box((0.16, side * 0.24, 0.98), (0.21, side * 0.76, 1.50), "metal_dark", kind="trim")
        box((0.21, side * 0.27, 1.03), (0.214, side * 0.73, 1.46), "screen", kind="raw")
    # The sight: a hooded eyepiece between the screens.
    box((0.16, -0.20, 1.02), (0.30, 0.20, 1.44), "metal_dark", kind="hard")
    revolve((0.30, 0.0, 1.25), (1, 0, 0), [(0.0, 0.15), (0.16, 0.13), (0.16, 0.10), (0.0, 0.10)], "rubber", n=16, loop=True)
    cyl((0.29, 0, 1.25), (0.31, 0, 1.25), 0.10, "screen", n=16, kind="raw")
    led_row((0.214, -0.16, 1.54), (0, 0.046, 0), 8, rng, depth_axis=0)
    box((0.16, -0.76, 1.52), (0.20, 0.76, 1.58), "metal_dark", kind="trim")
    prop((0.0, -0.80, 0.0), (0.58, 0.80, 1.62))


def seat_collider():
    """Collision for a seat built by pilot_seat (same frame)."""
    prop((-0.45, -0.32, 0.0), (0.30, 0.32, 1.25))


# ----------------------------------------------------------------------------------------------
# Copied from halcyon_rooms.py and halcyon_outside.py.
# ----------------------------------------------------------------------------------------------

def breaks(lo, hi, step, forced=()):
    """Division points from lo to hi about `step` apart, passing through every forced point."""
    marks = sorted({lo, hi} | {x for x in forced if lo + 0.05 < x < hi - 0.05})
    out = []
    for a, b in zip(marks, marks[1:]):
        count = max(1, int(round((b - a) / step)))
        out += [a + (b - a) * i / count for i in range(count)]
    return out + [hi]


def rects_minus(f0, f1, r0, r1, holes):
    """A rectangle with (at most one) rectangular hole cut out of it, as up to four rectangles."""
    if not holes:
        return [(f0, f1, r0, r1)]
    a0, a1, b0, b1 = holes[0]
    out = [(f0, a0, r0, r1), (a1, f1, r0, r1), (max(a0, f0), min(a1, f1), r0, b0), (max(a0, f0), min(a1, f1), b1, r1)]
    return [rect for rect in out if rect[1] - rect[0] > 0.01 and rect[3] - rect[2] > 0.01]


def in_hole(fm, rm, holes):
    return any(a0 < fm < a1 and b0 < rm < b1 for a0, a1, b0, b1 in holes)


def bay_detail(rng, s0, s1, height, quiet=False):
    """Something on a wall bay (local frame: s along the wall, depth out of it, height)."""
    width = s1 - s0
    roll = rng.random()
    mid = (s0 + s1) / 2
    if width < 0.7 or quiet:
        return
    if roll < 0.22:
        grille((mid - 0.30, 0.026, 0.30), (mid + 0.30, 0.040, 0.62), 2, pitch=0.055)
        box((mid - 0.34, 0.024, 0.26), (mid + 0.34, 0.034, 0.66), "metal_dark", kind="raw")
    elif roll < 0.42:
        box((mid - 0.26, 0.026, 1.18), (mid + 0.26, 0.046, 1.72), "interior_dark", kind="trim")
        for ds in (-0.21, 0.21):
            for t in (1.23, 1.67):
                fastener((mid + ds, 0.046, t), (0, 1, 0), radius=0.011, slot="metal_bare")
        box((mid - 0.16, 0.046, 1.50), (mid + 0.10, 0.048, 1.56), "hazard", kind="raw")
        box((mid - 0.16, 0.046, 1.38), (mid + 0.02, 0.048, 1.42), "decal_dark", kind="raw")
    elif roll < 0.56:
        for k, length in enumerate((0.34, 0.22, 0.28)):
            box((s0 + 0.14, 0.026, 1.64 - k * 0.07), (s0 + 0.14 + length, 0.028, 1.68 - k * 0.07), "decal_dark", kind="raw")
    elif roll < 0.70:
        handhold((mid, 0.02, 0.98), (mid, 0.02, 1.52), (0, 1, 0), stand=0.07)
    elif roll < 0.82:
        box((mid - 0.12, 0.026, 1.30), (mid + 0.12, 0.060, 1.62), "metal_dark", kind="trim")
        box((mid - 0.09, 0.060, 1.44), (mid + 0.09, 0.063, 1.59), "screen", kind="raw")
        box((mid - 0.08, 0.060, 1.34), (mid - 0.03, 0.064, 1.39), "light_green", kind="raw")
        box((mid + 0.03, 0.060, 1.34), (mid + 0.08, 0.064, 1.39), "light_red", kind="raw")


def gear_leg(top, twin=False):
    """One landing gear leg, built upward from the middle of its foot on the ground (local origin).
    `top` is how far above the ground the leg disappears into the hull. Heavy and square: a big
    pad on a ball ankle, a fat oleo, scissor links in front and an A-brace behind."""
    pads = ((-0.62, 0.62),) if not twin else ((-1.38, -0.22), (0.22, 1.38))
    for r0, r1 in pads:
        mid = (r0 + r1) / 2
        outline = [V(0.80, r0 + 0.18, 0.05), V(0.80, r1 - 0.18, 0.05), V(0.62, r1, 0.05), V(-0.62, r1, 0.05),
                   V(-0.80, r1 - 0.18, 0.05), V(-0.80, r0 + 0.18, 0.05), V(-0.62, r0, 0.05), V(0.62, r0, 0.05)]
        prism(outline, (0, 0, 0.13), "armor_dark", kind="hard")
        prism([Vector((p[0] * 0.94, mid + (p[1] - mid) * 0.94, 0.0)) for p in outline], (0, 0, 0.055), "rubber", kind="raw")
        prism([Vector((p[0] * 0.78, mid + (p[1] - mid) * 0.74, 0.18)) for p in outline], (0, 0, 0.05), "metal_dark", kind="hard")
        for f in (-0.70, 0.70):
            box((f - 0.05, r0 + 0.22, 0.18), (f + 0.05, r1 - 0.22, 0.195), "hazard", kind="raw")
        for way in (-1, 1):                                              # stiffening webs up to the ankle
            hexa([V(way * 0.60, mid - 0.04, 0.18), V(way * 0.60, mid + 0.04, 0.18), V(way * 0.18, mid + 0.04, 0.18), V(way * 0.18, mid - 0.04, 0.18),
                  V(way * 0.24, mid - 0.04, 0.24), V(way * 0.24, mid + 0.04, 0.24), V(way * 0.18, mid + 0.04, 0.40), V(way * 0.18, mid - 0.04, 0.40)], "metal_dark")
        ball((0, mid, 0.36), 0.19, "metal_bare", n=16)
        revolve((0, mid, 0.23), (0, 0, 1), [(0.0, 0.26), (0.10, 0.26), (0.16, 0.20), (0.16, 0.0)], "metal_dark", n=20)
        bolt_circle((0, mid, 0.33), (0, 0, 1), 0.225, 8, size=0.018, slot="metal_bare")
    axle = 0.42
    if twin:
        box((-0.16, -0.80, axle - 0.12), (0.16, 0.80, axle + 0.12), "metal_dark")
        cyl((0, -0.95, axle), (0, 0.95, axle), 0.10, "metal_bare", n=16)
    sleeve = axle + (top - axle) * 0.48
    cyl((0, 0, axle - 0.02), (0, 0, sleeve + 0.15), 0.125, "metal_bare", n=24)
    cyl((0, 0, sleeve), (0, 0, top + 0.30), 0.215, "metal_dark", n=24)
    for u in (sleeve - 0.01, top - 0.16):
        revolve((0, 0, u), (0, 0, 1), [(0.0, 0.26), (0.09, 0.26), (0.09, 0.19), (0.0, 0.19)], "metal_bare", n=24, loop=True)
    bolt_circle((0, 0, sleeve + 0.08), (0, 0, 1), 0.225, 10, size=0.02, slot="metal_dark")
    # Rubber gaiter over the foot of the piston.
    boot, profile = axle + 0.10, []
    for k in range(5):
        profile += [(boot + k * 0.04, 0.14), (boot + k * 0.04 + 0.02, 0.175)]
    revolve((0, 0, 0), (0, 0, 1), [(boot - 0.01, 0.0)] + profile + [(boot + 0.20, 0.14), (boot + 0.21, 0.0)], "rubber", n=18)
    # Torque links: a scissor in front of the strut.
    elbow = V(0.62, 0, (sleeve + axle) / 2 + 0.10)
    for r in (-0.11, 0.11):
        bar(V(0.18, r, sleeve + 0.05), elbow + Vector((0, r, 0)), 0.05, 0.12, "metal_dark", up=(0, 1, 0))
        bar(elbow + Vector((0, r, 0)), V(0.12, r, axle + 0.04), 0.05, 0.12, "metal_dark", up=(0, 1, 0))
    cyl(elbow + Vector((0, -0.17, 0)), elbow + Vector((0, 0.17, 0)), 0.05, "metal_bare", n=12)
    # A-brace behind: two struts up and out to the hull, each with its own little piston.
    for side in (-1, 1):
        foot_end, hull_end = V(-0.16, side * 0.12, sleeve + 0.20), V(-1.15, side * 0.62, top + 0.10)
        cyl(foot_end, mix(foot_end, hull_end, 0.5), 0.05, "metal_bare", n=12)
        cyl(mix(foot_end, hull_end, 0.42), hull_end, 0.085, "metal_dark", n=14)
        ball(foot_end, 0.09, "metal_dark", n=10)
    # Hydraulic lines down the strut, and a landing light.
    pipe([V(-0.24, 0.07, top + 0.1), V(-0.24, 0.07, sleeve + 0.05), V(-0.17, 0.12, axle + 0.16), V(-0.08, 0.17, axle + 0.03)], 0.022, "rubber", n=6, kind="raw")
    pipe([V(-0.24, -0.07, top + 0.1), V(-0.24, -0.07, sleeve + 0.25), V(-0.20, -0.10, sleeve + 0.03)], 0.018, "metal_bare", n=6, kind="raw")
    cyl((0.19, 0, top - 0.34), (0.36, 0, top - 0.34), 0.11, "metal_dark", n=16)
    cyl((0.36, 0, top - 0.34), (0.37, 0, top - 0.34), 0.09, "light_white", n=16, kind="raw")
    note_light("landing", (0.37, 0, top - 0.34))
    # Collision: the pads and the strut.
    for r0, r1 in pads:
        cbox((-0.80, r0, 0.0), (0.80, r1, 0.20), "exterior")
    cbox((-0.22, -0.22, 0.2), (0.22, 0.22, top + 0.2), "exterior")
