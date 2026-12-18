"""Checks on the finished Shrike (can the pilot see out, is the cockpit closed, does it fit its
bay, is anything floating) and the preview renders."""

import math
import os
import random

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import fighter_kit as kit
from fighter_kit import GAME_LENS, V, eye_ray, spread, test_card, to_blender
from fighter_plan import EYE, GEAR

LIMITS = {"length": 13.0, "width": 9.5, "height": 4.0}
TRIANGLES = (120000, 200000)


def check_binnacle(probe, bare):
    """Does the instrument binnacle hide any of the outside from the pilot that the hull does not
    hide anyway? `bare` is the ship without the binnacle. Along each azimuth: the steepest look
    down that still reaches open sky through the glass over the hull alone, the same with the
    binnacle in place, and the highest line of sight that lands on the binnacle. Then every line
    of sight on a fine grid is compared: none that reaches the sky past the bare hull may be
    stopped with the binnacle in place. Last, each display is looked at on a grid of points: every
    one must be in plain sight from the eye."""
    def outside(which, azimuth, down):
        end, through = which.see(EYE, eye_ray(azimuth, down))
        return end == "sky" and through

    azimuths = list(range(-60, 61, 4))
    alone, with_binnacle, top = [], [], []
    for azimuth in azimuths:
        steps = [tenth / 10.0 for tenth in range(0, 450)]
        alone.append(max((down for down in steps if outside(bare, azimuth, down)), default=None))
        with_binnacle.append(max((down for down in steps if outside(probe, azimuth, down)), default=None))
        on_it = None
        for down in steps:
            probe.cast(EYE, eye_ray(azimuth, down))
            if probe.hit_dash:
                on_it = down
                break
        top.append(on_it)
    gaps = [t - a for t, a in zip(top, alone) if t is not None and a is not None]
    compared = hidden = 0
    hidden_at = []
    for half in range(-140, 141):
        for quarter in range(0, 180):
            azimuth, down = half / 2.0, quarter / 4.0
            if outside(bare, azimuth, down):
                compared += 1
                if not outside(probe, azimuth, down):
                    hidden += 1
                    if len(hidden_at) < 8:
                        hidden_at.append([azimuth, down])
    # From outside, ahead of the ship and all round its nose: no line of sight may land on the
    # binnacle without passing through the glass first (it would be sticking out through the hull).
    showing = 0
    targets = [V(f, r, u) for f in spread(0.25, 1.85, 9) for r in spread(-0.70, 0.70, 15) for u in spread(0.2, 1.1, 7)]
    for azimuth in range(-90, 91, 10):
        for down in range(-80, 81, 20):
            origin = V(1.0, 0.0, 0.7) + eye_ray(azimuth, down) * 9.0
            for target in targets:
                probe.cast(origin, target - origin)
                showing += probe.hit_dash
    plain = {}
    for display in kit.DISPLAYS:
        seen = total = 0
        for i in range(9):
            for j in range(9):
                point = (display["centre"] + display["right"] * display["width"] * (i - 4) / 8.2 + display["up"] * display["height"] * (j - 4) / 8.2)
                _, slot = probe.cast(EYE, point - Vector(EYE))
                seen += slot == display["slot"]
                total += 1
        plain[display["slot"]] = round(seen / total, 2)
    return {"note": "degrees below the horizon, from the pilot's eye, along each azimuth (degrees right of straight ahead)",
            "azimuth_deg": azimuths, "lowest_sky_over_hull_alone_deg": alone, "lowest_sky_with_binnacle_deg": with_binnacle,
            "top_of_binnacle_deg": top, "least_clearance_under_hull_line_deg": round(min(gaps), 1) if gaps else None,
            "sight_lines_to_the_outside_compared": compared, "of_those_hidden_by_binnacle": hidden, "hidden_at_azimuth_and_down_deg": hidden_at,
            "sight_lines_from_outside_that_find_it_poking_through_the_hull": showing,
            "share_of_each_display_in_plain_sight": plain}


