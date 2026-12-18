"""Blender-side helpers for the people: turning a numpy Mesh into a skinned object, moving the
mannequin armature's bones to a character's skeleton, posing it the way the mannequin's animations
would (bone rotations only), and rendering the previews with the vertex colours showing."""

import math
import os

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

COLOUR_LAYER = "Paint"


def set_rest(armature, skeleton):
    """Moves every bone of the armature to its place in `skeleton` (orientations are untouched:
    head and tail are shifted together)."""
    bpy.ops.object.select_all(action="DESELECT")
    armature.select_set(True)
    bpy.context.view_layer.objects.active = armature
    bpy.ops.object.mode_set(mode="EDIT")
    inverse = armature.matrix_world.inverted()
    for name in skeleton.names:
        bone = armature.data.edit_bones[name]
        bone.use_connect = False
    for name in skeleton.names:
        bone = armature.data.edit_bones[name]
        bone.translate(inverse @ Vector(skeleton.head(name)) - bone.head)
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.update()
    worst = 0.0
    scale = armature.matrix_world.to_scale()[0]
    for i, name in enumerate(skeleton.names):
        got = np.array(armature.matrix_world @ armature.data.bones[name].matrix_local)
        got[:3, :3] /= scale
        worst = max(worst, float(np.abs(got - skeleton.rest[i]).max()))
    if worst > 2e-4:
        raise RuntimeError(f"the armature's rest pose is off by {worst}")
    return worst


def preview_material(name, look):
    material = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    material.use_nodes = True
    material.use_backface_culling = True
    tree = material.node_tree
    shader = next(node for node in tree.nodes if node.type == "BSDF_PRINCIPLED")
    for link in list(shader.inputs["Base Color"].links):
        tree.links.remove(link)
    paint = tree.nodes.get("Paint") or tree.nodes.new("ShaderNodeAttribute")
    paint.name = "Paint"
    paint.attribute_name = COLOUR_LAYER
    mix = tree.nodes.get("Mix") or tree.nodes.new("ShaderNodeMix")
    mix.name = "Mix"
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    mix.inputs["A"].default_value = (*look["base_color"], 1.0)
    tree.links.new(paint.outputs["Color"], mix.inputs["B"])
    tree.links.new(mix.outputs["Result"], shader.inputs["Base Color"])
    shader.inputs["Roughness"].default_value = look.get("roughness", 0.7)
    shader.inputs["Metallic"].default_value = look.get("metallic", 0.0)
    if look.get("kind") == "skin":
        try:
            shader.inputs["Subsurface Weight"].default_value = 0.25
            shader.inputs["Subsurface Radius"].default_value = (0.012, 0.005, 0.003)
            shader.inputs["Subsurface Scale"].default_value = 1.0
        except KeyError:
            pass
    return material


def to_object(mesh, name, slot_names, looks, bone_names, armature=None, weights=True):
    """A Blender object from a Mesh: materials by slot, the colour layer, skin weights as vertex
    groups, smooth shading with edges sharper than mesh.angle kept hard."""
    data = bpy.data.meshes.new(name)
    data.from_pydata(mesh.v.tolist(), [], mesh.f.tolist())
    data.update()
    for slot in slot_names:
        data.materials.append(preview_material(slot, looks[slot]))
    data.polygons.foreach_set("material_index", mesh.slot.astype(np.int32))
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    colours = np.ones((len(mesh.v), 4), np.float32)
    if "c" in mesh.a:
        colours[:, :3] = np.clip(mesh.a["c"], 0.0, 1.0)
    layer = data.color_attributes.new(COLOUR_LAYER, "FLOAT_COLOR", "POINT")
    layer.data.foreach_set("color", colours.reshape(-1))
    data.color_attributes.active_color = layer
    data.color_attributes.render_color_index = data.color_attributes.find(COLOUR_LAYER)
    if weights and "w" in mesh.a:
        w = mesh.a["w"]
        for b, bone in enumerate(bone_names):
            column = w[:, b]
            rows = np.nonzero(column > 0.0)[0]
            if len(rows) == 0:
                continue
            group = obj.vertex_groups.new(name=bone)
            whole = rows[column[rows] > 0.9999]
            if len(whole):
                group.add(whole.tolist(), 1.0, "REPLACE")
            for row in rows[column[rows] <= 0.9999]:
                group.add([int(row)], float(column[row]), "REPLACE")
    data.shade_smooth()
    if mesh.angle < 179.0:
        data.set_sharp_from_angle(angle=math.radians(mesh.angle))
    if armature is not None:
        modifier = obj.modifiers.new("Armature", "ARMATURE")
        modifier.object = armature
    return obj


