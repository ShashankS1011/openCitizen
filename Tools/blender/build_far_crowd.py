"""The street figures once more, for crowds that are drawn as instances: about 6,000 and 1,500 triangles.

    blender -b -P Tools/blender/build_far_crowd.py -- --roles hand_averagefemale,... [--source <folder>] [--preview]

Takes the finished SK_StreetWear_<role>.fbx (build_street_wear.py) and not the clothes, so that paint, dyes, bones and
pose are those of the figure one sees closer up. The meaning of the paint stays: alpha 1 skin, a half hair, 0 cloth;
the first UV holds the haircuts a piece belongs to, or the dye.
Mid keeps every haircut. Far has one cap of short hair on everybody (UV 0, 0: never folded away) and the bob and the
long hair as pieces of their own.
"""
import argparse
import json
from math import sin, cos
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
from mathutils.interpolate import poly_3d_calc

HERE = Path(__file__).resolve()
ART = HERE.parents[2]/"SourceAssets/generated"
BONES = 79
BOB, LONG, LOOSE, LAYERS = 4, 5, 8, 3
BEARDS, BEARD = (9, 10), 130       # (build_street_wear.py; far has none)
# body, head, short hair, hanging hair
SHARE = {"mid": (3700, 850, 900, 620), "far": (900, 220, 150, 230)}
# At what distance the picture is taken: the pixels a figure has there on a wide screen at 1440 lines, enlarged.
# What the wearers of each line may have on their heads (the shares in SpaceHeadwear.h). All of them are on the figure, folded away like the
# haircuts somebody does not wear, so that the hat and its dye belong to the person. First UV: HAT and up, in the order of HATS.
HATS, HAT = ("cap", "knit", "wrap", "brim"), 12
WORN = {"rigger": ("cap", "knit"), "drifter": ("wrap", "brim"), "broker": ("wrap",), "hand": ("cap", "knit", "wrap", "brim"),
        "fitter": ("cap", "knit"), "tunic": ("knit", "wrap", "brim"), "tabard": ("brim",)}
LID = 640
PIXELS = {"street": 150, "mid": 100, "far": 42}


def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path), use_anim=False, ignore_leaf_bones=False)
    ob = next(o for o in bpy.data.objects if o.type == "MESH")
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    if len(arm.data.bones) != BONES:
        raise SystemExit(f"{path.name}: {len(arm.data.bones)} bones")
    return ob, arm


class Source:
    """Points, weights, paint and the first UV of the figure, in the space of its own mesh."""
    def __init__(self, ob):
        m = ob.data
        self.p = [v.co.copy() for v in m.vertices]
        names = [g.name for g in ob.vertex_groups]
        self.w = [{names[g.group]: g.weight for g in v.groups if g.weight > 0.} for v in m.vertices]
        paint, uv = m.color_attributes[0], m.uv_layers[0]
        flat = np.zeros(len(paint.data)*4, dtype=np.float32)
        paint.data.foreach_get("color", flat)
        self.paint = flat.reshape(-1, 4)
        if paint.domain != "CORNER":
            self.paint = self.paint[[l.vertex_index for l in m.loops]]
        flat = np.zeros(len(uv.data)*2, dtype=np.float32)
        uv.data.foreach_get("uv", flat)
        self.uv = np.rint(flat.reshape(-1, 2)).astype(int)
        self.f = [(tuple(q.vertices), q.loop_start) for q in m.polygons]

    def part(self, wanted):
        """Faces for which wanted(first UV, mean alpha) holds."""
        return [f for f in self.f if wanted(tuple(self.uv[f[1]]), float(self.paint[f[1]:f[1]+len(f[0])].mean(axis=0)[3]))]


def islands(faces):
    """Pieces that hang together."""
    parent = {}

    def root(i):
        while parent.setdefault(i, i) != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for f, _ in faces:
        for i in f[1:]:
            parent[root(i)] = root(f[0])
    out = {}
    for f in faces:
        out.setdefault(root(f[0][0]), []).append(f)
    return list(out.values())