def check_view(probe, bare):
    """From the pilot's eye: what share of each part of the view is seen through glass?"""
    sectors = {"forward": (-30, 30, -8, 25), "left": (-100, -35, -5, 30), "right": (35, 100, -5, 30), "up": (-60, 60, 30, 75),
               "down_forward": (-25, 25, -25, -10), "rear_quarters": (110, 150, 0, 30)}
    result = {}
    for name, (az0, az1, el0, el1) in sectors.items():
        glass = total = 0
        for az in range(az0, az1 + 1, 3):
            for el in range(el0, el1 + 1, 3):
                a, e = math.radians(az), math.radians(el)
                _, through = probe.see(EYE, (math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)))
                glass += through
                total += 1
        result[name] = round(glass / total, 2)
    # How far below the horizon the pilot sees over the nose, straight ahead and off to each side:
    # the steepest look down that still goes out through the glass and misses the hull.
    over_nose = {}
    for az in (-90, -60, -40, -20, 0, 20, 40, 60, 90):
        a, lowest = math.radians(az), 0.0
        for tenth in range(0, 450):
            e = math.radians(-tenth / 10.0)
            end, through = probe.see(EYE, (math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)))
            if end != "sky" or not through:
                where = [round(v, 2) for v in probe.last_hit] if probe.last_hit is not None else None
                over_nose["stopped_by_" + str(az)] = (end if through else "no glass") + " at " + str(where)
                break
            lowest = tenth / 10.0
        over_nose[str(az)] = lowest
    result["down_over_nose_deg"] = over_nose
    result["down_forward_note"] = ("down_forward counts lines of sight that leave through the glass whether they end on the sky or on the "
                                   "ship's own nose. rear_quarters is the right-hand side, 110 to 150 degrees round from the nose. In "
                                   "down_over_nose_deg the canopy sill is what stops the view at 20 to 60 degrees off the nose; straight "
                                   "out to the side (90) the first thing below the horizon is the ship's own wing tip.")
    result["binnacle"] = check_binnacle(probe, bare)
    return result


def check_headroom(probe):
    """Clear height over the seated pilot's eye, and the nearest thing to the eye in any direction
    above the horizon (a helmet needs about 0.20 m)."""
    above, _ = probe.cast(EYE, (0, 0, 1), 5.0)
    nearest = 99.0
    for az in range(0, 360, 15):
        for el in range(0, 91, 15):
            a, e = math.radians(az), math.radians(el)
            distance, _ = probe.cast(EYE, (math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)), 5.0)
            if distance is not None:
                nearest = min(nearest, distance)
    return {"above_pilot_eye_m": round(above, 2) if above is not None else "open sky", "nearest_surface_above_eye_level_m": round(nearest, 2)}


def check_enclosed(ship):
    """Casts rays every way from inside the cockpit. A ray that reaches open sky without passing
    through glass has found a hole in the hull."""
    probe = kit.Probe(ship)
    holes, examples, total = 0, [], 0
    rng = random.Random(5)
    for origin in (EYE, (0.35, 0.2, 0.75), (-0.6, -0.3, 1.25), (1.3, 0.0, 0.45), (-1.4, 0.2, 1.1), (0.2, -0.45, 0.2)):
        for _ in range(5000):
            d = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized()
            end, through = probe.see(origin, d)
            total += 1
            if end == "sky" and not through:
                holes += 1
                if len(examples) < 5:
                    examples.append([round(v, 2) for v in (*origin, *d)])
    return {"rays_cast": total, "rays_escaping_through_hull": holes, "examples": examples}


def check_ground(ship, feet):
    """The lowest point of the mesh must be the ground (U = -GEAR), and every foot must stand on it."""
    lowest = min(v.co.z for v in ship.data.vertices)
    probe = kit.Probe(ship)
    standing = []
    for foot in feet:
        point = foot["point"]
        distance, slot = probe.cast((point[0], point[1], -GEAR - 0.5), (0, 0, 1), 1.0)
        standing.append(round(distance - 0.5, 4) if distance is not None else None)
    return {"lowest_point_u": round(lowest, 4), "ground_u": -GEAR, "gap_under_each_foot_m": standing,
            "ok": abs(lowest + GEAR) < 0.002 and all(gap is not None and abs(gap) < 0.002 for gap in standing)}


