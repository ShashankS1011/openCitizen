"""Match the original Foundry transforms. Preserve skylines, rooms and lower walls."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from hashlib import sha256
from math import isfinite

import numpy as np

from . import WORKERS, EXHAUST, PREFIX, RESIDENCES, STACKS, housing, stacks
from ..conservatories.survey import paths
from ..refinery import sequence
from ..uppers import clearance
from ...quarters import renewal
from ...urban_blocks import kit
from ...urban_blocks.verify.sources import Sources

# Sign only the actual mesh above the landing and bridge band. The surveyed
# export and the smaller stock library order these faces differently. Check
# for a new support, door or cut before ever fitting to an unknown shell.
BEARINGS = {
    WORKERS: (
        "709934357445a8cab0c80466291728cfb231d32b4848f0c791e0696bd209d03c",
        "40e3efeac331448d3da1de83364357c16e521a9452b91f9a1283377e323d118e",
    ),
    EXHAUST: (
        "6f4bc2f98d07f5a4edb8262bda92bf918f62969168b9843e051c810f3eaaaa81",
        "1ada567a3d713fc3f5525e29f84eed0ffc1e1730cfa86cab059de7ad81999b35",
    ),
}
FAMILIES = {WORKERS: RESIDENCES, EXHAUST: STACKS}


def inspect(key, faces):
    high = faces[faces[:, :, 2].max(1) > 16.0]
    if sha256(high.astype("<f4").tobytes()).hexdigest() not in BEARINGS[key]:
        raise ValueError("Foundry upper bearing has changed: " + key)
    return high


@dataclass(frozen=True)
class Part:
    name: str
    body: object
    t: np.ndarray


def form(style):
    m = kit.studio()
    m.mesh.bays = []
    if style in RESIDENCES:
        housing.build(m, style)
    elif style in STACKS:
        stacks.build(m, style)
    else:
        raise ValueError("Unknown foundry section " + style)
    faces = m.mesh.triangles()
    if not any(solid for slot, solid in faces) or any(slot < 0 for slot, solid in faces):
        raise ValueError("Unpaired foundry section " + style)
    panes = np.array([v for v, _, _ in m.mesh.bays], float)
    glazing = panes[:, [0, 1, 2, 0, 2, 3]].reshape(-1, 3, 3)
    # Include the sealed glazing in the actual sightline and clearance mesh.
    t = np.concatenate([*faces.values(), glazing])
    if not np.isfinite(t).all() or t[:, :, 2].min() < 16.30:
        raise ValueError("Section enters the bridge band " + style)
    return Part(PREFIX + style, m, t)


def candidates(assets, rows):
    sites = defaultdict(list)
    seen = set()
    for key, row, label in rows:
        if key.startswith(PREFIX):
            raise ValueError("Duplicate shiftworks pass")
        if key not in FAMILIES:
            continue
        if (
            not label.startswith("base[")
            or not label.endswith("]")
            or len(row) != 6
            or not all(map(isfinite, row[2:]))
        ):
            raise ValueError("Unmeasured foundry transform " + label)
        address = int(label[5:-1])
        if address in seen:
            raise ValueError("Duplicate foundry address " + label)
        seen.add(address)
        sites[key].append((address, tuple(row[2:])))
    if not sites:
        return []
    blocks = renewal.load()
    fits = []
    for key in sorted(sites):
        if key not in assets.files or key + "_c" in assets.files:
            raise ValueError("Expected the single measured shell for " + key)
        faces = assets.triangles(assets.files[key])
        inspect(key, faces)
        bounds = faces.min((0, 1)), faces.max((0, 1))
        parts = {name: form(name) for name in FAMILIES[key]}
        for part in parts.values():
            if (part.t < bounds[0]).any() or (part.t > bounds[1]).any():
                raise ValueError("Outgrown foundry shell " + part.name)
        placements = sorted((i, blocks.block(i), pose) for i, pose in sites[key])
        styles = sequence.schedule(
            placements, {k: float(p.t[:, :, 2].max()) for k, p in parts.items()}
        )
        fits.extend(
            clearance.Fit.mount(i, b, key, pose, parts[styles[i]]) for i, b, pose in placements
        )
    return fits


def select(plan, jobs, proposed, folders):
    assets = Sources(folders)
    rows = list(clearance.context(assets, plan, jobs, proposed, ()))
    fits = candidates(assets, rows)
    if not fits:
        return [], 0
    clearance.walks(fits, paths(plan, jobs))
    tests = clearance.neighbors(assets, rows, fits)
    clearance.paired(fits)
    if list(assets.changed()):
        raise ValueError("Foundry changed during second-skin fitting")
    return fits, tests