def size(src, piece):
    p = np.array([src.p[i] for f, _ in piece for i in f])
    return float(np.linalg.norm(p.max(axis=0)-p.min(axis=0)))


def mesh(name, points, faces):
    used = sorted({i for f in faces for i in f})
    at = {i: k for k, i in enumerate(used)}
    data = bpy.data.meshes.new(name)
    data.from_pydata([points[i] for i in used], [], [tuple(at[i] for i in f) for f in faces])
    data.update()
    ob = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(ob)
    return ob


def alone(ob):
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)


def count(ob):
    ob.data.calc_loop_triangles()
    return len(ob.data.loop_triangles)


def reduce(ob, goal, planar=False):
    alone(ob)
    now = count(ob)
    if now > goal:
        mod = ob.modifiers.new("Less", "DECIMATE")
        mod.ratio, mod.use_collapse_triangulate = goal/now, True
        bpy.ops.object.modifier_apply(modifier=mod.name)


def skin_over(src, faces, unit, grain=1.15):
    """One closed skin around all layers: where something covered them they have holes, and at a thousand triangles each layer tears.
    The space the figure takes up is filled from outside inwards, and its surface laid back onto the clothes."""
    p = np.array([q[:] for q in src.p])
    step, spots = grain*unit, []
    for f, _ in faces:
        for k in range(1, len(f)-1):
            a, b, c = p[f[0]], p[f[k]], p[f[k+1]]
            n = max(1, int(np.ceil(max(np.linalg.norm(b-a), np.linalg.norm(c-a), np.linalg.norm(c-b))/(.5*step))))
            u, v = np.meshgrid(np.arange(n+1)/n, np.arange(n+1)/n)
            keep = u+v <= 1.0001
            spots.append(a+np.outer(u[keep], b-a)+np.outer(v[keep], c-a))
    spots = np.concatenate(spots)
    low = spots.min(axis=0)-4.*step
    cells = np.floor((spots-low)/step).astype(int)
    full = np.zeros(cells.max(axis=0)+5, dtype=bool)
    full[tuple(cells.T)] = True

    def grow(a):
        b = a.copy()
        for axis in range(3):
            b |= np.roll(a, 1, axis) | np.roll(a, -1, axis)
        return b
    wall = grow(full)
    air = np.zeros_like(full)
    air[0, :, :] = air[-1, :, :] = air[:, 0, :] = air[:, -1, :] = air[:, :, 0] = air[:, :, -1] = True
    while True:
        more = grow(air) & ~wall
        if (more | air).sum() == air.sum():
            break
        air |= more
    body = ~grow(air)          # (what the wall was thickened by comes off again)
    body |= full & ~air
    points, quads = {}, []
    for axis in range(3):
        for way in (1, -1):
            edge = body & ~np.roll(body, -way, axis)
            for cell in np.argwhere(edge):
                corner = cell.copy()
                corner[axis] += way > 0
                b, c = (axis+1) % 3, (axis+2) % 3
                ring = []
                for x, y in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    q = corner.copy()
                    q[b] += x
                    q[c] += y
                    ring.append(points.setdefault(tuple(q), len(points)))
                quads.append(tuple(ring if way > 0 else ring[::-1]))
    ob = mesh("body", [V(low+np.array(q)*step) for q in points], quads)
    alone(ob)
    mod = ob.modifiers.new("Skin", "REMESH")
    mod.mode, mod.voxel_size = "VOXEL", .9*step
    mod = ob.modifiers.new("Even", "SMOOTH")
    mod.factor, mod.iterations = .5, 5
    cloth = mesh("cloth", src.p, [f for f, _ in faces])
    mod = ob.modifiers.new("Lie", "SHRINKWRAP")
    mod.target, mod.wrap_method = cloth, "NEAREST_SURFACEPOINT"
    mod = ob.modifiers.new("Rest", "SMOOTH")
    mod.factor, mod.iterations = .35, 1
    for name in ("Skin", "Even", "Lie", "Rest"):
        bpy.ops.object.modifier_apply(modifier=name)
    bpy.data.objects.remove(cloth, do_unlink=True)
    return ob