def box_project_uvs(mesh):
    """A UV map by box projection (each face flattened along the axis it faces most, 1 UV unit =
    1 metre), as the armour has: nothing reads it, but an importer expects one to be there."""
    loops = len(mesh.loops)
    corner_vert = np.empty(loops, dtype=np.int32)
    mesh.loops.foreach_get("vertex_index", corner_vert)
    positions = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
    mesh.vertices.foreach_get("co", positions)
    positions = positions.reshape(-1, 3)[corner_vert]
    normals = np.empty(len(mesh.polygons) * 3, dtype=np.float32)
    mesh.polygons.foreach_get("normal", normals)
    totals = np.empty(len(mesh.polygons), dtype=np.int32)
    mesh.polygons.foreach_get("loop_total", totals)
    axis = np.repeat(np.argmax(np.abs(normals.reshape(-1, 3)), axis=1), totals)
    u = np.where(axis == 0, positions[:, 1], positions[:, 0])
    v = np.where(axis == 2, positions[:, 1], positions[:, 2])
    layer = mesh.uv_layers.new(name="UVMap") if not len(mesh.uv_layers) else mesh.uv_layers[0]
    layer.data.foreach_set("uv", np.stack((u, v), axis=1).reshape(-1).astype(np.float32))


def without_slots(obj, slot_names):
    """A copy of a mesh object lacking the faces of the named material slots (how the wearer
    sees themself in first person). The copy keeps the armature modifier."""
    copy = obj.copy()
    copy.data = obj.data.copy()
    bpy.context.scene.collection.objects.link(copy)
    hide = {i for i, slot in enumerate(copy.material_slots) if slot.material and slot.material.name.split(":")[-1].split(".")[0] in slot_names}
    bm = bmesh.new()
    bm.from_mesh(copy.data)
    bmesh.ops.delete(bm, geom=[face for face in bm.faces if face.material_index in hide], context="FACES")
    bm.to_mesh(copy.data)
    bm.free()
    return copy


def join_objects(objects, name):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    if len(objects) > 1:
        bpy.ops.object.join()
    joined = bpy.context.view_layer.objects.active
    joined.name = name
    joined.data.name = name
    return joined


# ----------------------------------------------------------------------------------------------
# Poses: bone rotations only, as an animation gives them.
# ----------------------------------------------------------------------------------------------

def turn_bone(armature, name, axis, degrees):
    """Turns a bone, in pose, about a world axis through its own joint."""
    bpy.context.view_layer.update()
    bone = armature.pose.bones[name]
    world = armature.matrix_world
    here = world @ bone.matrix.translation
    pivot = Matrix.Translation(here) @ Matrix.Rotation(math.radians(degrees), 4, Vector(axis)) @ Matrix.Translation(-here)
    bone.matrix = world.inverted() @ pivot @ world @ bone.matrix
    bpy.context.view_layer.update()


def shift_bone(armature, name, offset):
    bpy.context.view_layer.update()
    bone = armature.pose.bones[name]
    world = armature.matrix_world
    bone.matrix = world.inverted() @ Matrix.Translation(Vector(offset)) @ world @ bone.matrix
    bpy.context.view_layer.update()


