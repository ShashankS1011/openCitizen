"""Puts a body from the Human Base Meshes bundle on Epic's mannequin skeleton.

The skeleton a character gets is the mannequin's with every rest ORIENTATION untouched and only
bone offsets changed: all of them scaled alike for the character's height, the shoulders and hips
optionally a little wider or narrower, the finger bones the lengths of the body's own fingers, and
the pelvis raised by what the boot soles add. The body is then posed onto those joints: its limbs
are swung (and stretched a few per cent along their length) from the pose it was scanned in into
the mannequin's A-pose with bent elbows and curled fingers, its trunk slid up or down between hip,
shoulder and head. Skin weights are the mannequin's own, read off its surface in that shared pose,
except the fingers (straight from the body's face sets) and the head (rigid).
"""

import math

import numpy as np

from people_base import SET, FINGER_SETS, TOE_SETS
from people_mesh import Mesh, Surface, arc, frame, rotation, smooth_values, smoothstep, unit

TORSO = ["pelvis", "spine_01", "spine_02", "spine_03", "spine_04", "spine_05", "neck_01", "neck_02", "head"]
FINGERS = ["thumb", "index", "middle", "ring", "pinky"]
# How far the true knuckle lies behind the web between the fingers, as a share of hand length.
KNUCKLE_BACK = {"index": 0.070, "middle": 0.085, "ring": 0.060, "pinky": 0.028}


def quads_to_tris(quads):
    return np.concatenate((quads[:, (0, 1, 2)], quads[:, (0, 2, 3)]))


