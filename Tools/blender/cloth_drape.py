"""Real folds for the fitted shirts and trousers.

The MetaHuman garments keep their folds in normal maps that our fitting cannot use, so they came out as smooth as a
diving suit. Here the welded garment is cut a little larger, hung on the figure while the arms come down and the elbows
bend, and simulated until it rests. The result is carried back to the bind pose with the garment's own weights: it has
the folds of a standing person, which is how nearly everybody is seen.

One simulation per figure and garment, kept in SourceAssets/generated/drape. Blender only.
"""
from __future__ import annotations

import hashlib
import os
from math import pi
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector as V
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform
from mathutils.kdtree import KDTree

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / "SourceAssets/generated/drape"
VERSION = 13
FRAMES, MOVE, STEPS = 62, 30, 5
CLOTH, FLESH = 10500, 5000        # vertices to simulate with; the folds are carried to the full mesh afterwards

# ease: how much larger than the figure the cloth is cut. mass: kilograms. gather: how far (cm) hem, cuffs and ankles are pushed up, as when a shirt is tucked in and sleeves are pulled back.
CUT = {"chest": dict(ease=.055, stiff=.06, mass=.35, gather=2.6), "legs": dict(ease=.035, stiff=.15, mass=.7, gather=2.8)}


def keep(path, **data):
    """Several outfits are made at once and share these files: one must never read what another has half written."""
    part = path.with_name(f"{path.stem}.{os.getpid()}.npz")
    np.savez_compressed(part, **data)
    part.replace(path)


def ramp(x, a, b):
    t = np.clip((x-a)/(b-a), 0., 1.)
    return t*t*(3.-2.*t)


class Pose:
    """Forward kinematics of the few joints that move between the bind pose and standing at ease."""

    def __init__(self, joints, k):
        self.m = {}
        j = joints
        for sign, side in ((1., "l"), (-1., "r")):
            a, e, h = (j[n+"_"+side] for n in ("upperarm", "lowerarm", "hand"))
            upper = self.turn(e-a, V((.20*sign, .06, -1.)), k)
            fore = self.turn(h-e, V((.03*sign, -.30, -1.)), k)
            top = Matrix.Translation(a) @ upper @ Matrix.Translation(-a)
            low = Matrix.Translation(top @ e) @ fore @ Matrix.Translation(-e)
            knee, hip, foot = j["calf_"+side], j["thigh_"+side], j["foot_"+side]
            # (Nobody stands with locked knees.)
            thigh = self.turn(knee-hip, (knee-hip)+V((0., -.06, 0.))*(knee-hip).length, k)
            shin = self.turn(foot-knee, (foot-knee)+V((0., .05, 0.))*(foot-knee).length, k)
            leg = Matrix.Translation(hip) @ thigh @ Matrix.Translation(-hip)
            calf = Matrix.Translation(leg @ knee) @ shin @ Matrix.Translation(-knee)
            for name, matrix in (("upperarm", top), ("lowerarm", low), ("hand", low), ("thigh", leg), ("calf", calf), ("foot", calf)):
                self.m[name+"_"+side] = matrix

    @staticmethod
    def turn(old, new, k):
        q = old.normalized().rotation_difference(new.normalized())
        return q.slerp(q.__class__((1., 0., 0., 0.)), 1.-k).to_matrix().to_4x4()

    def of(self, bone):
        side = bone[-2:]
        if side in ("_l", "_r"):
            for key in ("upperarm", "lowerarm", "thigh", "calf", "foot"):
                if bone.startswith(key):
                    return self.m[key+side]
            if bone.startswith(("hand", "thumb", "index", "middle", "ring", "pinky", "wrist")):
                return self.m["hand"+side]
            if bone.startswith("ball"):
                return self.m["foot"+side]
        return None

    def blend(self, weights):
        """One 3x4 matrix per vertex."""
        eye = np.eye(4)
        cache, out = {}, np.zeros((len(weights), 4, 4))
        for i, w in enumerate(weights):
            total = 0.
            for bone, f in w.items():
                if bone not in cache:
                    m = self.of(bone)
                    cache[bone] = eye if m is None else np.array(m)
                out[i] += f*cache[bone]
                total += f
            out[i] = out[i]/total if total > 1.e-6 else eye
        return out