def _both(entries):
    """Mirrors entries written for the left side to the right."""
    out = []
    for bone, axis, amount in entries:
        out.append((bone, axis, amount))
        if bone.endswith("_l"):
            if axis is None:
                out.append((bone[:-2] + "_r", None, (-amount[0], amount[1], amount[2])))
            else:
                out.append((bone[:-2] + "_r", axis, amount if axis[0] else -amount))
    return out


_FINGER_CURL = [(f"{finger}_{k:02d}_l", "curl", amount) for finger in ("index", "middle", "ring", "pinky") for k, amount in ((1, 18), (2, 22), (3, 12))]

POSES = {
    # bone, world axis (or None for a shift of the pelvis as a share of leg length), degrees; parents first.
    "rest": [],
    "down": _both([("clavicle_l", (0, 1, 0), 4), ("upperarm_l", (0, 1, 0), 30), ("lowerarm_l", (1, 0, 0), 22), ("lowerarm_l", (0, 0, 1), 12)]),
    "rifle": [("spine_03", (0, 0, 1), -10), ("head", (0, 0, 1), 8),
              ("upperarm_r", (0, 1, 0), -30), ("upperarm_r", (1, 0, 0), -20), ("lowerarm_r", (1, 0, 0), -75), ("lowerarm_r", (0, 0, 1), -25),
              ("upperarm_l", (0, 1, 0), 25), ("upperarm_l", (1, 0, 0), -55), ("upperarm_l", (0, 0, 1), -25), ("lowerarm_l", (1, 0, 0), -30),
              ("lowerarm_l", (0, 0, 1), -20),
              ("index_01_r", "curl", 40), ("index_02_r", "curl", 45), ("middle_01_r", "curl", 60), ("middle_02_r", "curl", 60),
              ("ring_01_r", "curl", 62), ("ring_02_r", "curl", 60), ("pinky_01_r", "curl", 64), ("pinky_02_r", "curl", 60),
              ("index_01_l", "curl", 35), ("index_02_l", "curl", 35), ("middle_01_l", "curl", 40), ("middle_02_l", "curl", 40),
              ("ring_01_l", "curl", 42), ("ring_02_l", "curl", 40), ("pinky_01_l", "curl", 44), ("pinky_02_l", "curl", 40)],
    "stride": [("thigh_l", (1, 0, 0), -38), ("calf_l", (1, 0, 0), 46), ("thigh_r", (1, 0, 0), 22), ("calf_r", (1, 0, 0), 18),
               ("foot_r", (1, 0, 0), 16), ("spine_02", (0, 0, 1), 8),
               ("upperarm_l", (0, 1, 0), 36), ("upperarm_r", (0, 1, 0), -36), ("upperarm_l", (1, 0, 0), 28), ("upperarm_r", (1, 0, 0), -32),
               ("lowerarm_l", (1, 0, 0), -30), ("lowerarm_r", (1, 0, 0), -62)],
    "crouch": [("pelvis", None, -0.46), ("spine_01", (1, 0, 0), 14), ("spine_03", (1, 0, 0), 12), ("head", (1, 0, 0), -18),
               ("thigh_l", (1, 0, 0), -96), ("calf_l", (1, 0, 0), 118), ("foot_l", (1, 0, 0), -22),
               ("thigh_r", (1, 0, 0), -52), ("calf_r", (1, 0, 0), 126), ("foot_r", (1, 0, 0), -30), ("ball_r", (1, 0, 0), -44),
               ("upperarm_l", (0, 1, 0), 30), ("upperarm_l", (1, 0, 0), -50), ("lowerarm_l", (1, 0, 0), -50),
               ("upperarm_r", (0, 1, 0), -34), ("upperarm_r", (1, 0, 0), -30), ("lowerarm_r", (1, 0, 0), -80)],
    "seated": [("pelvis", None, -0.425), ("spine_01", (1, 0, 0), -6), ("spine_03", (1, 0, 0), 8), ("head", (1, 0, 0), -4)]
              + _both([("thigh_l", (1, 0, 0), -84), ("calf_l", (1, 0, 0), 86), ("upperarm_l", (0, 1, 0), 28), ("upperarm_l", (1, 0, 0), -22),
                       ("lowerarm_l", (1, 0, 0), -48), ("lowerarm_l", (0, 0, 1), 20)]),
}