class Topology:
    """What follows from the bundle's faces and face sets alone, worked out once: which set every
    vertex belongs to, the loops where sets meet (the joints), and smooth blends between parts."""

    def __init__(self, quads, sets):
        self.quads, self.sets = quads, sets
        self.count = int(quads.max()) + 1
        self.tris = quads_to_tris(quads)
        self.tri_sets = np.concatenate((sets, sets))
        e = np.concatenate([quads[:, (k, (k + 1) % 4)] for k in range(4)])
        self.edges = np.unique(np.sort(e, axis=1), axis=0)
        # a vertex's set: that of most of its faces (lowest set number on a tie)
        votes = {}
        for k in range(4):
            for v, s in zip(quads[:, k], sets):
                votes.setdefault(int(v), []).append(int(s))
        self.vset = np.zeros(self.count, np.int32)
        self.touch = [None] * self.count
        for v, seen in votes.items():
            values, counts = np.unique(seen, return_counts=True)
            self.vset[v] = values[np.argmax(counts)]
            self.touch[v] = set(int(x) for x in values)
        self._loops = {}
        self.groups()

    def loop(self, a, b):
        """Vertices shared by sets a and b."""
        key = (min(a, b), max(a, b))
        if key not in self._loops:
            va = np.unique(self.quads[self.sets == a])
            vb = np.unique(self.quads[self.sets == b])
            self._loops[key] = np.intersect1d(va, vb)
        return self._loops[key]

    def of(self, *names):
        """Vertices whose own set is one of those named (names from SET, or numbers)."""
        ids = [SET[n] if isinstance(n, str) else n for n in names]
        return np.isin(self.vset, ids)

    def groups(self):
        """Smooth blends (partitions of one): body regions, parts of a limb, parts of a hand."""
        vs = self.vset
        side_sets = {}
        for side in "lr":
            fingers = [s for name, sets in FINGER_SETS.items() if name.endswith("_" + side) for s in sets]
            side_sets[side] = {
                "arm": [SET["upperarm_" + side], SET["forearm_" + side], SET["hand_" + side]] + fingers,
                "leg": [SET["thigh_" + side], SET["shin_" + side], SET["foot_" + side], SET["toes_" + side]] + TOE_SETS[side],
                "hand": [SET["hand_" + side]] + fingers,
            }
        region_names = ["trunk", "arm_l", "arm_r", "leg_l", "leg_r"]
        onehot = np.zeros((self.count, 5))
        for i, (side, limb) in enumerate((("l", "arm"), ("r", "arm"), ("l", "leg"), ("r", "leg"))):
            onehot[np.isin(vs, side_sets[side][limb]), i + 1] = 1.0
        onehot[:, 0] = 1.0 - onehot[:, 1:].sum(axis=1)
        wide = smooth_values(onehot, self.edges, 16, 0.5)
        narrow = smooth_values(onehot, self.edges, 5, 0.5)
        # the leg blends over a narrower band than the shoulder does (the crotch is close by)
        region = wide.copy()
        region[:, 3:] = narrow[:, 3:]
        region[:, 0] = 0.0
        region[:, 0] = np.clip(1.0 - region.sum(axis=1), 0.0, 1.0)
        region /= region.sum(axis=1, keepdims=True)
        self.region = {name: region[:, i] for i, name in enumerate(region_names)}
        self.part = {}
        for side in "lr":
            names = ["upperarm", "forearm", "hand"]
            sets = [[SET["upperarm_" + side]], [SET["forearm_" + side]], side_sets[side]["hand"]]
            onehot = np.stack([np.isin(vs, s).astype(float) for s in sets], axis=1)
            onehot[onehot.sum(axis=1) == 0.0, 0] = 1.0
            blend = smooth_values(onehot, self.edges, 5, 0.5)
            for i, name in enumerate(names):
                self.part[f"{name}_{side}"] = blend[:, i]
            names = ["thigh", "shin", "foot"]
            sets = [[SET["thigh_" + side]], [SET["shin_" + side]], [SET["foot_" + side], SET["toes_" + side]] + TOE_SETS[side]]
            onehot = np.stack([np.isin(vs, s).astype(float) for s in sets], axis=1)
            onehot[onehot.sum(axis=1) == 0.0, 0] = 1.0
            blend = smooth_values(onehot, self.edges, 5, 0.5)
            for i, name in enumerate(names):
                self.part[f"{name}_{side}"] = blend[:, i]
            # the hand: palm, and three bones a finger
            columns = ["palm"]
            onehot = [np.isin(vs, [SET["hand_" + side]]).astype(float)]
            for finger in FINGERS:
                first, second, third, nail = FINGER_SETS[f"{finger}_{side}"]
                for k, own in enumerate(([first], [second], [third, nail])):
                    columns.append(f"{finger}_{k + 1:02d}_{side}")
                    onehot.append(np.isin(vs, own).astype(float))
            onehot = np.stack(onehot, axis=1)
            onehot[onehot.sum(axis=1) == 0.0, 0] = 1.0
            blend = smooth_values(onehot, self.edges, 2, 0.5)
            for i, name in enumerate(columns):
                self.part[name if name != "palm" else f"palm_{side}"] = blend[:, i]
        self.head_sets = self.of("jaw", "socket_l", "socket_r", "ear_l", "ear_r", "mouth_up", "mouth_low")


