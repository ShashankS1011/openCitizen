"""A fitted body ready to be dressed: the posed skin with its weights and normals, the places on
it that clothes and faces are built from (landmarks), and distance-like fields over its vertices
(how far along an arm, how far above the collar line...) that garments are cut out with.

A "field" is one number a body vertex, positive inside the region it describes and roughly metres
from its edge; regions are combined with np.minimum (both) and np.maximum (either).
"""

import numpy as np

from people_base import SET, FINGER_SETS, TOE_SETS
from people_mesh import Mesh, Surface, smooth_values, smoothstep, unit

BIG = 9.0


def face_landmarks(topo, v, eyes):
    """Points of the face, found from the shape itself (works on the scanned body and on the
    fitted one). +X is the figure's left; it faces -Y."""
    L = {}
    eyes = np.asarray(eyes)
    L["eye_l"], L["eye_r"] = eyes[0], eyes[1]
    eye_z = eyes[:, 2].mean()
    eye_y = eyes[:, 1].mean()
    slit = np.unique(np.concatenate((topo.loop(SET["mouth_up"], SET["head"]), topo.loop(SET["mouth_low"], SET["jaw"]),
                                     topo.loop(SET["mouth_up"], SET["jaw"]))))
    upper = topo.loop(SET["mouth_up"], SET["head"])
    L["mouth"] = v[upper].mean(axis=0) * np.array((0.0, 1.0, 1.0))
    L["mouth_front"] = np.array((0.0, v[upper][:, 1].min(), L["mouth"][2]))
    L["mouth_corner_l"] = v[slit][np.argmax(v[slit][:, 0])]
    L["mouth_corner_r"] = v[slit][np.argmin(v[slit][:, 0])]
    mouth_z = L["mouth"][2]
    face = topo.of("head", "jaw")
    mid = face & (np.abs(v[:, 0]) < 0.006) & (v[:, 1] < eye_y + 0.03)
    ids = np.nonzero(mid & (v[:, 2] > mouth_z + 0.008) & (v[:, 2] < eye_z - 0.005))[0]
    L["nose_tip"] = v[ids[np.argmin(v[ids, 1])]] * np.array((0.0, 1.0, 1.0))
    ids = np.nonzero(mid & (v[:, 2] > eye_z - 0.008) & (v[:, 2] < eye_z + 0.014))[0]
    L["nasion"] = v[ids[np.argmax(v[ids, 1])]] * np.array((0.0, 1.0, 1.0))
    ids = np.nonzero(mid & (v[:, 2] > mouth_z + 0.006) & (v[:, 2] < L["nose_tip"][2] - 0.004))[0]
    L["subnasale"] = v[ids[np.argmax(v[ids, 1])]] * np.array((0.0, 1.0, 1.0))
    jaw = topo.of("jaw")
    ids = np.nonzero(jaw & (np.abs(v[:, 0]) < 0.008) & (v[:, 2] < mouth_z - 0.018))[0]
    L["chin"] = v[ids[np.argmin(v[ids, 1])]] * np.array((0.0, 1.0, 1.0))
    L["menton"] = np.array((0.0, L["chin"][1] + 0.015, v[jaw][:, 2].min()))
    for side in "lr":
        L["ear_" + side] = v[topo.of("ear_" + side)].mean(axis=0)
        margin = topo.loop(SET["socket_" + side], SET["head"])
        p = v[margin]
        sign = 1.0 if side == "l" else -1.0
        L["canthus_in_" + side] = p[np.argmin(p[:, 0] * sign)]
        L["canthus_out_" + side] = p[np.argmax(p[:, 0] * sign)]
    L["crown"] = np.array((0.0, L["ear_l"][1], v[topo.of("head")][:, 2].max()))
    # the glabella (between the brows) by proportion: a brow ridge cannot be told from a round
    # forehead by shape alone
    lower = eye_z - L["menton"][2]
    glabella_z = eye_z + 0.17 * lower
    ids = np.nonzero(mid & (np.abs(v[:, 2] - glabella_z) < 0.004))[0]
    L["glabella"] = np.array((0.0, v[ids, 1].min() if len(ids) else L["nasion"][1] - 0.004, glabella_z))
    L["face_height"] = 1.17 * lower
    L["k"] = L["face_height"] / 0.146                 # size of the face against the scanned man's
    return L


