"""Builds the game's people (the player and the NPCs at the station and the outpost) from code with
headless Blender: ordinary humans in everyday frontier clothes, each one skinned mesh on Epic's
mannequin skeleton so that every mannequin animation plays on them.

    blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tools/blender/make_people.py -- [options]

    options:  --only pilot,trader     build just these (the others' report entries and files are kept)
              --views front,portrait  render only these previews (default: the standard set; "none" for none; "all" adds
                                      the close-ups for checking work: zoom_eyes, zoom_eye_side, zoom_mouth, zoom_torso,
                                      zoom_torso_back, zoom_legs, zoom_hand). The pilot also gets fp_down and fp_rifle:
                                      the wearer's own view with the head's slots hidden
              --no-export             skip the FBX files and report.json (quick look while iterating);
                                      previews are then rendered straight from the built mesh
              --no-shade              skip the soft-shading pass (several seconds a character)
              --no-group              skip the group picture
              --bare                  bodies and heads only, no clothes (to look at fit and faces)
              --out DIR               write somewhere else than SourceAssets/generated/people

Reads SourceAssets/people/downloads/human-base-meshes-bundle-v1.4.1/human_base_meshes_bundle.blend
(Blender Studio's CC0 "Human Base Meshes"; see SourceAssets/people/SOURCES.md) and
Intermediate/mannequin/SKM_Manny_Simple.fbx. Writes, for every NAME, NAME/NAME.fbx and
NAME/preview_*.png, plus report.json and preview_group.png, under SourceAssets/generated/people.

How a person is put together (each step is a module beside this file)
---------------------------------------------------------------------
* people_base     reads the bundle's two realistic bodies at multiresolution level 1 into one vertex
                  order, and the mannequin's skeleton and skin.
* people_morph    reshapes the scanned body's face (and a little of its body) into one person.
* people_fit      sizes the mannequin's skeleton for the person (bone offsets only; every rest
                  orientation is the mannequin's) and poses the body onto it; skin weights are the
                  mannequin's own, read off its surface, fingers from the body's face sets.
* people_figure   measures the fitted body: landmarks, and the fields clothes are cut out with.
* people_head     eyeballs (iris, pupil and catch-light painted), lids moved to meet them, lashes,
                  raised brows; throws away the bags behind eyes and lips.
* people_hair     hair, buns, braids and beards as grooved solid shells grown off the scalp.
* people_cloth    the garment toolkit: shells offset from the body with real edges, drape, folds,
                  collars, cuffs, belts, pockets, buttons, boots.
* people_outfits  the six outfits.
* people_paint    vertex colours: skin (lips, flush, shadows, stubble, freckles, age), seams, grime
                  and soft shading where things hem each other in.
* people_character, people_cast, people_render   assembly, the six specs, Blender-side previews.

The frame is Blender's, in metres: a figure faces -Y, +X is its left, Z is up, its boot soles stand
on Z = 0. In Unreal that is (x, -y, z) * 100.
"""

import json
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
PROJECT = os.path.dirname(os.path.dirname(HERE))

import people_base  # noqa: E402
import people_fit  # noqa: E402
import people_render  # noqa: E402
from people_cast import CAST, ORDER  # noqa: E402
from people_character import build_character  # noqa: E402
from people_mesh import join  # noqa: E402

BUNDLE = os.path.join(PROJECT, "SourceAssets", "people", "downloads", "human-base-meshes-bundle-v1.4.1", "human_base_meshes_bundle.blend")
MANNEQUIN = os.path.join(PROJECT, "Intermediate", "mannequin", "SKM_Manny_Simple.fbx")
FRAME = "Blender, metres: the figure faces -Y, +X is its left, Z up, soles on Z = 0. In Unreal that is (x, -y, z) * 100."
FIRST_PERSON = {
    "hide_slots": ["skin_head", "hair", "eyes", "lashes_brows"],
    "note": "everything of the head above the collar line is in these slots and nothing else is; hide them for the wearer. "
            "Under them the neck is closed by a cap (slot skin_body). The pilot also has a dark lining inside the trunk (slot "
            "'lining', the only faces on the mesh that look inward), so that looking down through the near clip shows the inside "
            "of the clothes, not the ground.",
}
NOTES = [
    "NAME/NAME.fbx: one skinned mesh 'NAME' under an armature object named 'root' (which Unreal turns back into the root bone), "
    "centimetres, exported exactly as the armour is. Import onto /Game/Characters/Mannequins/Meshes/SK_Mannequin with normals imported, "
    "vertex colours replaced, no materials, no morph targets, use_t0_as_ref_pose off.",
    "Skeleton: every bone of the mannequin with the mannequin's rest ORIENTATION; only bone offsets differ (see each character's "
    "bones_moved). The whole skeleton is scaled for the person's height, the pelvis is raised by what the boot soles add, the finger "
    "bones have the lengths of the person's own fingers, and shoulders/hips may be a few per cent wider or narrower. So bone "
    "translations must come from the mesh's rest pose (the skeleton's translation retargeting: 'Skeleton' on every bone, "
    "'Animation Scaled' on the pelvis, 'Animation' on the root), rotations from the animation.",
    "The ik_foot_*, ik_hand_* bones sit on the feet and hands of each person's own rest pose, as they do on the mannequin; an animation's "
    "ik bone tracks are the mannequin's and will not match a shorter or taller person exactly.",
    "Vertex colours: one layer ('Paint', COLOR_0), written as display (sRGB-encoded) values exactly as the armour's Wear layer is, so "
    "pow(colour, 2.2) gives the multiplier: a slot is drawn as its base_color times that. White is the slot's plain colour. No UVs matter.",
    "Material slots are named for what they are and listed under each character's 'materials' in the order they appear on the mesh. "
    "Skin under clothing has been removed, and clothing under other clothing; nothing is double-sided except the lashes "
    "(which carry their own back faces).",
    "Skin weights: at most four bones a vertex. Clothes take the weights of the body beneath them; hard things (buckles, plates, the "
    "tablet, tools) follow one bone.",
]


