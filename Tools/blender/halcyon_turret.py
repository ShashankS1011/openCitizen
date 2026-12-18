"""The Halcyon's turret, as two models of its own because it turns in the game.

* turret_base.glb: the ring and yoke that yaw. Its origin is the yaw pivot, in the middle of the
  face that sits on the ship's mounting ring; the yaw axis is U (up, out of the mount).
* turret_guns.glb: the cradle and twin barrels that pitch. Its origin is the pitch pivot, which is
  PITCH_PIVOT in the base's space; the pitch axis is R; the barrels point along F.

Turret space is the ship's convention (F forward, R right, U up; Blender (-r, -f, u)). The same
turret goes on both mounts: on the ventral ring it hangs upside down (its U is the ship's -U).
"""

import os

import bpy
from mathutils import Matrix

from halcyon_kit import *                                        # noqa: F401,F403
from halcyon_plan import *                                       # noqa: F401,F403

PITCH_PIVOT = (0.15, 0.0, 0.56)
BARREL_R = 0.27
MUZZLE_F = 2.95
YAW_LIMITS = (-180.0, 180.0)
PITCH_LIMITS = (-6.0, 78.0)


def build_base():
    rng = random.Random(91)
    pf, _, pu = PITCH_PIVOT
    with mirrored(False):
        # The turntable: a flange that sits on the ship's ring, and an armoured drum on it.
        revolve((0, 0, 0), (0, 0, 1), [(0.0, 1.26), (0.07, 1.26), (0.11, 1.18), (0.11, 1.08), (0.30, 1.04), (0.40, 0.92), (0.44, 0.0)],
                ["metal_bare", "metal_dark", "metal_dark", "hull_secondary", "hull_primary", "hull_primary"], n=40, kind="curve")
        bolt_circle((0, 0, 0.07), (0, 0, 1), 1.18, 24, size=0.022, slot="metal_bare")
        for i in range(8):
            a = math.pi / 8 + math.pi / 4 * i
            with placed((1.055 * math.cos(a), 1.055 * math.sin(a), 0.20), forward=(-math.sin(a), math.cos(a), 0.0)):
                box((-0.16, -0.012, -0.06), (0.16, 0.012, 0.07), "hazard" if i % 2 == 0 else "hull_secondary", kind="hard")
        # A counterweight and ammunition box behind, with its feed chute and a hatch.
        hexa([V(-1.02, -0.48, 0.30), V(-1.02, 0.48, 0.30), V(-1.10, 0.44, 0.74), V(-1.10, -0.44, 0.74),
              V(-0.40, -0.52, 0.30), V(-0.40, 0.52, 0.30), V(-0.40, 0.52, 0.80), V(-0.40, -0.52, 0.80)], "hull_secondary", kind="plate")
        box((-0.95, -0.30, 0.74), (-0.50, 0.30, 0.83), "hull_primary", kind="plate")
        for x in (-0.90, -0.55):
            for y in (-0.25, 0.25):
                fastener((x, y, 0.83), (0, 0, 1), radius=0.016)
        grille((-1.125, -0.30, 0.40), (-1.105, 0.30, 0.66), 2, pitch=0.05)
        # A sensor head on the back of the box.
        box((-0.86, -0.15, 0.83), (-0.58, 0.15, 0.96), "hull_secondary", kind="hard")
        cyl((-0.58, 0.0, 0.895), (-0.565, 0.0, 0.895), 0.05, "glass", n=12, kind="raw")
        box((-0.582, -0.12, 0.86), (-0.578, -0.08, 0.90), "light_red", kind="raw")
    with mirrored(True):
        # The yoke: a cheek each side carrying the trunnion.
        r0, r1 = 0.60, 0.80
        outline = [(-0.52, 0.30), (0.62, 0.30), (0.66, 0.50), (0.42, 0.84), (-0.10, 0.84), (-0.52, 0.62)]
        prism([V(f, r0, u) for f, u in outline], (0, r1 - r0, 0), "hull_primary", kind="plate", cap_slot="hull_secondary")
        prism([V(f * 0.86 + 0.01, r1, 0.33 + (u - 0.30) * 0.86) for f, u in outline], (0, 0.035, 0), "hull_primary", kind="plate")
        cyl((pf, r0 - 0.03, pu), (pf, r1 + 0.09, pu), 0.20, "metal_dark", n=20)
        cyl((pf, r1 + 0.09, pu), (pf, r1 + 0.12, pu), 0.13, "metal_bare", n=16)
        bolt_circle((pf, r1 + 0.09, pu), (0, 1, 0), 0.165, 8, size=0.016, slot="metal_bare")
        # Elevation jack from the drum up to the cradle, and a cable run.
        cyl((-0.30, 0.50, 0.42), (-0.12, 0.50, 0.62), 0.055, "metal_dark", n=12)
        pipe([V(-0.45, r1 + 0.02, 0.36), V(-0.30, r1 + 0.05, 0.50), V(-0.05, r1 + 0.05, 0.55)], 0.02, "rubber", n=6, kind="raw")
        box((0.30, r1 + 0.035, 0.36), (0.50, r1 + 0.04, 0.42), "hazard", kind="raw")


