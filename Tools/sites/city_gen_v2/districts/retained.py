"""Ground floors outside the 1.75 m wall section of retained Meridian rooms.

Only fitted hosts have a known use for the slab. A plot reservation, a roof,
an old paving mesh or even a collision box alone gives no evidence of a floor.
Read the render mesh once per design and require matching physical support.
"""
from __future__ import annotations

from functools import lru_cache
import json

import numpy as np
import shapely as s

from ..quarters import existing, renewal, survey
from ..quarters.plan import Axis
from . import casings


@lru_cache(1)
def _hosts():
    """Use the same occupied replacement rows as quarters.survey.instances."""
    out = {}
    for layer, group in (("shops", "shops"), ("homes", "homes"),
                         ("arcades", "arcades"), ("tern_house", "hotels")):
        data = survey.load(layer)
        for j, entry in enumerate(data[group]):
            pose = data["instances"][entry.get("entry", j)]
            out[entry["host"]] = data["block_part_ids"][pose[0]]
    return out


@lru_cache(1)
def _catalogue():
    return json.loads(renewal.CATALOGUE.read_bytes())


def _supported(render, physical, section, offset):
    """Intersect actual upward triangles level by level, in asset metres."""
    z, faces = render
    w, support = physical
    # As in quarters.existing, require an exposed surface above the terrace.
    # Stay within one step of grade, including in the model's own frame so a
    # buried shell cannot contribute its roof at a neighbouring plot's level.
    keep = (offset + z >= .006) & (offset + z <= .24) & (np.abs(z) <= .32)
    levels = np.round(z, 3)
    for level in np.unique(levels[keep]):
        paired = np.abs(w - level) <= .002
        if not paired.any():
            continue
        visible = s.union_all(faces[keep & (levels == level)], grid_size=.001)
        solid = s.union_all(support[paired], grid_size=.001)
        for plate in s.get_parts(visible.intersection(solid)):
            # Follow the same continuous plate out from under the walls.
            # Detached islands, trims and seams do not establish a terrace.
            if plate.intersection(section).area < 1.:
                continue
            for part in s.get_parts(plate.difference(section)):
                if part.area >= 2. and not part.buffer(-.45).is_empty:
                    yield part


@lru_cache(maxsize=128)
def _extension(key, offset):
    meta = _catalogue()[key]
    path = survey.ROOT / meta["path"]
    proxy = path.with_name(path.stem + "_c.glb")
    if not meta.get("1.75") or not path.is_file() or not proxy.is_file():
        return s.Polygon()
    # existing.floors verifies the catalogue digest before reading geometry.
    render = existing.floors(path, meta["sha256"])
    physical = existing.floors(proxy, survey.digest(proxy))
    parts = _supported(render, physical, s.Polygon(meta["1.75"]), offset)
    return s.union_all(list(parts), grid_size=.001)


def terraces(g):
    """Preserved architectural floor outside retained buildings, in lot XY."""
    site = g.d.site
    hosts = _hosts()
    local = []
    for shell in casings.kept(g.block):
        if hosts.get(shell.row) != shell.key:
            continue
        x, y, z, yaw = shell.pose
        shape = _extension(shell.key, round(z - site.z, 4))
        if not shape.is_empty:
            world = Axis(x, y, yaw).global_geometry(shape)
            local.append(site.axis.local_geometry(world))
    if not local:
        return s.Polygon()
    # Explicitly snap in lot space. A single floor bypasses GEOS union's
    # precision grid, which would leave a seam at rotated wall sections.
    floor = s.union_all(s.set_precision(local, .002), grid_size=.002)
    return site.plot.intersection(floor).difference(g.d.parcel.keep)