def plain(role):
    """The outfit, whichever of the two heads is on it."""
    return role.removesuffix("_head02")


def hat(src, arm, world, role, unit, style):
    """This hat for this body, set on the head bone as the game does, as more faces of the figure."""
    was = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(ART/"headwear"/f"SM_Head_{style}_{plain(role).partition('_')[2]}.glb"))
    new = [o for o in bpy.data.objects if o not in was]
    bone = (arm.matrix_world@arm.data.bones["head"].matrix_local).translation
    lift, back = V((0., -.028, .076)), world.inverted()
    faces, at = [], len(src.paint)
    for o in (o for o in new if o.type == "MESH"):
        first = len(src.p)
        src.p += [back@(bone+lift+(o.matrix_world@v.co-lift)*1.03) for v in o.data.vertices]
        src.w += [{"head": 1.}]*len(o.data.vertices)
        for q in o.data.polygons:
            faces.append((tuple(first+i for i in q.vertices), at))
            at += len(q.vertices)
    # White: the dye comes with the person.
    n = at-len(src.paint)
    src.paint = np.concatenate([src.paint, np.tile(np.array([[1., 1., 1., 0.]], dtype=np.float32), (n, 1))])
    src.uv = np.concatenate([src.uv, np.zeros((n, 2), dtype=int)])
    for o in new:
        bpy.data.objects.remove(o, do_unlink=True)
    return faces


def dress(ob, src, faces, cut=None):
    """Weights, paint and UV from the nearest place of the figure. cut: this instead of the UV that is found."""
    tree = BVHTree.FromPolygons(src.p, [f for f, _ in faces])
    m = ob.data
    groups = {}
    for i, v in enumerate(m.vertices):
        at, _, k, _ = tree.find_nearest(v.co)
        corners = faces[k][0]
        share = poly_3d_calc([src.p[c] for c in corners], at)
        merged = {}
        for c, s in zip(corners, share):
            for bone, w in src.w[c].items():
                merged[bone] = merged.get(bone, 0.)+w*s
        best = sorted(merged.items(), key=lambda x: -x[1])[:4]
        total = sum(w for _, w in best)
        for bone, w in best:
            if w/total > .004:
                groups.setdefault(bone, ob.vertex_groups.get(bone) or ob.vertex_groups.new(name=bone)).add([i], w/total, "REPLACE")
    layer = m.color_attributes.new(name="Paint", type="BYTE_COLOR", domain="CORNER")
    uv = m.uv_layers.new(name="Cut")
    paint, pairs = np.zeros((len(m.loops), 4), dtype=np.float32), np.zeros((len(m.loops), 2), dtype=np.float32)
    for q in m.polygons:
        # One cloth to a triangle, or skin would run out into the collar: what its middle lies on decides.
        middle = q.center
        k = tree.find_nearest(middle)[2]
        kind, first = round(2.*float(src.paint[faces[k][1]:faces[k][1]+len(faces[k][0])].mean(axis=0)[3])), tuple(src.uv[faces[k][1]])
        mean = src.paint[faces[k][1]:faces[k][1]+len(faces[k][0])].mean(axis=0)
        for l in q.loop_indices:
            p = m.vertices[m.loops[l].vertex_index].co
            at, _, j, _ = tree.find_nearest(p.lerp(middle, .15))
            start, corners = faces[j][1], faces[j][0]
            colour = np.array(poly_3d_calc([src.p[c] for c in corners], at)) @ src.paint[start:start+len(corners)]
            paint[l] = colour if round(2.*float(colour[3])) == kind and tuple(src.uv[start]) == first else mean
            pairs[l] = cut if cut is not None else first
    layer.data.foreach_set("color", np.clip(paint, 0., 1.).ravel())
    uv.data.foreach_set("uv", pairs.ravel())
    m.polygons.foreach_set("use_smooth", np.ones(len(m.polygons), dtype=bool))