def export_fbx(armature, obj, path):
    """Out to Unreal exactly as make_armor.py does it: armature object named 'root', no parent,
    centimetres. The scene is put back to metres afterwards."""
    scene = bpy.context.scene
    world = armature.matrix_world.copy()
    name = armature.name
    armature.name = "root"
    armature.parent = None
    armature.matrix_world = Matrix.Identity(4)
    obj.data.transform(Matrix.Scale(100.0, 4))
    scene.unit_settings.scale_length = 0.01
    obj.parent = armature
    obj.matrix_parent_inverse = Matrix.Identity(4)
    bpy.ops.object.select_all(action="DESELECT")
    armature.select_set(True)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = armature
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"ARMATURE", "MESH"}, add_leaf_bones=False,
                             bake_anim=False, mesh_smooth_type="FACE", colors_type="SRGB")
    obj.data.transform(Matrix.Scale(0.01, 4))
    scene.unit_settings.scale_length = 1.0
    armature.matrix_world = world
    armature.name = name
    bpy.context.view_layer.update()


def import_fbx(path, looks):
    """Brings an exported character back in (to check it and to render it as exported)."""
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.fbx(filepath=path, automatic_bone_orientation=False, ignore_leaf_bones=False)
    new = [obj for obj in bpy.context.scene.objects if obj not in before]
    armature = next(obj for obj in new if obj.type == "ARMATURE")
    mesh = next(obj for obj in new if obj.type == "MESH")
    layer = mesh.data.color_attributes[0].name if len(mesh.data.color_attributes) else None
    for slot in mesh.material_slots:
        name = slot.material.name.split(".")[0] if slot.material else ""
        if name not in looks:
            raise RuntimeError(f"{path}: slot '{name}' is not in the character's materials")
        material = people_render.preview_material(f"{os.path.basename(path)}:{name}", looks[name])
        if layer:
            material.node_tree.nodes["Paint"].attribute_name = layer
        slot.material = material
    return armature, mesh


def check_export(armature, mesh, manny, built, log):
    """The exported file read back: the mannequin's bones and orientations, weights on every
    vertex, colours present, the triangle count."""
    names = [bone.name for bone in armature.data.bones]
    if names != manny.names:
        raise RuntimeError("the exported skeleton's bones are not the mannequin's")
    scale = armature.matrix_world.to_scale()[0]
    worst_turn, worst_place = 0.0, 0.0
    for i, bone in enumerate(armature.data.bones):
        got = np.array(armature.matrix_world @ bone.matrix_local)
        got[:3, :3] /= scale
        worst_turn = max(worst_turn, float(np.abs(got[:3, :3] - manny.rest[i][:3, :3]).max()))
        worst_place = max(worst_place, float(np.abs(got[:3, 3] - built["skeleton"].rest[i][:3, 3]).max()))
    if worst_turn > 2e-3 or worst_place > 5e-4:
        raise RuntimeError(f"exported rest pose is off: orientation {worst_turn}, position {worst_place}")
    data = mesh.data
    data.calc_loop_triangles()
    triangles = len(data.loop_triangles)
    loose = sum(1 for v in data.vertices if not v.groups)
    most = max(len(v.groups) for v in data.vertices)
    if loose or most > 4:
        raise RuntimeError(f"exported weights: {loose} vertices without weights, up to {most} bones a vertex")
    if not len(data.color_attributes):
        raise RuntimeError("the exported mesh has no vertex colours")
    log(f"CHECK {built['name']}: {triangles} triangles, {len(data.vertices)} vertices, {len(mesh.material_slots)} slots, "
        f"rest orientations within {worst_turn:.1e}, positions within {worst_place * 1000:.2f} mm")
    return triangles


