"""The raw material for the people: the two realistic bodies of Blender Studio's "Human Base
Meshes" bundle (CC0) and Epic's mannequin, read into plain numpy arrays.

The bundle is data: its two body objects are appended into an empty scene (nothing in the file is
run, and its text blocks are never loaded), evaluated at multiresolution level 1 and brought into
one vertex order, so that a vertex index means the same spot on the man and on the woman.
"""

import os

import bpy
import numpy as np

BODY_OBJECTS = {"male": "GEO-body_male_realistic", "female": "GEO-body_female_realistic"}
EYE_OBJECTS = {"male": ("GEO-body_male_realistic.eye.L", "GEO-body_male_realistic.eye.R"),
               "female": ("GEO-body_female_realistic.eye.L", "GEO-body_female_realistic.eye.R")}
CACHE_VERSION = 3

# The bundle's sculpt face sets, which cut the body up at its joints (the same on both bodies).
# +X is the figure's left.
SET = {
    "torso": 1, "socket_l": 2, "socket_r": 3, "ear_l": 4, "ear_r": 5, "mouth_up": 7, "mouth_low": 8,
    "hand_l": 9, "hand_r": 10, "forearm_r": 11, "forearm_l": 12, "foot_r": 13, "foot_l": 14,
    "shin_l": 15, "shin_r": 16, "head": 17, "pelvis": 18, "waist": 19, "upperarm_r": 20, "upperarm_l": 21,
    "jaw": 22, "thigh_r": 23, "thigh_l": 24, "toes_l": 25, "toes_r": 26,
}
# The separate toes (the "toes" sets above are the ball of the foot).
TOE_SETS = {"l": list(range(46, 64)), "r": list(range(27, 46))}
# Fingers: (first, second, third phalanx, nail).
FINGER_SETS = {
    "pinky_l": (64, 65, 66, 67), "ring_l": (68, 69, 70, 71), "middle_l": (72, 73, 74, 75), "index_l": (76, 77, 78, 79),
    "thumb_l": (80, 81, 82, 83), "thumb_r": (84, 85, 86, 87), "index_r": (88, 89, 90, 91), "middle_r": (92, 93, 94, 95),
    "ring_r": (96, 97, 98, 99), "pinky_r": (100, 101, 102, 103),
}


def _evaluated(obj, level):
    modifier = obj.modifiers[0]
    modifier.levels = level
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    mesh = obj.evaluated_get(depsgraph).to_mesh()
    count = len(mesh.vertices)
    co = np.empty(count * 3)
    mesh.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    if any(len(p.vertices) != 4 for p in mesh.polygons):
        raise RuntimeError(f"{obj.name}: level {level} is not all quads")
    quads = np.empty(len(mesh.polygons) * 4, dtype=np.int32)
    mesh.polygons.foreach_get("vertices", quads)
    quads = quads.reshape(-1, 4)
    sets = np.empty(len(mesh.polygons), dtype=np.int32)
    mesh.attributes[".sculpt_face_set"].data.foreach_get("value", sets)
    obj.evaluated_get(depsgraph).to_mesh_clear()
    return co, quads, sets


def _keys(quads, base_count):
    """A name for every level-1 vertex that does not depend on the order of the faces: an original
    vertex is itself, an edge's new vertex is its two ends, a face's new vertex is its corners."""
    count = int(quads.max()) + 1
    original = quads < base_count
    if not (original.sum(axis=1) == 1).all():
        raise RuntimeError("subdivision does not put the original vertices first")
    neighbours = [set() for _ in range(count)]
    for quad in quads:
        for k in range(4):
            a, b = int(quad[k]), int(quad[(k + 1) % 4])
            neighbours[a].add(b)
            neighbours[b].add(a)
    keys = [None] * count
    for i in range(base_count):
        keys[i] = (i,)
    # which original vertex each quad holds
    corner_of = quads[np.arange(len(quads)), np.argmax(original, axis=1)]
    around = [set() for _ in range(count)]
    for quad, corner in zip(quads, corner_of):
        for v in quad:
            around[int(v)].add(int(corner))
    for i in range(base_count, count):
        ends = sorted(n for n in neighbours[i] if n < base_count)
        if len(ends) == 2:
            keys[i] = ("e", ends[0], ends[1])
        elif len(ends) == 0:
            keys[i] = ("f",) + tuple(sorted(around[i]))
        else:
            raise RuntimeError("unexpected subdivision vertex")
    return keys


