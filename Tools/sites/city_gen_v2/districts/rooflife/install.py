"""Add the roof clusters and copings as one signed layer. No walks change."""

from __future__ import annotations

from .. import layers
from ...urban_blocks import kit
from . import BUILDERS, PREFIX, edge, layout


def export(folder, keys, edges, folders):
    for key in keys:
        m = kit.studio()
        if key in edges:
            host, seed = edges[key]
            _, slab, clear = layout.slabs(host, folders)
            edge.coping(m, slab, clear, seed + 2 * sorted(layout.HOSTS).index(host))
        else:
            BUILDERS[key.removeprefix(PREFIX)](m)
        yield kit.export(m, key, folder)


def install(district, data, scene, zone):
    folders = tuple(district.folders)
    found = list(layout.roofs(scene, folders))
    poses, edges, tally = layout.compose(found, zone)
    sites = [dict(host=r.host, row=r.row) for r in found]
    tag = layers.append(district, data, "roofs", poses, lambda f, keys: export(f, keys, edges, folders), sites)
    return dict(layer=tag, roofs=len(found), pieces=tally)