def remove_objects(objects):
    for obj in objects:
        data = obj.data
        kind = obj.type
        bpy.data.objects.remove(obj)
        if kind == "MESH" and data.users == 0:
            bpy.data.meshes.remove(data)
        elif kind == "ARMATURE" and data.users == 0:
            bpy.data.armatures.remove(data)


def bone_local_cm(skeleton, bone, point, directions):
    """A point (metres) and directions in the space of a bone as Unreal has it: centimetres, and
    Unreal's Y is Blender's -Y."""
    inverse = np.linalg.inv(skeleton.rest[skeleton.index[bone]])
    flip = np.array((1.0, -1.0, 1.0))
    local = (inverse[:3, :3] @ np.asarray(point) + inverse[:3, 3]) * 100.0 * flip
    turned = []
    for d in directions:
        t = (inverse[:3, :3] @ np.asarray(d)) * flip
        turned.append([round(float(x), 4) for x in t / np.linalg.norm(t)])
    return [round(float(x), 2) for x in local], turned


def report_entry(built, triangles, name):
    slots = built["slots"]
    looks = slots.looks
    entry = {
        "fbx": f"{name}/{name}.fbx",
        "who": built["who"],
        "height_m": round(built["height"], 3),
        "height_note": f"to the top of the head, standing in boots; with hair the mesh reaches {built['top']:.3f} m and its lowest point is "
                       f"{built['low']:.3f} m",
        "eye": [round(float(x), 4) for x in built["eye"]],
        "eye_note": f"midway between the eyes, which are {built['eye_half'] * 100:.1f} cm either side of it in x",
        "triangles": triangles,
        "materials": {slot: looks[slot] for slot in slots.names},
        "triangles_by_slot": built["per_slot"],
        "bones_moved": "yes" if built["moved"] > 5e-4 else "no",
        "bones_moved_note": f"largest offset from the mannequin's rest pose {built['moved'] * 100:.1f} cm (at {built['moved_bone']}); "
                            f"the skeleton is the mannequin's scaled by {built['info']['s']:.3f} and raised {built['info']['lift'] * 100:.1f} cm "
                            f"for the boot soles, the shoulder joints at {built['info']['shoulders']:.2f} of the mannequin's reach from the "
                            f"clavicles, the neck bones at {built['info']['neck']:.2f} of its length, the hand and finger bones fitted to "
                            f"the person's own hand; rest orientations are the mannequin's",
        "skeleton_scale": round(built["info"]["s"], 4),
        "pelvis_height_m": round(float(built["skeleton"].head("pelvis")[2]), 4),
        "notes": built["extra"].get("notes", ""),
    }
    holster = built["extra"].get("holster")
    if holster:
        point, down, out = holster["point"], holster["muzzle"], holster["outward"]
        local, axes = bone_local_cm(built["skeleton"], holster["bone"], point, [down, out])
        entry["holster"] = {
            "bone": holster["bone"], "position_cm": local, "muzzle_axis": axes[0], "outward_axis": axes[1],
            "world_point_m": [round(float(x), 4) for x in point],
            "world_muzzle_axis": [round(float(x), 4) for x in down], "world_outward_axis": [round(float(x), 4) for x in out],
            "note": "position is the middle of the holster plate's outer face, in the bone's own space as Unreal sees it; lay the "
                    "pistol's slide flat against the plate with its muzzle along muzzle_axis (down the thigh) and its left side along "
                    "outward_axis",
        }
    return entry


