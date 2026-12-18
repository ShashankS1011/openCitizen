"""The Citadel's capital-class twin-barrel naval turret, as two models of its own because it turns in the game.

* turret_base.glb: the armoured barbette, canted turret house, rear ammo bustle, dorsal fire-control
  sensor optic pod and trunnion yokes that yaw. Its origin is the yaw pivot, in the middle of the
  face that sits on the ship's mounting ring; the yaw axis is U (up, out of the mount).
* turret_guns.glb: the faceted armoured mantlet, cradle and twin shrouded heavy rail/plasma barrels
  with muzzle brakes that pitch. Its origin is the pitch pivot, which is PITCH_PIVOT in the base's
  space; the pitch axis is R; the barrels point along F.

Follows halcyon_turret.py's exact coordinate, pivot and glTF export conventions (~1.75x capital scale):
ship space (F forward, R right, U up; Blender (-r, -f, u)). The same turret goes on all twelve mounts
(dorsal, flank tubs, and canted ventral V-flank rings).
"""

import math
import os
import random

import bpy
from mathutils import Matrix, Vector

from citadel_kit import *                                        # noqa: F401,F403
from citadel_plan import *                                       # noqa: F401,F403

PITCH_PIVOT = (0.26, 0.0, 0.98)
BARREL_R = 0.50
MUZZLE_F = 5.20
YAW_LIMITS = (-180.0, 180.0)
PITCH_LIMITS = (-6.0, 75.0)
RING_RADIUS = 1.42


def octagon_ring(f, r_center, u_center, half_r, half_u, cut):
    """A faceted octagonal ring in the R-U plane at station F."""
    c = min(cut, half_r * 0.85, half_u * 0.85)
    return [
        V(f, r_center + half_r - c, u_center - half_u),
        V(f, r_center + half_r, u_center - half_u + c),
        V(f, r_center + half_r, u_center + half_u - c),
        V(f, r_center + half_r - c, u_center + half_u),
        V(f, r_center - half_r + c, u_center + half_u),
        V(f, r_center - half_r, u_center + half_u - c),
        V(f, r_center - half_r, u_center - half_u + c),
        V(f, r_center - half_r + c, u_center - half_u),
    ]


