"""The toolkit make_halcyon.py builds with.

It is the station's toolkit (station_kit.py: solids, buckets, lettering, colliders, UVs, wear,
ray probes) with the ship's material slots, plus the ship's own helpers borrowed straight out of
make_ship_v3.py (lofts and armour plates, the flight displays, seats, small fittings). That
script runs its main() when imported, so the helpers are lifted from its source by name (see
`borrow`); nothing in either script is changed.

* Ship space, metres: F forward, R right, U up. In Blender the nose points along -Y and up is +Z:
  ship (f, r, u) is Blender (-r, -f, u), as for the Wyvern.
* Parts are closed solids collected in "buckets" by how their edges are finished (KINDS). Each
  bucket is mirrored if it was built for the right-hand side only, bevelled, given weighted
  normals, and all buckets are joined into the one mesh.
* Alongside the visible solids the builders record COLLIDERS (the simple solids of
  ship_collision.glb) and the lists the report needs (lights, nozzles, stations, components...).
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
from halcyon_plan import EYE, GEAR, NAME                        # noqa: E402,F401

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
}
GLOWING = ("screen", "light_white", "light_red", "light_green", "engine_glow", "display_left", "display_centre", "display_right")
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
GROUPS = ["", "dash"]


Context.ends_f = None           # set while plating a hull that has been cut short: see `bucket`
_SPARE = bmesh.new()            # where parts that are not wanted go (it is never made into a mesh)


def bucket(kind):
    # A fitting placed (with `placed`) ahead of Context.ends_f belongs to a part of the hull that
    # is no longer there: it is built, so the random numbers run on as they always did, and dropped.
    if Context.ends_f is not None and Context.matrix.translation[0] > Context.ends_f:
        return _SPARE
    key = (kind, Context.mirror, Context.group)
    if key not in BUCKETS:
        BUCKETS[key] = bmesh.new()
    return BUCKETS[key]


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
    ends_at = getattr(loft, "ends_at", None)        # a loft may say where its plating stops (a station)
    if ends_at is not None:
        if a0 >= ends_at - 1e-6:
            return
        a1 = min(a1, float(ends_at))
        rect = (a0, a1, b0, b1)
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