def source_joints(topo, v):
    """Where the body's joints are, from the loops where its face sets meet."""
    J = {}
    stature = v[:, 2].max() - v[:, 2].min()
    J["sole_z"] = v[:, 2].min()
    J["stature"] = stature
    for side, sign in (("l", 1.0), ("r", -1.0)):
        hole = v[topo.loop(SET["torso"], SET["upperarm_" + side])]
        centre = hole.mean(axis=0)
        J["upperarm_" + side] = np.array((centre[0] + sign * 0.006, centre[1], centre[2] + 0.30 * (hole[:, 2].max() - centre[2])))
        J["lowerarm_" + side] = v[topo.loop(SET["upperarm_" + side], SET["forearm_" + side])].mean(axis=0)
        wrist = v[topo.loop(SET["forearm_" + side], SET["hand_" + side])].mean(axis=0)
        J["hand_" + side] = wrist
        hand = SET["hand_" + side]
        tips = {}
        for finger in FINGERS:
            first, second, third, nail = FINGER_SETS[f"{finger}_{side}"]
            a = v[topo.loop(hand, first)].mean(axis=0)
            b = v[topo.loop(first, second)].mean(axis=0)
            c = v[topo.loop(second, third)].mean(axis=0)
            end = v[topo.of(third, nail)]
            tip = end[np.argmax(end @ unit(c - b))]
            tips[finger] = (a, b, c, tip)
        hand_length = np.linalg.norm(tips["middle"][0] - wrist) + sum(
            np.linalg.norm(tips["middle"][k + 1] - tips["middle"][k]) for k in range(3))
        J["hand_length_" + side] = hand_length
        for finger in FINGERS:
            a, b, c, tip = tips[finger]
            if finger == "thumb":
                # the sets are: a short collar at the root, then the two phalanges
                J[f"thumb_02_{side}"], J[f"thumb_03_{side}"], J[f"thumb_tip_{side}"] = b, c, tip
                J[f"thumb_root_{side}"] = a
            else:
                J[f"{finger}_01_{side}"] = a - unit(b - a) * KNUCKLE_BACK[finger] * hand_length
                J[f"{finger}_02_{side}"], J[f"{finger}_03_{side}"], J[f"{finger}_tip_{side}"] = b, c, tip
        ring_ = v[topo.loop(SET["pelvis"], SET["thigh_" + side])]
        y_mid = 0.5 * (ring_[:, 1].min() + ring_[:, 1].max())
        J["thigh_" + side] = np.array((sign * 0.53 * np.abs(ring_[:, 0]).max(), y_mid - 0.013, ring_[:, 2].max() + 0.045 * stature / 1.684))
        J["calf_" + side] = v[topo.loop(SET["thigh_" + side], SET["shin_" + side])].mean(axis=0)
        J["foot_" + side] = v[topo.loop(SET["shin_" + side], SET["foot_" + side])].mean(axis=0)
        J["ball_" + side] = v[topo.loop(SET["foot_" + side], SET["toes_" + side])].mean(axis=0)
        J["crotch_z"] = ring_[:, 2].min()
    ears = 0.5 * (v[topo.of("ear_l")].mean(axis=0) + v[topo.of("ear_r")].mean(axis=0) * np.array((-1.0, 1.0, 1.0)))
    J["ear"] = ears
    J["head"] = np.array((0.0, ears[1] + 0.027, ears[2] - 0.040))
    J["crown_z"] = v[:, 2].max()
    J["chin_z"] = v[topo.of("jaw")][:, 2].min()
    J["hip_z"] = 0.5 * (J["thigh_l"][2] + J["thigh_r"][2])
    J["shoulder_z"] = 0.5 * (J["upperarm_l"][2] + J["upperarm_r"][2])
    return J


def kabsch(source, target):
    """Best rotation taking source vectors to target vectors, and the scale that goes with it."""
    h = source.T @ target
    u, s, vt = np.linalg.svd(h)
    d = np.sign(np.linalg.det(vt.T @ u.T))
    r = vt.T @ np.diag((1.0, 1.0, d)) @ u.T
    scale = (s * np.array((1.0, 1.0, d))).sum() / (source * source).sum()
    return r, scale


def twist_about(r, axis):
    """How far rotation r turns about `axis` (the twist of its swing-twist split), radians."""
    w = math.sqrt(max(0.0, 1.0 + r[0, 0] + r[1, 1] + r[2, 2])) * 0.5
    vec = np.array((r[2, 1] - r[1, 2], r[0, 2] - r[2, 0], r[1, 0] - r[0, 1])) / max(4.0 * w, 1e-9)
    return 2.0 * math.atan2(float(vec @ axis), w)


class Skeleton:
    """The mannequin's skeleton with its bone offsets altered (orientations never)."""

    def __init__(self, manny):
        self.manny = manny
        self.names, self.index, self.parent = manny.names, manny.index, manny.parent
        self.local = manny.local()
        self.rest = manny.rest.copy()

    def scale_offset(self, name, factor):
        self.local[self.index[name], :3, 3] *= factor

    def solve(self):
        for i, parent in enumerate(self.parent):       # parents come before children in the file
            self.rest[i] = self.local[i] if parent < 0 else self.rest[parent] @ self.local[i]
        for ik, bone in (("ik_foot_l", "foot_l"), ("ik_foot_r", "foot_r"), ("ik_hand_gun", "hand_r"), ("ik_hand_l", "hand_l"),
                         ("ik_hand_r", "hand_r")):
            self.rest[self.index[ik]] = self.rest[self.index[bone]]
        return self

    def head(self, name):
        return self.rest[self.index[name], :3, 3]

    def along(self, name):
        """The direction a bone runs in (toward its children), from its offset in its parent."""
        i = self.index[name]
        sign = 1.0 if self.local[i, 0, 3] >= 0.0 else -1.0
        return self.rest[i, :3, 0] * sign

    def moved(self):
        """Largest distance of any bone from its place on the mannequin, and which bone."""
        d = np.linalg.norm(self.rest[:, :3, 3] - self.manny.rest[:, :3, 3], axis=1)
        return float(d.max()), self.names[int(np.argmax(d))]

    def skin_matrices(self):
        """For skinning the mannequin's own mesh from its rest pose into this skeleton's."""
        return np.array([self.rest[i] @ np.linalg.inv(self.manny.rest[i]) for i in range(len(self.names))])


