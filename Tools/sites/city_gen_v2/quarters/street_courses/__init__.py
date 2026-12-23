"""Metered rain gutters, service joints and threshold castings for Meridian."""

from __future__ import annotations

from collections import defaultdict

from .. import survey
from .beds import hosts
from .cast import Course
from .relief import draw


def build(site, profiles, directory, *, first=100, active=(), lanes=None):
    """Additional visual sectors. Do not assign a terrace to a second owner."""
    if lanes is None:
        lanes = survey.load("streets")["lanes"]
    renewed = set(active)
    groups = defaultdict(list)
    for item, block in hosts(site.world, lanes, site.blocks, site.poly):
        bid = block["block_id"]
        key = block["district"], profiles[bid].trade
        groups[key].append((item, bid))
    parts = []
    for tag, rows in sorted(groups.items()):
        mesh = Course()
        for item, bid in rows:
            draw(mesh, item, profiles[bid], bid in renewed)
        if not mesh:
            continue
        # A measured representative of one district and trade. Shared HISM
        # dirt and wetness must not bleed between different neighbourhoods.
        owners = sorted({bid for _, bid in rows}, key=lambda k: (profiles[k].wear, k))
        slot = first + len(parts)
        if slot > 999:
            raise ValueError("Too many paving sectors")
        row = mesh.export(f"mp45_{slot:03d}", directory, owners[len(owners) // 2])
        row["streets"] = list(tag)
        parts.append(row)
    return parts