def build_guns():
    """Built round the pitch pivot (the local origin): the barrels lie along F."""
    with mirrored(False):
        # The cradle between the cheeks and the mantlet in front of it.
        hexa([V(-0.48, -0.56, -0.20), V(-0.48, 0.56, -0.20), V(-0.48, 0.56, 0.22), V(-0.48, -0.56, 0.22),
              V(0.52, -0.56, -0.24), V(0.52, 0.56, -0.24), V(0.52, 0.56, 0.26), V(0.52, -0.56, 0.26)], "hull_secondary", kind="plate")
        hexa([V(0.48, -0.57, -0.30), V(0.48, 0.57, -0.30), V(0.48, 0.57, 0.32), V(0.48, -0.57, 0.32),
              V(0.74, -0.50, -0.20), V(0.74, 0.50, -0.20), V(0.74, 0.50, 0.22), V(0.74, -0.50, 0.22)], "hull_primary", kind="plate")
        box((-0.30, -0.36, 0.22), (0.30, 0.36, 0.27), "hull_primary", kind="plate")
        cyl((0.0, -0.60, 0.0), (0.0, 0.60, 0.0), 0.12, "metal_bare", n=16)
        # A sight between the barrels.
        box((0.30, -0.10, 0.26), (0.80, 0.10, 0.40), "hull_secondary", kind="hard")
        cyl((0.80, 0.0, 0.335), (0.815, 0.0, 0.335), 0.055, "glass", n=14, kind="raw")
        box((0.80, -0.08, 0.27), (0.806, 0.08, 0.30), "metal_dark", kind="raw")
    with mirrored(True):
        r = BARREL_R
        axis = (1, 0, 0)
        # Breech, recoil jacket with cooling slots, the tube and a slotted muzzle brake.
        box((-0.40, r - 0.16, -0.15), (0.50, r + 0.16, 0.17), "metal_dark", kind="hard")
        revolve((0, r, 0), axis, [(0.74, 0.0), (0.74, 0.15), (0.80, 0.15), (0.84, 0.125), (1.62, 0.125), (1.66, 0.10), (1.66, 0.0)], "metal_dark", n=20)
        for i in range(6):
            a = 2 * math.pi * i / 6
            for f in (0.92, 1.28):
                with placed((f, r + 0.127 * math.cos(a), 0.127 * math.sin(a)), up=(0, math.cos(a), math.sin(a))):
                    box((0.0, -0.028, -0.01), (0.26, 0.028, 0.004), "armor_dark", kind="raw")
        cyl((1.60, r, 0.0), (MUZZLE_F - 0.02, r, 0.0), 0.075, "metal_bare", n=16)
        revolve((0, r, 0), axis, [(MUZZLE_F - 0.42, 0.075), (MUZZLE_F - 0.40, 0.125), (MUZZLE_F - 0.04, 0.125), (MUZZLE_F, 0.10), (MUZZLE_F, 0.05), (MUZZLE_F - 0.42, 0.05)],
                "metal_dark", n=20, loop=True)
        for f in (MUZZLE_F - 0.32, MUZZLE_F - 0.19):
            for side in (-1, 1):
                box((f, r + side * 0.112, -0.04), (f + 0.07, r + side * 0.13, 0.04), "armor_dark", kind="raw")
        cyl((MUZZLE_F - 0.40, r, 0.0), (MUZZLE_F - 0.30, r, 0.0), 0.049, "armor_dark", n=12, kind="raw")
        torus((2.10, r, 0.0), axis, 0.085, 0.022, "hull_accent", n=16, m=6)
        # Recoil cylinder under the barrel and the feed chute into the breech.
        cyl((0.50, r, -0.21), (1.20, r, -0.21), 0.045, "metal_bare", n=10)
        box((1.16, r - 0.06, -0.26), (1.24, r + 0.06, -0.02), "metal_dark", kind="trim")
        pipe([V(-0.40, r + 0.10, 0.05), V(-0.55, r + 0.10, 0.0), V(-0.60, r + 0.10, -0.16)], 0.05, "rubber", n=8)