def fit(topo, v, eyes, manny, height, sole=0.022, shoulders=1.0, hips=1.0, head_scale=1.0, hand_scale=None,
        build=None, log=print, shoulder_fit=0.8):
    """Poses the source body `v` onto a mannequin skeleton sized for `height` (metres, in boots
    whose soles are `sole` thick). `build` scales girths: {"arm", "forearm", "thigh", "calf",
    "chest", "waist", "hip", "neck", "belly"} (1 = as scanned, scaled with the figure).

    Returns (posed vertices, skeleton, posed eye centres, info)."""
    build = dict(build or {})
    J = source_joints(topo, v)
    m = manny
    mh = lambda name: m.head[m.index[name]]
    crown_above_pivot = (J["crown_z"] - J["head"][2]) * head_scale
    # the natural scale of the figure: its own stature against the one asked for
    g = (height - sole) / J["stature"]
    foot_scale = g ** 0.8
    ankle_above_sole = (0.5 * (J["foot_l"][2] + J["foot_r"][2]) - J["sole_z"]) * foot_scale
    # The neck: if the body's own is much shorter or longer than the mannequin's, the neck bones
    # are shortened or lengthened most of the way to it rather than the neck being stretched.
    own_neck = (J["head"][2] - J["shoulder_z"]) / (J["shoulder_z"] - J["hip_z"])
    manny_neck = (mh("head")[2] - mh("upperarm_l")[2]) / (mh("upperarm_l")[2] - mh("thigh_l")[2])
    neck = float(np.clip(1.0 + 0.85 * (own_neck / manny_neck - 1.0), 0.80, 1.15))
    probe = Skeleton(m)
    for name in ("neck_01", "neck_02", "head"):
        probe.scale_offset(name, neck)
    # (the shoulders hang from spine_05, so only the head moves with the neck)
    head_height = probe.solve().head("head")[2]
    s = 1.0
    lift = 0.0
    for _ in range(4):
        gap = mh("foot_l")[2] * s - ankle_above_sole           # room under the bare foot without lifting
        lift = max(0.0, sole - gap)
        s = (height - crown_above_pivot - lift) / head_height
    hand_scale = g ** 0.7 if hand_scale is None else hand_scale

    sk = Skeleton(m)
    for name in sk.names:
        sk.scale_offset(name, s)
    for name in ("neck_01", "neck_02", "head"):
        sk.scale_offset(name, neck)
    sk.local[sk.index["pelvis"], 2, 3] += lift
    # Shoulders: the mannequin's are broad. The shoulder joints are brought most of the way in to
    # where the body's own are (so that the body is not stretched across the shoulders), times
    # the `shoulders` asked for.
    clavicle_x = abs(mh("clavicle_l")[0]) * s
    own_x = 0.5 * (abs(J["upperarm_l"][0]) + abs(J["upperarm_r"][0])) * g
    manny_x = abs(mh("upperarm_l")[0]) * s
    natural = (own_x - clavicle_x) / (manny_x - clavicle_x)
    shoulder_factor = float(np.clip(1.0 + shoulder_fit * (natural - 1.0), 0.85, 1.08)) * shoulders
    for side in "lr":
        sk.scale_offset("upperarm_" + side, shoulder_factor)
        sk.scale_offset("thigh_" + side, hips)
    sk.solve()
    # hands: the hand's bones are spread to the size of the body's own hand (the knuckles then
    # lie where the body's knuckles are, instead of the fingers being drawn into the palm)
    for side in "lr":
        names = [f"{finger}_01_{side}" for finger in FINGERS[1:]] + [f"thumb_02_{side}"]
        src = np.array([J[n] - J["hand_" + side] for n in names])
        tgt = np.array([sk.head(n) - sk.head("hand_" + side) for n in names])
        _, fitted = kabsch(src, tgt)
        spread = hand_scale / fitted
        for finger in FINGERS:
            for bone in ((f"thumb_01_{side}", f"thumb_02_{side}") if finger == "thumb" else (f"{finger}_metacarpal_{side}", f"{finger}_01_{side}")):
                sk.scale_offset(bone, spread)
    sk.solve()
    # fingers: bones the length of the body's own
    stretch_log = {}
    for side in "lr":
        wrist = J["hand_" + side]
        lateral_s = J[f"pinky_01_{side}"] - J[f"index_01_{side}"]
        for finger in FINGERS:
            chain = [J.get(f"{finger}_01_{side}"), J[f"{finger}_02_{side}"], J[f"{finger}_03_{side}"], J[f"{finger}_tip_{side}"]]
            if finger != "thumb":
                for k in (2, 3):
                    bone = f"{finger}_{k:02d}_{side}"
                    want = np.linalg.norm(chain[k - 1] - chain[k - 2]) * hand_scale
                    have = np.linalg.norm(sk.local[sk.index[bone], :3, 3])
                    sk.scale_offset(bone, want / have)
            else:
                bone = f"thumb_03_{side}"
                want = np.linalg.norm(chain[2] - chain[1]) * hand_scale
                sk.scale_offset(bone, want / np.linalg.norm(sk.local[sk.index[bone], :3, 3]))
    sk.solve()

    count = len(v)
    out = np.zeros_like(v)
    total = np.zeros(count)

    def add(weight, positions):
        nonlocal out, total
        out += weight[:, None] * positions
        total += weight

    def scaled(direction, along, across):
        d = unit(direction)
        return across * np.eye(3) + (along - across) * np.outer(d, d)

    # ---- trunk: slid between hip, shoulder and head, with girths --------------------------
    hip_t = 0.5 * (sk.head("thigh_l")[2] + sk.head("thigh_r")[2])
    sh_t = 0.5 * (sk.head("upperarm_l")[2] + sk.head("upperarm_r")[2])
    head_t = sk.head("head")
    anchors_t = [hip_t, sh_t, head_t[2]]
    anchors_s = [J["hip_z"], J["shoulder_z"], J["head"][2]]
    slope = (anchors_s[1] - anchors_s[0]) / (anchors_t[1] - anchors_t[0])
    z_src = {}
    for name in TORSO:
        zt = sk.head(name)[2]
        z_src[name] = anchors_s[0] + (zt - anchors_t[0]) * slope if zt < anchors_t[0] else float(np.interp(zt, anchors_t, anchors_s))
    z_src["head"] = J["head"][2]
    girth = {"pelvis": build.get("hip", 1.0), "spine_01": build.get("waist", 1.0), "spine_02": build.get("waist", 1.0),
             "spine_03": 0.5 * (build.get("waist", 1.0) + build.get("chest", 1.0)), "spine_04": build.get("chest", 1.0),
             "spine_05": build.get("chest", 1.0), "neck_01": build.get("neck", 1.0), "neck_02": build.get("neck", 1.0)}
    trunk_y = -0.02
    head_shift = head_t - J["head"]
    nodes = np.array([z_src[name] for name in TORSO])
    order = np.argsort(nodes)
    z = v[:, 2]
    hat = np.zeros((count, len(TORSO)))
    sorted_nodes = nodes[order]
    position = np.clip(np.searchsorted(sorted_nodes, z) - 1, 0, len(TORSO) - 2)
    t = np.clip((z - sorted_nodes[position]) / (sorted_nodes[position + 1] - sorted_nodes[position]), 0.0, 1.0)
    hat[np.arange(count), order[position]] = 1.0 - t
    hat[np.arange(count), order[position + 1]] += t
    # the head: everything above a plane sloping from under the chin up to the nape
    under_chin = np.array((-0.055, J["chin_z"] - 0.004))
    nape = np.array((0.060, J["ear"][2] - 0.030))
    slope_dir = unit(nape - under_chin)
    normal2 = np.array((-slope_dir[1], slope_dir[0]))
    above = (v[:, 1] - under_chin[0]) * normal2[0] + (v[:, 2] - under_chin[1]) * normal2[1]
    headness = smoothstep(-0.030, 0.010, above)
    headness[topo.head_sets] = 1.0
    headness[~(topo.of("head") | topo.head_sets)] = 0.0
    headness_soft = smooth_values(headness, topo.edges, 3, 0.5)
    hat *= (1.0 - headness_soft)[:, None]
    hat[:, TORSO.index("head")] += headness_soft
    trunk = topo.region["trunk"]
    neck_y_shift = {"neck_01": 0.33, "neck_02": 0.66}
    for k, name in enumerate(TORSO):
        w = trunk * hat[:, k]
        if not w.any():
            continue
        if name == "head":
            positions = head_t + (v - J["head"]) * head_scale
        else:
            gx = g * girth[name]
            positions = np.stack((v[:, 0] * gx, trunk_y + (v[:, 1] - trunk_y) * gx,
                                  v[:, 2] + (sk.head(name)[2] - z_src[name])), axis=1)
            if name in neck_y_shift:
                positions[:, 1] += head_shift[1] * neck_y_shift[name]
        add(w, positions)
    # belly: pushed forward (or drawn in) round the navel
    belly = build.get("belly", 0.0)
    info = {"s": s, "g": g, "lift": lift, "hand_scale": hand_scale, "neck": neck, "shoulders": shoulder_factor}

    # ---- limbs -------------------------------------------------------------------------------
    for side, sign in (("l", 1.0), ("r", -1.0)):
        # arm
        S, E, W = J["upperarm_" + side], J["lowerarm_" + side], J["hand_" + side]
        St, Et, Wt = sk.head("upperarm_" + side), sk.head("lowerarm_" + side), sk.head("hand_" + side)
        r_up = arc(E - S, Et - St)
        k_up = np.linalg.norm(Et - St) / np.linalg.norm(E - S)
        a_up = r_up @ scaled(E - S, k_up, g * build.get("arm", 1.0))
        d2 = unit(W - E)
        r_fo = arc(r_up @ d2, Wt - Et) @ r_up
        k_fo = np.linalg.norm(Wt - Et) / np.linalg.norm(W - E)
        # the hand: turned so that its knuckles lie on the mannequin's
        names = [f"{finger}_01_{side}" for finger in FINGERS[1:]] + [f"thumb_02_{side}"]
        src = np.array([J[n] - W for n in names])
        tgt = np.array([sk.head(n) - Wt for n in names])
        r_hand, fitted_scale = kabsch(src, tgt)
        theta = twist_about(r_fo.T @ r_hand, d2)
        along = np.clip(((v - E) @ d2) / np.linalg.norm(W - E), 0.0, 1.0)
        rel = (v - E) @ scaled(W - E, k_fo, g * lerp_scalar(build.get("arm", 1.0), build.get("forearm", 1.0), 1.0)).T
        # twist grows from elbow to wrist
        angles = theta * along
        c, sn = np.cos(angles)[:, None], np.sin(angles)[:, None]
        rel = rel * c + np.cross(d2, rel) * sn + np.outer(rel @ d2, d2) * (1.0 - c)
        arm = topo.region["arm_" + side]
        add(arm * topo.part["upperarm_" + side], St + (v - S) @ a_up.T)
        add(arm * topo.part["forearm_" + side], Et + rel @ r_fo.T)
        hand_w = arm * topo.part["hand_" + side]
        add(hand_w * topo.part["palm_" + side], Wt + hand_scale * (v - W) @ r_hand.T)
        stretch_log[f"upperarm_{side}"] = k_up / g
        stretch_log[f"forearm_{side}"] = k_fo / g
        stretch_log[f"hand_fit_{side}"] = fitted_scale / hand_scale
        stretch_log[f"forearm_twist_{side}"] = math.degrees(theta)
        # fingers: a chain of shortest turns out from the hand
        cmc_src = W + (sk.head(f"thumb_01_{side}") - Wt) @ r_hand / hand_scale     # the mannequin's, brought back
        for finger in FINGERS:
            if finger == "thumb":
                chain_s = [cmc_src, J[f"thumb_02_{side}"], J[f"thumb_03_{side}"], J[f"thumb_tip_{side}"]]
            else:
                chain_s = [J[f"{finger}_{k:02d}_{side}"] for k in (1, 2, 3)] + [J[f"{finger}_tip_{side}"]]
            r_parent = r_hand
            for k in range(3):
                bone = f"{finger}_{k + 1:02d}_{side}"
                origin_t = sk.head(bone)
                if k < 2:
                    direction_t = sk.head(f"{finger}_{k + 2:02d}_{side}") - origin_t
                    length_t = np.linalg.norm(direction_t)
                else:
                    direction_t = sk.along(bone)
                    length_t = np.linalg.norm(chain_s[3] - chain_s[2]) * hand_scale
                d_s = chain_s[k + 1] - chain_s[k]
                r = arc(r_parent @ d_s, direction_t) @ r_parent
                stretch = length_t / (np.linalg.norm(d_s) * hand_scale)
                a = r @ scaled(d_s, stretch * hand_scale, hand_scale)
                add(hand_w * topo.part[bone], origin_t + (v - chain_s[k]) @ a.T)
                r_parent = r
                stretch_log[bone] = stretch
        # leg
        H, K, A = J["thigh_" + side], J["calf_" + side], J["foot_" + side]
        Ht, Kt, At = sk.head("thigh_" + side), sk.head("calf_" + side), sk.head("foot_" + side)
        r_th = arc(K - H, Kt - Ht)
        k_th = np.linalg.norm(Kt - Ht) / np.linalg.norm(K - H)
        r_ca = arc(r_th @ (A - K), At - Kt) @ r_th
        k_ca = np.linalg.norm(At - Kt) / np.linalg.norm(A - K)
        leg = topo.region["leg_" + side]
        add(leg * topo.part["thigh_" + side], Ht + (v - H) @ (r_th @ scaled(K - H, k_th, g * build.get("thigh", 1.0))).T)
        add(leg * topo.part["shin_" + side], Kt + (v - K) @ (r_ca @ scaled(A - K, k_ca, g * build.get("calf", 1.0))).T)
        toe_s = J["ball_" + side] - A
        toe_t = sk.head("ball_" + side) - At
        yaw = math.atan2(toe_t[1], toe_t[0]) - math.atan2(toe_s[1], toe_s[0])
        r_foot = rotation((0.0, 0.0, 1.0), yaw)
        sole_t = At[2] - ankle_above_sole
        rel = (v - np.array((A[0], A[1], J["sole_z"]))) * foot_scale
        add(leg * topo.part["foot_" + side], np.array((At[0], At[1], sole_t)) + rel @ r_foot.T)
        stretch_log[f"thigh_{side}"] = k_th / g
        stretch_log[f"calf_{side}"] = k_ca / g
        info["sole_top_" + side] = sole_t
    posed = out / np.maximum(total, 1e-9)[:, None]
    if belly:
        navel_z = lerp_scalar(hip_t, sh_t, 0.33)
        span = (sh_t - hip_t)
        w = np.exp(-((posed[:, 2] - navel_z) / (0.30 * span)) ** 2) * np.exp(-(posed[:, 0] / (0.16 * g)) ** 2)
        w *= smoothstep(0.02, -0.06, posed[:, 1]) * trunk
        posed[:, 1] -= belly * w
    eyes_posed = head_t + (np.asarray(eyes) - J["head"]) * head_scale
    info.update({"stretch": stretch_log, "torso_stretch": 1.0 / slope / g, "neck_stretch":
                 (anchors_t[2] - anchors_t[1]) / (anchors_s[2] - anchors_s[1]) / g, "headness": headness_soft,
                 "joints": J, "head_shift": head_shift})
    log("FIT s=%.3f g=%.3f lift=%.3f shoulders x%.2f torso x%.2f neck x%.2f upperarm x%.2f forearm x%.2f thigh x%.2f calf x%.2f twist %.0f deg hand fit %.2f"
        % (s, g, lift, shoulder_factor, info["torso_stretch"], info["neck_stretch"], stretch_log["upperarm_l"], stretch_log["forearm_l"],
           stretch_log["thigh_l"], stretch_log["calf_l"], stretch_log["forearm_twist_l"], stretch_log["hand_fit_l"]))
    return posed, sk, eyes_posed, info