def build_base():
    """Heavy capital-ship armoured barbette, canted faceted turret house, rear ammo bustle,
    dorsal fire-control optic pod, and accent light strips."""
    pf, _, pu = PITCH_PIVOT
    with mirrored(False):
        # Lower turntable race seated on the Citadel's 1.32 m ring, stepping into a heavy canted octagonal barbette.
        revolve((0, 0, 0), (0, 0, 1),
                [(0.0, RING_RADIUS), (0.10, RING_RADIUS), (0.16, 1.56), (0.16, 1.72), (0.34, 1.88), (0.54, 1.74), (0.62, 1.52), (0.64, 0.0)],
                ["metal_bare", "metal_dark", "metal_dark", "armor_dark", "hull_secondary", "hull_primary", "hull_primary"],
                n=40, kind="curve")
        bolt_circle((0, 0, 0.10), (0, 0, 1), 1.34, 24, size=0.028, slot="metal_bare")
        # Faceted octagonal armoured skirt collar around the barbette.
        skirt_lo = [V(1.94 * math.cos(math.pi / 8 + i * math.pi / 4), 1.94 * math.sin(math.pi / 8 + i * math.pi / 4), 0.18) for i in range(8)]
        skirt_hi = [V(1.78 * math.cos(math.pi / 8 + i * math.pi / 4), 1.78 * math.sin(math.pi / 8 + i * math.pi / 4), 0.56) for i in range(8)]
        loft_solid([skirt_lo, skirt_hi], "hull_secondary", kind="plate")
        for i in range(8):
            a = i * math.pi / 4
            with placed((1.84 * math.cos(a), 1.84 * math.sin(a), 0.36), forward=(-math.sin(a), math.cos(a), 0.0)):
                box((-0.26, -0.025, -0.10), (0.26, 0.025, 0.10), "hazard" if i % 2 == 0 else "metal_dark", kind="hard")

        # Main central turret house deck & sloped front glacis apron under the gun cradle.
        hexa([V(-1.12, -1.52, 0.52), V(-1.12, 1.52, 0.52), V(-1.12, 1.24, 1.60), V(-1.12, -1.24, 1.60),
              V(-0.48, -1.54, 0.52), V(-0.48, 1.54, 0.52), V(-0.48, 1.24, 1.64), V(-0.48, -1.24, 1.64)],
             "hull_secondary", kind="plate")
        # Sloped roof deck spanning across the back of the turret house behind the gun slot.
        hexa([V(-1.15, -1.24, 1.54), V(-1.15, 1.24, 1.54), V(-1.02, 1.12, 1.70), V(-1.02, -1.12, 1.70),
              V(0.18, -1.20, 1.54), V(0.18, 1.20, 1.54), V(0.06, 1.06, 1.68), V(0.06, -1.06, 1.68)],
             "hull_primary", kind="plate")
        # Forward glacis blast lip under the mantlet.
        hexa([V(0.42, -1.08, 0.44), V(0.42, 1.08, 0.44), V(0.42, 0.96, 0.58), V(0.42, -0.96, 0.58),
              V(1.42, -0.92, 0.36), V(1.42, 0.92, 0.36), V(1.26, 0.84, 0.54), V(1.26, -0.84, 0.54)],
             "armor_dark", kind="plate")
        box((1.24, -0.78, 0.48), (1.30, 0.78, 0.55), "hazard", kind="raw")

        # Heavy rear armoured ammo bustle & counterweight with sloped sides, reload hatches and rear radiator grilles.
        hexa([V(-2.22, -1.18, 0.56), V(-2.22, 1.18, 0.56), V(-2.30, 1.02, 1.44), V(-2.30, -1.02, 1.44),
              V(-0.98, -1.50, 0.52), V(-0.98, 1.50, 0.52), V(-0.98, 1.24, 1.58), V(-0.98, -1.24, 1.58)],
             "hull_secondary", kind="plate")
        # Bustle top armour cap and dual bolted ammo-feed hatches.
        box((-2.14, -0.96, 1.44), (-1.04, 0.96, 1.56), "hull_primary", kind="plate")
        for sy in (-0.48, 0.48):
            box((-2.02, sy - 0.34, 1.55), (-1.18, sy + 0.34, 1.62), "hull_secondary", kind="plate")
            for fx in (-1.94, -1.26):
                for fy in (sy - 0.26, sy + 0.26):
                    fastener((fx, fy, 1.62), (0, 0, 1), radius=0.022, slot="metal_bare")
        # Rear radiator cooling grilles and tactical bustle warning light strip.
        grille((-2.33, -0.80, 0.74), (-2.26, 0.80, 1.24), 2, pitch=0.075)
        box((-2.32, -0.88, 1.28), (-2.28, 0.88, 1.38), "metal_dark", kind="hard")
        box((-2.335, -0.68, 1.30), (-2.315, 0.68, 1.36), "light_red", kind="raw")
        for sy in (-0.98, 0.98):
            box((-2.28, sy - 0.08, 0.64), (-2.24, sy + 0.08, 1.28), "hazard", kind="raw")

        # Dorsal fire-control sensor optic pod on top of the turret house.
        hexa([V(-0.96, -0.42, 1.64), V(-0.96, 0.42, 1.64), V(-0.88, 0.34, 2.08), V(-0.88, -0.34, 2.08),
              V(0.06, -0.40, 1.64), V(0.06, 0.40, 1.64), V(-0.04, 0.32, 2.08), V(-0.04, -0.32, 2.08)],
             "hull_secondary", kind="plate")
        box((-0.78, -0.26, 2.06), (-0.12, 0.26, 2.13), "hull_primary", kind="plate")
        # Recessed armoured visor and twin rangefinder glass lenses facing forward.
        box((-0.05, -0.30, 1.74), (0.07, 0.30, 2.00), "metal_dark", kind="hard")
        for sy in (-0.14, 0.14):
            cyl((0.05, sy, 1.88), (0.09, sy, 1.88), 0.085, "metal_bare", n=16)
            cyl((0.085, sy, 1.88), (0.098, sy, 1.88), 0.068, "glass", n=16, kind="raw")
        box((0.06, -0.24, 1.76), (0.085, 0.24, 1.80), "screen", kind="raw")
        box((0.06, -0.26, 1.98), (0.085, -0.14, 2.02), "light_red", kind="raw")
        for sy in (-0.28, 0.28):
            with placed((-0.72, sy, 2.08)):
                blade_antenna(0.56, slot="metal_dark")

    with mirrored(True):
        # Canted faceted armoured side casemate cheeks carrying the heavy trunnions.
        # Built as a tapered lofted wall from inboard gun-bay face (r=0.92) out to canted outer cheek (r=1.64 -> 1.24).
        inner_wall = [V(-1.14, 0.92, 0.48), V(1.18, 0.92, 0.48), V(1.24, 0.92, 0.90), V(0.84, 0.92, 1.56), V(-0.18, 0.92, 1.64), V(-1.14, 0.92, 1.58)]
        outer_wall = [V(-1.14, 1.58, 0.48), V(1.06, 1.52, 0.48), V(1.14, 1.46, 0.90), V(0.76, 1.28, 1.50), V(-0.18, 1.24, 1.62), V(-1.14, 1.26, 1.56)]
        loft_solid([inner_wall, outer_wall], "hull_primary", kind="plate")

        # Applique canted cheek armour plate, accent stripe and tactical light strip on outer flank.
        cheek_in = [V(-0.88, 1.48, 0.62), V(0.84, 1.44, 0.62), V(0.92, 1.40, 0.94), V(0.62, 1.28, 1.38), V(-0.88, 1.26, 1.42)]
        cheek_out = [p + Vector((0.0, 0.08, 0.015)) for p in cheek_in]
        loft_solid([cheek_in, cheek_out], "hull_secondary", kind="plate")

        # Recessed accent armour stripe and slim tactical white light strip along the cheek flank.
        box((-0.76, 1.47, 0.72), (0.76, 1.56, 0.84), "hull_accent", kind="plate")
        box((-0.68, 1.45, 0.88), (0.64, 1.52, 0.96), "metal_dark", kind="hard")
        box((-0.60, 1.515, 0.90), (0.56, 1.535, 0.94), "light_white", kind="raw")
        box((0.52, 1.46, 0.54), (0.94, 1.56, 0.66), "hazard", kind="raw")

        # Heavy external trunnion drum, machined bearing cap and bolt ring at PITCH_PIVOT.
        cyl((pf, 0.88, pu), (pf, 1.60, pu), 0.36, "metal_dark", n=24)
        cyl((pf, 1.60, pu), (pf, 1.68, pu), 0.25, "metal_bare", n=20)
        bolt_circle((pf, 1.60, pu), (0, 1, 0), 0.30, 10, size=0.024, slot="metal_bare")

        # Heavy twin elevation hydraulic jacks tucked inside the cheek wall, plus armoured conduit run.
        cyl((-0.44, 0.84, 0.60), (-0.12, 0.84, 1.04), 0.10, "metal_dark", n=14)
        cyl((-0.24, 0.84, 0.86), (-0.06, 0.84, 1.12), 0.06, "metal_bare", n=12)
        pipe([V(-1.05, 1.52, 0.60), V(-0.72, 1.58, 0.82), V(-0.18, 1.56, 0.92)], 0.036, "rubber", n=8, kind="raw")

        # Rear bustle side exhaust vent hood.
        hexa([V(-1.98, 1.24, 0.72), V(-1.24, 1.40, 0.72), V(-1.24, 1.40, 1.12), V(-1.98, 1.24, 1.12),
              V(-1.94, 1.38, 0.76), V(-1.28, 1.54, 0.76), V(-1.28, 1.54, 1.06), V(-1.94, 1.38, 1.06)],
             "metal_dark", kind="hard")