def finish(name, out_dir, export, wear):
    obj, counts = finish_buckets(name)
    box_project_uvs(obj.data)
    stats = bake_wear(obj, rays=wear)
    for attribute in ("group",):
        if attribute in obj.data.attributes:
            obj.data.attributes.remove(obj.data.attributes[attribute])
    obj.data.calc_loop_triangles()
    triangles = len(obj.data.loop_triangles)
    corners = [Vector(c) for c in obj.bound_box]
    lo = [min(c[i] for c in corners) for i in range(3)]
    hi = [max(c[i] for c in corners) for i in range(3)]
    if export:
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.export_scene.gltf(filepath=os.path.join(out_dir, name + ".glb"), export_format="GLB", use_selection=True,
                                  export_apply=True, export_image_format="NONE", export_yup=True, export_normals=True,
                                  export_texcoords=True, export_materials="EXPORT", export_vertex_color="ACTIVE",
                                  export_all_vertex_colors=False, export_active_vertex_color_when_no_material=True)
    obj.hide_render = True
    info = {"file": name + ".glb", "triangles": triangles, "materials": [slot.name for slot in obj.material_slots],
            "bounds": {"f": [round(-hi[1], 2), round(-lo[1], 2)], "r": [round(-hi[0], 2), round(-lo[0], 2)], "u": [round(lo[2], 2), round(hi[2], 2)]}}
    return obj, info


def build_models(out_dir, export=True, wear=True):
    reset()
    with section("turret_base"):
        build_base()
    base, base_info = finish("turret_base", out_dir, export, wear)
    reset()
    with section("turret_guns"):
        build_guns()
    guns, guns_info = finish("turret_guns", out_dir, export, wear)
    reset()
    info = {
        "base": {**base_info, "origin": "the yaw pivot, on the face that sits on the ship's mounting ring", "yaw_axis": [0.0, 0.0, 1.0]},
        "guns": {**guns_info, "origin": "the pitch pivot", "pitch_axis": [0.0, 1.0, 0.0],
                 "pitch_note": "positive pitch raises the muzzles toward the turret's own U"},
        "pitch_pivot": list(PITCH_PIVOT),
        "pitch_pivot_note": "where turret_guns' origin sits in turret_base's space [f, r, u]",
        "muzzles": [{"name": "left", "point": [MUZZLE_F, -BARREL_R, 0.0], "direction": [1.0, 0.0, 0.0]},
                    {"name": "right", "point": [MUZZLE_F, BARREL_R, 0.0], "direction": [1.0, 0.0, 0.0]}],
        "muzzles_note": "in turret_guns' space, at zero pitch",
        "ring_radius_m": 1.26,
        "space": "metres; f forward, r right, u up (the same axes and the same glb export as the ship)",
    }
    return [base, guns], info


def place_for_preview(objects):
    """Copies of the turret on both mounts, for the previews (the ship's mesh has only the rings)."""
    base, guns = objects
    placed_objects = []
    for mount, flip, pitch in ((TURRET_DORSAL, False, 12.0), (TURRET_VENTRAL, True, 4.0)):
        frame = Matrix.Translation(to_blender((mount["f"], mount["r"], mount["u"])))
        if flip:
            frame = frame @ Matrix.Rotation(math.pi, 4, "Y")
        yaw = Matrix.Rotation(math.radians(-20.0 if not flip else 15.0), 4, "Z")
        for source, local in ((base, Matrix.Identity(4)),
                              (guns, Matrix.Translation(to_blender(PITCH_PIVOT)) @ Matrix.Rotation(math.radians(-pitch), 4, "X"))):
            copy = bpy.data.objects.new("preview_" + source.name, source.data)
            copy.matrix_world = frame @ yaw @ local
            bpy.context.scene.collection.objects.link(copy)
            placed_objects.append(copy)
    return placed_objects