def lerp_scalar(a, b, t):
    return a + (b - a) * t


class WeightSource:
    """The mannequin's skin as a place to read weights from, split into overlapping regions so
    that an arm never takes the ribs' weights nor one leg the other's."""

    def __init__(self, manny):
        self.manny = manny
        names = manny.names
        group = np.zeros((len(names), 5))
        for i, name in enumerate(names):
            if name.startswith(("thigh", "calf", "foot", "ball")):
                group[i, 3 if name.endswith("_l") else 4] = 1.0
            elif name.startswith(("upperarm", "lowerarm", "hand", "index", "middle", "ring", "pinky", "thumb")):
                group[i, 1 if name.endswith("_l") else 2] = 1.0
            else:
                group[i, 0] = 1.0
        self.share = manny.weights @ group                     # per mannequin vertex: share of each region
        self.region_names = ["trunk", "arm_l", "arm_r", "leg_l", "leg_r"]

    def read(self, sk, points, region_weights):
        """Weights for `points` (in the pose of skeleton sk); region_weights is {region: (N,)}."""
        m = self.manny
        mats = sk.skin_matrices()
        v = np.zeros_like(m.verts)
        for b in range(len(m.names)):
            w = m.weights[:, b]
            used = w > 0.0
            if used.any():
                v[used] += w[used, None] * (m.verts[used] @ mats[b, :3, :3].T + mats[b, :3, 3])
        out = np.zeros((len(points), len(m.names)), np.float32)
        tri_share = self.share[m.tris].mean(axis=1)
        for i, region in enumerate(self.region_names):
            want = region_weights[region]
            rows = np.nonzero(want > 0.004)[0]
            if len(rows) == 0:
                continue
            keep = tri_share[:, i] >= (0.25 if i else 0.30)
            surface = Surface(Mesh(v, m.tris[keep], w=m.weights))
            hits, faces, _ = surface.nearest(points[rows])
            out[rows] += want[rows, None].astype(np.float32) * surface.read("w", hits, faces).astype(np.float32)
        return out / np.maximum(out.sum(axis=1, keepdims=True), 1e-9)


