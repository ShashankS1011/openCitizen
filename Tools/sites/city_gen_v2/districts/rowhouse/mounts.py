"""Choose true replacement roofs once all surviving addresses are known.

The survey runs on uncut source meshes and all proposed equipment. Every
rejected upper restores its own material skin and the exact cut stock top.
The original citywide instance indices and shop routes never move.
"""

from __future__ import annotations

import json
import math
from collections import Counter, defaultdict

import numpy as np

from ...quarters import renewal, survey, wards
from ...urban_blocks import kit
from ..bridges.bridge_refits import positioned
from ..crowns import Crown
from ..uppers import clearance
from ..uppers.profiles import pane_faces
from . import lantern, porch, quay, strand, weir
from .source import HOST, JOIN, PREFIX, TOPS, shell

FACADE = "ub49_upper_terrace"
DESIGNS = {"quay": quay.build, "lantern": lantern.build, "strand": strand.build, "weir": weir.build}


def assembly(design, path):
    if design == "kept":
        p = shell(path, above=True)
    else:
        p = kit.studio()
        p.mesh.bays = []
        DESIGNS[design](p)
    groups = p.mesh.triangles()
    visible = [v for (slot, _), v in groups.items() if slot >= 0]
    if p.mesh.bays:
        visible.append(pane_faces(p.mesh.bays))
    t = np.concatenate(visible).astype("<f4")
    limit = JOIN if design == "kept" else JOIN - 0.051
    if design == "lantern":
        limit = porch.BOTTOM
    if (
        not np.isfinite(t).all()
        or abs(float(t[:, :, 2].min()) - limit) > 0.0001
        or not any(collides for _, collides in groups)
        or (not p.mesh.bays and design != "kept")
    ):
        raise ValueError("Incomplete upper body or footing on " + design)
    return Crown(PREFIX + design, p, t, p.mesh.bays)


def choose(index, bid, zone, pose, nearby):
    """Prefer the local building tradition and separate identical silhouettes.

    Full streets matter more than the encounter order of survey rows. Protect
    close pairs even when an earlier pair chose both local defaults.
    """
    affinities = {
        "quay": ("maritime_harbor", "capitol_civic"),
        "lantern": ("hillside_oldtown", "neon_underworld"),
        "strand": ("maritime_harbor", "grand_starport"),
        "weir": ("hillside_oldtown", "midtown_residential"),
    }
    tall = {"quay", "lantern"}

    def rank(style):
        affinity = 0.51 if zone in affinities[style] else 0.0
        bias = affinity + wards.unit("terrace", index, style)
        repeats = 0
        for other_bid, other, design in nearby:
            d = math.dist(pose[:2], other[:2])
            if d >= 260.0:
                continue
            if style == design:
                repeats += int(d < 104.0 or other_bid == bid)
                bias -= 0.92 * (1.0 - d / 260.0) ** 2 + 0.51 * (other_bid == bid)
            if d < 92.0 and style in tall and design in tall:
                bias -= 0.57 * (1.0 - d / 112.0)
        return -repeats, bias

    return max(DESIGNS, key=rank)


def address(assets, rows):
    """Quarter anchors share the same package as earlier base addresses.

    Negative indices identify the supplementary anchors in this survey only.
    They always retain the original top and have no assigned Works job.
    """
    lots = renewal.load()
    current = {}
    supplement = 0
    for key, row, label in rows:
        if key != HOST:
            continue
        if len(row) != 6 or not np.isfinite(row).all():
            raise ValueError("Expected a full-size horizontal midrise")
        if label.startswith("base["):
            index = int(label[5:-1])
            bid = lots.block(index)
        else:
            supplement -= 1
            index, bid = supplement, -1
        pose = tuple(row[2:6])
        if index in current:
            raise ValueError("Duplicate terrace host")
        current[index] = bid, pose
    if len({pose for _, pose in current.values()}) != len(current):
        raise ValueError("Coincident terraces")
    return current