def main():
    arguments = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []

    def option(flag, default=None):
        return arguments[arguments.index(flag) + 1] if flag in arguments else default

    names = option("--only").split(",") if "--only" in arguments else list(ORDER)
    views = option("--views").split(",") if "--views" in arguments else None
    everything = views == ["all"]
    out_dir = os.path.abspath(option("--out", os.path.join(PROJECT, "SourceAssets", "generated", "people")))
    export = "--no-export" not in arguments
    bare = "--bare" in arguments
    os.makedirs(out_dir, exist_ok=True)
    started = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    bundle = people_base.load_bundle(BUNDLE, os.path.join(PROJECT, "Intermediate", "people"))
    manny = people_base.Mannequin(MANNEQUIN)
    topo = people_fit.Topology(bundle["quads"], bundle["sets"])
    ctx = {"bundle": bundle, "manny": manny, "topo": topo, "weights": people_fit.WeightSource(manny),
           "occlusion": "--no-shade" not in arguments, "debug": "--debug" in arguments}
    studio = people_render.Studio(scene)
    print(f"READY in {time.time() - started:.1f} s")

    report_path = os.path.join(out_dir, "report.json")
    report = {}
    if os.path.exists(report_path):
        with open(report_path) as handle:
            report = json.load(handle)
    report["frame"] = FRAME
    report["first_person"] = FIRST_PERSON
    report["source"] = "Bodies: Blender Studio 'Human Base Meshes' bundle v1.4.1 (CC0), see SourceAssets/people/SOURCES.md; " \
                       "everything else by Tools/blender/make_people.py"
    report["notes"] = NOTES

    for name in names:
        spec = CAST[name]
        built = build_character(name, spec, ctx, bare=bare)
        folder = os.path.join(out_dir, name)
        os.makedirs(folder, exist_ok=True)
        slots = built["slots"]
        people_render.set_rest(manny.armature, built["skeleton"])
        groups = {}
        for part in built["parts"]:
            groups.setdefault(part.angle, []).append(part)
        objects = [people_render.to_object(join(parts), f"{name}_{i}", slots.names, slots.looks, manny.names)
                   for i, (angle, parts) in enumerate(sorted(groups.items()))]
        obj = people_render.join_objects(objects, name)
        people_render.box_project_uvs(obj.data)
        modifier = obj.modifiers.new("Armature", "ARMATURE")
        modifier.object = manny.armature
        obj.data.calc_loop_triangles()
        triangles = len(obj.data.loop_triangles)
        armature, shown = manny.armature, [obj]
        if export:
            path = os.path.join(folder, f"{name}.fbx")
            export_fbx(manny.armature, obj, path)
            remove_objects([obj])
            armature, mesh = import_fbx(path, slots.looks)
            triangles = check_export(armature, mesh, manny, built, print)
            shown = [armature, mesh]
            if not (30000 <= triangles <= 80000) and not bare:
                print(f"WARNING {name}: {triangles} triangles is outside 30,000 to 80,000")
            report[name] = report_entry(built, triangles, name)
            if "holster" in report[name]:
                report["holster"] = dict(report[name]["holster"], character=name)
            with open(report_path, "w") as handle:
                json.dump(report, handle, indent=2)
        if views != ["none"]:
            all_views = people_render.character_views(built["height"], built["eye"])
            leg = float(built["skeleton"].head("thigh_l")[2])
            people_render.render_views(studio, armature, folder, all_views, list(all_views) if everything else views, leg_length=leg)
            if name == "pilot" and (views is None or everything or any(v.startswith("fp_") for v in views)):
                # the wearer's own view: the head's slots hidden
                body = shown[-1] if export else obj
                headless = people_render.without_slots(body, FIRST_PERSON["hide_slots"])
                body.hide_render = True
                people_render.render_views(studio, armature, folder, people_render.first_person_views(built["eye"]),
                                           None if everything else views, leg_length=leg, clip=0.21)
                body.hide_render = False
                remove_objects([headless])
        remove_objects(shown if export else [obj])
        print(f"DONE {name}: {triangles} triangles, height {built['height']:.3f} m, eye {np.round(built['eye'], 3)}, "
              f"bones moved up to {built['moved'] * 100:.1f} cm, at {time.time() - started:.1f} s")

    if export and "--no-group" not in arguments and views != ["none"]:
        group_picture(studio, out_dir, report)
    print(f"ALL DONE in {time.time() - started:.1f} s")


def group_picture(studio, out_dir, report):
    """All six as exported, side by side, arms at their sides."""
    shown = []
    present = [name for name in ORDER if name in report and os.path.exists(os.path.join(out_dir, name, f"{name}.fbx"))]
    if not present:
        return
    spacing = 0.78
    for i, name in enumerate(present):
        armature, mesh = import_fbx(os.path.join(out_dir, name, f"{name}.fbx"), report[name]["materials"])
        people_render.set_pose(armature, "down")
        armature.location.x = (i - (len(present) - 1) / 2.0) * spacing
        armature.rotation_euler.z = math.radians((i - (len(present) - 1) / 2.0) * -4.0)
        shown += [armature, mesh]
    bpy.context.view_layer.update()
    width = spacing * len(present)
    studio.shot(os.path.join(out_dir, "preview_group.png"), (0.0, -8.6, 1.25), (0.0, 0.0, 0.93), 50, (1600, 900))
    studio.shot(os.path.join(out_dir, "preview_group_faces.png"), (0.0, -11.8, 1.68), (0.0, 0.0, 1.56), 85, (2000, 520))
    remove_objects(shown)


main()