def skin_weights(topo, posed, sk, source, info):
    """The body's final skin weights (N, bones)."""
    names = sk.names
    index = sk.index
    w = source.read(sk, posed, topo.region)
    # fingers straight from the face sets; the palm keeps the mannequin's
    for side in "lr":
        hand = topo.region["arm_" + side] * topo.part["hand_" + side]
        palm = topo.part["palm_" + side]
        fingers = np.zeros_like(w)
        for finger in FINGERS:
            for k in (1, 2, 3):
                bone = f"{finger}_{k:02d}_{side}"
                fingers[:, index[bone]] = topo.part[bone]
        direct = (hand * (1.0 - palm))[:, None]
        w = w * (1.0 - direct) + fingers / np.maximum(fingers.sum(axis=1, keepdims=True), 1e-9) * direct
    headness = info["headness"][:, None]
    only_head = np.zeros_like(w)
    only_head[:, index["head"]] = 1.0
    w = w * (1.0 - headness) + only_head * headness
    w = smooth_values(w, topo.edges, 2, 0.5, mask=1.0 - np.maximum(info["headness"],
                      np.maximum(topo.region["arm_l"] * topo.part["hand_l"], topo.region["arm_r"] * topo.part["hand_r"])))
    w = w / np.maximum(w.sum(axis=1, keepdims=True), 1e-9)
    return w.astype(np.float32)


def limit_influences(w, most=4, least=0.004):
    """At most `most` bones a vertex, adding up to one."""
    order = np.argsort(-w, axis=1)[:, :most]
    kept = np.take_along_axis(w, order, axis=1)
    kept[kept < least] = 0.0
    kept /= np.maximum(kept.sum(axis=1, keepdims=True), 1e-9)
    out = np.zeros_like(w)
    np.put_along_axis(out, order, kept, axis=1)
    return out