class Figure:
    """The fitted, weighted body and everything measured on it."""

    def __init__(self, topo, posed, weights, skeleton, eyes, info, spec):
        self.topo, self.sk, self.info, self.spec = topo, skeleton, info, spec
        self.v = posed
        self.eyes = np.asarray(eyes)
        self.w = weights
        self.tris = topo.tris
        self.mesh = Mesh(posed, topo.tris, 0, 180.0, w=weights)
        self.n = self.mesh.normals()
        self.mesh.a["n"] = self.n
        self.mesh.a["vid"] = np.arange(len(posed), dtype=float)
        self.L = face_landmarks(topo, posed, eyes)
        self.s = info["s"]
        self.g = info["g"]
        self._surface = None
        self.measure()

    def surface(self):
        if self._surface is None:
            self._surface = Surface(self.mesh)
        return self._surface

    def head(self, bone):
        return self.sk.head(bone)

    def measure(self):
        """Fields over the body's vertices."""
        v, sk, topo = self.v, self.sk, self.topo
        s = self.s
        F = {}
        # along each arm: 0 at the shoulder joint, 1 at the elbow, 2 at the wrist, 3 at the knuckles
        for side, sign in (("l", 1.0), ("r", -1.0)):
            S, E, W = sk.head("upperarm_" + side), sk.head("lowerarm_" + side), sk.head("hand_" + side)
            K = sk.head("middle_01_" + side)
            t_up = ((v - S) @ unit(E - S)) / np.linalg.norm(E - S)
            t_fo = 1.0 + ((v - E) @ unit(W - E)) / np.linalg.norm(W - E)
            t_ha = 2.0 + ((v - W) @ unit(K - W)) / np.linalg.norm(K - W)
            part = topo.part
            arm = topo.region["arm_" + side]
            t = part["upperarm_" + side] * t_up + part["forearm_" + side] * t_fo + part["hand_" + side] * t_ha
            # on the trunk the upper arm's own measure carries on (negative inside the shoulder)
            F["arm_t_" + side] = np.where(arm > 0.5, t, np.minimum(t_up, 0.3))
            F["arm_" + side] = arm
            self.__dict__["arm_len_" + side] = (np.linalg.norm(E - S), np.linalg.norm(W - E), np.linalg.norm(K - W))
            H, Kn, A = sk.head("thigh_" + side), sk.head("calf_" + side), sk.head("foot_" + side)
            t_th = ((v - H) @ unit(Kn - H)) / np.linalg.norm(Kn - H)
            t_ca = 1.0 + ((v - Kn) @ unit(A - Kn)) / np.linalg.norm(A - Kn)
            leg = topo.region["leg_" + side]
            in_foot = part["foot_" + side] * leg
            t = part["thigh_" + side] * t_th + (1.0 - part["thigh_" + side]) * np.maximum(t_ca, 1.0)
            t = np.where(in_foot > 0.5, np.maximum(t, 2.0 + (A[2] - v[:, 2]) / max(A[2], 0.02)), t)
            F["leg_t_" + side] = t
            F["leg_" + side] = leg
            F["side_" + side] = v[:, 0] * sign
            self.__dict__["leg_len_" + side] = (np.linalg.norm(Kn - H), np.linalg.norm(A - Kn))
        # the collar line: a plane round the base of the neck, lower in front
        base = sk.head("spine_05")[2]
        front = np.array((0.0, -0.062 * s, base + 0.057 * s))
        back = np.array((0.0, 0.075 * s, base + 0.124 * s))
        along = unit(back - front)
        normal = np.array((0.0, -along[2], along[1]))
        # (positive above the collar line; and only the neck's own column counts, not the shoulders)
        mid = 0.5 * (front + back)
        around = np.hypot(v[:, 0], (v[:, 1] - mid[1]) * 0.85)
        plane = (v - front) @ normal
        F["collar"] = np.where(plane < 0.035 * s, np.minimum(plane, (0.092 * s - around) * 0.6), plane)
        self.collar_front, self.collar_back, self.collar_normal = front, back, normal
        F["trunk"] = topo.region["trunk"]
        F["front"] = -self.n[:, 1]
        head = topo.head_sets | topo.of("head")
        F["headish"] = head.astype(float)
        self.F = F
        for key, values in F.items():
            self.mesh.a[key] = values
        lift = self.info["lift"]
        self.z = {
            "crotch": float(v[topo.loop(SET["pelvis"], SET["thigh_l"])][:, 2].min()),
            "hip": float(sk.head("thigh_l")[2]),
            "belt": float(sk.head("pelvis")[2] + 0.040 * s),
            "navel": float(sk.head("spine_02")[2]),
            "ribs": float(sk.head("spine_03")[2] + 0.03 * s),
            "chest": float(sk.head("spine_04")[2] + 0.085 * s),
            "armpit": float(sk.head("upperarm_l")[2] - 0.085 * s),
            "shoulder": float(sk.head("upperarm_l")[2]),
            "knee": float(sk.head("calf_l")[2]),
            "ankle": float(sk.head("foot_l")[2]),
            "neck": float(front[2]),
        }
        self.height = float(v[:, 2].max())

    # -- fields -----------------------------------------------------------------------------
    def above(self, z):
        return self.v[:, 2] - z

    def below(self, z):
        return z - self.v[:, 2]

    def arm_before(self, t, side=None):
        """Inside for everything short of `t` along the arms (see measure)."""
        if side is None:
            return np.minimum(self.arm_before(t, "l"), self.arm_before(t, "r"))
        length = getattr(self, "arm_len_" + side)[0]
        return (t - self.F["arm_t_" + side]) * length

    def arm_beyond(self, t, side):
        length = getattr(self, "arm_len_" + side)[0]
        return (self.F["arm_t_" + side] - t) * length

    def leg_before(self, t, side=None):
        if side is None:
            return np.minimum(self.leg_before(t, "l"), self.leg_before(t, "r"))
        length = getattr(self, "leg_len_" + side)[0]
        return (t - self.F["leg_t_" + side]) * length

    def below_collar(self, drop=0.0):
        """Inside below the collar line lowered by `drop`."""
        return -(self.F["collar"] + drop)

    def not_arms(self):
        """Outside on the arms and hands (which hang beside the hips), inside elsewhere."""
        return np.where(self.F["arm_l"] + self.F["arm_r"] > 0.5, -BIG, BIG)

    def not_legs(self):
        return np.where(self.F["leg_l"] + self.F["leg_r"] > 0.5, -BIG, BIG)

    def no_head(self):
        return np.where(self.F["headish"] > 0.5, -BIG, BIG)

    def front_gap(self, half_width, z_top=None, widen=0.0):
        """Outside (negative) in a strip down the front, `half_width` either side of the middle,
        that widens by `widen` a metre above z_top: an open jacket front or a V neck."""
        x = np.abs(self.v[:, 0])
        width = half_width if z_top is None else half_width + widen * np.maximum(self.v[:, 2] - z_top, 0.0)
        gap = np.where(width > 1e-6, x - width, BIG)
        is_front = (self.v[:, 1] < 0.0) & (self.F["trunk"] > 0.3)
        return np.where(is_front, gap, BIG)