def set_pose(armature, name, leg_length=0.86):
    for bone in armature.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    for bone, axis, amount in POSES[name]:
        if axis is None:
            shift_bone(armature, bone, (0.0, 0.04, amount * leg_length))
        elif axis == "curl":
            # a finger curls about the axis across it: the bone's own Z in the mannequin's hands
            bpy.context.view_layer.update()
            pose_bone = armature.pose.bones[bone]
            across = (armature.matrix_world.to_3x3() @ pose_bone.matrix.to_3x3()).col[2].normalized()
            turn_bone(armature, bone, across, amount)
        else:
            turn_bone(armature, bone, axis, amount)
    bpy.context.view_layer.update()


# ----------------------------------------------------------------------------------------------
# Rendering.
# ----------------------------------------------------------------------------------------------

class Studio:
    """Lights, a floor and a camera for previews."""

    def __init__(self, scene):
        self.scene = scene
        world = bpy.data.worlds.new("World")
        world.use_nodes = True
        background = next(node for node in world.node_tree.nodes if node.type == "BACKGROUND")
        background.inputs["Color"].default_value = (0.20, 0.22, 0.25, 1.0)
        background.inputs["Strength"].default_value = 0.9
        scene.world = world
        ground_mesh = bpy.data.meshes.new("preview_ground")
        bm = bmesh.new()
        bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=30.0)
        bm.to_mesh(ground_mesh)
        bm.free()
        ground_material = bpy.data.materials.new("preview_ground")
        ground_material.use_nodes = True
        shader = next(node for node in ground_material.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
        shader.inputs["Base Color"].default_value = (0.16, 0.165, 0.17, 1.0)
        shader.inputs["Roughness"].default_value = 0.8
        ground_mesh.materials.append(ground_material)
        self.ground = bpy.data.objects.new("preview_ground", ground_mesh)
        scene.collection.objects.link(self.ground)
        self.lamps = []
        for location, energy, size, colour in (((-2.6, -3.4, 3.4), 520.0, 2.5, (1.0, 0.96, 0.9)), ((3.4, -2.2, 1.8), 170.0, 3.0, (0.8, 0.88, 1.0)),
                                               ((1.5, 3.6, 3.0), 380.0, 2.0, (0.9, 0.95, 1.0)), ((-3.0, 2.6, 1.2), 90.0, 2.5, (1.0, 0.9, 0.8))):
            data = bpy.data.lights.new("preview_lamp", "AREA")
            data.energy, data.size, data.color = energy, size, colour
            lamp = bpy.data.objects.new("preview_lamp", data)
            lamp.location = location
            lamp.rotation_euler = (Vector((0.0, 0.0, 1.2)) - Vector(location)).to_track_quat("-Z", "Y").to_euler()
            scene.collection.objects.link(lamp)
            self.lamps.append(lamp)
        self.camera_data = bpy.data.cameras.new("Camera")
        self.camera = bpy.data.objects.new("Camera", self.camera_data)
        scene.collection.objects.link(self.camera)
        scene.camera = self.camera
        scene.render.engine = "BLENDER_EEVEE"
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.exposure = -0.6
        try:
            scene.eevee.taa_render_samples = 24
            scene.eevee.use_raytracing = True
            scene.eevee.use_shadows = True
        except AttributeError:
            pass

    def shot(self, path, eye, target, lens=62, size=(800, 1200), flat=False, clip=0.02):
        scene = self.scene
        self.camera.location = eye
        self.camera.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
        self.camera_data.lens = lens
        self.camera_data.clip_start, self.camera_data.clip_end = clip, 100.0
        scene.render.resolution_x, scene.render.resolution_y = size
        if flat:
            scene.render.engine = "BLENDER_WORKBENCH"
            scene.display.shading.light = "FLAT"
            scene.display.shading.color_type = "VERTEX"
        else:
            scene.render.engine = "BLENDER_EEVEE"
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)