def build_guns():
    """Built round the pitch pivot (the local origin): faceted armoured mantlet and twin heavy
    shrouded rail/plasma barrels with muzzle brakes pointing along +F."""
    with mirrored(False):
        # Heavy armoured gun cradle between the turret cheeks and faceted sloped front mantlet.
        hexa([V(-0.80, -0.86, -0.34), V(-0.80, 0.86, -0.34), V(-0.80, 0.86, 0.36), V(-0.80, -0.86, 0.36),
              V(0.84, -0.86, -0.40), V(0.84, 0.86, -0.40), V(0.84, 0.86, 0.42), V(0.84, -0.86, 0.42)],
             "hull_secondary", kind="plate")
        # Sloped front mantlet blast shield with clipped corners.
        hexa([V(0.78, -0.88, -0.46), V(0.78, 0.88, -0.46), V(0.78, 0.88, 0.48), V(0.78, -0.88, 0.48),
              V(1.26, -0.78, -0.34), V(1.26, 0.78, -0.34), V(1.26, 0.78, 0.36), V(1.26, -0.78, 0.36)],
             "hull_primary", kind="plate")
        # Top armoured breech cover plate with bolted fasteners.
        box((-0.58, -0.66, 0.36), (0.64, 0.66, 0.46), "hull_primary", kind="plate")
        for fx in (-0.48, 0.52):
            for fy in (-0.56, 0.56):
                fastener((fx, fy, 0.46), (0, 0, 1), radius=0.022, slot="metal_bare")
        # Heavy transverse trunnion shaft spanning across the cradle into the base yokes.
        cyl((0.0, -1.04, 0.0), (0.0, 1.04, 0.0), 0.21, "metal_bare", n=20)
        # Coaxial rangefinder & targeting optic pod mounted cleanly between the two barrels.
        hexa([V(0.42, -0.18, 0.38), V(0.42, 0.18, 0.38), V(0.42, 0.14, 0.64), V(0.42, -0.14, 0.64),
              V(1.36, -0.16, 0.34), V(1.36, 0.16, 0.34), V(1.30, 0.12, 0.60), V(1.30, -0.12, 0.60)],
             "hull_secondary", kind="hard")
        cyl((1.32, 0.0, 0.48), (1.38, 0.0, 0.48), 0.095, "metal_dark", n=16)
        cyl((1.375, 0.0, 0.48), (1.39, 0.0, 0.48), 0.075, "glass", n=16, kind="raw")
        box((1.34, -0.13, 0.36), (1.37, 0.13, 0.40), "screen", kind="raw")
        # Central armoured barrel-spacing bridge bar ahead of the mantlet.
        box((1.22, -0.34, -0.14), (1.68, 0.34, 0.14), "metal_dark", kind="hard")
        box((1.34, -0.26, 0.14), (1.60, 0.26, 0.16), "hazard", kind="raw")

    with mirrored(True):
        r = BARREL_R
        axis = (1, 0, 0)
        # Heavy breech housing and rear feed duct.
        box((-0.74, r - 0.27, -0.26), (0.86, r + 0.27, 0.28), "metal_dark", kind="hard")
        pipe([V(-0.74, r + 0.14, 0.08), V(-0.92, r + 0.14, -0.02), V(-0.96, r + 0.14, -0.26)], 0.075, "rubber", n=10)

        # Heavy mantlet barrel collar.
        revolve((0, r, 0), axis,
                [(1.18, 0.0), (1.18, 0.285), (1.32, 0.285), (1.38, 0.245), (1.38, 0.0)],
                "metal_dark", n=24)

        # Faceted octagonal armoured barrel shroud (rail/plasma jacket) with cooling vents & charge slits.
        shroud_rings = [
            octagon_ring(1.32, r, 0.0, 0.255, 0.265, 0.085),
            octagon_ring(1.48, r, 0.0, 0.245, 0.255, 0.08),
            octagon_ring(3.16, r, 0.0, 0.215, 0.225, 0.07),
            octagon_ring(3.34, r, 0.0, 0.185, 0.190, 0.06),
        ]
        loft_solid(shroud_rings, "hull_secondary", kind="plate")
        # Armoured shroud top & bottom cooling ribs and dark heat-sink slots.
        for f0 in (1.62, 2.18, 2.72):
            for u_sign in (-1.0, 1.0):
                box((f0, r - 0.12, u_sign * 0.21), (f0 + 0.36, r + 0.12, u_sign * 0.255), "armor_dark", kind="raw")
            for r_sign in (-1.0, 1.0):
                y0, y1 = sorted((r + r_sign * 0.21, r + r_sign * 0.245))
                box((f0, y0, -0.075), (f0 + 0.36, y1, 0.075), "armor_dark", kind="raw")
        # Slim recessed glowing rail-accelerator charge strip along outboard flank of each barrel shroud.
        box((1.56, r + 0.215, -0.032), (3.12, r + 0.242, 0.032), "metal_dark", kind="hard")
        box((1.62, r + 0.238, -0.018), (3.06, r + 0.248, 0.018), "screen", kind="raw")
        # Accent tactical band collar round the shroud waist.
        revolve((0, r, 0), axis,
                [(2.04, 0.255), (2.16, 0.255), (2.16, 0.21), (2.04, 0.21)],
                "hull_accent", n=8, loop=True, start=math.pi / 8)

        # Heavy fluted outer barrel tube + top/bottom magnetic accelerator guide rails + clamp collars.
        cyl((3.22, r, 0.0), (MUZZLE_F - 0.04, r, 0.0), 0.145, "metal_bare", n=20)
        for u_sign in (-1.0, 1.0):
            u0, u1 = sorted((u_sign * 0.135, u_sign * 0.195))
            box((3.28, r - 0.045, u0), (MUZZLE_F - 0.72, r + 0.045, u1), "metal_dark", kind="hard")
        for fc, slot in ((3.68, "metal_dark"), (4.12, "hull_accent")):
            revolve((0, r, 0), axis,
                    [(fc, 0.205), (fc + 0.11, 0.205), (fc + 0.11, 0.14), (fc, 0.14)],
                    slot, n=16, loop=True)

        # Heavy faceted twin-baffle naval muzzle brake with triple side blast ports & dark bore cavity.
        revolve((0, r, 0), axis,
                [(MUZZLE_F - 0.78, 0.145), (MUZZLE_F - 0.74, 0.245), (MUZZLE_F - 0.08, 0.245),
                 (MUZZLE_F, 0.205), (MUZZLE_F, 0.105), (MUZZLE_F - 0.78, 0.105)],
                "metal_dark", n=8, loop=True, start=math.pi / 8)
        for fp in (MUZZLE_F - 0.64, MUZZLE_F - 0.44, MUZZLE_F - 0.24):
            for side in (-1.0, 1.0):
                y0, y1 = sorted((r + side * 0.205, r + side * 0.255))
                box((fp, y0, -0.075), (fp + 0.12, y1, 0.075), "armor_dark", kind="raw")
        cyl((MUZZLE_F - 0.74, r, 0.0), (MUZZLE_F - 0.50, r, 0.0), 0.102, "armor_dark", n=16, kind="raw")

        # Heavy under-barrel hydraulic recoil recuperator cylinder & clamp yoke.
        cyl((0.84, r, -0.34), (2.18, r, -0.34), 0.095, "metal_dark", n=14)
        cyl((2.10, r, -0.34), (2.72, r, -0.34), 0.058, "metal_bare", n=12)
        box((2.64, r - 0.11, -0.43), (2.78, r + 0.11, -0.18), "metal_dark", kind="hard")


