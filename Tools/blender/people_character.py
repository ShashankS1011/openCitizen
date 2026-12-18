"""Builds one person from a spec (see people_cast.py): reshapes the scanned body, fits it to the
skeleton, grows the head's parts and the hair, dresses it, paints it, and hands back the finished
parts with everything the report needs."""

import time

import numpy as np

import people_fit as fit_
import people_hair as hair_
import people_head as head_
import people_paint as paint_
from people_figure import Figure
from people_mesh import Mesh, join, smoothstep
from people_morph import morph_body, morph_face


class Slots:
    """The material slots a character uses, in order of first use, with their looks."""

    def __init__(self, looks):
        self.looks = looks
        self.names = []

    def __call__(self, name):
        if name not in self.looks:
            raise KeyError(f"slot '{name}' has no look in the character's palette")
        if name not in self.names:
            self.names.append(name)
        return self.names.index(name)


def build_character(name, spec, ctx, log=print, bare=False):
    started = time.time()
    topo, bundle, manny = ctx["topo"], ctx["bundle"], ctx["manny"]
    sex = spec["sex"]
    other = "female" if sex == "male" else "male"
    source = morph_body(topo, bundle[sex], spec.get("body"))
    source, eyes = morph_face(topo, source, bundle["eyes"][sex], spec.get("face", {}), bundle[other], bundle["eyes"][other], log)
    posed, skeleton, eyes, info = fit_.fit(topo, source, eyes, manny, spec["height"], sole=spec.get("sole", 0.022),
                                           shoulders=spec.get("shoulders", 1.0), hips=spec.get("hips", 1.0),
                                           head_scale=spec.get("head_scale", 1.0), build=spec.get("build"), log=log,
                                           shoulder_fit=spec.get("shoulder_fit", 0.8))
    weights = fit_.skin_weights(topo, posed, skeleton, ctx["weights"], info)
    fig = Figure(topo, posed, weights, skeleton, eyes, info, spec)
    # eyes first: the lids are moved to meet them
    gaze = np.array((0.0, -1.0, 0.0))
    radius, lid_drop = head_.fit_lids(fig, gaze, *spec.get("lids", (7.0, 1.5)))
    fig.n = fig.mesh.normals()
    fig.mesh.a["n"] = fig.n
    fig.lash_line = head_.lash_line(fig)
    slots = Slots(spec["looks"])
    count = len(fig.v)
    hidden = np.zeros(count, bool)
    parts = []
    extra = {}
    if not bare:
        import people_outfits
        garments, covered, extra = people_outfits.dress(fig, slots, spec, log)
        parts += garments
        hidden |= covered
    if spec.get("lining") and not bare:
        # (The player's own view: with the head hidden and nothing nearer than a hand drawn, looking
        # down would show the ground through the cut-away chest. A dark skin inside the trunk, the
        # only faces that look inward, shows the inside of the clothes instead.)
        from people_mesh import decimate
        arms = np.minimum(np.where(fig.F["arm_l"] > 0.5, fig.arm_before(0.25, "l"), 9.0), np.where(fig.F["arm_r"] > 0.5, fig.arm_before(0.25, "r"), 9.0))
        inside = np.minimum(np.minimum(-(fig.F["collar"] + 0.012), fig.v[:, 2] - (fig.z["crotch"] + 0.03)), arms)
        source_mesh = Mesh(fig.v, fig.tris, slots("lining"), 180.0, w=fig.w)
        source_mesh.a["inside"] = inside
        lining = source_mesh.keep_faces(inside[fig.tris].max(axis=1) > 0.0)
        lining = lining.clip(lining.a["inside"])
        lining = decimate(lining, 900.0 / max(lining.triangles(), 1))
        # closed underneath (and at the arms), open at the neck
        floors = []
        for loop in lining.boundary_loops():
            centre = lining.v[loop].mean(axis=0)
            if centre[2] > fig.z["shoulder"] and abs(centre[0]) < 0.06:
                continue
            n = len(loop)
            floor = Mesh(np.concatenate((lining.v[loop], centre[None, :])), np.stack(((np.arange(n) + 1) % n, np.arange(n), np.full(n, n)), axis=1),
                         slots("lining"), 180.0)
            floor.a["w"] = np.concatenate((lining.a["w"][loop], lining.a["w"][loop].mean(axis=0, keepdims=True)))
            floor.a["inside"] = np.zeros(n + 1)
            floors.append(floor)
        lining = join([lining] + floors)
        lining.flip()
        lining.a["c"] = np.full((len(lining.v), 3), 0.6, np.float32)
        lining.a["skip_ao"] = np.ones(len(lining.v), np.float32)
        del lining.a["inside"]
        parts.append(lining)
    # hair
    hair_spec = spec.get("hair", {})
    style = hair_spec.get("style", "none")
    if style != "none":
        slot = slots("hair")
        shell = hair_.hair_shell(fig, hair_spec, slot, hair_spec.get("budget", 5500))
        parts.append(shell)
        field = hair_.hairline_field(fig, hair_spec)
        hidden |= field > 0.007
        if ctx.get("debug"):
            log(f"DEBUG hairline: inside {int((field > 0.007).sum())} of {int(topo.of('head').sum())} head verts; field range {field[topo.of('head')].min():.3f}..{field.max():.3f}")
        if style == "bun":
            parts.append(hair_.bun(fig, hair_spec, slot))
        if style == "braid":
            parts.append(hair_.braid(fig, hair_spec, slot))
    beard_spec = spec.get("beard")
    beard_mask = None
    if beard_spec:
        beard_mask = paint_.beard_mask(fig)
        parts.append(hair_.beard(fig, beard_spec, slots("hair"), beard_mask, beard_spec.get("budget", 5000)))
        hidden |= beard_mask > 0.93
    # the face
    brow_spec = spec.get("brows", {})
    brow_field = head_.brow_field(fig, brow_spec)
    colours = paint_.paint_skin(fig, spec, brow_field)
    skin = head_.head_skin(fig, hidden, lid_drop, slots("skin_head"), slots("skin_body"), colours,
                           body_triangles=spec.get("body_triangles", 1800) if not bare else 10 ** 9)
    parts.insert(0, skin)
    eye_slot = slots("eyes")
    for k, sign in ((0, 1.0), (1, -1.0)):
        ball = head_.eyeball(fig.eyes[k], radius, gaze, spec.get("iris", (0.30, 0.18, 0.09)), eye_slot, sign)
        head_only = np.zeros((len(ball.v), weights.shape[1]), np.float32)
        head_only[:, skeleton.index["head"]] = 1.0
        ball.a["w"] = head_only
        ball.a["skip_ao"] = np.ones(len(ball.v), np.float32)
        parts.append(ball)
    fringe = head_.lashes(fig, slots("lashes_brows"), length=spec.get("lash_length", 0.0058) * fig.L["k"])
    head_only = np.zeros((len(fringe.v), weights.shape[1]), np.float32)
    head_only[:, skeleton.index["head"]] = 1.0
    fringe.a["w"] = head_only
    fringe.a["skip_ao"] = np.ones(len(fringe.v), np.float32)
    parts.append(fringe)
    brow = head_.brows(fig, brow_field, slots("lashes_brows"))
    brow.a["skip_ao"] = np.ones(len(brow.v), np.float32)
    parts.append(brow)
    for part in parts:
        if "w" not in part.a:
            raise RuntimeError(f"{name}: a part without skin weights")
        if "c" not in part.a:
            part.a["c"] = np.ones((len(part.v), 3), np.float32)
        for key in list(part.a):
            if key not in ("w", "c", "skip_ao"):
                del part.a[key]
    # soft shading over everything at once, so that clothes shade the skin and each other
    if ctx.get("occlusion", True):
        whole = join(parts)
        skip = whole.a.get("skip_ao")
        shade = paint_.occlusion(whole, skip=None if skip is None else skip > 0.5)
        offset = 0
        for part in parts:
            n = len(part.v)
            part.a["c"] = (part.a["c"] * shade[offset:offset + n, None]).astype(np.float32)
            offset += n
    for part in parts:
        part.a.pop("skip_ao", None)
        part.a["w"] = fit_.limit_influences(part.a["w"])
    triangles = sum(p.triangles() for p in parts)
    per_slot = {}
    for part in parts:
        for index in np.unique(part.slot):
            per_slot[slots.names[index]] = per_slot.get(slots.names[index], 0) + int((part.slot == index).sum())
    log(f"BUILT {name}: {triangles} triangles in {time.time() - started:.1f} s; " + ", ".join(f"{k} {v}" for k, v in per_slot.items()))
    top = max(float(p.v[:, 2].max()) for p in parts)
    height = float(fig.v[:, 2].max())
    low = min(float(p.v[:, 2].min()) for p in parts)
    moved, moved_bone = skeleton.moved()
    return {"name": name, "who": spec.get("who", ""), "parts": parts, "slots": slots, "skeleton": skeleton, "fig": fig, "triangles": triangles,
            "height": height, "top": top, "low": low, "eye": fig.eyes.mean(axis=0), "eye_half": float(abs(fig.eyes[0][0])),
            "moved": moved, "moved_bone": moved_bone, "per_slot": per_slot, "extra": extra, "info": info}