def build(role, folder, kind, picture):
    ob, arm = load(folder/f"SK_StreetWear_{role}.fbx")
    src, world, material = Source(ob), ob.matrix_world.copy(), ob.data.materials[0]
    tall = max((world@p).z for p in src.p)-min((world@p).z for p in src.p)
    high = np.array([p[:] for p in src.p])
    unit = float((high.max(axis=0)-high.min(axis=0)).max())/170.       # a centimetre in the mesh's own space
    body, head, short, hang = SHARE[kind]
    up = max(range(3), key=lambda k: high[:, k].max()-high[:, k].min())
    neck = high[:, up].min()+.865*(high[:, up].max()-high[:, up].min())

    hair = lambda uv, a: uv[0] > 0
    rest = src.part(lambda uv, a: uv[0] <= 0)
    face = [f for f in rest if np.mean([src.p[i][up] for i in f[0]]) > neck and src.paint[f[1]][3] > .2]
    known = {f[1] for f in face}
    eyes = [f for f in rest if f[1] not in known and np.mean([src.p[i][up] for i in f[0]]) > neck+4.*unit]
    cloth = [f for f in rest if f[1] not in known]
    parts = []
    crop = src.part(lambda uv, a: uv == (1, 1))
    # Buttons, buckles and stitches would each keep their last few triangles.
    small = {"mid": 3.5, "far": 9.}[kind]*unit
    pieces = [f for piece in islands(cloth) if size(src, piece) >= small for f in piece]

    if kind == "far":
        # The skull is open under the hair: the shortest cut closes it.
        lower = skin_over(src, pieces+face+crop, unit)
        reduce(lower, body+head)
        # No colour from the eyeballs, nor from skin that lies under a collar or a sleeve.
        ball = {f[1] for f in eyes}
        shown = [f for f in cloth if f[1] not in ball]
        tree = BVHTree.FromPolygons(src.p, [f for f, _ in shown if src.paint[_][3] < .2])

        def bare(f):
            a, b, c = (src.p[i] for i in f[0][:3])
            n = (b-a).cross(c-a)
            return n.length < 1.e-12 or tree.ray_cast((a+b+c)/3.+n.normalized()*.03*unit, n.normalized(), 4.*unit)[0] is None
        dress(lower, src, [f for f in shown if src.paint[f[1]][3] < .2 or bare(f)]+[f for f in face if bare(f)])
        parts.append(lower)
    else:
        lower = mesh("body", src.p, [f for f, _ in pieces])
        reduce(lower, body)
        dress(lower, src, pieces)
        upper = mesh("head", src.p, [f for f, _ in face])
        reduce(upper, head)
        dress(upper, src, face)
        parts += [lower, upper]
        for style in WORN.get(role.partition("_")[0], ()):
            # A hat is many thin layers. It becomes one skin with the closest hair and the head, and what is head comes off again.
            on, mark = hat(src, arm, world, role, unit, style), HAT+HATS.index(style)
            every = on+crop+face
            lid = skin_over(src, every, unit, .75)
            tree = BVHTree.FromPolygons(src.p, [f for f, _ in every])
            ours = [tuple(q.vertices) for q in lid.data.polygons if tree.find_nearest(q.center)[2] < len(on)+len(crop)]
            top, lid = lid, mesh("hat", [v.co.copy() for v in lid.data.vertices], ours)
            bpy.data.objects.remove(top, do_unlink=True)
            reduce(lid, LID)
            # (Hair right under the cloth would show through it in dark patches.)
            cloth = BVHTree.FromPolygons(src.p, [f for f, _ in on])
            below = [f for f in crop if (cloth.find_nearest(sum((src.p[i] for i in f[0]), V())/len(f[0]))[3] or 0.) > 2.2*unit]
            dress(lid, src, on+below, (mark, mark))
            parts.append(lid)
    pairs = sorted({tuple(src.uv[f[1]]) for f in src.part(hair)})
    if kind == "far":
        wanted = [((LAYERS, LOOSE), (0, 0), short, True), ((BOB, BOB), (BOB, BOB), hang*.42, False), ((LONG, LOOSE), (LONG, LOOSE), hang*.58, False)]
    else:
        wanted = [(p, p, None, None) for p in pairs]
    if kind == "mid":
        wanted = [w for w in wanted if w[0][0] not in BEARDS]+[(p, p, BEARD, None) for p in pairs if p[0] in BEARDS]
    hairs = {}
    for pair, mark, goal, cap in wanted:
        for piece in islands(src.part(lambda uv, a, pair=pair: uv == pair)):
            # A cap lies on the head and reaches over its top; the rest hangs.
            top = max(src.p[i][up] for f, _ in piece for i in f) > high[:, up].max()-2.6*unit
            if cap is None or cap == top:
                hairs.setdefault((mark, top, goal), []).extend(piece)
    if kind == "mid":
        count_of = {k: sum(len(f)-2 for f, _ in v) for k, v in hairs.items()}
        total = {t: sum(n for (m, top, g), n in count_of.items() if top == t and not g) or 1 for t in (True, False)}
    for (mark, top, goal), faces in hairs.items():
        lock = mesh("hair", src.p, [f for f, _ in faces])
        reduce(lock, goal if goal else (short if top else hang)*count_of[(mark, top, goal)]/total[top])
        dress(lock, src, faces, mark)
        parts.append(lock)

    before = count(ob)
    made = [count(x) for x in parts]
    bpy.data.objects.remove(ob, do_unlink=True)
    alone(parts[0])
    for x in parts:
        x.select_set(True)
    bpy.ops.object.join()
    ob = parts[0]
    ob.data.materials.clear()
    ob.data.materials.append(material)
    ob.matrix_world = world
    ob.parent = arm
    ob.matrix_parent_inverse = arm.matrix_world.inverted()
    ob.modifiers.new("Skin", "ARMATURE").object = arm
    stem = {"mid": "SK_FarMid_", "far": "SK_FarFar_"}[kind]+role
    ob.name = stem
    out = ART/"far_crowd"/kind
    out.mkdir(parents=True, exist_ok=True)
    arm.name = "root"
    alone(ob)
    arm.select_set(True)
    bpy.ops.export_scene.fbx(filepath=str(out/(stem+".fbx")), use_selection=True, object_types={"ARMATURE", "MESH"},
                             global_scale=1., apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
                             axis_forward="-Y", axis_up="Z", primary_bone_axis="Y", secondary_bone_axis="X",
                             use_armature_deform_only=False, armature_nodetype="NULL", add_leaf_bones=False,
                             bake_anim=False, mesh_smooth_type="FACE", colors_type="SRGB")
    spec = dict(role=role, triangles=count(ob), of=before, parts=made, bones=len(arm.data.bones), height_cm=round(tall*(100. if tall < 5. else 1.), 1), sections=1,
                hats=list(WORN.get(role.partition("_")[0], ())) if kind == "mid" else [], haircuts="all" if kind == "mid" else "one short cap on everybody, bob (4), long (5, 8)")
    (out/f"{role}.json").write_text(json.dumps(spec, indent=2)+"\n")
    print(f"[FarCrowd] {kind} {spec}", flush=True)
    return out/(stem+".fbx")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--roles", required=True)
    parser.add_argument("--source", default=str(ART/"street_wear"))
    parser.add_argument("--kinds", default="mid,far")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    for role in args.roles.split(","):
        for kind in args.kinds.split(","):
            build(role, Path(args.source), kind, False)
