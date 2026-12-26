"""The few distinct meshes, their fixed sizes and the checked export."""
from __future__ import annotations

import numpy as np

from ...urban_blocks import kit
from . import airworks, anchors, flanks, halls, household, masonry, storeys, workshop

PREFIX = "ub49_wallfront_"
TRIANGLES = 3050        # Per mesh. An upper coat replaces four or five parts.

# Width and height in metres. Nothing is ever scaled to a wall.
SIZES = {"slim": (2.03, 2.93), "bay": (2.76, 3.17), "tall": (3.42, 4.04),
         "coat": (storeys.WIDTH, storeys.HEIGHT), "hall": (halls.WIDTH, halls.HEIGHT),
         "flank": (flanks.WIDTH, flanks.HEIGHT)}
UPPER = {"coat", "hall", "flank"}

# Part name: builder, size, finish. Each letter group must match the runtime
# rule ub49_wallfront_<profile>_<finish>.
STOCK = {
    "shoptall_slate": (workshop.bay, "tall", "slate"),
    "shoptall_rust": (workshop.bay, "tall", "rust"),
    "shop_slate": (workshop.bay, "bay", "slate"),
    "cargotall_slate": (workshop.cargo, "tall", "slate"),
    "cargo_amber": (workshop.cargo, "bay", "amber"),
    "airtall_blue": (airworks.air, "tall", "blue"),
    "pipes_copper": (airworks.pipes, "slim", "copper"),
    "screen_ink": (airworks.screen, "slim", "ink"),
    "house_teak": (household.house, "bay", "teak"),
    "house_blue": (household.house, "bay", "blue"),
    "drying_teak": (household.house, "slim", "teak"),
    "inlay_pearl": (masonry.inlay, "bay", "pearl"),
    "inlay_night": (masonry.inlay, "bay", "night"),
    "inlaytall_pearl": (masonry.inlay, "tall", "pearl"),
    "piers_stone": (masonry.piers, "tall", "stone"),
    "piers_steel": (masonry.piers, "tall", "steel"),
    "hall_slate": (halls.hall, "hall", "slate"),
    "plant_slate": (halls.plant, "hall", "slate"),
    "living_teak": (storeys.coat, "coat", "living-teak"),
    "living_chalk": (storeys.coat, "coat", "living-chalk"),
    "working_slate": (storeys.coat, "coat", "working-slate"),
    "working_rust": (storeys.coat, "coat", "working-rust"),
    "service_blue": (storeys.coat, "coat", "service-blue"),
    "service_chalk": (storeys.coat, "coat", "service-chalk"),
    **{f"flank{k}_{c}": (build, "flank", c) for k, build in flanks.BUILD.items() for c in flanks.FINISHES},
}


def model(name):
    build, size, finish = STOCK[name]
    m = kit.studio()
    build(m.elevation(), *SIZES[size], finish)
    return m


def envelope(name, triangles):
    """Reject any part of a surface outside the volumes cleared on the wall."""
    w, h = SIZES[STOCK[name][1]]
    t = np.asarray(triangles, float).reshape(-1, 3, 3)
    p = t.reshape(-1, 3)
    out = -p[:, 1]
    # Depth of each edge where it enters the headroom of the footway.
    upper = STOCK[name][1] in UPPER
    a, b = p, np.roll(t, -1, axis=1).reshape(-1, 3)
    cross = (a[:, 2] < anchors.HEAD) != (b[:, 2] < anchors.HEAD)
    k = (anchors.HEAD-a[cross, 2])/(b[cross, 2]-a[cross, 2])
    low = np.concatenate(([0.], out[p[:, 2] < anchors.HEAD], -a[cross, 1]-k*(b[cross, 1]-a[cross, 1])))
    limits = dict(width=abs(p[:, 0]).max()-w*.5, head=p[:, 2].max()-h, foot=-p[:, 2].min(),
                  seat=-out.min()-anchors.SEAT, heel=0. if upper else low.max()-anchors.HEEL,
                  hood=out.max()-(anchors.EAVES if upper else anchors.HOOD))
    return {k: round(float(v), 4) for k, v in limits.items() if v > 1.e-5}


def export(folder, parts):
    for key in sorted(parts):
        name = key.removeprefix(PREFIX)
        m = model(name)
        groups = m.mesh.triangles()
        for (slot, solid), t in groups.items():
            if solid or slot < 0:
                raise ValueError(("Relief with a collision body", key))
            if wrong := envelope(name, t):
                raise ValueError(("Relief outside its cleared volume", key, slot, wrong))
        record = kit.export(m, key, folder)
        if m.lights or record["collision_triangles"] or len(groups) > 6 or record["triangles"] > TRIANGLES:
            raise ValueError(("Relief over budget", key, len(groups), record["triangles"]))
        yield record
