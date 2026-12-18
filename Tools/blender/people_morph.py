"""Reshapes a scanned body into a particular person before it is fitted to the skeleton: the face
by a set of sliders (jaw, chin, cheekbones, nose, brow, eyes, lips, ears...), each a smooth push
or stretch round a landmark of the face, and a blend toward the other sex's head for variety.
Everything is symmetrical; the eyeballs' centres ride along with the skin round them."""

import math

import numpy as np

from people_figure import face_landmarks
from people_mesh import rotation, smoothstep


STRENGTH = 1.35          # every slider's reach, set once the six faces were told apart at a glance


def blob(p, centre, radius, stretch=(1.0, 1.0, 1.0)):
    """1 at centre, 0 at radius and beyond, smooth; stretch widens it along x, y, z."""
    d = (p - np.asarray(centre)) / (radius * np.asarray(stretch))
    d2 = np.clip((d * d).sum(axis=1), 0.0, 1.0)
    return (1.0 - d2) ** 2


def morph_face(topo, v, eyes, face, other=None, other_eyes=None, log=None):
    """Returns the reshaped vertices and eye centres. `face` is {slider: amount}; `other` the other
    sex's body in the same vertex order (for the "mix" slider)."""
    face = dict(face)
    L = face_landmarks(topo, v, eyes)
    k = L["k"]
    p = np.concatenate((v, np.asarray(eyes)))
    count = len(v)
    head_sets = np.concatenate((topo.head_sets | topo.of("head"), (True, True)))
    chin_z = L["menton"][2]
    headness = head_sets * smoothstep(chin_z - 0.045, chin_z - 0.005, p[:, 2] + np.clip((p[:, 1] - L["ear_l"][1]) * 0.6, 0.0, 0.05))
    mix = face.pop("mix", 0.0)
    if mix and other is not None:
        Lo = face_landmarks(topo, other, other_eyes)
        shift = 0.5 * (L["ear_l"] + L["ear_r"]) - 0.5 * (Lo["ear_l"] + Lo["ear_r"])
        po = np.concatenate((other, np.asarray(other_eyes))) + shift
        p = p + (po - p) * (mix * headness)[:, None]
        L = face_landmarks(topo, p[:count], p[count:])
        k = L["k"]
    sign = np.where(p[:, 0] >= 0.0, 1.0, -1.0)
    eye = 0.5 * (L["eye_l"] + L["eye_r"] * np.array((-1.0, 1.0, 1.0)))            # the left eye, made symmetrical
    mouth, tip, chin, glabella, nasion, ear = L["mouth_front"], L["nose_tip"], L["chin"], L["glabella"], L["nasion"], L["ear_l"]
    d = np.zeros_like(p)

    def both(centre, radius, stretch=(1.0, 1.0, 1.0)):
        c = np.asarray(centre, float)
        return blob(p, c, radius, stretch) + (blob(p, c * np.array((-1.0, 1.0, 1.0)), radius, stretch) if abs(c[0]) > 1e-6 else 0.0)

    def get(name):
        return face.pop(name, 0.0)

    x = get("head_wide")
    if x:
        d[:, 0] += p[:, 0] * 0.045 * x * headness
    x = get("face_long")
    if x:
        w = headness * smoothstep(eye[2] + 0.01, eye[2] - 0.03, p[:, 2])
        d[:, 2] += (p[:, 2] - eye[2]) * 0.07 * x * w
    x = get("skull_long")
    if x:
        d[:, 1] += np.clip(p[:, 1] - ear[1], 0.0, 1.0) * 0.08 * x * headness
    x = get("skull_high")
    if x:
        d[:, 2] += np.clip(p[:, 2] - (eye[2] + 0.03), 0.0, 1.0) * 0.10 * x * headness
    x = get("forehead_slope")
    if x:
        d[:, 1] += 0.005 * k * x * blob(p, (0.0, glabella[1] + 0.012, glabella[2] + 0.048 * k), 0.065 * k, (1.3, 1.0, 1.0))
    x = get("jaw_wide")
    if x:
        d[:, 0] += sign * 0.0055 * k * x * both((0.056 * k, ear[1] - 0.012, mouth[2] - 0.016 * k), 0.058 * k)
    x = get("jaw_square")
    if x:
        w = both((0.050 * k, ear[1] - 0.018, mouth[2] - 0.030 * k), 0.035 * k)
        d[:, 0] += sign * 0.0035 * k * x * w
        d[:, 2] -= 0.0030 * k * x * w
    x = get("chin_wide")
    if x:
        d[:, 0] += sign * 0.0035 * k * x * both((0.018 * k, chin[1] + 0.006, chin[2] - 0.004), 0.030 * k)
    x = get("chin_long")
    if x:
        d[:, 2] -= 0.0055 * k * x * blob(p, (0.0, chin[1] + 0.012, chin[2] - 0.010), 0.045 * k)
    x = get("chin_fwd")
    if x:
        d[:, 1] -= 0.0050 * k * x * blob(p, (0.0, chin[1] + 0.004, chin[2] - 0.002), 0.036 * k)
    x = get("cheekbones")
    if x:
        w = both((0.058 * k, eye[1] + 0.024 * k, eye[2] - 0.024 * k), 0.036 * k)
        d[:, 0] += sign * 0.0038 * k * x * w
        d[:, 1] -= 0.0022 * k * x * w
    x = get("cheeks_full")
    if x:
        w = both((0.043 * k, mouth[1] + 0.034 * k, mouth[2] + 0.010 * k), 0.042 * k)
        d[:, 0] += sign * 0.0040 * k * x * w
        d[:, 1] -= 0.0030 * k * x * w
    x = get("jowls")
    if x:
        w = both((0.036 * k, chin[1] + 0.030 * k, mouth[2] - 0.030 * k), 0.032 * k)
        d[:, 0] += sign * 0.0026 * k * x * w
        d[:, 2] -= 0.0042 * k * x * w
    x = get("double_chin")
    if x:
        w = blob(p, (0.0, chin[1] + 0.040 * k, L["menton"][2] - 0.012), 0.045 * k, (1.3, 1.0, 1.0))
        d[:, 1] -= 0.0030 * k * x * w
        d[:, 2] -= 0.0065 * k * x * w
    x = get("nose_long")
    if x:
        d[:, 1] -= 0.0045 * k * x * blob(p, tip, 0.030 * k)
    x = get("nose_wide")
    if x:
        d[:, 0] += sign * 0.0032 * k * x * both((0.015 * k, tip[1] + 0.013 * k, tip[2] - 0.004 * k), 0.017 * k)
    x = get("nose_bridge")
    if x:
        middle = 0.5 * (nasion + tip)
        d[:, 1] -= 0.0036 * k * x * blob(p, (0.0, middle[1], middle[2] + 0.004), 0.022 * k, (0.7, 1.0, 1.2))
    x = get("nose_up")
    if x:
        d[:, 2] += 0.0034 * k * x * blob(p, tip, 0.022 * k)
    x = get("nose_drop")
    if x:
        d[:, 2] -= 0.0040 * k * x * blob(p, (0.0, tip[1] + 0.004, tip[2] - 0.004), 0.016 * k)
    x = get("brow_ridge")
    if x:
        d[:, 1] -= 0.0036 * k * x * (both((0.030 * k, glabella[1] + 0.006, glabella[2] + 0.002), 0.030 * k, (1.5, 1.0, 0.7))
                                     + 0.6 * blob(p, glabella, 0.022 * k))
    x = get("eyes_apart")
    if x:
        d[:, 0] += sign * 0.0022 * k * x * both(eye, 0.030 * k)
    x = get("eyes_deep")
    if x:
        d[:, 1] += 0.0030 * k * x * both(eye, 0.026 * k)
    x = get("eyes_high")
    if x:
        d[:, 2] += 0.0025 * k * x * both(eye, 0.028 * k)
    x = get("eye_tilt")
    if x:
        for s_, centre in ((1.0, eye), (-1.0, eye * np.array((-1.0, 1.0, 1.0)))):
            w = blob(p, centre, 0.024 * k)
            turn = rotation((0.0, 1.0, 0.0), math.radians(-7.0 * x * s_))
            d += ((p - centre) @ (turn - np.eye(3)).T) * w[:, None]
    x = get("eye_open")
    if x:
        for centre in (eye, eye * np.array((-1.0, 1.0, 1.0))):
            w = blob(p, centre, 0.017 * k, (1.3, 1.0, 1.0))
            d[:, 2] += (p[:, 2] - centre[2]) * 0.30 * x * w
    x = get("eye_bags")
    if x:
        d[:, 1] -= 0.0014 * k * x * both((eye[0], eye[1] + 0.002, eye[2] - 0.0135 * k), 0.011 * k, (1.5, 1.0, 0.8))
    x = get("lips_full")
    if x:
        w = blob(p, (0.0, mouth[1] + 0.004, mouth[2]), 0.030 * k, (1.2, 0.8, 0.55))
        d[:, 2] += (p[:, 2] - mouth[2]) * 0.38 * x * w
        d[:, 1] -= 0.0020 * k * x * w
    x = get("mouth_wide")
    if x:
        d[:, 0] += p[:, 0] * 0.11 * x * blob(p, (0.0, mouth[1] + 0.012, mouth[2]), 0.045 * k)
    x = get("mouth_fwd")
    if x:
        d[:, 1] -= 0.0030 * k * x * blob(p, (0.0, mouth[1] + 0.008, mouth[2]), 0.040 * k)
    x = get("mouth_low")
    if x:
        d[:, 2] -= 0.0030 * k * x * blob(p, (0.0, mouth[1] + 0.010, mouth[2]), 0.032 * k)
    x = get("ears_out")
    if x:
        w = both((ear[0] + 0.008, ear[1] + 0.006, ear[2]), 0.045 * k)
        d[:, 0] += sign * 0.0050 * x * w * smoothstep(0.045 * k, 0.07 * k, np.abs(p[:, 0]))
    x = get("ears_big")
    if x:
        for centre in (ear, ear * np.array((-1.0, 1.0, 1.0))):
            anchor = centre + np.array((-0.010 * np.sign(centre[0]), -0.008, 0.0))
            w = blob(p, centre, 0.048 * k) * smoothstep(0.050 * k, 0.066 * k, np.abs(p[:, 0]))
            d += (p - anchor) * (0.14 * x * w)[:, None]
    if face and log:
        log(f"MORPH unknown face sliders: {sorted(face)}")
    p = p + d * STRENGTH
    return p[:count], p[count:]


def morph_body(topo, v, body):
    """Shape changes of the scanned body that the fitting cannot do with girths alone."""
    body = dict(body or {})
    out = v.copy()
    x = body.get("bust", 0.0)
    if x:
        torso = topo.of("torso")
        zs = v[torso][:, 2]
        front = v[:, 1] < -0.06
        ids = np.nonzero(torso & front)[0]
        if len(ids):
            for s_ in (1.0, -1.0):
                side = ids[v[ids, 0] * s_ > 0.02]
                apex = v[side[np.argmin(v[side, 1])]]
                w = blob(v, apex, 0.085)
                out[:, 1] -= 0.012 * x * w
                out[:, 2] -= 0.004 * x * w
    x = body.get("glutes", 0.0)
    if x:
        pelvis = topo.of("pelvis")
        ids = np.nonzero(pelvis & (v[:, 1] > 0.05))[0]
        for s_ in (1.0, -1.0):
            side = ids[v[ids, 0] * s_ > 0.02]
            apex = v[side[np.argmax(v[side, 1])]]
            out[:, 1] += 0.010 * x * blob(v, apex, 0.10)
    return out