def select(assets, rows, paths, earlier):
    frames = address(assets, rows)
    if not frames:
        return [], 0
    zones = {
        r["block_id"]: r["district"]
        for r in survey.chunks(json.loads(survey.GEOMETRY.read_bytes()), "terraces")
    }
    spans, _ = positioned(assets.city(), list(assets.active()), True)
    terminals = {e.host for span in spans for e in span.ends}
    previous = {p.row: p for p in earlier if p.key == HOST and not p.blocked}
    path = assets.files[HOST]
    catalog = {"kept": assembly("kept", path)}
    nearby, proposals = [], []

    def mount(i, design):
        if design not in catalog:
            catalog[design] = assembly(design, path)
        bid, pose = frames[i]
        return clearance.Fit.mount(i, bid, HOST, pose, catalog[design])

    for i, (bid, pose) in sorted(frames.items()):
        facade = previous.get(i)
        if (
            i < 0
            or i in terminals
            or facade is None
            or facade.reserved
            or facade.part.name != FACADE
        ):
            continue
        if (bid, pose) != (facade.bid, tuple(facade.pose)):
            raise ValueError(f"Misplaced original midrise bays at row {i}")
        design = choose(i, bid, zones[bid], pose, nearby)
        nearby.append((bid, pose, design))
        proposals.append(mount(i, design))

    if proposals:
        clearance.walks(proposals, paths)
        checks = clearance.neighbors(assets, rows, proposals)
        while True:
            winners = {f.row for f in proposals if not f.blocked}
            prior = [f for f in earlier if not (f.key == HOST and f.row in winners)]
            clearance.paired(proposals, existing=prior)
            if winners == {f.row for f in proposals if not f.blocked}:
                earlier[:] = prior
                break
    else:
        winners, checks = set(), 0
    # Kept geometry is the exact complement of the surveyed lower building.
    # Its glazing has already passed the earlier, independent fit.
    proposals.extend(mount(i, "kept") for i in sorted(set(frames) - winners))
    if Counter(f.row for f in proposals if not f.blocked) != Counter(frames.keys()):
        raise ValueError("Every surviving midrise must retain exactly one top")
    return proposals, checks


def check(plan):
    """Reconstruct actual paired poses from the final serialized tape."""
    rows, _ = survey.instances(survey.load())
    omitted = {r[0] for r in plan["renewal"]["rows"]}
    frames = [
        tuple(row[2:]) for i, (name, row) in enumerate(rows) if name == HOST and i not in omitted
    ]
    keys = plan["block_part_ids"]
    names = {PREFIX + k for k in TOPS}
    packages = set(plan["required"])
    for i, key in enumerate(keys):
        if not key.startswith(PREFIX):
            continue
        path = kit.FOLDER + "/SM_" + key
        if (
            key not in names
            or plan["blocks"][i] != path + ".SM_" + key
            or not {path, path + "_c"}.issubset(packages)
        ):
            raise ValueError("Invalid midrise top or collision package " + key)
    mounted = defaultdict(list)
    skins = defaultdict(list)
    for i, _, *pose in plan["instances"]:
        key = keys[i]
        if key == HOST:
            frames.append(tuple(pose))
        elif key.startswith(PREFIX):
            mounted[tuple(pose)].append(key)
        elif key.startswith(FACADE):
            skins[tuple(pose)].append(key)
    if len(set(frames)) != len(frames) or set(frames) != set(mounted):
        raise ValueError("Incomplete midrise pairs")
    if set(skins) - set(frames):
        raise ValueError("Detached midrise skin")
    for pose, parts in mounted.items():
        if len(parts) != 1 or len(skins[pose]) > int(parts[0] == PREFIX + "kept"):
            raise ValueError(f"Mixed upper bodies at {pose}")
    from . import plant
    plant.check(plan)
    return len(frames)
