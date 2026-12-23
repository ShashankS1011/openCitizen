"""Select pressure galleries, banks of condensers and sun screens on exposed towers."""

from __future__ import annotations

from dataclasses import dataclass
from itertools import islice
import json
import math

import numpy as np
import shapely as s

from ...quarters import reserve, survey, wards
from ...urban_blocks import kit
from ..uppers import clearance
from ..uppers.profiles import pane_faces
from . import gallery, gantries, heights, joints, needle, vanes
from .bearings import ROOFS

PREFIX = "ub49_crown_"
REBUILT = frozenset(("cascade", "twins", "needle"))


def is_top(key):
    return key.startswith(PREFIX) and key.rsplit("_", 1)[-1] in REBUILT | {"stock"}


DESIGNS = dict(
    gallery=gallery.gallery,
    shade=gantries.shade,
    sail=vanes.sail,
    condenser=vanes.condenser,
    cascade=heights.cascade,
    twins=heights.twins,
    needle=needle.needle,
)


@dataclass
class Crown:
    name: str
    model: object
    t: np.ndarray
    bays: list

    @classmethod
    def make(cls, roof, design, obstacles):
        if design in REBUILT:
            model = q = kit.studio()
        else:
            model, q = roof.frame()
        DESIGNS[design](q, roof)
        bays = getattr(model.mesh, "bays", [])
        groups = model.mesh.triangles()
        visible = [t for (slot, _), t in groups.items() if slot >= 0]
        if bays:
            visible.append(pane_faces(bays))
        if not any(solid for _, solid in groups):
            raise ValueError("Missing structural collision on " + design)
        faces = np.concatenate(visible).astype("<f4")
        if not np.isfinite(faces).all():
            raise ValueError("Invalid upper frame " + design)
        if design in REBUILT:
            height = joints.JOINTS[roof.tag].bearing
            if not bays or not height - 0.049 < faces[:, :, 2].min() < height - 0.042:
                raise ValueError("Missing glazing or bearing at " + roof.key)
        elif clearance.overlaps(faces, obstacles):
            raise ValueError("Obstructed roof equipment on " + roof.key + " " + design)
        return cls(PREFIX + roof.tag + "_" + design, model, faces, bays)

    def export(self, folder):
        part = kit.export(self.model, self.name, folder, window_bays=self.bays)
        if part["triangles"] != len(self.t) or not part.get("collision_triangles"):
            raise ValueError("Incomplete crown " + self.name)
        return part


def rank(site, local, previous):
    """Reserve height and shape differences across a tower group.

    Adjacent roof decks on different cores used to receive the same cap,
    especially along the arc of the rail. Compare the shape across *all*
    the local towers before comparing the underlying core. A tall cluster
    also needs a few open roof decks and lower interruptions.
    """
    plant, trim = local.industry, local.wealth
    nearby = [
        (math.dist(site.pose[:2], p.pose[:2]), p.key == site.key, pick)
        for p, pick in previous
    ]
    tall = {"twins", "needle"}
    weights = dict(
        gallery=0.32 + 0.49 * trim,
        shade=0.58 + 0.063 * trim + 0.092 * (1.0 - plant),
        sail=0.51
        + 0.33 * (local.trade in ("hangar", "spark", "quay", "bourse", "pier")),
        condenser=0.29 + 0.71 * plant,
        cascade=0.47 + 0.72 * trim,
        twins=0.66
        + 0.24 * (1.0 - plant)
        + 0.23 * (local.trade in ("spark", "bourse", "terminal")),
        needle=0.42
        + 0.547 * trim
        + 0.328 * (local.trade in ("bourse", "pier", "spire")),
        clear=0.324,
    )

    def score(k):
        base = weights[k] * (0.57 + 0.79 * wards.unit("crown", site.row, k))
        for dist, same, choice in nearby:
            if choice == k:
                base -= max(0.0, 1.0 - dist / (695.0 if same else 488.0)) * (
                    1.97 if same else 1.689
                )
            if k in tall and choice in tall:
                base -= 0.228 * max(0.0, 1.0 - dist / 161.0)
        return base

    return sorted(weights, key=score, reverse=True)