def check_floating(ship, limit=40):
    """Looks for parts that touch nothing: every connected piece of the mesh must cut into (or lie
    within 4 mm of) some other piece. Returns the pieces that do not, biggest first."""
    bm = bmesh.new()
    bm.from_mesh(ship.data)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    island = [-1] * len(bm.verts)
    count = 0
    for start in bm.verts:
        if island[start.index] >= 0:
            continue
        stack = [start]
        island[start.index] = count
        while stack:
            vert = stack.pop()
            for edge in vert.link_edges:
                other = edge.other_vert(vert)
                if island[other.index] < 0:
                    island[other.index] = count
                    stack.append(other)
        count += 1
    face_island = [island[face.verts[0].index] for face in bm.faces]
    tree = BVHTree.FromBMesh(bm, epsilon=0.004)
    touching = set()
    for a, b in tree.overlap(tree):
        if face_island[a] != face_island[b]:
            touching.add(face_island[a])
            touching.add(face_island[b])
    loose = {}
    for vert in bm.verts:
        index = island[vert.index]
        if index not in touching:
            loose.setdefault(index, []).append(vert.co.copy())
    # A piece that only rests on another (a key on a panel, a decal on a plate) cuts nothing: it
    # counts as touching if any of its corners is within 4 mm of some other piece.
    plain = BVHTree.FromBMesh(bm)
    found = []
    for index, points in loose.items():
        if any(face_island[hit[2]] != index for p in points for hit in plain.find_nearest_range(p, 0.004)):
            continue
        lo = Vector((min(p.x for p in points), min(p.y for p in points), min(p.z for p in points)))
        hi = Vector((max(p.x for p in points), max(p.y for p in points), max(p.z for p in points)))
        middle = (lo + hi) / 2
        gap = min((hit[3] for p in points[:60] for hit in plain.find_nearest_range(p, 0.25) if face_island[hit[2]] != index), default=None)
        found.append({"at": [round(-middle.y, 2), round(-middle.x, 2), round(middle.z, 2)],
                      "size_frua": [round(hi.y - lo.y, 3), round(hi.x - lo.x, 3), round(hi.z - lo.z, 3)],
                      "size_m": round((hi - lo).length, 3), "gap_m": round(gap, 4) if gap is not None else None})
    bm.free()
    found.sort(key=lambda item: -item["size_m"])
    return {"pieces": count, "pieces_touching_nothing": len(found), "examples": found[:limit],
            "note": "at = middle of the piece [f, r, u]; size_frua = its extent along f, r and u; gap_m = how far it is from the nearest other piece"}


def check_warped(ship, limit=24, worst=0.006):
    """Looks for faces bent out of their own plane. A plate that follows a twisting skin is bent a
    little; a face torn by a bevel that stops half way along one of its edges is bent a lot, and
    shows as a dark crack. Lists the faces (on the right-hand side) that are out of plane by more
    than `worst` metres, the worst first."""
    found = []
    mesh = ship.data
    for polygon in mesh.polygons:
        if polygon.loop_total < 4:
            continue
        points = [mesh.vertices[i].co for i in polygon.vertices]
        centre = polygon.center
        if centre.x > 0.0:
            continue                                   # Blender x is -R: keep the right-hand side only
        bend = max(abs((p - centre).dot(polygon.normal)) for p in points)
        if bend > worst:
            found.append({"at": [round(-centre.y, 2), round(-centre.x, 2), round(centre.z, 2)], "corners": polygon.loop_total,
                          "out_of_plane_m": round(bend, 4), "slot": ship.material_slots[polygon.material_index].name})
    found.sort(key=lambda item: -item["out_of_plane_m"])
    return {"faces_bent_more_than_m": worst, "count": len(found), "worst": found[:limit]}