def load_bundle(blend_path, cache_dir):
    """Returns {"male": verts, "female": verts, "quads", "sets", "eyes": {sex: (2, 3)}, "eye_radius"},
    in the bundle's own frame (metres, facing -Y, +X the figure's left, soles near Z = 0)."""
    cache = os.path.join(cache_dir, f"base_v{CACHE_VERSION}.npz")
    if os.path.exists(cache) and os.path.getmtime(cache) > os.path.getmtime(blend_path):
        data = np.load(cache)
        return {"male": data["male"], "female": data["female"], "quads": data["quads"], "sets": data["sets"],
                "eyes": {"male": data["eyes_male"], "female": data["eyes_female"]}, "eye_radius": float(data["eye_radius"])}
    wanted = list(BODY_OBJECTS.values()) + [n for pair in EYE_OBJECTS.values() for n in pair]
    with bpy.data.libraries.load(blend_path, link=False) as (src, dst):
        dst.objects = [n for n in wanted if n in src.objects]
    loaded = {obj.name: obj for obj in dst.objects}
    scene = bpy.context.scene
    for obj in dst.objects:
        scene.collection.objects.link(obj)
    bpy.context.view_layer.update()
    out, eyes, radius = {}, {}, 0.0121
    base_count = None
    for sex, name in BODY_OBJECTS.items():
        obj = loaded[name]
        base_count = len(obj.data.vertices)
        origin = np.array(obj.matrix_world.translation[:])
        co, quads, sets = _evaluated(obj, 1)
        out[sex] = (co, quads, sets)
        pair = []
        for eye_name in EYE_OBJECTS[sex]:
            eye = loaded[eye_name]
            pair.append(np.array(eye.matrix_world.translation[:]) - origin)
            corner = max(abs(c) for v in eye.data.vertices for c in v.co)
            radius = float(corner * eye.matrix_world.to_scale()[0])
        eyes[sex] = np.array(pair)
    co_m, quads_m, sets_m = out["male"]
    co_f, quads_f, sets_f = out["female"]
    keys_m = _keys(quads_m, base_count)
    keys_f = _keys(quads_f, base_count)
    where = {key: i for i, key in enumerate(keys_m)}
    order = np.array([where[key] for key in keys_f])      # female vertex i is male vertex order[i]
    female = np.empty_like(co_f)
    female[order] = co_f
    # The woman's right eye sits a little off in the file; make the pair symmetrical.
    for sex in eyes:
        left, right = eyes[sex]
        mid = 0.5 * (left + right * np.array((-1.0, 1.0, 1.0)))
        eyes[sex] = np.array((mid, mid * np.array((-1.0, 1.0, 1.0))))
    for obj in dst.objects:
        bpy.data.objects.remove(obj)
    os.makedirs(cache_dir, exist_ok=True)
    np.savez_compressed(cache, male=co_m, female=female, quads=quads_m, sets=sets_m, eyes_male=eyes["male"],
                        eyes_female=eyes["female"], eye_radius=radius)
    return {"male": co_m, "female": female, "quads": quads_m, "sets": sets_m, "eyes": eyes, "eye_radius": radius}


class Mannequin:
    """Epic's mannequin as Blender imports it, in metres: bone names and parents, rest matrices
    (armature space, 4x4), and the skin (vertices, triangles, weights) to borrow weights from."""

    def __init__(self, fbx_path):
        bpy.ops.import_scene.fbx(filepath=fbx_path, automatic_bone_orientation=False, ignore_leaf_bones=False)
        self.armature = next(obj for obj in bpy.context.scene.objects if obj.type == "ARMATURE")
        skin = next(obj for obj in bpy.context.scene.objects if obj.type == "MESH" and obj.parent == self.armature)
        world = self.armature.matrix_world
        bones = self.armature.data.bones
        self.names = [bone.name for bone in bones]
        self.index = {name: i for i, name in enumerate(self.names)}
        self.parent = [self.index[bone.parent.name] if bone.parent else -1 for bone in bones]
        self.rest = np.array([np.array(world @ bone.matrix_local) for bone in bones])
        scale = world.to_scale()[0]
        self.rest[:, :3, :3] /= scale                      # pure rotations; positions in metres
        self.head = self.rest[:, :3, 3].copy()
        mesh = skin.data
        count = len(mesh.vertices)
        co = np.empty(count * 3)
        mesh.vertices.foreach_get("co", co)
        matrix = np.array(skin.matrix_world)
        self.verts = co.reshape(-1, 3) @ matrix[:3, :3].T + matrix[:3, 3]
        mesh.calc_loop_triangles()
        tris = np.empty(len(mesh.loop_triangles) * 3, dtype=np.int32)
        mesh.loop_triangles.foreach_get("vertices", tris)
        self.tris = tris.reshape(-1, 3)
        group_bone = [self.index.get(group.name, -1) for group in skin.vertex_groups]
        self.weights = np.zeros((count, len(self.names)), dtype=np.float32)
        for vertex in mesh.vertices:
            for element in vertex.groups:
                bone = group_bone[element.group]
                if bone >= 0:
                    self.weights[vertex.index, bone] = element.weight
        self.weights /= np.maximum(self.weights.sum(axis=1, keepdims=True), 1e-9)
        bpy.data.objects.remove(skin)

    def local(self):
        """Every bone's rest matrix relative to its parent."""
        out = np.empty_like(self.rest)
        for i, parent in enumerate(self.parent):
            out[i] = self.rest[i] if parent < 0 else np.linalg.inv(self.rest[parent]) @ self.rest[i]
        return out