def first_person_views(eye):
    """What the wearer sees with the head's slots hidden: looking down at themself, and along
    a raised weapon arm. Nothing nearer than 21 cm is drawn, as in the game."""
    ex, ey, ez = eye
    return {
        "fp_down": ("down", (0.0, ey + 0.01, ez), (0.0, ey - 0.32, ez - 0.80), 16, (1200, 800)),
        "fp_rifle": ("rifle", (0.0, ey + 0.01, ez), (0.0, ey - 0.65, ez - 0.40), 16, (1200, 800)),
    }


def character_views(height, eye):
    """name: (pose, camera position, look-at, lens, size) for a figure of this height whose eyes
    are at `eye`."""
    h = height
    ex, ey, ez = eye
    mid = h * 0.52
    return {
        "front": ("rest", (0.0, -5.2, h * 0.62), (0.0, 0.0, mid), 62, (800, 1200)),
        "back": ("rest", (0.0, 5.2, h * 0.68), (0.0, 0.0, mid), 62, (800, 1200)),
        "side": ("rest", (5.2, 0.0, h * 0.62), (0.0, 0.0, mid), 62, (800, 1200)),
        "portrait": ("rest", (0.0, -1.25, ez + 0.01), (0.0, 0.0, ez - 0.045), 85, (1000, 1200)),
        "portrait_34": ("rest", (-0.72, -1.02, ez + 0.03), (0.0, -0.02, ez - 0.045), 85, (1000, 1200)),
        "zoom_eyes": ("rest", (0.0, -0.55, ez + 0.005), (0.0, 0.0, ez + 0.003), 200, (1200, 600)),
        "zoom_eye_side": ("rest", (-0.30, -0.42, ez + 0.02), (0.0, -0.09, ez), 200, (900, 700)),
        "zoom_mouth": ("rest", (-0.12, -0.55, ez - 0.07), (0.0, 0.0, ez - 0.07), 200, (1000, 700)),
        "zoom_torso": ("rest", (-0.9, -2.0, h * 0.80), (0.0, 0.0, h * 0.68), 85, (1100, 1100)),
        "zoom_torso_back": ("rest", (0.9, 2.0, h * 0.80), (0.0, 0.0, h * 0.68), 85, (1100, 1100)),
        "zoom_legs": ("rest", (-0.9, -2.2, h * 0.36), (0.0, 0.0, h * 0.27), 80, (1100, 1100)),
        "zoom_hand": ("rest", (-1.0, -1.0, h * 0.70), (-0.50 * h / 1.8, -0.22, h * 0.545), 150, (1000, 1000)),
        "pose_down": ("down", (-2.4, -4.4, h * 0.82), (0.0, 0.0, mid), 62, (800, 1200)),
        "pose_rifle": ("rifle", (-2.3, -3.6, h * 0.88), (0.0, -0.1, h * 0.56), 62, (800, 1200)),
        "pose_crouch": ("crouch", (-2.6, -3.4, h * 0.62), (0.0, -0.1, h * 0.34), 62, (800, 1200)),
        "pose_stride": ("stride", (3.4, -3.2, h * 0.72), (0.0, 0.0, mid), 62, (800, 1200)),
        "pose_seated": ("seated", (2.9, -3.3, h * 0.66), (0.0, -0.15, h * 0.40), 62, (800, 1200)),
    }


def render_views(studio, armature, out_dir, views, wanted=None, leg_length=0.86, prefix="preview_", clip=0.02):
    os.makedirs(out_dir, exist_ok=True)
    current = None
    for name, (pose, eye, target, lens, size) in views.items():
        if (wanted is not None and name not in wanted) or (wanted is None and name.startswith("zoom_")):
            continue
        if pose != current:
            set_pose(armature, pose, leg_length)
            current = pose
        studio.shot(os.path.join(out_dir, f"{prefix}{name}.png"), eye, target, lens, size, clip=clip)
    set_pose(armature, "rest")