def check_limits(length, width, height, triangles):
    result = {"length_m": [length, LIMITS["length"]], "width_m": [width, LIMITS["width"]], "height_m": [height, LIMITS["height"]],
              "triangles": [triangles, list(TRIANGLES)]}
    result["ok"] = (length <= LIMITS["length"] and width <= LIMITS["width"] and height <= LIMITS["height"]
                    and TRIANGLES[0] <= triangles <= TRIANGLES[1])
    return result


# ----------------------------------------------------------------------------------------------
# Previews.
# ----------------------------------------------------------------------------------------------

VIEWS = {
    # name: (camera position, look-at point, lens in mm, shadows)
    "front": ((11.2, 8.2, 3.7), (-0.3, 0.0, 0.3), 48, True),
    "front_left": ((10.6, -8.8, 3.3), (-0.3, 0.0, 0.3), 48, True),
    "rear": ((-12.6, 5.6, 2.4), (-1.2, -0.2, 0.5), 42, True),
    "rear_high": ((-11.5, 8.6, 4.8), (-1.0, 0.0, 0.3), 46, True),
    "side": ((-0.2, 26.0, 0.6), (-0.2, 0.0, 0.6), 62, True),
    "top": ((-0.3, 0.0, 27.0), (-0.3, 0.0, 0.0), 55, True),
    "front_on": ((16.0, 0.0, 0.9), (0.0, 0.0, 0.55), 60, True),
    "rear_on": ((-16.5, 0.0, 1.3), (0.0, 0.0, 0.6), 44, True),
    "front_low": ((10.0, -5.4, -0.7), (0.2, 0.0, 0.5), 38, True),
    "rear_low": ((-10.2, -3.4, -0.4), (-1.5, 0.0, 0.5), 32, True),
    "under": ((5.2, 4.4, -1.12), (-0.6, 0.3, 0.0), 22, False),
    "belly": ((2.5, 3.5, -14.0), (-0.4, 0.0, 0.0), 50, False),             # from under the ground, which is hidden for this one
    "gear": ((-1.0, 4.4, -0.55), (-3.4, 1.4, -0.6), 40, True),
    "nose_gear": ((3.9, -2.9, -0.5), (1.4, 0.0, -0.55), 40, True),
    "nose": ((7.6, 2.9, 1.3), (3.0, 0.0, 0.15), 42, True),
    "guns": ((6.0, 2.0, -0.95), (3.1, 0.0, -0.3), 45, False),
    "canopy": ((4.4, 3.5, 2.9), (0.0, 0.0, 1.0), 50, True),
    "canopy_rear": ((-4.2, 2.6, 2.6), (-0.6, 0.0, 1.1), 50, True),
    "intake": ((2.6, 4.2, 1.4), (-1.2, 1.4, 0.3), 50, True),
    "nozzle": ((-9.6, 2.9, 1.3), (-5.8, 0.9, 0.3), 50, True),
    "tail": ((-9.5, 5.0, 3.4), (-5.0, 1.3, 1.2), 42, True),
    "wing": ((0.8, 7.2, 2.7), (-2.6, 2.9, 0.1), 48, True),
    "wing_under": ((-0.2, 6.6, -1.0), (-2.6, 2.6, 0.0), 36, False),
    "ladder": ((3.4, -4.9, 0.3), (0.5, -0.8, -0.1), 45, True),
    "sill": ((1.5, 1.9, 1.55), (0.35, 0.72, 0.86), 70, False),
    "wear": ((11.2, 8.2, 3.7), (-0.3, 0.0, 0.3), 48, False),
    "wear_close": ((4.4, 3.5, 2.9), (0.0, 0.0, 1.0), 50, False),
    "wear_tail": ((-9.5, 5.0, 3.4), (-5.0, 1.3, 1.2), 42, False),
    "cockpit": ((-0.22, 0.0, 1.70), (0.95, 0.0, 0.40), 11, False),
    "cockpit_side": ((1.7, 2.0, 2.3), (0.0, 0.0, 0.75), 38, False),
    "cockpit_left": ((0.7, -0.05, 1.5), (-0.2, 0.9, 0.35), 14, False),
    # What the game's camera shows from the pilot's eye: 84 degrees across a 16:9 picture.
    "pilot_eye": (EYE, (EYE[0] + 5.0, 0.0, EYE[2]), GAME_LENS, False),
    "pilot_eye_down": (EYE, (EYE[0] + 5.0 * math.cos(math.radians(20.0)), 0.0, EYE[2] - 5.0 * math.sin(math.radians(20.0))), GAME_LENS, False),
    "pilot_eye_left": (EYE, (EYE[0] + 5.0 * math.cos(math.radians(70.0)), -5.0 * math.sin(math.radians(70.0)), EYE[2] - 1.2), GAME_LENS, False),
    "dash": ((-0.38, 0.0, 1.42), (0.80, 0.0, 0.93), 26, False),
}