def move(p, m):
    return np.einsum("nij,nj->ni", m[:, :3, :3], p)+m[:, :3, 3]


def mesh_object(name, points, faces, shapes):
    data = bpy.data.meshes.new(name)
    data.from_pydata((points*.01).tolist(), [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.shape_key_add(name="Basis")
    keys = []
    for n, shape in enumerate(shapes[1:], 1):
        key = obj.shape_key_add(name=f"k{n}")
        key.data.foreach_set("co", (shape*.01).astype(np.float32).ravel())
        for step in range(len(shapes)):
            key.value = float(step == n)
            key.keyframe_insert("value", frame=1+round(MOVE*step/(len(shapes)-1)))
        keys.append(key)
    for layer in obj.data.shape_keys.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for point in curve.keyframe_points:
                        point.interpolation = "LINEAR"
    return obj


def rings(count, faces):
    """Neighbours of every vertex as two index lists, and how many each one has."""
    pairs = {(a, b) for f in faces for a, b in zip(f, tuple(f[1:])+tuple(f[:1]))}
    pairs = np.array(sorted(pairs | {(b, a) for a, b in pairs}))
    return pairs[:, 0], pairs[:, 1], np.maximum(np.bincount(pairs[:, 0], minlength=count), 1)[:, None]


def relax(field, near, times, where=None):
    src, dst, count = near
    for _ in range(times):
        total = np.zeros_like(field)
        np.add.at(total, src, field[dst])
        next_ = .5*field+.5*total/count
        field = next_ if where is None else np.where(where[:, None], next_, field)
    return field


def facing(p, tri):
    n = np.cross(p[tri[:, 1]]-p[tri[:, 0]], p[tri[:, 2]]-p[tri[:, 0]])
    return n/np.maximum(np.linalg.norm(n, axis=1), 1.e-9)[:, None]


def coarse(points, faces, weights, count):
    """The same surface with about so many vertices, and each one's weights."""
    data = bpy.data.meshes.new("Coarse")
    data.from_pydata(points.tolist(), [], faces)
    data.update()
    obj = bpy.data.objects.new("Coarse", data)
    bpy.context.scene.collection.objects.link(obj)
    mod = obj.modifiers.new("Fewer", "DECIMATE")
    mod.ratio = min(1., count/len(points))
    mod.use_collapse_triangulate = True
    less = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    p = np.array([tuple(v.co) for v in less.vertices])
    f = [tuple(q.vertices) for q in less.polygons]
    bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.meshes.remove(data)
    tree = KDTree(len(points))
    for i, v in enumerate(points):
        tree.insert(v, i)
    tree.balance()
    return p, f, [weights[tree.find(v)[1]] for v in p]


def has_torso(body):
    """Named people come without what their clothes hide."""
    low, high = body.joints["pelvis"].z, body.joints["neck_01"].z
    arm = abs(body.joints["upperarm_l"].x)
    return sum(.1 < (p.z-low)/(high-low) < .7 and abs(p.x) < arm for p in body.points) > 500


class Stand:
    """The fitted garment, drawn in a little, in the place of a body that has no torso."""

    def __init__(self, body, points, faces, weights, s):
        data = bpy.data.meshes.new("Stand")
        data.from_pydata(points.tolist(), [], faces)
        data.update()
        self.normals = [v.normal.copy() for v in data.vertices]
        bpy.data.meshes.remove(data)
        self.points = [V(p)-n*.3*s for p, n in zip(points, self.normals)]
        self.faces, self.skin, self.joints = faces, weights, body.joints


class Bridge:
    """The torso as a shirt meets it. Cloth is stretched over the high places: across, it spans the hollow between the
    breasts, the spine and the flanks; down, it falls from chest and shoulder blades to the belt. Draped over the bare
    figure it sank into every muscle and lay on it like paint."""
    ROWS, COLS, LOW, HIGH = 48, 120, .10, .74

    def __init__(self, body, s, share=.88, cloth=None):
        self.org, self.s = np.array(body.joints["pelvis"]), s
        self.span = body.joints["neck_01"].z-body.joints["pelvis"].z
        self.arm = abs(body.joints["upperarm_l"].x)
        flesh = np.array([tuple(p) for p in (body.points if has_torso(body) else cloth)])
        v, a, r = self.polar(flesh)
        use = (v > self.LOW-.05) & (v < self.HIGH+.05) & (np.abs(flesh[:, 0]) < self.arm+.5*s)
        j = np.clip(np.rint((v-self.LOW)/(self.HIGH-self.LOW)*(self.ROWS-1)), 0, self.ROWS-1).astype(int)
        i = np.rint((a+pi)/(2.*pi)*self.COLS).astype(int) % self.COLS
        table = np.zeros((self.ROWS, self.COLS))
        np.maximum.at(table, (j[use], i[use]), r[use])
        at = np.arange(self.COLS)
        for row in table:
            good = row > 0.
            if good.sum() > 8:
                row[:] = np.interp(at, at[good], row[good], period=self.COLS)
        good = table.max(1) > 0.
        for col in table.T:
            col[:] = np.interp(np.arange(self.ROWS), np.nonzero(good)[0], col[good])
        self.bare = self.even(table)
        filled = self.bare.copy()
        # Under the arm it falls from the armpit, not from the shoulder.
        angles = np.arange(self.COLS)*2.*pi/self.COLS-pi
        tops = [round(((.60 if abs(np.sin(a)) > .75 else self.HIGH)-self.LOW)/(self.HIGH-self.LOW)*(self.ROWS-1))+1 for a in angles]
        for _ in range(2):
            for row in filled:
                row[:] = np.maximum(row, self.across(row))
            for col, top in zip(filled.T, tops):
                col[:top] = np.maximum(col[:top], self.down(col[:top]))
        # (Half at the sides: arms hang there, and the edge of an armhole stood off like a wing.)
        self.more = share*self.even(np.maximum(filled-self.bare, 0.))*(1.-.7*ramp(np.abs(np.sin(angles)), .60, .95))

    def polar(self, p):
        q = p-self.org
        return q[:, 2]/self.span, np.arctan2(q[:, 0], -q[:, 1]), np.hypot(q[:, 0], q[:, 1])

    @staticmethod
    def even(t):
        for _ in range(2):
            t = (np.roll(t, 1, 1)+2.*t+np.roll(t, -1, 1))/4.
            t = (np.vstack((t[:1], t[:-1]))+2.*t+np.vstack((t[1:], t[-1:])))/4.
        return t

    def across(self, row):
        """A band around this height: the convex hull of the section."""
        a = np.arange(self.COLS)*2.*pi/self.COLS-pi
        x, y = row*np.sin(a), -row*np.cos(a)
        way = np.stack((np.sin(a), -np.cos(a)))
        reach = (np.stack((x, y), 1) @ way).max(0)          # how far the section reaches in every direction
        turn = np.cos(a[:, None]-a[None])
        with np.errstate(divide="ignore"):
            return np.where(turn > .05, reach[None]/np.maximum(turn, .05), np.inf).min(1)

    @staticmethod
    def down(col):
        """The straight fall from one high place to the next."""
        keep = []
        for j, r in enumerate(col):
            while len(keep) > 1 and (keep[-1][1]-keep[-2][1])*(j-keep[-1][0]) <= (r-keep[-1][1])*(keep[-1][0]-keep[-2][0]):
                keep.pop()
            keep.append((j, r))
        return np.interp(np.arange(len(col)), *zip(*keep))

    def over(self, p):
        """These points, carried out to where the cloth spans."""
        v, a, r = self.polar(p)
        y = np.clip((v-self.LOW)/(self.HIGH-self.LOW)*(self.ROWS-1), 0., self.ROWS-1.001)
        x = (a+pi)/(2.*pi)*self.COLS % self.COLS
        j, i = y.astype(int), x.astype(int)
        f, g = y-j, x-i
        t, k = self.more, (i+1) % self.COLS
        more = (t[j, i % self.COLS]*(1.-g)+t[j, k]*g)*(1.-f)+(t[j+1, i % self.COLS]*(1.-g)+t[j+1, k]*g)*f
        more = more*ramp(v, .13, .24)*(1.-ramp(v, .62, .76))*(1.-ramp(np.abs(p[:, 0]), self.arm-2.*self.s, self.arm+2.5*self.s))
        out = np.array(p, float)
        out[:, :2] += (p[:, :2]-self.org[:2])/np.maximum(r, 1.e-6)[:, None]*more[:, None]
        return out


def simulate(area, points, faces, weights, body, pin, room_, push, cut):
    flesh = np.array([tuple(p) for p in body.points])
    normal = np.array([tuple(n) for n in body.normals])
    # Only the part near the garment. It is a little slimmer than the figure, or the cloth would start inside it.
    lo, hi = points.min(0)-6., points.max(0)+6.
    inside = np.all((flesh > lo) & (flesh < hi), axis=1)
    use = [f for f in body.faces if all(inside[i] for i in f)]
    ids = sorted({i for f in use for i in f})
    at = {j: i for i, j in enumerate(ids)}
    flesh = flesh[ids]-normal[ids]*.45
    flesh, use, skin = coarse(flesh, [tuple(at[i] for i in f) for f in use], [body.skin[i] for i in ids], FLESH)
    # Shirting lies over the muscles of a chest, it does not follow them.
    flesh = relax(flesh, rings(len(flesh), use), 14)
    if area == "chest" and cut.get("bridge") and not isinstance(body, Stand):
        flesh = Bridge(body, cut["bridge"]).over(flesh)
    poses = [Pose(body.joints, k/STEPS) for k in range(STEPS+1)]
    trunk = mesh_object("DrapeBody", flesh, use, [move(flesh, p.blend(skin)) for p in poses])
    mats = [p.blend(weights) for p in poses]
    cloth = mesh_object("DrapeCloth", points, faces, [move(points+push*(k/STEPS), m) for k, m in enumerate(mats)])
    out = solve(cloth, trunk, pin, room_, cut)
    # Back to the bind pose.
    m = mats[-1]
    return np.einsum("nij,nj->ni", np.linalg.inv(m[:, :3, :3]), out-m[:, :3, 3])


def solve(cloth, trunk, pin, room_, cut):
    sc = bpy.context.scene
    unit, sc.unit_settings.scale_length = sc.unit_settings.scale_length, 1.
    span = sc.frame_start, sc.frame_end, sc.render.fps
    sc.frame_start, sc.frame_end, sc.render.fps = 1, FRAMES, 24
    trunk.modifiers.new("Collision", "COLLISION")
    trunk.collision.thickness_outer = .003
    trunk.collision.thickness_inner = .02
    trunk.collision.cloth_friction = 12. if "taut" not in cut else 3.
    group = cloth.vertex_groups.new(name="pin")
    room = cloth.vertex_groups.new(name="room")
    for i, w in enumerate(pin):
        if w > .001:
            group.add([i], float(w), "REPLACE")
        room.add([i], float(1.-room_[i]), "REPLACE")
    mod = cloth.modifiers.new("Cloth", "CLOTH")
    s = mod.settings
    s.quality = cut.get("steps", 6)
    s.mass = cut["mass"]/len(cloth.data.vertices)       # (Blender wants it per vertex)
    s.air_damping = .4
    s.bending_model = "ANGULAR"
    s.tension_stiffness, s.compression_stiffness = cut.get("taut", 14.), 14.
    s.shear_stiffness = 5.
    s.bending_stiffness = cut["stiff"]
    s.tension_damping = s.compression_damping = 6.
    s.shear_damping = 4.
    s.bending_damping = .6
    s.vertex_group_mass = "pin"
    s.pin_stiffness = 1.
    s.vertex_group_shrink = "room"
    # (Negative shrinking is growth. The first value holds where the group weighs nothing, and the second may not be the smaller.)
    s.shrink_min = -cut["ease"]
    s.shrink_max = 0.
    c = mod.collision_settings
    c.collision_quality = 2 if "taut" not in cut else 3
    c.distance_min = .003
    # (Around the neck the rows of a coat lie closer together than this distance: they pushed the whole coat down.)
    c.use_self_collision = "taut" not in cut
    c.self_distance_min = .0035
    c.self_friction = 6.
    mod.point_cache.frame_start, mod.point_cache.frame_end = 1, FRAMES
    for frame in range(1, FRAMES+1):
        sc.frame_set(frame)
    eval_ = cloth.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    out = np.empty(len(cloth.data.vertices)*3, np.float32)
    eval_.vertices.foreach_get("co", out)
    out = out.reshape(-1, 3).astype(float)*100.
    for obj in (cloth, trunk):
        data = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.meshes.remove(data)
    sc.unit_settings.scale_length = unit
    sc.frame_start, sc.frame_end, sc.render.fps = span
    sc.frame_set(1)
    return out


def pins(area, points, joints, s, span, gather):
    """How firmly the cloth is held (collar, belt, cuffs; waistband, boot tops), how much of the ease it gets, and the gathering."""
    x, y, z = points.T
    org, neck = joints["pelvis"], joints["neck_01"]
    v = (z-org.z)/span
    if area == "legs":
        low = 1.-ramp(z, 24.*s, 32.*s)
        push = np.zeros_like(points)
        push[:, 2] = gather*s*(1.-ramp(z, 24.*s, 44.*s))
        return np.maximum(ramp(v, -.10, .02), low), ramp(v, .0, -.16), push
    hold = 1.-ramp(v, .15, .24)
    near = np.sqrt((x-neck.x)**2+(y-neck.y+.5*s)**2)
    hold = np.maximum(hold, (1.-ramp(near, 9.5*s, 14.*s))*ramp(z, neck.z-13.*s, neck.z-6.*s))
    push = np.zeros_like(points)
    trunk = 1.-ramp(np.abs(x), 17.*s, 24.*s)
    push[:, 2] = gather*s*(1.-ramp(v, .15, .38))*trunk
    # The seat of the shoulders carries the weight. Cut loose there, it slid down the arms into puffed sleeves.
    seat = ramp(v, .72, .86)*(1.-ramp(np.abs(x), abs(joints["upperarm_l"].x)+3.5*s, abs(joints["upperarm_l"].x)+10.*s))
    room = 1.-np.maximum(hold, seat)
    hold = np.maximum(hold, .55*seat)
    for side in "lr":
        elbow, wrist = joints["lowerarm_"+side], joints["hand_"+side]
        axis = wrist-elbow
        t = ((points-np.array(elbow)) @ np.array(axis))/axis.length_squared
        on = (x*elbow.x > 0.) & (np.abs(x) > abs(elbow.x)-6.*s)
        hold = np.where(on, np.maximum(hold, ramp(t, .74, .86)), hold)
        push -= np.array(axis.normalized())*(gather*s*np.where(on, ramp(t, .35, .85), 0.))[:, None]
    return hold, np.minimum(room, 1.-hold*(hold > .6)), push


def drape(name, area, fitted, faces, weights, body, s):
    """fitted (list of Vector) with folds. name identifies the figure and garment for the file it is kept in."""
    p = np.array([tuple(v) for v in fitted])
    cut = CUT[area]
    if area == "chest" and "flat" not in os.environ.get("WEAR", ""):
        # (fitted has been over the bridge already: build_orbital_workwear.py)
        # A shirt this wide needs less pushing up, or it rolls over the belt and swallows the braces.
        cut = dict(cut, bridge=s, gather=1.1, ease=.045)
        if not has_torso(body):
            cut["stand"] = 1
    key = hashlib.sha1(p.astype(np.float32).tobytes()+repr((VERSION, FRAMES, MOVE, STEPS, CLOTH, FLESH, sorted(cut.items()))).encode()).hexdigest()[:12]
    path = CACHE/f"{name}_{key}.npz"
    if path.exists():
        q = np.load(path)["p"]
        return [V(v) for v in q]
    # Garment seams have double vertices: they would fall apart.
    at, first = {}, []
    for v in p:
        first.append(at.setdefault(tuple(np.round(v, 2)), len(at)))
    first = np.array(first)
    solid = np.zeros((len(at), 3))
    solid[first] = p
    skin = [None]*len(at)
    for i, k in enumerate(first):
        skin[k] = weights[i]
    tris = {}
    for f in faces:
        g = tuple(int(first[i]) for i in f)
        if len(set(g)) == len(g):
            tris.setdefault(tuple(sorted(g)), g)
    span = body.joints["neck_01"].z-body.joints["pelvis"].z
    tris = list(tris.values())
    if "stand" in cut:
        body = Stand(body, solid, tris, skin, s)
    near = rings(len(solid), tris)
    # Pocket flaps and tabs lie on the cloth: they ride on what is under them, and are not simulated.
    flesh = BVHTree.FromPolygons(body.points, body.faces)
    whole = BVHTree.FromPolygons(solid.tolist(), tris)
    rides = np.zeros(len(solid), bool)
    for i, v in enumerate(solid):
        v = V(v)
        _, n, _, far = flesh.find_nearest(v)
        if n is None or far < .2*s:
            continue
        at_, m, _, gap = whole.ray_cast(v-n*.06*s, -n, min(far, 2.6*s))
        rides[i] = at_ is not None and m.dot(n) > .25
    # (One ring more, so that nothing is left hanging on the edge of a flap.)
    rides[near[0][rides[near[1]]]] = True
    # The same goes for loops and tabs that nothing holds: they would fall to the ground.
    part = np.arange(len(solid))
    while True:
        least = part.copy()
        np.minimum.at(least, near[0], part[near[1]])
        if (least == part).all():
            break
        part = least
    held = pins(area, solid, body.joints, s, span, cut["gather"])[0] > .6
    for k in np.unique(part):
        if not held[part == k].any():
            rides[part == k] = True
    base = [f for f in tris if not any(rides[i] for i in f)]
    own = sorted({i for f in base for i in f})
    to = {j: i for i, j in enumerate(own)}
    few, sides, few_skin = coarse(solid[own], [tuple(to[i] for i in f) for f in base], [skin[i] for i in own], CLOTH)
    hung = simulate(area, few, sides, few_skin, body, *pins(area, few, body.joints, s, span, cut["gather"]), cut)
    # Each vertex of the full mesh rides on the triangle it lay on.
    tree, delta = BVHTree.FromPolygons(few.tolist(), sides), hung-few
    shift = np.zeros_like(solid)
    for i, v in enumerate(solid):
        at_, _, k, _ = tree.find_nearest(v)
        a, b, c = sides[k]
        w = barycentric_transform(at_, V(few[a]), V(few[b]), V(few[c]), V((1., 0., 0.)), V((0., 1., 0.)), V((0., 0., 1.)))
        shift[i] = w.x*delta[a]+w.y*delta[b]+w.z*delta[c]
    # Here and there a pocket slides off the thigh. Those points follow what holds around them, like the loose pieces.
    slid = np.linalg.norm(shift, axis=1) > 6.*s
    for _ in range(4):
        slid[near[0][slid[near[1]]]] = True
    if slid.any():
        print(f"[Drape] {name}: {slid.sum()} of {len(slid)} points around a piece that slid", flush=True)
    if slid.mean() < .3:
        shift = relax(shift, near, 400, slid)
    # (A flap keeps close to what lies under it: eased for long it stayed behind and stood out from its pocket.)
    shift = relax(relax(shift, near, 2), near, 12, rides)
    # Where a crease lies right over on itself it would shade like a tear, and open when the body bends. Ease it out.
    tri = np.array([f[:3] for f in tris])
    was = facing(solid, tri)
    whole = (was**2).sum(1) > .5    # (slivers without an area face nowhere)
    for turn in range(60):
        over = whole & ((facing(solid+shift, tri)*was).sum(1) < .12)
        if not over.any():
            break
        spot = np.zeros(len(solid), bool)
        spot[tri[over].ravel()] = True
        # (What will not open with a little easing gets a wider patch each time.)
        for _ in range(2+turn//12):
            spot[near[0][spot[near[1]]]] = True
        shift = relax(shift, near, 2+turn//6, spot)
    q = solid+shift
    d = np.linalg.norm(q-solid, axis=1)
    if not np.isfinite(q).all() or np.percentile(d, 99.5) > 9.*s:
        bad = np.nonzero(d > 9.*s)[0]
        raise ValueError(f"{name}: the cloth fell off, median {np.median(d):.1f} cm, {len(bad)} points from {solid[bad].min(0).round(1)} to {solid[bad].max(0).round(1)}, {rides.sum()} ride")
    print(f"[Drape] {name}: moved {np.median(d):.2f} cm, 95% {np.percentile(d, 95):.2f}, most {d.max():.2f}, {rides.sum()} ride, {turn} turns to unfold", flush=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    keep(path, p=q[first].astype(np.float32))
    return [V(v) for v in q[first]]


def hang(name, at, axis, low, top, half, hole, belt, deep, s, fabric):
    """How a coat hangs: its displacement over height v and angle a, as a grid for Hull.at.

    at(v, a) is the coat as cut. half(v) is the angle at which the front opens (None: it is closed), hole(v) half the
    width of the armhole, belt the heights between which something is tied over it. deep: how far (cm) it may sink in. It lies on its own inner
    face: over the figure and its pockets, with an open edge at each armhole, coats caught and were thrown about.
    """
    rows, cols = 84, 132
    vs, angles = np.linspace(low, top, rows), np.arange(cols)*2.*pi/cols-pi
    p = np.array([[tuple(at(v, a)) for a in angles] for v in vs])
    cut = {"leather": dict(ease=.045, stiff=.45, mass=2.2), "canvas": dict(ease=.05, stiff=.16, mass=1.4),
           "vest": dict(ease=.022, stiff=.4, mass=1.2, gather=.5), "wrap": dict(ease=.11, stiff=.13, mass=1.4, body=.40)}[fabric]
    cut.update(taut=18., steps=7)
    key = hashlib.sha1(p.astype(np.float32).tobytes()+repr((VERSION, FRAMES, belt, deep, sorted(cut.items()))).encode()).hexdigest()[:12]
    path = CACHE/f"{name}_{key}.npz"
    if path.exists():
        return low, top, np.load(path)["d"]
    here = np.ones((rows, cols), bool)
    for j, v in enumerate(vs):
        side = np.abs(np.abs(angles)-pi/2.)
        here[j] = side > hole(v)
        if half is not None:
            here[j] &= np.abs(angles) > half(v)
    grid = np.full((rows, cols), -1)
    faces = []
    for j in range(rows-1):
        for i in range(cols):
            k = (i+1) % cols
            if here[j, i] and here[j, k] and here[j+1, i] and here[j+1, k]:
                faces.append(((j, i), (j, k), (j+1, k), (j+1, i)))
    used = sorted({q for f in faces for q in f})
    for n, q in enumerate(used):
        grid[q] = n
    points = np.array([p[q] for q in used])
    v = np.array([vs[q[0]] for q in used])
    pin = ramp(v, .76, .90)
    room = np.where(v > 0., cut.get("body", .62), 1.)*(1.-ramp(v, .45, .80))
    push = np.zeros_like(points)
    if belt:
        tied = ramp(v, belt[0]-.05, belt[0])*(1.-ramp(v, belt[1], belt[1]+.05))
        pin, room = np.maximum(pin, tied), room*(1.-tied)
        # Tied up a little higher than it would fall: that is what makes it blouse over a sash.
        push[:, 2] = cut.get("gather", 1.7)*s*tied
    way = np.array([[tuple(axis(v, a)) for a in angles] for v in vs])
    lower = (p-way*(deep+.3)*s).reshape(-1, 3)
    sides = [(j*cols+i, j*cols+(i+1) % cols, (j+1)*cols+(i+1) % cols, (j+1)*cols+i) for j in range(rows-1) for i in range(cols)]
    quads = [tuple(int(grid[q]) for q in f) for f in faces]
    for turn in range(3):
        trunk = mesh_object("DrapeBody", lower, sides, [lower, lower])
        cloth = mesh_object("DrapeCloth", points, quads, [points, points+push])
        d = solve(cloth, trunk, pin, np.clip(room, 0., 1.), cut)-points
        # A coat that has slipped lies in a heap on the hips. One in a dozen did.
        heap = max(np.percentile(-d[:, 2], 97.), .55*np.percentile(np.linalg.norm(d, axis=1), 97.))/s if np.isfinite(d).all() else 99.
        print(f"[Drape] {name}: try {turn+1}, slipped {heap:.1f} cm", flush=True)
        if heap < 3.2:
            break
        cut = dict(cut, ease=cut["ease"]*.5, stiff=cut["stiff"]*2., taut=cut["taut"]*1.6, steps=cut["steps"]+4)
        push = push*.5
    else:
        raise ValueError(f"{name}: the coat keeps slipping")
    d -= push*np.minimum(1., pin)[:, None]
    field, known = np.zeros((rows, cols, 3)), np.zeros((rows, cols), bool)
    for n, q in enumerate(used):
        field[q], known[q] = d[n], True
    # Armholes and the front opening take the movement of the cloth beside them: lapels and facings lie there.
    fixed = known.copy()
    for turn in range(80):
        around = [(np.roll(field, k, 1), np.roll(known, k, 1)) for k in (-1, 1)]
        around += [(np.vstack((field[1:], field[-1:])), np.vstack((known[1:], known[-1:]))), (np.vstack((field[:1], field[:-1])), np.vstack((known[:1], known[:-1])))]
        weight = sum(k.astype(float) for _, k in around)
        mean = sum(q*k[..., None] for q, k in around)/np.maximum(weight, 1.)[..., None]
        open_ = ~fixed & (weight > 0.)
        field[open_] = mean[open_]
        known |= open_
    # It may billow, but not sink into the belt and the shirt under it.
    depth = (field*way).sum(-1)
    field += way*np.maximum(-deep*s-depth, 0.)[..., None]
    size = np.linalg.norm(d, axis=1)
    print(f"[Drape] {name}: coat of {len(points)} points moved {np.median(size):.2f} cm, 95% {np.percentile(size, 95):.2f}, most {size.max():.2f}", flush=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    keep(path, d=field.astype(np.float32))
    return low, top, field
