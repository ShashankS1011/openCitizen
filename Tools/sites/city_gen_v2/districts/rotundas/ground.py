"""The old round lobby, cut off under the new deck, and the old shaft as a part of its own for the towers that keep it."""
from __future__ import annotations

import numpy as np

from ..offices import ground as g
from . import CUT


def split(path, upper):
    """upper False: the lobby. True: the old shaft above it. Under the materials that the old tower has in the game."""
    from .....unreal.import_modular_kits import resolve_material_instance_path
    from ...urban_blocks import kit
    m = kit.studio(); m.mesh.bays = []; m.mesh.materials = list(m.mesh.materials); names = [q[0] for q in m.mesh.materials]
    def finish(slot):
        mi = "MI_PBR_TerrazzoTile" if "TerrazzoLight" in slot else resolve_material_instance_path(slot, "city_diversity_interiors_kit").split("/")[-1]
        if any(t in mi for t in ("UIScreen", "Decal", "Signage")): mi = "MI_PBR_DarkRecess"
        if mi not in names: names.append(mi); m.mesh.materials.append((mi, (.4, .4, .4)))
        return names.index(mi)
    s = -1. if upper else 1.
    for name, tris in g.surfaces(path):
        mat = finish(name); t_ = tris*np.array([1., 1., s]); t_ = t_[t_[:, :, 2].min(1) < s*CUT-.01]
        size = np.linalg.norm(np.cross(t_[:, 1]-t_[:, 0], t_[:, 2]-t_[:, 0]), axis=1)*.5
        for t, a in zip(t_, size):
            if a < 1e-7: continue
            f = [(float(p[0]), float(p[1]), float(p[2]*s)) for p in (t if t[:, 2].max() <= s*CUT else g.clip(t, s*CUT))]
            if len(f) > 2: m.mesh.face(f, mat, collide=bool(a > .12))
    return m