def _shorten(rows, selected):
    """Only the addresses receiving new storeys lose their old upper glazing."""
    cache = {}
    for fit in rows:
        if fit.row not in selected or fit.blocked:
            yield fit
            continue
        if fit.part.name not in cache:
            cache[fit.part.name] = joints.lower(fit.part, ROOFS[fit.key].tag)
        part = cache[fit.part.name]
        updated = clearance.Fit.mount(fit.row, fit.bid, fit.key, fit.pose, part)
        updated.reserved = fit.reserved
        yield updated


def _originals(cases, kept):
    """Retain the actual remainder when there is no fitted alternative.

    Keep the original body shared across the addresses with roof equipment.
    Their contact with their own window casings was surveyed on the complete
    shell, before the cut. No new work may skip the surrounding city test.
    """
    cache = {}
    for i in sorted(kept):
        site = cases[i]
        roof = ROOFS[site.key]
        if site.key not in cache:
            model, top = joints.original(roof)
            cache[site.key] = Crown(PREFIX + roof.tag + "_stock", model, top, [])
        yield clearance.Fit.mount(i, site.bid, site.key, site.pose, cache[site.key])


def select(assets, rows, paths, earlier, *, hosts=()):
    """Fit surveyed roofs. A complete district also admits new upper frames."""
    cases = {
        p.row: p for p in earlier if p.key in ROOFS and not p.blocked and p.part.bays
    }
    split = {host.address: host for host in hosts if host.key in ROOFS}
    if split:
        if set(cases) != set(split):
            raise ValueError(f"Unpaired tower at {sorted(set(cases) ^ set(split))}")
        for i, host in split.items():
            site = cases[i]
            if (site.key, site.bid, site.pose) != (
                host.key,
                host.bid,
                tuple(host.pose),
            ):
                raise ValueError(f"Changed roof address {i}")
    if not cases:
        return [], 0
    ground = json.loads(survey.GEOMETRY.read_bytes())
    zones = {p["block_id"]: p["district"] for p in survey.chunks(ground, "terraces")}
    city = assets.city()
    pads = s.union_all(list(islice(reserve.civic(city, ground), len(city["pads"]))))
    taken, parts, shapes, candidates = [], {}, {}, []
    joints_by_row = {}
    for ident in sorted(cases):
        site = cases[ident]
        roof = ROOFS[site.key]
        local = wards.local(zones[site.bid], site.bid, *site.pose[:2])
        choice = next(k for k in rank(site, local, taken) if split or k not in REBUILT)
        if choice == "clear":
            taken.append((site, choice))
            continue
        if roof.key not in shapes:
            shapes[roof.key] = roof.survey(assets.proxy(assets.files[site.key]))
        signature = roof.key, choice
        if signature not in parts:
            parts[signature] = Crown.make(roof, choice, shapes[roof.key])
        item = clearance.Fit.mount(
            site.row, site.bid, site.key, site.pose, parts[signature]
        )
        if pads.intersects(s.box(*item.lo[:2], *item.hi[:2])):
            item.blocked = "pad"
        else:
            taken.append((site, choice))
        if choice in REBUILT:
            joints_by_row[site.row] = item
        candidates.append(item)

    checks = 0

    def fitted():
        return {i for i, frame in joints_by_row.items() if not frame.blocked}

    if candidates:
        clearance.walks(candidates, paths)
        checks = clearance.neighbors(assets, rows, candidates)
        # If a fitted frame is rejected, restore its entire original skin and
        # check that neighbouring proposals still clear it.
        while True:
            fresh = fitted()
            profiles = list(_shorten(earlier, fresh))
            clearance.paired(
                candidates, existing=[f for f in profiles if not f.blocked]
            )
            if fresh == fitted():
                earlier[:] = profiles
                break
    if split:
        candidates.extend(_originals(cases, set(split) - fitted()))
        tops = [f.row for f in candidates if not f.blocked and is_top(f.part.name)]
        if sorted(tops) != sorted(split):
            raise ValueError(
                "Every active lower shaft requires exactly one upper frame"
            )
    return candidates, checks