def finish(name, out_dir, export, wear):
    obj, counts = finish_buckets(name)
    box_project_uvs(obj.data)
    bake_wear(obj, rays=wear)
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
        "ring_radius_m": RING_RADIUS,
        "yaw_limits": list(YAW_LIMITS),
        "pitch_limits": list(PITCH_LIMITS),
        "asset_paths": {"base": "/Game/Ships/Citadel/SM_turret_base", "guns": "/Game/Ships/Citadel/SM_turret_guns"},
        "space": "metres; f forward, r right, u up (the same axes and the same glb export as the ship)",
    }
    return [base, guns], info


def _mount_matrix(mount):
    """Blender-space 4x4 transform placing a turret on any Citadel mount (including canted V-flank mounts)."""
    up = Vector(mount["up"]).normalized()
    fwd = Vector((1.0, 0.0, 0.0))
    fwd = (fwd - up * fwd.dot(up)).normalized()
    right = up.cross(fwd).normalized()
    bx = to_blender(-right)
    by = to_blender(-fwd)
    bz = to_blender(up)
    origin = to_blender((mount["f"], mount["r"], mount["u"]))
    return Matrix((
        (bx[0], by[0], bz[0], origin[0]),
        (bx[1], by[1], bz[1], origin[1]),
        (bx[2], by[2], bz[2], origin[2]),
        (0.0, 0.0, 0.0, 1.0),
    ))


def place_for_preview(objects):
    """Copies of the capital turret on all twelve Citadel mounts, for the previews."""
    if not objects:
        return []
    base, guns = objects
    placed_objects = []
    for index, mount in enumerate(TURRETS):
        frame = _mount_matrix(mount)
        yaw_deg = -18.0 if mount["r"] > 0 else (18.0 if mount["r"] < 0 else (-12.0 if index % 2 == 0 else 12.0))
        pitch_deg = 8.0 if mount["up"][2] >= 0 else 4.0
        yaw = Matrix.Rotation(math.radians(yaw_deg), 4, "Z")
        for source, local in ((base, Matrix.Identity(4)),
                              (guns, Matrix.Translation(to_blender(PITCH_PIVOT)) @ Matrix.Rotation(math.radians(-pitch_deg), 4, "X"))):
            copy = bpy.data.objects.new(f"preview_{mount['name']}_{source.name}", source.data)
            copy.matrix_world = frame @ yaw @ local
            bpy.context.scene.collection.objects.link(copy)
            placed_objects.append(copy)
    return placed_objects