def render_previews(out_dir, views, size=(1600, 900), looks=None, look_dir=None):
    """Renders the previews named in `views` (all of them if it is None, none if it is ["none"]),
    and any extra close-ups in `looks` (name: camera position, look-at point, lens, shadows)."""
    scene = bpy.context.scene
    for slot, letter in (("display_left", "L"), ("display_centre", "C"), ("display_right", "R")):
        if slot in bpy.data.materials:
            test_card(bpy.data.materials[slot], letter)
    ground_mesh = bpy.data.meshes.new("preview_ground")
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=90.0)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0.0, 0.0, -GEAR - 0.002))
    bm.to_mesh(ground_mesh)
    bm.free()
    ground_material = bpy.data.materials.new("preview_ground")
    ground_material.diffuse_color = (0.36, 0.37, 0.39, 1.0)
    ground_mesh.materials.append(ground_material)
    ground = bpy.data.objects.new("preview_ground", ground_mesh)
    scene.collection.objects.link(ground)

    world_data = bpy.data.worlds.new("World")
    world_data.color = (0.55, 0.62, 0.72)
    scene.world = world_data
    camera_data = bpy.data.cameras.new("Camera")
    camera = bpy.data.objects.new("Camera", camera_data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    scene.render.engine = "BLENDER_WORKBENCH"
    shading = scene.display.shading
    shading.light = "STUDIO"
    shading.color_type = "MATERIAL"
    shading.show_cavity = True
    shading.cavity_type = "BOTH"
    shading.cavity_ridge_factor = 1.2
    shading.cavity_valley_factor = 1.4
    shading.curvature_ridge_factor = 1.2
    shading.curvature_valley_factor = 1.2
    shading.show_specular_highlight = True
    shading.show_object_outline = False
    scene.display.light_direction = (0.35, 0.45, 0.82)
    scene.display.shadow_focus = 0.6
    scene.display.render_aa = "8"
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.view_settings.view_transform = "Standard"

    jobs = [(name, spec, os.path.join(out_dir, f"preview_{name}.png")) for name, spec in VIEWS.items() if views is None or name in views]
    jobs += [(name, spec, os.path.join(look_dir or out_dir, f"look_{name}.png")) for name, spec in (looks or {}).items()]
    for name, (eye, target, lens, shadows), path in jobs:
        camera.location = to_blender(eye)
        if name == "top":
            camera.rotation_euler = (0.0, 0.0, math.radians(90.0))      # straight down, nose to the left
        else:
            camera.rotation_euler = (to_blender(target) - camera.location).to_track_quat("-Z", "Y").to_euler()
        camera_data.lens = lens
        camera_data.clip_start = 0.03
        camera_data.clip_end = 300.0
        shading.show_shadows = shadows
        shading.shadow_intensity = 0.4
        behind = eye[0] < -6.0
        scene.display.light_direction = (-0.45, 0.70, 0.45) if behind else (0.35, 0.45, 0.82)
        shading.color_type = "VERTEX" if name.startswith("wear") else "TEXTURE"     # (material colours, but for the displays' test cards)
        ground.hide_render = name == "belly"
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(ground)
